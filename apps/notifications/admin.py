from django.contrib import admin
from .models import (
    Notification, TodoItem, NotificationTemplate, NotificationQueue
)
from simple_history.admin import SimpleHistoryAdmin
from import_export.admin import ImportExportMixin


@admin.register(Notification)
class NotificationAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'notification_no', 'title', 'notification_type', 'priority',
        'sender', 'recipient', 'channel', 'status', 'send_time', 'created_at'
    ]
    list_filter = ['notification_type', 'priority', 'channel', 'status', 'created_at']
    search_fields = ['notification_no', 'title', 'content']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['sender', 'recipient']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'
    fieldsets = (
        ('基本信息', {
            'fields': ('notification_no', 'title', 'content', 'notification_type', 'priority', 'channel')
        }),
        ('发送信息', {
            'fields': ('sender', 'recipient', 'status', 'send_time', 'read_time', 'error_message')
        }),
        ('关联信息', {
            'fields': ('related_model', 'related_id', 'remark'),
        }),
    )


@admin.register(TodoItem)
class TodoItemAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'todo_no', 'title', 'assignee', 'priority', 'todo_type',
        'status', 'due_date', 'is_overdue', 'created_at'
    ]
    list_filter = ['status', 'priority', 'todo_type', 'created_at']
    search_fields = ['todo_no', 'title', 'description']
    readonly_fields = ['created_at', 'updated_at', 'is_overdue']
    raw_id_fields = ['assignee', 'creator']
    ordering = ['-priority', 'due_date', '-created_at']
    date_hierarchy = 'due_date'

    def is_overdue(self, obj):
        return obj.is_overdue()
    is_overdue.short_description = '是否过期'
    is_overdue.boolean = True


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'name', 'code', 'notification_type', 'channel', 'status', 'created_at'
    ]
    list_filter = ['notification_type', 'channel', 'status', 'created_at']
    search_fields = ['name', 'code', 'title_template', 'content_template']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['code']
    fieldsets = (
        ('基本信息', {
            'fields': ('name', 'code', 'notification_type', 'channel', 'status')
        }),
        ('模板内容', {
            'fields': ('title_template', 'content_template', 'variables')
        }),
        ('其他信息', {
            'fields': ('description',),
        }),
    )


@admin.register(NotificationQueue)
class NotificationQueueAdmin(admin.ModelAdmin):
    list_display = [
        'notification', 'channel', 'status', 'priority',
        'scheduled_time', 'send_time', 'retry_count', 'created_at'
    ]
    list_filter = ['channel', 'status', 'created_at']
    search_fields = ['notification__notification_no', 'notification__title']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['notification']
    ordering = ['-priority', 'scheduled_time', 'created_at']
    date_hierarchy = 'scheduled_time'
