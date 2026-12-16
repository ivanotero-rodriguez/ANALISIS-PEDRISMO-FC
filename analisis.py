"""Preparación de datos y métricas del Pedrismo y su grupo."""

from pathlib import Path

import numpy as np
import pandas as pd


METRICAS_JUEGO = [
    "tiros_favor", "tiros_contra", "tiros_puerta_favor", "tiros_puerta_contra",
    "tiros_area_favor", "tiros_area_contra", "corners_favor", "corners_contra",
]


def _validar_recuentos(estadisticas):
    """Admite datos ausentes, pero no recuentos imposibles ni IDs vacíos."""
    datos = estadisticas.copy()
    datos["partido_id"] = datos["partido_id"].astype("string").str.strip()
    if datos["partido_id"].isna().any() or datos["partido_id"].eq("").any():
        raise ValueError("Cada registro de estadísticas debe tener partido_id.")
    if not datos["partido_id"].is_unique:
        raise ValueError("Hay estadísticas duplicadas para el mismo partido_id.")

    for columna in METRICAS_JUEGO:
        try:
            datos[columna] = pd.to_numeric(datos[columna], errors="raise").astype("Int64")
        except (ValueError, TypeError) as error:
            raise ValueError(f"{columna} debe contener enteros o datos ausentes.") from error
        negativos = datos[columna].lt(0).fillna(False)
        if negativos.any():
            ids = ", ".join(datos.loc[negativos, "partido_id"])
            raise ValueError(f"{columna} no puede ser negativo. Partidos: {ids}.")

    for lado in ["favor", "contra"]:
        total = f"tiros_{lado}"
        for detalle in [f"tiros_puerta_{lado}", f"tiros_area_{lado}"]:
            excesos = datos[detalle].gt(datos[total]).fillna(False)
            if excesos.any():
                ids = ", ".join(datos.loc[excesos, "partido_id"])
                raise ValueError(f"{detalle} no puede superar {total}. Partidos: {ids}.")
    return datos


def cargar_estadisticas(carpeta="datos"):
    """Lee y valida los recuentos sin convertir las ausencias en ceros."""
    estadisticas = pd.read_csv(
        Path(carpeta) / "estadisticas_pedrismo.csv", dtype={"partido_id": "string"},
    )
    return _validar_recuentos(estadisticas)


def validar_estadisticas(estadisticas, calendario, equipo):
    """Contrasta ID, jornada y rival con el calendario completo del equipo.

    Permite partidos sin estadísticas y registros válidos fuera del corte.
    No se debe pasar únicamente el calendario filtrado por última jornada.
    """
    datos = _validar_recuentos(estadisticas)
    propios = calendario.loc[
        (calendario["local"].eq(equipo) | calendario["visitante"].eq(equipo))
        & calendario["estado"].ne("descanso")
    ].copy()
    if not propios["partido_id"].is_unique:
        raise ValueError("El calendario contiene partido_id duplicados.")
    propios["rival_calendario"] = propios["visitante"].where(
        propios["local"].eq(equipo), propios["local"],
    )
    referencia = propios[["partido_id", "jornada", "rival_calendario"]].rename(
        columns={"jornada": "jornada_calendario"},
    )
    comprobacion = datos.merge(referencia, on="partido_id", how="left", validate="one_to_one", indicator=True)
    desconocidos = comprobacion["_merge"].eq("left_only")
    if desconocidos.any():
        ids = ", ".join(comprobacion.loc[desconocidos, "partido_id"])
        raise ValueError(f"Estadísticas sin partido en el calendario de {equipo}: {ids}.")

    try:
        jornadas = pd.to_numeric(comprobacion["jornada"], errors="raise").astype("Int64")
    except (ValueError, TypeError) as error:
        raise ValueError("Las jornadas de estadísticas deben ser enteras.") from error
    rivales = comprobacion["rival"].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    esperados = comprobacion["rival_calendario"].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    coincide = jornadas.eq(comprobacion["jornada_calendario"]) & rivales.eq(esperados)
    incoherentes = ~coincide.fillna(False)
    if incoherentes.any():
        ids = ", ".join(comprobacion.loc[incoherentes, "partido_id"])
        raise ValueError(f"La jornada o el rival no coincide con partido_id: {ids}.")
    return datos


def seleccionar_partidos(partidos, temporada, ultima_jornada):
    """Selecciona F y resultados confirmados por el equipo; excluye los administrativos."""
    corte = partidos.loc[
        partidos["temporada"].eq(temporada)
        & partidos["jornada"].le(ultima_jornada)
    ].copy()

    assert corte["partido_id"].is_unique, "Hay partidos duplicados."

    jugados = corte.loc[corte["estado"].isin(["publicado", "confirmado_equipo"])].copy()
    descansos = corte.loc[corte["estado"].eq("descanso")].copy()

    assert jugados[["goles_local", "goles_visitante"]].notna().all().all()
    assert jugados[["goles_local", "goles_visitante"]].ge(0).all().all()
    return corte, jugados, descansos


def preparar_rendimiento(jugados):
    """Crea una fila por equipo y partido, conservando el origen del marcador."""
    jugados = jugados.copy()
    if "origen_resultado" not in jugados:
        jugados["origen_resultado"] = "municipal"
    locales = jugados[[
        "partido_id", "jornada", "fecha", "local", "visitante", "goles_local", "goles_visitante", "origen_resultado",
    ]].rename(columns={
        "local": "equipo",
        "visitante": "rival",
        "goles_local": "goles_favor",
        "goles_visitante": "goles_contra",
    })
    locales["condicion"] = "Local"

    visitantes = jugados[[
        "partido_id", "jornada", "fecha", "visitante", "local", "goles_visitante", "goles_local", "origen_resultado",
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

    if "origen_resultado" in rendimiento:
        resumen["resultados_equipo"] = rendimiento.groupby("equipo")["origen_resultado"].agg(lambda valores: valores.eq("equipo").sum())
    else:
        resumen["resultados_equipo"] = 0
    resumen["diferencia_goles"] = resumen["goles_favor"] - resumen["goles_contra"]
    resumen["goles_favor_por_partido"] = resumen["goles_favor"] / resumen["partidos_jugados"]
    resumen["goles_contra_por_partido"] = resumen["goles_contra"] / resumen["partidos_jugados"]
    resumen["puntos_por_partido"] = resumen["puntos"] / resumen["partidos_jugados"]
    resumen = resumen.sort_values(
        ["puntos", "diferencia_goles", "goles_favor"], ascending=False,
    )
    return resumen


def preparar_pedrismo(rendimiento, estadisticas, equipo, calendario):
    """Valida contra el calendario completo y une los recuentos del periodo."""
    estadisticas = validar_estadisticas(estadisticas, calendario, equipo)
    pedrismo = rendimiento.loc[rendimiento["equipo"].eq(equipo)].copy()
    detalle_juego = estadisticas.drop(columns=["jornada", "rival"])
    pedrismo = pedrismo.merge(
        detalle_juego, on="partido_id", how="left", validate="one_to_one",
    ).sort_values("jornada")

    for lado in ["favor", "contra"]:
        total = pedrismo[f"tiros_{lado}"]
        a_puerta = pedrismo[f"tiros_puerta_{lado}"]
        en_area = pedrismo[f"tiros_area_{lado}"]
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


FRANJAS = pd.DataFrame({
    "franja": [1, 2, 3, 4],
    "parte": [1, 1, 2, 2],
    "intervalo": ["00:00–12:30", "12:30–25:00", "25:00–37:30", "37:30–50:00"],
}).set_index("franja")


def cargar_goles(carpeta="datos"):
    """Una fila por gol identificado; la franja puede quedar pendiente."""
    ruta = Path(carpeta) / "goles_pedrismo.csv"
    columnas = ["partido_id", "numero_gol", "lado", "franja", "zona_tiro", "origen", "notas"]
    if not ruta.exists():
        return pd.DataFrame(columns=columnas)
    return pd.read_csv(ruta, dtype={"partido_id": "string"})


def resumir_goles_por_franja(goles, pedrismo, calendario):
    """Resume solo encuentros con todos sus goles recibidos localizados.

    Un partido sin registrar no se interpreta como cero goles en cada franja.
    Los intervalos son nominales, de 12,5 minutos, sin asignar minutos exactos.
    """
    registros = goles.copy()
    registros["partido_id"] = registros["partido_id"].astype("string").str.strip()
    if registros["partido_id"].isna().any() or registros["partido_id"].eq("").any():
        raise ValueError("Cada gol necesita partido_id.")
    if not registros["lado"].isin(["favor", "contra"]).all():
        raise ValueError("El lado del gol debe ser favor o contra.")
    try:
        registros["numero_gol"] = pd.to_numeric(registros["numero_gol"], errors="raise").astype("Int64")
        registros["franja"] = pd.to_numeric(registros["franja"], errors="raise").astype("Int64")
    except (ValueError, TypeError) as error:
        raise ValueError("Número de gol y franja deben ser enteros; la franja puede quedar vacía.") from error
    if registros["numero_gol"].isna().any() or registros["numero_gol"].le(0).any():
        raise ValueError("El número de gol debe ser positivo.")
    if (~registros["franja"].isin([1, 2, 3, 4]) & registros["franja"].notna()).any():
        raise ValueError("La franja debe estar entre 1 y 4.")
    if registros.duplicated(["partido_id", "lado", "numero_gol"]).any():
        raise ValueError("Hay goles duplicados.")
    if pedrismo["equipo"].nunique() != 1:
        raise ValueError("Se necesita el rendimiento de un único equipo.")
    equipo = pedrismo["equipo"].iloc[0]
    ids_validos = calendario.loc[
        (calendario["local"].eq(equipo) | calendario["visitante"].eq(equipo))
        & calendario["estado"].ne("descanso"), "partido_id",
    ]
    if not registros["partido_id"].isin(ids_validos).all():
        raise ValueError("Hay goles sin partido en el calendario del equipo.")
    actuales = registros.loc[registros["partido_id"].isin(pedrismo["partido_id"])].merge(
        pedrismo[["partido_id", "goles_favor", "goles_contra"]], on="partido_id", validate="many_to_one",
    )
    for lado in ["favor", "contra"]:
        propios = actuales.loc[actuales["lado"].eq(lado)]
        if propios["numero_gol"].gt(propios[f"goles_{lado}"]).any():
            raise ValueError("El registro contiene más goles que el marcador del partido.")

    recibidos = actuales.loc[actuales["lado"].eq("contra")]
    recuento = recibidos.groupby("partido_id").agg(
        goles_registrados=("numero_gol", "size"), goles_con_franja=("franja", "count"),
    )
    cobertura = pedrismo[["partido_id", "jornada", "rival", "goles_contra"]].merge(
        recuento, on="partido_id", how="left", validate="one_to_one",
    )
    cobertura[["goles_registrados", "goles_con_franja"]] = cobertura[["goles_registrados", "goles_con_franja"]].fillna(0).astype(int)
    cobertura["registro_completo"] = (
        cobertura["goles_registrados"].eq(cobertura["goles_contra"])
        & cobertura["goles_con_franja"].eq(cobertura["goles_contra"])
    )
    completos = cobertura.loc[cobertura["registro_completo"], "partido_id"]
    resumen = FRANJAS.copy()
    if len(completos):
        resumen["goles_contra"] = recibidos.loc[recibidos["partido_id"].isin(completos)].groupby("franja").size().reindex(resumen.index, fill_value=0).astype("Int64")
    else:
        resumen["goles_contra"] = pd.Series(pd.NA, index=resumen.index, dtype="Int64")
    resumen["partidos_con_registro"] = len(completos)
    resumen["minutos_nominales_por_franja"] = 12.5 * len(completos)
    return resumen, cobertura
