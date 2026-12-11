
## 📌 О проекте

Веб-приложение для записи на групповые тренировки
в фитнес-клубе, разработанное на Django и PostgreSQL.

## 🚀 Функционал

- Авторизация пользователей
- Расписание тренировок
- Поиск и фильтрация
- Статистика свободных мест
- Бронирование и отмена записи
- Комментарии для тренера
- История записей
- Административная панель

## 🛠 Технологии

- Python
- Django
- PostgreSQL
- HTML / CSS
- Django ORM

## ⚙️ Установка и запуск

Откройте терминал в папке с `manage.py`.

### Установка зависимостей

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Настройка базы данных

Создайте пользователя и базу данных PostgreSQL
через pgAdmin, выполняя команды отдельно:

```sql
CREATE USER fitness_user WITH PASSWORD 'fitness_password' CREATEDB;
```

```sql
CREATE DATABASE fitness_club OWNER fitness_user;
```

### Настройка .env

Создайте файл `.env` рядом с `manage.py`.

```env
POSTGRES_DB=fitness_club
POSTGRES_USER=fitness_user
POSTGRES_PASSWORD=fitness_password
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
```

### Запуск проекта

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## 🌐 Страницы

- Главная: http://127.0.0.1:8000/
- Админ-панель: http://127.0.0.1:8000/admin/

## 👤 Демо-аккаунты

| Логин | Пароль |
|-------|--------|
| client1 | Client1Demo2026! |
| client2 | Client2Demo2026! |
| admin | AdminDemo2026! |

Только для локальной демонстрации.

## 🧪 Тестирование

```bash
python manage.py test
```

---

<p align="center">
  <b>Fitness Club</b> — Django & PostgreSQL
</p>
