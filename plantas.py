"""Perfiles predeterminados de GreenSight."""

import config


_PERFILES = {
    "TEST": {
        "temperatura_minima": None,
        "temperatura_maxima": config.TEMPERATURA_MAX,
        "humedad_suelo_minima": config.HUMEDAD_SUELO_MIN,
        "luminosidad_baja": config.LUZ_BAJA,
        "luminosidad_critica": config.LUZ_MUY_BAJA,
    },
    "Albahaca": {
        "temperatura_minima": 20,
        "temperatura_maxima": 25,
        "humedad_suelo_minima": 45,
        "luminosidad_baja": 700,
        "luminosidad_critica": 100,
    },
    "Tomate": {
        "temperatura_minima": 18,
        "temperatura_maxima": 27,
        "humedad_suelo_minima": 55,
        "luminosidad_baja": 800,
        "luminosidad_critica": 100,
    },
    "Romero": {
        "temperatura_minima": 15,
        "temperatura_maxima": 28,
        "humedad_suelo_minima": 30,
        "luminosidad_baja": 750,
        "luminosidad_critica": 100,
    },
}


def consultar_perfiles():
    """Devuelve copias de los parámetros predeterminados."""
    return {perfil: parametros.copy() for perfil, parametros in _PERFILES.items()}
