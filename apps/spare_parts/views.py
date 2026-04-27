from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone
from datetime import datetime
from .models import (
    SparePartType, SparePart, SparePartStockIn, SparePartStockOut,
    SparePartPurchaseRequest, InventoryCheck
)
from apps.budgets.models import Budget, BudgetFreeze, BudgetUsage
from .serializers import (
    SparePartTypeSerializer, SparePartSerializer, SparePartStockInSerializer,
    SparePartStockOutSerializer, SparePartPurchaseRequestSerializer,
    InventoryCheckSerializer
)


class SparePartTypeViewSet(viewsets.ModelViewSet):
    queryset = SparePartType.objects.all()
    serializer_class = SparePartTypeSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['is_active', 'device_type']
    search_fields = ['name', 'code', 'description']


class SparePartViewSet(viewsets.ModelViewSet):
    queryset = SparePart.objects.all()
    serializer_class = SparePartSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['spare_part_type', 'unit', 'is_active']
    search_fields = ['part_code', 'name', 'specification', 'brand']

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = SparePart.objects.filter(created_at__date=datetime.today().date()).count() + 1
        part_code = f'SP{today}{count:04d}'
        serializer.save(part_code=part_code)

    @action(detail=False, methods=['get'])
    def low_stock_alerts(self, request):
        low_stock_parts = SparePart.objects.filter(
            stock_quantity__lte=models.F('min_stock'),
            is_active=True
        )
        serializer = self.get_serializer(low_stock_parts, many=True)
        return Response({
            'count': len(serializer.data),
            'parts': serializer.data
        })

    @action(detail=False, methods=['get'])
    def dashboard_stats(self, request):
        total = SparePart.objects.filter(is_active=True).count()
        low_stock = SparePart.objects.filter(
            stock_quantity__lte=models.F('min_stock'),
            is_active=True
        ).count()
        out_of_stock = SparePart.objects.filter(
            stock_quantity=0,
            is_active=True
        ).count()
        
        total_value = sum(
            p.stock_quantity * (p.unit_price or 0)
            for p in SparePart.objects.filter(is_active=True)
        )
        
        return Response({
            'total': total,
            'low_stock': low_stock,
            'out_of_stock': out_of_stock,
            'total_value': total_value
        })


class SparePartStockInViewSet(viewsets.ModelViewSet):
    queryset = SparePartStockIn.objects.all()
    serializer_class = SparePartStockInSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['spare_part', 'operator']
    search_fields = ['spare_part__part_code', 'spare_part__name', 'batch_no']

    def perform_create(self, serializer):
        spare_part = serializer.validated_data.get('spare_part')
        quantity = serializer.validated_data.get('quantity')
        
        if spare_part:
            spare_part.stock_quantity += quantity
            spare_part.save()
        
        serializer.save(operator=self.request.user)


class SparePartStockOutViewSet(viewsets.ModelViewSet):
    queryset = SparePartStockOut.objects.all()
    serializer_class = SparePartStockOutSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['out_type', 'spare_part', 'applicant', 'operator']
    search_fields = ['spare_part__part_code', 'spare_part__name', 'usage_purpose']

    def create(self, request, *args, **kwargs):
        spare_part_id = request.data.get('spare_part')
        quantity = int(request.data.get('quantity', 0))
        unit_price = float(request.data.get('unit_price', 0))
        
        try:
            spare_part = SparePart.objects.get(id=spare_part_id)
        except SparePart.DoesNotExist:
            return Response(
                {'status': 'error', 'message': '备件不存在'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if spare_part.stock_quantity < quantity:
            return Response(
                {
                    'status': 'error',
                    'message': f'库存不足。当前库存: {spare_part.stock_quantity}, 申请数量: {quantity}'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        total_amount = quantity * unit_price
        
        spare_part_type = spare_part.spare_part_type
        device_type = spare_part_type.device_type if spare_part_type else None
        
        if device_type:
            budget = Budget.objects.filter(
                device_type=device_type,
                status=Budget.Status.APPROVED,
                budget_type__in=[Budget.Type.SPARE_PART, Budget.Type.MAINTENANCE, Budget.Type.REPAIR]
            ).order_by('-created_at').first()
            
            if budget:
                if budget.available_amount < total_amount:
                    return Response(
                        {
                            'status': 'error',
                            'message': f'预算不足。可用预算: {budget.available_amount}, 申请金额: {total_amount}'
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )
        
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        spare_part = serializer.validated_data.get('spare_part')
        quantity = serializer.validated_data.get('quantity')
        unit_price = serializer.validated_data.get('unit_price')
        
        if spare_part:
            spare_part.stock_quantity -= quantity
            spare_part.save()
        
        total_amount = quantity * unit_price
        
        spare_part_type = spare_part.spare_part_type
        device_type = spare_part_type.device_type if spare_part_type else None
        
        if device_type:
            budget = Budget.objects.filter(
                device_type=device_type,
                status=Budget.Status.APPROVED,
                budget_type__in=[Budget.Type.SPARE_PART, Budget.Type.MAINTENANCE, Budget.Type.REPAIR]
            ).order_by('-created_at').first()
            
            if budget:
                budget.use_budget(total_amount)
                BudgetUsage.objects.create(
                    budget=budget,
                    usage_type='maintenance',
                    amount=total_amount,
                    description=f'备件出库: {spare_part.name} x {quantity}',
                    operator=self.request.user
                )
        
        serializer.save(operator=self.request.user, applicant=self.request.user)


class SparePartPurchaseRequestViewSet(viewsets.ModelViewSet):
    queryset = SparePartPurchaseRequest.objects.all()
    serializer_class = SparePartPurchaseRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'spare_part', 'applicant', 'approver']
    search_fields = ['request_no', 'spare_part__part_code', 'spare_part__name', 'reason']

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = SparePartPurchaseRequest.objects.filter(
            created_at__date=datetime.today().date()
        ).count() + 1
        request_no = f'SPR{today}{count:04d}'
        serializer.save(request_no=request_no, applicant=self.request.user)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        purchase_request = self.get_object()
        
        if purchase_request.status != SparePartPurchaseRequest.Status.DRAFT:
            return Response(
                {'status': 'error', 'message': '只能提交草稿状态的申请'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        spare_part = purchase_request.spare_part
        spare_part_type = spare_part.spare_part_type
        device_type = spare_part_type.device_type if spare_part_type else None
        
        if device_type:
            budget = Budget.objects.filter(
                device_type=device_type,
                status=Budget.Status.APPROVED,
                budget_type=Budget.Type.SPARE_PART
            ).order_by('-created_at').first()
            
            if budget:
                if not budget.can_allocate(purchase_request.total_amount):
                    return Response(
                        {
                            'status': 'error',
                            'message': f'预算不足。可用预算: {budget.available_amount}, 申请金额: {purchase_request.total_amount}'
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                budget.freeze_budget(purchase_request.total_amount)
                
                BudgetFreeze.objects.create(
                    budget=budget,
                    amount=purchase_request.total_amount,
                    reason=f'备件采购申请冻结: {purchase_request.request_no}',
                    related_document=purchase_request.request_no,
                    related_document_id=purchase_request.id,
                    operator=request.user
                )
        
        purchase_request.status = SparePartPurchaseRequest.Status.SUBMITTED
        purchase_request.save()
        
        return Response({'status': 'success', 'message': '申请已提交，预算已冻结'})

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        purchase_request = self.get_object()
        
        if purchase_request.status != SparePartPurchaseRequest.Status.SUBMITTED:
            return Response(
                {'status': 'error', 'message': '只能审批已提交的申请'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        purchase_request.status = SparePartPurchaseRequest.Status.APPROVED
        purchase_request.approver = request.user
        purchase_request.approval_date = timezone.now()
        purchase_request.save()
        
        return Response({'status': 'success', 'message': '申请已审批通过'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        purchase_request = self.get_object()
        
        if purchase_request.status != SparePartPurchaseRequest.Status.SUBMITTED:
            return Response(
                {'status': 'error', 'message': '只能驳回已提交的申请'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        spare_part = purchase_request.spare_part
        spare_part_type = spare_part.spare_part_type
        device_type = spare_part_type.device_type if spare_part_type else None
        
        if device_type:
            budget = Budget.objects.filter(
                device_type=device_type,
                status=Budget.Status.APPROVED,
                budget_type=Budget.Type.SPARE_PART
            ).order_by('-created_at').first()
            
            if budget:
                budget.unfreeze_budget(purchase_request.total_amount)
                
                BudgetFreeze.objects.filter(
                    budget=budget,
                    related_document_id=purchase_request.id
                ).update(
                    status=BudgetFreeze.Status.RELEASED,
                    release_date=timezone.now()
                )
        
        purchase_request.status = SparePartPurchaseRequest.Status.REJECTED
        purchase_request.approver = request.user
        purchase_request.approval_date = timezone.now()
        purchase_request.approval_comment = request.data.get('comment', '')
        purchase_request.save()
        
        return Response({'status': 'success', 'message': '申请已驳回，预算已释放'})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        purchase_request = self.get_object()
        
        if purchase_request.status != SparePartPurchaseRequest.Status.APPROVED:
            return Response(
                {'status': 'error', 'message': '只能完成已审批的申请'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        spare_part = purchase_request.spare_part
        spare_part.stock_quantity += purchase_request.quantity
        spare_part.save()
        
        SparePartStockIn.objects.create(
            spare_part=spare_part,
            quantity=purchase_request.quantity,
            unit_price=purchase_request.unit_price,
            operator=request.user,
            remark=f'采购申请入库: {purchase_request.request_no}'
        )
        
        spare_part_type = spare_part.spare_part_type
        device_type = spare_part_type.device_type if spare_part_type else None
        
        if device_type:
            budget = Budget.objects.filter(
                device_type=device_type,
                status=Budget.Status.APPROVED,
                budget_type=Budget.Type.SPARE_PART
            ).order_by('-created_at').first()
            
            if budget:
                budget.use_budget(purchase_request.total_amount)
                
                BudgetUsage.objects.create(
                    budget=budget,
                    usage_type='purchase',
                    amount=purchase_request.total_amount,
                    description=f'备件采购: {spare_part.name} x {purchase_request.quantity}',
                    related_document=purchase_request.request_no,
                    related_document_id=purchase_request.id,
                    operator=request.user
                )
                
                BudgetFreeze.objects.filter(
                    budget=budget,
                    related_document_id=purchase_request.id
                ).update(
                    status=BudgetFreeze.Status.USED,
                    release_date=timezone.now()
                )
        
        purchase_request.status = SparePartPurchaseRequest.Status.COMPLETED
        purchase_request.actual_delivery_date = timezone.now().date()
        purchase_request.save()
        
        return Response({'status': 'success', 'message': '采购已完成，库存已更新'})


class InventoryCheckViewSet(viewsets.ModelViewSet):
    queryset = InventoryCheck.objects.all()
    serializer_class = InventoryCheckSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'spare_part', 'operator']
    search_fields = ['check_no', 'spare_part__part_code', 'spare_part__name']

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = InventoryCheck.objects.filter(
            created_at__date=datetime.today().date()
        ).count() + 1
        check_no = f'IC{today}{count:04d}'
        
        spare_part = serializer.validated_data.get('spare_part')
        system_quantity = spare_part.stock_quantity if spare_part else 0
        
        serializer.save(
            check_no=check_no,
            operator=self.request.user,
            system_quantity=system_quantity
        )

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        inventory_check = self.get_object()
        
        if inventory_check.status != InventoryCheck.Status.IN_PROGRESS:
            return Response(
                {'status': 'error', 'message': '只能完成盘点中状态的记录'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        actual_quantity = request.data.get('actual_quantity')
        if actual_quantity is None:
            return Response(
                {'status': 'error', 'message': '请提供实际数量'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        inventory_check.actual_quantity = actual_quantity
        inventory_check.difference = actual_quantity - inventory_check.system_quantity
        inventory_check.difference_reason = request.data.get('difference_reason', '')
        inventory_check.status = InventoryCheck.Status.COMPLETED
        inventory_check.save()
        
        if inventory_check.difference != 0:
            spare_part = inventory_check.spare_part
            spare_part.stock_quantity = actual_quantity
            spare_part.save()
        
        return Response({'status': 'success', 'message': '盘点已完成'})
