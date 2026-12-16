"""Visualizaciones descriptivas del Pedrismo. Una pregunta por figura."""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
import seaborn as sns

NARANJA = "#d56832"
AZUL = "#233b50"
GRIS = "#a4b3bd"
CLARO = "#e4e9ec"
VERDE = "#477e6b"
ROJO = "#be685d"

NOMBRES = {
    "Pedrismo Fc": "Pedrismo", "BAYER LEFAEXPULSEN": "Bayer Lefaexpulsen",
    "HUMILDES TEAM": "Humildes", "YEYO PRIME": "Yeyo Prime",
    "Birrareal FC": "Birrareal", "A.D MIULERS": "A.D Miulers",
    "YAYO VALLEKANO FC": "Yayo Vallekano", "Manchester Piti F.C": "Manchester Piti",
    "Nuitingham Forest FC": "Nuitingham Forest", "Esfinter de Milan": "Esfinter de Milan",
}



def _nota_resultados(datos):
    propios = ("resultados_equipo" in datos and datos["resultados_equipo"].gt(0).any())
    propios = propios or ("origen_resultado" in datos and datos["origen_resultado"].eq("equipo").any())
    if propios:
        return "F municipales y marcadores del equipo pendientes de publicación."
    return "Solo finalizados municipales (F)."


def configurar_estilo():
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update({
        "figure.figsize": (11, 6), "axes.titlesize": 15, "axes.titlepad": 18,
        "axes.labelsize": 11, "font.size": 11,
        "axes.spines.top": False, "axes.spines.right": False,
        "grid.color": "#e7ebee", "text.color": AZUL, "axes.labelcolor": AZUL,
    })


def resultados_pedrismo(pedrismo):
    """¿Qué marcador y qué diferencia separaron a los dos equipos en cada partido?"""
    datos = pedrismo.sort_values("jornada").reset_index(drop=True)
    posiciones = np.arange(len(datos))
    maximo = int(datos[["goles_favor", "goles_contra"]].max().max())
    etiquetas = [f"J{fila.jornada}  {NOMBRES.get(fila.rival, fila.rival)}"
                 for fila in datos.itertuples()]

    fig, ax = plt.subplots(figsize=(11, 5.5))
    ax.hlines(posiciones, datos["goles_favor"], datos["goles_contra"], color=GRIS, linewidth=3)
    ax.scatter(datos["goles_contra"], posiciones, s=170, facecolors="white",
               edgecolors=AZUL, linewidths=2, zorder=3)
    ax.scatter(datos["goles_favor"], posiciones, s=55, color=NARANJA, zorder=4)
    for y, fila in datos.iterrows():
        diferencia = int(fila["goles_favor"] - fila["goles_contra"])
        resultado = "V" if diferencia > 0 else "D" if diferencia < 0 else "E"
        marca = "*" if fila.get("origen_resultado") == "equipo" else ""
        ax.text(maximo + 0.6, y,
                f"{int(fila['goles_favor'])}–{int(fila['goles_contra'])}  {resultado}{marca}", va="center")
    ax.set_yticks(posiciones, etiquetas)
    ax.invert_yaxis()
    ax.set_xticks(range(maximo + 1))
    ax.set_xlim(-0.3, maximo + 2.4)
    ax.set_xlabel("Goles")
    ax.set_title("Marcadores del Pedrismo, encuentro a encuentro", loc="left")
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[
        Line2D([], [], marker="o", linestyle="", color=NARANJA, label="Pedrismo"),
        Line2D([], [], marker="o", linestyle="", markerfacecolor="white",
               markeredgecolor=AZUL, color=AZUL, label="Rival"),
    ], frameon=False, loc="upper right")
    if "origen_resultado" in pedrismo and pedrismo["origen_resultado"].eq("equipo").any():
        fig.text(0.02, 0.01, "* Marcador aportado por el equipo, pendiente de publicación municipal.", fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return fig


def comparacion_arranques(comparacion):
    """¿Qué cambia en puntos y goles a igual número de partidos?"""
    cantidades = comparacion["partidos_jugados"]
    if cantidades.empty or cantidades.nunique() != 1 or cantidades.isna().any():
        raise ValueError("La comparación requiere el mismo número de partidos por temporada.")
    numero = int(cantidades.iloc[0])
    paneles = [
        ("puntos_por_partido", "puntos", "Puntos / partido", 3),
        ("goles_favor_por_partido", "goles_favor", "Goles a favor / partido", None),
        ("goles_contra_por_partido", "goles_contra", "Goles en contra / partido", None),
    ]
    fig, ejes = plt.subplots(1, 3, figsize=(14, 4.7), sharey=True)
    colores = [AZUL, NARANJA]
    for ax, (tasa, total, titulo, limite) in zip(ejes, paneles):
        maximo = limite or max(4, float(comparacion[tasa].max()) + 0.8)
        for y, (_, fila) in enumerate(comparacion.iterrows()):
            valor = float(fila[tasa])
            ax.scatter(valor, y, s=90, color=colores[y % len(colores)], zorder=3)
            ax.annotate(f"{valor:.2f} ({int(fila[total])}/{int(fila['partidos_jugados'])})",
                        (valor, y), xytext=(0, 13), textcoords="offset points",
                        ha="center", fontsize=10)
        ax.set_title(titulo, fontsize=12)
        ax.set_xlim(-0.15, maximo + 0.15)
        ax.set_ylim(len(comparacion) - 0.5, -0.7)
        ax.set_xlabel("Media por partido")
        ax.grid(axis="y", visible=False)
    ejes[0].set_yticks(range(len(comparacion)), comparacion.index)
    fig.suptitle(f"Los primeros {numero} partidos del Pedrismo", x=0.02, ha="left", fontsize=17)
    fig.text(0.02, 0.04, "Etiquetas: tasa (total / PJ). En goles en contra, un valor menor indica menos goles recibidos.", fontsize=9)
    if "resultados_equipo" in comparacion and comparacion["resultados_equipo"].gt(0).any():
        fig.text(0.02, 0.005, _nota_resultados(comparacion), fontsize=9)
    fig.tight_layout(rect=(0, 0.09, 1, 0.92))
    return fig


def trayectoria_temporadas(trayectorias, numero_comparable=5):
    """PPG acumulados por partido jugado, sin prolongar la temporada en curso."""
    fig, ax = plt.subplots(figsize=(12, 6))
    for (temporada, datos), color, marcador in zip(
        trayectorias.items(), [AZUL, NARANJA], ["o", "s"],
    ):
        datos = datos.sort_values("numero_partido")
        ax.plot(datos["numero_partido"], datos["ppg_acumulados"],
                marker=marcador, markersize=5, color=color, linewidth=2, label=temporada)
        ultimo = datos.iloc[-1]
        ax.annotate(f"{temporada}: {ultimo['ppg_acumulados']:.2f}\n"
                    f"({int(ultimo['puntos_acumulados'])}/{int(ultimo['numero_partido'])})",
                    (ultimo["numero_partido"], ultimo["ppg_acumulados"]),
                    xytext=(10, -26), textcoords="offset points", color=color, fontsize=10)
        comparable = datos.loc[datos["numero_partido"].eq(numero_comparable)]
        if not comparable.empty and ultimo["numero_partido"] > numero_comparable:
            fila = comparable.iloc[0]
            cercano_al_final = ultimo["numero_partido"] - numero_comparable <= 2
            ax.annotate(f"{fila['ppg_acumulados']:.2f} ({int(fila['puntos_acumulados'])}/{numero_comparable})",
                        (numero_comparable, fila["ppg_acumulados"]),
                        xytext=(-8, 12) if cercano_al_final else (10, 10),
                        ha="right" if cercano_al_final else "left",
                        textcoords="offset points", color=color, fontsize=10)
    maximo = max(int(t["numero_partido"].max()) for t in trayectorias.values())
    ax.axvspan(0.8, numero_comparable + 0.2, color=CLARO, alpha=0.6, zorder=0)
    ax.axvline(numero_comparable, color=GRIS, linewidth=1, linestyle="--")
    ax.set_xticks(range(1, maximo + 1))
    ax.set_xlim(0.7, maximo + 3)
    ax.set_ylim(0, 3.25)
    ax.set_yticks(np.arange(0, 3.1, 0.5))
    ax.set_xlabel("Número de partidos jugados por el Pedrismo")
    ax.set_ylabel("Puntos por partido acumulados")
    ax.set_title("Del arranque al cierre: trayectoria de las dos temporadas", loc="left")
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, loc="lower right")
    fig.text(0.02, 0.035, f"Zona sombreada: primeros {numero_comparable} partidos. Sin descansos ni extrapolación. " + _nota_resultados(pd.concat(trayectorias.values())), fontsize=9)
    fig.tight_layout(rect=(0, 0.075, 1, 1))
    return fig


def ataque_defensa(resumen, equipo_pedrismo):
    """¿Dónde está el equipo respecto al volumen de goles de su grupo?"""
    datos = resumen.reset_index()
    media = resumen["goles_favor"].sum() / resumen["partidos_jugados"].sum()
    destacados = datos["equipo"].eq(equipo_pedrismo)
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.scatter(datos.loc[~destacados, "goles_favor_por_partido"],
               datos.loc[~destacados, "goles_contra_por_partido"], s=100, color=GRIS)
    ax.scatter(datos.loc[destacados, "goles_favor_por_partido"],
               datos.loc[destacados, "goles_contra_por_partido"], s=150, color=NARANJA, zorder=4)
    ax.axvline(media, color=AZUL, linestyle="--", linewidth=1, alpha=0.5)
    ax.axhline(media, color=AZUL, linestyle="--", linewidth=1, alpha=0.5)

    # Los equipos con las mismas tasas comparten punto; sus etiquetas se agrupan.
    posiciones = ["goles_favor_por_partido", "goles_contra_por_partido"]
    ajustes = {"HUMILDES TEAM": (-115, -32), "nottingham miedo": (-115, 10),
               "Birrareal FC": (8, -20), "Manchester Piti F.C": (-110, 10),
               "YAYO VALLEKANO FC": (-10, -24), "Pedrismo Fc": (-75, -24)}
    for (x, y), grupo in datos.groupby(posiciones, sort=False):
        etiquetas = [f"{NOMBRES.get(f.equipo, f.equipo)} ({int(f.partidos_jugados)})"
                     for f in grupo.itertuples()]
        es_pedrismo = grupo["equipo"].eq(equipo_pedrismo).any()
        ax.annotate("\n".join(etiquetas), (x, y),
                    xytext=ajustes.get(grupo.iloc[0]["equipo"], (8, 8)),
                    textcoords="offset points", fontsize=9,
                    color=NARANJA if es_pedrismo else AZUL,
                    fontweight="bold" if es_pedrismo else "normal",
                    arrowprops={"arrowstyle": "-", "color": GRIS, "linewidth": 0.6})
    ax.set_title("Goles marcados y encajados por partido", loc="left")
    ax.set_xlabel("Goles a favor / partido  (más a la derecha = más gol)")
    ax.set_ylabel("Goles en contra / partido  (más abajo = menos encajados)")
    ax.set_xlim(0, datos["goles_favor_por_partido"].max() + 1.6)
    ax.set_ylim(0, datos["goles_contra_por_partido"].max() + 0.8)
    ax.grid(axis="x", visible=False)
    fig.text(0.02, 0.015,
             f"{_nota_resultados(resumen)} Líneas: media del grupo ({media:.2f} goles/equipo-partido). Entre paréntesis: PJ.", fontsize=9)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    return fig


def puntos_por_partido(resumen, equipo_pedrismo):
    """¿Qué rendimiento ofrece cada equipo al normalizar por partidos jugados?"""
    datos = resumen.sort_values(["puntos_por_partido", "diferencia_goles"])
    resto = resumen.drop(index=equipo_pedrismo)
    referencia = resto["puntos"].sum() / resto["partidos_jugados"].sum()
    colores = [NARANJA if equipo == equipo_pedrismo else GRIS for equipo in datos.index]
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.scatter(datos["puntos_por_partido"], np.arange(len(datos)), c=colores, s=100, zorder=3)
    ax.axvline(referencia, color=AZUL, linestyle="--", linewidth=1,
               label=f"Media ponderada del resto: {referencia:.2f}")
    for posicion, (_, fila) in enumerate(datos.iterrows()):
        ax.text(fila["puntos_por_partido"] + 0.045, posicion,
                f"{fila['puntos_por_partido']:.2f}  ({int(fila['partidos_jugados'])} PJ)",
                va="center", fontsize=9)
    ax.set_yticks(np.arange(len(datos)), [NOMBRES.get(e, e) for e in datos.index])
    ax.set_xlim(0, 3.65)
    ax.set_xticks(np.arange(0, 3.1, 0.5))
    ax.set_xlabel("Puntos / partido (escala de rendimiento: 0 a 3)")
    ax.set_title("Rendimiento en partidos disputados, sin incomparecencias", loc="left")
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    fig.text(0.02, 0.01, _nota_resultados(resumen), fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return fig


def evolucion_puntos(trayectoria, equipo_pedrismo):
    """¿Cómo evoluciona el rendimiento a igual número de partidos disputados?"""
    propio = trayectoria.loc[trayectoria["equipo"].eq(equipo_pedrismo)].sort_values("numero_partido")
    resto = trayectoria.loc[~trayectoria["equipo"].eq(equipo_pedrismo)]
    referencia = resto.groupby("numero_partido")["ppg_acumulados"].agg(
        mediana="median", q25=lambda valores: valores.quantile(0.25),
        q75=lambda valores: valores.quantile(0.75), equipos="count",
    ).reindex(propio["numero_partido"])
    x = propio["numero_partido"].to_numpy(dtype=int)
    fig, ax = plt.subplots(figsize=(11, 6))
    banda_valida = referencia["equipos"].ge(4).to_numpy()
    ax.fill_between(x, referencia["q25"].to_numpy(dtype=float),
                    referencia["q75"].to_numpy(dtype=float), where=banda_valida,
                    color=GRIS, alpha=0.25, label="P25–P75 del resto de equipos")
    ax.plot(x, referencia["mediana"], color=AZUL, linestyle="--", label="Mediana del resto")
    ax.plot(x, propio["ppg_acumulados"], color=NARANJA, marker="o", linewidth=2.5, label="Pedrismo")
    for fila in propio.itertuples():
        ax.annotate(f"{fila.ppg_acumulados:.2f}", (fila.numero_partido, fila.ppg_acumulados),
                    xytext=(0, -19), textcoords="offset points", ha="center", fontsize=9, color=NARANJA)
    ax.set_xticks(x)
    ax.set_ylim(-0.1, 3.2)
    ax.set_xlabel("Número de partidos disputados (k)")
    ax.set_ylabel("Puntos / partido acumulados hasta k")
    ax.set_title("Evolución del rendimiento a igual número de partidos", loc="left")
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    ax.grid(axis="x", visible=False)
    cantidades = ", ".join(f"k={int(k)}: {int(n)}" for k, n in referencia["equipos"].items())
    fig.text(0.02, 0.035, _nota_resultados(trayectoria) + " La banda describe dispersión entre equipos; no es un intervalo de confianza.", fontsize=9)
    fig.text(0.02, 0.005, "Equipos de referencia disponibles: " + cantidades + ".", fontsize=9)
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    return fig


def resultados_por_jornada(rendimiento, resumen, calendario, equipo_pedrismo, ultima_jornada):
    """¿Contra quién y en qué jornadas se concentran los resultados de cada equipo?"""
    orden = resumen.sort_values(["puntos_por_partido", "diferencia_goles"], ascending=False).index
    codigos = pd.DataFrame(np.nan, index=orden, columns=range(1, ultima_jornada + 1))
    etiquetas = pd.DataFrame("ND", index=orden, columns=codigos.columns)
    for fila in rendimiento.itertuples():
        resultado = np.sign(fila.diferencia_goles)
        codigos.loc[fila.equipo, fila.jornada] = resultado
        inicial = "V" if resultado > 0 else "D" if resultado < 0 else "E"
        marca = "*" if getattr(fila, "origen_resultado", "municipal") == "equipo" else ""
        etiquetas.loc[fila.equipo, fila.jornada] = f"{inicial} {int(fila.goles_favor)}–{int(fila.goles_contra)}{marca}"
    for fila in calendario.loc[calendario["estado"].eq("descanso")].itertuples():
        if fila.local in etiquetas.index:
            etiquetas.loc[fila.local, fila.jornada] = "Desc."
    for fila in calendario.loc[calendario["estado"].eq("pendiente")].itertuples():
        for equipo in [fila.local, fila.visitante]:
            if equipo in etiquetas.index:
                etiquetas.loc[equipo, fila.jornada] = "Pend."
    for fila in calendario.loc[calendario["estado"].eq("no_presentado")].itertuples():
        for equipo in [fila.local, fila.visitante]:
            if equipo in etiquetas.index:
                etiquetas.loc[equipo, fila.jornada] = "Adm."

    fig, ax = plt.subplots(figsize=(11, 7.5))
    ax.set_facecolor("#f0f3f5")
    sns.heatmap(codigos, annot=etiquetas, fmt="", cmap=ListedColormap([ROJO, GRIS, VERDE]),
                vmin=-1.5, vmax=1.5, linewidths=2, linecolor="white", cbar=False,
                annot_kws={"fontsize": 10}, ax=ax)
    for y, equipo in enumerate(orden):
        for x, jornada in enumerate(codigos.columns):
            if pd.isna(codigos.loc[equipo, jornada]):
                ax.text(x + 0.5, y + 0.5, etiquetas.loc[equipo, jornada],
                        ha="center", va="center", fontsize=9, color="#71818c")
    ax.set_yticklabels([NOMBRES.get(e, e) for e in orden], rotation=0)
    for etiqueta, equipo in zip(ax.get_yticklabels(), orden):
        if equipo == equipo_pedrismo:
            etiqueta.set_color(NARANJA)
            etiqueta.set_fontweight("bold")
    ax.set_title("Resultados por jornada: marcador desde cada equipo", loc="left")
    ax.set_xlabel("Jornada")
    ax.set_ylabel("")
    ax.legend(handles=[Patch(color=VERDE, label="Victoria"), Patch(color=GRIS, label="Empate"),
                       Patch(color=ROJO, label="Derrota")],
              loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=3, frameon=False)
    fig.text(0.02, 0.01, "Orden por puntos/PJ. Desc. = descanso; Adm. = incomparecencia; Pend. = pendiente; ND = sin dato. * = marcador aportado por el equipo.", fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return fig


def local_visitante(pedrismo):
    """¿Qué resultados individuales hay detrás de las medias de local y visitante?"""
    condiciones = [c for c in ["Local", "Visitante"] if pedrismo["condicion"].eq(c).any()]
    fig, ax = plt.subplots(figsize=(11, 6))
    for x, condicion in enumerate(condiciones):
        datos = pedrismo.loc[pedrismo["condicion"].eq(condicion)]
        media = datos["diferencia_goles"].mean()
        ax.hlines(media, x - 0.12, x + 0.12, color=AZUL, linewidth=3)
        # Separar solo los resultados repetidos; la coordenada vertical no cambia.
        for diferencia, grupo in datos.groupby("diferencia_goles", sort=True):
            grupo = grupo.sort_values("jornada")
            offsets = np.linspace(-0.15, 0.15, len(grupo)) if len(grupo) > 1 else [0]
            for orden, (fila, offset) in enumerate(zip(grupo.itertuples(), offsets)):
                posicion = x + offset
                ax.scatter(posicion, diferencia, color=NARANJA, s=100, zorder=3)
                desplazamiento = (orden - (len(grupo) - 1) / 2) * 22
                ax.annotate(f"J{fila.jornada}  {NOMBRES.get(fila.rival, fila.rival)}",
                            (posicion, diferencia), xytext=(9, desplazamiento),
                            textcoords="offset points", va="center", fontsize=9,
                            arrowprops={"arrowstyle": "-", "color": GRIS} if len(grupo) > 1 else None,
                            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85, "pad": 1})
    etiquetas = [f"{c}\n{int(pedrismo['condicion'].eq(c).sum())} partidos" for c in condiciones]
    ax.set_xticks(range(len(condiciones)), etiquetas)
    ax.set_xlim(-0.45, len(condiciones) - 0.15)
    ax.axhline(0, color=GRIS, linestyle="--", linewidth=1)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.margins(y=0.17)
    ax.set_ylabel("Diferencia de goles (por encima de 0 = victoria)")
    ax.set_title("Local y visitante: los partidos detrás de la media", loc="left")
    ax.grid(axis="x", visible=False)
    ax.legend(handles=[Line2D([], [], marker="o", linestyle="", color=NARANJA, label="Un partido"),
                       Line2D([], [], color=AZUL, linewidth=3, label="Media de la condición")],
              frameon=False, loc="lower right", fontsize=9)
    fig.text(0.02, 0.01, "Comparación descriptiva: rivales y muestras distintos. " + _nota_resultados(pedrismo), fontsize=9)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    return fig


def perfil_tiro(pedrismo):
    """¿Cuánto se tira y qué parte va a puerta, frente al rival de cada partido?"""
    datos = pedrismo.sort_values("jornada").reset_index(drop=True)
    columnas = ["tiros_favor", "tiros_contra"]
    maximo = datos[columnas].max().max()
    maximo = 1 if pd.isna(maximo) else max(1, float(maximo))
    fig, ejes = plt.subplots(1, 2, figsize=(16, 6.5), sharex=True, sharey=True)
    procedencias = {
        "estimacion": "E", "simulado": "E", "video": "V", "recuerdo": "R",
        "no_disponible": "ND",
    }

    for ax, lado, titulo, color in zip(ejes, ["favor", "contra"], ["Pedrismo", "Rivales"], [NARANJA, AZUL]):
        for y, fila in datos.iterrows():
            total, puerta = fila[f"tiros_{lado}"], fila[f"tiros_puerta_{lado}"]
            if pd.isna(total) or pd.isna(puerta):
                ax.text(0, y, "ND", va="center", color=GRIS)
                continue
            assert 0 <= puerta <= total, "Desglose de tiros inconsistente."
            ax.barh(y, puerta, color=color, height=0.6)
            ax.barh(y, total - puerta, left=puerta, color=CLARO, height=0.6)
            origen_total = fila[f"origen_tiros_{lado}"]
            origen_puerta = fila[f"origen_tiros_puerta_{lado}"]
            origen = f"{procedencias.get(origen_total, 'ND')}/{procedencias.get(origen_puerta, 'ND')}"
            precision = f"{100 * puerta / total:.1f}%" if total else "ND"
            ax.text(total + 0.7, y, f"{int(puerta)}/{int(total)} ({precision}) {origen}", va="center", fontsize=9)
        ax.set_title(titulo, fontsize=14, loc="left")
        ax.set_xlabel("Número de tiros (misma escala en ambos paneles)")
        ax.set_xlim(0, maximo + max(5, maximo * 0.25))
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(axis="y", visible=False)
        ax.legend(handles=[Patch(color=color, label="A puerta"), Patch(color=CLARO, label="No a puerta")],
                  frameon=False, loc="lower right", bbox_to_anchor=(1, 1.02), ncol=2, fontsize=9)

    etiquetas = [f"J{f.jornada}  {NOMBRES.get(f.rival, f.rival)}" for f in datos.itertuples()]
    ejes[0].set_yticks(range(len(datos)), etiquetas)
    ejes[0].invert_yaxis()
    fig.suptitle("Volumen y precisión del tiro, por partido", x=0.02, ha="left", fontsize=17)
    fig.text(0.02, 0.065, "Fracción = a puerta / totales. No a puerta incluye fuera, postes y bloqueados.", fontsize=9)
    presentes = set(datos[[f"origen_tiros_{lado}" for lado in ["favor", "contra"]]
                          + [f"origen_tiros_puerta_{lado}" for lado in ["favor", "contra"]]].stack())
    leyenda = []
    if "recuerdo" in presentes:
        leyenda.append("R = recuerdo aproximado")
    if "video" in presentes:
        leyenda.append("V = vídeo revisado por el equipo")
    if presentes.intersection({"estimacion", "simulado"}):
        leyenda.append("E = estimación")
    fig.text(0.02, 0.03, "Origen total/a puerta: " + "; ".join(leyenda) + ".", fontsize=9)
    fig.tight_layout(rect=(0, 0.11, 1, 0.94))
    return fig


def localizacion_tiros_recibidos(defensa):
    """¿En qué encuentros predominan los tiros recibidos desde dentro del área?"""
    datos = defensa.sort_values("jornada").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(12, 6))
    maximo = datos["tiros_contra"].max()
    maximo = 1 if pd.isna(maximo) else max(1, float(maximo))
    for y, fila in datos.iterrows():
        dentro, fuera = fila["tiros_area_contra"], fila["tiros_fuera_area_contra"]
        if pd.isna(dentro) or pd.isna(fuera):
            total = fila["tiros_contra"]
            texto = "Zona pendiente" if pd.isna(total) else f"{int(total)} tiros · zona pendiente"
            ax.text(0, y, texto, va="center", color=GRIS)
            continue
        ax.barh(y, dentro, color=AZUL, height=0.6)
        ax.barh(y, fuera, left=dentro, color=CLARO, height=0.6)
        if dentro > 0:
            ax.text(dentro / 2, y, str(int(dentro)), color="white", ha="center", va="center")
        if fuera > 0:
            ax.text(dentro + fuera / 2, y, str(int(fuera)), ha="center", va="center")
        porcentaje = fila["porcentaje_area_contra"]
        etiqueta = "ND" if pd.isna(porcentaje) else f"{porcentaje:.0f}%"
        ax.text(dentro + fuera + 0.4, y, f"{int(dentro + fuera)} totales, {etiqueta} dentro", va="center", fontsize=9)
    etiquetas = [f"J{fila.jornada}  {NOMBRES.get(fila.rival, fila.rival)}" for fila in datos.itertuples()]
    ax.set_yticks(range(len(datos)), etiquetas)
    ax.set_ylim(len(datos) - 0.5, -0.5)
    ax.set_xlim(0, maximo + 7)
    ax.set_xlabel("Tiros recibidos")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_title("Localización de los tiros recibidos por partido", loc="left")
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[Patch(color=AZUL, label="Dentro del área"), Patch(color=CLARO, label="Fuera del área")],
              loc="lower right", frameon=False)
    origenes = set(datos[["origen_tiros_contra", "origen_tiros_area_contra"]].stack())
    if origenes == {"video"}:
        procedencia = "Registros de vídeo aportados por el equipo."
    else:
        nombres_origen = {"video": "vídeo", "recuerdo": "recuerdo aproximado", "no_disponible": "sin identificar"}
        fuentes = ", ".join(nombres_origen.get(origen, str(origen)) for origen in sorted(origenes))
        procedencia = f"Origen de los recuentos: {fuentes or 'sin identificar'}."
    fig.text(0.02, 0.025, procedencia + " La zona de tiro no equivale por sí sola a calidad de la ocasión.", fontsize=9)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    return fig


def goles_por_franja(resumen, cobertura):
    """Cuatro tramos iguales; solo partidos con registro temporal completo."""
    fig, ax = plt.subplots(figsize=(11, 5.5))
    completos = int(cobertura["registro_completo"].sum())
    if completos:
        ax.bar(range(4), resumen["goles_contra"].astype(float), color=AZUL, width=0.6)
        for x, valor in enumerate(resumen["goles_contra"]):
            ax.text(x, int(valor) + 0.05, str(int(valor)), ha="center", va="bottom")
        ax.set_ylim(0, max(2, int(resumen["goles_contra"].max()) + 1))
    else:
        ax.text(0.5, 0.5, "Sin partidos con registro temporal completo", transform=ax.transAxes, ha="center")
        ax.set_ylim(0, 2)
    etiquetas = [f"F{franja} · parte {fila.parte}\n{fila.intervalo}" for franja, fila in resumen.iterrows()]
    ax.set_xticks(range(4), etiquetas)
    ax.axvline(1.5, color=GRIS, linestyle="--", linewidth=1)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylabel("Goles recibidos")
    ax.set_title(f"Cuándo encajamos: {completos} de {len(cobertura)} partidos con registro completo", loc="left")
    ax.grid(axis="x", visible=False)
    fig.text(0.02, 0.025, "Franjas nominales de 12:30. Los partidos sin registrar quedan fuera; el gráfico no identifica causas como el cansancio.", fontsize=9)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    return fig
