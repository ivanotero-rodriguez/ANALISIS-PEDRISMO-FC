"""Preparación de datos y métricas del Pedrismo y su grupo."""

from pathlib import Path

import numpy as np
import pandas as pd


def cargar_estadisticas(carpeta="datos"):
    """Lee los registros propios conservando identificadores y datos ausentes."""
    estadisticas = pd.read_csv(
        Path(carpeta) / "estadisticas_pedrismo.csv", dtype={"partido_id": "string"},
    )
    metricas_juego = [
        "tiros_favor", "tiros_contra", "tiros_puerta_favor", "tiros_puerta_contra",
        "tiros_area_favor", "tiros_area_contra", "corners_favor", "corners_contra",
    ]
    for columna in metricas_juego:
        estadisticas[columna] = pd.to_numeric(estadisticas[columna], errors="raise").astype("Int64")

    assert estadisticas["partido_id"].is_unique, "Hay estadísticas duplicadas."
    return estadisticas


def seleccionar_partidos(partidos, temporada, ultima_jornada):
    """Selecciona el periodo: publicado indica F; no_presentado queda fuera del juego."""
    corte = partidos.loc[
        partidos["temporada"].eq(temporada)
        & partidos["jornada"].le(ultima_jornada)
    ].copy()

    assert corte["partido_id"].is_unique, "Hay partidos duplicados."

    jugados = corte.loc[corte["estado"].eq("publicado")].copy()
    descansos = corte.loc[corte["estado"].eq("descanso")].copy()

    assert jugados[["goles_local", "goles_visitante"]].notna().all().all()
    assert jugados[["goles_local", "goles_visitante"]].ge(0).all().all()
    return corte, jugados, descansos


def preparar_rendimiento(jugados):
    """Crea una fila por equipo y partido y calcula el resultado y los puntos."""
    locales = jugados[[
        "partido_id", "jornada", "fecha", "local", "visitante", "goles_local", "goles_visitante",
    ]].rename(columns={
        "local": "equipo",
        "visitante": "rival",
        "goles_local": "goles_favor",
        "goles_visitante": "goles_contra",
    })
    locales["condicion"] = "Local"

    visitantes = jugados[[
        "partido_id", "jornada", "fecha", "visitante", "local", "goles_visitante", "goles_local",
    ]].rename(columns={
        "visitante": "equipo",
        "local": "rival",
        "goles_visitante": "goles_favor",
        "goles_local": "goles_contra",
    })
    visitantes["condicion"] = "Visitante"

    rendimiento = pd.concat([locales, visitantes], ignore_index=True)
    rendimiento = rendimiento.sort_values(["jornada", "equipo"]).reset_index(drop=True)

    rendimiento["diferencia_goles"] = rendimiento["goles_favor"] - rendimiento["goles_contra"]
    rendimiento["victoria"] = rendimiento["diferencia_goles"].gt(0).astype(int)
    rendimiento["empate"] = rendimiento["diferencia_goles"].eq(0).astype(int)
    rendimiento["derrota"] = rendimiento["diferencia_goles"].lt(0).astype(int)
    rendimiento["puntos"] = 3 * rendimiento["victoria"] + rendimiento["empate"]

    assert rendimiento.groupby("partido_id").size().eq(2).all()
    assert rendimiento["goles_favor"].sum() == rendimiento["goles_contra"].sum()
    return rendimiento


def resumir_equipos(rendimiento):
    """Agrupa los resultados de cada equipo y calcula sus medias por partido."""
    resumen = rendimiento.groupby("equipo").agg(
        partidos_jugados=("partido_id", "count"),
        victorias=("victoria", "sum"),
        empates=("empate", "sum"),
        derrotas=("derrota", "sum"),
        goles_favor=("goles_favor", "sum"),
        goles_contra=("goles_contra", "sum"),
        puntos=("puntos", "sum"),
    )

    resumen["diferencia_goles"] = resumen["goles_favor"] - resumen["goles_contra"]
    resumen["goles_favor_por_partido"] = resumen["goles_favor"] / resumen["partidos_jugados"]
    resumen["goles_contra_por_partido"] = resumen["goles_contra"] / resumen["partidos_jugados"]
    resumen["puntos_por_partido"] = resumen["puntos"] / resumen["partidos_jugados"]
    resumen = resumen.sort_values(
        ["puntos", "diferencia_goles", "goles_favor"], ascending=False,
    )
    return resumen


def preparar_pedrismo(rendimiento, estadisticas, equipo):
    """Une los marcadores del equipo con sus tiros y córners y calcula la precisión."""
    pedrismo = rendimiento.loc[rendimiento["equipo"].eq(equipo)].copy()
    detalle_juego = estadisticas.drop(columns=["jornada", "rival"])
    pedrismo = pedrismo.merge(
        detalle_juego, on="partido_id", how="left", validate="one_to_one",
    ).sort_values("jornada")

    for lado in ["favor", "contra"]:
        total = pedrismo[f"tiros_{lado}"]
        a_puerta = pedrismo[f"tiros_puerta_{lado}"]
        en_area = pedrismo[f"tiros_area_{lado}"]
        assert (a_puerta <= total).fillna(True).all()
        assert (en_area <= total).fillna(True).all()
        pedrismo[f"tiros_fuera_{lado}"] = total - en_area
        pedrismo[f"precision_{lado}"] = 100 * a_puerta / total.replace(0, np.nan)
    return pedrismo


def comparar_con_grupo(rendimiento, pedrismo, equipo):
    """Compara el Pedrismo con la media del resto, ponderada por partidos."""
    resto = rendimiento.loc[~rendimiento["equipo"].eq(equipo)]
    comparacion = pd.DataFrame({
        "Goles a favor / partido": [pedrismo["goles_favor"].mean(), resto["goles_favor"].mean()],
        "Goles en contra / partido": [pedrismo["goles_contra"].mean(), resto["goles_contra"].mean()],
        "Puntos / partido": [pedrismo["puntos"].mean(), resto["puntos"].mean()],
    }, index=["Pedrismo", "Resto del grupo"])
    return comparacion


def calcular_evolucion(rendimiento, ultima_jornada):
    """Acumula puntos por jornada y mantiene el acumulado durante los descansos."""
    puntos_jornada = rendimiento.pivot_table(
        index="jornada", columns="equipo", values="puntos", aggfunc="sum",
    )
    puntos_jornada = puntos_jornada.reindex(range(1, ultima_jornada + 1)).fillna(0)
    evolucion = puntos_jornada.cumsum()
    evolucion.loc[0] = 0
    evolucion = evolucion.sort_index()
    return evolucion


def resumir_local_visitante(pedrismo):
    """Calcula partidos y medias del Pedrismo como local y visitante."""
    por_condicion = pedrismo.groupby("condicion").agg(
        partidos=("partido_id", "count"),
        goles_favor=("goles_favor", "mean"),
        goles_contra=("goles_contra", "mean"),
        puntos=("puntos", "mean"),
    ).reindex(["Local", "Visitante"]).dropna(subset=["partidos"])
    return por_condicion


def calcular_trayectoria(rendimiento):
    """PPG acumulados a igual número de partidos, ordenados por la fecha del dataset."""
    trayectoria = rendimiento.sort_values(
        ["equipo", "fecha", "jornada", "partido_id"],
    ).copy()
    trayectoria["numero_partido"] = trayectoria.groupby("equipo").cumcount() + 1
    trayectoria["puntos_acumulados"] = trayectoria.groupby("equipo")["puntos"].cumsum()
    trayectoria["ppg_acumulados"] = (
        trayectoria["puntos_acumulados"] / trayectoria["numero_partido"]
    )
    return trayectoria


def seleccionar_arranque(rendimiento, equipo, numero_partidos=5):
    """Selecciona N partidos jugados, sin contar descansos ni sumar otras temporadas.

    Recibe el rendimiento de una sola temporada. Las fechas son las de la jornada
    publicadas por la fuente; un aplazamiento requiere corregir su fecha efectiva.
    """
    if numero_partidos < 1:
        raise ValueError("El número de partidos debe ser positivo.")
    propios = rendimiento.loc[rendimiento["equipo"].eq(equipo)].sort_values(
        ["fecha", "jornada", "partido_id"],
    ).copy()
    if len(propios) < numero_partidos:
        raise ValueError(f"{equipo} tiene menos de {numero_partidos} partidos publicados.")
    arranque = propios.head(numero_partidos).copy()
    arranque["numero_partido"] = range(1, numero_partidos + 1)
    return arranque


def resumir_periodo(partidos_equipo):
    """Balance de un conjunto explícito de partidos de un único equipo."""
    if partidos_equipo.empty or partidos_equipo["equipo"].nunique() != 1:
        raise ValueError("El periodo debe contener partidos de un único equipo.")
    return resumir_equipos(partidos_equipo).iloc[0].copy()


def contextualizar_rivales(arranque, clasificacion):
    """Añade posición y PPG del rival según una tabla publicada de referencia.

    El alcance de la tabla (final histórico o corte provisional) debe conservarse
    en la presentación. Estos valores incluyen los enfrentamientos con Pedrismo.
    """
    referencia = clasificacion[["equipo", "posicion", "puntos", "partidos_jugados"]].copy()
    referencia["ppg_rival"] = referencia["puntos"] / referencia["partidos_jugados"].replace(0, np.nan)
    referencia = referencia.rename(columns={
        "equipo": "rival", "posicion": "posicion_rival",
        "puntos": "puntos_rival", "partidos_jugados": "pj_rival",
    })
    return arranque.merge(referencia, on="rival", how="left", validate="many_to_one")


def comparar_en_contexto(rendimiento, arranque, equipo):
    """Tasas propias y del resto hasta la fecha del último partido del arranque.

    El resto pondera por apariciones equipo-partido y excluye al Pedrismo.
    Incluye los resultados de sus rivales contra él. No ajusta por calendario.
    """
    fecha_corte = arranque["fecha"].max()
    periodo = rendimiento.loc[rendimiento["fecha"].le(fecha_corte)]
    resto = periodo.loc[~periodo["equipo"].eq(equipo)]
    if resto.empty:
        raise ValueError("No hay partidos del resto del grupo en el periodo.")
    comparacion = comparar_con_grupo(periodo, arranque, equipo)
    comparacion.insert(0, "apariciones_equipo_partido", [len(arranque), len(resto)])
    comparacion.insert(0, "fecha_corte", fecha_corte.date().isoformat())
    return comparacion


def preparar_defensa(pedrismo):
    """Localización y precisión de los tiros recibidos por encuentro.

    La procedencia se conserva en las columnas de cada recuento. Los porcentajes
    con denominador cero o sin datos quedan ausentes, nunca como un cero real.
    """
    defensa = pedrismo[[
        "partido_id", "jornada", "rival", "goles_contra", "tiros_contra",
        "tiros_puerta_contra", "tiros_area_contra", "corners_contra",
        "origen_tiros_contra", "origen_tiros_puerta_contra",
        "origen_tiros_area_contra", "origen_corners_contra",
    ]].sort_values("jornada").copy()
    defensa["tiros_fuera_area_contra"] = defensa["tiros_contra"] - defensa["tiros_area_contra"]
    denominador = defensa["tiros_contra"].replace(0, np.nan)
    defensa["porcentaje_area_contra"] = 100 * defensa["tiros_area_contra"] / denominador
    defensa["porcentaje_puerta_contra"] = 100 * defensa["tiros_puerta_contra"] / denominador
    return defensa
