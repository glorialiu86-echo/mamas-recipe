from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from django.test import Client, override_settings
from playwright.sync_api import expect, sync_playwright

from .email_login import account_key
from .models import Family


@override_settings(
    SIGNUP_MAIL_SOCKET="", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class DeleteJourney(StaticLiveServerTestCase):
    def test_delete(self):
        cache.clear()
        address = "family@example.org"
        manager = User.objects.create_user(account_key(address), email=address)
        family = Family.objects.create(name="测试家庭", manager=manager)
        client = Client()
        client.force_login(manager)
        recipes = {}
        for public in (False, True):
            book = family.books.create(public=public)
            recipe = book.pages.create(
                number=1,
                approved=public,
                doc=dict(
                    title="番茄炒蛋",
                    cook="妈妈" if public else "",
                    language="zh",
                    ingredients=[],
                    steps=[],
                    pride="",
                    country="CN",
                ),
            )
            recipes[public] = recipe
        with sync_playwright() as pw:
            for engine, public, width in [(pw.webkit, False, 375), (pw.chromium, True, 1280)]:
                with engine.launch() as browser:
                    recipe = recipes[public]
                    tab = browser.new_page(
                        viewport=dict(width=width, height=800), is_mobile=not public, locale="zh-CN"
                    )
                    tab.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    tab.set_default_timeout(3500)
                    tab.goto(self.live_server_url + family.get_absolute_url())
                    tab.locator(f'a[href="{recipe.get_absolute_url()}"]').first.click()
                    tab.get_by_text("删除菜谱", exact=True).click()
                    expect(tab.locator("input[name=email]")).not_to_be_checked()
                    self.assertTrue(
                        tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    )
                    tab.get_by_text("取消", exact=True).click()
                    tab.get_by_text("删除菜谱", exact=True).click()
                    with tab.expect_download() as download:
                        tab.locator("button[name=download]").click()
                    self.assertTrue(download.value.path().read_bytes().startswith(b"PK"))
                    if public:
                        tab.locator("input[name=email]").check()
                    tab.get_by_text("永久删除", exact=True).click()
                    expect(tab).to_have_url(self.live_server_url + family.get_absolute_url())
                    expect(tab.locator(f'a[href="{recipe.get_absolute_url()}"]')).to_have_count(0)
                    self.assertEqual(
                        tab.goto(self.live_server_url + recipe.get_absolute_url()).status, 404
                    )
