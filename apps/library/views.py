from rest_framework import viewsets

from .models import Author, Book
from .permissions import IsAdminOrReadOnly
from .serializers import (
    AuthorSerializer,
    BookSerializer,
    RegisterSerializer,
    UserSerializer,
)
from django.contrib.auth import get_user_model
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated

from .serializers import RegisterSerializer, UserSerializer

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
