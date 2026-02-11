# Hostel + Cafe Accounting Platform (MVP)

API-платформа для обліку товарів/послуг у двох відділах:
- **Hostel**
- **Cafe**

Підтримує:
- облік продажів/послуг по працівниках (бариста/персонал хостелу/власник);
- створення та редагування товарів/послуг;
- касові чеки через API;
- базову фіскалізацію (через інтеграційний `stub`, який легко замінити на реального провайдера);
- звіти по відділах і працівниках;
- підхід API-first для планшетів працівників і доступу власника з комп'ютера.

## Швидкий старт

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Документація API:
- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Ролі доступу

Використовуються HTTP-заголовки (MVP):
- `X-Role: owner` — власник (доступ до керування довідниками та звітів).
- `X-Employee-Id: <id>` — ідентифікатор працівника для створення чеку від його імені.

> Для production варто замінити це на JWT + RBAC.

## Ключові endpoints

- `GET /departments`
- `POST /departments` (owner)
- `POST /employees` (owner)
- `PUT /employees/{id}` (owner)
- `POST /items` (owner)
- `PUT /items/{id}` (owner)
- `POST /receipts`
- `GET /reports/department-summary` (owner)
- `GET /reports/employee-summary` (owner)

## Фіскалізація

Файл `app/fiscal.py` містить `FiscalService` зі `stub`-реалізацією.
Потрібно замінити метод `fiscalize(...)` інтеграцією реального API (Checkbox / Вчасно.Каса / іншого провайдера).

## Архітектура (MVP)

- `app/main.py` — API та бізнес-логіка.
- `app/models.py` — SQLAlchemy моделі.
- `app/schemas.py` — Pydantic DTO.
- `app/database.py` — ініціалізація SQLite.
- `tests/test_api.py` — базові інтеграційні тести.

## Наступні кроки

1. Додати повноцінну авторизацію (JWT, refresh tokens, ролі).
2. Винести бізнес-логіку у service layer.
3. Додати складський облік (прихід/списання, інвентаризація).
4. Реалізувати web-frontend (tablet UI + owner dashboard).
5. Підключити реальний фіскальний провайдер та аудит дій.
