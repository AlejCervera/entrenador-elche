"""Lee los CSV crudos y construye la base de datos SQLite.

Uso: python -m src.base_datos
"""
import csv
import io
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from src import config


def leer_csv(contenido: bytes) -> pd.DataFrame:
    """Lee un CSV de Football-Data sin perder filas.

    Muchos ficheros antiguos tienen filas con más campos que la cabecera.
    Los campos sobrantes se recortan, pero solo si están vacíos.
    """
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = contenido.decode("latin-1")
    filas = list(csv.reader(io.StringIO(texto)))
    cabecera, ancho = filas[0], len(filas[0])
    limpias = []
    for fila in filas[1:]:
        if not any(campo.strip() for campo in fila):
            continue
        if any(campo.strip() for campo in fila[ancho:]):
            raise ValueError(f"fila con datos fuera de la cabecera: {fila[:5]}")
        limpias.append((fila + [""] * ancho)[:ancho])
    df = pd.DataFrame(limpias, columns=cabecera)
    # Columnas sin nombre: no contienen nada que usemos
    return df.loc[:, [c for c in df.columns if c.strip()]]


def probabilidades(df: pd.DataFrame) -> pd.DataFrame:
    """Probabilidades 1X2 sin margen, con la primera terna de cuotas completa."""
    salida = pd.DataFrame(index=df.index, columns=["p_local", "p_empate", "p_visitante"],
                          dtype=float)
    fuente = pd.Series(None, index=df.index, dtype=object)
    for columnas in config.CUOTAS_EUROPA:
        if not set(columnas) <= set(df.columns):
            continue
        cuotas = df[list(columnas)].apply(pd.to_numeric, errors="coerce")
        valida = (cuotas > 1).all(axis=1) & fuente.isna()
        inversas = 1 / cuotas[valida].to_numpy(dtype=float)
        salida.loc[valida] = inversas / inversas.sum(axis=1, keepdims=True)
        fuente[valida] = columnas[0]
    salida["fuente_cuota"] = fuente
    return salida


def normalizar(df: pd.DataFrame, liga: str, temporada: str | None) -> pd.DataFrame:
    """Pasa cualquiera de los dos formatos de Football-Data a columnas comunes."""
    df = df.rename(columns={"Home": "HomeTeam", "Away": "AwayTeam",
                            "HG": "FTHG", "AG": "FTAG"})
    fecha = pd.to_datetime(df["Date"], dayfirst=True, format="mixed", errors="coerce")
    salida = pd.DataFrame({
        "liga": liga,
        "temporada": temporada if temporada else df["Season"].astype(str),
        "fecha": fecha.dt.strftime("%Y-%m-%d"),
        "local": df["HomeTeam"].str.strip(),
        "visitante": df["AwayTeam"].str.strip(),
        "goles_local": pd.to_numeric(df["FTHG"], errors="coerce"),
        "goles_visitante": pd.to_numeric(df["FTAG"], errors="coerce"),
    })
    salida = salida.join(probabilidades(df))
    for nombre, (col_local, col_visitante) in config.ESTADISTICAS.items():
        for sufijo, columna in (("local", col_local), ("visitante", col_visitante)):
            salida[f"{nombre}_{sufijo}"] = (
                pd.to_numeric(df[columna], errors="coerce") if columna in df else np.nan)
    completos = salida.dropna(
        subset=["fecha", "local", "visitante", "goles_local", "goles_visitante"])
    completos = completos[(completos["local"] != "") & (completos["visitante"] != "")]
    return completos[completos["fecha"] <= config.FECHA_CORTE]


def alias() -> dict[tuple[str, str], str]:
    tabla = pd.read_csv(config.MANUAL / "equipos.csv")
    return {(f.liga, f.nombre): f.nombre_fd for f in tabla.itertuples()}


def cargar_partidos(carpeta: Path) -> pd.DataFrame:
    trozos = []
    for ruta in sorted(carpeta.glob("*.csv")):
        liga, _, codigo = ruta.stem.partition("_")
        temporada = f"20{codigo[:2]}-{codigo[2:]}" if codigo else None
        trozos.append(normalizar(leer_csv(ruta.read_bytes()), liga, temporada))
    partidos = pd.concat(trozos, ignore_index=True)
    nombres = alias()
    for columna in ("local", "visitante"):
        partidos[columna] = [nombres.get((liga, e), e)
                             for liga, e in zip(partidos["liga"], partidos[columna])]
    partidos.insert(0, "id", range(1, len(partidos) + 1))
    return partidos


def cargar_etapas(partidos: pd.DataFrame) -> pd.DataFrame:
    """Lee etapas.csv y traduce cada club al nombre de Football-Data.

    Si un nombre no existe en su liga, se detiene: seguir sin él borraría
    partidos del técnico sin que nadie lo viera.
    """
    etapas = pd.read_csv(config.RAIZ / "etapas.csv", keep_default_na=False)
    nombres = alias()
    etapas["equipo_fd"] = [nombres.get((e.liga_fd, e.club), e.club)
                           for e in etapas.itertuples()]
    equipos = set(zip(partidos["liga"], partidos["local"]))
    sin_pareja = [
        (e.entrenador, e.liga_fd, e.equipo_fd) for e in etapas.itertuples()
        if e.tipo == "club" and e.liga_fd and (e.liga_fd, e.equipo_fd) not in equipos
    ]
    if sin_pareja:
        raise SystemExit(f"Equipos que no coinciden con Football-Data: {sin_pareja}")
    etapas.insert(0, "id", range(1, len(etapas) + 1))
    return etapas


def construir(ruta_bd: Path, partidos: pd.DataFrame, etapas: pd.DataFrame) -> None:
    ruta_bd.unlink(missing_ok=True)
    with sqlite3.connect(ruta_bd) as conexion:
        partidos.to_sql("partidos", conexion, index=False)
        etapas.to_sql("etapas", conexion, index=False)
        conexion.execute("CREATE INDEX i_local ON partidos (liga, local, fecha)")
        conexion.execute("CREATE INDEX i_visitante ON partidos (liga, visitante, fecha)")
        conexion.executescript(
            (config.RAIZ / "src" / "vistas.sql").read_text(encoding="utf-8"))
    conexion.close()


def main():
    partidos = cargar_partidos(config.CRUDOS)
    etapas = cargar_etapas(partidos)
    construir(config.BD, partidos, etapas)
    print(f"{len(partidos)} partidos y {len(etapas)} etapas en {config.BD.name}")
    print(f"Sin cuotas: {partidos['fuente_cuota'].isna().sum()}")


if __name__ == "__main__":
    main()
