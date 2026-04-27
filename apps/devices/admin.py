from django.contrib import admin
from .models import (
    DeviceType, Device, PurchaseOrder, StockInRecord, 
    UsageRecord, MaintenanceRecord, ScrapRecord
)
from simple_history.admin import SimpleHistoryAdmin
from import_export.admin import ImportExportMixin


@admin.register(DeviceType)
class DeviceTypeAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = ['code', 'name', 'parent', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'name']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['code']


@admin.register(Device)
class DeviceAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'device_code', 'name', 'device_type', 'status', 'current_user',
        'location', 'purchase_date', 'next_maintenance_date'
    ]
    list_filter = ['status', 'device_type', 'created_at']
    search_fields = ['device_code', 'name', 'serial_number']
    readonly_fields = ['created_at', 'updated_at', 'next_maintenance_date']
    raw_id_fields = ['device_type', 'current_user']
    ordering = ['-created_at']
    date_hierarchy = 'purchase_date'
    fieldsets = (
        ('基本信息', {
            'fields': ('device_code', 'name', 'device_type', 'specification', 'serial_number')
        }),
        ('采购信息', {
            'fields': ('manufacturer', 'purchase_date', 'purchase_price', 'supplier')
        }),
        ('状态信息', {
            'fields': ('status', 'current_user', 'department', 'location')
        }),
        ('质保与维护', {
            'fields': ('warranty_start', 'warranty_end', 'maintenance_cycle_days', 
                      'last_maintenance_date', 'next_maintenance_date')
        }),
        ('其他信息', {
            'fields': ('description',),
        }),
    )


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'order_no', 'device_type', 'device_name', 'quantity', 'total_amount',
        'status', 'applicant', 'approver', 'created_at'
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['order_no', 'device_name']
    readonly_fields = ['created_at', 'updated_at', 'total_amount']
    raw_id_fields = ['device_type', 'applicant', 'approver']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'


@admin.register(StockInRecord)
class StockInRecordAdmin(admin.ModelAdmin):
    list_display = ['device', 'stock_in_date', 'location', 'operator', 'quantity', 'created_at']
    list_filter = ['stock_in_date', 'created_at']
    search_fields = ['device__device_code', 'device__name', 'batch_no']
    readonly_fields = ['created_at']
    raw_id_fields = ['device', 'purchase_order', 'operator']
    ordering = ['-created_at']
    date_hierarchy = 'stock_in_date'


@admin.register(UsageRecord)
class UsageRecordAdmin(admin.ModelAdmin):
    list_display = ['device', 'user', 'borrow_date', 'expected_return_date', 'actual_return_date', 'status']
    list_filter = ['status', 'borrow_date']
    search_fields = ['device__device_code', 'device__name', 'user__username']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['device', 'user', 'operator']
    ordering = ['-created_at']
    date_hierarchy = 'borrow_date'


@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'device', 'maintenance_type', 'title', 'status', 'reporter',
        'assignee', 'start_time', 'end_time', 'cost'
    ]
    list_filter = ['maintenance_type', 'status', 'created_at']
    search_fields = ['device__device_code', 'device__name', 'title', 'description']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['device', 'reporter', 'assignee']
    ordering = ['-created_at']
    date_hierarchy = 'start_time'


@admin.register(ScrapRecord)
class ScrapRecordAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'scrap_no', 'device', 'scrap_reason', 'applicant', 'approver',
        'status', 'scrap_value', 'scrap_date'
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['scrap_no', 'device__device_code', 'device__name']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['device', 'applicant', 'approver']
    ordering = ['-created_at']
    date_hierarchy = 'scrap_date'
