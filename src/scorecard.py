"""Scorecard, veredictos y sensibilidad (PREREGISTRO, secciones 8 a 10).

Uso: python -m src.scorecard

Bloques sin datos (plantilla y coste) quedan fuera para todos y su peso se
reparte entre los demás, tal como dice la regla de datos ausentes.
"""
import numpy as np
import pandas as pd
from scipy.stats import norm

from src import config, rendimiento

PESOS = {"R": 30, "E": 20, "P": 20, "M": 15, "C": 10, "D": 5}   # en %, enteros
BLOQUES = list(PESOS)
MIN_DISPONIBLE = 65
CONCENTRACION = 50      # Dirichlet(50 x peso)
MIN_PARTIDOS, MIN_COBERTURA = rendimiento.MIN_PARTIDOS, rendimiento.MIN_COBERTURA


def cargar() -> pd.DataFrame:
    s = config.SALIDA
    r = pd.read_csv(s / "rendimiento.csv")
    r = r[r["grupo"] != "referencia"].set_index("entrenador")
    t = r[["grupo", "partidos", "cobertura_pct", "theta", "var_theta", "nota", "p_positivo",
           "theta_elo", "pts38_bruto", "pts38_ic_bajo", "pts38_ic_alto", "x"]].rename(
        columns={"nota": "R", "partidos": "partidos_R"})
    t = t.join(pd.read_csv(s / "estilo.csv", index_col=0)[["E"]])
    p = pd.read_csv(s / "permanencia.csv", index_col=0)
    l = pd.read_csv(s / "llegadas.csv", index_col=0)
    t = t.join(p[["temporadas_riesgo", "permanencias", "M1"]]).join(
        l[["llegadas", "M2", "error"]])
    t["M"] = t[["M1", "M2"]].mean(axis=1)
    t["D"] = pd.read_csv(config.MANUAL / "disponibilidad.csv", index_col=0)["nota_D"]
    t["P"] = np.nan   # sin fuente comparable
    t["C"] = np.nan   # sin cifras publicadas
    return t


def totales(notas: pd.DataFrame, pesos: np.ndarray) -> pd.Series:
    """Media ponderada de las notas disponibles de cada fila."""
    valores = notas[BLOQUES].to_numpy(float)
    w = np.where(np.isnan(valores), 0.0, pesos)
    return pd.Series((np.nan_to_num(valores) * w).sum(axis=1) / w.sum(axis=1), index=notas.index)


def peso_disponible(t: pd.DataFrame) -> pd.Series:
    return t[BLOQUES].notna().mul(pd.Series(PESOS)).sum(axis=1).astype(int)


def simular(t: pd.DataFrame) -> pd.DataFrame:
    """Total, intervalo y probabilidad de ser el mejor, con la incertidumbre medida."""
    rng = np.random.default_rng(config.SEMILLA)
    n = config.N_SIM
    total = np.full((n, len(t)), np.nan)
    pesos = np.array([PESOS[b] for b in BLOQUES], float)
    for j, (_, f) in enumerate(t.iterrows()):
        notas = {b: np.full(n, f[b]) for b in BLOQUES}
        notas["R"] = rendimiento.nota(rng.normal(f["theta"], np.sqrt(f["var_theta"]), n))
        m = []
        if not np.isnan(f["M1"]):
            k, r = f["permanencias"], f["temporadas_riesgo"]
            m.append(100 * rng.beta(k + 1, r - k + 1, n))
        if not np.isnan(f["M2"]):
            m.append(np.clip(f["M2"] + 100 * f["error"] * rng.standard_normal(n), 0, 100))
        notas["M"] = np.mean(m, axis=0) if m else np.full(n, np.nan)
        matriz = np.column_stack([notas[b] for b in BLOQUES])
        w = np.where(np.isnan(matriz), 0.0, pesos)
        total[:, j] = (np.nan_to_num(matriz) * w).sum(axis=1) / w.sum(axis=1)
    suficientes = t["suficiente"].to_numpy()
    mejor = np.zeros(len(t))
    sub = total[:, suficientes]
    ganador = sub.argmax(axis=1)
    mejor[suficientes] = np.bincount(ganador, minlength=sub.shape[1]) / n
    return pd.DataFrame({"total_ic_bajo": np.percentile(total, 2.5, axis=0),
                         "total_ic_alto": np.percentile(total, 97.5, axis=0),
                         "p_mejor": np.where(suficientes, mejor, np.nan)}, index=t.index)


def veredicto(f) -> str:
    if not f["suficiente"]:
        return "Sin datos suficientes"
    if f["total"] >= 60 and f["p_positivo"] >= 0.75 and f["p_mejor"] >= 0.12:
        return "Recomendado"
    if f["total"] >= 50 and f["p_positivo"] >= 0.50:
        return "Alternativa"
    return "No recomendado"


def confianza(f) -> str:
    mismo_signo = np.sign(f["theta"]) == np.sign(f["theta_elo"])
    if (f["partidos_R"] >= 100 and f["cobertura_pct"] >= 75 and f["disponible"] >= 90
            and mismo_signo):
        return "Alta"
    if f["partidos_R"] >= 60 and f["cobertura_pct"] >= 50 and f["disponible"] >= 70:
        return "Media"
    return "Baja"


def sensibilidad_pesos(t: pd.DataFrame) -> pd.Series:
    """Cuántas de las 10.000 combinaciones de pesos gana cada técnico."""
    rng = np.random.default_rng(config.SEMILLA)
    w = rng.dirichlet(CONCENTRACION * np.array(list(PESOS.values())) / 100, config.N_SIM)
    valores = t.loc[t["suficiente"], BLOQUES].to_numpy(float)
    disponible = ~np.isnan(valores)
    num = np.einsum("nb,cb->nc", w, np.nan_to_num(valores))
    den = np.einsum("nb,cb->nc", w, disponible.astype(float))
    ganador = (num / den).argmax(axis=1)
    cuenta = np.bincount(ganador, minlength=len(valores)) / config.N_SIM
    return pd.Series(cuenta, index=t.index[t["suficiente"]], name="gana_pct") * 100


def sin_bloque(t: pd.DataFrame) -> pd.DataFrame:
    """Ranking repetido quitando cada bloque (entre los que tienen datos suficientes)."""
    base = t[t["suficiente"]]
    filas = {}
    for quitado in [None] + BLOQUES:
        pesos = np.array([0 if b == quitado else PESOS[b] for b in BLOQUES], float)
        notas = base[BLOQUES].copy()
        # un técnico sin ningún bloque restante no se puede puntuar
        sin_nada = notas.drop(columns=[quitado] if quitado else []).isna().all(axis=1)
        tot = totales(notas, pesos).where(~sin_nada)
        filas[quitado or "ninguno"] = tot.rank(ascending=False, method="min")
    return pd.DataFrame(filas)


def main():
    t = cargar()
    t["disponible"] = peso_disponible(t)
    t["suficiente"] = ((t["partidos_R"] >= MIN_PARTIDOS) & (t["cobertura_pct"] >= MIN_COBERTURA)
                       & (t["disponible"] >= MIN_DISPONIBLE))
    t["total"] = totales(t, np.array(list(PESOS.values()), float))
    t = t.join(simular(t))
    t["veredicto"] = t.apply(veredicto, axis=1)
    t["confianza"] = t.apply(confianza, axis=1)
    t["ranking_global"] = t["total"].where(t["suficiente"]).rank(ascending=False, method="min")
    t["ranking_grupo"] = t.where(t["suficiente"]).groupby("grupo")["total"].rank(
        ascending=False, method="min")
    t["gana_pesos_pct"] = sensibilidad_pesos(t)
    t = t.sort_values(["suficiente", "total"], ascending=False)
    t.to_csv(config.SALIDA / "scorecard.csv")
    sin_bloque(t).to_csv(config.SALIDA / "sensibilidad_bloques.csv")

    cols = ["grupo", "R", "E", "M", "D", "disponible", "total", "total_ic_bajo",
            "total_ic_alto", "p_mejor", "gana_pesos_pct", "veredicto", "confianza"]
    print(t[cols].round(2).to_string())
    print("\nSin cada bloque (puesto):\n", sin_bloque(t).to_string())


if __name__ == "__main__":
    main()
