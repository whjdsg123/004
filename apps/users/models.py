from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    class SkillLevel(models.TextChoices):
        BEGINNER = 'beginner', _('初级')
        INTERMEDIATE = 'intermediate', _('中级')
        ADVANCED = 'advanced', _('高级')
        EXPERT = 'expert', _('专家')

    class Role(models.TextChoices):
        ADMIN = 'admin', _('管理员')
        ENGINEER = 'engineer', _('工程师')
        TECHNICIAN = 'technician', _('技术员')
        USER = 'user', _('普通用户')

    skill_level = models.CharField(
        max_length=20,
        choices=SkillLevel.choices,
        default=SkillLevel.BEGINNER,
        verbose_name=_('技能等级')
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.USER,
        verbose_name=_('角色')
    )
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name=_('电话号码'))
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('部门'))
    position = models.CharField(max_length=100, blank=True, null=True, verbose_name=_('职位'))

    class Meta:
        verbose_name = _('用户')
        verbose_name_plural = _('用户')

    def __str__(self):
        return self.username
