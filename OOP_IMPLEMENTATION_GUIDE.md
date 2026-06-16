# StudyTime — OOP Implementation Guide (Defense Edition)

This document explains exactly **where** and **why** each of the Four Pillars of
Object-Oriented Programming is implemented in the StudyTime Django + DRF backend.
Every entry names the **file** and **class** so you can open the source during
your defense and point to the live code.

> **One-line summary for the panel:** StudyTime is layered into *models*
> (data + small rules), *services* (business logic), *serializers* (validation
> /shape), *views* (HTTP), and *permissions*. The OOP pillars are used to remove
> duplication and to make the system extensible without editing existing code.

---

## Architecture at a glance

```
core/        → abstract bases shared by everything (models, AI, services, views, permissions)
accounts/    → custom User + Profile, JWT auth
subscriptions/ → plan + usage rules
quizzes/     → Quiz · Question · Option, AI generation, CRUD
attempts/    → QuizAttempt, scoring + polymorphic graders
grading/     → AI essay / enumeration grading
dashboard/   → aggregated analytics
flashcards/  → FlashcardSet · Flashcard, AI generation
```

---

## Pillar 1 — Abstraction

> **Definition:** expose *what* something does and hide the messy details of
> *how*. In Python this is done with **abstract base classes** (`abc.ABC`,
> `@abstractmethod`) and Django **abstract models** (`Meta.abstract = True`).

### 1A. Abstract models — `core/models.py`
**Classes:** `UUIDModel`, `TimeStampedModel`, `BaseModel`

```python
class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    class Meta:
        abstract = True          # ← no DB table is created for this class
```

**Why it is abstraction:** these classes define a *shape* (a UUID id, created/
updated timestamps) that other models adopt, but they never become tables
themselves. Callers and subclasses depend on the **idea** of "a record with an
id and timestamps", not on a concrete table.

### 1B. Abstract AI provider — `core/ai.py`
**Class:** `BaseAIService(abc.ABC)`

```python
class BaseAIService(abc.ABC):
    @property
    @abc.abstractmethod
    def url(self) -> str: ...
    @abc.abstractmethod
    def _headers(self) -> dict: ...
    @abc.abstractmethod
    def _build_payload(self, prompt, **kwargs) -> dict: ...
    @abc.abstractmethod
    def _extract_text(self, data: dict) -> str: ...
```

**Why it is abstraction:** `BaseAIService` declares the contract every AI vendor
must satisfy. You **cannot instantiate it** — Python raises `TypeError` if you
try, because abstract methods are unimplemented. The rest of the app talks to
"an AI service" without knowing whether it is Gemini or Claude.

### 1C. Abstract grader & service bases
- `attempts/graders.py` → `BaseGrader(abc.ABC)` with `@abstractmethod grade(...)`.
- `core/services.py` → `BaseService(abc.ABC)`, the parent of every service class.

---

## Pillar 2 — Encapsulation

> **Definition:** keep data and the logic that operates on it together, and hide
> internal details behind a clean public surface (methods, properties, `_`
> "private" helpers).

### 2A. Subscription rules live on the model — `subscriptions/models.py`
**Class:** `Subscription`

```python
FREE_QUIZ_LIMIT = 5
def can_create_quiz(self) -> bool:
    limit = self.quiz_limit
    return limit is None or self.quiz_count_this_period < limit
def increment_usage(self): ...
def upgrade(self): ...
```

**Why it is encapsulation:** the "free tier = 5 quizzes" rule and the upgrade
transition are bundled **with the data they govern**. Views never compare raw
counters; they ask the object `sub.can_create_quiz()`. Changing the limit is a
one-line edit in one place.

### 2B. Service layer holds business logic
- `attempts/services.py` → `ScoringService.score(quiz, answers)` hides the entire
  scoring algorithm behind one method.
- `quizzes/services.py` → `QuizGenerationService` hides prompt-building, the AI
  call, and the multi-row save (`_persist`) — note the leading underscore marking
  it as internal.
- `grading/services.py`, `flashcards/services.py` — same pattern.

### 2C. Private helpers in views — `quizzes/views.py`
**Class:** `QuizViewSet` → `_check_section_total`, `_enforce_quiz_limit`,
`_create_question`. These `_`-prefixed methods encapsulate repeated validation/
creation steps so each endpoint stays short and readable.

### 2D. Self-managing fields
`Quiz.generate_share_code()` / `Quiz.save()` and `Profile.save()` encapsulate the
generation of share codes and referral codes — the caller just saves the object.

### 2E. Auto-provisioning — `accounts/signals.py`
The rule "every new user gets a Profile + free Subscription" is encapsulated in a
single `post_save` signal handler, so no view has to remember to do it.

---

## Pillar 3 — Inheritance

> **Definition:** a child class reuses (and may extend) a parent class, avoiding
> duplicated code. "Child **is-a** Parent."

| Child class | Parent class | File |
|---|---|---|
| `Quiz`, `Question`, `Option`, `QuizAttempt`, `FlashcardSet`, `Flashcard` | `BaseModel` (→ `UUIDModel`, `TimeStampedModel`) | each app's `models.py` |
| `User` | `django.contrib.auth.models.AbstractUser` | `accounts/models.py` |
| `UserManager` | `BaseUserManager` | `accounts/models.py` |
| `GeminiService`, `AnthropicService` | `BaseAIService` | `core/ai.py` |
| `OptionGrader`, `ShortAnswerGrader`, `ManualGrader` | `BaseGrader` | `attempts/graders.py` |
| `ScoringService`, `QuizGenerationService`, `GradingService`, `FlashcardGenerationService` | `BaseService` | various `services.py` |
| `QuizViewSet`, `FlashcardSetViewSet` | `OwnedModelViewSet` (→ DRF `ModelViewSet`) | `quizzes/`, `flashcards/` views |
| `ReadOnlyOrOwner` | `IsOwner` | `core/permissions.py` |
| `UserAdmin` | `BaseUserAdmin` | `accounts/admin.py` |
| `PublicQuestionSerializer` | `QuestionSerializer` | `quizzes/serializers.py` |

**Headline example — `accounts/models.py`:**

```python
class User(AbstractUser):       # ← User IS-A Django AbstractUser
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=255, blank=True)
```

**Why it is inheritance:** `User` inherits password hashing, permissions, and
session behaviour from `AbstractUser` — none of that is rewritten. Likewise every
domain model gets its UUID id + timestamps purely by subclassing `BaseModel`.

**Behaviour reuse — `core/views.py` → `OwnedModelViewSet`:** the "only show the
current user's rows and stamp them as owner on create" logic is written **once**
and inherited by `QuizViewSet` and `FlashcardSetViewSet`.

---

## Pillar 4 — Polymorphism

> **Definition:** the same call behaves differently depending on the concrete
> object behind it — achieved through **method overriding** and **common
> interfaces**.

### 4A. The grader hierarchy (the strongest example) — `attempts/graders.py`
**Classes:** `BaseGrader` → `OptionGrader`, `ShortAnswerGrader`, `ManualGrader`

```python
class OptionGrader(BaseGrader):
    def grade(self, question, answer) -> float:        # multiple_choice / true_false
        correct = question.options.filter(is_correct=True).first()
        return question.points if correct and str(answer) == str(correct.id) else 0.0

class ShortAnswerGrader(BaseGrader):
    def grade(self, question, answer) -> float:        # text compare
        return question.points if self._norm(answer) == self._norm(question.correct_answer) else 0.0
```

Used in `attempts/services.py`:

```python
for q in questions:
    earned += grader_for(q).grade(q, answer)   # ← polymorphic dispatch, no if/elif
```

**Why it is polymorphism:** `ScoringService` calls `grade()` on whatever grader
`grader_for(question)` returns. Each subclass runs **its own** `grade()` at
runtime. The original FastAPI code used a long `if q_type == "multiple_choice"
... elif ...` ladder; here that conditional is gone. **Adding a new question
type = add one subclass**, with zero edits to the scoring loop (Open/Closed
Principle).

### 4B. Interchangeable AI providers — `core/ai.py`
`GeminiService` and `AnthropicService` both override `url`, `_headers`,
`_build_payload`, `_extract_text`. Calling code uses the shared `complete_json()`
method on either object — swapping providers requires no change to callers
(`quizzes/services.py`, `grading/services.py`, `flashcards/services.py`).

### 4C. Overriding framework methods — `quizzes/views.py`, `flashcards/views.py`
`QuizViewSet.list/retrieve/partial_update/destroy` and
`OwnedModelViewSet.get_queryset/perform_create` **override** DRF's built-in
methods. DRF's router calls them generically; our versions run instead — that is
polymorphism against the framework.

### 4D. Permission classes — `core/permissions.py`
`IsOwner`, `IsTeacher`, `IsVerified`, `ReadOnlyOrOwner` all override
`has_permission` / `has_object_permission`. DRF invokes the same method name on
whichever permission a view declares.

---

## Pillar → Code quick-reference

| Pillar | Primary evidence | File · Class |
|---|---|---|
| **Abstraction** | abstract models; abstract AI/grader/service bases | `core/models.py` · `BaseModel`; `core/ai.py` · `BaseAIService`; `attempts/graders.py` · `BaseGrader` |
| **Encapsulation** | business rules inside model methods + service classes | `subscriptions/models.py` · `Subscription`; `attempts/services.py` · `ScoringService` |
| **Inheritance** | custom User, model bases, viewset base | `accounts/models.py` · `User`; `core/views.py` · `OwnedModelViewSet` |
| **Polymorphism** | grader dispatch; provider override; method override | `attempts/graders.py` + `attempts/services.py`; `core/ai.py` |

---

## Likely defense questions (and crisp answers)

**Q: Where is abstraction, concretely?**
`core/ai.py`, class `BaseAIService(abc.ABC)`. It has `@abstractmethod`s, so it
can't be instantiated; it only defines the contract. Also the abstract Django
models in `core/models.py`.

**Q: Difference between your abstraction and inheritance examples?**
`BaseAIService` *defines a contract* (abstraction). `GeminiService` *reuses the
base's shared HTTP code* (inheritance) and *supplies different behaviour for the
same methods* (polymorphism). One example demonstrates all three because that is
how real OOP layers stack.

**Q: Show polymorphism without a conditional.**
`attempts/services.py`: `grader_for(q).grade(q, answer)`. The grader subclass
decides the behaviour; there is no `if question.type == ...`.

**Q: Why is the limit `5` not hard-coded in the view?**
It is `Subscription.FREE_QUIZ_LIMIT` — encapsulated with the data. The view asks
`sub.can_create_quiz()`. Single source of truth.

**Q: How would you add an "ordering" question type?**
Add `OrderingGrader(BaseGrader)` in `attempts/graders.py`, register it in the
`_GRADERS` map. Nothing else changes — that is the Open/Closed Principle made
possible by polymorphism + abstraction.
