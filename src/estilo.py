"""Bloque E: encaje de estilo (PREREGISTRO, sección 3).

Uso: python -m src.estilo

Se comparan perfiles de juego con tiros, córners y faltas, estandarizados
dentro de cada liga y temporada. Solo ligas europeas con esas columnas.
"""
import sqlite3

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

from src import config

VARIABLES = ["tiros_f", "tiros_c", "puerta_f", "puerta_c", "corners_f", "corners_c", "faltas_f"]
MIN_PARTIDOS_PERFIL = 19      # PREREGISTRO: mínimo para el perfil de un técnico
MIN_PARTIDOS_EQUIPO = 10      # para formar parte de la referencia de su liga
MIN_EQUIPOS_LIGA = 10
VARIANZA_PCA = 0.80
ELCHE_ACTUAL = ("SP1", "2026-27")
ELCHE_PLANTILLA = ("SP1", "2025-26")
FIN_ANSELMI = "2026-12-06"    # el objetivo 1 son los partidos de Anselmi


def formato_largo(partidos: pd.DataFrame) -> pd.DataFrame:
    """Una fila por equipo y partido, con lo que hizo y lo que recibió."""
    completos = partidos.dropna(subset=[f"{n}_{l}" for n in config.ESTADISTICAS
                                        for l in ("local", "visitante")])
    filas = []
    for lado, rival, en_casa in (("local", "visitante", 1), ("visitante", "local", 0)):
        filas.append(pd.DataFrame({
            "id": completos["id"], "liga": completos["liga"],
            "temporada": completos["temporada"], "fecha": completos["fecha"],
            "equipo": completos[lado], "en_casa": en_casa,
            "tiros_f": completos[f"tiros_{lado}"], "tiros_c": completos[f"tiros_{rival}"],
            "puerta_f": completos[f"tiros_puerta_{lado}"],
            "puerta_c": completos[f"tiros_puerta_{rival}"],
            "corners_f": completos[f"corners_{lado}"],
            "corners_c": completos[f"corners_{rival}"],
            "faltas_f": completos[f"faltas_{lado}"]}))
    return pd.concat(filas, ignore_index=True)


def referencia_liga(largo: pd.DataFrame) -> pd.DataFrame:
    """Media y desviación entre equipos de cada liga y temporada."""
    equipos = largo.groupby(["liga", "temporada", "equipo"])[VARIABLES].agg(["mean", "size"])
    n = equipos[(VARIABLES[0], "size")]
    medias = equipos.xs("mean", axis=1, level=1)[n >= MIN_PARTIDOS_EQUIPO]
    grupos = medias.groupby(["liga", "temporada"])
    ref = pd.concat({"media": grupos.mean(), "desv": grupos.std(ddof=1)}, axis=1)
    ref["equipos"] = grupos.size()
    return ref[ref["equipos"] >= MIN_EQUIPOS_LIGA]


def z_de_grupos(largo: pd.DataFrame, claves: list[str], ref: pd.DataFrame) -> pd.DataFrame:
    """Perfil z de cada grupo (por ejemplo técnico y equipo-temporada)."""
    medias = largo.groupby(claves + ["liga", "temporada"])[VARIABLES].mean()
    n = largo.groupby(claves + ["liga", "temporada"]).size().rename("n")
    medias = medias.join(n).reset_index()
    ref = ref.reset_index()
    ref.columns = ["liga", "temporada"] + [
        f"{a}_{b}" if b else a for a, b in ref.columns[2:]]
    m = medias.merge(ref, on=["liga", "temporada"])
    for v in VARIABLES:
        m[v] = (m[v] - m[f"media_{v}"]) / m[f"desv_{v}"]
    return m[claves + ["liga", "temporada", "n"] + VARIABLES]


def perfil_tecnico(z: pd.DataFrame) -> pd.DataFrame:
    """Media de z ponderada por partidos."""
    def media(g):
        peso = g["n"] / g["n"].sum()
        return pd.Series({**{v: (g[v] * peso).sum() for v in VARIABLES}, "partidos": g["n"].sum()})
    return z.groupby("entrenador").apply(media, include_groups=False)


def puntuar(distancias: np.ndarray, grupo: np.ndarray) -> np.ndarray:
    """100 x proporción de equipos-temporada del grupo más lejos del objetivo."""
    return np.array([100 * (grupo > d).mean() for d in distancias])


def analizar(largo, tecnico_ids: pd.DataFrame):
    """largo: partidos por equipo. tecnico_ids: (id, equipo, entrenador)."""
    ref = referencia_liga(largo)
    z_equipos = z_de_grupos(largo, ["equipo"], ref)
    base = z_equipos[z_equipos["n"] >= MIN_PARTIDOS_EQUIPO]
    pca = PCA().fit(base[VARIABLES].to_numpy())
    k = int(np.searchsorted(np.cumsum(pca.explained_variance_ratio_), VARIANZA_PCA) + 1)
    proyectar = lambda x: pca.transform(x)[:, :k]

    union = largo.merge(tecnico_ids, on=["id", "equipo"])
    perfiles = perfil_tecnico(z_de_grupos(union, ["entrenador", "equipo"], ref))
    perfiles = perfiles[perfiles["partidos"] >= MIN_PARTIDOS_PERFIL]

    def objetivo(liga, temporada, hasta=None):
        datos = largo[(largo["liga"] == liga) & (largo["temporada"] == temporada)
                      & (largo["equipo"] == "Elche")]
        if hasta:
            datos = datos[datos["fecha"] <= hasta]
        z = z_de_grupos(datos, ["equipo"], ref)
        return z[VARIABLES].to_numpy()[0], int(z["n"].iloc[0])

    laliga = base[base["liga"] == "SP1"]
    salida = perfiles[["partidos"]].copy()
    objetivos = {}
    for nombre, (liga, temporada, hasta) in {
            "actual": (*ELCHE_ACTUAL, FIN_ANSELMI),
            "plantilla": (*ELCHE_PLANTILLA, None)}.items():
        vector, n_obj = objetivo(liga, temporada, hasta)
        objetivos[nombre] = (vector, n_obj)
        centro = proyectar(vector[None, :])
        # Se excluye el propio equipo-temporada objetivo del grupo de comparación
        resto = laliga[~((laliga["equipo"] == "Elche") & (laliga["temporada"] == temporada))]
        d_grupo = np.linalg.norm(proyectar(resto[VARIABLES].to_numpy()) - centro, axis=1)
        d_tecnico = np.linalg.norm(proyectar(perfiles[VARIABLES].to_numpy()) - centro, axis=1)
        salida[f"distancia_{nombre}"] = d_tecnico
        salida[f"nota_{nombre}"] = puntuar(d_tecnico, d_grupo)
    salida["E"] = salida[["nota_actual", "nota_plantilla"]].mean(axis=1)

    coordenadas = pd.DataFrame(proyectar(perfiles[VARIABLES].to_numpy())[:, :2], index=perfiles.index,
                               columns=["pc1", "pc2"])
    mapa = pd.concat([
        coordenadas.assign(tipo="entrenador"),
        pd.DataFrame(proyectar(np.vstack([v for v, _ in objetivos.values()]))[:, :2],
                     index=[f"Elche {t}" for t in ("actual", "plantilla")],
                     columns=["pc1", "pc2"]).assign(tipo="objetivo")])
    info = {"componentes": k, "varianza": float(np.cumsum(pca.explained_variance_ratio_)[k - 1]),
            "partidos_objetivo": {n: p for n, (_, p) in objetivos.items()},
            "cargas": pd.DataFrame(pca.components_[:2].T, index=VARIABLES, columns=["pc1", "pc2"]),
            "equipos_pca": len(base)}
    return salida.join(perfiles[VARIABLES]), mapa, info


def main():
    conexion = sqlite3.connect(config.BD)
    partidos = pd.read_sql("SELECT * FROM partidos WHERE liga IN ('SP1','SP2','E1','F1','F2',"
                           "'B1','G1','P1')", conexion)
    tecnico = pd.read_sql("SELECT id, equipo, entrenador FROM partidos_tecnico", conexion)
    conexion.close()
    salida, mapa, info = analizar(formato_largo(partidos), tecnico)
    salida.round(4).to_csv(config.SALIDA / "estilo.csv")
    mapa.to_csv(config.SALIDA / "estilo_mapa.csv")
    info["cargas"].to_csv(config.SALIDA / "estilo_cargas.csv")
    print(f"PCA: {info['componentes']} componentes ({info['varianza']:.0%}), "
          f"{info['equipos_pca']} equipos-temporada; partidos del objetivo: "
          f"{info['partidos_objetivo']}")
    print(salida[["partidos", "distancia_actual", "nota_actual", "distancia_plantilla",
                  "nota_plantilla", "E"]].round(2).sort_values("E", ascending=False).to_string())
    print("\nCargas:\n", info["cargas"].round(2).to_string())


if __name__ == "__main__":
    main()
