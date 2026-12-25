from django.contrib import admin

from .models import Book, Note, Report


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
