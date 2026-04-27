from rest_framework import serializers
from .models import (
    DeviceType, Device, PurchaseOrder, StockInRecord,
    UsageRecord, MaintenanceRecord, ScrapRecord
)
from apps.users.serializers import UserSerializer


class DeviceTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeviceType
        fields = ['id', 'name', 'code', 'description', 'parent', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class DeviceSerializer(serializers.ModelSerializer):
    device_type_name = serializers.CharField(source='device_type.name', read_only=True)
    current_user_name = serializers.CharField(source='current_user.username', read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Device
        fields = [
            'id', 'name', 'device_code', 'device_type', 'device_type_name',
            'specification', 'serial_number', 'manufacturer', 'purchase_date',
            'purchase_price', 'supplier', 'location', 'status', 'current_user',
            'current_user_name', 'department', 'warranty_start', 'warranty_end',
            'maintenance_cycle_days', 'last_maintenance_date', 'next_maintenance_date',
            'description', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'device_code', 'created_at', 'updated_at', 'next_maintenance_date']


class PurchaseOrderSerializer(serializers.ModelSerializer):
    device_type_name = serializers.CharField(source='device_type.name', read_only=True)
    applicant_name = serializers.CharField(source='applicant.username', read_only=True)
    approver_name = serializers.CharField(source='approver.username', read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            'id', 'order_no', 'device_type', 'device_type_name', 'device_name',
            'specification', 'quantity', 'unit_price', 'total_amount', 'supplier',
            'expected_delivery_date', 'status', 'applicant', 'applicant_name',
            'approver', 'approver_name', 'approval_date', 'delivery_date',
            'description', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'order_no', 'total_amount', 'created_at', 'updated_at']


class StockInRecordSerializer(serializers.ModelSerializer):
    device_name = serializers.CharField(source='device.name', read_only=True)
    device_code = serializers.CharField(source='device.device_code', read_only=True)
    operator_name = serializers.CharField(source='operator.username', read_only=True)
    purchase_order_no = serializers.CharField(source='purchase_order.order_no', read_only=True)

    class Meta:
        model = StockInRecord
        fields = [
            'id', 'device', 'device_name', 'device_code', 'purchase_order',
            'purchase_order_no', 'stock_in_date', 'location', 'operator',
            'operator_name', 'batch_no', 'quantity', 'remark', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class UsageRecordSerializer(serializers.ModelSerializer):
    device_name = serializers.CharField(source='device.name', read_only=True)
    device_code = serializers.CharField(source='device.device_code', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    operator_name = serializers.CharField(source='operator.username', read_only=True)

    class Meta:
        model = UsageRecord
        fields = [
            'id', 'device', 'device_name', 'device_code', 'user', 'user_name',
            'usage_purpose', 'borrow_date', 'expected_return_date', 'actual_return_date',
            'operator', 'operator_name', 'status', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class MaintenanceRecordSerializer(serializers.ModelSerializer):
    device_name = serializers.CharField(source='device.name', read_only=True)
    device_code = serializers.CharField(source='device.device_code', read_only=True)
    reporter_name = serializers.CharField(source='reporter.username', read_only=True)
    assignee_name = serializers.CharField(source='assignee.username', read_only=True)

    class Meta:
        model = MaintenanceRecord
        fields = [
            'id', 'device', 'device_name', 'device_code', 'maintenance_type',
            'title', 'description', 'status', 'reporter', 'reporter_name',
            'assignee', 'assignee_name', 'start_time', 'end_time', 'solution',
            'spare_parts_used', 'cost', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ScrapRecordSerializer(serializers.ModelSerializer):
    device_name = serializers.CharField(source='device.name', read_only=True)
    device_code = serializers.CharField(source='device.device_code', read_only=True)
    applicant_name = serializers.CharField(source='applicant.username', read_only=True)
    approver_name = serializers.CharField(source='approver.username', read_only=True)

    class Meta:
        model = ScrapRecord
        fields = [
            'id', 'scrap_no', 'device', 'device_name', 'device_code', 'scrap_reason',
            'applicant', 'applicant_name', 'approver', 'approver_name', 'status',
            'scrap_value', 'scrap_date', 'approval_date', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'scrap_no', 'created_at', 'updated_at']
