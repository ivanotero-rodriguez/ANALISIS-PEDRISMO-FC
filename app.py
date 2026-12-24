from pathlib import Path
import json
import html
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from analisis import cargar_estadisticas, seleccionar_partidos, preparar_rendimiento, preparar_pedrismo
from importacion import importar_partidos, importar_clasificacion, aplicar_resultados_equipo, CODIGOS_GRUPO_ANTERIOR, URL_PARTIDOS_ANTERIORES, URL_CLASIFICACION_ANTERIOR

st.set_page_config(page_title="Pedrismo FC | Analytics", page_icon="⚽", layout="wide")
st.markdown("""<style>
.block-container{max-width:1320px;padding-top:2rem}
.hero{background:linear-gradient(115deg,#10291f,#183d2c);border:1px solid #365744;border-radius:20px;padding:30px;color:#fff;margin-bottom:22px}
.hero h1{color:#fff;font-size:clamp(28px,5vw,48px);margin:0;padding:0;letter-spacing:-1.5px}
.hero p{color:#b6d5c3;margin:8px 0 0}
.eyebrow{font-size:12px;letter-spacing:3px;color:#86efac;font-weight:700}
[data-testid="stMetric"]{border:1px solid #365744;border-radius:14px;padding:14px;background:rgba(38,100,65,.09)}
.match{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px 16px;margin:8px 0;border:1px solid #365744;border-radius:12px;flex-wrap:wrap}
.match small{opacity:.7}.score{font-size:24px;font-weight:800;white-space:nowrap}.result{font-weight:700;font-size:12px}
@media(max-width:640px){.hero{padding:18px}.block-container{padding-left:1rem;padding-right:1rem}.match{padding:10px}.score{font-size:20px}}
</style><div class="hero"><div class="eyebrow">PEDRISMO / DATA LAB</div><h1>Football Analytics</h1><p>Fútbol 7 municipal de Madrid · Rendimiento, resultados y análisis defensivo</p><p>Proyecto de Iván Otero Rodríguez</p></div>""",unsafe_allow_html=True)

GREEN="#36b981"
RED="#e87878"
GOLD="#e9b65a"
BLUE="#82a8dc"

def chart(fig, height=330):
    fig.update_layout(height=height, margin=dict(l=12,r=12,t=22,b=12), paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",legend=dict(orientation="h",y=1.12,x=0),hovermode="closest",font=dict(family="Arial"))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(130,150,140,.18)",rangemode="tozero")
    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False,"responsive":True})

def bars(p, fields, labels):
    fig=go.Figure()
    for field,label,color in zip(fields,labels,[GREEN,RED,BLUE]):
        fig.add_bar(x=["J"+str(x) for x in p.jornada],y=p[field].astype(float),name=label,marker_color=color,customdata=p.rival,hovertemplate="%{x} · %{customdata}<br>%{y}<extra>"+label+"</extra>")
    fig.update_layout(barmode="group")
    chart(fig)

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


a,h,c,d,fecha,anterior=cargar()
st.sidebar.title("Filtros")
temporada=st.sidebar.radio("Temporada",["2026/27","2025/26"])
base=a if temporada=="2026/27" else h
jornadas=sorted(base.jornada.unique().tolist())
elegidas=st.sidebar.multiselect("Jornadas disputadas",jornadas,default=jornadas,key="jornadas_"+temporada)
p=base[base.jornada.isin(elegidas)].sort_values("jornada")
st.sidebar.caption("Fuente municipal: "+str(fecha if temporada=="2026/27" else anterior))
st.sidebar.markdown("[Portfolio](https://ivanotero-rodriguez.github.io) · [Código y fuentes](https://github.com/ivanotero-rodriguez/ANALISIS-PEDRISMO-FC)")
if p.empty:
    st.info("Selecciona al menos una jornada.")
    st.stop()
st.caption(f"TEMPORADA {temporada} · {len(p)} PARTIDOS SELECCIONADOS")
n=len(p)
ref=h.head(n) if temporada=="2026/27" else a.head(n)
comparable=len(ref)==n and p.jornada.tolist()==base.head(n).jornada.tolist()
cols=st.columns(4)
for col,label,field in zip(cols,["Puntos","Goles a favor","Goles en contra","Diferencia"],["puntos","goles_favor","goles_contra","diferencia_goles"]):
    value=int(p[field].sum())
    delta=int(value-ref[field].sum()) if comparable else None
    col.metric(label,value,delta=delta,delta_color="inverse" if field=="goles_contra" else "normal")
st.caption("Variaciones respecto al mismo número de primeros partidos de la otra temporada, solo cuando el filtro permite una comparación equivalente.")
st.markdown(f"**{int(p.victoria.sum())} victorias · {int(p.empate.sum())} empates · {int(p.derrota.sum())} derrotas**")
t1,t2,t3,t4=st.tabs(["Resultados","Comparativa","Análisis defensivo","Clasificación"])
with t1:
    st.subheader("Rendimiento por jornada")
    bars(p,["goles_favor","goles_contra"],["A favor","En contra"])
    st.subheader("Trayectoria de puntos")
    fig=go.Figure(go.Scatter(x=["J"+str(x) for x in p.jornada],y=p.puntos.cumsum(),mode="lines+markers",line=dict(color=GREEN,width=3),fill="tozeroy",fillcolor="rgba(54,185,129,.12)",name="Puntos acumulados"))
    chart(fig,260)
    st.subheader("Marcadores")
    for row in p.itertuples():
        color,label=(GREEN,"VICTORIA") if row.victoria else ((GOLD,"EMPATE") if row.empate else (RED,"DERROTA"))
        st.markdown(f'<div class="match" style="border-left:4px solid {color}"><div><small>J{row.jornada} · {html.escape(str(row.condicion))}</small><br><b>{html.escape(str(row.rival))}</b></div><div class="score">{int(row.goles_favor)} – {int(row.goles_contra)}</div><div class="result" style="color:{color}">{label}</div></div>',unsafe_allow_html=True)
    st.dataframe(p[["jornada","rival","origen_resultado"]],hide_index=True)
    st.caption("Puntos de los partidos seleccionados; excluye descansos e incomparecencias. Los marcadores confirmados por el equipo se distinguen de los municipales.")
with t2:
    st.subheader("Dos temporadas, mismo número de partidos")
    limit=min(len(a),len(h))
    k=st.slider("Primeros partidos disputados",1,limit,min(5,limit)) if limit>1 else 1
    for field,label in [("puntos","Puntos por partido"),("goles_favor","Goles a favor por partido"),("goles_contra","Goles en contra por partido")]:
        fig=go.Figure(go.Bar(x=["2025/26","2026/27"],y=[h.head(k)[field].mean(),a.head(k)[field].mean()],marker_color=[BLUE,GREEN],texttemplate="%{y:.2f}",textposition="auto"))
        st.markdown("**"+label+"**")
        chart(fig,230)
    st.caption("Comparación descriptiva independiente del filtro de jornadas; no establece causas.")
with t3:
    if temporada!="2026/27":
        st.info("No existen registros históricos de tiros y córners.")
    else:
        st.subheader("Volumen y precisión")
        for titulo,campos in [("Tiros totales",["tiros_favor","tiros_contra"]),("Tiros a puerta",["tiros_puerta_favor","tiros_puerta_contra"]),("Córners",["corners_favor","corners_contra"])]:
            st.markdown("**"+titulo+"**")
            bars(p,campos,["A favor","En contra"])
        st.subheader("¿Desde dónde nos tiran?")
        zona=p.dropna(subset=["tiros_area_contra","tiros_fuera_contra"])
        if not zona.empty:
            dentro=int(zona.tiros_area_contra.sum())
            fuera=int(zona.tiros_fuera_contra.sum())
            fig=go.Figure()
            fig.add_shape(type="rect",x0=0,x1=68,y0=0,y1=52,fillcolor="#174d35",line=dict(color="white",width=2))
            fig.add_shape(type="rect",x0=14,x1=54,y0=0,y1=17,fillcolor="#286b48",line=dict(color="white",width=2))
            fig.add_shape(type="rect",x0=25,x1=43,y0=0,y1=6,line=dict(color="white",width=2))
            fig.add_annotation(x=34,y=11,text=f"<b>{dentro}</b><br>Dentro del área",showarrow=False,font=dict(color="white",size=16))
            fig.add_annotation(x=34,y=35,text=f"<b>{fuera}</b><br>Fuera del área",showarrow=False,font=dict(color="white",size=16))
            fig.update_xaxes(range=[-2,70],visible=False)
            fig.update_yaxes(range=[-2,54],visible=False,scaleanchor="x",scaleratio=1)
            chart(fig,380)
            st.caption(f"Esquema de zonas, no mapa de posiciones. {len(zona)} de {len(p)} partidos tienen zonas registradas.")
            bars(zona,["tiros_area_contra","tiros_fuera_contra"],["Dentro","Fuera"])
        else:
            st.info("No hay zonas registradas en las jornadas seleccionadas.")
        st.caption("Los datos ausentes no se imputan como cero. Los tiros propios proceden de recuerdos aproximados o vídeo según jornada; los defensivos, de vídeo.")
        st.dataframe(p[["jornada","rival","origen_tiros_favor","origen_tiros_contra"]],hide_index=True)
with t4:
    st.subheader("Clasificación municipal")
    st.caption("Clasificación oficial completa, independiente de las jornadas seleccionadas; puede incluir ajustes administrativos.")
    tabla=(c if temporada=="2026/27" else d)[["posicion","equipo","partidos_jugados","puntos","goles_favor","goles_contra"]].copy()
    tabla.columns=["Pos.","Equipo","PJ","Pts","GF","GC"]
    st.dataframe(tabla,hide_index=True,use_container_width=True)
st.divider()
st.caption("PEDRISMO DATA LAB · Python / pandas / Plotly / Streamlit · Datos municipales y registros del equipo")
