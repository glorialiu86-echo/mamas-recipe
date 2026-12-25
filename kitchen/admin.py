from django.contrib import admin

from .models import Book, LetterReport, Note, Report


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("id", "family", "public", "hidden")
    fields = ("hidden",)


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("id", "family", "page_id", "kind", "hidden")
    fields = ("hidden",)


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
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
