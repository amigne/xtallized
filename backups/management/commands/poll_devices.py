from django.core.management.base import BaseCommand

from backups.models import create_snapshot_if_changed
from backups.runner import run_driver
from devices.models import Device


def fetch_running_config(device: Device) -> str:
    return f"device={device.name}\nip={device.mgmt_ip}\nvendor={device.vendor}\n"


class Command(BaseCommand):
    help = (
        "Poll the equipments using driver (DSL/Python) and create a snapshot if a change happened."
    )

    def handle(self, *args, **options):
        for d in Device.objects.all():
            cfg = run_driver(d)
            snap, changed = create_snapshot_if_changed(d, cfg)
            status = "CHANGED" if changed else "NO-CHANGE"
            self.stdout.write(self.style.SUCCESS(f"[{status}] {d}"))
