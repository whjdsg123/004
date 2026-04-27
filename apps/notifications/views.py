from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
from .models import (
    Notification, TodoItem, NotificationTemplate, NotificationQueue,
    NotificationType, NotificationPriority, NotificationChannel
)
from .serializers import (
    NotificationSerializer, TodoItemSerializer,
    NotificationTemplateSerializer, NotificationQueueSerializer
)


class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['notification_type', 'priority', 'channel', 'status']
    search_fields = ['notification_no', 'title', 'content']

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        queryset = queryset.filter(Q(recipient=user) | Q(sender=user))
        
        unread = self.request.query_params.get('unread')
        if unread and unread.lower() == 'true':
            queryset = queryset.filter(status=Notification.Status.SENT)
        
        my_notifications = self.request.query_params.get('my_notifications')
        if my_notifications and my_notifications.lower() == 'true':
            queryset = queryset.filter(recipient=user)
        
        return queryset

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = Notification.objects.filter(created_at__date=datetime.today().date()).count() + 1
        notification_no = f'NT{today}{count:04d}'
        serializer.save(notification_no=notification_no, sender=self.request.user)

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        notification = self.get_object()
        
        if notification.recipient != request.user:
            return Response(
                {'status': 'error', 'message': '只能标记自己收到的通知为已读'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        notification.mark_as_read()
        return Response({'status': 'success', 'message': '已标记为已读'})

    @action(detail=False, methods=['post'])
    def mark_all_as_read(self, request):
        notifications = Notification.objects.filter(
            recipient=request.user,
            status=Notification.Status.SENT
        )
        count = notifications.count()
        
        for notification in notifications:
            notification.mark_as_read()
        
        return Response({
            'status': 'success',
            'message': f'已标记 {count} 条通知为已读'
        })

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        count = Notification.objects.filter(
            recipient=request.user,
            status=Notification.Status.SENT
        ).count()
        
        return Response({
            'unread_count': count
        })

    @action(detail=False, methods=['get'])
    def my_notifications(self, request):
        notifications = Notification.objects.filter(
            recipient=request.user
        ).order_by('-created_at')[:50]
        
        serializer = self.get_serializer(notifications, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def send_notification(self, request):
        recipient_id = request.data.get('recipient_id')
        title = request.data.get('title')
        content = request.data.get('content')
        notification_type = request.data.get('notification_type', 'other')
        priority = request.data.get('priority', 'medium')
        channel = request.data.get('channel', 'in_app')
        
        if not recipient_id or not title or not content:
            return Response(
                {'status': 'error', 'message': '请提供接收人、标题和内容'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from django.contrib.auth import get_user_model
        User = get_user_model()
        try:
            recipient = User.objects.get(id=recipient_id)
        except User.DoesNotExist:
            return Response(
                {'status': 'error', 'message': '接收人不存在'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = Notification.objects.filter(created_at__date=datetime.today().date()).count() + 1
        notification_no = f'NT{today}{count:04d}'
        
        notification = Notification.objects.create(
            notification_no=notification_no,
            title=title,
            content=content,
            notification_type=notification_type,
            priority=priority,
            channel=channel,
            sender=request.user,
            recipient=recipient,
            status=Notification.Status.PENDING
        )
        
        if channel == 'in_app':
            notification.mark_as_sent()
        
        return Response({
            'status': 'success',
            'message': '通知已发送',
            'notification': NotificationSerializer(notification).data
        })


class TodoItemViewSet(viewsets.ModelViewSet):
    queryset = TodoItem.objects.all()
    serializer_class = TodoItemSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'priority', 'todo_type']
    search_fields = ['todo_no', 'title', 'description']

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        queryset = queryset.filter(Q(assignee=user) | Q(creator=user))
        
        my_todos = self.request.query_params.get('my_todos')
        if my_todos and my_todos.lower() == 'true':
            queryset = queryset.filter(assignee=user)
        
        pending = self.request.query_params.get('pending')
        if pending and pending.lower() == 'true':
            queryset = queryset.filter(status__in=[
                TodoItem.Status.PENDING,
                TodoItem.Status.IN_PROGRESS
            ])
        
        overdue = self.request.query_params.get('overdue')
        if overdue and overdue.lower() == 'true':
            queryset = [t for t in queryset if t.is_overdue()]
        
        return queryset

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = TodoItem.objects.filter(created_at__date=datetime.today().date()).count() + 1
        todo_no = f'TD{today}{count:04d}'
        serializer.save(todo_no=todo_no, creator=self.request.user)

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        todo = self.get_object()
        
        if todo.status != TodoItem.Status.PENDING:
            return Response(
                {'status': 'error', 'message': '只能开始待处理的待办'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if todo.assignee != request.user and not request.user.is_staff:
            return Response(
                {'status': 'error', 'message': '只能开始自己的待办'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        todo.mark_as_in_progress()
        return Response({'status': 'success', 'message': '已开始处理'})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        todo = self.get_object()
        
        if todo.status not in [TodoItem.Status.PENDING, TodoItem.Status.IN_PROGRESS]:
            return Response(
                {'status': 'error', 'message': '只能完成待处理或处理中的待办'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if todo.assignee != request.user and not request.user.is_staff:
            return Response(
                {'status': 'error', 'message': '只能完成自己的待办'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        comment = request.data.get('comment', '')
        todo.mark_as_completed(comment)
        return Response({'status': 'success', 'message': '待办已完成'})

    @action(detail=False, methods=['get'])
    def dashboard_stats(self, request):
        user = request.user
        
        total = TodoItem.objects.filter(assignee=user).count()
        pending = TodoItem.objects.filter(
            assignee=user,
            status=TodoItem.Status.PENDING
        ).count()
        in_progress = TodoItem.objects.filter(
            assignee=user,
            status=TodoItem.Status.IN_PROGRESS
        ).count()
        completed = TodoItem.objects.filter(
            assignee=user,
            status=TodoItem.Status.COMPLETED
        ).count()
        
        all_user_todos = TodoItem.objects.filter(assignee=user)
        overdue_count = sum(1 for t in all_user_todos if t.is_overdue())
        
        by_priority = {}
        for priority_choice in TodoItem.Priority.choices:
            by_priority[priority_choice[0]] = TodoItem.objects.filter(
                assignee=user,
                priority=priority_choice[0],
                status__in=[TodoItem.Status.PENDING, TodoItem.Status.IN_PROGRESS]
            ).count()
        
        return Response({
            'total': total,
            'pending': pending,
            'in_progress': in_progress,
            'completed': completed,
            'overdue': overdue_count,
            'by_priority': by_priority
        })

    @action(detail=False, methods=['get'])
    def my_pending(self, request):
        todos = TodoItem.objects.filter(
            assignee=request.user,
            status__in=[TodoItem.Status.PENDING, TodoItem.Status.IN_PROGRESS]
        ).order_by('-priority', 'due_date')
        
        serializer = self.get_serializer(todos, many=True)
        return Response(serializer.data)


class NotificationTemplateViewSet(viewsets.ModelViewSet):
    queryset = NotificationTemplate.objects.all()
    serializer_class = NotificationTemplateSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['notification_type', 'channel', 'status']
    search_fields = ['name', 'code', 'title_template', 'content_template']

    @action(detail=True, methods=['post'])
    def render(self, request, pk=None):
        template = self.get_object()
        context = request.data.get('context', {})
        
        rendered_title = template.render_title(context)
        rendered_content = template.render_content(context)
        
        return Response({
            'title': rendered_title,
            'content': rendered_content
        })

    @action(detail=True, methods=['post'])
    def send(self, request, pk=None):
        template = self.get_object()
        recipient_id = request.data.get('recipient_id')
        context = request.data.get('context', {})
        
        if not recipient_id:
            return Response(
                {'status': 'error', 'message': '请提供接收人'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from django.contrib.auth import get_user_model
        User = get_user_model()
        try:
            recipient = User.objects.get(id=recipient_id)
        except User.DoesNotExist:
            return Response(
                {'status': 'error', 'message': '接收人不存在'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        rendered_title = template.render_title(context)
        rendered_content = template.render_content(context)
        
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = Notification.objects.filter(created_at__date=datetime.today().date()).count() + 1
        notification_no = f'NT{today}{count:04d}'
        
        notification = Notification.objects.create(
            notification_no=notification_no,
            title=rendered_title,
            content=rendered_content,
            notification_type=template.notification_type,
            channel=template.channel,
            sender=request.user,
            recipient=recipient,
            status=Notification.Status.PENDING
        )
        
        if template.channel == 'in_app':
            notification.mark_as_sent()
        
        return Response({
            'status': 'success',
            'message': '通知已发送',
            'notification': NotificationSerializer(notification).data
        })


class NotificationQueueViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = NotificationQueue.objects.all()
    serializer_class = NotificationQueueSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['channel', 'status', 'priority']
    search_fields = ['notification__notification_no', 'notification__title']

    @action(detail=False, methods=['get'])
    def pending(self, request):
        pending_queues = NotificationQueue.objects.filter(
            status__in=[
                NotificationQueue.Status.PENDING,
                NotificationQueue.Status.RETRY
            ]
        ).order_by('-priority', 'scheduled_time')
        
        serializer = self.get_serializer(pending_queues, many=True)
        
        total_count = pending_queues.count()
        
        return Response({
            'total_count': total_count,
            'queues': serializer.data
        })

    @action(detail=False, methods=['get'])
    failed(self, request):
        failed_queues = NotificationQueue.objects.filter(
            status=NotificationQueue.Status.FAILED
        ).order_by('-created_at')
        
        serializer = self.get_serializer(failed_queues, many=True)
        return Response({
            'count': len(serializer.data),
            'queues': serializer.data
        })
