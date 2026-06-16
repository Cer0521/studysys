from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("flashcard-sets", views.FlashcardSetViewSet, basename="flashcard-set")

urlpatterns = router.urls
