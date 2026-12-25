from django.conf import settings
from django.db import models


class Author(models.Model):
    """Автор книги: ФИО, опционально год рождения и биография.

    Закрывает пункт ТЗ «CRUD авторов» и используется в Book.authors (M2M).
    """

    first_name = models.CharField(max_length=100, verbose_name="Имя")
    last_name = models.CharField(max_length=100, verbose_name="Фамилия")
    birth_year = models.IntegerField(
        null=True,
        blank=True,
        verbose_name="Год рождения",
    )
    biography = models.TextField(blank=True, verbose_name="Биография")

    class Meta:
        verbose_name = "автор"
        verbose_name_plural = "авторы"
        ordering = ["last_name", "first_name"]

    def __str__(self) -> str:
        return f"{self.last_name} {self.first_name}"


class Book(models.Model):
    """Книга: название, авторы (M2M), жанр, опционально год и ISBN, счётчик доступных экземпляров.

    Закрывает пункты ТЗ «CRUD книг», «список книг», «поиск по названию/автору/жанру».
    Связь с авторами — M2M, т.к. у книги может быть несколько авторов и один автор пишет много книг.
    """

    title = models.CharField(max_length=255, verbose_name="Название")
    authors = models.ManyToManyField(
        Author,
        related_name="books",
        verbose_name="Авторы",
    )
    genre = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Жанр",
    )
    year = models.IntegerField(null=True, blank=True, verbose_name="Год издания")
    isbn = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        verbose_name="ISBN",
    )
    available_copies = models.PositiveIntegerField(
        default=1,
        verbose_name="Доступных экземпляров",
    )

    class Meta:
        verbose_name = "книга"
        verbose_name_plural = "книги"
        ordering = ["title"]

    def __str__(self) -> str:
        return self.title


class Loan(models.Model):
    """Журнал выдачи книги пользователю: кто, какую книгу и когда взял; дата возврата — nullable.

    Закрывает пункты ТЗ «запись выдачи и возврата». Книга выдана, пока returned_at пуст;
    возврат фиксируется установкой returned_at. Пользователь — стандартный User через AUTH_USER_MODEL.
    """

    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="loans",
        verbose_name="Книга",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="loans",
        verbose_name="Пользователь",
    )
    issued_at = models.DateField(auto_now_add=True, verbose_name="Дата выдачи")
    returned_at = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата возврата",
    )

    class Meta:
        verbose_name = "выдача"
        verbose_name_plural = "выдачи"
        ordering = ["-issued_at"]

    def __str__(self) -> str:
        return f"{self.book} → {self.user} ({self.issued_at})"

    @property
    def is_returned(self) -> bool:
        return self.returned_at is not None
