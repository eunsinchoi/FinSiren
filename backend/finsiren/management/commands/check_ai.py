import json

from django.core.management.base import BaseCommand, CommandError

from ai.service import health_status


class Command(BaseCommand):
    help = "GMS 연결과 로컬 참고 데이터의 준비 상태를 확인합니다."

    def handle(self, *args, **options):
        status = health_status()
        self.stdout.write(json.dumps(status, ensure_ascii=False))
        if status["status"] != "healthy":
            raise CommandError("GMS 연결 또는 로컬 참고 데이터를 확인해 주세요.")
