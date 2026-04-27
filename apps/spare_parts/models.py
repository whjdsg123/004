from django.db import models
from django.utils.translation import gettext_lazy as _
from simple_history.models import HistoricalRecords
from django.contrib.auth import get_user_model
from apps.devices.models import DeviceType

User = get_user_model()


class SparePartType(models.Model):
    name = models.CharField(max_length=100, verbose_name=_('备件类型名称'))
    code = models.CharField(max_length=50, unique=True, verbose_name=_('备件类型编码'))
    device_type = models.ForeignKey(
        DeviceType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='spare_part_types',
        verbose_name=_('适用设备类型')
    )
    description = models.TextField(blank=True, null=True, verbose_name=_('描述'))
    is_active = models.BooleanField(default=True, verbose_name=_('是否启用'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('备件类型')
        verbose_name_plural = _('备件类型')
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class SparePart(models.Model):
    class Unit(models.TextChoices):
        PIECE = 'piece', _('件')
        SET = 'set', _('套')
        KG = 'kg', _('千克')
        METER = 'meter', _('米')
        BOX = 'box', _('箱')
        OTHER = 'other', _('其他')

    name = models.CharField(max_length=200, verbose_name=_('备件名称'))
    part_code = models.CharField(max_length=100, unique=True, verbose_name=_('备件编码'))
    spare_part_type = models.ForeignKey(
        SparePartType,
        on_delete=models.PROTECT,
        related_name='spare_parts',
        verbose_name=_('备件类型')
    )
    specification = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('规格型号'))
    brand = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('品牌'))
    unit = models.CharField(
        max_length=20,
        choices=Unit.choices,
        default=Unit.PIECE,
        verbose_name=_('单位')
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name=_('单价')
    )
    stock_quantity = models.IntegerField(default=0, verbose_name=_('库存数量'))
    min_stock = models.IntegerField(default=0, verbose_name=_('最低库存'))
    max_stock = models.IntegerField(default=100, verbose_name=_('最高库存'))
    location = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('存放位置'))
    supplier = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('供应商'))
    description = models.TextField(blank=True, null=True, verbose_name=_('描述'))
    is_active = models.BooleanField(default=True, verbose_name=_('是否启用'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('备件')
        verbose_name_plural = _('备件')
        ordering = ['part_code']

    def __str__(self):
        return f"{self.part_code} - {self.name}"

    @property
    def is_low_stock(self):
        return self.stock_quantity <= self.min_stock


class SparePartStockIn(models.Model):
    spare_part = models.ForeignKey(
        SparePart,
        on_delete=models.PROTECT,
        related_name='stock_in_records',
        verbose_name=_('备件')
    )
    quantity = models.IntegerField(verbose_name=_('数量'))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('单价'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('总金额'))
    supplier = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('供应商'))
    batch_no = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('批次号'))
    location = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('存放位置'))
    operator = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        verbose_name=_('操作人')
    )
    stock_in_date = models.DateTimeField(auto_now_add=True, verbose_name=_('入库日期'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))

    class Meta:
        verbose_name = _('备件入库记录')
        verbose_name_plural = _('备件入库记录')
        ordering = ['-created_at']

    def __str__(self):
        return f"入库-{self.spare_part.part_code}-{self.quantity}"

    def save(self, *args, **kwargs):
        self.total_amount = self.unit_price * self.quantity
        super().save(*args, **kwargs)
        self.spare_part.stock_quantity += self.quantity
        self.spare_part.save()


class SparePartStockOut(models.Model):
    class Type(models.TextChoices):
        REPAIR = 'repair', _('维修领用')
        MAINTENANCE = 'maintenance', _('维护领用')
        PROJECT = 'project', _('项目领用')
        OTHER = 'other', _('其他')

    spare_part = models.ForeignKey(
        SparePart,
        on_delete=models.PROTECT,
        related_name='stock_out_records',
        verbose_name=_('备件')
    )
    quantity = models.IntegerField(verbose_name=_('数量'))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('单价'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('总金额'))
    out_type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.REPAIR,
        verbose_name=_('出库类型')
    )
    applicant = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='spare_part_applications',
        verbose_name=_('申请人')
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='spare_part_operators',
        verbose_name=_('操作人')
    )
    usage_purpose = models.TextField(verbose_name=_('用途'))
    related_device = models.CharField(max_length=200, blank=True, null=True, verbose_name=_('相关设备'))
    stock_out_date = models.DateTimeField(auto_now_add=True, verbose_name=_('出库日期'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))

    class Meta:
        verbose_name = _('备件出库记录')
        verbose_name_plural = _('备件出库记录')
        ordering = ['-created_at']

    def __str__(self):
        return f"出库-{self.spare_part.part_code}-{self.quantity}"

    def save(self, *args, **kwargs):
        self.total_amount = self.unit_price * self.quantity
        super().save(*args, **kwargs)
        self.spare_part.stock_quantity -= self.quantity
        self.spare_part.save()


class SparePartPurchaseRequest(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        SUBMITTED = 'submitted', _('已提交')
        APPROVED = 'approved', _('已审批')
        PURCHASING = 'purchasing', _('采购中')
        COMPLETED = 'completed', _('已完成')
        REJECTED = 'rejected', _('已驳回')
        CANCELLED = 'cancelled', _('已取消')

    request_no = models.CharField(max_length=50, unique=True, verbose_name=_('采购申请单号'))
    spare_part = models.ForeignKey(
        SparePart,
        on_delete=models.PROTECT,
        related_name='purchase_requests',
        verbose_name=_('备件')
    )
    quantity = models.IntegerField(verbose_name=_('申请数量'))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('预计单价'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name=_('预计总金额'))
    reason = models.TextField(verbose_name=_('申请原因'))
    applicant = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='spare_purchase_applications',
        verbose_name=_('申请人')
    )
    approver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='spare_purchase_approvals',
        verbose_name=_('审批人')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name=_('状态')
    )
    expected_delivery_date = models.DateField(blank=True, null=True, verbose_name=_('预计到货日期'))
    actual_delivery_date = models.DateField(blank=True, null=True, verbose_name=_('实际到货日期'))
    approval_comment = models.TextField(blank=True, null=True, verbose_name=_('审批意见'))
    approval_date = models.DateTimeField(blank=True, null=True, verbose_name=_('审批时间'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('备件采购申请')
        verbose_name_plural = _('备件采购申请')
        ordering = ['-created_at']

    def __str__(self):
        return self.request_no

    def save(self, *args, **kwargs):
        self.total_amount = self.unit_price * self.quantity
        super().save(*args, **kwargs)


class InventoryCheck(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        IN_PROGRESS = 'in_progress', _('盘点中')
        COMPLETED = 'completed', _('已完成')
        CANCELLED = 'cancelled', _('已取消')

    check_no = models.CharField(max_length=50, unique=True, verbose_name=_('盘点单号'))
    spare_part = models.ForeignKey(
        SparePart,
        on_delete=models.PROTECT,
        related_name='inventory_checks',
        verbose_name=_('备件')
    )
    system_quantity = models.IntegerField(verbose_name=_('系统数量'))
    actual_quantity = models.IntegerField(verbose_name=_('实际数量'))
    difference = models.IntegerField(verbose_name=_('差异数量'))
    difference_reason = models.TextField(blank=True, null=True, verbose_name=_('差异原因'))
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name=_('状态')
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        verbose_name=_('操作人')
    )
    check_date = models.DateField(verbose_name=_('盘点日期'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('库存盘点')
        verbose_name_plural = _('库存盘点')
        ordering = ['-created_at']

    def __str__(self):
        return f"盘点-{self.check_no}-{self.spare_part.part_code}"

    def save(self, *args, **kwargs):
        self.difference = self.actual_quantity - self.system_quantity
        super().save(*args, **kwargs)
