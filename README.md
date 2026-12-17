# Training_Progress_Control_System

ЛР №5. Контроль прогресса тренировок.

## Быстрый запуск (Windows, PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Откройте http://127.0.0.1:8000, нажмите кнопку демонстрации. API: http://127.0.0.1:8000/docs. Локальные роли: client, trainer, admin, пароль каждой `demo123`. Только учебный локальный режим; не открывайте сервер наружу. Данные хранятся в demo.sqlite3.

## PostgreSQL (проектная СУБД)

```powershell
$env:POSTGRES_PASSWORD = 'replace_with_local_password'
docker compose up -d
$env:DATABASE_URL = 'postgresql+psycopg://lab:replace_with_local_password@localhost:5432/lab5'
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

SQLAlchemy создаёт таблицы; `database/schema.sql` содержит DDL PostgreSQL. Не запускайте DDL повторно поверх существующих таблиц. PostgreSQL в данной среде не запускался.

## Проверка

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Тесты используют отдельную SQLite in-memory БД. Frontend — облегчённый HTML/JS для MVP, React/TypeScript предусмотрен полной архитектурой. Регистрация новых аккаунтов, многоклиентское администрирование и автоматическое резервное копирование предусмотрены полной архитектурой, но не реализованы в MVP.

## GitHub

Для существующего репозитория ЛР4 скопируйте новые файлы (кроме .git) в его клон и выполните `git add .`, `git commit -m "Lab 5: data models and MVP"`, `git push`. Если используете архив Виктории с историей Git, добавьте remote своей учётной записи, если его нет, и выполните `git push -u origin main`. Не публикуйте секреты и реальные персональные данные.
