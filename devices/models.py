from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Tenant(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)

    def __str__(self):
        return self.name


class Vendor(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)

    def __str__(self):
        return self.name


class Driver(models.Model):
    MODE_DSL = "dsl"
    MODE_PY = "python"
    MODE_CHOICES = [(MODE_DSL, "DSL (YAML)"), (MODE_PY, "Python (avancé)")]

    name = models.CharField(max_length=120, unique=True)
    vendor = models.ForeignKey(
        Vendor, on_delete=models.SET_NULL, null=True, blank=True, related_name="drivers"
    )
    mode = models.CharField(max_length=12, choices=MODE_CHOICES, default=MODE_DSL)
    code = models.TextField(help_text="DSL YAML (mode=DSL) ou code Python (mode=Python).")
    normalize_regex = models.TextField(
        blank=True, help_text="Regex (multiligne) à supprimer du rendu final."
    )
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["vendor", "is_active"])]

    def clean(self):
        if self.mode == self.MODE_PY and "def run(" not in self.code:
            raise ValidationError(
                "En mode Python, le code doit définir une fonction run(api, device)."
            )

    def __str__(self):
        v = f" [{self.vendor}]" if self.vendor_id else ""
        return f"{self.name}{v}"


class Device(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="devices")
    vendor = models.ForeignKey(Vendor, on_delete=models.PROTECT, related_name="devices")
    driver = models.ForeignKey(
        Driver, on_delete=models.SET_NULL, null=True, blank=True, related_name="devices"
    )

    name = models.CharField(max_length=120)
    mgmt_ip = models.GenericIPAddressField(protocol="IPv4")
    os_type = models.CharField(max_length=64, blank=True)

    username = models.CharField(max_length=128, blank=True)  # MVP simple
    password = models.CharField(max_length=256, blank=True)  # MVP simple (à chiffrer plus tard)

    last_polled_at = models.DateTimeField(null=True, blank=True)
    last_changed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("tenant", "name")

    def __str__(self):
        return f"{self.name} ({self.mgmt_ip})"

    @property
    def effective_driver(self) -> Driver | None:
        if self.driver and self.driver.is_active:
            return self.driver
        return self.vendor.drivers.filter(is_active=True).first()
