"""
attempts/graders.py

Question-grading strategy hierarchy.

OOP — POLYMORPHISM (the headline example)
-----------------------------------------
The original FastAPI code scored answers with a big ``if q_type == ...`` ladder.
Here that conditional is replaced by a family of grader classes that all share
the SAME interface (``grade(question, answer) -> float``) but behave differently.

* ABSTRACTION : ``BaseGrader`` is an ABC declaring the ``grade`` contract.
* INHERITANCE : every concrete grader IS-A BaseGrader.
* POLYMORPHISM: ``ScoringService`` calls ``grader.grade(...)`` without caring
                which subclass it holds — the right behaviour is dispatched at
                runtime. Adding a new question type = adding one subclass, with
                zero changes to the scoring loop (open/closed principle).
"""

import abc


class BaseGrader(abc.ABC):
    """Abstract grading strategy for a single question."""

    # OOP — ABSTRACTION: subclasses MUST implement grade().
    @abc.abstractmethod
    def grade(self, question, answer) -> float:
        """Return points earned for `answer` on `question`."""

    # Shared helper inherited by all subclasses.
    @staticmethod
    def _norm(value) -> str:
        return str(value or "").strip().lower()


class OptionGrader(BaseGrader):
    """Grades by matching the chosen option id to the correct option.

    Used for multiple_choice and true_false (both pick one option).
    """

    def grade(self, question, answer) -> float:
        correct = question.options.filter(is_correct=True).first()
        if correct and str(answer) == str(correct.id):
            return question.points
        return 0.0


class ShortAnswerGrader(BaseGrader):
    """Grades by case-insensitive text comparison."""

    # OOP — POLYMORPHISM: same method name, different logic than OptionGrader.
    def grade(self, question, answer) -> float:
        if self._norm(answer) == self._norm(question.correct_answer):
            return question.points
        return 0.0


class ManualGrader(BaseGrader):
    """Essay / enumeration — left at 0 here; awarded later via AI grading."""

    def grade(self, question, answer) -> float:
        return 0.0


# OOP — ENCAPSULATION: the type→grader mapping (a tiny factory) is hidden here.
_GRADERS = {
    "multiple_choice": OptionGrader(),
    "true_false": OptionGrader(),
    "short_answer": ShortAnswerGrader(),
    "essay": ManualGrader(),
    "enumeration": ManualGrader(),
}


def grader_for(question) -> BaseGrader:
    """Return the grading strategy for a question (defaults to ManualGrader)."""
    return _GRADERS.get(question.type, ManualGrader())
