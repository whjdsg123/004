from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'skill_level', 'is_staff')
    list_filter = ('role', 'skill_level', 'is_staff', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('附加信息', {
            'fields': ('role', 'skill_level', 'phone', 'department', 'position')
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('附加信息', {
            'fields': ('role', 'skill_level', 'phone', 'department', 'position')
        }),
    )
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('username',)
