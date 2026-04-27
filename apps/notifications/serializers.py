from rest_framework import serializers
from .models import (
    Notification, TodoItem, NotificationTemplate, NotificationQueue,
    NotificationType, NotificationPriority, NotificationChannel
)


class NotificationSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    recipient_name = serializers.CharField(source='recipient.username', read_only=True)

    class Meta:
        model = Notification
        fields = [
            'id', 'notification_no', 'title', 'content', 'notification_type',
            'priority', 'sender', 'sender_name', 'recipient', 'recipient_name',
            'channel', 'status', 'related_model', 'related_id',
            'send_time', 'read_time', 'error_message', 'remark',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'notification_no', 'created_at', 'updated_at']


class TodoItemSerializer(serializers.ModelSerializer):
    assignee_name = serializers.CharField(source='assignee.username', read_only=True)
    creator_name = serializers.CharField(source='creator.username', read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = TodoItem
        fields = [
            'id', 'todo_no', 'title', 'description', 'assignee', 'assignee_name',
            'creator', 'creator_name', 'status', 'priority', 'todo_type',
            'related_model', 'related_id', 'due_date', 'reminder_time',
            'reminder_sent', 'completion_time', 'completion_comment', 'is_overdue',
            'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'todo_no', 'created_at', 'updated_at', 'is_overdue']


class NotificationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationTemplate
        fields = [
            'id', 'name', 'code', 'notification_type', 'channel',
            'title_template', 'content_template', 'variables', 'status',
            'description', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class NotificationQueueSerializer(serializers.ModelSerializer):
    notification_no = serializers.CharField(source='notification.notification_no', read_only=True)
    notification_title = serializers.CharField(source='notification.title', read_only=True)

    class Meta:
        model = NotificationQueue
        fields = [
            'id', 'notification', 'notification_no', 'notification_title',
            'recipient_email', 'recipient_phone', 'channel', 'status',
            'priority', 'scheduled_time', 'send_time', 'retry_count',
            'max_retries', 'error_message', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
