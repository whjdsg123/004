from rest_framework import serializers
from .models import (
    ToolCategory, Tool, ToolReservation, ToolUsageRecord, ToolMaintenance
)


class ToolCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ToolCategory
        fields = [
            'id', 'name', 'code', 'description', 'min_skill_level',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ToolSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    can_use = serializers.SerializerMethodField()

    class Meta:
        model = Tool
        fields = [
            'id', 'name', 'tool_code', 'tool_type', 'category', 'category_name',
            'specification', 'serial_number', 'manufacturer', 'qr_code',
            'status', 'location', 'min_skill_level', 'require_approval',
            'max_usage_hours', 'total_usage_hours', 'energy_consumption_rate',
            'total_energy_consumption', 'purchase_date', 'purchase_price',
            'warranty_start', 'warranty_end', 'calibration_cycle_days',
            'last_calibration_date', 'next_calibration_date', 'description',
            'can_use', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'tool_code', 'total_usage_hours', 'total_energy_consumption',
            'created_at', 'updated_at', 'next_calibration_date'
        ]

    def get_can_use(self, obj):
        request = self.context.get('request')
        if request and request.user:
            return obj.can_user_use(request.user)
        return False


class ToolReservationSerializer(serializers.ModelSerializer):
    tool_name = serializers.CharField(source='tool.name', read_only=True)
    tool_code = serializers.CharField(source='tool.tool_code', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    approver_name = serializers.CharField(source='approver.username', read_only=True)
    expected_duration_hours = serializers.FloatField(read_only=True)
    actual_duration_hours = serializers.FloatField(read_only=True)

    class Meta:
        model = ToolReservation
        fields = [
            'id', 'reservation_no', 'tool', 'tool_name', 'tool_code',
            'user', 'user_name', 'purpose', 'start_time', 'end_time',
            'actual_start_time', 'actual_end_time', 'status', 'approver',
            'approver_name', 'approval_comment', 'approval_date', 'remark',
            'expected_duration_hours', 'actual_duration_hours',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'reservation_no', 'created_at', 'updated_at']


class ToolUsageRecordSerializer(serializers.ModelSerializer):
    tool_name = serializers.CharField(source='tool.name', read_only=True)
    tool_code = serializers.CharField(source='tool.tool_code', read_only=True)
    reservation_no = serializers.CharField(source='reservation.reservation_no', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = ToolUsageRecord
        fields = [
            'id', 'tool', 'tool_name', 'tool_code', 'reservation',
            'reservation_no', 'user', 'user_name', 'qr_scan_time',
            'start_time', 'end_time', 'status', 'usage_hours',
            'energy_consumption', 'usage_purpose', 'before_status',
            'after_status', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ToolMaintenanceSerializer(serializers.ModelSerializer):
    tool_name = serializers.CharField(source='tool.name', read_only=True)
    tool_code = serializers.CharField(source='tool.tool_code', read_only=True)
    operator_name = serializers.CharField(source='operator.username', read_only=True)

    class Meta:
        model = ToolMaintenance
        fields = [
            'id', 'tool', 'tool_name', 'tool_code', 'maintenance_type',
            'title', 'description', 'status', 'operator', 'operator_name',
            'scheduled_date', 'start_time', 'end_time', 'result', 'cost',
            'next_maintenance_date', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
