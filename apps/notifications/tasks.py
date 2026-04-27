from django.utils import timezone
from django.conf import settings
from datetime import datetime, timedelta
from apps.notifications.models import Notification, TodoItem, NotificationType, NotificationPriority, NotificationChannel
from apps.devices.models import Device
from apps.repairs.models import RepairReport
from apps.spare_parts.models import SparePart
from apps.tools.models import ToolReservation, ToolUsageRecord, Tool
from apps.users.models import User
import logging

logger = logging.getLogger(__name__)


def create_notification(
    recipient,
    title,
    content,
    notification_type=NotificationType.OTHER,
    priority=NotificationPriority.MEDIUM,
    channel=NotificationChannel.IN_APP,
    sender=None,
    related_model=None,
    related_id=None,
    send_immediately=True
):
    from datetime import datetime
    
    today = datetime.today().strftime('%Y%m%d')
    count = Notification.objects.filter(created_at__date=datetime.today().date()).count() + 1
    notification_no = f'NT{today}{count:04d}'
    
    notification = Notification.objects.create(
        notification_no=notification_no,
        title=title,
        content=content,
        notification_type=notification_type,
        priority=priority,
        channel=channel,
        sender=sender,
        recipient=recipient,
        related_model=related_model,
        related_id=related_id,
        status=Notification.Status.PENDING
    )
    
    if send_immediately and channel == NotificationChannel.IN_APP:
        notification.mark_as_sent()
    
    return notification


def create_todo_item(
    assignee,
    title,
    description='',
    todo_type=NotificationType.TASK_REMINDER,
    priority=TodoItem.Priority.MEDIUM,
    due_date=None,
    creator=None,
    related_model=None,
    related_id=None
):
    from datetime import datetime
    
    today = datetime.today().strftime('%Y%m%d')
    count = TodoItem.objects.filter(created_at__date=datetime.today().date()).count() + 1
    todo_no = f'TD{today}{count:04d}'
    
    todo = TodoItem.objects.create(
        todo_no=todo_no,
        title=title,
        description=description,
        assignee=assignee,
        creator=creator,
        todo_type=todo_type,
        priority=priority,
        due_date=due_date,
        related_model=related_model,
        related_id=related_id,
        status=TodoItem.Status.PENDING
    )
    
    return todo


def get_admins_and_managers():
    return User.objects.filter(
        role__in=[User.Role.ADMIN, User.Role.ENGINEER]
    )


def check_maintenance_reminders():
    logger.info('开始检查维保到期提醒...')
    
    today = timezone.now().date()
    warning_days = [7, 3, 1]
    
    for days in warning_days:
        target_date = today + timedelta(days=days)
        
        devices = Device.objects.filter(
            next_maintenance_date=target_date,
            status__in=[Device.Status.IN_USE, Device.Status.IDLE]
        )
        
        for device in devices:
            existing_notifications = Notification.objects.filter(
                recipient__in=get_admins_and_managers(),
                notification_type=NotificationType.MAINTENANCE_REMINDER,
                related_model='Device',
                related_id=device.id,
                created_at__date=today
            )
            
            if existing_notifications.exists():
                continue
            
            title = f'【维保提醒】设备 {device.name} 维保即将到期'
            content = (
                f'设备 {device.name}（编号: {device.device_code}）的维保即将于 {target_date} 到期。\n\n'
                f'设备信息：\n'
                f'- 设备类型: {device.device_type.name if device.device_type else "未分类"}\n'
                f'- 当前状态: {device.get_status_display()}\n'
                f'- 上次维保日期: {device.last_maintenance_date or "无"}\n'
                f'- 存放位置: {device.location or "未指定"}\n\n'
                f'请及时安排维保工作。'
            )
            
            recipients = get_admins_and_managers()
            for recipient in recipients:
                create_notification(
                    recipient=recipient,
                    title=title,
                    content=content,
                    notification_type=NotificationType.MAINTENANCE_REMINDER,
                    priority=NotificationPriority.HIGH if days <= 3 else NotificationPriority.MEDIUM,
                    related_model='Device',
                    related_id=device.id
                )
            
            if device.current_user:
                create_notification(
                    recipient=device.current_user,
                    title=title,
                    content=content,
                    notification_type=NotificationType.MAINTENANCE_REMINDER,
                    priority=NotificationPriority.HIGH if days <= 3 else NotificationPriority.MEDIUM,
                    related_model='Device',
                    related_id=device.id
                )
            
            create_todo_item(
                assignee=list(recipients)[0] if recipients else None,
                title=f'设备维保到期提醒：{device.name}',
                description=content,
                todo_type=NotificationType.MAINTENANCE_REMINDER,
                priority=TodoItem.Priority.HIGH if days <= 3 else TodoItem.Priority.MEDIUM,
                due_date=target_date,
                related_model='Device',
                related_id=device.id
            )
            
            logger.info(f'已发送设备 {device.device_code} 维保到期提醒（{days}天后到期）')
    
    overdue_devices = Device.objects.filter(
        next_maintenance_date__lt=today,
        status__in=[Device.Status.IN_USE, Device.Status.IDLE]
    )
    
    for device in overdue_devices:
        existing_notifications = Notification.objects.filter(
            recipient__in=get_admins_and_managers(),
            notification_type=NotificationType.MAINTENANCE_REMINDER,
            related_model='Device',
            related_id=device.id,
            created_at__date=today
        )
        
        if existing_notifications.exists():
            continue
        
        days_overdue = (today - device.next_maintenance_date).days
        title = f'【维保过期】设备 {device.name} 维保已过期 {days_overdue} 天'
        content = (
            f'设备 {device.name}（编号: {device.device_code}）的维保已过期 {days_overdue} 天。\n\n'
            f'设备信息：\n'
            f'- 设备类型: {device.device_type.name if device.device_type else "未分类"}\n'
            f'- 当前状态: {device.get_status_display()}\n'
            f'- 原维保日期: {device.next_maintenance_date}\n\n'
            f'请立即安排维保工作！'
        )
        
        recipients = get_admins_and_managers()
        for recipient in recipients:
            create_notification(
                recipient=recipient,
                title=title,
                content=content,
                notification_type=NotificationType.MAINTENANCE_REMINDER,
                priority=NotificationPriority.URGENT,
                related_model='Device',
                related_id=device.id
            )
        
        create_todo_item(
            assignee=list(recipients)[0] if recipients else None,
            title=f'设备维保过期：{device.name}',
            description=content,
            todo_type=NotificationType.MAINTENANCE_REMINDER,
            priority=TodoItem.Priority.URGENT,
            due_date=today,
            related_model='Device',
            related_id=device.id
        )
        
        logger.info(f'已发送设备 {device.device_code} 维保过期提醒（过期 {days_overdue} 天）')
    
    logger.info('维保到期提醒检查完成')


def check_repair_pending_reminders():
    logger.info('开始检查报修单待处理提醒...')
    
    now = timezone.now()
    
    pending_reports = RepairReport.objects.filter(
        status=RepairReport.Status.SUBMITTED
    )
    
    for report in pending_reports:
        time_elapsed = now - report.submit_time if report.submit_time else now - report.created_at
        hours_elapsed = time_elapsed.total_seconds() / 3600
        
        notification_intervals = [1, 4, 8, 24]
        interval_hours = [h for h in notification_intervals if hours_elapsed >= h]
        
        if not interval_hours:
            continue
        
        latest_interval = max(interval_hours)
        
        existing_notifications = Notification.objects.filter(
            notification_type=NotificationType.REPAIR_PENDING,
            related_model='RepairReport',
            related_id=report.id,
            created_at__gte=now - timedelta(hours=latest_interval)
        )
        
        if existing_notifications.exists():
            continue
        
        priority = NotificationPriority.HIGH if hours_elapsed >= 8 else NotificationPriority.MEDIUM
        
        title = f'【待处理报修】报修单 {report.report_no} 等待处理'
        content = (
            f'报修单 {report.report_no} 已等待处理 {int(hours_elapsed)} 小时。\n\n'
            f'报修信息：\n'
            f'- 故障设备: {report.device.name if report.device else "未指定"}\n'
            f'- 故障标题: {report.title}\n'
            f'- 优先级: {report.get_priority_display()}\n'
            f'- 提交时间: {report.submit_time or report.created_at}\n'
            f'- 故障描述: {report.description[:200]}...\n\n'
            f'请及时认领或分配处理。'
        )
        
        recipients = get_admins_and_managers()
        for recipient in recipients:
            create_notification(
                recipient=recipient,
                title=title,
                content=content,
                notification_type=NotificationType.REPAIR_PENDING,
                priority=priority,
                related_model='RepairReport',
                related_id=report.id
            )
        
        create_todo_item(
            assignee=list(recipients)[0] if recipients else None,
            title=f'处理报修单：{report.title}',
            description=content,
            todo_type=NotificationType.REPAIR_PENDING,
            priority=TodoItem.Priority.HIGH if hours_elapsed >= 8 else TodoItem.Priority.MEDIUM,
            due_date=now + timedelta(hours=24 - hours_elapsed),
            related_model='RepairReport',
            related_id=report.id
        )
        
        logger.info(f'已发送报修单 {report.report_no} 待处理提醒（等待 {int(hours_elapsed)} 小时）')
    
    assigned_reports = RepairReport.objects.filter(
        status=RepairReport.Status.ASSIGNED
    )
    
    for report in assigned_reports:
        if not report.assign_time:
            continue
        
        time_elapsed = now - report.assign_time
        hours_elapsed = time_elapsed.total_seconds() / 3600
        
        if hours_elapsed < 4:
            continue
        
        existing_notifications = Notification.objects.filter(
            notification_type=NotificationType.REPAIR_ASSIGNED,
            related_model='RepairReport',
            related_id=report.id,
            created_at__gte=now - timedelta(hours=4)
        )
        
        if existing_notifications.exists():
            continue
        
        if report.assignee:
            title = f'【待处理】您被分配的报修单 {report.report_no}'
            content = (
                f'您被分配处理的报修单 {report.report_no} 已等待 {int(hours_elapsed)} 小时。\n\n'
                f'报修信息：\n'
                f'- 故障设备: {report.device.name if report.device else "未指定"}\n'
                f'- 故障标题: {report.title}\n'
                f'- 优先级: {report.get_priority_display()}\n'
                f'- 分配时间: {report.assign_time}\n\n'
                f'请及时开始处理。'
            )
            
            create_notification(
                recipient=report.assignee,
                title=title,
                content=content,
                notification_type=NotificationType.REPAIR_ASSIGNED,
                priority=NotificationPriority.HIGH,
                related_model='RepairReport',
                related_id=report.id
            )
            
            create_todo_item(
                assignee=report.assignee,
                title=f'处理报修单：{report.title}',
                description=content,
                todo_type=NotificationType.REPAIR_ASSIGNED,
                priority=TodoItem.Priority.HIGH,
                due_date=now + timedelta(hours=8),
                related_model='RepairReport',
                related_id=report.id
            )
            
            logger.info(f'已发送报修单 {report.report_no} 分配提醒给 {report.assignee.username}')
    
    logger.info('报修单待处理提醒检查完成')


def check_spare_part_low_stock_reminders():
    logger.info('开始检查备件库存预警...')
    
    today = timezone.now().date()
    
    low_stock_parts = SparePart.objects.filter(
        stock_quantity__lte=0,
        is_active=True
    )
    
    for part in low_stock_parts:
        existing_notifications = Notification.objects.filter(
            notification_type=NotificationType.SPARE_PART_LOW_STOCK,
            related_model='SparePart',
            related_id=part.id,
            created_at__date=today
        )
        
        if existing_notifications.exists():
            continue
        
        title = f'【库存预警】备件 {part.name} 已无库存'
        content = (
            f'备件 {part.name}（编码: {part.part_code}）已无库存！\n\n'
            f'备件信息：\n'
            f'- 备件类型: {part.spare_part_type.name if part.spare_part_type else "未分类"}\n'
            f'- 规格型号: {part.specification or "未指定"}\n'
            f'- 当前库存: {part.stock_quantity}\n'
            f'- 最低库存: {part.min_stock}\n'
            f'- 库存差值: {part.stock_quantity - part.min_stock}\n'
            f'- 参考单价: {part.unit_price or "未设置"}\n'
            f'- 存放位置: {part.location or "未指定"}\n\n'
            f'请立即安排采购！'
        )
        
        recipients = get_admins_and_managers()
        for recipient in recipients:
            create_notification(
                recipient=recipient,
                title=title,
                content=content,
                notification_type=NotificationType.SPARE_PART_LOW_STOCK,
                priority=NotificationPriority.URGENT,
                related_model='SparePart',
                related_id=part.id
            )
        
        create_todo_item(
            assignee=list(recipients)[0] if recipients else None,
            title=f'紧急采购：{part.name}（无库存）',
            description=content,
            todo_type=NotificationType.SPARE_PART_LOW_STOCK,
            priority=TodoItem.Priority.URGENT,
            due_date=today,
            related_model='SparePart',
            related_id=part.id
        )
        
        logger.info(f'已发送备件 {part.part_code} 无库存预警')
    
    warning_parts = SparePart.objects.filter(
        stock_quantity__lte=models.F('min_stock'),
        stock_quantity__gt=0,
        is_active=True
    )
    
    for part in warning_parts:
        existing_notifications = Notification.objects.filter(
            notification_type=NotificationType.SPARE_PART_LOW_STOCK,
            related_model='SparePart',
            related_id=part.id,
            created_at__date=today
        )
        
        if existing_notifications.exists():
            continue
        
        title = f'【库存预警】备件 {part.name} 库存不足'
        content = (
            f'备件 {part.name}（编码: {part.part_code}）库存已低于最低库存线。\n\n'
            f'备件信息：\n'
            f'- 备件类型: {part.spare_part_type.name if part.spare_part_type else "未分类"}\n'
            f'- 规格型号: {part.specification or "未指定"}\n'
            f'- 当前库存: {part.stock_quantity}\n'
            f'- 最低库存: {part.min_stock}\n'
            f'- 库存差值: {part.stock_quantity - part.min_stock}\n'
            f'- 参考单价: {part.unit_price or "未设置"}\n'
            f'- 存放位置: {part.location or "未指定"}\n\n'
            f'请及时安排采购补充库存。'
        )
        
        recipients = get_admins_and_managers()
        for recipient in recipients:
            create_notification(
                recipient=recipient,
                title=title,
                content=content,
                notification_type=NotificationType.SPARE_PART_LOW_STOCK,
                priority=NotificationPriority.HIGH,
                related_model='SparePart',
                related_id=part.id
            )
        
        create_todo_item(
            assignee=list(recipients)[0] if recipients else None,
            title=f'补充库存：{part.name}',
            description=content,
            todo_type=NotificationType.SPARE_PART_LOW_STOCK,
            priority=TodoItem.Priority.HIGH,
            due_date=today + timedelta(days=3),
            related_model='SparePart',
            related_id=part.id
        )
        
        logger.info(f'已发送备件 {part.part_code} 库存不足预警')
    
    logger.info('备件库存预警检查完成')


from django.db import models


def check_tool_reservation_reminders():
    logger.info('开始检查工具预约提醒...')
    
    now = timezone.now()
    today = now.date()
    
    upcoming_reservations = ToolReservation.objects.filter(
        status=ToolReservation.Status.APPROVED,
        start_time__gte=now,
        start_time__lte=now + timedelta(hours=24)
    )
    
    for reservation in upcoming_reservations:
        time_until_start = reservation.start_time - now
        hours_until_start = time_until_start.total_seconds() / 3600
        
        reminder_intervals = [24, 12, 4, 1]
        interval_hours = [h for h in reminder_intervals if hours_until_start <= h]
        
        if not interval_hours:
            continue
        
        latest_interval = max(interval_hours)
        
        existing_notifications = Notification.objects.filter(
            notification_type=NotificationType.TOOL_RESERVATION,
            related_model='ToolReservation',
            related_id=reservation.id,
            created_at__gte=now - timedelta(hours=latest_interval)
        )
        
        if existing_notifications.exists():
            continue
        
        title = f'【预约提醒】工具预约即将开始（{int(hours_until_start)}小时后）'
        content = (
            f'您预约的工具即将开始使用。\n\n'
            f'预约信息：\n'
            f'- 预约单号: {reservation.reservation_no}\n'
            f'- 工具名称: {reservation.tool.name}\n'
            f'- 工具编码: {reservation.tool.tool_code}\n'
            f'- 开始时间: {reservation.start_time}\n'
            f'- 结束时间: {reservation.end_time}\n'
            f'- 使用目的: {reservation.purpose}\n\n'
            f'请按时使用。'
        )
        
        create_notification(
            recipient=reservation.user,
            title=title,
            content=content,
            notification_type=NotificationType.TOOL_RESERVATION,
            priority=NotificationPriority.MEDIUM,
            related_model='ToolReservation',
            related_id=reservation.id
        )
        
        logger.info(f'已发送工具预约 {reservation.reservation_no} 提醒给 {reservation.user.username}')
    
    logger.info('工具预约提醒检查完成')


def check_tool_usage_expired_reminders():
    logger.info('开始检查工具使用超时提醒...')
    
    now = timezone.now()
    
    active_usages = ToolUsageRecord.objects.filter(
        status=ToolUsageRecord.Status.ACTIVE
    )
    
    for usage in active_usages:
        if not usage.start_time:
            continue
        
        time_used = now - usage.start_time
        hours_used = time_used.total_seconds() / 3600
        
        tool = usage.tool
        max_hours = tool.max_usage_hours if tool.max_usage_hours else 24
        
        if hours_used <= max_hours:
            continue
        
        hours_overtime = hours_used - max_hours
        
        existing_notifications = Notification.objects.filter(
            notification_type=NotificationType.TOOL_USAGE_EXPIRED,
            related_model='ToolUsageRecord',
            related_id=usage.id,
            created_at__gte=now - timedelta(hours=1)
        )
        
        if existing_notifications.exists():
            continue
        
        title = f'【使用超时】工具 {tool.name} 使用已超时'
        content = (
            f'工具 {tool.name}（编码: {tool.tool_code}）使用已超时。\n\n'
            f'使用信息：\n'
            f'- 开始时间: {usage.start_time}\n'
            f'- 已使用时长: {int(hours_used)} 小时\n'
            f'- 最大使用时长: {max_hours} 小时\n'
            f'- 超时时长: {int(hours_overtime)} 小时\n'
            f'- 使用目的: {usage.usage_purpose}\n\n'
            f'请及时结束使用并归还工具。'
        )
        
        create_notification(
            recipient=usage.user,
            title=title,
            content=content,
            notification_type=NotificationType.TOOL_USAGE_EXPIRED,
            priority=NotificationPriority.HIGH,
            related_model='ToolUsageRecord',
            related_id=usage.id
        )
        
        recipients = get_admins_and_managers()
        for recipient in recipients:
            create_notification(
                recipient=recipient,
                title=title,
                content=content,
                notification_type=NotificationType.TOOL_USAGE_EXPIRED,
                priority=NotificationPriority.HIGH,
                related_model='ToolUsageRecord',
                related_id=usage.id
            )
        
        create_todo_item(
            assignee=usage.user,
            title=f'归还超时工具：{tool.name}',
            description=content,
            todo_type=NotificationType.TOOL_USAGE_EXPIRED,
            priority=TodoItem.Priority.HIGH,
            due_date=now,
            related_model='ToolUsageRecord',
            related_id=usage.id
        )
        
        logger.info(f'已发送工具 {tool.tool_code} 使用超时提醒（超时 {int(hours_overtime)} 小时）')
    
    logger.info('工具使用超时提醒检查完成')


def run_all_scheduled_tasks():
    logger.info('开始执行所有定时任务...')
    
    try:
        check_maintenance_reminders()
    except Exception as e:
        logger.error(f'维保到期提醒检查失败: {str(e)}')
    
    try:
        check_repair_pending_reminders()
    except Exception as e:
        logger.error(f'报修单待处理提醒检查失败: {str(e)}')
    
    try:
        check_spare_part_low_stock_reminders()
    except Exception as e:
        logger.error(f'备件库存预警检查失败: {str(e)}')
    
    try:
        check_tool_reservation_reminders()
    except Exception as e:
        logger.error(f'工具预约提醒检查失败: {str(e)}')
    
    try:
        check_tool_usage_expired_reminders()
    except Exception as e:
        logger.error(f'工具使用超时提醒检查失败: {str(e)}')
    
    logger.info('所有定时任务执行完成')
