from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RepairCategoryViewSet, RepairHistoryCaseViewSet, RepairReportViewSet,
    RepairProgressViewSet, RepairSparePartUsageViewSet, RepairCommentViewSet
)

router = DefaultRouter()
router.register(r'categories', RepairCategoryViewSet, basename='repair-category')
router.register(r'history-cases', RepairHistoryCaseViewSet, basename='repair-history-case')
router.register(r'reports', RepairReportViewSet, basename='repair-report')
router.register(r'progress-records', RepairProgressViewSet, basename='repair-progress')
router.register(r'spare-part-usages', RepairSparePartUsageViewSet, basename='repair-spare-part-usage')
router.register(r'comments', RepairCommentViewSet, basename='repair-comment')

urlpatterns = [
    path('', include(router.urls)),
]
