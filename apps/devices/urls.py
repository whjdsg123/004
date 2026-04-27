from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    DeviceTypeViewSet, DeviceViewSet, PurchaseOrderViewSet,
    StockInRecordViewSet, UsageRecordViewSet,
    MaintenanceRecordViewSet, ScrapRecordViewSet
)

router = DefaultRouter()
router.register(r'device-types', DeviceTypeViewSet, basename='device-type')
router.register(r'devices', DeviceViewSet, basename='device')
router.register(r'purchase-orders', PurchaseOrderViewSet, basename='purchase-order')
router.register(r'stock-in-records', StockInRecordViewSet, basename='stock-in-record')
router.register(r'usage-records', UsageRecordViewSet, basename='usage-record')
router.register(r'maintenance-records', MaintenanceRecordViewSet, basename='maintenance-record')
router.register(r'scrap-records', ScrapRecordViewSet, basename='scrap-record')

urlpatterns = [
    path('', include(router.urls)),
]
