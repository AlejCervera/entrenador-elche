"""Tests de los bloques de estilo, permanencia y llegadas."""
import numpy as np
import pandas as pd

from src import estilo, llegadas, permanencia


def test_siguiente_temporada():
    assert permanencia.siguiente("2025-26") == "2026-27"
    assert permanencia.siguiente("1999-00") == "2000-01"


def test_descenso_se_detecta_por_ausencia_y_ascender_no_cuenta():
    riesgo = pd.DataFrame({"liga": ["SP2", "SP2", "SP1"], "temporada": ["2020-21"] * 3,
                           "equipo": ["A", "B", "C"]})
    presentes = {("SP2", "2021-22", "A"), ("SP1", "2021-22", "B")}   # B subió, C desapareció
    r = permanencia.con_descenso(riesgo, presentes)
    assert r["se_salva"].tolist() == [True, True, False]


def test_nota_de_permanencia_con_prior_de_laplace():
    riesgo = pd.DataFrame({"liga": ["SP1"], "temporada": ["2020-21"], "equipo": ["A"],
                           "ultimo": ["2021-05-22"], "se_salva": [True]})
    tecnico = pd.DataFrame({"id": range(12), "entrenador": "X", "liga": "SP1",
                            "temporada": "2020-21", "equipo": "A",
                            "fecha": ["2021-05-%02d" % d for d in range(11, 23)]})
    resumen, _ = permanencia.por_tecnico(riesgo, tecnico)
    assert resumen["M1"].iloc[0] == 100 * 2 / 3          # (1+1)/(1+2)


def test_un_tecnico_que_no_dirigio_el_ultimo_partido_no_cuenta():
    riesgo = pd.DataFrame({"liga": ["SP1"], "temporada": ["2020-21"], "equipo": ["A"],
                           "ultimo": ["2021-05-30"], "se_salva": [True]})
    tecnico = pd.DataFrame({"id": range(12), "entrenador": "X", "liga": "SP1",
                            "temporada": "2020-21", "equipo": "A",
                            "fecha": ["2021-05-%02d" % d for d in range(11, 23)]})
    resumen, _ = permanencia.por_tecnico(riesgo, tecnico)
    assert resumen.empty


def test_llegada_exige_diez_partidos_antes_y_despues():
    fechas = pd.date_range("2020-01-01", periods=30, freq="7D").strftime("%Y-%m-%d").to_numpy()
    s = {"fechas": fechas, "puntos": np.ones(30), "d": np.arange(30, dtype=float), "cambios": []}
    assert llegadas.ventana(s, 5) is None and llegadas.ventana(s, 25) is None
    puntos, delta, _, _ = llegadas.ventana(s, 15)
    assert puntos == 10 and delta == 10.0     # 14.5 - 4.5


def test_otro_relevo_dentro_de_la_ventana_la_invalida():
    s = {"cambios": ["2020-03-01"]}
    assert llegadas.hay_relevo(s, "2020-02-01", "2020-04-01")
    assert not llegadas.hay_relevo(s, "2020-02-01", "2020-04-01", salvo="2020-03-01")


def test_contraccion_de_las_llegadas():
    nota, contraido = llegadas.nota(0.5, 3)
    assert contraido == 0.25 and nota == 75


def test_perfil_z_es_cero_si_el_tecnico_es_el_promedio():
    equipos = [f"E{i}" for i in range(12)]
    largo = pd.DataFrame([{"id": i * 20 + k, "liga": "SP1", "temporada": "2020-21",
                           "fecha": "2020-09-01", "equipo": e,
                           **{v: float(i) for v in estilo.VARIABLES}}
                          for i, e in enumerate(equipos) for k in range(12)])
    ref = estilo.referencia_liga(largo)
    z = estilo.z_de_grupos(largo, ["equipo"], ref).set_index("equipo")
    assert np.isclose(z["tiros_f"].mean(), 0) and np.isclose(z["tiros_f"].std(ddof=1), 1)


def test_nota_de_estilo_es_la_proporcion_de_equipos_mas_lejanos():
    grupo = np.array([1.0, 2.0, 3.0, 4.0])
    assert estilo.puntuar(np.array([0.5, 2.5, 5.0]), grupo).tolist() == [100, 50, 0]
