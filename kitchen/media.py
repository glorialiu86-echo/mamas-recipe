"""Independent private image objects. Only the final database reference is public-facing."""

import hashlib
import io
import json
import shutil
from datetime import timedelta
from functools import wraps
from threading import Lock
from uuid import UUID, uuid4

from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.db import transaction
from django.db.models import Sum
from django.http import Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from PIL import Image

from . import cover_cache
from .models import Portrait, Report
from .photo_socket import LIMITS, PhotoSocket, client
from .templatetags.words import say as t

WINDOW = timedelta(minutes=15)


def path(key, part, folder="photos"):
    return f"{folder}/{key[:2]}/{key}/{part}.jpg"


def local():
    return FileSystemStorage(
        location=settings.PHOTO_ROOT, file_permissions_mode=0o600, directory_permissions_mode=0o700
    )


def s3():
    if settings.PHOTO_SOCKET:
        return PhotoSocket(settings.PHOTO_SOCKET)
    return client(
        settings.PHOTO_ENDPOINT,
        settings.PHOTO_REGION,
        settings.PHOTO_STYLE,
        settings.PHOTO_ACCESS_KEY,
        settings.PHOTO_SECRET_KEY,
    )


def encode(image, part):
    side, cap = LIMITS[part]
    im = image.convert("RGB")
    im.thumbnail((side, side))
    for quality in (84, 74, 64, 50, 38):
        out = io.BytesIO()
        im.save(out, "JPEG", quality=quality)
        if out.tell() <= cap:
            return out.getvalue()
    raise ValidationError(t("请换一张较小的照片", "Choose a smaller photo"))


# The small-host configuration uses one threaded worker. Only serialize
# fallback pixel work, never database, storage or signed upload operations.
_fallback_lock = Lock()


def one_fallback_image(process):
    @wraps(process)
    def run(*args, **kwargs):
        with _fallback_lock:
            return process(*args, **kwargs)

    return run


@one_fallback_image
def variants(data, warm=None):
    base = Image.open(io.BytesIO(data))
    result = {"base": encode(base, "base"), "thumb": encode(base, "thumb")}
    if warm:
        result["warm"] = encode(Image.open(io.BytesIO(warm)), "warm")
    return result


def put_local(key, parts):
    disk = local()
    written = []
    try:
        for name, body in parts.items():
            target = path(key, name)
            saved = disk.save(target, ContentFile(body))
            written.append(saved)
            if saved != target:
                raise ValueError("Duplicate object name")
    except (ValueError, OSError):
        # A partial batch must not block the next attempt or leave suffixed
        # duplicate files outside the normal cleanup inventory.
        for name in written:
            disk.delete(name)
        raise


def reserve(family, sizes, upload_id=None):
    if not isinstance(sizes, dict) or not {"base", "thumb"} <= set(sizes) <= set(LIMITS):
        raise ValueError
    if not all(type(v) is int and 0 < v <= LIMITS[k][1] for k, v in sizes.items()):
        raise ValueError
    if not settings.PHOTO_BUCKET:
        root = settings.PHOTO_ROOT
        while not root.exists():
            root = root.parent
        if shutil.disk_usage(root).free < settings.PHOTO_MIN_FREE + sum(sizes.values()):
            raise ValidationError(t("相册空间不足", "Album storage low"))
    with transaction.atomic():
        if upload_id:
            prior = Portrait.objects.filter(upload_id=upload_id).first()
            if prior:
                if (
                    prior.family_id != family.pk
                    or prior.sizes != sizes
                    or prior.created < timezone.now() - WINDOW
                    or prior.state not in ("pending", "ready")
                ):
                    raise ValueError
                return prior
        qs = Portrait.objects.filter(family=family)
        if (
            qs.filter(created__gte=timezone.now() - timedelta(days=1)).count()
            >= settings.PHOTO_DAILY
        ):
            raise ValidationError(t("今天的照片额度已用完", "Daily photo allowance reached"))
        if (qs.aggregate(n=Sum("byte_size"))["n"] or 0) + sum(sizes.values()) > settings.PHOTO_CAP:
            raise ValidationError(t("相册已达到容量上限", "Album storage limit reached"))
        used = Portrait.objects.aggregate(n=Sum("byte_size"))["n"] or 0
        if used + sum(sizes.values()) > settings.PHOTO_PROJECT_CAP:
            raise ValidationError(t("相册空间不足", "Album storage low"))
        return Portrait.objects.create(
            family=family,
            key=uuid4().hex,
            upload_id=upload_id,
            state="pending",
            sizes=sizes,
            byte_size=sum(sizes.values()),
        )


def prohibited(*digests):
    known = {d for d in digests if d}
    return bool(known and Report.objects.filter(prohibited_digest__in=known).exists())


def check_bytes(*bodies):
    if prohibited(*(hashlib.sha256(body).hexdigest() for body in bodies)):
        raise ValidationError(
            t("这张照片无法保存，请换一张。", "This photo cannot be saved. Choose another.")
        )


def fallback(family, data, warm):
    # Only private disk mode accepts a legacy multipart upload.
    if settings.PHOTO_BUCKET:
        raise ValidationError(
            t("请开启浏览器脚本后重新选图", "Enable browser scripts and reselect your photo")
        )
    parts = variants(data, warm)
    check_bytes(data, *parts.values())
    image = reserve(family, {k: len(v) for k, v in parts.items()})
    put_local(image.key, parts)
    image.state = "claimed"
    image.checksum = hashlib.sha256(parts["base"]).hexdigest()
    image.save(update_fields=["state", "checksum"])
    return image


def claim(family, key):
    qs = Portrait.objects.filter(
        family=family, key=key, state="ready", created__gte=timezone.now() - WINDOW
    )
    if (
        not key
        or prohibited(qs.values_list("checksum", flat=True).first())
        or qs.update(state="claimed") != 1
    ):
        raise ValidationError(t("照片已失效，请重新选图", "Please reselect the expired photo"))
    return Portrait.objects.get(key=key)


def validate_jpeg(data, part):
    # Browser canvas output must be a JPEG of bounded dimensions without EXIF.
    try:
        with Image.open(io.BytesIO(data), formats=["JPEG"]) as im:
            if (
                not data.endswith(b"\xff\xd9")
                or max(im.size) > LIMITS[part][0]
                or (part == "mask" and im.size != (192, 192))
                or "exif" in im.info
                or "comment" in im.info
                or "photoshop" in im.info
            ):
                raise ValueError
            im.load()
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError from exc


def promote(obj, files):
    bucket = settings.PHOTO_BUCKET
    direct = bucket and not settings.PHOTO_RELAY
    parts = {}
    for part, size in obj.sizes.items():
        if direct:
            tmp = path(obj.key, part, "incoming")
            response = s3().get_object(Bucket=bucket, Key=tmp, Range=f"bytes=0-{size - 1}")
            with response["Body"] as stream:
                body = stream.read(size + 1)
            if response["ContentType"] != "image/jpeg" or response.get("ContentRange", "").split(
                "/"
            )[-1] != str(size):
                raise ValueError
            if len(body) != size:
                raise ValueError
            validate_jpeg(body, part)
            check_bytes(body)
            # Freeze exactly the checked staging object. A reused PUT URL can
            # never mutate a published key, including during a visibility change.
            s3().copy_object(
                Bucket=bucket,
                Key=path(obj.key, part),
                CopySource={"Bucket": bucket, "Key": tmp},
                CopySourceIfMatch=response["ETag"],
                MetadataDirective="REPLACE",
                ContentType="image/jpeg",
                CacheControl="private, no-store",
            )
        else:
            f = files.get(part)
            if not f or f.size != size:
                raise ValueError
            body = f.read()
            validate_jpeg(body, part)
            check_bytes(body)
            parts[part] = body
        if part == "base":
            checksum = hashlib.sha256(body).hexdigest()
    if not bucket:
        put_local(obj.key, parts)
    elif settings.PHOTO_RELAY:
        # Validate the whole multipart batch before writing any final object.
        # A failed batch stays unclaimed and retries overwrite the same keys.
        for part, body in parts.items():
            s3().put_object(
                Bucket=bucket,
                Key=path(obj.key, part),
                Body=body,
                ContentType="image/jpeg",
                CacheControl="private, no-store",
            )
    return checksum


@require_POST
@login_required
def upload(request):
    family = getattr(request.user, "family", None)
    if not family:
        return JsonResponse({"error": "Forbidden"}, status=403)
    try:
        if "sizes" in request.POST:
            nonce = request.POST.get("upload_id")
            obj = reserve(family, json.loads(request.POST["sizes"]), UUID(nonce) if nonce else None)
            if obj.state == "ready":
                return JsonResponse({"ready": True, "key": obj.key})
            urls = {}
            if settings.PHOTO_BUCKET and not settings.PHOTO_RELAY:
                for name, size in obj.sizes.items():
                    urls[name] = s3().generate_presigned_url(
                        "put_object",
                        Params=dict(
                            Bucket=settings.PHOTO_BUCKET,
                            Key=path(obj.key, name, "incoming"),
                            ContentType="image/jpeg",
                            ContentLength=size,
                        ),
                        ExpiresIn=180,
                    )
            return JsonResponse({"key": obj.key, "urls": urls})
        key = request.POST.get("key", "")
        qs = Portrait.objects.filter(key=key, family=family, created__gte=timezone.now() - WINDOW)
        if not key or qs.filter(state="pending").update(state="checking") != 1:
            if key and qs.filter(state="ready").exists():
                return JsonResponse({"ready": True})
            raise ValueError
        try:
            checksum = promote(qs.get(), request.FILES)
        except ValidationError as exc:
            qs.filter(state="checking").update(state="pending")
            return JsonResponse({"error": exc.messages[0]}, status=400)
        except (ClientError, BotoCoreError, OSError, ValueError):
            # A retry must still pass every size, type and metadata check.
            qs.filter(state="checking").update(state="pending")
            raise
        qs.update(state="ready", checksum=checksum)
        return JsonResponse({"ready": True})
    except ValidationError as exc:
        return JsonResponse({"error": exc.messages[0]}, status=429)
    except (ClientError, BotoCoreError):
        return JsonResponse(
            {"error": t("存储暂时不可用，请重试", "Storage unavailable. Retry later.")}, status=502
        )
    except (ValueError, OSError, RecursionError):
        return JsonResponse(
            {"error": t("图片不符合要求，请重新选择", "Invalid photo. Choose another image.")},
            status=400,
        )


def retire_unused(photo):
    retire_photos([photo.pk])


@transaction.atomic
def retire_photos(ids):
    unused = Portrait.objects.filter(pk__in=ids, page=None, note=None, memory=None)
    keys = list(unused.exclude(key=None).values_list("key", flat=True))
    unused.update(state="retired")
    for key in keys:
        transaction.on_commit(lambda key=key: cover_cache.discard(key), robust=True)


def serve(request, photo, *, warm=False, download=False, public=False, evidence=False):
    if photo is None or photo.state != "claimed" or (not evidence and prohibited(photo.checksum)):
        raise Http404
    part = "warm" if warm and "warm" in photo.sizes else "base"
    if not download and request.GET.get("mask") == "1":
        if "mask" not in photo.sizes:
            raise Http404
        part = "mask"
    elif not download and request.GET.get("thumb") == "1":
        part = "thumb"
    if not download and part != "mask" and request.GET.get("cover") == "1" and "mask" in photo.sizes:
        comic = cover_cache.response(photo, part)
        if comic is not None:
            return comic
    name = path(photo.key, part)
    if settings.PHOTO_BUCKET and not settings.PHOTO_RELAY:
        params = dict(Bucket=settings.PHOTO_BUCKET, Key=name)
        if download:
            params["ResponseContentDisposition"] = 'attachment; filename="family.jpg"'
        if public and not download:
            params["ResponseCacheControl"] = "private, max-age=30, must-revalidate"
        return HttpResponseRedirect(
            s3().generate_presigned_url("get_object", Params=params, ExpiresIn=60)
        )
    if settings.PHOTO_BUCKET:
        size = photo.sizes.get(part)
        if type(size) is not int or not 0 < size <= LIMITS[part][1]:
            raise Http404
        try:
            obj = s3().get_object(Bucket=settings.PHOTO_BUCKET, Key=name)
            with obj["Body"] as stream:
                if obj["ContentType"] != "image/jpeg" or obj["ContentLength"] != size:
                    raise Http404
                data = stream.read(size + 1)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in ("NoSuchKey", "404"):
                raise Http404 from exc
            return HttpResponse(status=502)
        except (BotoCoreError, OSError):
            return HttpResponse(status=502)
        if len(data) != size:
            return HttpResponse(status=502)
    else:
        try:
            with local().open(name, "rb") as f:
                data = f.read()
        except FileNotFoundError:
            raise Http404
    response = HttpResponse(data, content_type="image/jpeg")
    if download:
        response["Content-Disposition"] = 'attachment; filename="family.jpg"'
    elif public and not settings.PHOTO_BUCKET:
        response["Cache-Control"] = "private, max-age=60, must-revalidate"
    return response
