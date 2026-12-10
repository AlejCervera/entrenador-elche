"""Bloque R: puntos reales frente a esperados, con contracción.

Uso: python -m src.rendimiento
"""
import sqlite3

import numpy as np
import pandas as pd
from scipy.stats import norm

from src import config, elo, poblacion

MIN_PARTIDOS_POBLACION = 10
MIN_PARTIDOS = 38        # por debajo: "Sin datos suficientes"
MIN_COBERTURA = 50


def bootstrap_bloques(d: np.ndarray, bloques: np.ndarray, rng) -> np.ndarray:
    """Medias remuestreando bloques enteros (equipo-temporada) con reemplazo."""
    _, codigo = np.unique(bloques, return_inverse=True)
    sumas = np.bincount(codigo, weights=d)
    tamanos = np.bincount(codigo)
    elegidos = rng.integers(len(sumas), size=(config.N_SIM, len(sumas)))
    return sumas[elegidos].sum(axis=1) / tamanos[elegidos].sum(axis=1)


def resumir(grupos, sigma2: float) -> pd.DataFrame:
    """Media, varianza e intervalo de cada grupo (técnico o etapa).

    La varianza es la mayor entre la del bootstrap y sigma²/n, para que quien
    tiene pocos bloques no parezca más preciso de lo que es.
    """
    rng = np.random.default_rng(config.SEMILLA)
    filas = []
    for nombre, g in grupos:
        medias = bootstrap_bloques(g["d"].to_numpy(), g["bloque"].to_numpy(), rng)
        bajo, alto = np.percentile(medias, [2.5, 97.5])
        filas.append({"nombre": nombre, "partidos": len(g),
                      "bloques": g["bloque"].nunique(), "x": g["d"].mean(),
                      "s2": max(medias.var(), sigma2 / len(g)),
                      "ic_bajo": bajo, "ic_alto": alto})
    return pd.DataFrame(filas)


def dersimonian_laird(x: np.ndarray, s2: np.ndarray) -> tuple[float, float]:
    """Media (mu) y varianza real entre entrenadores (tau²)."""
    w = 1 / s2
    media_fija = (w * x).sum() / w.sum()
    q = (w * (x - media_fija) ** 2).sum()
    tau2 = max(0.0, (q - (len(x) - 1)) / (w.sum() - (w ** 2).sum() / w.sum()))
    w_total = 1 / (s2 + tau2)
    return float((w_total * x).sum() / w_total.sum()), float(tau2)


def contraer(x, s2, mu: float, tau2: float):
    """Bayes empírico: acerca cada media a mu, más cuanto más ruido tiene."""
    b = tau2 / (tau2 + s2)
    return mu + b * (x - mu), b * s2


def nota(theta):
    """-10 puntos por 38 partidos = 0; lo esperado = 50; +10 = 100."""
    return np.clip(50 + 50 * (38 * theta) / 10, 0, 100)


def probabilidad_mejor(media: np.ndarray, varianza: np.ndarray) -> np.ndarray:
    """Fracción de simulaciones en que cada uno queda primero.

    Los empates se reparten a partes iguales (importa cuando tau² = 0 y todos
    tienen exactamente la misma distribución).
    """
    rng = np.random.default_rng(config.SEMILLA)
    muestras = rng.normal(media, np.sqrt(varianza), size=(config.N_SIM, len(media)))
    gana = muestras == muestras.max(axis=1, keepdims=True)
    return (gana / gana.sum(axis=1, keepdims=True)).mean(axis=0)


# EXPLORATORIO (no estaba en el prerregistro): desviaciones típicas supuestas
# del efecto real de un entrenador, en puntos por 38 partidos.
TAU_SUPUESTAS = [1.5, 3.0, 5.0]


def exploratorio_tau(r: pd.DataFrame, mu: float) -> pd.DataFrame:
    """Qué saldría SI los entrenadores se diferenciaran de verdad."""
    compiten = r[r["suficiente"] & (r["grupo"] != "referencia")]
    filas = []
    for desviacion in TAU_SUPUESTAS:
        theta, var = contraer(compiten["x"], compiten["s2"], mu, (desviacion / 38) ** 2)
        mejor = probabilidad_mejor(theta.to_numpy(), var.to_numpy())
        filas.append(pd.DataFrame({
            "tau_supuesta_pts38": desviacion, "entrenador": compiten["entrenador"],
            "pts38": 38 * theta, "p_positivo": norm.cdf(theta / np.sqrt(var)),
            "p_mejor": mejor}))
    return pd.concat(filas).sort_values(["tau_supuesta_pts38", "p_mejor"],
                                        ascending=[True, False])


def analizar(candidatos: pd.DataFrame, referencia: pd.DataFrame, sigma2: float):
    """candidatos y referencia: filas partido con columnas quien, d, bloque."""
    pob = resumir(referencia.groupby("quien"), sigma2)
    pob = pob[pob["partidos"] >= MIN_PARTIDOS_POBLACION]
    mu, tau2 = dersimonian_laird(pob["x"].to_numpy(), pob["s2"].to_numpy())
    r = resumir(candidatos.groupby("quien"), sigma2)
    r["theta"], r["var_theta"] = contraer(r["x"], r["s2"], mu, tau2)
    return r, {"mu": mu, "tau2": tau2, "etapas_referencia": len(pob)}


def main():
    conexion = sqlite3.connect(config.BD)
    partidos = pd.read_sql("SELECT * FROM partidos", conexion)
    equipo = pd.read_sql("SELECT * FROM partidos_equipo", conexion)
    tecnico = pd.read_sql("SELECT * FROM partidos_tecnico", conexion)
    desglose = pd.read_sql((config.RAIZ / "src" / "desglose.sql").read_text(encoding="utf-8"),
                           conexion)
    conexion.close()
    desglose.to_csv(config.SALIDA / "desglose.csv", index=False)

    # Puntos esperados según el Elo, para cada equipo y partido
    p_elo = elo.expectativas_elo(partidos).set_index("id")
    for tabla in (equipo, tecnico):
        victoria = np.where(tabla["en_casa"] == 1, tabla["id"].map(p_elo["p_local"]),
                            tabla["id"].map(p_elo["p_visitante"]))
        tabla["d_elo"] = tabla["puntos"] - (3 * victoria + tabla["id"].map(p_elo["p_empate"]))

    referencia = equipo[equipo["liga"].isin(["SP1", "SP2"])
                        & equipo["temporada"].between(poblacion.PRIMERA, poblacion.ULTIMA)].copy()
    referencia["quien"] = poblacion.asignar_etapas(referencia, poblacion.cambios_por_equipo())

    resultados = {}
    for expectativa, columna in (("cuotas", "d"), ("elo", "d_elo")):
        def preparar(tabla, quien):
            t = tabla.dropna(subset=[columna])
            return pd.DataFrame({"quien": t[quien], "d": t[columna],
                                 "bloque": t["equipo"] + " " + t["temporada"]})
        resultados[expectativa] = analizar(
            preparar(tecnico, "entrenador"), preparar(referencia, "quien"),
            equipo[columna].var())

    r, ajuste = resultados["cuotas"]
    r_elo, ajuste_elo = resultados["elo"]
    cobertura = pd.read_csv(config.SALIDA / "cobertura.csv")
    r = r.rename(columns={"nombre": "entrenador"}).merge(
        cobertura[["entrenador", "grupo", "cobertura_pct"]], on="entrenador")
    r = r.merge(r_elo[["nombre", "partidos", "x", "theta"]].rename(columns={
        "nombre": "entrenador", "partidos": "partidos_elo",
        "x": "x_elo", "theta": "theta_elo"}), on="entrenador")

    r["nota"] = nota(r["theta"])
    r["p_positivo"] = norm.cdf(r["theta"] / np.sqrt(r["var_theta"]))
    r["suficiente"] = ((r["partidos"] >= MIN_PARTIDOS)
                       & (r["cobertura_pct"] >= MIN_COBERTURA))
    compite = r["suficiente"] & (r["grupo"] != "referencia")
    r["p_mejor"] = np.nan
    r.loc[compite, "p_mejor"] = probabilidad_mejor(
        r.loc[compite, "theta"].to_numpy(), r.loc[compite, "var_theta"].to_numpy())

    # En puntos por temporada de 38 partidos, que se entiende mejor
    for nombre, columna in (("pts38_bruto", "x"), ("pts38", "theta"),
                            ("pts38_ic_bajo", "ic_bajo"), ("pts38_ic_alto", "ic_alto"),
                            ("pts38_elo", "theta_elo"), ("pts38_bruto_elo", "x_elo")):
        r[nombre] = 38 * r[columna]

    r = r.sort_values("theta", ascending=False)
    r.to_csv(config.SALIDA / "rendimiento.csv", index=False)

    evaluados = r[r["grupo"] != "referencia"]
    # Con tau² = 0 todos empatan y la correlación prerregistrada no existe
    spearman = (evaluados["theta"].corr(evaluados["theta_elo"], method="spearman")
                if ajuste["tau2"] > 0 and ajuste_elo["tau2"] > 0 else np.nan)
    resumen = pd.DataFrame([
        {"expectativa": "cuotas", **ajuste}, {"expectativa": "elo", **ajuste_elo}])
    resumen["spearman_cuotas_elo"] = spearman
    resumen["exploratorio_spearman_sin_contraer"] = evaluados["x"].corr(
        evaluados["x_elo"], method="spearman")
    exploratorio_tau(r, ajuste["mu"]).to_csv(
        config.SALIDA / "exploratorio_tau.csv", index=False)
    resumen.to_csv(config.SALIDA / "rendimiento_ajuste.csv", index=False)

    columnas = ["entrenador", "grupo", "partidos", "pts38_bruto", "pts38_ic_bajo",
                "pts38_ic_alto", "pts38_bruto_elo", "nota", "p_mejor"]
    print(r.sort_values("x", ascending=False)[columnas].round(2).to_string(index=False))
    print()
    print(resumen.T.to_string())


if __name__ == "__main__":
    main()
