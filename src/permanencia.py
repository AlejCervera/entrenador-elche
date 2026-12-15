"""Bloque M1: permanencias en temporadas de riesgo (PREREGISTRO, sección 5).

Uso: python -m src.permanencia

Temporada de riesgo: el equipo está entre los 6 de su liga con menos puntos
esperados. Cuenta para el técnico que dirigió el último partido y al menos 10.
Éxito: el equipo no desciende.
"""
import sqlite3

import numpy as np
import pandas as pd

from src import config

# Ligas donde se puede saber si un equipo ha descendido con nuestros datos.
# E1 se excluye: ascender y descender sacan al equipo del fichero y no tenemos la Premier.
LIGAS = ["SP1", "SP2", "F1", "F2", "B1", "G1", "P1"]
SUPERIOR = {"SP2": "SP1", "F2": "F1"}
PEORES = 6
MIN_PARTIDOS_TECNICO = 10
MIN_CUOTAS = 0.7   # fracción de partidos con cuotas para fiarse de los esperados
ULTIMA_COMPLETA = "2025-26"


def siguiente(temporada: str) -> str:
    a = int(temporada[:4]) + 1
    return f"{a}-{(a + 1) % 100:02d}"


def temporadas_riesgo(equipo: pd.DataFrame) -> pd.DataFrame:
    g = equipo[equipo["liga"].isin(LIGAS) & (equipo["temporada"] <= ULTIMA_COMPLETA)]
    t = g.groupby(["liga", "temporada", "equipo"]).agg(
        partidos=("id", "size"), con_cuotas=("esperados", "count"),
        esperados=("esperados", "mean"), ultimo=("fecha", "max")).reset_index()
    t = t[t["con_cuotas"] >= MIN_CUOTAS * t["partidos"]].copy()
    t["puesto"] = t.groupby(["liga", "temporada"])["esperados"].rank(method="first")
    return t[t["puesto"] <= PEORES].drop(columns="puesto")


def con_descenso(riesgo: pd.DataFrame, presentes: set) -> pd.DataFrame:
    """Añade 'se_salva': sigue en su liga (o subió) la temporada siguiente."""
    def salva(f):
        nueva = siguiente(f.temporada)
        arriba = SUPERIOR.get(f.liga)
        return ((f.liga, nueva, f.equipo) in presentes
                or (arriba is not None and (arriba, nueva, f.equipo) in presentes))
    riesgo = riesgo.copy()
    riesgo["se_salva"] = [salva(f) for f in riesgo.itertuples()]
    return riesgo


def por_tecnico(riesgo: pd.DataFrame, tecnico: pd.DataFrame) -> pd.DataFrame:
    """Éxitos y temporadas de riesgo de cada técnico, y su nota M1."""
    por_equipo = tecnico.groupby(["entrenador", "liga", "temporada", "equipo"]).agg(
        n=("id", "size"), ultimo_suyo=("fecha", "max")).reset_index()
    m = por_equipo.merge(riesgo, on=["liga", "temporada", "equipo"])
    m = m[(m["n"] >= MIN_PARTIDOS_TECNICO) & (m["ultimo_suyo"] == m["ultimo"])]
    r = m.groupby("entrenador").agg(temporadas_riesgo=("se_salva", "size"),
                                    permanencias=("se_salva", "sum")).reset_index()
    r["M1"] = 100 * (r["permanencias"] + 1) / (r["temporadas_riesgo"] + 2)
    return r, m


def main():
    conexion = sqlite3.connect(config.BD)
    equipo = pd.read_sql("SELECT id, liga, temporada, fecha, equipo, esperados "
                         "FROM partidos_equipo", conexion)
    tecnico = pd.read_sql("SELECT id, entrenador, liga, temporada, equipo, fecha "
                          "FROM partidos_tecnico", conexion)
    conexion.close()
    presentes = set(zip(equipo["liga"], equipo["temporada"], equipo["equipo"]))
    riesgo = con_descenso(temporadas_riesgo(equipo), presentes)
    resumen, detalle = por_tecnico(riesgo, tecnico)
    resumen.to_csv(config.SALIDA / "permanencia.csv", index=False)
    detalle[["entrenador", "liga", "temporada", "equipo", "n", "se_salva"]].to_csv(
        config.SALIDA / "permanencia_detalle.csv", index=False)
    print(f"{len(riesgo)} temporadas de riesgo en total; se salvan "
          f"{riesgo['se_salva'].mean():.0%}")
    print(resumen.round(1).to_string(index=False))
    print("\nDetalle:\n", detalle[["entrenador", "liga", "temporada", "equipo", "n", "se_salva"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()
