from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ToolCategoryViewSet, ToolViewSet, ToolReservationViewSet,
    ToolUsageRecordViewSet, ToolMaintenanceViewSet
)

router = DefaultRouter()
router.register(r'categories', ToolCategoryViewSet, basename='tool-category')
router.register(r'tools', ToolViewSet, basename='tool')
router.register(r'reservations', ToolReservationViewSet, basename='tool-reservation')
router.register(r'usage-records', ToolUsageRecordViewSet, basename='tool-usage-record')
router.register(r'maintenances', ToolMaintenanceViewSet, basename='tool-maintenance')

urlpatterns = [
    path('', include(router.urls)),
]
