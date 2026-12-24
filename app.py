from pathlib import Path
import json
import pandas as pd
import streamlit as st
from analisis import cargar_estadisticas, seleccionar_partidos, preparar_rendimiento, preparar_pedrismo
from importacion import importar_partidos, importar_clasificacion, aplicar_resultados_equipo, CODIGOS_GRUPO_ANTERIOR, URL_PARTIDOS_ANTERIORES, URL_CLASIFICACION_ANTERIOR

st.set_page_config(page_title="Pedrismo FC | Dashboard", page_icon="⚽", layout="wide")
st.title("⚽ Pedrismo FC")
st.caption("Análisis de fútbol 7 municipal de Madrid · Iván Otero Rodríguez")

@st.cache_data
def cargar():
    o = Path("datos/originales")
    fecha = json.loads((o / "descarga.json").read_text(encoding="utf-8"))["fecha_consulta"]
    anterior = json.loads((o / "descarga_2025_26.json").read_text(encoding="utf-8"))["fecha_consulta"]
    p = aplicar_resultados_equipo(importar_partidos(o / "partidos_municipales.csv", fecha), "Pedrismo Fc")
    h = importar_partidos(o / "partidos_2025_26_municipales.csv", anterior, CODIGOS_GRUPO_ANTERIOR, URL_PARTIDOS_ANTERIORES)
    _, j, _ = seleccionar_partidos(p, "2026/27", int(p.jornada.max()))
    _, k, _ = seleccionar_partidos(h, "2025/26", int(h.jornada.max()))
    actual = preparar_pedrismo(preparar_rendimiento(j), cargar_estadisticas("datos"), "Pedrismo Fc", calendario=p)
    hist = preparar_rendimiento(k)
    hist = hist[hist.equipo.eq("Pedrismo FC")].sort_values("jornada")
    c = importar_clasificacion(o / "clasificacion_municipales.csv", fecha)
    d = importar_clasificacion(o / "clasificacion_2025_26_municipales.csv", anterior, CODIGOS_GRUPO_ANTERIOR, URL_CLASIFICACION_ANTERIOR)
    return actual, hist, c, d, fecha, anterior

a, h, c, d, fecha, anterior = cargar()
temporada = st.sidebar.radio("Temporada", ["2026/27", "2025/26"])
base = a if temporada == "2026/27" else h
jornadas = sorted(base.jornada.unique().tolist())
elegidas = st.sidebar.multiselect("Jornadas disputadas", jornadas, default=jornadas)
p = base[base.jornada.isin(elegidas)].sort_values("jornada")
st.caption(f"Consulta municipal: {fecha if temporada == '2026/27' else anterior}. Se excluyen descansos e incomparecencias; se identifican marcadores confirmados por el equipo.")
if p.empty:
    st.info("Selecciona al menos una jornada.")
    st.stop()
cols = st.columns(5)
for col, label, value in zip(cols, ["Partidos", "Puntos", "Goles a favor", "Goles en contra", "Diferencia"], [len(p), p.puntos.sum(), p.goles_favor.sum(), p.goles_contra.sum(), p.diferencia_goles.sum()]):
    col.metric(label, int(value))
t1,t2,t3,t4 = st.tabs(["Resultados", "Comparación histórica", "Tiros y defensa", "Clasificación oficial"])
with t1:
    st.bar_chart(p.set_index("jornada")[["goles_favor","goles_contra"]])
    st.dataframe(p[["jornada","rival","condicion","goles_favor","goles_contra","puntos","origen_resultado"]], hide_index=True)
    st.caption("Puntos calculados por marcador, no necesariamente iguales a la clasificación oficial.")
with t2:
    n = st.slider("Primeros partidos disputados de cada temporada", 1, min(len(a),len(h)), min(5,len(a),len(h)))
    comp = pd.DataFrame([{"Temporada":label,"GF/PJ":x.goles_favor.mean(),"GC/PJ":x.goles_contra.mean(),"Puntos/PJ":x.puntos.mean()} for label,x in [("2025/26",h.head(n)),("2026/27",a.head(n))]]).set_index("Temporada")
    st.bar_chart(comp)
    st.dataframe(comp.round(2))
    st.caption("Comparación descriptiva a igual número de partidos; independiente del filtro de jornadas. No identifica causas.")
with t3:
    if temporada != "2026/27":
        st.info("No existen registros históricos de tiros y córners.")
    else:
        for titulo, campos in [("Tiros totales",["tiros_favor","tiros_contra"]),("Tiros a puerta",["tiros_puerta_favor","tiros_puerta_contra"]),("Córners",["corners_favor","corners_contra"])]:
            st.subheader(titulo)
            st.bar_chart(p.set_index("jornada")[campos])
        st.subheader("Tiros recibidos por zona")
        zona=p.dropna(subset=["tiros_area_contra","tiros_fuera_contra"])
        if not zona.empty:
            st.bar_chart(zona.set_index("jornada")[["tiros_area_contra","tiros_fuera_contra"]])
        st.caption("Los registros sin zona conocida se excluyen, no se imputan como cero.")
        st.dataframe(p[["jornada","rival","origen_tiros_favor","origen_tiros_contra"]],hide_index=True)
        st.caption("Ataque: recuerdos aproximados o vídeo según jornada. Defensa: vídeo.")
with t4:
    st.caption("Clasificación de la descarga municipal completa, independiente del filtro de jornadas.")
    st.dataframe((c if temporada=="2026/27" else d)[["posicion","equipo","partidos_jugados","puntos","goles_favor","goles_contra"]],hide_index=True)
st.sidebar.markdown("[Portfolio](https://ivanotero-rodriguez.github.io) · [Código y fuentes](https://github.com/ivanotero-rodriguez/ANALISIS-PEDRISMO-FC)")
