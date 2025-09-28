from django.shortcuts import get_object_or_404, render

from .models import Device


def device_list(request):
    qs = Device.objects.select_related("tenant").all().order_by("tenant__name", "name")
    return render(request, "devices/device_list.html", {"devices": qs})


def device_detail(request, pk: int):
    device = get_object_or_404(Device, pk=pk)
    snaps = device.snapshots.all()[:50]
    return render(request, "devices/device_detail.html", {"device": device, "snaps": snaps})
