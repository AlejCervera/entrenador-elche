"""Bloque M2: llegadas a media temporada (PREREGISTRO, sección 5).

Uso: python -m src.llegadas

Compara los 10 partidos anteriores y los 10 posteriores a un relevo, y resta
lo que le pasó a equipos parecidos que NO cambiaron de técnico (para no
confundir al técnico con la regresión a la media).
"""
import sqlite3

import numpy as np
import pandas as pd

from src import config, poblacion

VENTANA = 10
TOLERANCIA_PUNTOS = 2
TOLERANCIA_JORNADA = 5
MIN_CON_CUOTAS = 8
CONTRACCION = 3          # efecto * m / (m + 3)
ANCLA = 0.5              # +-0,5 puntos por partido = 0 / 100
DIAS_EMPAREJAR = 20      # para reconocer una etapa de etapas.csv en la tabla de relevos


def secuencias(equipo: pd.DataFrame, cambios: pd.DataFrame) -> dict:
    """Por equipo-temporada: fechas, puntos, d y fechas de relevo."""
    cambios_por_equipo = cambios.groupby("equipo")["fecha"].apply(list).to_dict()
    salida = {}
    for (liga, temporada, club), g in equipo.groupby(["liga", "temporada", "equipo"]):
        g = g.sort_values("fecha")
        salida[(liga, temporada, club)] = {
            "fechas": g["fecha"].to_numpy(), "puntos": g["puntos"].to_numpy(float),
            "d": g["d"].to_numpy(float), "cambios": cambios_por_equipo.get(club, [])}
    return salida


def ventana(s: dict, j: int):
    """(puntos previos, delta) para una ventana que empieza tras j partidos, o None."""
    n = len(s["fechas"])
    if j < VENTANA or j + VENTANA > n:
        return None
    previos, posteriores = s["d"][j - VENTANA:j], s["d"][j:j + VENTANA]
    if (~np.isnan(previos)).sum() < MIN_CON_CUOTAS or (~np.isnan(posteriores)).sum() < MIN_CON_CUOTAS:
        return None
    return (s["puntos"][j - VENTANA:j].sum(),
            np.nanmean(posteriores) - np.nanmean(previos),
            s["fechas"][j - VENTANA], s["fechas"][j + VENTANA - 1])


def hay_relevo(s: dict, desde, hasta, salvo=None) -> bool:
    """¿Hay algún relevo con desde <= fecha <= hasta (distinto de 'salvo')?"""
    return any(desde <= c <= hasta and c != salvo for c in s["cambios"])


def llegadas_validas(seq: dict, cambios: pd.DataFrame) -> pd.DataFrame:
    """Relevos con 10 partidos antes y 10 después, sin otro relevo en medio."""
    filas = []
    for (liga, temporada, club), s in seq.items():
        for c in cambios[cambios["equipo"] == club]["fecha"]:
            j = int((s["fechas"] <= c).sum())
            v = ventana(s, j)
            if v is None or hay_relevo(s, v[2], v[3], salvo=c):
                continue
            if not (s["fechas"][0] <= c <= s["fechas"][-1]):
                continue
            filas.append({"liga": liga, "temporada": temporada, "equipo": club,
                          "fecha": c, "jornada": j, "puntos_previos": v[0], "delta": v[1]})
    return pd.DataFrame(filas)


def delta_control(seq: dict, llegada) -> float:
    """Media de delta en equipos parecidos que no cambiaron de técnico."""
    deltas = []
    for (liga, temporada, club), s in seq.items():
        if liga != llegada.liga or (temporada, club) == (llegada.temporada, llegada.equipo):
            continue
        mejor = None
        for j in range(llegada.jornada - TOLERANCIA_JORNADA, llegada.jornada + TOLERANCIA_JORNADA + 1):
            v = ventana(s, j)
            if v is None or hay_relevo(s, v[2], v[3]):
                continue
            distancia = abs(v[0] - llegada.puntos_previos)
            if distancia <= TOLERANCIA_PUNTOS:
                clave = (distancia, abs(j - llegada.jornada))
                if mejor is None or clave < mejor[0]:
                    mejor = (clave, v[1])
        if mejor:
            deltas.append(mejor[1])
    return float(np.mean(deltas)) if deltas else np.nan


def efectos(seq: dict, llegadas: pd.DataFrame) -> pd.DataFrame:
    llegadas = llegadas.copy()
    llegadas["delta_control"] = [delta_control(seq, l) for l in llegadas.itertuples()]
    llegadas["efecto"] = llegadas["delta"] - llegadas["delta_control"]
    return llegadas.dropna(subset=["efecto"])


def nota(efecto_medio, m):
    contraido = efecto_medio * m / (m + CONTRACCION)
    return float(np.clip(50 + 50 * contraido / ANCLA, 0, 100)), contraido


def main():
    conexion = sqlite3.connect(config.BD)
    equipo = pd.read_sql("SELECT * FROM partidos_equipo WHERE liga IN ('SP1','SP2')", conexion)
    etapas = pd.read_sql("SELECT * FROM etapas WHERE tipo='club' AND liga_fd IN ('SP1','SP2') "
                         "AND grupo <> 'no_evaluado'",
                         conexion)
    conexion.close()
    equipo = equipo[equipo["temporada"].between(poblacion.PRIMERA, poblacion.ULTIMA)]
    cambios = poblacion.cambios_por_equipo()
    seq = secuencias(equipo, cambios)
    todas = efectos(seq, llegadas_validas(seq, cambios))
    sigma = todas["efecto"].std()

    # Etapas de los candidatos que empiezan en un relevo de la tabla
    filas = []
    fechas = pd.to_datetime(todas["fecha"])
    for e in etapas.itertuples():
        mismo = todas["equipo"] == e.equipo_fd
        cerca = (fechas - pd.Timestamp(e.desde)).abs().dt.days <= DIAS_EMPAREJAR
        for l in todas[mismo & cerca].itertuples():
            filas.append({"entrenador": e.entrenador, **l._asdict()})
    candidatos = pd.DataFrame(filas).drop(columns="Index")
    resumen = candidatos.groupby("entrenador").agg(
        llegadas=("efecto", "size"), efecto_medio=("efecto", "mean")).reset_index()
    resultado = [nota(r.efecto_medio, r.llegadas) for r in resumen.itertuples()]
    resumen["M2"] = [n for n, _ in resultado]
    resumen["efecto_contraido"] = [c for _, c in resultado]
    resumen["error"] = [sigma / np.sqrt(r.llegadas) * r.llegadas / (r.llegadas + CONTRACCION)
                        for r in resumen.itertuples()]
    resumen.to_csv(config.SALIDA / "llegadas.csv", index=False)
    candidatos.to_csv(config.SALIDA / "llegadas_detalle.csv", index=False)
    todas.to_csv(config.SALIDA / "llegadas_poblacion.csv", index=False)
    print(f"{len(todas)} llegadas válidas con control en LaLiga y Segunda; "
          f"efecto medio {todas['efecto'].mean():+.3f}, desv. típica {sigma:.3f} pts/partido")
    print(resumen.round(3).to_string(index=False))
    print("\nDetalle:\n", candidatos[["entrenador", "equipo", "temporada", "fecha", "puntos_previos",
                                       "delta", "delta_control", "efecto"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
