"""Pantalla Grove LCD RGB Backlight V5.0 de dos líneas."""

import time

import smbus

from config import BUS_I2C, CARACTERES_LCD, LCD_ADDR, RGB_ADDR


# Abrir el bus solo al inicializar, nunca al importar el módulo.
bus = None
_color_mostrado = None
_lineas_mostradas = None


def comando(valor):
    bus.write_byte_data(LCD_ADDR, 0x80, valor)
    if valor in (0x01, 0x02):
        time.sleep(0.002)
    else:
        time.sleep(0.00005)


def inicializar_lcd():
    global bus, _color_mostrado, _lineas_mostradas
    _color_mostrado = None
    _lineas_mostradas = None
    bus = smbus.SMBus(BUS_I2C)
    time.sleep(0.05)
    comando(0x28)  # Dos líneas y caracteres de 5x8 puntos.
    time.sleep(0.005)
    comando(0x28)
    time.sleep(0.0002)
    comando(0x28)
    comando(0x0C)  # Pantalla encendida, sin cursor.
    comando(0x01)  # Limpiar pantalla.
    comando(0x06)  # Avanzar el cursor al escribir.

    # Registros del controlador SGM31323 de la versión V5.0.
    bus.write_byte_data(RGB_ADDR, 0x00, 0x07)
    time.sleep(0.0002)
    bus.write_byte_data(RGB_ADDR, 0x04, 0x15)
    cambiar_color(0, 255, 255)


def cambiar_color(r, g, b):
    global _color_mostrado
    color = (r, g, b)
    if color == _color_mostrado:
        return

    _color_mostrado = None
    bus.write_byte_data(RGB_ADDR, 0x06, r)
    bus.write_byte_data(RGB_ADDR, 0x07, g)
    bus.write_byte_data(RGB_ADDR, 0x08, b)
    _color_mostrado = color


def escribir_lcd(linea1, linea2):
    global _lineas_mostradas
    # Rellenar con espacios elimina los restos del mensaje anterior.
    lineas = tuple(
        str(linea)[:CARACTERES_LCD].ljust(CARACTERES_LCD)
        for linea in (linea1, linea2)
    )
    if lineas == _lineas_mostradas:
        return

    _lineas_mostradas = None
    for direccion, texto in zip((0x80, 0xC0), lineas):
        comando(direccion)
        for caracter in texto:
            bus.write_byte_data(LCD_ADDR, 0x40, ord(caracter))
            time.sleep(0.00005)
    _lineas_mostradas = lineas


def mostrar_ip(ip):
    cambiar_color(0, 255, 255)
    if ip is None:
        escribir_lcd("GreenSight", "Sin WiFi")
    else:
        escribir_lcd("IP GreenSight:", ip)


def mostrar_estado(datos, estado, pantalla):
    alerta = estado["alerta_luz"]
    # La tercera pantalla muestra la alerta cuando corresponde.
    if pantalla == 2 and alerta == "CRITICA":
        cambiar_color(255, 0, 0)
        escribir_lcd("ALERTA LUZ", "LED ENCENDIDO")
    elif pantalla == 2 and alerta == "BAJA":
        cambiar_color(255, 255, 0)
        escribir_lcd(f"Luz: {datos['luz']}", "LED ENCENDIDO")
    elif pantalla == 0:
        temperatura = datos["temperatura"]
        humedad = datos["humedad_aire"]
        if temperatura is None:
            temperatura = "N/D"
        if humedad is None:
            humedad = "N/D"
        cambiar_color(0, 0, 255)
        escribir_lcd(f"Temp: {temperatura} C", f"Hum Aire: {humedad}%")
    elif pantalla == 1:
        cambiar_color(0, 255, 0)
        escribir_lcd(f"Suelo: {datos['humedad_suelo']}%", f"Luz: {datos['luz']}")
    else:
        cambiar_color(0, 255, 255)
        escribir_lcd("GreenSight", "Sistema activo")
