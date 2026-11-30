"""Último ciclo completado, compartido entre el hilo de control y la API."""

from threading import Lock


_lock = Lock()
_estado = None


def publicar(datos, control):
    global _estado
    with _lock:
        _estado = {"datos": datos.copy(), "control": control.copy()}


def consultar():
    with _lock:
        if _estado is None:
            return None
        return {
            "datos": _estado["datos"].copy(),
            "control": _estado["control"].copy(),
        }


def invalidar():
    global _estado
    with _lock:
        _estado = None
