from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class SparePartsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.spare_parts'
    verbose_name = _('备件管理')
