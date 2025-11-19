from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TaskViewSet, DueSoonTasksAPIView, make_auth_request

router = DefaultRouter()
router.register(r'tasks', TaskViewSet, basename='task')

urlpatterns = [
    # имитация makeAuthRequest
    path('auth/make-auth-request/', make_auth_request, name='make-auth-request'),

    # задачи (CRUD + кастомные действия)
    path('', include(router.urls)),

    # уведомления о дедлайнах
    path('tasks/due-soon/', DueSoonTasksAPIView.as_view(), name='tasks-due-soon'),
]
