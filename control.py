"""Decisiones automáticas de GreenSight; no realiza operaciones de hardware."""

import config
import configuracion


def controlar_luz(luz, baja=config.LUZ_BAJA, critica=config.LUZ_MUY_BAJA):
    if luz <= critica:
        return {
            "estado_luz": "MUY BAJA",
            "led": True,
            "alerta_luz": "CRITICA",
        }
    if luz <= baja:
        return {
            "estado_luz": "BAJA",
            "led": True,
            "alerta_luz": "BAJA",
        }
    return {
        "estado_luz": "NORMAL",
        "led": False,
        "alerta_luz": None,
    }


def controlar_temperatura(temperatura, maxima=config.TEMPERATURA_MAX):
    if temperatura is None:
        return {
            "estado_temperatura": "SIN DATO",
            "ventilador": False,
            "alerta_temperatura": "LECTURA INVALIDA",
        }

    if temperatura >= maxima:
        return {
            "estado_temperatura": "ALTA",
            "ventilador": True,
            "alerta_temperatura": "ALTA",
        }

    return {
        "estado_temperatura": "NORMAL",
        "ventilador": False,
        "alerta_temperatura": None,
    }


def controlar_humedad_suelo(humedad_suelo, minima=config.HUMEDAD_SUELO_MIN):
    if humedad_suelo <= minima:
        return {
            "estado_suelo": "SECO",
            "bomba": True,
            "alerta_suelo": "BAJA",
        }

    return {
        "estado_suelo": "NORMAL",
        "bomba": False,
        "alerta_suelo": None,
    }


def aplicar_restriccion_energia(estado):
    estado["restriccion_energia"] = None

    if estado["ventilador"] and estado["bomba"]:
        estado["ventilador"] = False
        estado["restriccion_energia"] = "BOMBA_PRIORIDAD"

    return estado


def aplicar_control(datos):
    parametros = configuracion.consultar()["parametros"]
    estado = {}
    estado.update(controlar_luz(
        datos["luz"], parametros["luminosidad_baja"], parametros["luminosidad_critica"]
    ))
    estado.update(controlar_temperatura(datos["temperatura"], parametros["temperatura_maxima"]))
    estado.update(controlar_humedad_suelo(datos["humedad_suelo"], parametros["humedad_suelo_minima"]))
    return aplicar_restriccion_energia(estado)
