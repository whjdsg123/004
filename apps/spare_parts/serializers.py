from rest_framework import serializers
from .models import (
    SparePartType, SparePart, SparePartStockIn, SparePartStockOut,
    SparePartPurchaseRequest, InventoryCheck
)


class SparePartTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SparePartType
        fields = ['id', 'name', 'code', 'device_type', 'description', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class SparePartSerializer(serializers.ModelSerializer):
    spare_part_type_name = serializers.CharField(source='spare_part_type.name', read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = SparePart
        fields = [
            'id', 'name', 'part_code', 'spare_part_type', 'spare_part_type_name',
            'specification', 'brand', 'unit', 'unit_price', 'stock_quantity',
            'min_stock', 'max_stock', 'location', 'supplier', 'description',
            'is_active', 'is_low_stock', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'part_code', 'created_at', 'updated_at', 'is_low_stock']


class SparePartStockInSerializer(serializers.ModelSerializer):
    spare_part_name = serializers.CharField(source='spare_part.name', read_only=True)
    spare_part_code = serializers.CharField(source='spare_part.part_code', read_only=True)
    operator_name = serializers.CharField(source='operator.username', read_only=True)

    class Meta:
        model = SparePartStockIn
        fields = [
            'id', 'spare_part', 'spare_part_name', 'spare_part_code',
            'quantity', 'unit_price', 'total_amount', 'supplier',
            'batch_no', 'location', 'operator', 'operator_name',
            'stock_in_date', 'remark', 'created_at'
        ]
        read_only_fields = ['id', 'total_amount', 'created_at', 'stock_in_date']


class SparePartStockOutSerializer(serializers.ModelSerializer):
    spare_part_name = serializers.CharField(source='spare_part.name', read_only=True)
    spare_part_code = serializers.CharField(source='spare_part.part_code', read_only=True)
    applicant_name = serializers.CharField(source='applicant.username', read_only=True)
    operator_name = serializers.CharField(source='operator.username', read_only=True)

    class Meta:
        model = SparePartStockOut
        fields = [
            'id', 'spare_part', 'spare_part_name', 'spare_part_code',
            'quantity', 'unit_price', 'total_amount', 'out_type',
            'applicant', 'applicant_name', 'operator', 'operator_name',
            'usage_purpose', 'related_device', 'stock_out_date',
            'remark', 'created_at'
        ]
        read_only_fields = ['id', 'total_amount', 'created_at', 'stock_out_date']


class SparePartPurchaseRequestSerializer(serializers.ModelSerializer):
    spare_part_name = serializers.CharField(source='spare_part.name', read_only=True)
    spare_part_code = serializers.CharField(source='spare_part.part_code', read_only=True)
    applicant_name = serializers.CharField(source='applicant.username', read_only=True)
    approver_name = serializers.CharField(source='approver.username', read_only=True)

    class Meta:
        model = SparePartPurchaseRequest
        fields = [
            'id', 'request_no', 'spare_part', 'spare_part_name', 'spare_part_code',
            'quantity', 'unit_price', 'total_amount', 'reason',
            'applicant', 'applicant_name', 'approver', 'approver_name',
            'status', 'expected_delivery_date', 'actual_delivery_date',
            'approval_comment', 'approval_date', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'request_no', 'total_amount', 'created_at', 'updated_at']


class InventoryCheckSerializer(serializers.ModelSerializer):
    spare_part_name = serializers.CharField(source='spare_part.name', read_only=True)
    spare_part_code = serializers.CharField(source='spare_part.part_code', read_only=True)
    operator_name = serializers.CharField(source='operator.username', read_only=True)

    class Meta:
        model = InventoryCheck
        fields = [
            'id', 'check_no', 'spare_part', 'spare_part_name', 'spare_part_code',
            'system_quantity', 'actual_quantity', 'difference', 'difference_reason',
            'status', 'operator', 'operator_name', 'check_date',
            'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'check_no', 'difference', 'created_at', 'updated_at']
