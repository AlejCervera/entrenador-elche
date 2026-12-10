"""¿Qué entrenador ha rendido por encima de lo que esperaba el mercado?

Uso:   pip install pandas numpy matplotlib
       python elche_entrenadores.py
Datos: https://www.football-data.co.uk (resultados y cuotas)
Salida: carpeta salida/ (3 gráficos PNG y 2 CSV)
"""
# %% Configuración
import difflib
import io
import urllib.request
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = "https://www.football-data.co.uk"
DATOS, SALIDA = Path("datos"), Path("salida")
N_BOOT, SEMILLA, MIN_PARTIDOS = 10_000, 42, 15
NUEVAS = {"ARG", "BRA", "MEX"}   # ligas con un único CSV para todos los años

# (entrenador, liga, equipo según Football-Data, desde, hasta)
# FECHAS APROXIMADAS: contrástalas con el comunicado de cada club antes de publicar.
ETAPAS = [
    ("Coudet", "ARG", "Rosario Central", "2015-01-01", "2016-12-31"),
    ("Coudet", "MEX", "Club Tijuana", "2017-06-01", "2017-10-31"),
    ("Coudet", "ARG", "Racing Club", "2018-01-01", "2019-12-15"),
    ("Coudet", "BRA", "Internacional", "2020-01-01", "2020-11-10"),
    ("Coudet", "SP1", "Celta", "2020-11-12", "2022-11-02"),
    ("Coudet", "BRA", "Atletico-MG", "2023-01-01", "2023-06-12"),
    ("Coudet", "BRA", "Internacional", "2023-07-19", "2024-07-10"),
    ("Coudet", "SP1", "Alaves", "2024-12-02", "2026-03-02"),
    ("Berizzo", "SP1", "Celta", "2014-07-01", "2017-05-31"),
    ("Berizzo", "SP1", "Sevilla", "2017-07-01", "2017-12-22"),
    ("Berizzo", "SP1", "Ath Bilbao", "2018-07-01", "2018-12-04"),
    ("Berizzo", "MEX", "Club Leon", "2024-09-07", "2025-09-27"),
    ("Rubi", "SP2", "Girona", "2012-07-01", "2013-06-30"),
    ("Rubi", "SP2", "Valladolid", "2014-07-01", "2015-06-30"),
    ("Rubi", "SP1", "Levante", "2015-10-26", "2016-06-30"),
    ("Rubi", "SP1", "Sp Gijon", "2017-01-17", "2017-06-30"),
    ("Rubi", "SP2", "Huesca", "2017-07-01", "2018-06-30"),
    ("Rubi", "SP1", "Espanol", "2018-07-01", "2019-06-30"),
    ("Rubi", "SP1", "Betis", "2019-07-01", "2020-06-21"),
    ("Rubi", "SP2", "Almeria", "2021-04-28", "2022-06-30"),
    ("Rubi", "SP1", "Almeria", "2022-07-01", "2023-06-30"),
    ("Rubi", "SP2", "Almeria", "2024-07-01", "2026-06-30"),
    ("Montanier", "SP1", "Sociedad", "2011-07-01", "2013-06-30"),
    ("Montanier", "F1", "Rennes", "2013-07-01", "2016-01-19"),
    ("Montanier", "E1", "Nott'm Forest", "2016-07-01", "2017-01-14"),
    ("Montanier", "F2", "Lens", "2018-07-01", "2020-02-25"),
    ("Montanier", "B1", "Standard", "2020-07-01", "2020-12-28"),
    ("Montanier", "F2", "Toulouse", "2021-07-01", "2022-06-30"),
    ("Montanier", "F1", "Toulouse", "2022-07-01", "2023-06-30"),
    ("Montanier", "F2", "St Etienne", "2026-02-01", "2026-06-30"),
    ("Anselmi (referencia)", "SP1", "Elche", "2026-07-01", "2026-12-06"),
]
# Cuotas 1X2 por orden de preferencia: cierre Pinnacle, cierre medio, media previa
CUOTAS = [("PSCH", "PSCD", "PSCA"), ("AvgCH", "AvgCD", "AvgCA"),
          ("BbAvH", "BbAvD", "BbAvA"), ("AvgH", "AvgD", "AvgA"),
          ("B365H", "B365D", "B365A")]


# %% Extracción
def descargar(url: str, destino: Path) -> pd.DataFrame:
    """Descarga una vez y reutiliza la copia local."""
    if not destino.exists():
        pet = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(pet, timeout=60) as r:
            contenido = r.read()
        destino.parent.mkdir(exist_ok=True)
        destino.write_bytes(contenido)
    crudo = destino.read_bytes()
    try:
        texto = crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = crudo.decode("latin-1")
    return pd.read_csv(io.StringIO(texto), on_bad_lines="skip")


def temporadas(desde: str, hasta: str):
    """Códigos '1415', '1516'... de las temporadas europeas que toca una etapa."""
    d, h = pd.Timestamp(desde), pd.Timestamp(hasta)
    ini = d.year if d.month >= 7 else d.year - 1
    fin = h.year if h.month >= 7 else h.year - 1
    return [f"{a % 100:02d}{(a + 1) % 100:02d}" for a in range(ini, fin + 1)]


def cargar_liga(liga: str, desde: str, hasta: str) -> pd.DataFrame:
    if liga in NUEVAS:
        df = descargar(f"{BASE}/new/{liga}.csv", DATOS / f"{liga}.csv")
        df = df.rename(columns={"Home": "HomeTeam", "Away": "AwayTeam",
                                "HG": "FTHG", "AG": "FTAG"})
    else:
        df = pd.concat([descargar(f"{BASE}/mmz4281/{t}/{liga}.csv",
                                  DATOS / f"{liga}_{t}.csv")
                        for t in temporadas(desde, hasta)], ignore_index=True)
    df["Fecha"] = pd.to_datetime(df["Date"], dayfirst=True, format="mixed", errors="coerce")
    return df.dropna(subset=["Fecha", "HomeTeam", "AwayTeam", "FTHG", "FTAG"])


# %% Transformación: puntos reales y esperados
def probabilidades(fila: pd.Series):
    """Probabilidades 1X2 implícitas, quitando el margen de la casa."""
    for cols in CUOTAS:
        o = pd.to_numeric(fila.reindex(cols), errors="coerce").to_numpy(dtype=float)
        if np.all(np.isfinite(o)) and np.all(o > 1):
            inv = 1 / o
            return inv / inv.sum(), cols[0]
    return None, None


def partidos_de_etapa(entrenador, liga, equipo, desde, hasta) -> pd.DataFrame:
    df = cargar_liga(liga, desde, hasta)
    equipos = sorted(set(df["HomeTeam"]) | set(df["AwayTeam"]))
    if equipo not in equipos:
        print(f"AVISO {entrenador}: '{equipo}' no está en {liga}. "
              f"¿Será {difflib.get_close_matches(equipo, equipos, 3, 0.4)}?")
        return pd.DataFrame()
    df = df[df["Fecha"].between(desde, hasta)
            & ((df["HomeTeam"] == equipo) | (df["AwayTeam"] == equipo))]
    filas = []
    for _, f in df.sort_values("Fecha").iterrows():
        p, fuente = probabilidades(f)
        if p is None:
            continue
        local = f["HomeTeam"] == equipo
        gf, gc = (f["FTHG"], f["FTAG"]) if local else (f["FTAG"], f["FTHG"])
        p_gana, p_empata = (p[0] if local else p[2]), p[1]
        puntos = 3 if gf > gc else int(gf == gc)
        esperados = 3 * p_gana + p_empata
        filas.append((entrenador, equipo, liga, f["Fecha"], puntos, esperados,
                      puntos - esperados, fuente))
    return pd.DataFrame(filas, columns=["entrenador", "equipo", "liga", "fecha",
                                        "puntos", "esperados", "dif", "cuota"])


# %% Estadística: intervalo bootstrap
def intervalo(dif: np.ndarray, rng) -> tuple:
    medias = rng.choice(dif, size=(N_BOOT, len(dif)), replace=True).mean(axis=1)
    return tuple(np.percentile(medias, [2.5, 97.5]))


def resumir(partidos: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEMILLA)
    filas = []
    for nombre, g in partidos.groupby("entrenador"):
        if len(g) < MIN_PARTIDOS:
            print(f"AVISO {nombre}: solo {len(g)} partidos, se excluye")
            continue
        bajo, alto = intervalo(g["dif"].to_numpy(), rng)
        filas.append({"entrenador": nombre, "partidos": len(g),
                      "ppp": g["puntos"].mean(), "ppp_esperados": g["esperados"].mean(),
                      "extra_38": 38 * g["dif"].mean(),
                      "ic_bajo": 38 * bajo, "ic_alto": 38 * alto})
    return pd.DataFrame(filas).sort_values("extra_38").reset_index(drop=True)


# %% Gráficos (pensados para leerse en el móvil)
def guardar(fig, nombre):
    fig.text(0.01, 0.01, "Fuente: Football-Data.co.uk. Solo liga. Elaboración propia.",
             fontsize=9, color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(SALIDA / nombre, dpi=200)
    plt.close(fig)


def graficos(partidos, resumen):
    plt.rcParams.update({"font.size": 12, "axes.spines.top": False,
                         "axes.spines.right": False})
    # 1. Rendimiento con incertidumbre
    fig, ax = plt.subplots(figsize=(8, 6))
    y = np.arange(len(resumen))
    ax.errorbar(resumen["extra_38"], y,
                xerr=[resumen["extra_38"] - resumen["ic_bajo"],
                      resumen["ic_alto"] - resumen["extra_38"]],
                fmt="o", color="#00703c", ecolor="#999", capsize=4, markersize=9)
    ax.axvline(0, color="black", lw=1, ls="--")
    ax.set_yticks(y, [f"{n} ({p})" for n, p in zip(resumen["entrenador"], resumen["partidos"])])
    ax.set_xlabel("Puntos sobre lo esperado cada 38 partidos (IC 95 %)")
    ax.set_title("¿Quién rinde por encima del mercado?", loc="left", weight="bold")
    guardar(fig, "1_rendimiento.png")

    # 2. Trayectoria acumulada
    fig, ax = plt.subplots(figsize=(8, 6))
    for nombre, g in partidos.groupby("entrenador"):
        acum = g.sort_values("fecha")["dif"].cumsum()
        ax.plot(range(1, len(g) + 1), acum, lw=2, label=nombre)
    ax.axhline(0, color="black", lw=1, ls="--")
    ax.set_xlabel("Partidos dirigidos")
    ax.set_ylabel("Puntos reales menos esperados (acumulado)")
    ax.set_title("La trayectoria importa más que la foto", loc="left", weight="bold")
    ax.legend(frameon=False)
    guardar(fig, "2_trayectoria.png")

    # 3. Detalle por etapa
    et = partidos.groupby(["entrenador", "equipo", "liga"])["dif"].agg(["mean", "size"])
    et = et[et["size"] >= MIN_PARTIDOS].reset_index().sort_values("mean")
    fig, ax = plt.subplots(figsize=(8, max(6, 0.32 * len(et))))
    etiquetas = et["entrenador"] + " · " + et["equipo"] + " (" + et["liga"] + ")"
    ax.barh(etiquetas, 38 * et["mean"],
            color=np.where(et["mean"] >= 0, "#00703c", "#b03a2e"))
    ax.axvline(0, color="black", lw=1)
    ax.set_xlabel("Puntos sobre lo esperado cada 38 partidos")
    ax.set_title("No todas las etapas cuentan la misma historia", loc="left", weight="bold")
    ax.tick_params(axis="y", labelsize=9)
    guardar(fig, "3_etapas.png")


# %% Ejecución
def main():
    SALIDA.mkdir(exist_ok=True)
    trozos = []
    for etapa in ETAPAS:
        try:
            t = partidos_de_etapa(*etapa)
        except Exception as e:   # una etapa fallida no tumba el resto, pero se avisa
            print(f"ERROR en {etapa[:3]}: {e}")
            continue
        print(f"{etapa[0]:22s} {etapa[2]:16s} {len(t):4d} partidos")
        trozos.append(t)
    trozos = [t for t in trozos if len(t)]
    if not trozos:
        raise SystemExit("No se ha cargado ningún partido. Revisa la conexión.")
    partidos = pd.concat(trozos, ignore_index=True)
    resumen = resumir(partidos)
    partidos.to_csv(SALIDA / "partidos.csv", index=False)
    resumen.to_csv(SALIDA / "resumen.csv", index=False)
    graficos(partidos, resumen)
    print("\n", resumen.round(2).to_string(index=False))
    print("\nCuotas usadas:\n", partidos["cuota"].value_counts().to_string())


if __name__ == "__main__":
    main()