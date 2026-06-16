# StudyTime — Django + DRF Backend

A production-ready **Django 5 + Django REST Framework** port of the original
StudyTime FastAPI backend. It preserves every feature, route, relationship, and
business rule, swapping Supabase auth for **JWT (SimpleJWT)** and Supabase tables
for the **Django ORM** (SQLite in dev, MySQL-ready in prod).

It is also a teaching codebase: the **Four Pillars of OOP** are demonstrated
throughout with inline comments — see **[OOP_IMPLEMENTATION_GUIDE.md](OOP_IMPLEMENTATION_GUIDE.md)**.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # edit SECRET_KEY etc.
python manage.py migrate
python manage.py seed_demo      # optional demo data
python manage.py runserver
```

- Swagger UI → `http://127.0.0.1:8000/api/docs`
- Admin → `http://127.0.0.1:8000/admin`
- Demo login → `demo@studytime.app` / `DemoPass123!`

### Frontend UI

A premium Vanilla HTML/CSS/JS frontend is available in the `frontend/` directory. 
To use it:
1. Ensure the Django server is running locally on port 8000.
2. Open `c:\studytime-django\frontend\index.html` directly in your browser.
3. Log in with the demo credentials above to access the dashboard.

Full backend instructions: **[DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)**.

## Tech stack

| Concern | Choice |
|---|---|
| Framework | Django 5 + Django REST Framework |
| Auth | JWT via `djangorestframework-simplejwt` |
| Docs | OpenAPI 3 via `drf-spectacular` (Swagger + ReDoc) |
| DB (dev) | SQLite |
| DB (prod) | MySQL (`DB_ENGINE=mysql`) |
| CORS | `django-cors-headers` |
| AI | Gemini (documents + grading), Claude (topics + flashcards) |

## Project layout

```
config/        settings, root urls, /api urls, wsgi/asgi
core/          abstract bases: models, AI services, base service/viewset/permissions, health
accounts/      custom User + Profile, register/login/logout/me/forgot-password
subscriptions/ Subscription model + tier/usage/referral endpoints
quizzes/       Quiz · Question · Option, CRUD, AI generation, analytics
attempts/      QuizAttempt, scoring service + polymorphic graders, guest + auth taking
grading/       AI essay / enumeration grading
dashboard/     teacher analytics
flashcards/    FlashcardSet · Flashcard, AI generation + manual CRUD
```

## API routes (all under `/api`, no trailing slash — unchanged from FastAPI)

### Auth
| Method | Path |
|---|---|
| POST | `/api/auth/register` |
| POST | `/api/auth/login` |
| POST | `/api/auth/logout` |
| GET | `/api/auth/me` |
| POST | `/api/auth/forgot-password` |
| POST | `/api/token` · `/api/token/refresh` (JWT helpers) |

### Quizzes
| Method | Path |
|---|---|
| GET | `/api/quizzes` |
| GET | `/api/quizzes/{id}` |
| POST | `/api/quizzes/generate` (multipart, Gemini) |
| POST | `/api/quizzes/generate-topic` (Claude) |
| POST | `/api/quizzes/manual` |
| PATCH | `/api/quizzes/{id}` |
| POST | `/api/quizzes/{id}/publish` |
| DELETE | `/api/quizzes/{id}` |
| POST | `/api/quizzes/{id}/questions` |
| PUT/DELETE | `/api/quizzes/{id}/questions/{qid}` |
| GET | `/api/quizzes/{id}/analytics` |
| GET | `/api/quiz/share/{code}` (public, answers stripped) |

### Attempts
| Method | Path |
|---|---|
| GET | `/api/quizzes/{id}/attempt` |
| PUT | `/api/attempts/{id}/answers` |
| POST | `/api/attempts/{id}/submit` |
| GET | `/api/attempts/history` |
| GET | `/api/attempts/{id}/result` |
| POST | `/api/quiz/guest/start` |
| PUT | `/api/quiz/guest/attempts/{id}/answers` |
| POST | `/api/quiz/guest/attempts/{id}/submit` |
| GET | `/api/quiz/guest/attempts/{id}/result` |

### Subscription · Grading · Dashboard · Flashcards · Health
| Method | Path |
|---|---|
| GET | `/api/subscription` |
| POST | `/api/subscription/upgrade` |
| POST | `/api/subscription/referral` |
| GET | `/api/subscription/referral-stats` |
| GET | `/api/subscription/limits` |
| POST | `/api/grading/grade-essay` |
| POST | `/api/grading/grade-enumeration` |
| GET | `/api/dashboard/stats` |
| POST | `/api/flashcard-sets/generate` |
| POST | `/api/flashcard-sets` |
| GET | `/api/flashcard-sets` |
| GET | `/api/flashcard-sets/{id}` |
| DELETE | `/api/flashcard-sets/{id}` |
| GET | `/api/health` |

## Business rules preserved

- **Free tier = 5 generated quizzes** per period (`Subscription.FREE_QUIZ_LIMIT`); premium = unlimited.
- **Scoring**: only `multiple_choice`, `true_false`, `short_answer` are auto-graded;
  `essay`/`enumeration` stay at 0 until AI grading. Score = `earned / auto-gradable points × 100`.
- **Share codes**: 8-char uppercase, auto-generated.
- **Answer stripping** on public share + attempt-taking endpoints.
- **Guest attempts** require no login.

## OOP pillars

See **[OOP_IMPLEMENTATION_GUIDE.md](OOP_IMPLEMENTATION_GUIDE.md)** for the
defense-ready walkthrough. In brief:

- **Abstraction** — `core/models.py` abstract models, `core/ai.py::BaseAIService`, `attempts/graders.py::BaseGrader`.
- **Encapsulation** — `subscriptions/models.py::Subscription` methods, the `*/services.py` service layer.
- **Inheritance** — `accounts/models.py::User(AbstractUser)`, every model ← `BaseModel`, viewsets ← `OwnedModelViewSet`.
- **Polymorphism** — `attempts/graders.py` grader dispatch, Gemini/Claude providers sharing one interface, viewset method overrides.
