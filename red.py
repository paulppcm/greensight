"""Detección local de la dirección IPv4 de la Raspberry Pi."""

import json
from pathlib import Path
import subprocess


def obtener_ip():
    """Devuelve la IPv4 de una interfaz WiFi conectada, o None."""
    try:
        resultado = subprocess.run(
            ["ip", "-j", "-4", "address", "show", "up", "scope", "global"],
            capture_output=True,
            text=True,
            check=True,
            timeout=1,
        )
    except (OSError, subprocess.SubprocessError):
        return None

    for interfaz in json.loads(resultado.stdout):
        ruta = Path("/sys/class/net") / interfaz["ifname"]
        if "LOWER_UP" not in interfaz["flags"]:
            continue
        if not ((ruta / "wireless").is_dir() or (ruta / "phy80211").is_dir()):
            continue
        for direccion in interfaz["addr_info"]:
            if direccion["family"] == "inet" and direccion["scope"] == "global":
                return direccion["local"]
    return None
