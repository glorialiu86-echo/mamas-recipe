from django.conf import settings
from django.contrib import admin
from django.contrib.auth import views as auth
from django.http import FileResponse, JsonResponse
from django.urls import path
from django.views.generic import TemplateView

from kitchen import (
    archive,
    community,
    covers,
    deletion,
    indexing,
    interview_v2,
    mail,
    media,
    memories,
    places,
    practice,
    protocol,
    recipe_email,
    search,
    tribute,
)
from kitchen import views as k
from kitchen.email_login import SignIn, send_code
from kitchen.language import set_language
from kitchen.models import TERMS_VERSION


def favicon(request):
    return FileResponse(
        (settings.BASE_DIR / "static/favicon.ico").open("rb"), content_type="image/x-icon"
    )


item = "r/<int:pk>/v/<int:v>/"
urlpatterns = [
    path("robots.txt", indexing.robots),
    path("sitemap.xml", indexing.sitemap, name="sitemap"),
    path("favicon.ico", favicon),
    path(
        "terms/",
        TemplateView.as_view(
            template_name="terms.html",
            extra_context={
                "version": TERMS_VERSION,
                "photo_region": {
                    "mamas-recipe-media-sg": "SG",
                    "mamas-recipe-media-cn": "CN",
                }.get(settings.PHOTO_BUCKET),
            },
        ),
    ),
    path("regions/", places.options),
    path("community/receipts/", community.receipts),
    path("community/", community.desk),
    path("community/case/<int:pk>/", community.decide),
    path("community/case/<int:pk>/photo/", community.evidence),
    path("community/block/<int:pk>/", community.block),
    path("community/report/<str:kind>/<int:pk>/", community.report),
    path("photos/upload/", media.upload),
    path("admin/", admin.site.urls),
    path("", k.shelf, name="home"),
    path("cards/translation/", covers.updates),
    path("search/", search.explore, name="search"),
    path("language/", set_language),
    path("signup/", k.signup),
    path("signup/code/", send_code),
    path("login/", auth.LoginView.as_view(template_name="form.html", authentication_form=SignIn)),
    path("logout/", auth.LogoutView.as_view()),
    path("inbox/", mail.inbox, name="inbox"),
    path("inbox/<int:pk>/", mail.correspondence, name="correspondence"),
    path(item + "request/", mail.invite, name="invite"),
    path("r/<int:pk>/memories/", memories.album, name="memories"),
    path("memory/<int:pk>/", memories.show, name="memory"),
    path("memory/<int:pk>/image/", memories.image),
    path("memory/<int:pk>/change/", memories.change),
    path("memory/<int:pk>/languages/", k.story_languages),
    path("mine/", k.mine, name="mine"),
    path("mine/account/", k.account, name="account"),
    path("mine/recorder/", k.save_recorder, name="save-recorder"),
    path("mine/settings/", k.album_settings, name="album-settings"),
    path("mine/settings/ai-training/", k.ai_training, name="ai-training"),
    path("inbox/sent/", k.sent_letters, name="sent-letters"),
    path("mine/archive/", archive.download, name="family-archive"),
    path("mine/stars/", k.collection, name="favorites"),
    path("mine/agreements/", k.collection, {"agreements": True}, name="agreements"),
    path("mine/letters/<int:pk>/remove/", k.remove_sent_letter, name="remove-sent-letter"),
    path("mine/preferences/", k.preferences),
    path("mine/location/", k.home_location),
    path("family/<int:pk>/", k.shelf, name="family"),
    path("family/<int:pk>/honors/", k.honor),
    path("recreation/<int:pk>/", k.recreation, name="recreation"),
    path(item + "thanks/", tribute.show, name="tribute"),
    path(item + "thanks/setup/", tribute.setup),
    path(item + "card/", k.honor),
    path("spring/", TemplateView.as_view(template_name="spring.html")),
    path("start/", k.start),
    path("start/keep/", k.keep_preview),
    path("record/", k.edit),
    path("record/resume/", k.resume_login),
    path("fork/<int:fork>/", k.edit),
    path("r/<int:pk>/", k.detail, name="book"),
    path("r/<int:pk>/delete/", deletion.remove, name="delete-recipe"),
    path("r/<int:pk>/edit/", k.edit),
    path("r/<int:pk>/merge/<int:proposal>/", k.edit),
    path("r/<int:pk>/report/", k.report),
    path(item, k.detail, name="page"),
    path(item + "languages/", k.languages),
    path(item + "celebrate/", k.celebrate, name="celebrate"),
    path(item + "action/", k.action),
    path(item + "picture/", k.picture),
    path(item + "original/", k.picture, {"original": True}),
    path(item + "picture/<int:n>/", k.picture),
    path(item + "export/", k.export),
    path(item + "email/", recipe_email.send, name="email-recipe"),
    path("schema.json", lambda r: JsonResponse(protocol.schema)),
    path("interview-v2.schema.json", lambda r: JsonResponse(interview_v2.SCHEMA)),
    path("interview.schema.json", lambda r: JsonResponse(protocol.intake)),
    path("recreation.schema.json", lambda r: JsonResponse(practice.RECREATION)),
    path("about/", TemplateView.as_view(template_name="about.html"), name="about"),
]
