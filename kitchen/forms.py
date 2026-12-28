import io
import json
import random

from django import forms
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.utils.html import format_html
from PIL import Image, ImageOps, UnidentifiedImageError

from . import measures, recorder, relationships
from . import places as geography
from .email_login import Address, account_key, verified
from .media import one_fallback_image
from .models import Book
from .templatetags.words import say as t


class HomeLocation(forms.Form):
    country = forms.ChoiceField(choices=lambda: places())
    region = forms.CharField(max_length=80, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["country"].label = t(
            "家庭所在国家或地区 · 公开", "Family country or region · public"
        )
        self.fields["region"].label = t(
            "省 / 州 · 选填，公开", "Province or state · optional, public"
        )

    def clean_region(self):
        raw = self.cleaned_data["region"]
        if not raw:
            return ""
        code = geography.resolve(self.cleaned_data.get("country", ""), raw)
        if not code:
            raise ValidationError(t("请选择列表里的省或州。", "Choose a listed province or state."))
        return code


def validate_public_name(value, channel):
    from . import safety
    from .community import risk

    if safety.denied(value, channel=channel, include_review=True):
        raise ValidationError(safety.message())
    if risk(value):
        raise ValidationError(
            t(
                "昵称里请勿放联系方式或链接。",
                "Leave links and contact details out of your nickname.",
            )
            if channel == "nickname"
            else t(
                "相册名里请勿放联系方式或链接。",
                "Leave links and contact details out of the family name.",
            )
        )
    return value


class RecorderForm(forms.Form):
    nickname = forms.CharField(max_length=30)
    gender = forms.ChoiceField(choices=recorder.gender_choices, required=False)
    birth_decade = forms.ChoiceField(choices=recorder.decade_choices, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        suggestions = recorder.nickname_suggestions()
        if not self.is_bound and not self.initial.get("nickname"):
            self.initial = {**self.initial, "nickname": suggestions[0]}
        nickname = self.fields["nickname"]
        nickname.label = t("记录者昵称 · 公开", "Recorder’s nickname · public")
        nickname.widget.attrs.update(
            {
                "dir": "auto",
                "autocomplete": "off",
                "data-names": json.dumps(suggestions, ensure_ascii=False),
            }
        )
        nickname.help_text = t(
            "最多 30 字，可以自己改，也可以随机换一个。昵称会随采访指令一起复制。",
            "Type up to 30 characters or shuffle for another name. Your nickname is copied with the interview instructions.",
        )
        self.fields["gender"].label = t("性别 · 选填", "Gender · optional")
        self.fields["gender"].help_text = t(
            "性别会随采访指令一起复制，仅帮助 AI 理解亲属关系，不公开、不统计。",
            "Copied with the interview instructions only to help AI understand family relationships. Never displayed publicly or used in statistics.",
        )
        self.fields["birth_decade"].label = t("出生年代 · 选填", "Birth decade · optional")
        self.fields["birth_decade"].help_text = t(
            "出生年代会随采访指令一起复制，也用于代际统计，不公开个人出生年代。",
            "Copied with the interview instructions and used for generational statistics. Your birth decade is not shown publicly.",
        )

    def clean_nickname(self):
        return validate_public_name(self.cleaned_data["nickname"], "nickname")


class Signup(HomeLocation, RecorderForm, UserCreationForm):
    username = Address()
    code = forms.RegexField(
        r"^[0-9]{6}$",
        widget=forms.TextInput(
            attrs={"autocomplete": "one-time-code", "inputmode": "numeric", "maxlength": 6}
        ),
    )

    def clean_username(self):
        address = self.cleaned_data["username"]
        self.instance.email = address
        return account_key(address)

    def clean_code(self):
        code = self.cleaned_data["code"]
        address = self.instance.email
        if address and (not self.request or not verified(self.request, address, code)):
            raise ValidationError(
                t("验证码错误或已过期，请重新核对。", "Check the code or request a new one.")
            )
        return code

    def clean_family(self):
        return validate_public_name(self.cleaned_data["family"], "family")

    family = forms.CharField(max_length=60)
    authority = forms.BooleanField(label_suffix="")

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)
        self.order_fields(
            [
                "username",
                "code",
                "password1",
                "password2",
                "nickname",
                "gender",
                "birth_decade",
                "family",
                "country",
                "region",
                "authority",
            ]
        )
        self.fields["password2"].help_text = ""
        self.fields["username"].label = t("邮箱（不公开）", "Email (private)")
        self.fields["code"].label = t("邮箱验证码", "Email verification code")
        self.fields["username"].error_messages["unique"] = t(
            "该邮箱已注册，请登录。", "Email already registered. Please sign in."
        )
        self.fields["family"].label = t(
            "家庭相册名（公开署名）", "Family album name (public credit)"
        )
        self.fields["family"].widget.attrs["placeholder"] = t(
            "例如，小雨的家", "e.g. Grandma’s Table"
        )
        self.fields["authority"].label = format_html(
            '{} <a target="_blank" rel="noopener" href="/terms/">{}</a>',
            t(
                "我获授权管理相册，已阅读并同意",
                "My family authorized me to manage this album. I accept the",
            ),
            t("用户协议及隐私政策", "Terms and Privacy Policy"),
        )
        self.fields["authority"].help_text = t(
            "家庭所在地公开，用于展示、距离估算和后援会统计。",
            "Family location is public and used for distance estimates and fan club totals.",
        )


def places():
    return [("", "—"), *geography.choices()]


def validate_area(form, data):
    try:
        geography.apply(data)
    except ValueError:
        form.add_error(
            "region",
            t(
                "请从所选国家或地区的一级区划中选择。",
                "Choose a listed first-level region for this country or area.",
            ),
        )


PHOTO_PIXELS = 25_000_000
FALLBACK_WEBP_PIXELS = 8_000_000


@one_fallback_image
def photo(file):
    if settings.PHOTO_BUCKET:
        raise ValidationError(
            t("请开启脚本并重新选择照片", "Enable browser scripts and reselect your photo")
        )
    if file.size > 10_000_000:
        raise ValidationError(t("请选 10 MB 以内的照片", "Choose a photo under 10 MB"))
    try:
        with Image.open(file, formats=["JPEG", "PNG", "WEBP"]) as src:
            # WebP cannot use JPEG draft decoding. This limit applies only
            # to raw multipart fallback, never to browser-compressed photos.
            if src.format == "WEBP" and src.width * src.height > FALLBACK_WEBP_PIXELS:
                raise ValidationError(
                    t(
                        "请开启浏览器脚本，或改用 JPG、PNG 或 800 万像素以内的 WebP。",
                        "Enable JavaScript or use JPEG, PNG or a WebP up to 8 MP.",
                    )
                )
            if src.width * src.height > PHOTO_PIXELS:
                raise ValueError
            # Shrink before rotating to avoid multiple full-size decoded copies.
            if src.format == "JPEG":
                src.draft(None, (1440, 1440))
            if src.has_transparency_data:
                # Keep color-key transparency intact until compositing. Bound the
                # working set before expanding palette or alpha data.
                src.thumbnail((2880, 2880), Image.Resampling.NEAREST)
                rgba = src.convert("RGBA")
                flat = Image.new("RGB", rgba.size, "white")
                flat.paste(rgba, mask=rgba.getchannel("A"))
                del rgba
                flat.getexif()[274] = src.getexif().get(274, 1)
                flat.thumbnail((1440, 1440))
                img = ImageOps.exif_transpose(flat)
            else:
                src.thumbnail((1440, 1440))
                img = ImageOps.exif_transpose(src).convert("RGB")
            result = io.BytesIO()
            img.save(result, "JPEG", quality=88)
            return result.getvalue()
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError):
        raise ValidationError(
            t(
                "请选择 10 MB、2500 万像素以内的 JPG、PNG 或 WebP 照片。",
                "Choose JPG, PNG or WebP up to 10 MB and 25 MP.",
            )
        )


@one_fallback_image
def warm_print(data):
    img = Image.open(io.BytesIO(data)).convert("RGB")
    channels = [
        c.point(lambda v, bias=bias: v * 0.93 + bias) for c, bias in zip(img.split(), (13, 9, 5))
    ]
    grain = Image.frombytes("L", img.size, random.Random(0).randbytes(img.width * img.height))
    out = io.BytesIO()
    Image.blend(Image.merge("RGB", channels), grain.convert("RGB"), 0.026).save(
        out, "JPEG", quality=89
    )
    return out.getvalue()


class PhotoForm(forms.Form):
    image = forms.FileField(
        required=False, widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["image"].widget.attrs.update(
            {
                "data-clear": t("取消选图", "Clear selection"),
                "data-preview": t("上传前预览", "Photo preview"),
                "data-invalid": t(
                    "请选择 10 MB、2500 万像素以内的 JPG、PNG 或 WebP 照片。",
                    "Choose JPG, PNG or WebP up to 10 MB and 25 MP.",
                ),
            }
        )
        self.fields["image"].label = t("照片", "Photo")

    def clean_image(self):
        file = self.cleaned_data.get("image")
        key = self.data.get("photo_key")
        if key and file:
            raise ValidationError(t("请重新选图", "Reselect the photo"))
        if key:
            return key
        return photo(file) if file else None


fields = {
    "title": ("这道菜在家里叫什么？", "What do you call this dish at home?", 120),
    "cook": ("谁教你的？用家人认可的署名", "Who taught you? Use their preferred credit", 80),
    "pride": (
        "这道菜最让我骄傲的地方 · 公开前必填，亲手写一句",
        "What makes me proud of this dish · required to publish, in your own words",
        180,
    ),
    "story": ("家庭故事 · 可选，单独私藏", "Family story · optional, saved privately", 2000),
    "language": ("原话的语言代码，如 zh、en、fr", "Original language code, e.g. zh, en, fr", 35),
    "country": ("传承这道菜的家庭来自哪里？", "Where is the family tradition from?", 2),
    "region": ("省 / 州 / 一级行政区", "Province, state or first-level region", 80),
    "city": ("城市 · 可选", "City · optional", 60),
    "notes": ("补充说明", "Additional notes", 10000),
    "ingredients": (
        "每行一种食材 · 名称 | 用量 | 单位 | 家庭原话 | 依据（measured 或 estimated）",
        "One per line · ingredient | amount | unit | original words | basis (measured or estimated)",
        5000,
    ),
    "steps": ("每行一步，按顺序记下手上的动作", "Actions in order, one step per line", 10000),
    "cues": (
        "看到、闻到或摸到什么，就可以做下一步？",
        "What do they see, smell or feel before moving on?",
        3000,
    ),
    "tools": ("工具", "Kitchen tools", 2000),
    "conditions": ("制作条件", "Cooking conditions", 2000),
    "yield_text": ("份量", "How much did it make?", 200),
    "substitutes": ("家里换过哪些材料？", "Substitutions tried at home", 1000),
    "storage": ("家人怎么保存？", "How does the family store it?", 1000),
    "unknown": ("还有哪些疑问？下次见面再问", "Questions for the next visit", 2000),
}


class TaggedPhoto(PhotoForm):
    alignment = forms.ChoiceField(
        choices=Book.Alignment.choices, initial=Book.Alignment.GOOD, required=False
    )
    relation = forms.CharField(required=False, max_length=50, label_suffix="")
    festivals = forms.CharField(required=False, max_length=420)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["relation"].label = t("这位大厨是你的谁？", "Who is the cook to you?")
        self.fields["relation"].widget.attrs.update(
            {
                "data-roles": json.dumps(relationships.options(), ensure_ascii=False),
                "data-blank": "—",
                "data-custom": t("自定义称呼", "Custom name"),
            }
        )
        self.fields["festivals"].label = t(
            "节日或主题 · 多个用逗号隔开", "Festivals or topics · separate with commas"
        )
        self.fields["relation"].widget.attrs["placeholder"] = t(
            "平常怎么称呼这位大厨？", "What do you call them?"
        )
        self.fields["festivals"].widget.attrs["placeholder"] = t(
            "春节、中秋节…", "Lunar New Year, Christmas…"
        )

    def clean_festivals(self):
        from .vocabulary import split_tags

        tags = split_tags(self.cleaned_data["festivals"])
        if len(tags) > 8 or any(len(tag) > 50 for tag in tags):
            raise ValidationError(
                t("最多 8 个标签，每个 50 字以内。", "Up to 8 tags, 50 characters each.")
            )
        return tags

    def apply_tags(self, doc):
        for key in ("relation", "festivals"):
            if key in self.data:
                if self.cleaned_data[key]:
                    doc[key] = self.cleaned_data[key]
                else:
                    doc.pop(key, None)


class Recipe(TaggedPhoto):
    no_region = forms.BooleanField(required=False)
    warm = forms.BooleanField(required=False, initial=True)
    remove = forms.BooleanField(required=False)
    base = forms.IntegerField(widget=forms.HiddenInput, initial=0)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for k, (zh, en, n) in fields.items():
            self.fields[k] = forms.CharField(
                label=t(zh, en),
                max_length=n,
                required=k == "title",
                widget=forms.Textarea(attrs={"rows": 4 if k in ("steps", "ingredients") else 2})
                if n > 200
                else forms.TextInput,
            )
        self.fields["country"] = forms.ChoiceField(
            label=self.fields["country"].label, choices=places, required=False
        )
        self.fields["language"] = forms.RegexField(
            label=self.fields["language"].label,
            required=False,
            regex=r"^[a-zA-Z]{2,8}(-[a-zA-Z0-9]{1,8})*$",
            max_length=35,
        )
        self.fields["no_region"].label = t(
            "当地无适用一级行政区", "No applicable first-level region"
        )
        self.fields["warm"].label = t("暖色相纸", "Warm print")
        self.fields["remove"].label = t("此版不沿用旧照片", "Leave out previous photo")
        self.order_fields(
            [
                *list(fields)[:7],
                "relation",
                "festivals",
                "no_region",
                *list(fields)[7:],
                "alignment",
                "image",
                "warm",
                "remove",
                "base",
            ]
        )

    def clean(self):
        data = super().clean()
        validate_area(self, data)
        return data

    def clean_ingredients(self):
        lines = self.cleaned_data["ingredients"].splitlines()
        if len(lines) > 200 or any(
            not line.split("|")[0].strip()
            or len(line.split("|")) > len(measures.KEYS)
            or not measures.valid(measures.parse_row(line))
            or any(len(part.strip()) > 500 for part in line.split("|"))
            for line in lines
            if line.strip()
        ):
            raise ValidationError(
                t(
                    "请核对食材。原话另带参考值时，请写明用量、单位及实测或估算。最多 200 行，每项 500 字",
                    "Check name, amount, unit and measurement basis. Up to 200 rows, 500 characters per field.",
                )
            )
        return self.cleaned_data["ingredients"]

    def clean_steps(self):
        if len(self.cleaned_data["steps"].splitlines()) > 200:
            raise ValidationError(t("最多 200 步", "Up to 200 steps"))
        return self.cleaned_data["steps"]

    def document(self):
        d = {k: self.cleaned_data[k] for k in [*fields, "no_region"]}
        self.apply_tags(d)
        d["ingredients"] = [
            measures.parse_row(line) for line in d["ingredients"].splitlines() if line.strip()
        ]
        d["steps"] = [s.strip() for s in d["steps"].splitlines() if s.strip()]
        return d


def tag_values(doc):
    return {"relation": doc.get("relation", ""), "festivals": ", ".join(doc.get("festivals", []))}


def initial(doc):
    return {
        **doc,
        **tag_values(doc),
        "ingredients": "\n".join(
            " | ".join(i.get(k, "") for k in measures.KEYS).rstrip(" |") for i in doc["ingredients"]
        ),
        "steps": "\n".join(doc["steps"]),
    }


class NoteText(forms.CharField):
    """Keep pasted line breaks through preview, form submission and export."""

    def __init__(self, limit, *, rows=1, required=False):
        super().__init__(
            max_length=limit, required=required, widget=forms.Textarea(attrs={"rows": rows})
        )

    def to_python(self, value):
        # Browsers submit CRLF even when the original text had single LF.
        # Normalize before checking the protocol's character limit.
        return super().to_python(value).replace("\r\n", "\n").replace("\r", "\n")


class Reply(PhotoForm):
    kind = forms.ChoiceField()
    changes = NoteText(2000, rows=2)
    result = NoteText(3000, rows=3, required=True)
    source = NoteText(1000, rows=2)
    substitutions = NoteText(1000, rows=2)
    effect = NoteText(1000, rows=2)
    problems = NoteText(1000, rows=2)
    actual_yield = NoteText(80)
    comparable = forms.BooleanField(required=False)
    country = forms.ChoiceField(choices=places, required=False)
    region = forms.CharField(max_length=80, required=False)
    city = forms.CharField(max_length=60, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .practice import LABELS

        for key, labels in LABELS.items():
            self.fields[key].label = t(*labels)
        self.fields["kind"].choices = [
            ("", t("选一种来信", "Choose a letter type")),
            ("success", t("我做出来了", "I made it")),
            ("attempt", t("尝试记录", "Attempt")),
            ("issue", t("提问或纠错", "Clarification")),
            ("safety", t("食品安全提醒", "Safety concern")),
        ]
        for k, zh, en in [
            ("kind", "来信类型", "Letter type"),
            ("changes", "做法差异", "What changed"),
            ("result", "实际结果、心得或问题", "Result, reflections or question"),
            ("country", "复现地 · 自愿公开", "Where you tried it · optional"),
            ("region", "省 / 州 · 可选", "Region · optional"),
            ("city", "城市 · 可选", "City · optional"),
        ]:
            self.fields[k].label = t(zh, en)
        self.order_fields(
            [
                "kind",
                "changes",
                "result",
                "country",
                "region",
                "city",
                "image",
            ]
        )

    def clean(self):
        d = super().clean()
        validate_area(self, d)
        if (d.get("region") or d.get("city")) and not d.get("country"):
            self.add_error("country", t("请选择国家或地区", "Choose a country or territory"))
        return d


def spoken_languages():
    from django.conf.global_settings import LANGUAGES as catalog

    from .locales import LANGUAGES
    from .templatetags.words import language_name

    primary = [code.split("-")[0] for code, _ in LANGUAGES]
    others = [code for code, _ in catalog if code not in primary and "-" not in code]
    return [
        ("", "—"),
        *((code, language_name(code)) for code in primary + others),
    ]


class Review(TaggedPhoto):
    pride = NoteText(fields["pride"][2], rows=3)
    warm = forms.BooleanField(initial=True, required=False)
    remove = forms.BooleanField(required=False)

    def __init__(self, *args, recipe=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pride"].label = t(*fields["pride"][:2])
        self.fields["warm"].label = t("暖色相纸", "Warm print")
        self.fields["remove"].label = t("不沿用上一版照片", "Leave out the previous photo")
        self.order_fields(["pride", "image", "warm", "remove"])

        for key in ("image", "warm", "remove", "festivals"):
            self.fields[key].widget.attrs["form"] = "save"
        self.offer_missing(recipe)

    def offer_missing(self, recipe):
        # No account defaults, previous credits or guesses from the UI language.
        if not recipe:
            return
        for key, label in (("title", t("菜名", "Dish")), ("cook", t("家人署名", "Cook’s credit"))):
            if not recipe.get(key, "").strip():
                self.fields["missing_" + key] = forms.CharField(
                    label=label,
                    required=False,
                    max_length=fields[key][2],
                    widget=forms.TextInput(attrs={"dir": "auto", "autocomplete": "off"}),
                )
        if not recipe.get("language"):
            self.fields["missing_language"] = forms.ChoiceField(
                label=t("原话语言", "Original language"), required=False, choices=spoken_languages
            )

        if not recipe.get("country") or not (recipe.get("region") or recipe.get("no_region")):
            code = recipe.get("country", "")
            self.initial.update(country=code, region="", no_region=False)
            self.fields["country"] = forms.ChoiceField(
                choices=places,
                required=False,
                disabled=bool(code),
                label=t("国家或地区", "Country or territory"),
            )
            self.fields["region"] = forms.CharField(
                required=False, max_length=80, label=t("省或州", "Region")
            )
            self.fields["no_region"] = forms.BooleanField(
                required=False, label=t("当地没有对应的省或州", "No first-level region")
            )

    def clean(self):
        data = super().clean()
        if "country" not in data or "region" not in data:
            return data
        if not data["country"] and (data["region"] or data["no_region"]):
            self.add_error("country", t("请选择国家或地区", "Choose a country or territory"))
        elif data["country"]:
            try:
                geography.apply(data)
            except ValueError:
                self.add_error(
                    "region", t("请选择列表里的省或州。", "Choose a listed province or state.")
                )
        return data
