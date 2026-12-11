"""Regresiones de carga y unión de estadísticas. No modifica los datos reales."""
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from analisis import (
    METRICAS_JUEGO, cargar_estadisticas, preparar_pedrismo,
    preparar_rendimiento, seleccionar_partidos, validar_estadisticas,
)


class EstadisticasTests(unittest.TestCase):
    def setUp(self):
        self.calendario = pd.DataFrame([
            {"partido_id": "p1", "temporada": "2026/27", "jornada": 1,
             "fecha": pd.Timestamp("2026-10-01"), "local": "Pedrismo", "visitante": "Rival 1",
             "goles_local": 3, "goles_visitante": 3, "estado": "publicado"},
            {"partido_id": "p2", "temporada": "2026/27", "jornada": 2,
             "fecha": pd.Timestamp("2026-10-08"), "local": "Rival 2", "visitante": "Pedrismo",
             "goles_local": 2, "goles_visitante": 1, "estado": "publicado"},
            {"partido_id": "p3", "temporada": "2026/27", "jornada": 3,
             "fecha": pd.Timestamp("2026-10-15"), "local": "Pedrismo", "visitante": "Rival 3",
             "goles_local": 2, "goles_visitante": 0, "estado": "publicado"},
        ])
        _, jugados, _ = seleccionar_partidos(self.calendario, "2026/27", 2)
        self.rendimiento = preparar_rendimiento(jugados)
        self.estadisticas = pd.DataFrame([
            self.registro("p1", 1, "Rival 1"), self.registro("p2", 2, "Rival 2"),
        ])

    def registro(self, partido_id, jornada, rival):
        return {"partido_id": partido_id, "jornada": jornada, "rival": rival,
                "tiros_favor": 10, "tiros_contra": 12,
                "tiros_puerta_favor": 6, "tiros_puerta_contra": 7,
                "tiros_area_favor": 8, "tiros_area_contra": 9,
                "corners_favor": 2, "corners_contra": 3}

    def preparar(self, estadisticas):
        return preparar_pedrismo(self.rendimiento, estadisticas, "Pedrismo", self.calendario)

    def test_identificadores_intercambiados_no_cruzan_recuentos(self):
        datos = self.estadisticas.copy()
        datos["partido_id"] = ["p2", "p1"]
        with self.assertRaisesRegex(ValueError, "jornada o el rival"):
            self.preparar(datos)

    def test_identificador_desconocido_no_se_descarta_en_silencio(self):
        datos = self.estadisticas.copy()
        datos.loc[0, "partido_id"] = "p-incorrecto"
        with self.assertRaisesRegex(ValueError, "sin partido.*p-incorrecto"):
            self.preparar(datos)

    def test_jornada_y_rival_deben_corresponder_al_identificador(self):
        for campo, valor in [("jornada", 999), ("rival", "Otro rival"), ("jornada", pd.NA), ("rival", pd.NA)]:
            with self.subTest(campo=campo, valor=valor):
                datos = self.estadisticas.astype(object)
                datos.loc[0, campo] = valor
                with self.assertRaisesRegex(ValueError, "jornada o el rival"):
                    self.preparar(datos)

    def test_no_acepta_estadisticas_de_otro_equipo(self):
        ajeno = self.calendario.iloc[[0]].assign(partido_id="otro", local="Equipo A", visitante="Equipo B")
        self.calendario = pd.concat([self.calendario, ajeno], ignore_index=True)
        datos = pd.concat([self.estadisticas, pd.DataFrame([self.registro("otro", 1, "Equipo B")])], ignore_index=True)
        with self.assertRaisesRegex(ValueError, "sin partido"):
            self.preparar(datos)

    def test_no_acepta_identificadores_vacios_o_duplicados(self):
        for valor in ["", "  ", pd.NA, "p2"]:
            with self.subTest(valor=valor):
                datos = self.estadisticas.astype(object)
                datos.loc[0, "partido_id"] = valor
                with self.assertRaises(ValueError):
                    self.preparar(datos)

    def test_permite_estadisticas_validas_fuera_del_corte(self):
        datos = pd.concat([self.estadisticas, pd.DataFrame([self.registro("p3", 3, "Rival 3")])], ignore_index=True)
        self.assertEqual(len(validar_estadisticas(datos, self.calendario, "Pedrismo")), 3)
        resultado = self.preparar(datos)
        self.assertEqual(set(resultado["partido_id"]), {"p1", "p2"})

    def test_permite_partidos_sin_estadisticas_sin_inventar_ceros(self):
        resultado = self.preparar(self.estadisticas.iloc[[0]])
        self.assertEqual(len(resultado), 2)
        self.assertTrue(resultado.loc[resultado["partido_id"].eq("p2"), METRICAS_JUEGO].isna().all().all())
        self.assertEqual(resultado["puntos"].sum(), 1)

    def test_rechaza_negativos_en_todos_los_recuentos(self):
        for campo in METRICAS_JUEGO:
            with self.subTest(campo=campo):
                datos = self.estadisticas.copy()
                datos.loc[0, campo] = -1
                with self.assertRaisesRegex(ValueError, campo + " no puede ser negativo"):
                    self.preparar(datos)

    def test_rechaza_fracciones_y_texto_en_los_recuentos(self):
        for valor in [1.5, "muchos"]:
            with self.subTest(valor=valor):
                datos = self.estadisticas.astype(object)
                datos.loc[0, "corners_favor"] = valor
                with self.assertRaisesRegex(ValueError, "corners_favor debe contener enteros"):
                    self.preparar(datos)

    def test_rechaza_desgloses_superiores_al_total(self):
        for campo in ["tiros_puerta_favor", "tiros_area_favor", "tiros_puerta_contra", "tiros_area_contra"]:
            with self.subTest(campo=campo):
                datos = self.estadisticas.copy()
                datos.loc[0, campo] = 100
                with self.assertRaisesRegex(ValueError, "no puede superar"):
                    self.preparar(datos)

    def test_cero_tiros_y_datos_ausentes_no_generan_porcentajes_falsos(self):
        datos = self.estadisticas.astype(object)
        datos.loc[0, ["tiros_favor", "tiros_puerta_favor", "tiros_area_favor"]] = 0
        datos.loc[1, "corners_contra"] = pd.NA
        resultado = self.preparar(datos)
        self.assertTrue(pd.isna(resultado.loc[resultado["partido_id"].eq("p1"), "precision_favor"].iloc[0]))
        self.assertTrue(pd.isna(resultado.loc[resultado["partido_id"].eq("p2"), "corners_contra"].iloc[0]))

    def test_la_lectura_del_csv_tambien_rechaza_negativos(self):
        datos = self.estadisticas.copy()
        datos.loc[0, "corners_contra"] = -1
        with tempfile.TemporaryDirectory() as carpeta:
            datos.to_csv(Path(carpeta) / "estadisticas_pedrismo.csv", index=False)
            with self.assertRaisesRegex(ValueError, "corners_contra no puede ser negativo"):
                cargar_estadisticas(carpeta)


if __name__ == "__main__":
    unittest.main()
