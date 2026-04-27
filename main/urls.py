from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api-auth/', include('rest_framework.urls')),
    path('api/devices/', include('apps.devices.urls')),
    path('api/spare-parts/', include('apps.spare_parts.urls')),
    path('api/budgets/', include('apps.budgets.urls')),
    path('api/repairs/', include('apps.repairs.urls')),
    path('api/tools/', include('apps.tools.urls')),
    path('api/notifications/', include('apps.notifications.urls')),
    path('api/users/', include('apps.users.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
