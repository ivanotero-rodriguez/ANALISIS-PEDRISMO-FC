"""Importación de los CSV de partidos y clasificación del Ayuntamiento de Madrid."""

from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import date
import hashlib
import json

import pandas as pd

URL_PARTIDOS = (
    "https://datos.madrid.es/dataset/211549-0-juegos-deportivos-actual/"
    "resource/211549-0-juegos-deportivos-actual-csv/"
    "download/211549-0-juegos-deportivos-actual-csv.csv"
)
URL_CLASIFICACION = (
    "https://datos.madrid.es/dataset/211549-0-juegos-deportivos-actual/"
    "resource/211549-2-juegos-deportivos-actual-csv/"
    "download/211549-2-juegos-deportivos-actual-csv.csv"
)
CODIGOS_GRUPO = {
    "Codigo_temporada": "2026", "Codigo_competicion": "9026",
    "Codigo_fase": "10081", "Codigo_grupo": "31620",
}
URL_PARTIDOS_ANTERIORES = (
    "https://datos.madrid.es/dataset/300257-0-deportes-colectivos-historico/"
    "resource/300257-45-deportes-colectivos-historico/download/partidos20252026.csv"
)
URL_CLASIFICACION_ANTERIOR = (
    "https://datos.madrid.es/dataset/300257-0-deportes-colectivos-historico/"
    "resource/300257-43-deportes-colectivos-historico/download/clasificaciones20252026.csv"
)
CODIGOS_GRUPO_ANTERIOR = {
    "Codigo_temporada": "2025", "Codigo_competicion": "8979",
    "Codigo_fase": "9975", "Codigo_grupo": "29714",
}
FUENTES = {
    "2026/27": {"partidos": URL_PARTIDOS, "clasificacion": URL_CLASIFICACION},
    "2025/26": {"partidos": URL_PARTIDOS_ANTERIORES, "clasificacion": URL_CLASIFICACION_ANTERIOR},
}
CLAVE_PARTIDO = [*CODIGOS_GRUPO, "Jornada", "Partido"]


def descargar_csv_municipales(carpeta="datos/originales", temporada="2026/27"):
    """Descarga las dos fuentes completas. No modifica estadísticas del equipo.

    Las rutas devueltas se pueden pasar a importar_partidos e importar_clasificacion.
    La ejecución habitual del notebook utiliza la copia local, sin conexión.
    """
    carpeta = Path(carpeta)
    if temporada not in FUENTES:
        raise ValueError("La temporada no tiene una fuente municipal configurada.")
    sufijo = "" if temporada == "2026/27" else "_" + temporada.replace("/", "_")
    carpeta.mkdir(parents=True, exist_ok=True)
    rutas = {}
    descargas = {}
    for nombre, url in FUENTES[temporada].items():
        solicitud = Request(url, headers={"User-Agent": "PedrismoAnalisis/1.0"})
        with urlopen(solicitud, timeout=60) as respuesta:
            contenido = respuesta.read()
        # Comprobar el formato antes de reemplazar la copia local.
        leer_csv_municipal(BytesIO(contenido))
        descargas[nombre] = (url, contenido)
    manifiesto = {"fecha_consulta": date.today().isoformat(), "archivos": {}}
    for nombre, (url, contenido) in descargas.items():
        destino = carpeta / f"{nombre}{sufijo}_municipales.csv"
        destino.write_bytes(contenido)
        rutas[nombre] = destino
        manifiesto["archivos"][nombre] = {
            "archivo": destino.name, "url": url,
            "sha256": hashlib.sha256(contenido).hexdigest(), "bytes": len(contenido),
        }
    (carpeta / f"descarga{sufijo}.json").write_text(
        json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    return rutas


def leer_csv_municipal(archivo):
    """El portal usa punto y coma; acepta UTF-8 o la codificación Windows-1252."""
    for codificacion in ["utf-8-sig", "cp1252"]:
        try:
            if hasattr(archivo, "seek"):
                archivo.seek(0)
            datos = pd.read_csv(
                archivo, sep=";", encoding=codificacion, dtype="string",
                keep_default_na=False,
            )
            break
        except UnicodeDecodeError:
            if codificacion == "cp1252":
                raise
    if not set(CODIGOS_GRUPO).issubset(datos.columns):
        raise ValueError("El fichero no contiene las columnas del CSV municipal.")
    return datos


def seleccionar_grupo(datos, codigos=None):
    """Filtra por los cuatro códigos oficiales, no por una coincidencia de nombre."""
    codigos = CODIGOS_GRUPO if codigos is None else codigos
    mascara = pd.Series(True, index=datos.index)
    for columna, valor in codigos.items():
        mascara &= datos[columna].str.strip().eq(str(valor))
    grupo = datos.loc[mascara].copy()
    if grupo.empty:
        raise ValueError("No se encuentra el grupo municipal indicado en esta fuente.")
    return grupo


def normalizar_nombre(serie):
    """Elimina espacios sobrantes y repetidos sin fusionar nombres de equipos."""
    return serie.str.strip().str.replace(r"\s+", " ", regex=True)


def importar_partidos(archivo, fecha_consulta, codigos=None, fuente_url=URL_PARTIDOS):
    """Prepara el calendario completo; solo F se considera partido finalizado.

    N es incomparecencia y conserva el marcador administrativo. Los 0-0 de R,
    A, S, O, C o vacío se convierten en datos ausentes, nunca en empates.
    """
    grupo = seleccionar_grupo(leer_csv_municipal(archivo), codigos)
    if grupo[CLAVE_PARTIDO].eq("").any().any() or grupo.duplicated(CLAVE_PARTIDO).any():
        raise ValueError("La clave municipal del partido está vacía o duplicada.")
    estado = grupo["Estado"].str.strip()
    if not estado.isin(["F", "N", "R", "A", "S", "O", "C", ""]).all():
        raise ValueError("Hay un estado municipal no reconocido; revisar su significado.")

    salida = pd.DataFrame(index=grupo.index)
    salida["partido_id"] = "MAD-" + grupo[CLAVE_PARTIDO].agg("-".join, axis=1)
    salida["temporada"] = grupo["Nombre_temporada"].str.replace(
        r"^(\d{4})/\d{2}(\d{2})$", r"\1/\2", regex=True,
    )
    salida["jornada"] = pd.to_numeric(grupo["Jornada"], errors="raise").astype("Int64")
    salida["fecha"] = pd.to_datetime(grupo["Fecha"].replace("", pd.NA), format="%Y-%m-%d")
    salida["hora"] = grupo["Hora"].replace("", pd.NA)
    salida["local"] = normalizar_nombre(grupo["Equipo_local"])
    salida["visitante"] = normalizar_nombre(grupo["Equipo_visitante"])
    descanso_local = salida["local"].str.replace("*", "", regex=False).str.strip().str.upper().eq("DESCANSA")
    descanso_visitante = salida["visitante"].str.replace("*", "", regex=False).str.strip().str.upper().eq("DESCANSA")
    descanso = descanso_local | descanso_visitante
    salida.loc[descanso_local, "local"] = salida.loc[descanso_local, "visitante"]
    salida.loc[descanso, "visitante"] = pd.NA

    for origen, destino in [("Resultado1", "goles_local"), ("Resultado2", "goles_visitante")]:
        salida[destino] = pd.to_numeric(grupo[origen].replace("", pd.NA), errors="raise").astype("Int64")
    salida["estado"] = "pendiente"
    salida.loc[estado.eq("F"), "estado"] = "publicado"
    salida.loc[estado.eq("N"), "estado"] = "no_presentado"
    salida.loc[descanso, "estado"] = "descanso"
    con_marcador = salida["estado"].isin(["publicado", "no_presentado"])
    salida.loc[~con_marcador, ["goles_local", "goles_visitante"]] = pd.NA
    if not salida.loc[con_marcador, ["goles_local", "goles_visitante"]].ge(0).fillna(False).all().all():
        raise ValueError("Falta un marcador válido en un resultado definitivo.")
    salida["estado_municipal"] = estado
    salida["fuente_url"] = fuente_url
    salida["fecha_consulta"] = fecha_consulta
    return salida.sort_values(["jornada", "partido_id"]).reset_index(drop=True)


def importar_clasificacion(archivo, fecha_consulta, codigos=None, fuente_url=URL_CLASIFICACION):
    """Conserva posiciones, puntos y balances oficiales, incluidas diferencias administrativas."""
    grupo = seleccionar_grupo(leer_csv_municipal(archivo), codigos)
    renombres = {
        "Posicion": "posicion", "Puntos": "puntos", "Partidos_jugados": "partidos_jugados",
        "Partidos_ganados": "victorias", "Partidos_empatados": "empates",
        "Partidos_perdidos": "derrotas", "Goles_favor": "goles_favor", "Goles_contra": "goles_contra",
    }
    salida = grupo[list(renombres)].rename(columns=renombres).copy()
    for columna in renombres.values():
        salida[columna] = pd.to_numeric(salida[columna], errors="raise")
        if columna != "puntos":
            salida[columna] = salida[columna].astype("Int64")
    salida.insert(0, "temporada", grupo["Nombre_temporada"].str.replace(
        r"^(\d{4})/\d{2}(\d{2})$", r"\1/\2", regex=True,
    ))
    salida.insert(2, "equipo", normalizar_nombre(grupo["Nombre_equipo"]))
    salida["equipo_id"] = grupo["Codigo_equipo"]
    salida["fuente_url"] = fuente_url
    salida["fecha_consulta"] = fecha_consulta
    if not salida["equipo_id"].is_unique or not salida["equipo"].is_unique:
        raise ValueError("Hay equipos duplicados en la clasificación oficial.")
    return salida.sort_values("posicion").reset_index(drop=True)


def aplicar_resultados_equipo(partidos, equipo, archivo="datos/resultados_equipo.csv"):
    """Completa marcadores pendientes sin alterar el CSV municipal original.

    Si el Ayuntamiento publica el mismo marcador, se usa su resultado. Una
    discrepancia requiere revisión y nunca se resuelve sobrescribiendo la fuente.
    """
    salida = partidos.copy()
    salida["origen_resultado"] = "municipal"
    ruta = Path(archivo)
    if not ruta.exists():
        return salida
    registros = pd.read_csv(ruta, dtype={"partido_id": "string"})
    if registros["partido_id"].isna().any() or not registros["partido_id"].is_unique:
        raise ValueError("Los resultados del equipo necesitan IDs únicos y no vacíos.")
    for columna in ["goles_local", "goles_visitante"]:
        try:
            registros[columna] = pd.to_numeric(registros[columna], errors="raise").astype("Int64")
        except (ValueError, TypeError) as error:
            raise ValueError("Los goles del equipo deben ser enteros no negativos.") from error
        if registros[columna].isna().any() or registros[columna].lt(0).any():
            raise ValueError("Los goles del equipo deben ser enteros no negativos.")
    for fila in registros.itertuples():
        mascara = salida["partido_id"].eq(fila.partido_id)
        if mascara.sum() != 1:
            raise ValueError(f"Resultado sin partido municipal: {fila.partido_id}.")
        indice = salida.index[mascara][0]
        partido = salida.loc[indice]
        if partido["local"] != equipo and partido["visitante"] != equipo:
            raise ValueError("El resultado aportado no pertenece al equipo.")
        if partido["estado"] == "descanso":
            raise ValueError("No se puede asignar un marcador a un descanso.")
        if partido["estado"] in ["publicado", "no_presentado"]:
            if (partido["goles_local"], partido["goles_visitante"]) != (fila.goles_local, fila.goles_visitante):
                raise ValueError(f"El resultado municipal difiere del aportado por el equipo: {fila.partido_id}.")
            continue
        salida.loc[indice, ["goles_local", "goles_visitante"]] = [fila.goles_local, fila.goles_visitante]
        salida.loc[indice, "estado"] = "confirmado_equipo"
        salida.loc[indice, "origen_resultado"] = "equipo"
    return salida
