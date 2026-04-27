from django.contrib import admin
from .models import (
    SparePartType, SparePart, SparePartStockIn, SparePartStockOut,
    SparePartPurchaseRequest, InventoryCheck
)
from simple_history.admin import SimpleHistoryAdmin
from import_export.admin import ImportExportMixin


@admin.register(SparePartType)
class SparePartTypeAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = ['code', 'name', 'device_type', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['code', 'name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['device_type']
    ordering = ['code']


@admin.register(SparePart)
class SparePartAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'part_code', 'name', 'spare_part_type', 'unit', 'unit_price',
        'stock_quantity', 'min_stock', 'is_low_stock', 'is_active'
    ]
    list_filter = ['spare_part_type', 'unit', 'is_active']
    search_fields = ['part_code', 'name', 'specification', 'brand']
    readonly_fields = ['created_at', 'updated_at', 'is_low_stock']
    raw_id_fields = ['spare_part_type']
    ordering = ['part_code']
    fieldsets = (
        ('基本信息', {
            'fields': ('part_code', 'name', 'spare_part_type', 'specification', 'brand', 'unit')
        }),
        ('价格与库存', {
            'fields': ('unit_price', 'stock_quantity', 'min_stock', 'max_stock')
        }),
        ('其他信息', {
            'fields': ('location', 'supplier', 'description', 'is_active')
        }),
    )

    def is_low_stock(self, obj):
        return obj.is_low_stock
    is_low_stock.short_description = '库存预警'
    is_low_stock.boolean = True


@admin.register(SparePartStockIn)
class SparePartStockInAdmin(admin.ModelAdmin):
    list_display = [
        'spare_part', 'quantity', 'unit_price', 'total_amount',
        'supplier', 'operator', 'stock_in_date'
    ]
    list_filter = ['stock_in_date', 'created_at']
    search_fields = ['spare_part__part_code', 'spare_part__name', 'batch_no']
    readonly_fields = ['created_at', 'total_amount']
    raw_id_fields = ['spare_part', 'operator']
    ordering = ['-created_at']
    date_hierarchy = 'stock_in_date'


@admin.register(SparePartStockOut)
class SparePartStockOutAdmin(admin.ModelAdmin):
    list_display = [
        'spare_part', 'quantity', 'unit_price', 'total_amount',
        'out_type', 'applicant', 'operator', 'stock_out_date'
    ]
    list_filter = ['out_type', 'stock_out_date']
    search_fields = ['spare_part__part_code', 'spare_part__name']
    readonly_fields = ['created_at', 'total_amount']
    raw_id_fields = ['spare_part', 'applicant', 'operator']
    ordering = ['-created_at']
    date_hierarchy = 'stock_out_date'


@admin.register(SparePartPurchaseRequest)
class SparePartPurchaseRequestAdmin(ImportExportMixin, SimpleHistoryAdmin):
    list_display = [
        'request_no', 'spare_part', 'quantity', 'total_amount',
        'status', 'applicant', 'approver', 'created_at'
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['request_no', 'spare_part__part_code', 'spare_part__name']
    readonly_fields = ['created_at', 'updated_at', 'total_amount']
    raw_id_fields = ['spare_part', 'applicant', 'approver']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'


@admin.register(InventoryCheck)
class InventoryCheckAdmin(admin.ModelAdmin):
    list_display = [
        'check_no', 'spare_part', 'system_quantity', 'actual_quantity',
        'difference', 'status', 'operator', 'check_date'
    ]
    list_filter = ['status', 'check_date']
    search_fields = ['check_no', 'spare_part__part_code', 'spare_part__name']
    readonly_fields = ['created_at', 'updated_at', 'difference']
    raw_id_fields = ['spare_part', 'operator']
    ordering = ['-created_at']
    date_hierarchy = 'check_date'
