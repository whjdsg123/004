from django.contrib import admin
from .models import (
    RepairCategory, RepairHistoryCase, RepairReport,
    RepairProgress, RepairSparePartUsage, RepairComment
)
from simple_history.admin import SimpleHistoryAdmin
from import_export.admin import ImportExportMixin


@admin.register(RepairCategory)
class RepairCategoryAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = ['code', 'name', 'parent', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['parent']
    ordering = ['code']


@admin.register(RepairHistoryCase)
class RepairHistoryCaseAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'title', 'device', 'category', 'severity',
        'resolution_time_hours', 'is_verified', 'view_count', 'created_at'
    ]
    list_filter = ['severity', 'is_verified', 'created_at']
    search_fields = ['title', 'symptom_description', 'solution', 'keywords']
    readonly_fields = ['created_at', 'updated_at', 'view_count']
    raw_id_fields = ['device', 'category', 'created_by', 'verified_by']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'


@admin.register(RepairReport)
class RepairReportAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'report_no', 'device', 'title', 'category', 'priority',
        'status', 'reporter', 'assignee', 'submit_time', 'complete_time'
    ]
    list_filter = ['priority', 'status', 'created_at']
    search_fields = ['report_no', 'title', 'description', 'device__device_code']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['device', 'category', 'reporter', 'assignee', 'reviewer', 'matched_cases']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'
    fieldsets = (
        ('基本信息', {
            'fields': ('report_no', 'device', 'category', 'title', 'description')
        }),
        ('优先级与状态', {
            'fields': ('priority', 'status')
        }),
        ('人员信息', {
            'fields': ('reporter', 'assignee', 'reviewer', 'matched_cases')
        }),
        ('时间信息', {
            'fields': ('submit_time', 'assign_time', 'start_time', 'complete_time', 'review_time')
        }),
        ('解决方案', {
            'fields': ('solution', 'root_cause', 'preventive_measures', 'review_comment')
        }),
        ('费用信息', {
            'fields': ('estimated_cost', 'actual_cost'),
        }),
    )


@admin.register(RepairProgress)
class RepairProgressAdmin(admin.ModelAdmin):
    list_display = [
        'repair_report', 'operator', 'action', 'from_status',
        'to_status', 'created_at'
    ]
    list_filter = ['action', 'from_status', 'to_status', 'created_at']
    search_fields = ['repair_report__report_no', 'action', 'description']
    readonly_fields = ['created_at']
    raw_id_fields = ['repair_report', 'operator']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'


@admin.register(RepairSparePartUsage)
class RepairSparePartUsageAdmin(admin.ModelAdmin):
    list_display = [
        'repair_report', 'spare_part', 'quantity', 'unit_price',
        'total_amount', 'operator', 'created_at'
    ]
    list_filter = ['created_at']
    search_fields = ['repair_report__report_no', 'spare_part__part_code', 'spare_part__name']
    readonly_fields = ['created_at', 'total_amount']
    raw_id_fields = ['repair_report', 'spare_part', 'operator']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'


@admin.register(RepairComment)
class RepairCommentAdmin(admin.ModelAdmin):
    list_display = [
        'repair_report', 'user', 'content', 'is_internal', 'created_at'
    ]
    list_filter = ['is_internal', 'created_at']
    search_fields = ['repair_report__report_no', 'content']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['repair_report', 'user']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'
