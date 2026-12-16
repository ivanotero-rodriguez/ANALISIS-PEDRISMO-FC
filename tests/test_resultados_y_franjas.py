"""Resultados del equipo y cobertura temporal: escenarios con datos sintéticos."""
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from importacion import aplicar_resultados_equipo
from analisis import preparar_rendimiento, seleccionar_partidos, resumir_goles_por_franja


class ResultadosYFranjasTests(unittest.TestCase):
    def setUp(self):
        self.calendario = pd.DataFrame([
            {"partido_id": "p1", "temporada": "2026/27", "jornada": 1,
             "fecha": pd.Timestamp("2026-10-01"), "local": "Pedrismo", "visitante": "Rival A",
             "goles_local": 3, "goles_visitante": 3, "estado": "publicado", "estado_municipal": "F"},
            {"partido_id": "p2", "temporada": "2026/27", "jornada": 2,
             "fecha": pd.Timestamp("2026-10-08"), "local": "Pedrismo", "visitante": "Rival B",
             "goles_local": pd.NA, "goles_visitante": pd.NA, "estado": "pendiente", "estado_municipal": "R"},
        ])
        self.registro = pd.DataFrame([{"partido_id": "p2", "goles_local": 4, "goles_visitante": 2}])
        self.goles = pd.DataFrame([
            {"partido_id": "p2", "numero_gol": 1, "lado": "contra", "franja": 2, "zona_tiro": "fuera", "origen": "video"},
            {"partido_id": "p2", "numero_gol": 2, "lado": "contra", "franja": 3, "zona_tiro": "fuera", "origen": "video"},
        ])

    def aplicar(self, calendario=None, registro=None):
        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "resultados_equipo.csv"
            (self.registro if registro is None else registro).to_csv(archivo, index=False)
            return aplicar_resultados_equipo(self.calendario if calendario is None else calendario, "Pedrismo", archivo)

    def rendimiento(self):
        calendario = self.aplicar()
        _, jugados, _ = seleccionar_partidos(calendario, "2026/27", 2)
        rendimiento = preparar_rendimiento(jugados)
        return calendario, rendimiento.loc[rendimiento["equipo"].eq("Pedrismo")]

    def test_completa_el_pendiente_sin_cambiar_el_original(self):
        antes = self.calendario.copy(deep=True)
        resultado = self.aplicar()
        pd.testing.assert_frame_equal(self.calendario, antes)
        fila = resultado.loc[resultado["partido_id"].eq("p2")].iloc[0]
        self.assertEqual((fila.goles_local, fila.goles_visitante), (4, 2))
        self.assertEqual(fila.estado, "confirmado_equipo")
        self.assertEqual(fila.estado_municipal, "R")
        self.assertEqual(fila.origen_resultado, "equipo")

    def test_cuando_se_publica_el_mismo_marcador_se_usa_una_sola_vez(self):
        calendario = self.calendario.copy()
        calendario.loc[1, ["estado", "estado_municipal", "goles_local", "goles_visitante"]] = ["publicado", "F", 4, 2]
        resultado = self.aplicar(calendario=calendario)
        _, jugados, _ = seleccionar_partidos(resultado, "2026/27", 2)
        self.assertEqual(len(jugados), 2)
        self.assertTrue(resultado["origen_resultado"].eq("municipal").all())

    def test_no_sobrescribe_un_resultado_oficial_distinto(self):
        calendario = self.calendario.copy()
        calendario.loc[1, ["estado", "estado_municipal", "goles_local", "goles_visitante"]] = ["publicado", "F", 2, 4]
        with self.assertRaisesRegex(ValueError, "difiere"):
            self.aplicar(calendario=calendario)

    def test_rechaza_ids_y_marcadores_invalidos(self):
        for campo, valor in [("partido_id", "inexistente"), ("goles_local", -1), ("goles_visitante", 1.5)]:
            with self.subTest(campo=campo, valor=valor):
                registro = self.registro.astype(object)
                registro.loc[0, campo] = valor
                with self.assertRaises(ValueError):
                    self.aplicar(registro=registro)

    def test_no_atribuye_ceros_a_partidos_sin_registro(self):
        calendario, pedrismo = self.rendimiento()
        resumen, cobertura = resumir_goles_por_franja(self.goles, pedrismo, calendario)
        self.assertEqual(resumen["goles_contra"].tolist(), [0, 1, 1, 0])
        self.assertTrue(resumen["partidos_con_registro"].eq(1).all())
        self.assertEqual(cobertura["registro_completo"].tolist(), [False, True])
        self.assertTrue(resumen["minutos_nominales_por_franja"].eq(12.5).all())

    def test_un_registro_parcial_no_se_presenta_como_completo(self):
        calendario, pedrismo = self.rendimiento()
        resumen, cobertura = resumir_goles_por_franja(self.goles.iloc[[0]], pedrismo, calendario)
        self.assertFalse(cobertura["registro_completo"].any())
        self.assertTrue(resumen["goles_contra"].isna().all())

    def test_gol_sin_franja_conserva_la_cobertura_incompleta(self):
        calendario, pedrismo = self.rendimiento()
        goles = self.goles.copy()
        goles.loc[0, "franja"] = pd.NA
        resumen, cobertura = resumir_goles_por_franja(goles, pedrismo, calendario)
        self.assertTrue(resumen["goles_contra"].isna().all())
        self.assertEqual(cobertura.loc[cobertura.partido_id.eq("p2"), "goles_con_franja"].item(), 1)

    def test_rechaza_franjas_duplicados_y_goles_incompatibles(self):
        calendario, pedrismo = self.rendimiento()
        casos = []
        for campo, valor in [("franja", 5), ("franja", 1.5), ("numero_gol", 3), ("numero_gol", 0), ("lado", "otro"), ("partido_id", "no-existe")]:
            datos = self.goles.astype(object)
            datos.loc[0, campo] = valor
            casos.append(datos)
        casos.append(pd.concat([self.goles, self.goles.iloc[[0]]], ignore_index=True))
        for i, datos in enumerate(casos):
            with self.subTest(caso=i):
                with self.assertRaises(ValueError):
                    resumir_goles_por_franja(datos, pedrismo, calendario)

    def test_un_partido_sin_goles_recibidos_puede_tener_ceros_reales(self):
        calendario, pedrismo = self.rendimiento()
        pedrismo = pedrismo.copy()
        pedrismo.loc[pedrismo.partido_id.eq("p1"), "goles_contra"] = 0
        resumen, cobertura = resumir_goles_por_franja(self.goles, pedrismo, calendario)
        self.assertTrue(cobertura["registro_completo"].all())
        self.assertTrue(resumen["partidos_con_registro"].eq(2).all())
        self.assertEqual(resumen["goles_contra"].tolist(), [0, 1, 1, 0])


if __name__ == "__main__":
    unittest.main()
