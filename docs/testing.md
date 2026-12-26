# Тестирование этапа 5 — выдача и возврат книг

Базовый URL: `http://localhost:8000/api`. Предполагается, что книги с `id=1` (`available_copies=1`) и пользователей `admin`, `testuser` уже созданы.

## 0. Токены

```bash
API=http://localhost:8000/api
ADMIN_TOKEN=$(curl -s -X POST $API/token/ -H "Content-Type: application/json" -d '{"username":"admin","password":"<admin-password>"}' | python -c "import sys,json;print(json.load(sys.stdin)['access'])")
TEST_TOKEN=$(curl -s -X POST $API/token/ -H "Content-Type: application/json" -d '{"username":"testuser","password":"<testuser-password>"}' | python -c "import sys,json;print(json.load(sys.stdin)['access'])")
```

## 1. Выдача книги (testuser) → 201 и −1 к `available_copies`

```bash
curl -s -X POST $API/loans/ -H "Authorization: Bearer $TEST_TOKEN" -H "Content-Type: application/json" -d '{"book": 1}' | python -m json.tool
curl -s $API/books/1/ | python -m json.tool | grep available_copies
```

## 2. Возврат (testuser) → 200 и +1 к `available_copies`

```bash
curl -i -s -X POST $API/loans/1/return/ -H "Authorization: Bearer $TEST_TOKEN"
curl -s $API/books/1/ | python -m json.tool | grep available_copies
```

## 3. Повторный возврат → 400 «Книга уже возвращена»

```bash
curl -i -s -X POST $API/loans/1/return/ -H "Authorization: Bearer $TEST_TOKEN"
```

## 4. Выдача при `available_copies=0` → 400 «Нет доступных экземпляров книги для выдачи»

```bash
docker compose exec web python manage.py shell -c "from apps.library.models import Book; b=Book.objects.get(pk=1); b.available_copies=0; b.save(update_fields=['available_copies'])"
curl -i -s -X POST $API/loans/ -H "Authorization: Bearer $TEST_TOKEN" -H "Content-Type: application/json" -d '{"book": 1}'
docker compose exec web python manage.py shell -c "from apps.library.models import Book; b=Book.objects.get(pk=1); b.available_copies=1; b.save(update_fields=['available_copies'])"
```

## 5. Матрица доступов

| Сценарий | Запрос | Ожидаемо |
|---|---|---|
| Список без токена | `GET /api/loans/` | `401` |
| Список testuser | `GET /api/loans/` (Bearer testuser) | `200`, только свои |
| Список admin | `GET /api/loans/` (Bearer admin) | `200`, все |
| Чужой loan | `GET /api/loans/1/` (Bearer testuser) | `404` |
| Удаление testuser | `DELETE /api/loans/{id}/` (Bearer testuser) | `403` |
| Удаление admin | `DELETE /api/loans/{id}/` (Bearer admin) | `204` |

## 6. Что доказываем на защите

- `POST /api/loans/` — атомарное списание (`transaction.atomic` + `select_for_update`), `user` из `request.user`, `issued_at` auto.
- `POST /api/loans/{id}/return/` — `@action(detail=True, methods=["post"])`, атомарный возврат, повторный → 400.
- `get_queryset` + `get_permissions` — разграничение: свои выдачи vs все, staff-only правки/удаление.
- `available_copies` меняется только через `LoanSerializer.create()` и `LoanViewSet.return_book` (в `BookSerializer` — `read_only`).