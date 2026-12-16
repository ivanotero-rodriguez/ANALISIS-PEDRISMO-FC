"""Comprueba etiquetas y observaciones visibles sin guardar figuras."""
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PathCollection
import pandas as pd

import graficos


class GraficosTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_arranques_indica_el_numero_real_de_partidos(self):
        comparacion = pd.DataFrame({
            "partidos_jugados": [6, 6], "puntos": [12, 9], "goles_favor": [18, 15], "goles_contra": [8, 11],
            "puntos_por_partido": [2, 1.5], "goles_favor_por_partido": [3, 2.5], "goles_contra_por_partido": [8 / 6, 11 / 6],
        }, index=["Anterior", "Actual"])
        fig = graficos.comparacion_arranques(comparacion)
        self.assertEqual(fig._suptitle.get_text(), "Los primeros 6 partidos del Pedrismo")
        comparacion.loc["Actual", "partidos_jugados"] = 5
        with self.assertRaisesRegex(ValueError, "mismo número"):
            graficos.comparacion_arranques(comparacion)

    def test_trayectoria_identifica_el_sombreado_seleccionado(self):
        datos = pd.DataFrame({"numero_partido": range(1, 7), "puntos_acumulados": [1, 4, 4, 7, 10, 12],
                              "ppg_acumulados": [1, 2, 4 / 3, 7 / 4, 2, 2]})
        fig = graficos.trayectoria_temporadas({"Anterior": datos, "Actual": datos}, numero_comparable=6)
        self.assertTrue(any("primeros 6 partidos" in text.get_text() for text in fig.texts))

    def test_todos_los_resultados_repetidos_siguen_visibles(self):
        datos = pd.DataFrame({"condicion": ["Visitante"] * 3, "diferencia_goles": [2] * 3,
                              "jornada": [3, 7, 9], "rival": ["Rival A", "Rival B", "Rival C"]})
        fig = graficos.local_visitante(datos)
        ax = fig.axes[0]
        puntos = [tuple(xy) for collection in ax.collections if isinstance(collection, PathCollection) for xy in collection.get_offsets()]
        self.assertEqual(len(set(puntos)), 3)
        self.assertEqual({y for x, y in puntos}, {2})
        self.assertEqual({text.get_text() for text in ax.texts}, {"J3  Rival A", "J7  Rival B", "J9  Rival C"})
        fig.canvas.draw()
        cajas = [text.get_bbox_patch().get_window_extent(fig.canvas.get_renderer()) for text in ax.texts]
        self.assertFalse(any(a.overlaps(b) for i, a in enumerate(cajas) for b in cajas[i + 1:]))

    def test_procedencia_defensiva_no_atribuye_todo_a_video_si_es_mixta(self):
        datos = pd.DataFrame({"jornada": [1], "rival": ["Rival A"], "tiros_contra": [10],
                              "tiros_area_contra": [6], "tiros_fuera_area_contra": [4], "porcentaje_area_contra": [60],
                              "origen_tiros_contra": ["video"], "origen_tiros_area_contra": ["recuerdo"]})
        fig = graficos.localizacion_tiros_recibidos(datos)
        pie = " ".join(text.get_text() for text in fig.texts)
        self.assertIn("recuerdo aproximado", pie)
        self.assertNotIn("Registros de vídeo aportados", pie)


    def test_leyenda_de_tiros_no_tapa_la_etiqueta_del_partido(self):
        datos = pd.DataFrame({"jornada": [7], "rival": ["Yayo"],
                              "tiros_favor": [16], "tiros_puerta_favor": [10],
                              "tiros_contra": [8], "tiros_puerta_contra": [4],
                              "origen_tiros_favor": ["video"], "origen_tiros_puerta_favor": ["video"],
                              "origen_tiros_contra": ["video"], "origen_tiros_puerta_contra": ["video"]})
        fig = graficos.perfil_tiro(datos)
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        for ax in fig.axes:
            leyenda = ax.get_legend().get_window_extent(renderer)
            self.assertFalse(any(leyenda.overlaps(text.get_window_extent(renderer)) for text in ax.texts))
        self.assertIn("62.5%", fig.axes[0].texts[0].get_text())


if __name__ == "__main__":
    unittest.main()
