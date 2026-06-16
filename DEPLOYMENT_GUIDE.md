# StudyTime — Deployment Guide

Django 5 + DRF backend. SQLite for development, MySQL-ready for production.

---

## 1. Local development (SQLite)

```bash
# 1. Create & activate a virtualenv
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env                 # then edit values (at least SECRET_KEY)

# 4. Create the database schema
python manage.py migrate

# 5. (Optional) seed the demo account for a presentation/defense
python manage.py seed_demo

# 6. Create your own admin login (optional)
python manage.py createsuperuser

# 7. Run the server
python manage.py runserver
```

Now available:

| URL | What |
|---|---|
| `http://127.0.0.1:8000/api/health` | Health check |
| `http://127.0.0.1:8000/api/docs` | Swagger UI |
| `http://127.0.0.1:8000/api/redoc` | ReDoc |
| `http://127.0.0.1:8000/api/schema` | Raw OpenAPI schema |
| `http://127.0.0.1:8000/admin` | Django admin panel |

**Demo login (after `seed_demo`):** `demo@studytime.app` / `DemoPass123!`

---

## 2. Authentication flow (JWT)

| Step | Request | Returns |
|---|---|---|
| Register | `POST /api/auth/register` `{name,email,password}` | `token`, `refresh`, `user` |
| Login | `POST /api/auth/login` `{email,password}` | `token`, `refresh`, `user` |
| Use it | send header `Authorization: Bearer <token>` | — |
| Refresh | `POST /api/token/refresh` `{refresh}` | new `access` |
| Logout | `POST /api/auth/logout` `{refresh}` | blacklists the refresh token |

The `token` field name is preserved from the original FastAPI API, so existing
frontend code keeps working with minimal changes.

---

## 3. Production (MySQL)

### 3.1 Install a MySQL driver
Edit `requirements.txt` and uncomment one driver, then reinstall:

```bash
# Easiest (pure python):
pip install PyMySQL==1.1.1
# OR fastest (needs libmysqlclient-dev / build tools):
pip install mysqlclient==2.2.7
```

If you use **PyMySQL**, add these two lines to the top of `config/__init__.py`:

```python
import pymysql
pymysql.install_as_MySQLdb()
```

### 3.2 Create the database (utf8mb4 for full Unicode)

```sql
CREATE DATABASE studytime CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'studytime'@'%' IDENTIFIED BY 'a-strong-password';
GRANT ALL PRIVILEGES ON studytime.* TO 'studytime'@'%';
FLUSH PRIVILEGES;
```

### 3.3 Production `.env`

```ini
SECRET_KEY=<64-char random string>
DEBUG=false
ALLOWED_HOSTS=api.yourdomain.com

DB_ENGINE=mysql
DB_NAME=studytime
DB_USER=studytime
DB_PASSWORD=a-strong-password
DB_HOST=127.0.0.1
DB_PORT=3306

CORS_ALLOWED_ORIGINS=https://app.yourdomain.com
REQUIRE_EMAIL_VERIFICATION=false

GEMINI_API_KEY=<your key>
ANTHROPIC_API_KEY=<your key>
```

### 3.4 Migrate, collect static, run

```bash
python manage.py migrate
python manage.py collectstatic --noinput     # serves the admin's CSS/JS
python manage.py createsuperuser

# WSGI (sync):
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3

# or ASGI (async-capable):
uvicorn config.asgi:application --host 0.0.0.0 --port 8000
```

Put **nginx** in front to terminate TLS, serve `/static/`, and proxy everything
else to gunicorn/uvicorn.

---

## 4. Production checklist

- [ ] `DEBUG=false` and a real, secret `SECRET_KEY`.
- [ ] `ALLOWED_HOSTS` set to your actual domain(s).
- [ ] `CORS_ALLOWED_ORIGINS` set to your frontend origin(s); `CORS_ALLOW_ALL_ORIGINS=false`.
- [ ] Database driver installed and `DB_ENGINE=mysql`.
- [ ] `python manage.py migrate` run on the production DB.
- [ ] `python manage.py collectstatic` run (admin assets).
- [ ] HTTPS terminated at the proxy; consider `SECURE_*` settings + HSTS.
- [ ] AI keys (`GEMINI_API_KEY`, `ANTHROPIC_API_KEY`) present if you use generation/grading.
- [ ] A process manager (systemd / supervisor) keeps gunicorn alive.

---

## 5. Common issues

| Symptom | Fix |
|---|---|
| `MySQLdb` import error with PyMySQL | add the `pymysql.install_as_MySQLdb()` shim (3.1). |
| Admin page unstyled | run `collectstatic` and have nginx serve `STATIC_ROOT`. |
| `CORS` errors in browser | add the frontend origin to `CORS_ALLOWED_ORIGINS`. |
| AI endpoints return 500 "API key not set" | set `GEMINI_API_KEY` / `ANTHROPIC_API_KEY` in `.env`. |
| 401 on protected routes | send `Authorization: Bearer <access token>`. |
