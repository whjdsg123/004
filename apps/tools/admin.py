from django.contrib import admin
from .models import (
    ToolCategory, Tool, ToolReservation, ToolUsageRecord, ToolMaintenance
)
from simple_history.admin import SimpleHistoryAdmin
from import_export.admin import ImportExportMixin


@admin.register(ToolCategory)
class ToolCategoryAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = ['code', 'name', 'min_skill_level', 'is_active', 'created_at']
    list_filter = ['is_active', 'min_skill_level', 'created_at']
    search_fields = ['code', 'name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['code']


@admin.register(Tool)
class ToolAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'tool_code', 'name', 'tool_type', 'category', 'status',
        'location', 'min_skill_level', 'total_usage_hours', 'created_at'
    ]
    list_filter = ['tool_type', 'category', 'status', 'min_skill_level']
    search_fields = ['tool_code', 'name', 'serial_number', 'qr_code']
    readonly_fields = ['created_at', 'updated_at', 'total_usage_hours', 'total_energy_consumption']
    raw_id_fields = ['category']
    ordering = ['tool_code']
    fieldsets = (
        ('基本信息', {
            'fields': ('tool_code', 'name', 'tool_type', 'category', 'specification', 'serial_number', 'manufacturer', 'qr_code')
        }),
        ('状态信息', {
            'fields': ('status', 'location', 'min_skill_level', 'require_approval')
        }),
        ('使用信息', {
            'fields': ('max_usage_hours', 'total_usage_hours', 'energy_consumption_rate', 'total_energy_consumption')
        }),
        ('采购信息', {
            'fields': ('purchase_date', 'purchase_price', 'warranty_start', 'warranty_end')
        }),
        ('校准信息', {
            'fields': ('calibration_cycle_days', 'last_calibration_date', 'next_calibration_date')
        }),
        ('其他信息', {
            'fields': ('description',),
        }),
    )


@admin.register(ToolReservation)
class ToolReservationAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'reservation_no', 'tool', 'user', 'start_time', 'end_time',
        'status', 'approver', 'created_at'
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['reservation_no', 'tool__tool_code', 'tool__name', 'user__username']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['tool', 'user', 'approver']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'


@admin.register(ToolUsageRecord)
class ToolUsageRecordAdmin(admin.ModelAdmin):
    list_display = [
        'tool', 'user', 'qr_scan_time', 'start_time', 'end_time',
        'usage_hours', 'energy_consumption', 'status'
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['tool__tool_code', 'tool__name', 'user__username']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['tool', 'reservation', 'user']
    ordering = ['-created_at']
    date_hierarchy = 'qr_scan_time'


@admin.register(ToolMaintenance)
class ToolMaintenanceAdmin(admin.ModelAdmin):
    list_display = [
        'tool', 'maintenance_type', 'title', 'status',
        'operator', 'scheduled_date', 'created_at'
    ]
    list_filter = ['maintenance_type', 'status', 'created_at']
    search_fields = ['tool__tool_code', 'tool__name', 'title', 'description']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['tool', 'operator']
    ordering = ['-created_at']
    date_hierarchy = 'scheduled_date'
