from django.db import models
from django.utils.translation import gettext_lazy as _
from simple_history.models import HistoricalRecords
from django.contrib.auth import get_user_model

User = get_user_model()


class ToolCategory(models.Model):
    name = models.CharField(max_length=100, verbose_name=_('工具类别名称'))
    code = models.CharField(max_length=50, unique=True, verbose_name=_('工具类别编码'))
    description = models.TextField(blank=True, null=True, verbose_name=_('描述'))
    min_skill_level = models.CharField(
        max_length=20,
        default='beginner',
        verbose_name=_('最低技能等级要求')
    )
    is_active = models.BooleanField(default=True, verbose_name=_('是否启用'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('工具类别')
        verbose_name_plural = _('工具类别')
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class Tool(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = 'available', _('可用')
        IN_USE = 'in_use', _('使用中')
        MAINTENANCE = 'maintenance', _('维护中')
        RESERVED = 'reserved', _('已预约')
        SCRAPPED = 'scrapped', _('已报废')

    class ToolType(models.TextChoices):
        TOOL = 'tool', _('工具')
        INSTRUMENT = 'instrument', _('仪器')
        EQUIPMENT = 'equipment', _('设备')

    name = models.CharField(max_length=200, verbose_name=_('工具名称'))
    tool_code = models.CharField(max_length=100, unique=True, verbose_name=_('工具编号'))
    tool_type = models.CharField(
        max_length=20,
        choices=ToolType.choices,
        default=ToolType.TOOL,
        verbose_name=_('工具类型')
    )
    category = models.ForeignKey(
        ToolCategory,
        on_delete=models.PROTECT,
        related_name='tools',
        verbose_name=_('工具类别')
    )
    specification = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('规格型号'))
    serial_number = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('序列号'))
    manufacturer = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('生产厂商'))
    qr_code = models.CharField(max_length=200, unique=True, blank=True, null=True, verbose_name=_('二维码'))
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
        verbose_name=_('状态')
    )
    location = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('存放位置'))
    purchase_date = models.DateField(blank=True, null=True, verbose_name=_('采购日期'))
    purchase_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name=_('采购价格')
    )
    min_skill_level = models.CharField(
        max_length=20,
        default='beginner',
        verbose_name=_('最低技能等级要求')
    )
    require_approval = models.BooleanField(default=False, verbose_name=_('是否需要审批'))
    max_usage_hours = models.IntegerField(blank=True, null=True, verbose_name=_('最大使用时长(小时)'))
    total_usage_hours = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name=_('累计使用时长(小时)')
    )
    energy_consumption_rate = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name=_('能耗速率(单位/小时)')
    )
    total_energy_consumption = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name=_('累计能耗')
    )
    warranty_start = models.DateField(blank=True, null=True, verbose_name=_('质保开始日期'))
    warranty_end = models.DateField(blank=True, null=True, verbose_name=_('质保结束日期'))
    calibration_cycle_days = models.IntegerField(blank=True, null=True, verbose_name=_('校准周期(天)'))
    last_calibration_date = models.DateField(blank=True, null=True, verbose_name=_('上次校准日期'))
    next_calibration_date = models.DateField(blank=True, null=True, verbose_name=_('下次校准日期'))
    description = models.TextField(blank=True, null=True, verbose_name=_('描述'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('高值工具/仪器')
        verbose_name_plural = _('高值工具/仪器')
        ordering = ['tool_code']

    def __str__(self):
        return f"{self.tool_code} - {self.name}"

    def can_user_use(self, user):
        skill_levels = ['beginner', 'intermediate', 'advanced', 'expert']
        user_level = skill_levels.index(user.skill_level) if hasattr(user, 'skill_level') else 0
        required_level = skill_levels.index(self.min_skill_level)
        return user_level >= required_level

    def save(self, *args, **kwargs):
        if self.last_calibration_date and self.calibration_cycle_days:
            from datetime import timedelta
            self.next_calibration_date = self.last_calibration_date + timedelta(days=self.calibration_cycle_days)
        super().save(*args, **kwargs)


class ToolReservation(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', _('待审批')
        APPROVED = 'approved', _('已批准')
        REJECTED = 'rejected', _('已拒绝')
        IN_USE = 'in_use', _('使用中')
        COMPLETED = 'completed', _('已完成')
        CANCELLED = 'cancelled', _('已取消')

    reservation_no = models.CharField(max_length=50, unique=True, verbose_name=_('预约单号'))
    tool = models.ForeignKey(
        Tool,
        on_delete=models.PROTECT,
        related_name='reservations',
        verbose_name=_('工具')
    )
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='tool_reservations',
        verbose_name=_('预约人')
    )
    purpose = models.TextField(verbose_name=_('使用目的'))
    start_time = models.DateTimeField(verbose_name=_('预计开始时间'))
    end_time = models.DateTimeField(verbose_name=_('预计结束时间'))
    actual_start_time = models.DateTimeField(blank=True, null=True, verbose_name=_('实际开始时间'))
    actual_end_time = models.DateTimeField(blank=True, null=True, verbose_name=_('实际结束时间'))
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name=_('状态')
    )
    approver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_tool_reservations',
        verbose_name=_('审批人')
    )
    approval_comment = models.TextField(blank=True, null=True, verbose_name=_('审批意见'))
    approval_date = models.DateTimeField(blank=True, null=True, verbose_name=_('审批时间'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('工具预约')
        verbose_name_plural = _('工具预约')
        ordering = ['-created_at']

    def __str__(self):
        return self.reservation_no

    @property
    def expected_duration_hours(self):
        return (self.end_time - self.start_time).total_seconds() / 3600

    @property
    def actual_duration_hours(self):
        if self.actual_start_time and self.actual_end_time:
            return (self.actual_end_time - self.actual_start_time).total_seconds() / 3600
        return None


class ToolUsageRecord(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', _('使用中')
        COMPLETED = 'completed', _('已完成')
        CANCELLED = 'cancelled', _('已取消')

    tool = models.ForeignKey(
        Tool,
        on_delete=models.PROTECT,
        related_name='usage_records',
        verbose_name=_('工具')
    )
    reservation = models.ForeignKey(
        ToolReservation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='usage_records',
        verbose_name=_('关联预约')
    )
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='tool_usages',
        verbose_name=_('使用人')
    )
    qr_scan_time = models.DateTimeField(verbose_name=_('扫码开机时间'))
    start_time = models.DateTimeField(verbose_name=_('开始使用时间'))
    end_time = models.DateTimeField(blank=True, null=True, verbose_name=_('结束使用时间'))
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name=_('状态')
    )
    usage_hours = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name=_('使用时长(小时)')
    )
    energy_consumption = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name=_('能耗')
    )
    usage_purpose = models.TextField(verbose_name=_('使用用途'))
    before_status = models.TextField(blank=True, null=True, verbose_name=_('使用前状态'))
    after_status = models.TextField(blank=True, null=True, verbose_name=_('使用后状态'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('工具使用记录')
        verbose_name_plural = _('工具使用记录')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.tool.tool_code}-{self.user.username}-{self.start_time}"

    def complete_usage(self):
        from django.utils import timezone
        self.end_time = timezone.now()
        self.status = self.Status.COMPLETED
        if self.start_time and self.end_time:
            self.usage_hours = (self.end_time - self.start_time).total_seconds() / 3600
        if self.tool.energy_consumption_rate and self.usage_hours:
            self.energy_consumption = self.tool.energy_consumption_rate * self.usage_hours
        self.save()

        self.tool.total_usage_hours += self.usage_hours
        self.tool.total_energy_consumption += self.energy_consumption
        self.tool.status = Tool.Status.AVAILABLE
        self.tool.save()


class ToolMaintenance(models.Model):
    class Type(models.TextChoices):
        ROUTINE = 'routine', _('常规维护')
        CALIBRATION = 'calibration', _('校准')
        REPAIR = 'repair', _('维修')
        INSPECTION = 'inspection', _('检查')

    class Status(models.TextChoices):
        PENDING = 'pending', _('待处理')
        IN_PROGRESS = 'in_progress', _('处理中')
        COMPLETED = 'completed', _('已完成')
        CANCELLED = 'cancelled', _('已取消')

    tool = models.ForeignKey(
        Tool,
        on_delete=models.PROTECT,
        related_name='maintenance_records',
        verbose_name=_('工具')
    )
    maintenance_type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.ROUTINE,
        verbose_name=_('维护类型')
    )
    title = models.CharField(max_length=200, verbose_name=_('标题'))
    description = models.TextField(verbose_name=_('维护描述'))
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name=_('状态')
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='tool_maintenances',
        verbose_name=_('操作人')
    )
    scheduled_date = models.DateField(verbose_name=_('计划日期'))
    start_time = models.DateTimeField(blank=True, null=True, verbose_name=_('开始时间'))
    end_time = models.DateTimeField(blank=True, null=True, verbose_name=_('结束时间'))
    result = models.TextField(blank=True, null=True, verbose_name=_('维护结果'))
    cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name=_('维护费用')
    )
    next_maintenance_date = models.DateField(blank=True, null=True, verbose_name=_('下次维护日期'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('工具维护记录')
        verbose_name_plural = _('工具维护记录')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.tool.tool_code}-{self.maintenance_type}-{self.scheduled_date}"
