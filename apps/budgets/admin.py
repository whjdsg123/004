from django.contrib import admin
from .models import BudgetPeriod, Budget, BudgetUsage, BudgetFreeze
from simple_history.admin import SimpleHistoryAdmin
from import_export.admin import ImportExportMixin


@admin.register(BudgetPeriod)
class BudgetPeriodAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = ['name', 'period_type', 'year', 'start_date', 'end_date', 'is_active']
    list_filter = ['period_type', 'is_active', 'year']
    search_fields = ['name']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-year', '-start_date']


@admin.register(Budget)
class BudgetAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'budget_no', 'name', 'budget_type', 'device_type', 'period',
        'total_amount', 'used_amount', 'frozen_amount', 'available_amount',
        'status', 'applicant', 'approver'
    ]
    list_filter = ['budget_type', 'status', 'created_at']
    search_fields = ['budget_no', 'name', 'description']
    readonly_fields = ['created_at', 'updated_at', 'available_amount']
    raw_id_fields = ['device_type', 'period', 'applicant', 'approver']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'
    fieldsets = (
        ('基本信息', {
            'fields': ('budget_no', 'name', 'budget_type', 'device_type', 'period')
        }),
        ('金额信息', {
            'fields': ('total_amount', 'used_amount', 'frozen_amount', 'available_amount')
        }),
        ('状态信息', {
            'fields': ('status', 'applicant', 'approver', 'approval_date')
        }),
        ('其他信息', {
            'fields': ('description', 'remark'),
        }),
    )


@admin.register(BudgetUsage)
class BudgetUsageAdmin(admin.ModelAdmin):
    list_display = [
        'budget', 'usage_type', 'amount', 'description',
        'related_document', 'operator', 'usage_date'
    ]
    list_filter = ['usage_type', 'usage_date']
    search_fields = ['budget__budget_no', 'description', 'related_document']
    readonly_fields = ['created_at']
    raw_id_fields = ['budget', 'operator']
    ordering = ['-created_at']
    date_hierarchy = 'usage_date'


@admin.register(BudgetFreeze)
class BudgetFreezeAdmin(admin.ModelAdmin):
    list_display = [
        'budget', 'amount', 'reason', 'related_document',
        'status', 'operator', 'freeze_date'
    ]
    list_filter = ['status', 'freeze_date']
    search_fields = ['budget__budget_no', 'reason', 'related_document']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['budget', 'operator']
    ordering = ['-created_at']
    date_hierarchy = 'freeze_date'
