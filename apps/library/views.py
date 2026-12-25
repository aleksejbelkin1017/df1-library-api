from django.db import transaction
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response

from rest_framework import viewsets

from .models import Author, Book, Loan
from .permissions import IsAdminOrReadOnly
from .serializers import (
    AuthorSerializer,
    BookSerializer,
    LoanSerializer,
    RegisterSerializer,
    UserSerializer,
)
from django.contrib.auth import get_user_model
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated, IsAuthenticatedOrReadOnly

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """Регистрация нового пользователя. Доступна всем."""

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = (AllowAny,)


class MeView(generics.RetrieveUpdateAPIView):
    """Текущий пользователь: чтение и обновление своих данных."""

    serializer_class = UserSerializer
    permission_classes = (IsAuthenticated,)

    def get_object(self):
        return self.request.user


class UserListView(generics.ListAPIView):
    """Список пользователей. Доступен только администраторам."""

    queryset = User.objects.all().order_by("id")
    serializer_class = UserSerializer
    permission_classes = (IsAdminUser,)


class AuthorViewSet(viewsets.ModelViewSet):
    """CRUD авторов. Чтение — всем, изменения — администраторам."""

    queryset = Author.objects.all().order_by("id")
    serializer_class = AuthorSerializer
    permission_classes = (IsAdminOrReadOnly,)
    search_fields = ("last_name", "first_name")
    ordering_fields = ("last_name", "first_name", "birth_year")


class BookViewSet(viewsets.ModelViewSet):
    """CRUD книг. Чтение — всем, изменения — администраторам.

    prefetch_related("authors") снимает N+1 при выводе вложенных авторов.
    Фильтрация по genre/year/authors, поиск по title/genre/авторам,
    сортировка по title/year.
    """

    queryset = Book.objects.all().prefetch_related("authors").order_by("id")
    serializer_class = BookSerializer
    permission_classes = (IsAdminOrReadOnly,)
    filterset_fields = ("genre", "year", "authors")
    search_fields = ("title", "genre", "authors__last_name", "authors__first_name")
    ordering_fields = ("title", "year")


class LoanViewSet(viewsets.ModelViewSet):
    """ViewSet для выдачи и возврата книг.

    Администратор видит все выдачи, обычный пользователь — только свои.
    Создание: user берётся из request.user (perform_create),
    issued_at ставится auto_now_add, returned_at выставляется action return_book.
    Редактирование/удаление — только администратору.
    """

    queryset = Loan.objects.select_related("book", "user").all()
    serializer_class = LoanSerializer
    filterset_fields = ("book", "user", "returned_at")
    search_fields = ("book__title", "user__username")
    ordering_fields = ("issued_at", "returned_at")

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)

    def get_permissions(self):
        if self.action in ("update", "partial_update", "destroy"):
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="return")
    def return_book(self, request, pk=None):
        """Возврат книги: атомарно увеличивает available_copies."""
        loan = self.get_object()
        if loan.returned_at is not None:
            return Response(
                {"detail": "Книга уже возвращена."},
                status=400,
            )
        with transaction.atomic():
            book = Book.objects.select_for_update().get(pk=loan.book_id)
            loan.returned_at = timezone.now().date()
            loan.save(update_fields=("returned_at",))
            book.available_copies += 1
            book.save(update_fields=("available_copies",))
        return Response(self.get_serializer(loan).data)
