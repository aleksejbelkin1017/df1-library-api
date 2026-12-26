"""Регистрация доменных моделей приложения library в админке Django.

Настраивает отображение Author, Book и Loan: списки, фильтры, поиск
и виджеты для связей, чтобы моделями можно было управлять через UI.
"""

from django.contrib import admin

from .models import Author, Book, Loan


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    """Админка авторов: список с ФИО и годом рождения, поиск и фильтр по году."""

    list_display = ("last_name", "first_name", "birth_year")
    search_fields = ("last_name", "first_name")
    list_filter = ("birth_year",)


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    """Админка книг: список с жанром/годом/экземплярами, поиск, фильтры и удобный выбор авторов (M2M)."""

    list_display = ("title", "genre", "year", "available_copies")
    search_fields = ("title", "genre", "isbn")
    list_filter = ("genre", "year")
    filter_horizontal = ("authors",)


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    """Админка журнала выдач: книга, пользователь, даты выдачи и возврата, колонка статуса."""

    list_display = ("book", "user", "issued_at", "returned_at", "is_returned")
    search_fields = ("book__title", "user__username")
    list_filter = ("issued_at", "returned_at")
    autocomplete_fields = ("book", "user")

    @admin.display(boolean=True, description="Возвращена")
    def is_returned(self, obj: Loan) -> bool:
        """Булева колонка статуса: True, если дата возврата установлена."""
        return obj.is_returned
