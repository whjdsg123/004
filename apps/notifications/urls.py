from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    NotificationViewSet, TodoItemViewSet,
    NotificationTemplateViewSet, NotificationQueueViewSet
)

router = DefaultRouter()
router.register(r'notifications', NotificationViewSet, basename='notification')
router.register(r'todos', TodoItemViewSet, basename='todo-item')
router.register(r'templates', NotificationTemplateViewSet, basename='notification-template')
router.register(r'queues', NotificationQueueViewSet, basename='notification-queue')

urlpatterns = [
    path('', include(router.urls)),
]
