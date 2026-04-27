from django.db import models
from django.utils.translation import gettext_lazy as _
from simple_history.models import HistoricalRecords
from django.contrib.auth import get_user_model
from apps.devices.models import Device

User = get_user_model()


class RepairCategory(models.Model):
    name = models.CharField(max_length=100, verbose_name=_('故障类别名称'))
    code = models.CharField(max_length=50, unique=True, verbose_name=_('故障类别编码'))
    description = models.TextField(blank=True, null=True, verbose_name=_('描述'))
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children',
        verbose_name=_('父类别')
    )
    is_active = models.BooleanField(default=True, verbose_name=_('是否启用'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('故障类别')
        verbose_name_plural = _('故障类别')
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class RepairHistoryCase(models.Model):
    class Severity(models.TextChoices):
        LOW = 'low', _('低')
        MEDIUM = 'medium', _('中')
        HIGH = 'high', _('高')
        CRITICAL = 'critical', _('严重')

    title = models.CharField(max_length=200, verbose_name=_('案例标题'))
    device = models.ForeignKey(
        Device,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='history_cases',
        verbose_name=_('相关设备')
    )
    category = models.ForeignKey(
        RepairCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='history_cases',
        verbose_name=_('故障类别')
    )
    symptom_description = models.TextField(verbose_name=_('故障现象描述'))
    cause_analysis = models.TextField(blank=True, null=True, verbose_name=_('原因分析'))
    solution = models.TextField(verbose_name=_('解决方案'))
    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.MEDIUM,
        verbose_name=_('严重程度')
    )
    resolution_time_hours = models.IntegerField(blank=True, null=True, verbose_name=_('解决时长(小时)'))
    keywords = models.CharField(max_length=500, blank=True, null=True, verbose_name=_('关键词'))
    is_verified = models.BooleanField(default=False, verbose_name=_('是否已验证'))
    view_count = models.IntegerField(default=0, verbose_name=_('查看次数'))
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_history_cases',
        verbose_name=_('创建人')
    )
    verified_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_history_cases',
        verbose_name=_('验证人')
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('历史案例')
        verbose_name_plural = _('历史案例')
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class RepairReport(models.Model):
    class Priority(models.TextChoices):
        LOW = 'low', _('低')
        MEDIUM = 'medium', _('中')
        HIGH = 'high', _('高')
        URGENT = 'urgent', _('紧急')

    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        SUBMITTED = 'submitted', _('已提交')
        ASSIGNED = 'assigned', _('已分配')
        IN_PROGRESS = 'in_progress', _('处理中')
        PENDING_REVIEW = 'pending_review', _('待审核')
        COMPLETED = 'completed', _('已完成')
        REJECTED = 'rejected', _('已驳回')
        CANCELLED = 'cancelled', _('已取消')

    report_no = models.CharField(max_length=50, unique=True, verbose_name=_('报修单号'))
    device = models.ForeignKey(
        Device,
        on_delete=models.PROTECT,
        related_name='repair_reports',
        verbose_name=_('故障设备')
    )
    category = models.ForeignKey(
        RepairCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='repair_reports',
        verbose_name=_('故障类别')
    )
    title = models.CharField(max_length=200, verbose_name=_('故障标题'))
    description = models.TextField(verbose_name=_('故障描述'))
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name=_('优先级')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name=_('状态')
    )
    reporter = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='reported_repairs',
        verbose_name=_('报修人')
    )
    assignee = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_repairs',
        verbose_name=_('处理人')
    )
    reviewer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_repairs',
        verbose_name=_('审核人')
    )
    matched_cases = models.ManyToManyField(
        RepairHistoryCase,
        blank=True,
        related_name='matching_reports',
        verbose_name=_('匹配的历史案例')
    )
    submit_time = models.DateTimeField(blank=True, null=True, verbose_name=_('提交时间'))
    assign_time = models.DateTimeField(blank=True, null=True, verbose_name=_('分配时间'))
    start_time = models.DateTimeField(blank=True, null=True, verbose_name=_('开始处理时间'))
    complete_time = models.DateTimeField(blank=True, null=True, verbose_name=_('完成时间'))
    review_time = models.DateTimeField(blank=True, null=True, verbose_name=_('审核时间'))
    solution = models.TextField(blank=True, null=True, verbose_name=_('解决方案'))
    root_cause = models.TextField(blank=True, null=True, verbose_name=_('根本原因'))
    preventive_measures = models.TextField(blank=True, null=True, verbose_name=_('预防措施'))
    review_comment = models.TextField(blank=True, null=True, verbose_name=_('审核意见'))
    estimated_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name=_('预估费用')
    )
    actual_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name=_('实际费用')
    )
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('故障报修')
        verbose_name_plural = _('故障报修')
        ordering = ['-created_at']

    def __str__(self):
        return self.report_no

    @property
    def resolution_time(self):
        if self.complete_time and self.submit_time:
            return (self.complete_time - self.submit_time).total_seconds() / 3600
        return None


class RepairProgress(models.Model):
    repair_report = models.ForeignKey(
        RepairReport,
        on_delete=models.CASCADE,
        related_name='progress_records',
        verbose_name=_('报修单')
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        verbose_name=_('操作人')
    )
    from_status = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name=_('原状态')
    )
    to_status = models.CharField(
        max_length=20,
        verbose_name=_('新状态')
    )
    action = models.CharField(max_length=100, verbose_name=_('操作动作'))
    description = models.TextField(verbose_name=_('操作描述'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))

    class Meta:
        verbose_name = _('报修进度记录')
        verbose_name_plural = _('报修进度记录')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.repair_report.report_no}-{self.action}"


class RepairSparePartUsage(models.Model):
    repair_report = models.ForeignKey(
        RepairReport,
        on_delete=models.CASCADE,
        related_name='spare_part_usages',
        verbose_name=_('报修单')
    )
    spare_part = models.ForeignKey(
        'spare_parts.SparePart',
        on_delete=models.PROTECT,
        verbose_name=_('备件')
    )
    quantity = models.IntegerField(verbose_name=_('数量'))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('单价'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('总金额'))
    usage_purpose = models.CharField(max_length=200, verbose_name=_('使用用途'))
    operator = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        verbose_name=_('操作人')
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))

    class Meta:
        verbose_name = _('维修备件使用')
        verbose_name_plural = _('维修备件使用')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.repair_report.report_no}-{self.spare_part.part_code}"

    def save(self, *args, **kwargs):
        self.total_amount = self.unit_price * self.quantity
        super().save(*args, **kwargs)


class RepairComment(models.Model):
    repair_report = models.ForeignKey(
        RepairReport,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name=_('报修单')
    )
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        verbose_name=_('评论人')
    )
    content = models.TextField(verbose_name=_('评论内容'))
    is_internal = models.BooleanField(default=False, verbose_name=_('是否内部评论'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('报修评论')
        verbose_name_plural = _('报修评论')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.repair_report.report_no}-{self.user.username}"
