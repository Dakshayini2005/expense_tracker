# Database design

```mermaid
erDiagram
    USERS ||--o{ CATEGORIES : owns
    USERS ||--o{ TRANSACTIONS : owns
    USERS ||--o{ BUDGETS : owns
    CATEGORIES ||--o{ TRANSACTIONS : classifies
    CATEGORIES ||--o{ BUDGETS : limits

    USERS {
        int id PK
        string username UK
        string email UK
        string password_hash
        datetime created_at
        datetime updated_at
    }
    CATEGORIES {
        int id PK
        int user_id FK
        string name
        string type "income|expense"
        string description
        datetime created_at
    }
    TRANSACTIONS {
        int id PK
        int user_id FK
        int category_id FK
        numeric amount "12,2 > 0"
        string transaction_type "income|expense"
        string description
        date transaction_date
        string payment_method
        datetime created_at
        datetime updated_at
    }
    BUDGETS {
        int id PK
        int user_id FK
        int category_id FK "NULL = overall"
        numeric amount "12,2 > 0"
        int month "1-12"
        int year
        datetime created_at
        datetime updated_at
    }
```

## Constraints

| Table | Rule |
|---|---|
| users | `username` and `email` unique (stored lowercase) |
| categories | unique (`user_id`, `name`, `type`); `type` in (`income`, `expense`) |
| transactions | `amount > 0`; `transaction_type` and `payment_method` restricted to known values |
| budgets | `amount > 0`; `month` 1-12; `year` 2000-2100; one overall budget and one per-category budget per user per month (two *partial* unique indexes, because SQL treats `NULL` values as distinct) |

## Foreign keys and deletion

* `transactions.category_id` -> `categories.id` **ON DELETE RESTRICT**: a category in use cannot be deleted
  (the service returns `409 CATEGORY_IN_USE`; the database enforces it as a safety net).
* `budgets.category_id` -> `categories.id` ON DELETE CASCADE (a budget is meaningless without its category).
* All `user_id` foreign keys cascade, so removing a user removes their data.

## Indexes

`users.username`, `users.email`, `categories.user_id`, and on `transactions`:
(`user_id`, `transaction_date`), (`user_id`, `category_id`), (`user_id`, `transaction_type`);
on `budgets`: (`user_id`, `year`, `month`).

## Migrations

```bash
alembic upgrade head                                  # apply
alembic revision --autogenerate -m "describe change"  # create after editing models
alembic downgrade -1                                  # undo the last migration
alembic check                                         # fail if models and migrations differ
```

A test (`tests/integration/test_database.py`) runs upgrade, drift-check and downgrade on every test run.
