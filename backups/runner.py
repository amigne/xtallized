from __future__ import annotations

import os
import re
from typing import Any

import yaml
from jinja2 import Template

try:
    from netmiko import ConnectHandler
except Exception:
    ConnectHandler = None  # type: ignore

from devices.models import Device, Driver


class API:
    def __init__(self, conn):
        self._conn = conn

    def send(self, command: str) -> str:
        return self._conn.send_command(command, use_textfsm=False)

    def send_lines(self, commands: list[str]) -> str:
        out = []
        for c in commands:
            out.append(self.send(c))
        return "\n".join(out)


def _normalize(text: str, regex_multiline: str | None) -> str:
    if not regex_multiline:
        return text
    return re.sub(regex_multiline, "", text, flags=re.MULTILINE)


def _open_connection(device: Device):
    if ConnectHandler is None:

        class Dummy:
            def send_command(self, cmd, **kwargs):
                return f"# DUMMY OUTPUT for: {cmd}"

            def disconnect(self):
                pass

        return Dummy()
    platform = "cisco_xe" if device.vendor.slug == "cisco" else "autodetect"
    return ConnectHandler(
        device_type=platform,
        host=device.mgmt_ip,
        username=device.username,
        password=device.password,
        fast_cli=False,
    )


def run_driver(device: Device) -> str:
    drv: Driver | None = device.effective_driver
    if not drv:
        return f"device={device.name}\nno-driver\n"

    conn = _open_connection(device)
    try:
        if drv.mode == Driver.MODE_DSL:
            spec = yaml.safe_load(drv.code) or {}
            commands = spec.get("commands") or []
            join_with = spec.get("join_with") or "\n"
            rendered = []
            for cmd in commands:
                cmd_t = Template(cmd).render(device=device)
                if hasattr(conn, "send_command"):
                    rendered.append(conn.send_command(cmd_t))
                else:
                    rendered.append(f"# DUMMY OUTPUT for: {cmd_t}")
            text = join_with.join(rendered)
            return _normalize(text, drv.normalize_regex)

        elif drv.mode == Driver.MODE_PY:
            if os.getenv("ALLOW_DB_CODE_EXEC", "0") != "1":
                return "# Disabled Python driver (ALLOW_DB_CODE_EXEC!=1)"
            allowed_builtins = {
                "len": len,
                "range": range,
                "min": min,
                "max": max,
                "sum": sum,
                "any": any,
                "all": all,
                "str": str,
                "int": int,
                "float": float,
                "bool": bool,
                "enumerate": enumerate,
                "zip": zip,
            }
            glb: dict[str, Any] = {"__builtins__": allowed_builtins}
            lcl: dict[str, Any] = {}
            code = drv.code
            exec(code, glb, lcl)
            if "run" not in lcl:
                return "# Invalid Python driver: function run(api, device) is missing."
            api = API(conn)
            result = lcl["run"](api, device)
            return _normalize(str(result), drv.normalize_regex)
        else:
            return "# Unknown driver mode."
    finally:
        if hasattr(conn, "disconnect"):
            conn.disconnect()
