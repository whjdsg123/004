from django.db import models
from django.utils.translation import gettext_lazy as _
from simple_history.models import HistoricalRecords
from django.contrib.auth import get_user_model

User = get_user_model()


class NotificationChannel(models.TextChoices):
    IN_APP = 'in_app', _('站内信')
    EMAIL = 'email', _('邮件')
    SMS = 'sms', _('短信')
    WECHAT = 'wechat', _('微信')


class NotificationType(models.TextChoices):
    MAINTENANCE_REMINDER = 'maintenance_reminder', _('维保到期提醒')
    REPAIR_PENDING = 'repair_pending', _('报修单待处理')
    REPAIR_ASSIGNED = 'repair_assigned', _('报修单已分配')
    REPAIR_COMPLETED = 'repair_completed', _('报修单已完成')
    SPARE_PART_LOW_STOCK = 'spare_part_low_stock', _('备件库存预警')
    SPARE_PART_REQUEST = 'spare_part_request', _('备件采购申请')
    TOOL_RESERVATION = 'tool_reservation', _('工具预约提醒')
    TOOL_USAGE_EXPIRED = 'tool_usage_expired', _('工具使用超时')
    BUDGET_APPROVAL = 'budget_approval', _('预算审批提醒')
    BUDGET_EXCEEDED = 'budget_exceeded', _('预算超限提醒')
    DEVICE_SCRAP = 'device_scrap', _('设备报废提醒')
    SYSTEM_ANNOUNCEMENT = 'system_announcement', _('系统公告')
    TASK_REMINDER = 'task_reminder', _('任务提醒')
    OTHER = 'other', _('其他')


class NotificationPriority(models.TextChoices):
    LOW = 'low', _('低')
    MEDIUM = 'medium', _('中')
    HIGH = 'high', _('高')
    URGENT = 'urgent', _('紧急')


class Notification(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', _('待发送')
        SENT = 'sent', _('已发送')
        READ = 'read', _('已读')
        FAILED = 'failed', _('发送失败')

    notification_no = models.CharField(max_length=50, unique=True, verbose_name=_('通知编号'))
    title = models.CharField(max_length=200, verbose_name=_('通知标题'))
    content = models.TextField(verbose_name=_('通知内容'))
    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        default=NotificationType.OTHER,
        verbose_name=_('通知类型')
    )
    priority = models.CharField(
        max_length=20,
        choices=NotificationPriority.choices,
        default=NotificationPriority.MEDIUM,
        verbose_name=_('优先级')
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications',
        verbose_name=_('发送人')
    )
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='received_notifications',
        verbose_name=_('接收人')
    )
    channel = models.CharField(
        max_length=20,
        choices=NotificationChannel.choices,
        default=NotificationChannel.IN_APP,
        verbose_name=_('通知渠道')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name=_('状态')
    )
    related_model = models.CharField(max_length=50, blank=True, null=True, verbose_name=_('关联模型'))
    related_id = models.IntegerField(blank=True, null=True, verbose_name=_('关联ID'))
    send_time = models.DateTimeField(blank=True, null=True, verbose_name=_('发送时间'))
    read_time = models.DateTimeField(blank=True, null=True, verbose_name=_('读取时间'))
    error_message = models.TextField(blank=True, null=True, verbose_name=_('错误信息'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('消息通知')
        verbose_name_plural = _('消息通知')
        ordering = ['-created_at', '-priority']

    def __str__(self):
        return f"{self.notification_no}-{self.title}"

    def mark_as_read(self):
        from django.utils import timezone
        self.status = self.Status.READ
        self.read_time = timezone.now()
        self.save()

    def mark_as_sent(self):
        from django.utils import timezone
        self.status = self.Status.SENT
        self.send_time = timezone.now()
        self.save()


class TodoItem(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', _('待处理')
        IN_PROGRESS = 'in_progress', _('处理中')
        COMPLETED = 'completed', _('已完成')
        CANCELLED = 'cancelled', _('已取消')
        EXPIRED = 'expired', _('已过期')

    class Priority(models.TextChoices):
        LOW = 'low', _('低')
        MEDIUM = 'medium', _('中')
        HIGH = 'high', _('高')
        URGENT = 'urgent', _('紧急')

    todo_no = models.CharField(max_length=50, unique=True, verbose_name=_('待办编号'))
    title = models.CharField(max_length=200, verbose_name=_('待办标题'))
    description = models.TextField(blank=True, null=True, verbose_name=_('待办描述'))
    assignee = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='todo_items',
        verbose_name=_('待办人')
    )
    creator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_todos',
        verbose_name=_('创建人')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name=_('状态')
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name=_('优先级')
    )
    todo_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        default=NotificationType.TASK_REMINDER,
        verbose_name=_('待办类型')
    )
    related_model = models.CharField(max_length=50, blank=True, null=True, verbose_name=_('关联模型'))
    related_id = models.IntegerField(blank=True, null=True, verbose_name=_('关联ID'))
    due_date = models.DateTimeField(blank=True, null=True, verbose_name=_('截止日期'))
    reminder_time = models.DateTimeField(blank=True, null=True, verbose_name=_('提醒时间'))
    reminder_sent = models.BooleanField(default=False, verbose_name=_('提醒已发送'))
    completion_time = models.DateTimeField(blank=True, null=True, verbose_name=_('完成时间'))
    completion_comment = models.TextField(blank=True, null=True, verbose_name=_('完成备注'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('待办事项')
        verbose_name_plural = _('待办事项')
        ordering = ['-priority', 'due_date', '-created_at']

    def __str__(self):
        return f"{self.todo_no}-{self.title}"

    def mark_as_completed(self, comment=''):
        from django.utils import timezone
        self.status = self.Status.COMPLETED
        self.completion_time = timezone.now()
        self.completion_comment = comment
        self.save()

    def mark_as_in_progress(self):
        self.status = self.Status.IN_PROGRESS
        self.save()

    def is_overdue(self):
        from django.utils import timezone
        if self.due_date and self.status in [self.Status.PENDING, self.Status.IN_PROGRESS]:
            return timezone.now() > self.due_date
        return False


class NotificationTemplate(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        ACTIVE = 'active', _('启用')
        INACTIVE = 'inactive', _('停用')

    name = models.CharField(max_length=100, unique=True, verbose_name=_('模板名称'))
    code = models.CharField(max_length=50, unique=True, verbose_name=_('模板编码'))
    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        default=NotificationType.OTHER,
        verbose_name=_('通知类型')
    )
    channel = models.CharField(
        max_length=20,
        choices=NotificationChannel.choices,
        default=NotificationChannel.IN_APP,
        verbose_name=_('通知渠道')
    )
    title_template = models.CharField(max_length=500, verbose_name=_('标题模板'))
    content_template = models.TextField(verbose_name=_('内容模板'))
    variables = models.TextField(blank=True, null=True, verbose_name=_('可用变量'))
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name=_('状态')
    )
    description = models.TextField(blank=True, null=True, verbose_name=_('描述'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('消息模板')
        verbose_name_plural = _('消息模板')
        ordering = ['code']

    def __str__(self):
        return f"{self.code}-{self.name}"

    def render_title(self, context):
        from string import Template
        return Template(self.title_template).safe_substitute(context)

    def render_content(self, context):
        from string import Template
        return Template(self.content_template).safe_substitute(context)


class NotificationQueue(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', _('待发送')
        SENDING = 'sending', _('发送中')
        SENT = 'sent', _('已发送')
        FAILED = 'failed', _('发送失败')
        RETRY = 'retry', _('重试中')

    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name='queue_items',
        verbose_name=_('关联通知')
    )
    recipient_email = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('接收邮箱'))
    recipient_phone = models.CharField(max_length=20, blank=True, null=True, verbose_name=_('接收电话'))
    channel = models.CharField(
        max_length=20,
        choices=NotificationChannel.choices,
        verbose_name=_('通知渠道')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name=_('状态')
    )
    priority = models.IntegerField(default=0, verbose_name=_('优先级'))
    scheduled_time = models.DateTimeField(blank=True, null=True, verbose_name=_('计划发送时间'))
    send_time = models.DateTimeField(blank=True, null=True, verbose_name=_('实际发送时间'))
    retry_count = models.IntegerField(default=0, verbose_name=_('重试次数'))
    max_retries = models.IntegerField(default=3, verbose_name=_('最大重试次数'))
    error_message = models.TextField(blank=True, null=True, verbose_name=_('错误信息'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('消息队列')
        verbose_name_plural = _('消息队列')
        ordering = ['-priority', 'scheduled_time', 'created_at']

    def __str__(self):
        return f"{self.notification.notification_no}-{self.channel}-{self.status}"
