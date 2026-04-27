from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SparePartTypeViewSet, SparePartViewSet, SparePartStockInViewSet,
    SparePartStockOutViewSet, SparePartPurchaseRequestViewSet,
    InventoryCheckViewSet
)

router = DefaultRouter()
router.register(r'types', SparePartTypeViewSet, basename='spare-part-type')
router.register(r'spare-parts', SparePartViewSet, basename='spare-part')
router.register(r'stock-ins', SparePartStockInViewSet, basename='spare-part-stock-in')
router.register(r'stock-outs', SparePartStockOutViewSet, basename='spare-part-stock-out')
router.register(r'purchase-requests', SparePartPurchaseRequestViewSet, basename='spare-part-purchase-request')
router.register(r'inventory-checks', InventoryCheckViewSet, basename='inventory-check')

urlpatterns = [
    path('', include(router.urls)),
]
