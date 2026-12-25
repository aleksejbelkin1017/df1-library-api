from apps.library.models import Author, Book, Loan
from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор для чтения/обновления данных пользователя."""

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_staff",
        )
        read_only_fields = ("id", "is_staff")


class RegisterSerializer(serializers.ModelSerializer):
    """Сериализатор для регистрации нового пользователя."""

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "password",
            "first_name",
            "last_name",
        )
        read_only_fields = ("id",)

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User.objects.create_user(password=password, **validated_data)
        return user


class AuthorSerializer(serializers.ModelSerializer):
    """Сериализатор для CRUD авторов."""

    class Meta:
        model = Author
        fields = (
            "id",
            "first_name",
            "last_name",
            "birth_year",
            "biography",
        )
        read_only_fields = ("id",)


class BookSerializer(serializers.ModelSerializer):
    """Сериализатор для CRUD книг.

    Запись M2M authors — по id авторов (PrimaryKeyRelatedField),
    чтение — вложенными объектами (authors_display).
    available_copies и id только для чтения: логика выдачи/возврата — Этап 5.
    """

    authors = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Author.objects.all(),
    )
    authors_display = AuthorSerializer(
        source="authors",
        many=True,
        read_only=True,
    )

    class Meta:
        model = Book
        fields = (
            "id",
            "title",
            "authors",
            "authors_display",
            "genre",
            "year",
            "isbn",
            "available_copies",
        )
        read_only_fields = ("id", "available_copies")


class LoanSerializer(serializers.ModelSerializer):
    """Сериализатор для выдачи и возврата книг.

    book — по id (PrimaryKeyRelatedField), book_title — только чтение,
    подтягивается из book.title через source. Поля user/issued_at/
    returned_at/is_returned выставляются логикой (perform_create и
    action return_book), поэтому только для чтения.
    """

    book = serializers.PrimaryKeyRelatedField(queryset=Book.objects.all())
    book_title = serializers.CharField(source="book.title", read_only=True)
    is_returned = serializers.BooleanField(read_only=True)

    class Meta:
        model = Loan
        fields = (
            "id",
            "book",
            "book_title",
            "user",
            "issued_at",
            "returned_at",
            "is_returned",
        )
        read_only_fields = ("user", "issued_at", "returned_at", "is_returned")

    def create(self, validated_data):
        """Атомарно списывает экземпляр книги и создаёт выдачу."""
        book = validated_data.pop("book")
        with transaction.atomic():
            locked_book = Book.objects.select_for_update().get(pk=book.pk)
            if locked_book.available_copies <= 0:
                raise serializers.ValidationError(
                    {"book": "Нет доступных экземпляров книги для выдачи."}
                )
            locked_book.available_copies -= 1
            locked_book.save(update_fields=("available_copies",))
            return Loan.objects.create(book=locked_book, **validated_data)
