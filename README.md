# DF1 Library API

REST API для управления библиотекой: авторы, книги, пользователи, выдача и возврат книг.

## Стек
- Python 3.13, Django, Django REST Framework
- PostgreSQL
- Poetry
- Docker, Docker Compose

## Запуск через Docker
1. Скопируй `.env.example` в `.env` и при необходимости поменяй значения.
2. Запусти контейнеры:
   ```bash
   docker compose up -d --build
   ```

## Эндпоинты
- `GET/POST /api/authors/`, `GET/PATCH/PUT/DELETE /api/authors/{id}/`
- `GET/POST /api/books/`, `GET/PATCH/PUT/DELETE /api/books/{id}/`
- Поиск: `?search=`, фильтр: `?genre=&year=&authors=`, сортировка: `?ordering=`, пагинация: `?page=` (PAGE_SIZE=10)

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