"""API local para consultar los sensores y las decisiones de GreenSight."""

import asyncio
from contextlib import asynccontextmanager
from threading import Event, Thread
from typing import Any

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import configuracion
import estado_actual
from main import ejecutar_ciclo
from plantas import consultar_perfiles


@asynccontextmanager
async def iniciar_api(app):
    """Inicia el ciclo de control y espera su apagado al cerrar la API."""
    estado_actual.invalidar()
    detener = Event()
    hilo = Thread(target=ejecutar_ciclo, args=(detener,), name="greensight-control")
    hilo.start()
    try:
        yield
    finally:
        detener.set()
        await asyncio.to_thread(hilo.join)


app = FastAPI(lifespan=iniciar_api)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def sin_mediciones():
    return JSONResponse(
        status_code=503,
        content={"error": "No se pudieron leer los sensores"},
    )


@app.get("/")
def inicio():
    if estado_actual.consultar() is None:
        return sin_mediciones()
    return {"sistema": "GreenSight", "estado": "activo"}


@app.get("/sensores")
def obtener_sensores():
    estado = estado_actual.consultar()
    if estado is None:
        return sin_mediciones()
    return estado["datos"]


@app.get("/estado")
def obtener_estado():
    estado = estado_actual.consultar(registrar_actividad=True)
    if estado is None:
        return sin_mediciones()
    return estado


@app.get("/plantas")
def listar_plantas():
    return consultar_perfiles()


@app.get("/configuracion")
def obtener_configuracion():
    return configuracion.consultar()


@app.post("/configuracion")
def actualizar_configuracion(datos: Any = Body(...)):
    try:
        return configuracion.actualizar(datos)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except OSError as error:
        raise HTTPException(status_code=500, detail="No se pudo guardar la configuración.") from error


@app.post("/configuracion/restaurar")
def restaurar_configuracion():
    try:
        return configuracion.restaurar()
    except OSError as error:
        raise HTTPException(status_code=500, detail="No se pudo guardar la configuración restaurada.") from error
