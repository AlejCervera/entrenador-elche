"""Segunda expectativa, independiente de las cuotas: un Elo propio.

Parámetros de PREREGISTRO, sección 2. Cada partido se predice solo con
información anterior a él.
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

K, VENTAJA_LOCAL, INICIO, ASCENDIDO = 20, 60, 1500.0, 1400.0
REGRESION = 1 / 3
CALENTAMIENTO = 2   # temporadas sin predicción
# Divisiones superiores disponibles, para reconocer a los que bajan
SUPERIOR = {"SP2": "SP1", "F2": "F1"}


def diferencias_elo(liga: pd.DataFrame, equipos_arriba: dict) -> pd.DataFrame:
    """Diferencia de Elo (local + ventaja - visitante) antes de cada partido.

    liga: partidos de una sola liga. equipos_arriba: {temporada: equipos de la
    división superior en esa temporada}. Quien baja de ella entra con 1500;
    cualquier otro recién llegado, con 1400.
    """
    orden = liga.groupby("temporada")["fecha"].min().sort_values().index
    rating, anteriores, filas = {}, None, []
    for n, temporada in enumerate(orden):
        t = liga[liga["temporada"] == temporada].sort_values(["fecha", "id"])
        equipos = set(t["local"]) | set(t["visitante"])
        if anteriores is not None:
            bajan = equipos_arriba.get(orden[n - 1], set())
            for equipo in equipos:
                if equipo in anteriores:
                    rating[equipo] = INICIO + (rating[equipo] - INICIO) * (1 - REGRESION)
                else:
                    rating[equipo] = INICIO if equipo in bajan else ASCENDIDO
        for p in t.itertuples():
            local = rating.setdefault(p.local, INICIO)
            visitante = rating.setdefault(p.visitante, INICIO)
            diferencia = local + VENTAJA_LOCAL - visitante
            resultado = np.sign(p.goles_local - p.goles_visitante)   # -1, 0, 1
            filas.append((p.id, temporada, n, diferencia, int(resultado)))
            ajuste = K * ((resultado + 1) / 2 - 1 / (1 + 10 ** (-diferencia / 400)))
            rating[p.local] = local + ajuste
            rating[p.visitante] = visitante - ajuste
        anteriores = equipos
    return pd.DataFrame(filas, columns=["id", "temporada", "orden", "diferencia", "resultado"])


def probabilidades_ordinales(parametros, x):
    """Logística ordinal: columnas victoria local, empate, victoria visitante."""
    corte, salto, pendiente = parametros
    p_visitante = expit(corte - pendiente * x)
    hasta_empate = expit(corte + np.exp(salto) - pendiente * x)
    return np.column_stack([1 - hasta_empate, hasta_empate - p_visitante, p_visitante])


def ajustar(x: np.ndarray, resultado: np.ndarray) -> np.ndarray:
    columna = 1 - resultado   # victoria local -> 0, empate -> 1, visitante -> 2

    def perdida(parametros):
        p = probabilidades_ordinales(parametros, x)
        return -np.log(np.clip(p[np.arange(len(x)), columna], 1e-12, None)).mean()

    return minimize(perdida, x0=[-1.0, 0.0, 2.0], method="BFGS").x


def expectativas_elo(partidos: pd.DataFrame) -> pd.DataFrame:
    """id, p_local, p_empate, p_visitante según el Elo, para todas las ligas."""
    salidas = []
    for codigo, liga in partidos.groupby("liga"):
        arriba = partidos[partidos["liga"] == SUPERIOR.get(codigo)]
        equipos_arriba = {t: set(g["local"]) for t, g in arriba.groupby("temporada")}
        d = diferencias_elo(liga, equipos_arriba)
        for n in sorted(d["orden"].unique()):
            if n < CALENTAMIENTO:
                continue
            pasado, ahora = d[d["orden"] < n], d[d["orden"] == n]
            parametros = ajustar(pasado["diferencia"].to_numpy() / 400,
                                 pasado["resultado"].to_numpy())
            p = probabilidades_ordinales(parametros, ahora["diferencia"].to_numpy() / 400)
            salidas.append(pd.DataFrame({"id": ahora["id"].to_numpy(), "p_local": p[:, 0],
                                         "p_empate": p[:, 1], "p_visitante": p[:, 2]}))
    return pd.concat(salidas, ignore_index=True)
