from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    BudgetPeriodViewSet, BudgetViewSet,
    BudgetUsageViewSet, BudgetFreezeViewSet
)

router = DefaultRouter()
router.register(r'periods', BudgetPeriodViewSet, basename='budget-period')
router.register(r'budgets', BudgetViewSet, basename='budget')
router.register(r'usages', BudgetUsageViewSet, basename='budget-usage')
router.register(r'freezes', BudgetFreezeViewSet, basename='budget-freeze')

urlpatterns = [
    path('', include(router.urls)),
]
