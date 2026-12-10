"""Cobertura de datos de cada técnico.

Uso: python -m src.cobertura

cobertura = días como primer entrenador en ligas con datos
            / días como primer entrenador profesional
Profesional: primeras divisiones, segundas de la lista y selecciones absolutas.
No cuentan filiales, interinidades ni categorías amateur.
"""
import sqlite3

import pandas as pd

from src import config

DIVISIONES = ["1a", "2a", "seleccion_absoluta"]


def calcular_cobertura(etapas: pd.DataFrame, inicio_datos: dict) -> pd.DataFrame:
    """Porcentaje de días profesionales cubiertos.

    inicio_datos: {liga: primera fecha disponible}. Los días anteriores a esa
    fecha cuentan como carrera, pero no como cubiertos.
    """
    e = etapas[etapas["tipo"].isin(["club", "seleccion"])
               & etapas["division"].isin(DIVISIONES)].copy()
    desde, hasta = pd.to_datetime(e["desde"]), pd.to_datetime(e["hasta"])
    e["dias"] = (hasta - desde).dt.days
    primera = pd.to_datetime(e["liga_fd"].map(inicio_datos))
    cubiertos = (hasta - desde.where(desde > primera, primera)).dt.days
    e["dias_con_datos"] = cubiertos.where((e["tipo"] == "club") & primera.notna(), 0)
    e["dias_con_datos"] = e["dias_con_datos"].clip(lower=0)
    total = e.groupby(["entrenador", "grupo"])[["dias", "dias_con_datos"]].sum()
    total["cobertura_pct"] = (100 * total["dias_con_datos"] / total["dias"]).round(1)
    return total.reset_index()


def main():
    conexion = sqlite3.connect(config.BD)
    etapas = pd.read_sql("SELECT * FROM etapas", conexion)
    inicio = dict(conexion.execute("SELECT liga, MIN(fecha) FROM partidos GROUP BY liga"))
    partidos = pd.read_sql("""
        SELECT entrenador,
               COUNT(*) AS partidos,
               COUNT(d) AS con_cuotas,
               SUM(CASE WHEN s.tiros_local IS NOT NULL
                         AND s.corners_local IS NOT NULL
                         AND s.faltas_local IS NOT NULL
                         AND s.tiros_puerta_local IS NOT NULL
                        THEN 1 ELSE 0 END) AS con_estadisticas
        FROM partidos_tecnico t
        JOIN partidos s ON s.id = t.id
        GROUP BY entrenador""", conexion)
    conexion.close()

    tabla = calcular_cobertura(etapas, inicio).merge(partidos, on="entrenador")
    tabla = tabla.sort_values(["grupo", "entrenador"])
    config.SALIDA.mkdir(exist_ok=True)
    tabla.to_csv(config.SALIDA / "cobertura.csv", index=False)
    print(tabla.to_string(index=False))
    bajos = tabla.loc[tabla["cobertura_pct"] < 50, "entrenador"].tolist()
    if bajos:
        print(f"\nAVISO: cobertura inferior al 50 %: {bajos}")


if __name__ == "__main__":
    main()
