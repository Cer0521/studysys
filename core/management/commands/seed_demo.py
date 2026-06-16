"""
seed_demo — provisions a ready-to-present demo account for the defense.

Run:  python manage.py seed_demo

Creates (idempotently):
  • a demo TEACHER account (also a superuser, so the Django admin can be shown)
  • two published quizzes with questions, options and a few attempts
  • one AI-style flashcard set
  • dashboard data (submitted attempts with scores)

Credentials are printed at the end.
"""

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from attempts.models import QuizAttempt
from attempts.services import ScoringService
from flashcards.models import Flashcard, FlashcardSet
from quizzes.models import Option, Question, Quiz

DEMO_EMAIL = "demo@studytime.app"
DEMO_PASSWORD = "DemoPass123!"


class Command(BaseCommand):
    help = "Seed a demo teacher account with sample data for the defense."

    def handle(self, *args, **options):
        user = self._demo_user()
        self._reset_demo_content(user)
        q1 = self._photosynthesis_quiz(user)
        q2 = self._capitals_quiz(user)
        self._flashcards(user)
        self._attempts(q1)

        self.stdout.write(self.style.SUCCESS("\nDemo data ready!"))
        self.stdout.write(self.style.SUCCESS("  Login:    " + DEMO_EMAIL))
        self.stdout.write(self.style.SUCCESS("  Password: " + DEMO_PASSWORD))
        self.stdout.write(self.style.SUCCESS("  Admin:    /admin   API docs: /api/docs"))
        self.stdout.write(self.style.SUCCESS(f"  Quiz share codes: {q1.share_code}, {q2.share_code}"))

    # ---- helpers --------------------------------------------------------- #
    def _demo_user(self):
        user = User.objects.filter(email=DEMO_EMAIL).first()
        if not user:
            user = User.objects.create_user(
                email=DEMO_EMAIL, password=DEMO_PASSWORD, name="Demo Teacher"
            )
        user.name = "Demo Teacher"
        user.email_verified_at = timezone.now()
        user.is_staff = True
        user.is_superuser = True
        user.set_password(DEMO_PASSWORD)
        user.save()
        # Signal created the profile + subscription; make sure role is teacher.
        user.profile.full_name = "Demo Teacher"
        user.profile.role = "teacher"
        user.profile.save()
        return user

    def _reset_demo_content(self, user):
        Quiz.objects.filter(user=user).delete()
        FlashcardSet.objects.filter(user=user).delete()

    def _photosynthesis_quiz(self, user):
        quiz = Quiz.objects.create(
            user=user, title="Photosynthesis Basics",
            description="A short quiz on how plants make food.",
            subject="Biology", difficulty="easy", time_limit=10, is_published=True,
        )
        # Q1 multiple choice
        q = Question.objects.create(
            quiz=quiz, type="multiple_choice", order_index=0, points=1,
            question_text="Which pigment captures light during photosynthesis?",
        )
        for text, ok in [("Chlorophyll", True), ("Hemoglobin", False),
                         ("Keratin", False), ("Melanin", False)]:
            Option.objects.create(question=q, text=text, is_correct=ok)
        # Q2 true/false
        q = Question.objects.create(
            quiz=quiz, type="true_false", order_index=1, points=1,
            question_text="Photosynthesis releases oxygen as a by-product.",
        )
        Option.objects.create(question=q, text="True", is_correct=True)
        Option.objects.create(question=q, text="False", is_correct=False)
        # Q3 short answer
        Question.objects.create(
            quiz=quiz, type="short_answer", order_index=2, points=1,
            question_text="What gas do plants absorb from the air?",
            correct_answer="carbon dioxide",
        )
        return quiz

    def _capitals_quiz(self, user):
        quiz = Quiz.objects.create(
            user=user, title="World Capitals",
            description="Identify the capital cities.",
            subject="Geography", difficulty="medium", time_limit=5, is_published=True,
        )
        data = [
            ("Capital of Japan?", [("Tokyo", True), ("Kyoto", False), ("Osaka", False), ("Nagoya", False)]),
            ("Capital of the Philippines?", [("Manila", True), ("Cebu", False), ("Davao", False), ("Iloilo", False)]),
        ]
        for idx, (text, opts) in enumerate(data):
            q = Question.objects.create(
                quiz=quiz, type="multiple_choice", order_index=idx, points=1, question_text=text
            )
            for t, ok in opts:
                Option.objects.create(question=q, text=t, is_correct=ok)
        return quiz

    def _flashcards(self, user):
        fset = FlashcardSet.objects.create(
            user=user, title="Cell Biology Essentials", subject="Biology",
            description="AI-generated study pointers for: cell biology",
        )
        cards = [
            ("Mitochondrion", "The powerhouse of the cell — makes ATP energy.", "Think 'mighty mite'"),
            ("Ribosome", "Builds proteins from amino acids.", None),
            ("Nucleus", "Stores the cell's DNA / genetic blueprint.", "The cell's 'brain'"),
        ]
        for idx, (term, definition, hint) in enumerate(cards):
            Flashcard.objects.create(
                flashcard_set=fset, term=term, definition=definition, hint=hint, order_index=idx
            )

    def _attempts(self, quiz):
        """Create a few submitted attempts so analytics/dashboard show data."""
        scoring = ScoringService()
        correct_opt = quiz.questions.get(order_index=0).options.get(is_correct=True)
        tf_opt = quiz.questions.get(order_index=1).options.get(is_correct=True)
        sample_runs = [
            {str(quiz.questions.get(order_index=0).id): str(correct_opt.id),
             str(quiz.questions.get(order_index=1).id): str(tf_opt.id),
             str(quiz.questions.get(order_index=2).id): "carbon dioxide"},
            {str(quiz.questions.get(order_index=0).id): str(correct_opt.id)},
        ]
        for i, answers in enumerate(sample_runs):
            attempt = QuizAttempt.objects.create(
                quiz=quiz, guest_name=f"Student {i+1}", is_guest=True, answers={}
            )
            attempt.mark_submitted(answers, scoring.score(quiz, answers))
