"""Pruebas de perfiles y persistencia sin acceder al hardware."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import configuracion
import control


class ConfiguracionTest(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.archivo = Path(temporal.name) / "configuracion.json"
        archivo = patch.object(configuracion, "_ARCHIVO", self.archivo)
        archivo.start()
        self.addCleanup(archivo.stop)
        vigente = patch.object(configuracion, "_vigente", configuracion._cargar())
        vigente.start()
        self.addCleanup(vigente.stop)
        self.perfiles = configuracion.consultar_perfiles()

    def seleccionar(self, perfil, **cambios):
        parametros = dict(self.perfiles[perfil], **cambios)
        return configuracion.actualizar({"perfil": perfil, "parametros": parametros})

    def test_inicio_con_test_y_limites_originales(self):
        self.assertEqual(configuracion.consultar()["perfil"], "TEST")
        self.assertFalse(self.archivo.exists())
        for luz, alerta in [(100, "CRITICA"), (101, "BAJA"), (300, "BAJA"), (301, None)]:
            estado = control.aplicar_control(
                {"luz": luz, "temperatura": 28, "humedad_suelo": 40}
            )
            self.assertEqual(estado["alerta_luz"], alerta)
            self.assertEqual(estado["led"], luz <= 300)
            self.assertTrue(estado["bomba"])
            self.assertFalse(estado["ventilador"])
            self.assertEqual(estado["restriccion_energia"], "BOMBA_PRIORIDAD")

    def test_cada_perfil_se_aplica_en_el_siguiente_ciclo(self):
        datos = {"luz": 700, "temperatura": 27, "humedad_suelo": 46}
        resultados = {
            "TEST": (False, False, False),
            "Albahaca": (True, False, True),
            "Tomate": (True, True, False),
            "Romero": (True, False, False),
        }
        for perfil, esperado in resultados.items():
            with self.subTest(perfil=perfil):
                self.seleccionar(perfil)
                estado = control.aplicar_control(datos)
                self.assertEqual((estado["led"], estado["bomba"], estado["ventilador"]), esperado)

    def test_personalizar_persistir_y_restaurar(self):
        personalizada = self.seleccionar("Romero", temperatura_maxima=30, humedad_suelo_minima=60)
        self.assertEqual(configuracion._cargar(), personalizada)
        self.assertEqual(json.loads(self.archivo.read_text(encoding="utf-8")), personalizada)
        personalizada["parametros"]["humedad_suelo_minima"] = 0
        medicion = {"luz": 900, "temperatura": 31, "humedad_suelo": 50}
        estado = control.aplicar_control(medicion)
        self.assertEqual(estado["restriccion_energia"], "BOMBA_PRIORIDAD")
        self.assertEqual(configuracion.consultar_perfiles()["Romero"]["humedad_suelo_minima"], 30)
        restaurada = {"perfil": "Romero", "parametros": self.perfiles["Romero"]}
        self.assertEqual(configuracion.restaurar(), restaurada)
        self.assertEqual(configuracion._cargar(), restaurada)
        self.assertTrue(control.aplicar_control(medicion)["ventilador"])

    def test_rechaza_datos_invalidos_sin_guardarlos(self):
        original = self.seleccionar("Albahaca")
        contenido = self.archivo.read_bytes()
        parametros = original["parametros"]
        invalidos = [
            {"perfil": "Otra", "parametros": parametros},
            {"perfil": "TEST"},
            {"perfil": "TEST", "parametros": {"temperatura_maxima": 25}},
        ]
        for campo, valor in [
            ("humedad_suelo_minima", 101),
            ("luminosidad_critica", -1),
            ("luminosidad_baja", 1024),
            ("luminosidad_baja", 100),
            ("temperatura_minima", 25),
            ("temperatura_maxima", "25"),
            ("temperatura_maxima", True),
            ("temperatura_maxima", float("nan")),
        ]:
            invalidos.append(dict(original, parametros=dict(parametros, **{campo: valor})))
        for datos in invalidos:
            with self.subTest(datos=datos), self.assertRaises(ValueError):
                configuracion.actualizar(datos)
        self.assertEqual(configuracion.consultar(), original)
        self.assertEqual(self.archivo.read_bytes(), contenido)

    def test_si_falla_el_reemplazo_conserva_la_configuracion(self):
        original = self.seleccionar("TEST")
        with patch.object(Path, "replace", side_effect=OSError("sin acceso")):
            with self.assertRaises(OSError):
                self.seleccionar("Tomate")
        self.assertEqual(configuracion.consultar(), original)
        self.assertEqual(configuracion._cargar(), original)
        self.assertEqual(list(self.archivo.parent.iterdir()), [self.archivo])
