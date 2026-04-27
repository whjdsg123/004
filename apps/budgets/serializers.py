from rest_framework import serializers
from .models import BudgetPeriod, Budget, BudgetUsage, BudgetFreeze


class BudgetPeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = BudgetPeriod
        fields = [
            'id', 'name', 'period_type', 'year', 'quarter', 'month',
            'start_date', 'end_date', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class BudgetSerializer(serializers.ModelSerializer):
    device_type_name = serializers.CharField(source='device_type.name', read_only=True)
    period_name = serializers.CharField(source='period.name', read_only=True)
    applicant_name = serializers.CharField(source='applicant.username', read_only=True)
    approver_name = serializers.CharField(source='approver.username', read_only=True)

    class Meta:
        model = Budget
        fields = [
            'id', 'budget_no', 'name', 'budget_type', 'device_type', 'device_type_name',
            'period', 'period_name', 'total_amount', 'used_amount', 'frozen_amount',
            'available_amount', 'status', 'description', 'applicant', 'applicant_name',
            'approver', 'approver_name', 'approval_date', 'remark',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'budget_no', 'available_amount', 'created_at', 'updated_at']


class BudgetUsageSerializer(serializers.ModelSerializer):
    budget_name = serializers.CharField(source='budget.name', read_only=True)
    budget_no = serializers.CharField(source='budget.budget_no', read_only=True)
    operator_name = serializers.CharField(source='operator.username', read_only=True)

    class Meta:
        model = BudgetUsage
        fields = [
            'id', 'budget', 'budget_name', 'budget_no', 'usage_type',
            'amount', 'description', 'related_document', 'related_document_id',
            'operator', 'operator_name', 'usage_date', 'remark', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'usage_date']


class BudgetFreezeSerializer(serializers.ModelSerializer):
    budget_name = serializers.CharField(source='budget.name', read_only=True)
    budget_no = serializers.CharField(source='budget.budget_no', read_only=True)
    operator_name = serializers.CharField(source='operator.username', read_only=True)

    class Meta:
        model = BudgetFreeze
        fields = [
            'id', 'budget', 'budget_name', 'budget_no', 'amount', 'reason',
            'related_document', 'related_document_id', 'status',
            'operator', 'operator_name', 'freeze_date', 'release_date',
            'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'freeze_date']
