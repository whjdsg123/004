from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
from .models import (
    ToolCategory, Tool, ToolReservation, ToolUsageRecord, ToolMaintenance
)
from .serializers import (
    ToolCategorySerializer, ToolSerializer, ToolReservationSerializer,
    ToolUsageRecordSerializer, ToolMaintenanceSerializer
)


class ToolCategoryViewSet(viewsets.ModelViewSet):
    queryset = ToolCategory.objects.all()
    serializer_class = ToolCategorySerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['is_active', 'min_skill_level']
    search_fields = ['name', 'code', 'description']


class ToolViewSet(viewsets.ModelViewSet):
    queryset = Tool.objects.all()
    serializer_class = ToolSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['tool_type', 'category', 'status', 'min_skill_level', 'require_approval']
    search_fields = ['tool_code', 'name', 'serial_number', 'qr_code']

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = Tool.objects.filter(created_at__date=datetime.today().date()).count() + 1
        tool_code = f'TL{today}{count:04d}'
        qr_code = f'QR{tool_code}'
        serializer.save(tool_code=tool_code, qr_code=qr_code)

    @action(detail=False, methods=['get'])
    def available(self, request):
        skill_level = request.query_params.get('skill_level')
        start_time = request.query_params.get('start_time')
        end_time = request.query_params.get('end_time')
        
        tools = Tool.objects.filter(
            status=Tool.Status.AVAILABLE,
            is_active=True
        )
        
        if skill_level:
            skill_levels = ['beginner', 'intermediate', 'advanced', 'expert']
            user_level_index = skill_levels.index(skill_level) if skill_level in skill_levels else 0
            
            available_tools = []
            for tool in tools:
                required_level = tool.min_skill_level
                required_level_index = skill_levels.index(required_level) if required_level in skill_levels else 0
                
                if user_level_index >= required_level_index:
                    available_tools.append(tool)
            
            tools = available_tools
        
        if start_time and end_time:
            try:
                start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                
                reserved_tool_ids = ToolReservation.objects.filter(
                    status__in=[ToolReservation.Status.APPROVED, ToolReservation.Status.IN_USE],
                    start_time__lt=end_dt,
                    end_time__gt=start_dt
                ).values_list('tool_id', flat=True)
                
                tools = [t for t in tools if t.id not in reserved_tool_ids]
            except (ValueError, TypeError):
                pass
        
        serializer = self.get_serializer(tools, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_skill_level(self, request):
        skill_level = request.query_params.get('skill_level', 'beginner')
        skill_levels = ['beginner', 'intermediate', 'advanced', 'expert']
        
        try:
            user_level_index = skill_levels.index(skill_level)
        except ValueError:
            user_level_index = 0
        
        tools = Tool.objects.filter(
            status=Tool.Status.AVAILABLE,
            is_active=True
        )
        
        available_tools = []
        for tool in tools:
            required_level = tool.min_skill_level
            try:
                required_level_index = skill_levels.index(required_level)
            except ValueError:
                required_level_index = 0
            
            if user_level_index >= required_level_index:
                available_tools.append(tool)
        
        serializer = self.get_serializer(available_tools, many=True)
        return Response({
            'user_skill_level': skill_level,
            'available_tools_count': len(available_tools),
            'tools': serializer.data
        })

    @action(detail=True, methods=['post'])
    def scan_qr(self, request, pk=None):
        tool = self.get_object()
        qr_code = request.data.get('qr_code')
        
        if not qr_code:
            return Response(
                {'status': 'error', 'message': '请提供二维码'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if tool.qr_code != qr_code:
            return Response(
                {'status': 'error', 'message': '二维码不匹配'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if tool.status == Tool.Status.IN_USE:
            return Response(
                {'status': 'error', 'message': '该工具正在使用中'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if tool.status != Tool.Status.AVAILABLE:
            return Response(
                {'status': 'error', 'message': f'该工具状态为{tool.get_status_display()}，无法使用'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not tool.can_user_use(request.user):
            return Response(
                {
                    'status': 'error',
                    'message': f'技能等级不足。需要{tool.get_min_skill_level_display()}等级，您当前为{request.user.get_skill_level_display()}'
                },
                status=status.HTTP_403_FORBIDDEN
            )
        
        return Response({
            'status': 'success',
            'message': '二维码验证成功',
            'tool': {
                'id': tool.id,
                'tool_code': tool.tool_code,
                'name': tool.name,
                'status': tool.status
            }
        })

    @action(detail=False, methods=['get'])
    def dashboard_stats(self, request):
        total = Tool.objects.filter(is_active=True).count()
        by_status = {}
        for status_choice in Tool.Status.choices:
            by_status[status_choice[0]] = Tool.objects.filter(
                status=status_choice[0],
                is_active=True
            ).count()
        
        by_type = {}
        for type_choice in Tool.ToolType.choices:
            by_type[type_choice[0]] = Tool.objects.filter(
                tool_type=type_choice[0],
                is_active=True
            ).count()
        
        total_usage_hours = sum(
            t.total_usage_hours for t in Tool.objects.filter(is_active=True)
        )
        
        upcoming_calibration = Tool.objects.filter(
            next_calibration_date__lte=timezone.now().date() + timedelta(days=30),
            is_active=True,
            status__in=[Tool.Status.AVAILABLE, Tool.Status.IN_USE]
        ).count()
        
        return Response({
            'total': total,
            'by_status': by_status,
            'by_type': by_type,
            'total_usage_hours': total_usage_hours,
            'upcoming_calibration': upcoming_calibration
        })


class ToolReservationViewSet(viewsets.ModelViewSet):
    queryset = ToolReservation.objects.all()
    serializer_class = ToolReservationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['tool', 'user', 'status', 'approver']
    search_fields = ['reservation_no', 'purpose', 'tool__tool_code', 'tool__name']

    def get_queryset(self):
        queryset = super().get_queryset()
        my_reservations = self.request.query_params.get('my_reservations')
        if my_reservations and my_reservations.lower() == 'true':
            queryset = queryset.filter(user=self.request.user)
        return queryset

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = ToolReservation.objects.filter(created_at__date=datetime.today().date()).count() + 1
        reservation_no = f'TR{today}{count:04d}'
        
        tool = serializer.validated_data.get('tool')
        start_time = serializer.validated_data.get('start_time')
        end_time = serializer.validated_data.get('end_time')
        
        if tool and not tool.can_user_use(self.request.user):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                f'技能等级不足。需要{tool.get_min_skill_level_display()}等级'
            )
        
        overlapping = ToolReservation.objects.filter(
            tool=tool,
            status__in=[ToolReservation.Status.APPROVED, ToolReservation.Status.IN_USE],
            start_time__lt=end_time,
            end_time__gt=start_time
        ).exists()
        
        if overlapping:
            from rest_framework.exceptions import ValidationError
            raise ValidationError('该时间段已被预约')
        
        if tool.require_approval:
            status = ToolReservation.Status.PENDING
        else:
            status = ToolReservation.Status.APPROVED
        
        serializer.save(
            reservation_no=reservation_no,
            user=self.request.user,
            status=status
        )

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        reservation = self.get_object()
        
        if reservation.status != ToolReservation.Status.PENDING:
            return Response(
                {'status': 'error', 'message': '只能审批待审批状态的预约'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        reservation.status = ToolReservation.Status.APPROVED
        reservation.approver = request.user
        reservation.approval_date = timezone.now()
        reservation.save()
        
        return Response({'status': 'success', 'message': '预约已批准'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        reservation = self.get_object()
        
        if reservation.status != ToolReservation.Status.PENDING:
            return Response(
                {'status': 'error', 'message': '只能驳回待审批状态的预约'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        reservation.status = ToolReservation.Status.REJECTED
        reservation.approver = request.user
        reservation.approval_date = timezone.now()
        reservation.approval_comment = request.data.get('comment', '')
        reservation.save()
        
        return Response({'status': 'success', 'message': '预约已驳回'})

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        reservation = self.get_object()
        
        if reservation.status not in [ToolReservation.Status.PENDING, ToolReservation.Status.APPROVED]:
            return Response(
                {'status': 'error', 'message': '只能取消待审批或已批准的预约'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if reservation.user != request.user and not request.user.is_staff:
            return Response(
                {'status': 'error', 'message': '只能取消自己的预约'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        reservation.status = ToolReservation.Status.CANCELLED
        reservation.save()
        
        return Response({'status': 'success', 'message': '预约已取消'})

    @action(detail=True, methods=['post'])
    def start_use(self, request, pk=None):
        reservation = self.get_object()
        
        if reservation.status != ToolReservation.Status.APPROVED:
            return Response(
                {'status': 'error', 'message': '只能开始已批准的预约'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if reservation.user != request.user:
            return Response(
                {'status': 'error', 'message': '只能开始自己的预约'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        tool = reservation.tool
        if tool.status != Tool.Status.AVAILABLE:
            return Response(
                {'status': 'error', 'message': '工具当前不可用'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        now = timezone.now()
        
        usage_record = ToolUsageRecord.objects.create(
            tool=tool,
            reservation=reservation,
            user=request.user,
            qr_scan_time=now,
            start_time=now,
            status=ToolUsageRecord.Status.ACTIVE,
            usage_purpose=reservation.purpose
        )
        
        tool.status = Tool.Status.IN_USE
        tool.save()
        
        reservation.status = ToolReservation.Status.IN_USE
        reservation.actual_start_time = now
        reservation.save()
        
        return Response({
            'status': 'success',
            'message': '已开始使用',
            'usage_record': ToolUsageRecordSerializer(usage_record).data
        })


class ToolUsageRecordViewSet(viewsets.ModelViewSet):
    queryset = ToolUsageRecord.objects.all()
    serializer_class = ToolUsageRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['tool', 'user', 'status', 'reservation']
    search_fields = ['tool__tool_code', 'tool__name', 'user__username', 'usage_purpose']

    def get_queryset(self):
        queryset = super().get_queryset()
        my_records = self.request.query_params.get('my_records')
        if my_records and my_records.lower() == 'true':
            queryset = queryset.filter(user=self.request.user)
        return queryset

    @action(detail=True, methods=['post'])
    def end_use(self, request, pk=None):
        usage_record = self.get_object()
        
        if usage_record.status != ToolUsageRecord.Status.ACTIVE:
            return Response(
                {'status': 'error', 'message': '该使用记录已结束'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if usage_record.user != request.user:
            return Response(
                {'status': 'error', 'message': '只能结束自己的使用'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        before_status = request.data.get('before_status', '')
        after_status = request.data.get('after_status', '')
        remark = request.data.get('remark', '')
        
        usage_record.before_status = before_status
        usage_record.after_status = after_status
        usage_record.remark = remark
        usage_record.complete_usage()
        
        reservation = usage_record.reservation
        if reservation:
            reservation.status = ToolReservation.Status.COMPLETED
            reservation.actual_end_time = usage_record.end_time
            reservation.save()
        
        return Response({
            'status': 'success',
            'message': '使用已结束',
            'usage_record': ToolUsageRecordSerializer(usage_record).data
        })

    @action(detail=False, methods=['get'])
    def current_active(self, request):
        active_records = ToolUsageRecord.objects.filter(
            status=ToolUsageRecord.Status.ACTIVE,
            user=request.user
        )
        serializer = self.get_serializer(active_records, many=True)
        return Response({
            'count': len(serializer.data),
            'records': serializer.data
        })


class ToolMaintenanceViewSet(viewsets.ModelViewSet):
    queryset = ToolMaintenance.objects.all()
    serializer_class = ToolMaintenanceSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['tool', 'maintenance_type', 'status', 'operator']
    search_fields = ['title', 'description', 'tool__tool_code', 'tool__name']

    def perform_create(self, serializer):
        serializer.save(operator=self.request.user)

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        maintenance = self.get_object()
        
        if maintenance.status != ToolMaintenance.Status.PENDING:
            return Response(
                {'status': 'error', 'message': '只能开始待处理状态的维护'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        tool = maintenance.tool
        tool.status = Tool.Status.MAINTENANCE
        tool.save()
        
        maintenance.status = ToolMaintenance.Status.IN_PROGRESS
        maintenance.start_time = timezone.now()
        maintenance.save()
        
        return Response({'status': 'success', 'message': '维护已开始'})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        maintenance = self.get_object()
        
        if maintenance.status != ToolMaintenance.Status.IN_PROGRESS:
            return Response(
                {'status': 'error', 'message': '只能完成处理中状态的维护'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        result = request.data.get('result', '')
        next_maintenance_date = request.data.get('next_maintenance_date')
        cost = request.data.get('cost')
        
        maintenance.result = result
        maintenance.next_maintenance_date = next_maintenance_date
        maintenance.cost = cost
        maintenance.status = ToolMaintenance.Status.COMPLETED
        maintenance.end_time = timezone.now()
        maintenance.save()
        
        tool = maintenance.tool
        tool.status = Tool.Status.AVAILABLE
        if next_maintenance_date:
            tool.next_calibration_date = next_maintenance_date
        tool.save()
        
        return Response({'status': 'success', 'message': '维护已完成'})
