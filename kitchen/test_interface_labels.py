"""Keep the visible interface from silently falling back to English."""

import ast
from pathlib import Path

from django.conf import settings
from django.template.base import Lexer, TokenType
from django.test import SimpleTestCase
from django.utils.translation import override

from .forms import Recipe, fields
from .locales import LANGUAGES, READING


class InterfaceLabels(SimpleTestCase):
    def test_template_messages_have_every_translation(self):
        for path in (Path(settings.BASE_DIR) / "templates").rglob("*.html"):
            for token in Lexer(path.read_text(encoding="utf-8")).tokenize():
                if token.token_type != TokenType.BLOCK or not token.contents.startswith("say "):
                    continue
                with self.subTest(template=path.name, line=token.lineno):
                    _, zh, en, *_ = token.split_contents()
                    self.assertTrue(ast.literal_eval(zh).strip())
                    key = ast.literal_eval(en)
                    self.assertTrue(key.strip())
                    self.assertIn(key, READING)
                    for lang, _ in LANGUAGES[2:]:
                        self.assertTrue(READING[key][lang].strip(), (lang, key))

    def test_manual_form_uses_current_language(self):
        for lang, _ in LANGUAGES:
            with self.subTest(language=lang), override(lang):
                form = Recipe()
                for name, (zh, en, _) in fields.items():
                    expected = (
                        zh if lang == "zh-hans" else en if lang == "en" else READING[en][lang]
                    )
                    self.assertEqual(form.fields[name].label, expected)
