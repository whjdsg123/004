from django.core.management.base import BaseCommand
from apps.notifications.tasks import run_all_scheduled_tasks
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = '手动运行定时通知任务'

    def handle(self, *args, **options):
        self.stdout.write('开始运行定时通知任务...')
        
        try:
            run_all_scheduled_tasks()
            self.stdout.write(self.style.SUCCESS('定时通知任务执行完成！'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'定时通知任务执行失败: {str(e)}'))
            logger.error(f'定时通知任务执行失败: {str(e)}')
