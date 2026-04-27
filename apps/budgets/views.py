from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Sum
from django.utils import timezone
from datetime import datetime
from .models import BudgetPeriod, Budget, BudgetUsage, BudgetFreeze
from .serializers import (
    BudgetPeriodSerializer, BudgetSerializer,
    BudgetUsageSerializer, BudgetFreezeSerializer
)


class BudgetPeriodViewSet(viewsets.ModelViewSet):
    queryset = BudgetPeriod.objects.all()
    serializer_class = BudgetPeriodSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['period_type', 'year', 'is_active']
    search_fields = ['name']

    @action(detail=False, methods=['get'])
    def current_period(self, request):
        today = timezone.now().date()
        period = BudgetPeriod.objects.filter(
            start_date__lte=today,
            end_date__gte=today,
            is_active=True
        ).order_by('-created_at').first()
        
        if period:
            serializer = self.get_serializer(period)
            return Response(serializer.data)
        return Response({'message': '没有找到当前预算期间'}, status=404)


class BudgetViewSet(viewsets.ModelViewSet):
    queryset = Budget.objects.all()
    serializer_class = BudgetSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['budget_type', 'status', 'device_type', 'period']
    search_fields = ['budget_no', 'name', 'description']

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = Budget.objects.filter(created_at__date=datetime.today().date()).count() + 1
        budget_no = f'BG{today}{count:04d}'
        serializer.save(budget_no=budget_no, applicant=self.request.user)

    @action(detail=False, methods=['get'])
    def by_device_type(self, request):
        device_type_id = request.query_params.get('device_type')
        budget_type = request.query_params.get('budget_type', 'spare_part')
        
        budgets = Budget.objects.filter(
            status=Budget.Status.APPROVED,
            budget_type=budget_type
        )
        
        if device_type_id:
            budgets = budgets.filter(device_type_id=device_type_id)
        
        serializer = self.get_serializer(budgets, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def budget_summary(self, request):
        period_id = request.query_params.get('period')
        budgets = Budget.objects.all()
        
        if period_id:
            budgets = budgets.filter(period_id=period_id)
        
        total = budgets.aggregate(
            total_amount=Sum('total_amount'),
            used_amount=Sum('used_amount'),
            frozen_amount=Sum('frozen_amount')
        )
        
        by_type = {}
        for budget_type in Budget.Type.choices:
            type_budgets = budgets.filter(budget_type=budget_type[0])
            by_type[budget_type[0]] = {
                'name': budget_type[1],
                'total_amount': type_budgets.aggregate(Sum('total_amount'))['total_amount__sum'] or 0,
                'used_amount': type_budgets.aggregate(Sum('used_amount'))['used_amount__sum'] or 0,
                'frozen_amount': type_budgets.aggregate(Sum('frozen_amount'))['frozen_amount__sum'] or 0
            }
        
        return Response({
            'summary': {
                'total_amount': total['total_amount'] or 0,
                'used_amount': total['used_amount'] or 0,
                'frozen_amount': total['frozen_amount'] or 0,
                'available_amount': (total['total_amount'] or 0) - (total['used_amount'] or 0) - (total['frozen_amount'] or 0)
            },
            'by_type': by_type
        })

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        budget = self.get_object()
        
        if budget.status != Budget.Status.DRAFT:
            return Response(
                {'status': 'error', 'message': '只能提交草稿状态的预算'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        budget.status = Budget.Status.SUBMITTED
        budget.save()
        
        return Response({'status': 'success', 'message': '预算已提交审批'})

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        budget = self.get_object()
        
        if budget.status != Budget.Status.SUBMITTED:
            return Response(
                {'status': 'error', 'message': '只能审批已提交的预算'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        budget.status = Budget.Status.APPROVED
        budget.approver = request.user
        budget.approval_date = timezone.now()
        budget.save()
        
        return Response({'status': 'success', 'message': '预算已审批通过'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        budget = self.get_object()
        
        if budget.status != Budget.Status.SUBMITTED:
            return Response(
                {'status': 'error', 'message': '只能驳回已提交的预算'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        budget.status = Budget.Status.REJECTED
        budget.approver = request.user
        budget.approval_date = timezone.now()
        budget.save()
        
        return Response({'status': 'success', 'message': '预算已驳回'})

    @action(detail=True, methods=['post'])
    def freeze(self, request, pk=None):
        budget = self.get_object()
        amount = request.data.get('amount')
        reason = request.data.get('reason', '')
        related_document = request.data.get('related_document')
        related_document_id = request.data.get('related_document_id')
        
        if not amount:
            return Response(
                {'status': 'error', 'message': '请提供冻结金额'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            amount = float(amount)
        except (ValueError, TypeError):
            return Response(
                {'status': 'error', 'message': '冻结金额必须是数字'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not budget.can_allocate(amount):
            return Response(
                {
                    'status': 'error',
                    'message': f'可用预算不足。可用: {budget.available_amount}, 冻结金额: {amount}'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        budget.freeze_budget(amount)
        
        freeze_record = BudgetFreeze.objects.create(
            budget=budget,
            amount=amount,
            reason=reason,
            related_document=related_document,
            related_document_id=related_document_id,
            operator=request.user
        )
        
        return Response({
            'status': 'success',
            'message': '预算已冻结',
            'freeze_record': BudgetFreezeSerializer(freeze_record).data
        })

    @action(detail=True, methods=['post'])
    def unfreeze(self, request, pk=None):
        budget = self.get_object()
        freeze_id = request.data.get('freeze_id')
        amount = request.data.get('amount')
        
        if not freeze_id:
            return Response(
                {'status': 'error', 'message': '请提供冻结记录ID'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            freeze_record = BudgetFreeze.objects.get(id=freeze_id, budget=budget)
        except BudgetFreeze.DoesNotExist:
            return Response(
                {'status': 'error', 'message': '冻结记录不存在'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if freeze_record.status != BudgetFreeze.Status.FROZEN:
            return Response(
                {'status': 'error', 'message': '该冻结记录已处理'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if amount:
            try:
                amount = float(amount)
            except (ValueError, TypeError):
                return Response(
                    {'status': 'error', 'message': '金额必须是数字'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            amount = freeze_record.amount
        
        if amount > freeze_record.amount:
            return Response(
                {'status': 'error', 'message': '释放金额不能大于冻结金额'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        budget.unfreeze_budget(amount)
        
        if amount == freeze_record.amount:
            freeze_record.status = BudgetFreeze.Status.RELEASED
        freeze_record.release_date = timezone.now()
        freeze_record.save()
        
        return Response({
            'status': 'success',
            'message': '预算已释放'
        })


class BudgetUsageViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BudgetUsage.objects.all()
    serializer_class = BudgetUsageSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['budget', 'usage_type', 'operator']
    search_fields = ['description', 'related_document']


class BudgetFreezeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BudgetFreeze.objects.all()
    serializer_class = BudgetFreezeSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['budget', 'status', 'operator']
    search_fields = ['reason', 'related_document']

    @action(detail=False, methods=['get'])
    def active_frozen(self, request):
        frozen_records = BudgetFreeze.objects.filter(status=BudgetFreeze.Status.FROZEN)
        serializer = self.get_serializer(frozen_records, many=True)
        
        total_frozen = sum(r.amount for r in frozen_records)
        
        return Response({
            'total_frozen': total_frozen,
            'records': serializer.data
        })
