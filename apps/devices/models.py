from django.db import models
from django.utils.translation import gettext_lazy as _
from simple_history.models import HistoricalRecords
from django.contrib.auth import get_user_model

User = get_user_model()


class DeviceType(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name=_('设备类型名称'))
    code = models.CharField(max_length=50, unique=True, verbose_name=_('设备类型编码'))
    description = models.TextField(blank=True, null=True, verbose_name=_('描述'))
    parent = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='children',
        verbose_name=_('父类型')
    )
    is_active = models.BooleanField(default=True, verbose_name=_('是否启用'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('设备类型')
        verbose_name_plural = _('设备类型')
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class Device(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        PURCHASING = 'purchasing', _('采购中')
        IN_STOCK = 'in_stock', _('入库')
        IN_USE = 'in_use', _('使用中')
        MAINTENANCE = 'maintenance', _('维修中')
        SCRAPPED = 'scrapped', _('已报废')
        IDLE = 'idle', _('闲置')

    name = models.CharField(max_length=200, verbose_name=_('设备名称'))
    device_code = models.CharField(max_length=100, unique=True, verbose_name=_('设备编号'))
    device_type = models.ForeignKey(
        DeviceType, 
        on_delete=models.PROTECT, 
        related_name='devices',
        verbose_name=_('设备类型')
    )
    specification = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('规格型号'))
    serial_number = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('序列号'))
    manufacturer = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('生产厂商'))
    purchase_date = models.DateField(blank=True, null=True, verbose_name=_('采购日期'))
    purchase_price = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        blank=True, 
        null=True,
        verbose_name=_('采购价格')
    )
    supplier = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('供应商'))
    location = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('存放位置'))
    status = models.CharField(
        max_length=20, 
        choices=Status.choices, 
        default=Status.DRAFT,
        verbose_name=_('状态')
    )
    current_user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='using_devices',
        verbose_name=_('当前使用人')
    )
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('所属部门'))
    warranty_start = models.DateField(blank=True, null=True, verbose_name=_('质保开始日期'))
    warranty_end = models.DateField(blank=True, null=True, verbose_name=_('质保结束日期'))
    maintenance_cycle_days = models.IntegerField(
        default=365, 
        blank=True, 
        null=True,
        verbose_name=_('维护周期(天)')
    )
    last_maintenance_date = models.DateField(blank=True, null=True, verbose_name=_('上次维护日期'))
    next_maintenance_date = models.DateField(blank=True, null=True, verbose_name=_('下次维护日期'))
    description = models.TextField(blank=True, null=True, verbose_name=_('设备描述'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('设备')
        verbose_name_plural = _('设备')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.device_code} - {self.name}"

    def save(self, *args, **kwargs):
        if self.last_maintenance_date and self.maintenance_cycle_days:
            from datetime import timedelta
            self.next_maintenance_date = self.last_maintenance_date + timedelta(days=self.maintenance_cycle_days)
        super().save(*args, **kwargs)


class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        SUBMITTED = 'submitted', _('已提交')
        APPROVED = 'approved', _('已审批')
        PURCHASING = 'purchasing', _('采购中')
        COMPLETED = 'completed', _('已完成')
        CANCELLED = 'cancelled', _('已取消')

    order_no = models.CharField(max_length=50, unique=True, verbose_name=_('采购单号'))
    device_type = models.ForeignKey(
        DeviceType, 
        on_delete=models.PROTECT,
        verbose_name=_('设备类型')
    )
    device_name = models.CharField(max_length=200, verbose_name=_('设备名称'))
    specification = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('规格型号'))
    quantity = models.IntegerField(default=1, verbose_name=_('数量'))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('单价'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('总金额'))
    supplier = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('供应商'))
    expected_delivery_date = models.DateField(blank=True, null=True, verbose_name=_('预计到货日期'))
    status = models.CharField(
        max_length=20, 
        choices=Status.choices, 
        default=Status.DRAFT,
        verbose_name=_('状态')
    )
    applicant = models.ForeignKey(
        User, 
        on_delete=models.PROTECT, 
        related_name='purchase_applications',
        verbose_name=_('申请人')
    )
    approver = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='purchase_approvals',
        verbose_name=_('审批人')
    )
    approval_date = models.DateTimeField(blank=True, null=True, verbose_name=_('审批时间'))
    delivery_date = models.DateField(blank=True, null=True, verbose_name=_('实际到货日期'))
    description = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('采购单')
        verbose_name_plural = _('采购单')
        ordering = ['-created_at']

    def __str__(self):
        return self.order_no

    def save(self, *args, **kwargs):
        self.total_amount = self.unit_price * self.quantity
        super().save(*args, **kwargs)


class StockInRecord(models.Model):
    device = models.ForeignKey(
        Device, 
        on_delete=models.PROTECT, 
        related_name='stock_in_records',
        verbose_name=_('设备')
    )
    purchase_order = models.ForeignKey(
        PurchaseOrder, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='stock_in_records',
        verbose_name=_('采购单')
    )
    stock_in_date = models.DateField(verbose_name=_('入库日期'))
    location = models.CharField(max_length=200, verbose_name=_('存放位置'))
    operator = models.ForeignKey(
        User, 
        on_delete=models.PROTECT,
        verbose_name=_('操作人')
    )
    batch_no = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('批次号'))
    quantity = models.IntegerField(default=1, verbose_name=_('数量'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))

    class Meta:
        verbose_name = _('入库记录')
        verbose_name_plural = _('入库记录')
        ordering = ['-created_at']

    def __str__(self):
        return f"入库-{self.device.device_code}-{self.stock_in_date}"


class UsageRecord(models.Model):
    device = models.ForeignKey(
        Device, 
        on_delete=models.PROTECT, 
        related_name='usage_records',
        verbose_name=_('设备')
    )
    user = models.ForeignKey(
        User, 
        on_delete=models.PROTECT,
        verbose_name=_('使用人')
    )
    usage_purpose = models.CharField(max_length=500, verbose_name=_('使用用途'))
    borrow_date = models.DateTimeField(verbose_name=_('领用日期'))
    expected_return_date = models.DateField(blank=True, null=True, verbose_name=_('预计归还日期'))
    actual_return_date = models.DateTimeField(blank=True, null=True, verbose_name=_('实际归还日期'))
    operator = models.ForeignKey(
        User, 
        on_delete=models.PROTECT,
        related_name='usage_operators',
        verbose_name=_('操作人')
    )
    status = models.CharField(max_length=50, default='使用中', verbose_name=_('状态'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('领用记录')
        verbose_name_plural = _('领用记录')
        ordering = ['-created_at']

    def __str__(self):
        return f"领用-{self.device.device_code}-{self.user.username}"


class MaintenanceRecord(models.Model):
    class Type(models.TextChoices):
        ROUTINE = 'routine', _('日常维护')
        PREVENTIVE = 'preventive', _('预防性维护')
        CORRECTIVE = 'corrective', _('故障维修')
        OVERHAUL = 'overhaul', _('大修')

    class Status(models.TextChoices):
        PENDING = 'pending', _('待处理')
        IN_PROGRESS = 'in_progress', _('处理中')
        COMPLETED = 'completed', _('已完成')
        CANCELLED = 'cancelled', _('已取消')

    device = models.ForeignKey(
        Device, 
        on_delete=models.PROTECT, 
        related_name='maintenance_records',
        verbose_name=_('设备')
    )
    maintenance_type = models.CharField(
        max_length=20, 
        choices=Type.choices, 
        default=Type.CORRECTIVE,
        verbose_name=_('维护类型')
    )
    title = models.CharField(max_length=200, verbose_name=_('标题'))
    description = models.TextField(verbose_name=_('问题描述'))
    status = models.CharField(
        max_length=20, 
        choices=Status.choices, 
        default=Status.PENDING,
        verbose_name=_('状态')
    )
    reporter = models.ForeignKey(
        User, 
        on_delete=models.PROTECT,
        related_name='maintenance_reports',
        verbose_name=_('报告人')
    )
    assignee = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='assigned_maintenances',
        verbose_name=_('处理人')
    )
    start_time = models.DateTimeField(blank=True, null=True, verbose_name=_('开始时间'))
    end_time = models.DateTimeField(blank=True, null=True, verbose_name=_('结束时间'))
    solution = models.TextField(blank=True, null=True, verbose_name=_('解决方案'))
    spare_parts_used = models.TextField(blank=True, null=True, verbose_name=_('使用备件'))
    cost = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        blank=True, 
        null=True,
        verbose_name=_('维修费用')
    )
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('维护记录')
        verbose_name_plural = _('维护记录')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.maintenance_type}-{self.device.device_code}"


class ScrapRecord(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        SUBMITTED = 'submitted', _('已提交')
        APPROVED = 'approved', _('已审批')
        COMPLETED = 'completed', _('已完成')
        REJECTED = 'rejected', _('已驳回')

    device = models.ForeignKey(
        Device, 
        on_delete=models.PROTECT, 
        related_name='scrap_records',
        verbose_name=_('设备')
    )
    scrap_no = models.CharField(max_length=50, unique=True, verbose_name=_('报废单号'))
    scrap_reason = models.TextField(verbose_name=_('报废原因'))
    applicant = models.ForeignKey(
        User, 
        on_delete=models.PROTECT,
        related_name='scrap_applications',
        verbose_name=_('申请人')
    )
    approver = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='scrap_approvals',
        verbose_name=_('审批人')
    )
    status = models.CharField(
        max_length=20, 
        choices=Status.choices, 
        default=Status.DRAFT,
        verbose_name=_('状态')
    )
    scrap_value = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        blank=True, 
        null=True,
        verbose_name=_('残值')
    )
    scrap_date = models.DateField(blank=True, null=True, verbose_name=_('报废日期'))
    approval_date = models.DateTimeField(blank=True, null=True, verbose_name=_('审批时间'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('报废记录')
        verbose_name_plural = _('报废记录')
        ordering = ['-created_at']

    def __str__(self):
        return self.scrap_no
