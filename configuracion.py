"""Configuración de cultivo compartida por la API y el ciclo de control."""

import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

from plantas import consultar_perfiles


_ARCHIVO = Path(__file__).with_name("configuracion.json")
_lock = Lock()


def _validar(datos):
    if not isinstance(datos, dict) or datos.keys() != {"perfil", "parametros"}:
        raise ValueError("La configuración debe contener perfil y parametros.")

    perfil = datos["perfil"]
    perfiles = consultar_perfiles()
    if not isinstance(perfil, str) or perfil not in perfiles:
        raise ValueError("El perfil debe ser TEST, Albahaca, Tomate o Romero.")

    parametros = datos["parametros"]
    campos = perfiles[perfil].keys()
    if not isinstance(parametros, dict) or parametros.keys() != campos:
        raise ValueError("Envía exactamente estos parámetros: " + ", ".join(campos))

    for campo, valor in parametros.items():
        if campo == "temperatura_minima" and valor is None:
            continue
        if type(valor) not in (int, float) or (isinstance(valor, float) and not math.isfinite(valor)):
            raise ValueError(f"{campo} debe ser un número finito.")

    if not 0 <= parametros["humedad_suelo_minima"] <= 100:
        raise ValueError("humedad_suelo_minima debe estar entre 0 y 100.")
    if not 0 <= parametros["luminosidad_critica"] < parametros["luminosidad_baja"] <= 1023:
        raise ValueError("La luminosidad debe estar entre 0 y 1023 y la crítica debe ser inferior a la baja.")
    minima = parametros["temperatura_minima"]
    if minima is not None and minima >= parametros["temperatura_maxima"]:
        raise ValueError("temperatura_minima debe ser inferior a temperatura_maxima.")


def _cargar():
    try:
        with _ARCHIVO.open(encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except FileNotFoundError:
        return _predeterminada("TEST")
    _validar(datos)
    return datos


def _predeterminada(perfil):
    return {"perfil": perfil, "parametros": consultar_perfiles()[perfil]}


def _copiar(datos):
    return {"perfil": datos["perfil"], "parametros": datos["parametros"].copy()}


def _guardar(datos):
    temporal = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=_ARCHIVO.parent, delete=False
        ) as archivo:
            temporal = Path(archivo.name)
            json.dump(datos, archivo, indent=2, allow_nan=False)
            archivo.write("\n")
            archivo.flush()
            os.fsync(archivo.fileno())
        temporal.replace(_ARCHIVO)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def consultar():
    with _lock:
        return _copiar(_vigente)


def actualizar(datos):
    global _vigente
    _validar(datos)
    nueva = _copiar(datos)
    with _lock:
        _guardar(nueva)
        _vigente = nueva
        return _copiar(_vigente)


def restaurar():
    global _vigente
    with _lock:
        nueva = _predeterminada(_vigente["perfil"])
        _guardar(nueva)
        _vigente = nueva
        return _copiar(_vigente)


_vigente = _cargar()
