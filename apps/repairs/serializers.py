from rest_framework import serializers
from .models import (
    RepairCategory, RepairHistoryCase, RepairReport,
    RepairProgress, RepairSparePartUsage, RepairComment
)


class RepairCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = RepairCategory
        fields = ['id', 'name', 'code', 'description', 'parent', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class RepairHistoryCaseSerializer(serializers.ModelSerializer):
    device_name = serializers.CharField(source='device.name', read_only=True)
    device_code = serializers.CharField(source='device.device_code', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    verified_by_name = serializers.CharField(source='verified_by.username', read_only=True)

    class Meta:
        model = RepairHistoryCase
        fields = [
            'id', 'title', 'device', 'device_name', 'device_code',
            'category', 'category_name', 'symptom_description', 'cause_analysis',
            'solution', 'severity', 'resolution_time_hours', 'keywords',
            'is_verified', 'view_count', 'created_by', 'created_by_name',
            'verified_by', 'verified_by_name', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'view_count', 'created_at', 'updated_at']


class RepairReportSerializer(serializers.ModelSerializer):
    device_name = serializers.CharField(source='device.name', read_only=True)
    device_code = serializers.CharField(source='device.device_code', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    reporter_name = serializers.CharField(source='reporter.username', read_only=True)
    assignee_name = serializers.CharField(source='assignee.username', read_only=True)
    reviewer_name = serializers.CharField(source='reviewer.username', read_only=True)
    resolution_time = serializers.FloatField(read_only=True)

    class Meta:
        model = RepairReport
        fields = [
            'id', 'report_no', 'device', 'device_name', 'device_code',
            'category', 'category_name', 'title', 'description', 'priority',
            'status', 'reporter', 'reporter_name', 'assignee', 'assignee_name',
            'reviewer', 'reviewer_name', 'matched_cases', 'submit_time',
            'assign_time', 'start_time', 'complete_time', 'review_time',
            'solution', 'root_cause', 'preventive_measures', 'review_comment',
            'estimated_cost', 'actual_cost', 'resolution_time',
            'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'report_no', 'created_at', 'updated_at', 'resolution_time']


class RepairProgressSerializer(serializers.ModelSerializer):
    repair_report_no = serializers.CharField(source='repair_report.report_no', read_only=True)
    operator_name = serializers.CharField(source='operator.username', read_only=True)

    class Meta:
        model = RepairProgress
        fields = [
            'id', 'repair_report', 'repair_report_no', 'operator', 'operator_name',
            'from_status', 'to_status', 'action', 'description', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class RepairSparePartUsageSerializer(serializers.ModelSerializer):
    repair_report_no = serializers.CharField(source='repair_report.report_no', read_only=True)
    spare_part_name = serializers.CharField(source='spare_part.name', read_only=True)
    spare_part_code = serializers.CharField(source='spare_part.part_code', read_only=True)
    operator_name = serializers.CharField(source='operator.username', read_only=True)

    class Meta:
        model = RepairSparePartUsage
        fields = [
            'id', 'repair_report', 'repair_report_no', 'spare_part',
            'spare_part_name', 'spare_part_code', 'quantity', 'unit_price',
            'total_amount', 'usage_purpose', 'operator', 'operator_name',
            'created_at'
        ]
        read_only_fields = ['id', 'total_amount', 'created_at']


class RepairCommentSerializer(serializers.ModelSerializer):
    repair_report_no = serializers.CharField(source='repair_report.report_no', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = RepairComment
        fields = [
            'id', 'repair_report', 'repair_report_no', 'user', 'user_name',
            'content', 'is_internal', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
