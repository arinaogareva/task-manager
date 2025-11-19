from django.contrib.auth.models import User
from django.db.models import Q
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.tokens import RefreshToken

from .models import Task
from .serializers import (
    TaskSerializer,
    TaskCreateUpdateSerializer,
    UserSerializer,
)

from datetime import datetime, timedelta, timezone
@api_view(['POST'])
@permission_classes([AllowAny])
def make_auth_request(request):
    """
    Имитация makeAuthRequest:
    - Принимает email и username (и, по желанию, пароль).
    - Если пользователь с таким email уже есть — логин.
    - Если нет — создаёт.
    - Возвращает user + access и refresh токены (JWT).
    """
    email = request.data.get('email')
    username = request.data.get('username') or (email.split('@')[0] if email else None)
    password = request.data.get('password') or 'defaultpassword'

    if not email:
        return Response({'detail': 'Email обязателен'}, status=400)

    user = User.objects.filter(email=email).first()
    if not user:
        # создаём пользователя
        if User.objects.filter(username=username).exists():
            # если такой username занят, добавим суффикс
            base_username = username
            i = 1
            while User.objects.filter(username=f"{base_username}{i}").exists():
                i += 1
            username = f"{base_username}{i}"

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )

    # выдаём токены SimpleJWT
    refresh = RefreshToken.for_user(user)
    access = refresh.access_token

    return Response({
        'user': UserSerializer(user).data,
        'access_token': str(access),
        'refresh_token': str(refresh),
    })

class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all()

    def get_queryset(self):
        user = self.request.user
        return Task.objects.filter(
            Q(owner=user) | Q(shared_with=user)
        ).distinct()

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return TaskCreateUpdateSerializer
        return TaskSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        task = self.get_object()
        if task.owner != self.request.user:
            return Response({'detail': 'Только владелец может редактировать'}, status=403)
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        task = self.get_object()
        if task.owner != request.user:
            return Response({'detail': 'Только владелец может удалять'}, status=403)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def toggle_done(self, request, pk=None):
        task = self.get_object()
        if task.owner != request.user:
            return Response({'detail': 'Только владелец может менять статус'}, status=403)
        task.done = not task.done
        task.save()
        return Response(TaskSerializer(task).data)

class DueSoonTasksAPIView(APIView):
    """
    Возвращает задачи, срок которых истечет в ближайшие N минут.
    Фронтенд может вызывать этот эндпоинт периодически
    и показывать уведомления в браузере/отправлять email.
    """

    def get(self, request):
        minutes = int(request.query_params.get('minutes', 15))
        now = datetime.now(timezone.utc)
        border = now + timedelta(minutes=minutes)

        tasks = Task.objects.filter(
            Q(owner=request.user) | Q(shared_with=request.user),
            done=False,
            due_at__gt=now,
            due_at__lte=border
        ).distinct()

        serializer = TaskSerializer(tasks, many=True)
        return Response(serializer.data)

