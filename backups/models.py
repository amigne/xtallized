from hashlib import sha256

from django.db import models
from django.utils import timezone

from devices.models import Device


class BackupSnapshot(models.Model):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="snapshots")
    created_at = models.DateTimeField(default=timezone.now)
    config_text = models.TextField()
    config_hash = models.CharField(max_length=64, db_index=True)  # sha256
    is_change = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["device", "config_hash"])]

    def save(self, *args, **kwargs):
        if not self.config_hash:
            self.config_hash = sha256(self.config_text.encode("utf-8")).hexdigest()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.device} @ {self.created_at:%Y-%m-%d %H:%M:%S}"


def create_snapshot_if_changed(
    device: Device, config_text: str
) -> tuple[BackupSnapshot | None, bool]:
    """
    Crée un snapshot uniquement si la config a changé.
    Retourne (snapshot|None, changed: bool)
    """
    h = sha256(config_text.encode("utf-8")).hexdigest()
    latest = device.snapshots.first()
    if latest and latest.config_hash == h:
        # pas de sauvegarde, juste MAJ last_polled_at
        device.last_polled_at = timezone.now()
        device.save(update_fields=["last_polled_at"])
        return None, False

    snap = BackupSnapshot.objects.create(
        device=device,
        config_text=config_text,
        config_hash=h,
        is_change=True,
    )
    # MAJ device: last_polled_at + last_changed_at
    now = timezone.now()
    device.last_polled_at = now
    device.last_changed_at = now
    device.save(update_fields=["last_polled_at", "last_changed_at"])
    return snap, True
