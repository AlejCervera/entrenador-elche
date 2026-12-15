"""Los cuatro gráficos, pensados para leerse en el móvil.

Uso: python -m src.graficos

Salida: figuras/1_rendimiento.png, 2_estilos.png, 3_scorecard.png, 4_sensibilidad.png
Paleta: slots 1 a 4 del palette validado (azul, naranja, aqua, amarillo) sobre fondo blanco.
"""
import matplotlib.pyplot as plt
import pandas as pd

from src import config

FIGURAS = config.RAIZ / "figuras"
AZUL, NARANJA, AQUA, AMARILLO = "#257de0", "#f47230", "#00b894", "#f2a600"
TEXTO, TEXTO_SEC, GRIS = "#191919", "#666666", "#e3e3e3"
FUENTE = "Fuente: Football-Data.co.uk y Wikipedia. Datos a 10/12/2026. Elaboración propia."
NOMBRES = {"Diego Martinez": "Diego Martínez", "Francisco Rodriguez": "Francisco Rodríguez",
           "Sebastian Beccacece": "Beccacece", "Luis Miguel Ramis": "Ramis",
           "Gaizka Garitano": "Garitano", "Manolo Gonzalez": "Manolo González",
           "Julian Calero": "Calero", "Marcelino Garcia Toral": "Marcelino",
           "Philippe Montanier": "Montanier", "Carlos Corberan": "Corberán",
           "Eduardo Coudet": "Coudet", "Eduardo Berizzo": "Berizzo*", "Rubi": "Rubi",
           "Ernesto Valverde": "Valverde", "Diego Dabove": "Dabove",
           "Juan Pablo Vojvoda": "Vojvoda", "Martin Anselmi": "Anselmi"}
BLOQUES = [("R", "Rendimiento", AZUL), ("E", "Estilo", NARANJA),
           ("M", "Permanencia y llegadas", AQUA), ("D", "Disponibilidad", AMARILLO)]


def estilo_base():
    plt.rcParams.update({
        "font.size": 14, "axes.titlesize": 19, "axes.titleweight": "bold",
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "axes.edgecolor": GRIS, "axes.labelcolor": TEXTO_SEC, "xtick.color": TEXTO_SEC,
        "ytick.color": TEXTO, "text.color": TEXTO, "axes.facecolor": "white",
        "figure.facecolor": "white", "axes.axisbelow": True})


def cerrar(fig, nombre, titulo, subtitulo):
    fig.text(0.04, 0.975, titulo, fontsize=19, fontweight="bold", va="top", ha="left")
    fig.text(0.04, 0.975 - 0.065 * (6.4 / fig.get_figheight()), subtitulo, fontsize=13,
             color=TEXTO_SEC, va="top", ha="left", wrap=True)
    fig.text(0.04, 0.012, FUENTE, fontsize=9.5, color=TEXTO_SEC, ha="left")
    FIGURAS.mkdir(exist_ok=True)
    fig.savefig(FIGURAS / nombre, dpi=200)
    plt.close(fig)


def rendimiento(t):
    d = t.sort_values("pts38_bruto")
    fig, ax = plt.subplots(figsize=(6.4, 8.6))
    fig.subplots_adjust(left=0.34, right=0.95, top=0.84, bottom=0.16)
    y = range(len(d))
    for yi, (n, f) in zip(y, d.iterrows()):
        ax.plot([f.pts38_ic_bajo, f.pts38_ic_alto], [yi, yi], color="#9c9c9c", lw=2,
                solid_capstyle="round")
        sin = n == "Eduardo Berizzo"
        ax.plot(f.pts38_bruto, yi, "o", ms=10, mfc="white" if sin else AZUL,
                mec="white" if not sin else AZUL, mew=2 if not sin else 2)
    ax.axvline(0, color=TEXTO_SEC, lw=1.5, ls=(0, (6, 4)), zorder=0)
    mu = 38 * t["theta"].iloc[0]
    ax.axvline(mu, color=AZUL, lw=1.5, ls=(0, (6, 4)), zorder=0)
    ax.set_yticks(list(y), [NOMBRES[n] for n in d.index])
    ax.set_xlim(-10.5, 11.5)
    ax.set_xticks([-10, -5, 0, 5, 10], ["−10", "−5", "0", "+5", "+10"])
    ax.grid(axis="x", color=GRIS, lw=1)
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(-0.7, len(d) + 0.9)
    ax.text(-0.2, len(d) - 0.1, "lo\nesperado", fontsize=11, color=TEXTO_SEC, ha="right", va="center")
    ax.text(mu + 0.3, len(d) - 0.1, f"tras corregir\nel azar: +{mu:.1f}".replace(".", ","), fontsize=11,
            color=AZUL, ha="left", va="center")
    ax.set_xlabel("Puntos de más por cada 38 partidos (IC 95 %)", fontsize=13, labelpad=8)
    fig.text(0.04, 0.062, "Al corregir el azar, todos valen lo mismo.\n"
             "* Solo el 42 % de su carrera está en los datos.", fontsize=11.5,
             color=TEXTO_SEC, va="center")
    cerrar(fig, "1_rendimiento.png", "Nadie supera al mercado con claridad",
           "Puntos reales menos esperados según las cuotas, sin corregir el azar")


def estilos(mapa):
    m = mapa[mapa["tipo"] == "entrenador"]
    m = m[m.index != "Martin Anselmi"]
    obj = mapa[mapa["tipo"] == "objetivo"]
    fig, ax = plt.subplots(figsize=(6.4, 7.4))
    fig.subplots_adjust(left=0.09, right=0.96, top=0.85, bottom=0.17)
    ax.axhline(0, color=GRIS, lw=1, zorder=0)
    ax.axvline(0, color=GRIS, lw=1, zorder=0)
    desplazar = {"Garitano": (10, -16), "Ramis": (8, -14), "Diego Martínez": (-8, 10),
                 "Coudet": (8, 4), "Montanier": (8, -14), "Marcelino": (-8, -16),
                 "F. Rodríguez": (10, 8), "Manolo González": (4, -20),
                 "Calero": (8, 4), "Corberán": (8, -12), "Valverde": (-8, -14), "Berizzo*": (10, 8),
                 "Rubi": (8, 4), "Beccacece": (-8, 8)}
    for n, f in m.iterrows():
        nombre = NOMBRES[n].replace("Francisco Rodríguez", "F. Rodríguez")
        ax.plot(f.pc1, f.pc2, "o", ms=10, color=AZUL, mec="white", mew=2, zorder=3)
        dx, dy = desplazar.get(nombre, (8, 4))
        ax.annotate(nombre, (f.pc1, f.pc2), xytext=(dx, dy), textcoords="offset points",
                    fontsize=11.5, ha="left" if dx > 0 else "right")
    for n, f in obj.iterrows():
        ax.plot(f.pc1, f.pc2, "D", ms=13, color=NARANJA, mec="white", mew=2, zorder=4)
        ax.annotate(n.replace("actual", "hoy").replace("plantilla", "2025-26"),
                    (f.pc1, f.pc2), xytext=(9, -18 if "actual" in n else 14),
                    textcoords="offset points", fontsize=12.5, fontweight="bold")
    ax.set_xlabel("← ceden tiros          dominan en tiros y córners →", fontsize=12)
    ax.set_ylabel("↑ más faltas", fontsize=12)
    ax.tick_params(length=0, labelleft=False, labelbottom=False)
    fig.text(0.04, 0.085, "Cada punto es el perfil medio del técnico, comparado con su liga.\n"
             "◆ Elche (naranja): más cerca = menos transición.", fontsize=11.5,
             color=TEXTO_SEC, va="center")
    cerrar(fig, "2_estilos.png", "Qué técnicos juegan como el Elche",
           "Mapa de estilos: tiros, córners y faltas frente a su liga")


def scorecard(t):
    d = t[t["suficiente"]].copy()
    d["veredicto"] = pd.Categorical(d["veredicto"],
                                    ["Recomendado", "Alternativa", "No recomendado"], ordered=True)
    d = d.sort_values(["veredicto", "total"], ascending=[True, False])
    fig, ax = plt.subplots(figsize=(6.4, 8.8))
    fig.subplots_adjust(left=0.33, right=0.93, top=0.80, bottom=0.17)
    filas, y, previo, cabeceras = [], 0, None, []
    for n, f in d.iterrows():
        if f.veredicto != previo:
            y += 0.8 if previo else 0
            cabeceras.append((y, f.veredicto))
            y += 1.1
            previo = f.veredicto
        filas.append((y, n, f))
        y += 1
    y_final = y
    for y, n, f in filas:
        disp = f.disponible
        izq = 0
        for clave, _, color in BLOQUES:
            peso = {"R": 30, "E": 20, "M": 15, "D": 5}[clave]
            ancho = peso / disp * f[clave]
            ax.barh(y, ancho - 0.3, left=izq, height=0.62, color=color)
            if ancho > 9:
                ax.text(izq + ancho / 2, y, f"{ancho:.0f}", ha="center", va="center", fontsize=10.5,
                        color="white" if clave == "R" else TEXTO)
            izq += ancho
        ax.text(izq + 1, y, f"{f.total:.0f}", va="center", fontsize=13, fontweight="bold")
    for yc, v in cabeceras:
        ax.text(0, yc - 0.15, v, fontsize=13, fontweight="bold", color=TEXTO_SEC, va="bottom")
    ax.set_yticks([y for y, _, _ in filas], [NOMBRES[n] for _, n, _ in filas])
    ax.set_ylim(y_final - 0.2, -1.0)
    ax.set_xlim(0, 80)
    ax.set_xticks([0, 20, 40, 60, 80])
    ax.grid(axis="x", color=GRIS, lw=1)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Nota total (0 a 100): lo que aporta cada bloque", fontsize=12.5, labelpad=6)
    for i, (_, nombre, color) in enumerate(BLOQUES):
        fig.patches.append(plt.Rectangle((0.04 + (i % 2) * 0.46, 0.862 - (i // 2) * 0.03), 0.025,
                                         0.017, transform=fig.transFigure, color=color))
        fig.text(0.075 + (i % 2) * 0.46, 0.8705 - (i // 2) * 0.03, nombre, fontsize=12,
                 va="center")
    excl = ", ".join(NOMBRES[n].rstrip("*") for n in t.index[~t["suficiente"]])
    fig.text(0.04, 0.055, f"Sin datos suficientes (no puntúan): {excl}.\n"
             "Plantilla y coste no se han podido medir.", fontsize=11, color=TEXTO_SEC, va="center")
    cerrar(fig, "3_scorecard.png", "El scorecard no da un ganador",
           "Nota por bloques. Los intervalos de los tres primeros se solapan")


def sensibilidad(t):
    d = t[t["suficiente"]].copy()
    d["p_mejor"] *= 100
    d = d[(d["p_mejor"] >= 0.5) | (d["gana_pesos_pct"] >= 0.5)]
    d = d.sort_values(["gana_pesos_pct", "p_mejor"])
    fig, ax = plt.subplots(figsize=(6.4, 6.6))
    fig.subplots_adjust(left=0.34, right=0.93, top=0.74, bottom=0.22)
    for i, (n, f) in enumerate(d.iterrows()):
        ax.barh(i + 0.20, f.gana_pesos_pct, height=0.34, color=AZUL)
        ax.barh(i - 0.20, f.p_mejor, height=0.34, color=NARANJA)
        for valor, dy in ((f.gana_pesos_pct, 0.20), (f.p_mejor, -0.20)):
            ax.text(valor + 1.2, i + dy, f"{valor:.0f} %", va="center", fontsize=11.5)
    ax.set_yticks(range(len(d)), [NOMBRES[n] for n in d.index])
    ax.set_xlim(0, 80)
    ax.set_xticks([0, 20, 40, 60, 80], ["0", "20", "40", "60", "80"])
    ax.grid(axis="x", color=GRIS, lw=1)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("% de las 10.000 repeticiones en que queda primero", fontsize=12, labelpad=8)
    for i, (color, texto) in enumerate([(AZUL, "Cambiando los pesos"),
                                        (NARANJA, "Simulando la incertidumbre")]):
        fig.patches.append(plt.Rectangle((0.04, 0.835 - i * 0.04), 0.025, 0.02,
                                         transform=fig.transFigure, color=color))
        fig.text(0.075, 0.845 - i * 0.04, texto, fontsize=12.5, va="center")
    fig.text(0.04, 0.09, "Los pesos mueven la clasificación entre Martínez y Garitano.\n"
             "Sin el bloque de estilo, el primero sería Calero.", fontsize=11.5,
             color=TEXTO_SEC, va="center")
    cerrar(fig, "4_sensibilidad.png", "¿Quién gana si cambian las reglas?",
           "Con datos distintos o pesos distintos, el primero no es estable")


def main():
    estilo_base()
    t = pd.read_csv(config.SALIDA / "scorecard.csv", index_col=0)
    rendimiento(t)
    estilos(pd.read_csv(config.SALIDA / "estilo_mapa.csv", index_col=0))
    scorecard(t)
    sensibilidad(t)
    print("Gráficos en", FIGURAS.relative_to(config.RAIZ))


if __name__ == "__main__":
    main()
