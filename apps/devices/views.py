from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
from .models import (
    DeviceType, Device, PurchaseOrder, StockInRecord,
    UsageRecord, MaintenanceRecord, ScrapRecord
)
from .serializers import (
    DeviceTypeSerializer, DeviceSerializer, PurchaseOrderSerializer,
    StockInRecordSerializer, UsageRecordSerializer,
    MaintenanceRecordSerializer, ScrapRecordSerializer
)


class DeviceTypeViewSet(viewsets.ModelViewSet):
    queryset = DeviceType.objects.all()
    serializer_class = DeviceTypeSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['is_active', 'parent']
    search_fields = ['name', 'code', 'description']


class DeviceViewSet(viewsets.ModelViewSet):
    queryset = Device.objects.all()
    serializer_class = DeviceSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'device_type', 'current_user', 'department']
    search_fields = ['device_code', 'name', 'serial_number', 'specification']

    def get_queryset(self):
        queryset = super().get_queryset()
        status_param = self.request.query_params.get('status')
        if status_param:
            if ',' in status_param:
                status_list = status_param.split(',')
                queryset = queryset.filter(status__in=status_list)
        return queryset

    @action(detail=False, methods=['get'])
    def dashboard_stats(self, request):
        total = Device.objects.count()
        by_status = {}
        for status_choice in Device.Status.choices:
            by_status[status_choice[0]] = Device.objects.filter(status=status_choice[0]).count()
        
        upcoming_maintenance = Device.objects.filter(
            next_maintenance_date__lte=timezone.now().date() + timedelta(days=7)
        ).count()
        
        return Response({
            'total': total,
            'by_status': by_status,
            'upcoming_maintenance': upcoming_maintenance
        })

    @action(detail=False, methods=['get'])
    def upcoming_maintenance(self, request):
        days = int(request.query_params.get('days', 7))
        devices = Device.objects.filter(
            next_maintenance_date__lte=timezone.now().date() + timedelta(days=days),
            status__in=[Device.Status.IN_USE, Device.Status.IDLE]
        ).order_by('next_maintenance_date')
        serializer = self.get_serializer(devices, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def change_status(self, request, pk=None):
        device = self.get_object()
        new_status = request.data.get('status')
        if new_status in dict(Device.Status.choices):
            device.status = new_status
            device.save()
            return Response({'status': 'success', 'message': '状态已更新'})
        return Response({'status': 'error', 'message': '无效的状态值'}, status=400)


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.all()
    serializer_class = PurchaseOrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'device_type', 'applicant']
    search_fields = ['order_no', 'device_name', 'specification']

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = PurchaseOrder.objects.filter(created_at__date=datetime.today().date()).count() + 1
        order_no = f'PO{today}{count:04d}'
        serializer.save(order_no=order_no, applicant=self.request.user)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        order = self.get_object()
        if order.status == PurchaseOrder.Status.DRAFT:
            order.status = PurchaseOrder.Status.SUBMITTED
            order.save()
            return Response({'status': 'success', 'message': '已提交审批'})
        return Response({'status': 'error', 'message': '只能提交草稿状态的订单'}, status=400)

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        order = self.get_object()
        if order.status == PurchaseOrder.Status.SUBMITTED:
            order.status = PurchaseOrder.Status.APPROVED
            order.approver = request.user
            order.approval_date = timezone.now()
            order.save()
            return Response({'status': 'success', 'message': '已审批通过'})
        return Response({'status': 'error', 'message': '只能审批已提交的订单'}, status=400)

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        order = self.get_object()
        if order.status == PurchaseOrder.Status.APPROVED:
            order.status = PurchaseOrder.Status.COMPLETED
            order.delivery_date = timezone.now().date()
            order.save()
            return Response({'status': 'success', 'message': '订单已完成'})
        return Response({'status': 'error', 'message': '只能完成已审批的订单'}, status=400)


class StockInRecordViewSet(viewsets.ModelViewSet):
    queryset = StockInRecord.objects.all()
    serializer_class = StockInRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['device', 'operator']
    search_fields = ['batch_no', 'device__device_code', 'device__name']

    def perform_create(self, serializer):
        device = serializer.validated_data.get('device')
        if device:
            device.status = Device.Status.IN_STOCK
            device.save()
        serializer.save(operator=self.request.user)


class UsageRecordViewSet(viewsets.ModelViewSet):
    queryset = UsageRecord.objects.all()
    serializer_class = UsageRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'device', 'user']
    search_fields = ['device__device_code', 'device__name', 'user__username']

    def perform_create(self, serializer):
        device = serializer.validated_data.get('device')
        user = serializer.validated_data.get('user')
        if device and device.status == Device.Status.IN_STOCK:
            device.status = Device.Status.IN_USE
            device.current_user = user
            device.save()
        serializer.save(operator=self.request.user)

    @action(detail=True, methods=['post'])
    def return_device(self, request, pk=None):
        record = self.get_object()
        if record.status != '使用中':
            return Response({'status': 'error', 'message': '该设备已归还'}, status=400)
        
        device = record.device
        record.actual_return_date = timezone.now()
        record.status = '已归还'
        record.save()

        if device:
            device.status = Device.Status.IN_STOCK
            device.current_user = None
            device.save()

        return Response({'status': 'success', 'message': '设备已归还'})


class MaintenanceRecordViewSet(viewsets.ModelViewSet):
    queryset = MaintenanceRecord.objects.all()
    serializer_class = MaintenanceRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['maintenance_type', 'status', 'reporter', 'assignee']
    search_fields = ['title', 'description', 'device__device_code', 'device__name']

    def perform_create(self, serializer):
        serializer.save(reporter=self.request.user)

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        record = self.get_object()
        if record.status == MaintenanceRecord.Status.PENDING:
            record.status = MaintenanceRecord.Status.IN_PROGRESS
            record.start_time = timezone.now()
            record.save()
            device = record.device
            if device:
                device.status = Device.Status.MAINTENANCE
                device.save()
            return Response({'status': 'success', 'message': '开始维护'})
        return Response({'status': 'error', 'message': '只能处理待处理状态的记录'}, status=400)

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        record = self.get_object()
        if record.status == MaintenanceRecord.Status.IN_PROGRESS:
            record.status = MaintenanceRecord.Status.COMPLETED
            record.end_time = timezone.now()
            record.solution = request.data.get('solution', '')
            record.cost = request.data.get('cost')
            record.save()
            device = record.device
            if device:
                device.status = Device.Status.IN_USE
                device.last_maintenance_date = timezone.now().date()
                device.save()
            return Response({'status': 'success', 'message': '维护已完成'})
        return Response({'status': 'error', 'message': '只能完成处理中状态的记录'}, status=400)


class ScrapRecordViewSet(viewsets.ModelViewSet):
    queryset = ScrapRecord.objects.all()
    serializer_class = ScrapRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'applicant', 'approver']
    search_fields = ['scrap_no', 'device__device_code', 'device__name']

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = ScrapRecord.objects.filter(created_at__date=datetime.today().date()).count() + 1
        scrap_no = f'SR{today}{count:04d}'
        serializer.save(scrap_no=scrap_no, applicant=self.request.user)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        record = self.get_object()
        if record.status == ScrapRecord.Status.DRAFT:
            record.status = ScrapRecord.Status.SUBMITTED
            record.save()
            return Response({'status': 'success', 'message': '已提交审批'})
        return Response({'status': 'error', 'message': '只能提交草稿状态的记录'}, status=400)

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        record = self.get_object()
        if record.status == ScrapRecord.Status.SUBMITTED:
            record.status = ScrapRecord.Status.APPROVED
            record.approver = request.user
            record.approval_date = timezone.now()
            record.save()
            device = record.device
            if device:
                device.status = Device.Status.SCRAPPED
                device.save()
            return Response({'status': 'success', 'message': '已审批通过，设备已报废'})
        return Response({'status': 'error', 'message': '只能审批已提交的记录'}, status=400)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        record = self.get_object()
        if record.status == ScrapRecord.Status.SUBMITTED:
            record.status = ScrapRecord.Status.REJECTED
            record.approver = request.user
            record.approval_date = timezone.now()
            record.save()
            return Response({'status': 'success', 'message': '已驳回'})
        return Response({'status': 'error', 'message': '只能驳回已提交的记录'}, status=400)
