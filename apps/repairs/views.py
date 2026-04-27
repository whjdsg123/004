from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
from .models import (
    RepairCategory, RepairHistoryCase, RepairReport,
    RepairProgress, RepairSparePartUsage, RepairComment
)
from apps.spare_parts.models import SparePart
from apps.budgets.models import Budget, BudgetUsage
from .serializers import (
    RepairCategorySerializer, RepairHistoryCaseSerializer, RepairReportSerializer,
    RepairProgressSerializer, RepairSparePartUsageSerializer, RepairCommentSerializer
)


class RepairCategoryViewSet(viewsets.ModelViewSet):
    queryset = RepairCategory.objects.all()
    serializer_class = RepairCategorySerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['is_active', 'parent']
    search_fields = ['name', 'code', 'description']


class RepairHistoryCaseViewSet(viewsets.ModelViewSet):
    queryset = RepairHistoryCase.objects.all()
    serializer_class = RepairHistoryCaseSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['device', 'category', 'severity', 'is_verified']
    search_fields = ['title', 'symptom_description', 'cause_analysis', 'solution', 'keywords']

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.view_count += 1
        instance.save()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def match_cases(self, request):
        symptom = request.data.get('symptom', '')
        device_id = request.data.get('device_id')
        category_id = request.data.get('category_id')
        
        if not symptom:
            return Response(
                {'status': 'error', 'message': '请提供故障描述'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        cases = RepairHistoryCase.objects.filter(is_verified=True)
        
        if device_id:
            cases = cases.filter(device_id=device_id)
        
        if category_id:
            cases = cases.filter(category_id=category_id)
        
        symptom_words = set(symptom.lower().split())
        matched_cases = []
        for case in cases:
            case_text = f"{case.title} {case.symptom_description} {case.keywords or ''}".lower()
            case_words = set(case_text.split())
            common_words = symptom_words & case_words
            if common_words:
                match_score = len(common_words) / len(symptom_words) if symptom_words else 0
                matched_cases.append({
                    'case': case,
                    'score': match_score,
                    'matched_words': list(common_words)
                })
        
        matched_cases.sort(key=lambda x: x['score'], reverse=True)
        top_cases = matched_cases[:10]
        
        serializer = RepairHistoryCaseSerializer([c['case'] for c in top_cases], many=True)
        
        result = []
        for i, item in enumerate(serializer.data):
            item['match_score'] = round(top_cases[i]['score'], 2)
            item['matched_words'] = top_cases[i]['matched_words']
            result.append(item)
        
        return Response({
            'total_matched': len(matched_cases),
            'top_cases': result
        })


class RepairReportViewSet(viewsets.ModelViewSet):
    queryset = RepairReport.objects.all()
    serializer_class = RepairReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['device', 'category', 'priority', 'status', 'reporter', 'assignee', 'reviewer']
    search_fields = ['report_no', 'title', 'description', 'solution']

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        status_param = self.request.query_params.get('status')
        if status_param:
            if ',' in status_param:
                status_list = status_param.split(',')
                queryset = queryset.filter(status__in=status_list)
        
        my_reports = self.request.query_params.get('my_reports')
        if my_reports and my_reports.lower() == 'true':
            queryset = queryset.filter(Q(reporter=user) | Q(assignee=user) | Q(reviewer=user))
        
        return queryset

    def perform_create(self, serializer):
        from datetime import datetime
        today = datetime.today().strftime('%Y%m%d')
        count = RepairReport.objects.filter(created_at__date=datetime.today().date()).count() + 1
        report_no = f'RR{today}{count:04d}'
        
        report = serializer.save(report_no=report_no, reporter=self.request.user)
        
        if report.description:
            matched_cases = self._auto_match_cases(report)
            if matched_cases:
                report.matched_cases.set([c['case'] for c in matched_cases[:5]])

    def _auto_match_cases(self, report):
        symptom = report.description
        device = report.device
        category = report.category
        
        cases = RepairHistoryCase.objects.filter(is_verified=True)
        
        if device:
            cases = cases.filter(device=device)
        
        if category:
            cases = cases.filter(category=category)
        
        symptom_words = set(symptom.lower().split())
        matched_cases = []
        for case in cases:
            case_text = f"{case.title} {case.symptom_description} {case.keywords or ''}".lower()
            case_words = set(case_text.split())
            common_words = symptom_words & case_words
            if common_words:
                match_score = len(common_words) / len(symptom_words) if symptom_words else 0
                matched_cases.append({
                    'case': case,
                    'score': match_score
                })
        
        matched_cases.sort(key=lambda x: x['score'], reverse=True)
        return matched_cases

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        report = self.get_object()
        
        if report.status != RepairReport.Status.DRAFT:
            return Response(
                {'status': 'error', 'message': '只能提交草稿状态的报修单'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        report.status = RepairReport.Status.SUBMITTED
        report.submit_time = timezone.now()
        report.save()
        
        RepairProgress.objects.create(
            repair_report=report,
            operator=request.user,
            from_status=RepairReport.Status.DRAFT,
            to_status=RepairReport.Status.SUBMITTED,
            action='提交报修',
            description='用户提交故障报修单'
        )
        
        return Response({'status': 'success', 'message': '报修单已提交'})

    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        report = self.get_object()
        assignee_id = request.data.get('assignee_id')
        
        if report.status not in [RepairReport.Status.SUBMITTED, RepairReport.Status.PENDING_REVIEW]:
            return Response(
                {'status': 'error', 'message': '只能分配已提交或待审核的报修单'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not assignee_id:
            return Response(
                {'status': 'error', 'message': '请指定处理人'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from django.contrib.auth import get_user_model
        User = get_user_model()
        try:
            assignee = User.objects.get(id=assignee_id)
        except User.DoesNotExist:
            return Response(
                {'status': 'error', 'message': '处理人不存在'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        report.assignee = assignee
        report.status = RepairReport.Status.ASSIGNED
        report.assign_time = timezone.now()
        report.save()
        
        RepairProgress.objects.create(
            repair_report=report,
            operator=request.user,
            from_status=RepairReport.Status.SUBMITTED,
            to_status=RepairReport.Status.ASSIGNED,
            action='分配任务',
            description=f'分配给 {assignee.username} 处理'
        )
        
        return Response({'status': 'success', 'message': '报修单已分配'})

    @action(detail=True, methods=['post'])
    def claim(self, request, pk=None):
        report = self.get_object()
        
        if report.status != RepairReport.Status.SUBMITTED:
            return Response(
                {'status': 'error', 'message': '只能认领已提交的报修单'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        report.assignee = request.user
        report.status = RepairReport.Status.ASSIGNED
        report.assign_time = timezone.now()
        report.save()
        
        RepairProgress.objects.create(
            repair_report=report,
            operator=request.user,
            from_status=RepairReport.Status.SUBMITTED,
            to_status=RepairReport.Status.ASSIGNED,
            action='认领任务',
            description=f'{request.user.username} 认领了该报修单'
        )
        
        return Response({'status': 'success', 'message': '已认领该报修单'})

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        report = self.get_object()
        
        if report.status != RepairReport.Status.ASSIGNED:
            return Response(
                {'status': 'error', 'message': '只能开始处理已分配的报修单'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if report.assignee and report.assignee != request.user:
            return Response(
                {'status': 'error', 'message': '只有指定的处理人才能开始处理'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        report.status = RepairReport.Status.IN_PROGRESS
        report.start_time = timezone.now()
        report.save()
        
        RepairProgress.objects.create(
            repair_report=report,
            operator=request.user,
            from_status=RepairReport.Status.ASSIGNED,
            to_status=RepairReport.Status.IN_PROGRESS,
            action='开始处理',
            description='开始处理故障'
        )
        
        return Response({'status': 'success', 'message': '已开始处理'})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        report = self.get_object()
        
        if report.status != RepairReport.Status.IN_PROGRESS:
            return Response(
                {'status': 'error', 'message': '只能完成处理中的报修单'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        solution = request.data.get('solution', '')
        root_cause = request.data.get('root_cause', '')
        preventive_measures = request.data.get('preventive_measures', '')
        actual_cost = request.data.get('actual_cost')
        
        report.solution = solution
        report.root_cause = root_cause
        report.preventive_measures = preventive_measures
        report.actual_cost = actual_cost
        report.status = RepairReport.Status.PENDING_REVIEW
        report.complete_time = timezone.now()
        report.save()
        
        RepairProgress.objects.create(
            repair_report=report,
            operator=request.user,
            from_status=RepairReport.Status.IN_PROGRESS,
            to_status=RepairReport.Status.PENDING_REVIEW,
            action='提交审核',
            description='处理完成，提交审核'
        )
        
        if solution:
            RepairHistoryCase.objects.create(
                device=report.device,
                category=report.category,
                title=f'[故障解决] {report.title}',
                symptom_description=report.description,
                solution=solution,
                cause_analysis=root_cause,
                keywords=request.data.get('keywords', ''),
                created_by=request.user,
                is_verified=False
            )
        
        return Response({'status': 'success', 'message': '处理完成，待审核'})

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        report = self.get_object()
        
        if report.status != RepairReport.Status.PENDING_REVIEW:
            return Response(
                {'status': 'error', 'message': '只能审核待审核状态的报修单'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        review_comment = request.data.get('review_comment', '')
        
        report.reviewer = request.user
        report.review_comment = review_comment
        report.status = RepairReport.Status.COMPLETED
        report.review_time = timezone.now()
        report.save()
        
        RepairProgress.objects.create(
            repair_report=report,
            operator=request.user,
            from_status=RepairReport.Status.PENDING_REVIEW,
            to_status=RepairReport.Status.COMPLETED,
            action='审核通过',
            description=f'审核通过。审核意见: {review_comment}'
        )
        
        return Response({'status': 'success', 'message': '审核通过，报修单已完成'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        report = self.get_object()
        
        if report.status != RepairReport.Status.PENDING_REVIEW:
            return Response(
                {'status': 'error', 'message': '只能驳回待审核状态的报修单'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        review_comment = request.data.get('review_comment', '')
        
        report.reviewer = request.user
        report.review_comment = review_comment
        report.status = RepairReport.Status.IN_PROGRESS
        report.save()
        
        RepairProgress.objects.create(
            repair_report=report,
            operator=request.user,
            from_status=RepairReport.Status.PENDING_REVIEW,
            to_status=RepairReport.Status.IN_PROGRESS,
            action='审核驳回',
            description=f'审核驳回，需重新处理。审核意见: {review_comment}'
        )
        
        return Response({'status': 'success', 'message': '已驳回，需重新处理'})

    @action(detail=True, methods=['post'])
    def use_spare_part(self, request, pk=None):
        report = self.get_object()
        
        if report.status != RepairReport.Status.IN_PROGRESS:
            return Response(
                {'status': 'error', 'message': '只能在处理中使用备件'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        spare_part_id = request.data.get('spare_part_id')
        quantity = int(request.data.get('quantity', 1))
        usage_purpose = request.data.get('usage_purpose', '')
        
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
        
        total_amount = quantity * (spare_part.unit_price or 0)
        
        from apps.budgets.models import Budget, BudgetUsage
        device = report.device
        if device and device.device_type:
            budget = Budget.objects.filter(
                device_type=device.device_type,
                status=Budget.Status.APPROVED,
                budget_type__in=[Budget.Type.REPAIR, Budget.Type.MAINTENANCE]
            ).order_by('-created_at').first()
            
            if budget and budget.available_amount < total_amount:
                return Response(
                    {
                        'status': 'error',
                        'message': f'预算不足。可用预算: {budget.available_amount}, 申请金额: {total_amount}'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        spare_part.stock_quantity -= quantity
        spare_part.save()
        
        usage = RepairSparePartUsage.objects.create(
            repair_report=report,
            spare_part=spare_part,
            quantity=quantity,
            unit_price=spare_part.unit_price or 0,
            usage_purpose=usage_purpose,
            operator=request.user
        )
        
        if device and device.device_type:
            budget = Budget.objects.filter(
                device_type=device.device_type,
                status=Budget.Status.APPROVED,
                budget_type__in=[Budget.Type.REPAIR, Budget.Type.MAINTENANCE]
            ).order_by('-created_at').first()
            
            if budget:
                budget.use_budget(usage.total_amount)
                BudgetUsage.objects.create(
                    budget=budget,
                    usage_type='repair',
                    amount=usage.total_amount,
                    description=f'维修备件使用: {spare_part.name} x {quantity}',
                    related_document=report.report_no,
                    related_document_id=report.id,
                    operator=request.user
                )
        
        serializer = RepairSparePartUsageSerializer(usage)
        return Response({
            'status': 'success',
            'message': '备件已领用',
            'usage': serializer.data
        })

    @action(detail=False, methods=['get'])
    def dashboard_stats(self, request):
        total = RepairReport.objects.count()
        by_status = {}
        for status_choice in RepairReport.Status.choices:
            by_status[status_choice[0]] = RepairReport.objects.filter(status=status_choice[0]).count()
        
        by_priority = {}
        for priority_choice in RepairReport.Priority.choices:
            by_priority[priority_choice[0]] = RepairReport.objects.filter(priority=priority_choice[0]).count()
        
        pending_review = RepairReport.objects.filter(status=RepairReport.Status.PENDING_REVIEW).count()
        in_progress = RepairReport.objects.filter(status=RepairReport.Status.IN_PROGRESS).count()
        
        return Response({
            'total': total,
            'by_status': by_status,
            'by_priority': by_priority,
            'pending_review': pending_review,
            'in_progress': in_progress
        })

    @action(detail=True, methods=['get'])
    def progress_history(self, request, pk=None):
        report = self.get_object()
        progress_records = RepairProgress.objects.filter(repair_report=report).order_by('created_at')
        serializer = RepairProgressSerializer(progress_records, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def matched_cases(self, request, pk=None):
        report = self.get_object()
        matched_cases = report.matched_cases.all()
        serializer = RepairHistoryCaseSerializer(matched_cases, many=True)
        return Response(serializer.data)


class RepairProgressViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = RepairProgress.objects.all()
    serializer_class = RepairProgressSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['repair_report', 'operator', 'from_status', 'to_status']
    search_fields = ['action', 'description']


class RepairSparePartUsageViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = RepairSparePartUsage.objects.all()
    serializer_class = RepairSparePartUsageSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['repair_report', 'spare_part', 'operator']
    search_fields = ['usage_purpose']


class RepairCommentViewSet(viewsets.ModelViewSet):
    queryset = RepairComment.objects.all()
    serializer_class = RepairCommentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['repair_report', 'user', 'is_internal']
    search_fields = ['content']

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_queryset(self):
        queryset = super().get_queryset()
        is_internal = self.request.query_params.get('is_internal')
        if is_internal is not None:
            if is_internal.lower() == 'true':
                queryset = queryset.filter(is_internal=True)
            else:
                queryset = queryset.filter(is_internal=False)
        return queryset
