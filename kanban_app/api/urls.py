from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AssignedToMeView, BoardViewSet, ReviewingView, TaskViewSet

router = DefaultRouter()
router.register('boards', BoardViewSet, basename='board')
router.register('tasks', TaskViewSet, basename='task')

urlpatterns = [
    path('tasks/assigned-to-me/', AssignedToMeView.as_view(), name='tasks-assigned-to-me'),
    path('tasks/reviewing/', ReviewingView.as_view(), name='tasks-reviewing'),
    path('', include(router.urls)),
]
