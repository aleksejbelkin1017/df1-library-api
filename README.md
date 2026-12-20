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