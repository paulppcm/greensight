"""Último ciclo completado, compartido entre el hilo de control y la API."""

import time
from threading import Lock

from config import TIEMPO_USUARIO_ACTIVO


_lock = Lock()
_estado = None
_ultima_peticion = None


def publicar(datos, control):
    global _estado
    with _lock:
        _estado = {"datos": datos.copy(), "control": control.copy()}


def consultar(*, registrar_actividad=False):
    global _ultima_peticion
    with _lock:
        if _estado is None:
            return None
        estado = {
            "datos": _estado["datos"].copy(),
            "control": _estado["control"].copy(),
        }
        if registrar_actividad:
            _ultima_peticion = time.monotonic()
        return estado


def hay_usuario_activo():
    with _lock:
        return (
            _ultima_peticion is not None
            and time.monotonic() - _ultima_peticion < TIEMPO_USUARIO_ACTIVO
        )


def invalidar():
    global _estado, _ultima_peticion
    with _lock:
        _estado = None
        _ultima_peticion = None
