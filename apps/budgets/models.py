from django.db import models
from django.utils.translation import gettext_lazy as _
from simple_history.models import HistoricalRecords
from django.contrib.auth import get_user_model
from apps.devices.models import DeviceType

User = get_user_model()


class BudgetPeriod(models.Model):
    class Type(models.TextChoices):
        ANNUAL = 'annual', _('年度')
        QUARTERLY = 'quarterly', _('季度')
        MONTHLY = 'monthly', _('月度')

    name = models.CharField(max_length=100, verbose_name=_('预算期间名称'))
    period_type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.ANNUAL,
        verbose_name=_('期间类型')
    )
    year = models.IntegerField(verbose_name=_('年份'))
    quarter = models.IntegerField(blank=True, null=True, verbose_name=_('季度'))
    month = models.IntegerField(blank=True, null=True, verbose_name=_('月份'))
    start_date = models.DateField(verbose_name=_('开始日期'))
    end_date = models.DateField(verbose_name=_('结束日期'))
    is_active = models.BooleanField(default=True, verbose_name=_('是否启用'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('预算期间')
        verbose_name_plural = _('预算期间')
        ordering = ['-year', '-start_date']

    def __str__(self):
        return self.name


class Budget(models.Model):
    class Type(models.TextChoices):
        DEVICE_PURCHASE = 'device_purchase', _('设备采购预算')
        SPARE_PART = 'spare_part', _('备件采购预算')
        MAINTENANCE = 'maintenance', _('维护保养预算')
        REPAIR = 'repair', _('维修预算')
        OTHER = 'other', _('其他预算')

    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        SUBMITTED = 'submitted', _('已提交')
        APPROVED = 'approved', _('已审批')
        REJECTED = 'rejected', _('已驳回')
        ARCHIVED = 'archived', _('已归档')

    budget_no = models.CharField(max_length=50, unique=True, verbose_name=_('预算编号'))
    name = models.CharField(max_length=200, verbose_name=_('预算名称'))
    budget_type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.SPARE_PART,
        verbose_name=_('预算类型')
    )
    device_type = models.ForeignKey(
        DeviceType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='budgets',
        verbose_name=_('关联设备类型')
    )
    period = models.ForeignKey(
        BudgetPeriod,
        on_delete=models.PROTECT,
        related_name='budgets',
        verbose_name=_('预算期间')
    )
    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        verbose_name=_('预算总额')
    )
    used_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        verbose_name=_('已使用金额')
    )
    frozen_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        verbose_name=_('已冻结金额')
    )
    available_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        verbose_name=_('可用金额')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name=_('状态')
    )
    description = models.TextField(blank=True, null=True, verbose_name=_('预算说明'))
    applicant = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='budget_applications',
        verbose_name=_('申请人')
    )
    approver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='budget_approvals',
        verbose_name=_('审批人')
    )
    approval_date = models.DateTimeField(blank=True, null=True, verbose_name=_('审批时间'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))
    history = HistoricalRecords(verbose_name=_('历史记录'))

    class Meta:
        verbose_name = _('预算')
        verbose_name_plural = _('预算')
        ordering = ['-created_at']

    def __str__(self):
        return self.budget_no

    def save(self, *args, **kwargs):
        self.available_amount = self.total_amount - self.used_amount - self.frozen_amount
        super().save(*args, **kwargs)

    def can_allocate(self, amount):
        return self.available_amount >= amount and self.status == self.Status.APPROVED

    def freeze_budget(self, amount):
        if self.can_allocate(amount):
            self.frozen_amount += amount
            self.save()
            return True
        return False

    def unfreeze_budget(self, amount):
        if self.frozen_amount >= amount:
            self.frozen_amount -= amount
            self.save()
            return True
        return False

    def use_budget(self, amount):
        if self.frozen_amount >= amount:
            self.frozen_amount -= amount
            self.used_amount += amount
            self.save()
            return True
        return False


class BudgetUsage(models.Model):
    class Type(models.TextChoices):
        PURCHASE = 'purchase', _('采购')
        MAINTENANCE = 'maintenance', _('维护')
        REPAIR = 'repair', _('维修')
        OTHER = 'other', _('其他')

    budget = models.ForeignKey(
        Budget,
        on_delete=models.PROTECT,
        related_name='usage_records',
        verbose_name=_('预算')
    )
    usage_type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.PURCHASE,
        verbose_name=_('使用类型')
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name=_('使用金额'))
    description = models.TextField(verbose_name=_('使用说明'))
    related_document = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_('关联单据')
    )
    related_document_id = models.IntegerField(blank=True, null=True, verbose_name=_('关联单据ID'))
    operator = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        verbose_name=_('操作人')
    )
    usage_date = models.DateTimeField(auto_now_add=True, verbose_name=_('使用日期'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))

    class Meta:
        verbose_name = _('预算使用记录')
        verbose_name_plural = _('预算使用记录')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.budget.budget_no}-{self.amount}"


class BudgetFreeze(models.Model):
    class Status(models.TextChoices):
        FROZEN = 'frozen', _('已冻结')
        USED = 'used', _('已使用')
        RELEASED = 'released', _('已释放')

    budget = models.ForeignKey(
        Budget,
        on_delete=models.PROTECT,
        related_name='freeze_records',
        verbose_name=_('预算')
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name=_('冻结金额'))
    reason = models.TextField(verbose_name=_('冻结原因'))
    related_document = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_('关联单据')
    )
    related_document_id = models.IntegerField(blank=True, null=True, verbose_name=_('关联单据ID'))
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.FROZEN,
        verbose_name=_('状态')
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        verbose_name=_('操作人')
    )
    freeze_date = models.DateTimeField(auto_now_add=True, verbose_name=_('冻结日期'))
    release_date = models.DateTimeField(blank=True, null=True, verbose_name=_('释放日期'))
    remark = models.TextField(blank=True, null=True, verbose_name=_('备注'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('创建时间'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('更新时间'))

    class Meta:
        verbose_name = _('预算冻结记录')
        verbose_name_plural = _('预算冻结记录')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.budget.budget_no}-{self.amount}-{self.status}"
