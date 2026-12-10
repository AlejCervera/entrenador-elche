"""Etapas de TODOS los entrenadores de LaLiga y Segunda, 2012-13 a 2025-26.

Sirven para saber cuánto varían de verdad los entrenadores (tau²). No hacen
falta sus nombres: una etapa es el tramo de partidos de un equipo entre dos
cambios de entrenador.
"""
import pandas as pd

from src import config

PRIMERA, ULTIMA = "2012-13", "2025-26"


def cambios_por_equipo() -> pd.DataFrame:
    """Un relevo por fila: equipo (nombre de Football-Data) y fecha."""
    t = pd.read_csv(config.MANUAL / "cambios_entrenador.csv")
    alias = dict(pd.read_csv(config.MANUAL / "equipos_wikipedia.csv").values)
    t["equipo"] = t["equipo_wiki"].map(lambda n: alias.get(n, n))
    t["fecha"] = t["fecha_nombramiento"].fillna(t["fecha_vacante"])
    return t.dropna(subset=["fecha"])[["equipo", "fecha"]].drop_duplicates()


def asignar_etapas(partidos: pd.DataFrame, cambios: pd.DataFrame) -> pd.Series:
    """Identificador de etapa para cada fila (equipo, temporada, fecha).

    Empieza una etapa nueva cuando hay un relevo entre dos partidos o cuando
    el equipo desaparece de estas ligas una temporada o más.
    """
    p = partidos.sort_values(["equipo", "fecha"])
    fechas_cambio = cambios.groupby("equipo")["fecha"].apply(sorted).to_dict()
    # Relevos anteriores a cada partido (el partido del día del relevo es del saliente)
    relevos = pd.Series(
        [sum(c < f for c in fechas_cambio.get(e, [])) for e, f in zip(p["equipo"], p["fecha"])],
        index=p.index)
    anio = p["temporada"].str[:4].astype(int)
    nuevo = ((p["equipo"] != p["equipo"].shift())
             | (relevos != relevos.shift())
             | (anio - anio.shift() > 1))
    return nuevo.cumsum().reindex(partidos.index)
