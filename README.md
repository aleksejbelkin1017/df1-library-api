# DF1 Library API

REST API для управления библиотекой: авторы, книги, пользователи, выдача и возврат книг.

## Стек
- Python 3.13, Django, Django REST Framework
- PostgreSQL
- Poetry
- Docker, Docker Compose
- OpenAPI (`drf-spectacular`)
- PEP8 (`flake8`, `black`, `isort`)

## Быстрый старт (Docker Compose)

1. Скопируй `.env.example` в `.env` и при необходимости поменяй значения:
   ```bash
   cp .env.example .env
   ```

2. Собери и запусти контейнеры:
   ```bash
   docker compose up -d --build
   ```

3. Примени миграции:
   ```bash
   docker compose exec web python manage.py migrate
   ```

4. Создай суперпользователя (для админ-действий):
   ```bash
   docker compose exec web python manage.py createsuperuser
   ```

5. Проверь, что API поднялся:
   ```bash
   curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/api/
   ```
   Ожидаемо `200`.

### Тестовые пользователи (dev-окружение)
- `admin` — `is_staff=True`, роль администратора; пароль `admin12345`
- `testuser` — обычный пользователь; пароль `testpass123`, email `test@example.com`

> Пароли только для локальной разработки/демонстрации; в проде — через `createsuperuser` и `.env`.

## Документация API (OpenAPI)

Схема строится через `drf-spectacular` (`DEFAULT_SCHEMA_CLASS` и `SPECTACULAR_SETTINGS` в `config/settings.py`).

| URL | Что отдаёт |
|---|---|
| `GET /api/schema/` | OpenAPI-схема (YAML) |
| `GET /api/docs/` | Swagger UI — интерактивная документация, можно отправлять запросы |
| `GET /api/docs/redoc/` | ReDoc — читаемая документация |

Генерация схемы в файл (при необходимости):
```bash
docker compose exec web python manage.py spectacular --file schema.yml
```

`schema.yml` — артефакт, не коммитится (в `.gitignore`).

## Эндпоинты

### Авторы
- `GET/POST /api/authors/`, `GET/PATCH/PUT/DELETE /api/authors/{id}/`
- Поиск: `?search=`, сортировка: `?ordering=`, пагинация: `?page=` (PAGE_SIZE=10)
- Права: чтение — всем, изменения — администратору (`IsAdminOrReadOnly`)

### Книги
- `GET/POST /api/books/`, `GET/PATCH/PUT/DELETE /api/books/{id}/`
- Фильтр: `?genre=&year=&authors=`, поиск: `?search=`, сортировка: `?ordering=`, пагинация: `?page=`
- Права: чтение — всем, изменения — администратору (`IsAdminOrReadOnly`)

### Пользователи
- `POST /api/auth/register/` — регистрация
- `POST /api/token/` — получить пару `access`/`refresh` (JWT)
- `POST /api/token/refresh/` — обновить `access` по `refresh`
- `GET /api/users/` — список пользователей (админ)
- `GET/PUT/PATCH /api/users/me/` — профиль текущего пользователя

### Выдачи (`loans`)
- `GET/POST /api/loans/`, `GET/PUT/PATCH/DELETE /api/loans/{id}/`
- `POST /api/loans/{id}/return/` — возврат книги (устанавливает `returned_at`, увеличивает `available_copies`)
- Фильтр: `?book=&user=&returned_at=`, поиск: `?search=`, сортировка: `?ordering=`, пагинация: `?page=`
- Права:
  - `list/retrieve/create/return` — `IsAuthenticated` (обычный пользователь видит только свои выдачи)
  - `update/partial_update/destroy` — `IsAdminUser`

## Тестирование (curl)

Базовый URL: `http://localhost:8000`.

### 1. JWT-токен администратора

```bash
curl -s -X POST http://localhost:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"<admin-password>"}'
```

### 2. Матрица доступов (IsAdminOrReadOnly + JWTAuthentication)

| Сценарий | Запрос | Ожидаемо |
|---|---|---|
| Чтение без токена | `GET /api/authors/` | `200` |
| Создание без токена | `POST /api/authors/` | `401` |
| Создание обычным пользователем | `POST /api/authors/` (Bearer testuser) | `403` |
| Создание админом | `POST /api/authors/` (Bearer admin) | `201` |

```bash
curl -s -o /dev/null -w "GET no auth: %{http_code}\n" http://localhost:8000/api/authors/
curl -s -o /dev/null -w "POST no auth: %{http_code}\n" -X POST http://localhost:8000/api/authors/ -H "Content-Type: application/json" -d '{"first_name":"Test","last_name":"NoAuth"}'
curl -s -o /dev/null -w "POST admin: %{http_code}\n" -X POST http://localhost:8000/api/authors/ -H "Authorization: Bearer $ADMIN_TOKEN" -H "Content-Type: application/json" -d '{"first_name":"Лев","last_name":"Толстой","birth_year":1828,"biography":"Русский писатель"}'
```

### 3. Создание книги с M2M authors

```bash
curl -s -X POST http://localhost:8000/api/books/ \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Война и мир","authors":[1],"genre":"роман-эпопея","year":1869,"isbn":"978-5-17-118934-0","available_copies":1}'
```

В ответе: `"authors":[1]` и вложенный `"authors_display":[{...}]`.

### 4. Поиск, фильтр, сортировка

```bash
curl -s "http://localhost:8000/api/books/?search=Толстой"
curl -s "http://localhost:8000/api/books/?genre=роман-эпопея&year=1869"
curl -s "http://localhost:8000/api/books/?ordering=title"
```

### 5. Пагинация

`GET /api/books/` возвращает конверт `{"count": N, "next": ..., "previous": ..., "results": [...]}` при `PAGE_SIZE=10`.

### 6. PATCH и DELETE (админ)

```bash
curl -s -X PATCH http://localhost:8000/api/authors/1/ \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"biography":"Русский писатель, мыслитель"}'

curl -s -o /dev/null -w "DELETE: %{http_code}\n" -X DELETE http://localhost:8000/api/authors/<id>/ \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

Ожидаемо: `PATCH → 200`, `DELETE → 204`.

### 7. Выдача и возврат книг (loans)

Токены администратора и обычного пользователя:

```bash
API=http://localhost:8000/api
ADMIN_TOKEN=$(curl -s -X POST $API/token/ -H "Content-Type: application/json" -d '{"username":"admin","password":"<admin-password>"}' | python -c "import sys,json;print(json.load(sys.stdin)['access'])")
TEST_TOKEN=$(curl -s -X POST $API/token/ -H "Content-Type: application/json" -d '{"username":"testuser","password":"<testuser-password>"}' | python -c "import sys,json;print(json.load(sys.stdin)['access'])")
```

Выдача книги (списывает 1 экземпляр, `user` берётся из токена):

```bash
curl -s -X POST $API/loans/ -H "Authorization: Bearer $TEST_TOKEN" -H "Content-Type: application/json" -d '{"book": 1}' | python -m json.tool
curl -s $API/books/1/ | python -m json.tool | grep available_copies
```

Ожидаемо: `201 Created`, в ответе `book_title`, `issued_at`, `returned_at: null`, `is_returned: false`; `available_copies` уменьшился на 1.

Список выдач: пользователь — только свои, администратор — все:

```bash
curl -s $API/loans/ -H "Authorization: Bearer $TEST_TOKEN" | python -m json.tool
curl -s $API/loans/ -H "Authorization: Bearer $ADMIN_TOKEN" | python -m json.tool
```

Возврат книги (устанавливает `returned_at`, увеличивает `available_copies`):

```bash
curl -i -s -X POST $API/loans/1/return/ -H "Authorization: Bearer $TEST_TOKEN"
curl -s $API/books/1/ | python -m json.tool | grep available_copies
```

Ожидаемо: `200 OK`, `is_returned: true`; `available_copies` увеличился на 1.

Повторный возврат → `400 {"detail":"Книга уже возвращена."}`:

```bash
curl -i -s -X POST $API/loans/1/return/ -H "Authorization: Bearer $TEST_TOKEN"
```

Выдача при `available_copies=0` → `400 {"book":"Нет доступных экземпляров книги для выдачи."}`:

```bash
docker compose exec web python manage.py shell -c "from apps.library.models import Book; b=Book.objects.get(pk=1); b.available_copies=0; b.save(update_fields=['available_copies'])"
curl -i -s -X POST $API/loans/ -H "Authorization: Bearer $TEST_TOKEN" -H "Content-Type: application/json" -d '{"book": 1}'
docker compose exec web python manage.py shell -c "from apps.library.models import Book; b=Book.objects.get(pk=1); b.available_copies=1; b.save(update_fields=['available_copies'])"
```

Матрица доступов для `loans`:

| Сценарий | Запрос | Ожидаемо |
|---|---|---|
| Список без токена | `GET /api/loans/` | `401` |
| Список обычного пользователя | `GET /api/loans/` (Bearer testuser) | `200`, только свои выдачи |
| Список администратора | `GET /api/loans/` (Bearer admin) | `200`, все выдачи |
| Чужой loan | `GET /api/loans/1/` (Bearer testuser, loan принадлежит admin) | `404` |
| Удаление обычным пользователем | `DELETE /api/loans/{id}/` (Bearer testuser) | `403` |
| Удаление администратором | `DELETE /api/loans/{id}/` (Bearer admin) | `204` |

## Проверка качества кода (PEP8)

Инструменты установлены в dev-группу Poetry (`flake8`, `black`, `isort`), конфигурация — в `.flake8` и `pyproject.toml` (`[tool.black]`, `[tool.isort]`, длина строки 119).

```bash
poetry run flake8 .
poetry run black --check .
poetry run isort --check-only .
```

Ожидаемо: пустой вывод у `flake8`, `All done!` у `black`, `Skipped ...` / без ошибок у `isort`.

Отформатировать код автоматически:

```bash
poetry run black .
poetry run isort .
```

## Структура проекта

```text
df1-library-api/
├── apps/
│   └── library/
│       ├── migrations/
│       ├── admin.py
│       ├── apps.py
│       ├── models.py
│       ├── permissions.py
│       ├── serializers.py
│       ├── urls.py
│       └── views.py
├── config/
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── docs/
│   └── testing.md
├── .dockerignore
├── .env.example
├── .flake8
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── manage.py
├── poetry.lock
├── poetry.toml
├── pyproject.toml
└── README.md
```

## Архитектура (кратко)

- **Модели** (`apps/library/models.py`): `Author`, `Book` (M2M `authors`), `Loan` (`book`, `user`, `issued_at`, `returned_at`, свойство `is_returned`).
- **Сериализаторы** (`serializers.py`): `UserSerializer`, `RegisterSerializer`, `AuthorSerializer`, `BookSerializer` (`available_copies` — read-only), `LoanSerializer` (атомарно уменьшает `available_copies` через `transaction.atomic` + `select_for_update`).
- **Вьюхи** (`views.py`): `RegisterView` (CreateAPIView), `MeView` (RetrieveUpdateAPIView), `UserListView` (ListAPIView), `AuthorViewSet`, `BookViewSet`, `LoanViewSet` (ModelViewSet с `@action return_book`).
- **Права** (`permissions.py`): `IsAdminOrReadOnly`; глобально — `IsAuthenticatedOrReadOnly`; на `loans` — `IsAuthenticated`/`IsAdminUser` через `get_permissions`.
- **Фильтры/поиск/сортировка/пагинация**: `DjangoFilterBackend`, `SearchFilter`, `OrderingFilter`, `PageNumberPagination` (PAGE_SIZE=10).
- **Аутентификация**: JWT (`djangorestframework-simplejwt`), `access` — 60 мин, `refresh` — 7 дней.
- **Документация**: `drf-spectacular` (OpenAPI 3), Swagger UI и ReDoc.

## Бизнес-ценность

- **Проблема**: библиотекам нужен единый учёт авторов, книг и выдач, с разграничением прав (читатель vs администратор) и защитой от двойной выдачи экземпляра.
- **Решение**: REST API с JWT, ролевой моделью прав, атомарной выдачей/возвратом через `transaction.atomic` + `select_for_update`, поиском/фильтрацией по книгам и автодокументацией OpenAPI.
- **Эффект**: готовая база для интеграции с фронтендом или мобильным приложением — вся контрактная информация в Swagger UI, а бизнес-операции (выдача/возврат) консистентны даже при параллельных запросах.

## Соответствие ТЗ (чек-лист тегов)

| Тег | Где реализовано |
|---|---|
| **Django** | `config/settings.py`, модели, вьюхи, `manage.py` |
| **DRF** | `apps/library/views.py`, `serializers.py`, `urls.py` (`DefaultRouter`) |
| **JWT** | `djangorestframework-simplejwt`, `SIMPLE_JWT` в `settings.py`, `/api/token/`, `/api/token/refresh/`, `JWTAuthentication` |
| **Permissions** | `IsAuthenticatedOrReadOnly` (глобально), `IsAdminOrReadOnly` (`permissions.py`), `IsAdminUser`/`IsAuthenticated` в `LoanViewSet.get_permissions` |
| **ORM** | Модели `Author`, `Book`, `Loan`, M2M `authors`; `transaction.atomic` + `select_for_update` в `LoanSerializer.create` и `LoanViewSet.return_book` |
| **Serializers** | `apps/library/serializers.py` (User, Register, Author, Book, Loan) |
| **Viewset/Generic** | `AuthorViewSet`, `BookViewSet`, `LoanViewSet` (ModelViewSet), `RegisterView` (CreateAPIView), `MeView` (RetrieveUpdateAPIView), `UserListView` (ListAPIView) |
| **PostgreSQL** | `django.db.backends.postgresql`, сервис `db` в `docker-compose.yml` |
| **Docker** | `Dockerfile`, `.dockerignore` |
| **Docker Compose** | `docker-compose.yml` (web + db) |
| **OpenAPI Docs** | `drf-spectacular`, `SPECTACULAR_SETTINGS`, `/api/schema/`, `/api/docs/`, `/api/docs/redoc/` |
| **PEP8** | `.flake8`, `[tool.black]` и `[tool.isort]` в `pyproject.toml`, dev-группа `flake8/black/isort` |
| **Readme** | этот файл |
| **Git** | ветки этапов (`feature/*`), коммиты по блокам, merge `--no-ff` в `develop` |