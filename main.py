"""Ciclo de control y coordinación de GreenSight."""

import traceback

import actuadores
import config
import control
import estado_actual
import lcd
import red
import sensores


def texto_estado(encendido):
    return "ENCENDIDO" if encendido else "APAGADO"


def mostrar_terminal(datos, estado):
    temperatura = datos["temperatura"]
    humedad = datos["humedad_aire"]

    if temperatura is None:
        temperatura = "N/D"
    if humedad is None:
        humedad = "N/D"

    print("------- GreenSight -------")
    print(f"Temperatura: {temperatura} C")
    print(f"Humedad ambiente: {humedad} %")
    print(f"Valor suelo RAW: {datos['valor_suelo']}")
    print(f"Humedad suelo: {datos['humedad_suelo']} %")
    print(f"Nivel de luz: {datos['luz']}")
    print(f"Estado luz: {estado['estado_luz']}")
    print(f"Estado temperatura: {estado['estado_temperatura']}")
    print(f"Estado suelo: {estado['estado_suelo']}")
    print(f"LED: {texto_estado(estado['led'])}")
    print(f"Ventilador: {texto_estado(estado['ventilador'])}")
    print(f"Bomba: {texto_estado(estado['bomba'])}")
    if estado.get("restriccion_energia") is not None:
        print("Restricción energía: bomba con prioridad")
    print("--------------------------")


def detener_sistema(error=None):
    """Intenta cada acción de cierre aunque otro dispositivo falle."""
    try:
        actuadores.apagar_todo()
    except Exception as fallo:
        print(f"No se pudieron apagar los actuadores: {fallo}")

    try:
        if lcd.bus is not None:
            if error is None:
                lcd.cambiar_color(0, 0, 0)
                lcd.escribir_lcd("Sistema detenido", "")
            else:
                lcd.cambiar_color(255, 0, 0)
                lcd.escribir_lcd("ERROR", "Revisar sistema")
    except Exception as fallo:
        print(f"No se pudo actualizar la LCD: {fallo}")
    finally:
        if lcd.bus is not None:
            try:
                lcd.bus.close()
            except Exception as fallo:
                print(f"No se pudo cerrar el bus I2C: {fallo}")
            lcd.bus = None


def ejecutar_ciclo(detener):
    error = None
    try:
        actuadores.inicializar_actuadores()
        sensores.inicializar_sensores()
        lcd.inicializar_lcd()
        pantalla = 0

        while not detener.is_set():
            print("[Diagnóstico] Leyendo sensores", flush=True)
            datos = sensores.leer_sensores()
            print("[Diagnóstico] Calculando decisiones de control", flush=True)
            estado = control.aplicar_control(datos)
            print("[Diagnóstico] Actualizando actuadores", flush=True)
            actuadores.aplicar_estado(estado)
            ip = red.obtener_ip()
            if ip is None or not estado_actual.hay_usuario_activo():
                lcd.mostrar_ip(ip)
                pantalla = 0
            else:
                lcd.mostrar_estado(datos, estado, pantalla)
                pantalla = (pantalla + 1) % 3
            mostrar_terminal(datos, estado)
            estado_actual.publicar(datos, estado)
            detener.wait(config.TIEMPO_ACTUALIZACION)

    except Exception as fallo:
        error = fallo
        traceback.print_exc()
    finally:
        estado_actual.invalidar()
        detener_sistema(error)
        if error is not None:
            print(f"Error en GreenSight: {error}")
