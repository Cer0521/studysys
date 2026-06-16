"""
core/services.py

OOP — ABSTRACTION & ENCAPSULATION
---------------------------------
``BaseService`` is the abstract parent of the project's service layer. Service
classes hold BUSINESS LOGIC, keeping it out of views and models (separation of
concerns). They encapsulate multi-step operations behind small public methods.
"""

import abc


class BaseService(abc.ABC):
    """Marker/base for all service objects.

    Concrete services (ScoringService, QuizGenerationService, GradingService,
    SubscriptionService...) inherit this so the layer is easy to recognise and
    extend. Kept deliberately thin — its value is the shared identity + the
    convention that *business rules belong in services*.
    """

    name: str = "service"
