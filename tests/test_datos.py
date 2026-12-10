"""Tests de las transformaciones de datos, con ejemplos que se calculan a mano."""
import sqlite3

import pandas as pd
import pytest

from src import base_datos, cobertura


def test_leer_csv_conserva_filas_con_campos_vacios_de_mas():
    crudo = b"Div,Date,HomeTeam\nSP1,01/01/04,A\nSP1,02/01/04,B,,,\n,,\n"
    df = base_datos.leer_csv(crudo)
    assert df["HomeTeam"].tolist() == ["A", "B"]


def test_leer_csv_falla_si_los_campos_de_mas_tienen_datos():
    with pytest.raises(ValueError):
        base_datos.leer_csv(b"Div,Date\nSP1,01/01/04,sorpresa\n")


def test_probabilidades_quitan_el_margen():
    df = pd.DataFrame({"B365H": ["2"], "B365D": ["4"], "B365A": ["4"]})
    p = base_datos.probabilidades(df).iloc[0]
    assert p[["p_local", "p_empate", "p_visitante"]].tolist() == [0.5, 0.25, 0.25]


def test_probabilidades_respetan_la_preferencia_y_saltan_ternas_incompletas():
    df = pd.DataFrame({
        "PSCH": ["2", ""], "PSCD": ["4", "4"], "PSCA": ["4", "4"],
        "B365H": ["3", "3"], "B365D": ["3", "3"], "B365A": ["3", "3"],
    })
    assert base_datos.probabilidades(df)["fuente_cuota"].tolist() == ["PSCH", "B365H"]


def test_sin_cuotas_validas_queda_vacio():
    df = pd.DataFrame({"B365H": ["1"], "B365D": ["4"], "B365A": ["4"]})
    assert base_datos.probabilidades(df)["p_local"].isna().all()


def test_puntos_esperados_y_limites_de_fecha(tmp_path):
    base = {"liga": "SP1", "temporada": "2025-26", "local": "Elche",
            "visitante": "Betis", "goles_local": 2, "goles_visitante": 0,
            "p_local": 0.5, "p_empate": 0.25, "p_visitante": 0.25,
            "fuente_cuota": "B365H"}
    fechas = ["2026-01-01", "2026-01-08", "2026-01-15", "2026-01-22"]
    partidos = pd.DataFrame([{"id": i, "fecha": f, **base} for i, f in enumerate(fechas)])
    etapas = pd.DataFrame([{
        "id": 1, "entrenador": "X", "grupo": "A", "club": "Elche", "tipo": "club",
        "liga_fd": "SP1", "equipo_fd": "Elche",
        "desde": "2026-01-01", "hasta": "2026-01-15"}])
    base_datos.construir(tmp_path / "t.sqlite", partidos, etapas)
    conexion = sqlite3.connect(tmp_path / "t.sqlite")
    filas = conexion.execute(
        "SELECT fecha, puntos, esperados, d FROM partidos_tecnico ORDER BY fecha").fetchall()
    conexion.close()
    # El día del nombramiento no cuenta; el último día sí
    assert [f[0] for f in filas] == ["2026-01-08", "2026-01-15"]
    # Gana: 3 puntos; esperados 3*0,5 + 0,25 = 1,75
    assert filas[0][1:] == (3, 1.75, 1.25)


def test_cobertura_descuenta_selecciones_y_fechas_sin_datos():
    etapas = pd.DataFrame([
        {"entrenador": "X", "grupo": "A", "tipo": "club", "division": "1a",
         "liga_fd": "ARG", "desde": "2012-01-01", "hasta": "2012-12-31"},
        {"entrenador": "X", "grupo": "A", "tipo": "seleccion",
         "division": "seleccion_absoluta", "liga_fd": "",
         "desde": "2013-01-01", "hasta": "2013-12-31"},
        {"entrenador": "X", "grupo": "A", "tipo": "filial", "division": "filial",
         "liga_fd": "", "desde": "2014-01-01", "hasta": "2014-12-31"},
    ])
    fila = cobertura.calcular_cobertura(etapas, {"ARG": "2012-07-01"}).iloc[0]
    assert fila["dias"] == 365 + 364           # el filial no cuenta
    assert fila["dias_con_datos"] == 183       # de julio a diciembre de 2012
