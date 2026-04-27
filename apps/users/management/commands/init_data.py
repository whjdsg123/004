from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from datetime import datetime, timedelta
from django.utils import timezone

User = get_user_model()


class Command(BaseCommand):
    help = '初始化设备运维管理系统数据'

    def handle(self, *args, **options):
        self.stdout.write('开始初始化系统数据...')

        self.create_superuser()
        self.create_users()
        self.create_device_types()
        self.create_devices()
        self.create_spare_part_types()
        self.create_spare_parts()
        self.create_budget_periods()
        self.create_budgets()
        self.create_repair_categories()
        self.create_tool_categories()
        self.create_tools()
        self.create_notification_templates()
        self.create_scheduled_tasks()

        self.stdout.write(self.style.SUCCESS('系统数据初始化完成！'))

    def create_scheduled_tasks(self):
        try:
            from django_q.models import Schedule
            from django.utils import timezone
            
            today = timezone.now()
            
            schedules_data = [
                {
                    'name': '维保到期提醒检查',
                    'func': 'apps.notifications.tasks.check_maintenance_reminders',
                    'schedule_type': Schedule.DAILY,
                    'next_run': today.replace(hour=8, minute=0, second=0, microsecond=0),
                    'repeats': -1,
                },
                {
                    'name': '报修单待处理提醒检查',
                    'func': 'apps.notifications.tasks.check_repair_pending_reminders',
                    'schedule_type': Schedule.HOURLY,
                    'next_run': today,
                    'repeats': -1,
                },
                {
                    'name': '备件库存预警检查',
                    'func': 'apps.notifications.tasks.check_spare_part_low_stock_reminders',
                    'schedule_type': Schedule.DAILY,
                    'next_run': today.replace(hour=9, minute=0, second=0, microsecond=0),
                    'repeats': -1,
                },
                {
                    'name': '工具预约提醒检查',
                    'func': 'apps.notifications.tasks.check_tool_reservation_reminders',
                    'schedule_type': Schedule.HOURLY,
                    'next_run': today,
                    'repeats': -1,
                },
                {
                    'name': '工具使用超时提醒检查',
                    'func': 'apps.notifications.tasks.check_tool_usage_expired_reminders',
                    'schedule_type': Schedule.HOURLY,
                    'next_run': today,
                    'repeats': -1,
                },
            ]
            
            for schedule_data in schedules_data:
                schedule, created = Schedule.objects.get_or_create(
                    name=schedule_data['name'],
                    defaults={
                        'func': schedule_data['func'],
                        'schedule_type': schedule_data['schedule_type'],
                        'next_run': schedule_data['next_run'],
                        'repeats': schedule_data['repeats'],
                    }
                )
                if created:
                    self.stdout.write(f'  已创建定时任务: {schedule_data["name"]}')
                    
        except ImportError:
            self.stdout.write(self.style.WARNING('  Django Q 未安装，跳过定时任务创建'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  创建定时任务失败: {str(e)}'))

    def create_superuser(self):
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'first_name': '系统',
                'last_name': '管理员',
                'role': User.Role.ADMIN,
                'skill_level': User.SkillLevel.EXPERT,
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(f'  已创建超级管理员: admin / admin123')
        else:
            self.stdout.write(f'  超级管理员已存在: admin')

    def create_users(self):
        users_data = [
            {
                'username': 'engineer1',
                'email': 'engineer1@example.com',
                'first_name': '张',
                'last_name': '工程师',
                'role': User.Role.ENGINEER,
                'skill_level': User.SkillLevel.ADVANCED,
                'phone': '13800138001',
                'department': '技术部',
                'position': '高级工程师',
            },
            {
                'username': 'engineer2',
                'email': 'engineer2@example.com',
                'first_name': '李',
                'last_name': '工程师',
                'role': User.Role.ENGINEER,
                'skill_level': User.SkillLevel.INTERMEDIATE,
                'phone': '13800138002',
                'department': '技术部',
                'position': '工程师',
            },
            {
                'username': 'technician1',
                'email': 'technician1@example.com',
                'first_name': '王',
                'last_name': '技术员',
                'role': User.Role.TECHNICIAN,
                'skill_level': User.SkillLevel.INTERMEDIATE,
                'phone': '13800138003',
                'department': '运维部',
                'position': '高级技术员',
            },
            {
                'username': 'user1',
                'email': 'user1@example.com',
                'first_name': '赵',
                'last_name': '六',
                'role': User.Role.USER,
                'skill_level': User.SkillLevel.BEGINNER,
                'phone': '13800138004',
                'department': '生产部',
                'position': '操作员',
            },
        ]

        for user_data in users_data:
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                defaults=user_data
            )
            if created:
                user.set_password('123456')
                user.save()
                self.stdout.write(f'  已创建用户: {user_data["username"]} / 123456')

    def create_device_types(self):
        from apps.devices.models import DeviceType

        device_types_data = [
            {'code': 'DT001', 'name': '生产设备', 'description': '用于生产制造的设备'},
            {'code': 'DT002', 'name': '检测设备', 'description': '用于质量检测的设备'},
            {'code': 'DT003', 'name': '仓储设备', 'description': '用于仓储物流的设备'},
            {'code': 'DT004', 'name': '办公设备', 'description': '用于办公的设备'},
            {'code': 'DT005', 'name': '环保设备', 'description': '用于环境保护的设备'},
        ]

        for dt_data in device_types_data:
            dt, created = DeviceType.objects.get_or_create(
                code=dt_data['code'],
                defaults=dt_data
            )
            if created:
                self.stdout.write(f'  已创建设备类型: {dt_data["code"]} - {dt_data["name"]}')

    def create_devices(self):
        from apps.devices.models import Device, DeviceType

        production_type = DeviceType.objects.filter(code='DT001').first()
        inspection_type = DeviceType.objects.filter(code='DT002').first()

        devices_data = [
            {
                'name': '数控车床',
                'device_code': 'DEV001',
                'device_type': production_type,
                'specification': 'CK6140',
                'serial_number': 'SN20230001',
                'manufacturer': '沈阳机床厂',
                'purchase_date': timezone.now().date() - timedelta(days=365),
                'purchase_price': 150000.00,
                'supplier': '沈阳机床销售公司',
                'location': '生产车间A区',
                'status': Device.Status.IN_USE,
                'department': '生产部',
                'warranty_start': timezone.now().date() - timedelta(days=365),
                'warranty_end': timezone.now().date() + timedelta(days=365),
                'maintenance_cycle_days': 90,
                'last_maintenance_date': timezone.now().date() - timedelta(days=30),
                'description': '高精度数控车床，用于精密零件加工',
            },
            {
                'name': '数控铣床',
                'device_code': 'DEV002',
                'device_type': production_type,
                'specification': 'VMC850',
                'serial_number': 'SN20230002',
                'manufacturer': '大连机床厂',
                'purchase_date': timezone.now().date() - timedelta(days=180),
                'purchase_price': 280000.00,
                'supplier': '大连机床销售公司',
                'location': '生产车间B区',
                'status': Device.Status.IN_USE,
                'department': '生产部',
                'warranty_start': timezone.now().date() - timedelta(days=180),
                'warranty_end': timezone.now().date() + timedelta(days=550),
                'maintenance_cycle_days': 90,
                'last_maintenance_date': timezone.now().date() - timedelta(days=10),
                'description': '立式加工中心，用于复杂零件加工',
            },
            {
                'name': '三坐标测量仪',
                'device_code': 'DEV003',
                'device_type': inspection_type,
                'specification': 'Global S',
                'serial_number': 'SN20220005',
                'manufacturer': '海克斯康',
                'purchase_date': timezone.now().date() - timedelta(days=500),
                'purchase_price': 850000.00,
                'supplier': '海克斯康中国',
                'location': '质检中心',
                'status': Device.Status.MAINTENANCE,
                'department': '质量部',
                'warranty_start': timezone.now().date() - timedelta(days=500),
                'warranty_end': timezone.now().date() + timedelta(days=230),
                'maintenance_cycle_days': 180,
                'last_maintenance_date': timezone.now().date() - timedelta(days=190),
                'description': '高精度三坐标测量仪，用于精密测量',
            },
        ]

        for dev_data in devices_data:
            dev, created = Device.objects.get_or_create(
                device_code=dev_data['device_code'],
                defaults=dev_data
            )
            if created:
                self.stdout.write(f'  已创建设备: {dev_data["device_code"]} - {dev_data["name"]}')

    def create_spare_part_types(self):
        from apps.spare_parts.models import SparePartType
        from apps.devices.models import DeviceType

        production_type = DeviceType.objects.filter(code='DT001').first()
        inspection_type = DeviceType.objects.filter(code='DT002').first()

        spare_types_data = [
            {'code': 'SPT001', 'name': '机械备件', 'device_type': production_type, 'description': '机械类备件'},
            {'code': 'SPT002', 'name': '电气备件', 'device_type': production_type, 'description': '电气类备件'},
            {'code': 'SPT003', 'name': '测量探头', 'device_type': inspection_type, 'description': '测量仪器专用探头'},
            {'code': 'SPT004', 'name': '润滑油脂', 'device_type': None, 'description': '各类润滑油脂'},
            {'code': 'SPT005', 'name': '密封件', 'device_type': production_type, 'description': '各类密封件'},
        ]

        for spt_data in spare_types_data:
            spt, created = SparePartType.objects.get_or_create(
                code=spt_data['code'],
                defaults=spt_data
            )
            if created:
                self.stdout.write(f'  已创建备件类型: {spt_data["code"]} - {spt_data["name"]}')

    def create_spare_parts(self):
        from apps.spare_parts.models import SparePart, SparePartType

        mechanical_type = SparePartType.objects.filter(code='SPT001').first()
        electrical_type = SparePartType.objects.filter(code='SPT002').first()
        probe_type = SparePartType.objects.filter(code='SPT003').first()
        grease_type = SparePartType.objects.filter(code='SPT004').first()

        spare_parts_data = [
            {
                'name': '轴承',
                'part_code': 'SP001',
                'spare_part_type': mechanical_type,
                'specification': '6205',
                'brand': 'SKF',
                'unit': SparePart.Unit.PIECE,
                'unit_price': 120.00,
                'stock_quantity': 50,
                'min_stock': 10,
                'max_stock': 100,
                'location': '备件库A-01',
                'supplier': 'SKF中国',
                'description': '深沟球轴承',
            },
            {
                'name': '伺服电机',
                'part_code': 'SP002',
                'spare_part_type': electrical_type,
                'specification': '1FL6042',
                'brand': '西门子',
                'unit': SparePart.Unit.PIECE,
                'unit_price': 8500.00,
                'stock_quantity': 2,
                'min_stock': 1,
                'max_stock': 5,
                'location': '备件库B-03',
                'supplier': '西门子中国',
                'description': '伺服电机，用于数控机床',
            },
            {
                'name': '红宝石测头',
                'part_code': 'SP003',
                'spare_part_type': probe_type,
                'specification': 'PS-1R',
                'brand': '雷尼绍',
                'unit': SparePart.Unit.PIECE,
                'unit_price': 3500.00,
                'stock_quantity': 3,
                'min_stock': 2,
                'max_stock': 10,
                'location': '备件库C-01',
                'supplier': '雷尼绍中国',
                'description': '三坐标测量仪专用测头',
            },
            {
                'name': '润滑油',
                'part_code': 'SP004',
                'spare_part_type': grease_type,
                'specification': 'VG46',
                'brand': '壳牌',
                'unit': SparePart.Unit.KG,
                'unit_price': 85.00,
                'stock_quantity': 100,
                'min_stock': 50,
                'max_stock': 200,
                'location': '油料库',
                'supplier': '壳牌中国',
                'description': '工业润滑油',
            },
            {
                'name': '密封圈',
                'part_code': 'SP005',
                'spare_part_type': mechanical_type,
                'specification': 'NBR-50',
                'brand': '国产',
                'unit': SparePart.Unit.PIECE,
                'unit_price': 15.00,
                'stock_quantity': 200,
                'min_stock': 50,
                'max_stock': 500,
                'location': '备件库A-05',
                'supplier': '本地供应商',
                'description': '丁腈橡胶密封圈',
            },
        ]

        for sp_data in spare_parts_data:
            sp, created = SparePart.objects.get_or_create(
                part_code=sp_data['part_code'],
                defaults=sp_data
            )
            if created:
                self.stdout.write(f'  已创建备件: {sp_data["part_code"]} - {sp_data["name"]}')

    def create_budget_periods(self):
        from apps.budgets.models import BudgetPeriod

        current_year = timezone.now().year

        periods_data = [
            {
                'name': f'{current_year}年度预算',
                'period_type': BudgetPeriod.Type.ANNUAL,
                'year': current_year,
                'start_date': datetime(current_year, 1, 1).date(),
                'end_date': datetime(current_year, 12, 31).date(),
                'is_active': True,
            },
            {
                'name': f'{current_year}年Q1预算',
                'period_type': BudgetPeriod.Type.QUARTERLY,
                'year': current_year,
                'quarter': 1,
                'start_date': datetime(current_year, 1, 1).date(),
                'end_date': datetime(current_year, 3, 31).date(),
                'is_active': True,
            },
            {
                'name': f'{current_year}年Q2预算',
                'period_type': BudgetPeriod.Type.QUARTERLY,
                'year': current_year,
                'quarter': 2,
                'start_date': datetime(current_year, 4, 1).date(),
                'end_date': datetime(current_year, 6, 30).date(),
                'is_active': True,
            },
        ]

        for bp_data in periods_data:
            bp, created = BudgetPeriod.objects.get_or_create(
                name=bp_data['name'],
                defaults=bp_data
            )
            if created:
                self.stdout.write(f'  已创建预算期间: {bp_data["name"]}')

    def create_budgets(self):
        from apps.budgets.models import Budget, BudgetPeriod
        from apps.devices.models import DeviceType

        annual_period = BudgetPeriod.objects.filter(period_type=BudgetPeriod.Type.ANNUAL).first()
        production_type = DeviceType.objects.filter(code='DT001').first()
        inspection_type = DeviceType.objects.filter(code='DT002').first()

        if not annual_period:
            self.stdout.write('  警告: 未找到年度预算期间，跳过预算创建')
            return

        budgets_data = [
            {
                'budget_no': 'BG2024001',
                'name': '生产设备采购预算',
                'budget_type': Budget.Type.DEVICE_PURCHASE,
                'device_type': production_type,
                'period': annual_period,
                'total_amount': 500000.00,
                'used_amount': 150000.00,
                'frozen_amount': 0,
                'status': Budget.Status.APPROVED,
                'description': '2024年度生产设备采购预算',
            },
            {
                'budget_no': 'BG2024002',
                'name': '生产设备备件采购预算',
                'budget_type': Budget.Type.SPARE_PART,
                'device_type': production_type,
                'period': annual_period,
                'total_amount': 200000.00,
                'used_amount': 50000.00,
                'frozen_amount': 0,
                'status': Budget.Status.APPROVED,
                'description': '2024年度生产设备备件采购预算',
            },
            {
                'budget_no': 'BG2024003',
                'name': '生产设备维修预算',
                'budget_type': Budget.Type.REPAIR,
                'device_type': production_type,
                'period': annual_period,
                'total_amount': 100000.00,
                'used_amount': 20000.00,
                'frozen_amount': 0,
                'status': Budget.Status.APPROVED,
                'description': '2024年度生产设备维修预算',
            },
            {
                'budget_no': 'BG2024004',
                'name': '检测设备维护预算',
                'budget_type': Budget.Type.MAINTENANCE,
                'device_type': inspection_type,
                'period': annual_period,
                'total_amount': 50000.00,
                'used_amount': 10000.00,
                'frozen_amount': 0,
                'status': Budget.Status.APPROVED,
                'description': '2024年度检测设备维护预算',
            },
        ]

        for bg_data in budgets_data:
            bg_data['available_amount'] = bg_data['total_amount'] - bg_data['used_amount'] - bg_data['frozen_amount']
            bg, created = Budget.objects.get_or_create(
                budget_no=bg_data['budget_no'],
                defaults=bg_data
            )
            if created:
                self.stdout.write(f'  已创建预算: {bg_data["budget_no"]} - {bg_data["name"]}')

    def create_repair_categories(self):
        from apps.repairs.models import RepairCategory

        categories_data = [
            {'code': 'RC001', 'name': '机械故障', 'description': '机械部件故障'},
            {'code': 'RC002', 'name': '电气故障', 'description': '电气系统故障'},
            {'code': 'RC003', 'name': '液压故障', 'description': '液压系统故障'},
            {'code': 'RC004', 'name': '软件故障', 'description': '控制软件故障'},
            {'code': 'RC005', 'name': '精度问题', 'description': '设备精度问题'},
            {'code': 'RC006', 'name': '其他故障', 'description': '其他类型故障'},
        ]

        for rc_data in categories_data:
            rc, created = RepairCategory.objects.get_or_create(
                code=rc_data['code'],
                defaults=rc_data
            )
            if created:
                self.stdout.write(f'  已创建故障类别: {rc_data["code"]} - {rc_data["name"]}')

    def create_tool_categories(self):
        from apps.tools.models import ToolCategory

        categories_data = [
            {'code': 'TC001', 'name': '精密测量工具', 'min_skill_level': 'intermediate', 'description': '用于精密测量的工具'},
            {'code': 'TC002', 'name': '专用拆装工具', 'min_skill_level': 'advanced', 'description': '设备专用拆装工具'},
            {'code': 'TC003', 'name': '电气检测仪器', 'min_skill_level': 'intermediate', 'description': '电气系统检测仪器'},
            {'code': 'TC004', 'name': '液压检测设备', 'min_skill_level': 'advanced', 'description': '液压系统检测设备'},
            {'code': 'TC005', 'name': '通用维修工具', 'min_skill_level': 'beginner', 'description': '通用维修工具'},
        ]

        for tc_data in categories_data:
            tc, created = ToolCategory.objects.get_or_create(
                code=tc_data['code'],
                defaults=tc_data
            )
            if created:
                self.stdout.write(f'  已创建工具类别: {tc_data["code"]} - {tc_data["name"]}')

    def create_tools(self):
        from apps.tools.models import Tool, ToolCategory

        measure_category = ToolCategory.objects.filter(code='TC001').first()
        special_category = ToolCategory.objects.filter(code='TC002').first()
        electrical_category = ToolCategory.objects.filter(code='TC003').first()

        tools_data = [
            {
                'name': '激光对中仪',
                'tool_code': 'TL001',
                'tool_type': Tool.ToolType.INSTRUMENT,
                'category': measure_category,
                'specification': 'Easy-Laser E710',
                'serial_number': 'INS2023001',
                'manufacturer': 'Easy-Laser',
                'qr_code': 'QRTL001',
                'status': Tool.Status.AVAILABLE,
                'location': '工具柜A-01',
                'min_skill_level': 'advanced',
                'require_approval': True,
                'max_usage_hours': 24,
                'energy_consumption_rate': 0.5,
                'purchase_date': timezone.now().date() - timedelta(days=180),
                'purchase_price': 85000.00,
                'description': '高精度激光对中仪，用于设备轴对中',
            },
            {
                'name': '数显扭矩扳手',
                'tool_code': 'TL002',
                'tool_type': Tool.ToolType.TOOL,
                'category': special_category,
                'specification': '10-100N.m',
                'serial_number': 'TL2023005',
                'manufacturer': '世达',
                'qr_code': 'QRTL002',
                'status': Tool.Status.AVAILABLE,
                'location': '工具柜B-02',
                'min_skill_level': 'intermediate',
                'require_approval': False,
                'max_usage_hours': 48,
                'energy_consumption_rate': 0,
                'purchase_date': timezone.now().date() - timedelta(days=90),
                'purchase_price': 3500.00,
                'description': '数显扭矩扳手，精密螺栓紧固',
            },
            {
                'name': '示波器',
                'tool_code': 'TL003',
                'tool_type': Tool.ToolType.INSTRUMENT,
                'category': electrical_category,
                'specification': 'MSO4024',
                'serial_number': 'INS2022012',
                'manufacturer': '泰克',
                'qr_code': 'QRTL003',
                'status': Tool.Status.IN_USE,
                'location': '工具柜C-01',
                'min_skill_level': 'intermediate',
                'require_approval': True,
                'max_usage_hours': 72,
                'energy_consumption_rate': 1.2,
                'purchase_date': timezone.now().date() - timedelta(days=365),
                'purchase_price': 45000.00,
                'description': '混合信号示波器，用于电气检测',
            },
        ]

        for tl_data in tools_data:
            tl, created = Tool.objects.get_or_create(
                tool_code=tl_data['tool_code'],
                defaults=tl_data
            )
            if created:
                self.stdout.write(f'  已创建工具: {tl_data["tool_code"]} - {tl_data["name"]}')

    def create_notification_templates(self):
        from apps.notifications.models import NotificationTemplate

        templates_data = [
            {
                'name': '维保到期提醒',
                'code': 'NT001',
                'notification_type': 'maintenance_reminder',
                'channel': 'in_app',
                'title_template': '【维保提醒】设备 ${device_name} 维保即将到期',
                'content_template': '设备 ${device_name}（编号: ${device_code}）的维保即将于 ${due_date} 到期。\n\n设备信息：\n- 设备类型: ${device_type}\n- 当前状态: ${status}\n- 上次维保日期: ${last_maintenance_date}\n\n请及时安排维保工作。',
                'variables': 'device_name, device_code, device_type, status, due_date, last_maintenance_date',
                'status': 'active',
                'description': '设备维保到期提醒模板',
            },
            {
                'name': '报修单待处理提醒',
                'code': 'NT002',
                'notification_type': 'repair_pending',
                'channel': 'in_app',
                'title_template': '【待处理】有新的报修单需要处理',
                'content_template': '报修单号: ${report_no}\n故障设备: ${device_name}（${device_code}）\n故障标题: ${title}\n故障描述: ${description}\n优先级: ${priority}\n\n请及时处理。',
                'variables': 'report_no, device_name, device_code, title, description, priority',
                'status': 'active',
                'description': '报修单待处理提醒模板',
            },
            {
                'name': '备件库存预警',
                'code': 'NT003',
                'notification_type': 'spare_part_low_stock',
                'channel': 'in_app',
                'title_template': '【库存预警】备件 ${part_name} 库存不足',
                'content_template': '备件信息：\n- 备件名称: ${part_name}\n- 备件编码: ${part_code}\n- 当前库存: ${current_stock}\n- 最低库存: ${min_stock}\n- 库存差值: ${difference}\n\n请及时补充库存。',
                'variables': 'part_name, part_code, current_stock, min_stock, difference',
                'status': 'active',
                'description': '备件库存预警模板',
            },
            {
                'name': '工具预约提醒',
                'code': 'NT004',
                'notification_type': 'tool_reservation',
                'channel': 'in_app',
                'title_template': '【预约提醒】您有工具预约即将开始',
                'content_template': '您预约的工具信息：\n- 工具名称: ${tool_name}\n- 工具编码: ${tool_code}\n- 预约开始时间: ${start_time}\n- 预约结束时间: ${end_time}\n- 预约状态: ${status}\n\n请按时使用。',
                'variables': 'tool_name, tool_code, start_time, end_time, status',
                'status': 'active',
                'description': '工具预约提醒模板',
            },
        ]

        for nt_data in templates_data:
            nt, created = NotificationTemplate.objects.get_or_create(
                code=nt_data['code'],
                defaults=nt_data
            )
            if created:
                self.stdout.write(f'  已创建消息模板: {nt_data["code"]} - {nt_data["name"]}')
