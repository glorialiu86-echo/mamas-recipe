from django.contrib import admin

from .models import Book, LetterReport, Note, Report, Steward


@admin.register(Steward)
class StewardAdmin(admin.ModelAdmin):
    list_display = ("user", "language", "expires")

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    has_add_permission = has_delete_permission = has_view_permission = has_change_permission


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("id", "family", "public", "hidden")
    fields = ("hidden",)


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("id", "family", "page_id", "kind", "hidden")
    fields = ("hidden",)

    def get_readonly_fields(self, request, obj=None):
        # Restoring a hidden note must use the case and author's re-share flow.
        return ("hidden",) if obj and obj.hidden else ()


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        return super().get_queryset(request).filter(kind="legacy")

    def has_add_permission(self, request):
        return False

    list_display = ("id", "book_id", "reason", "created", "resolved")
    readonly_fields = ("book", "reason", "created")


@admin.register(LetterReport)
class LetterReportAdmin(admin.ModelAdmin):
    list_display = ("id", "sender", "created", "resolved")
    fields = ("sender", "reported_body", "created", "resolved")
    readonly_fields = ("sender", "reported_body", "created")

    def has_add_permission(self, request):
        return False

    def sender(self, obj):
        return f"{obj.letter.sender} (#{obj.letter.sender_id})"

    def reported_body(self, obj):
        return obj.letter.body
