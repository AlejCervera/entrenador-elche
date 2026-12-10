"""Tests del bloque de rendimiento y de lo que necesita."""
import numpy as np
import pandas as pd

from src import cambios, elo, poblacion, rendimiento


def test_tabla_wiki_repite_las_celdas_con_rowspan():
    tabla = """{| class="wikitable"
|-
! Team !! Outgoing !! Date of vacancy
|-
| A
| rowspan="2"|Pepe
| 1 May 2015
|-
| B
| 2 May 2015"""
    assert cambios.leer_tabla(tabla)[1:] == [
        ["A", "Pepe", "1 May 2015"], ["B", "Pepe", "2 May 2015"]]


def test_fechas_en_varios_formatos():
    assert cambios.fecha("3 June 2015") == "2015-06-03"
    assert cambios.fecha("June 3, 2015") == "2015-06-03"
    assert cambios.fecha("2015|6|3") == "2015-06-03"
    assert cambios.fecha("Pre-season") is None


def test_etapas_se_cortan_con_relevo_y_con_hueco_de_temporadas():
    partidos = pd.DataFrame({
        "equipo": ["A"] * 4,
        "temporada": ["2012-13", "2012-13", "2012-13", "2015-16"],
        "fecha": ["2012-09-01", "2012-10-01", "2012-11-01", "2015-09-01"]})
    relevos = pd.DataFrame({"equipo": ["A"], "fecha": ["2012-10-01"]})
    # El partido del día del relevo aún es del saliente
    assert poblacion.asignar_etapas(partidos, relevos).tolist() == [1, 1, 2, 3]


def test_sin_diferencias_reales_tau2_es_cero():
    mu, tau2 = rendimiento.dersimonian_laird(np.full(5, 0.2), np.full(5, 0.1))
    assert np.isclose(mu, 0.2) and tau2 == 0


def test_contraccion_a_mitad_de_camino_cuando_ruido_igual_a_tau2():
    theta, var = rendimiento.contraer(np.array([1.0]), np.array([0.5]), mu=0.0, tau2=0.5)
    assert theta[0] == 0.5 and var[0] == 0.25


def test_anclas_de_la_nota():
    puntos_38 = np.array([-20, -10, 0, 10, 20])
    assert np.allclose(rendimiento.nota(puntos_38 / 38), [0, 0, 50, 100, 100])


def test_bootstrap_con_un_solo_bloque_no_tiene_variacion():
    medias = rendimiento.bootstrap_bloques(
        np.array([1.0, 0.0]), np.array(["a", "a"]), np.random.default_rng(0))
    assert np.allclose(medias, 0.5)


def test_elo_no_usa_el_futuro():
    base = pd.DataFrame({
        "id": [1, 2], "temporada": ["2000-01"] * 2,
        "fecha": ["2000-09-01", "2000-09-08"], "local": ["A", "A"],
        "visitante": ["B", "B"], "goles_local": [1, 0], "goles_visitante": [0, 0]})
    otro_final = base.assign(goles_local=[1, 5])
    a = elo.diferencias_elo(base, {})["diferencia"]
    b = elo.diferencias_elo(otro_final, {})["diferencia"]
    # Cambiar un resultado no altera la predicción de ese partido ni las previas
    assert a.tolist() == b.tolist()
    assert a.iloc[0] == elo.VENTAJA_LOCAL and a.iloc[1] > a.iloc[0]


def test_probabilidades_ordinales_suman_uno():
    p = elo.probabilidades_ordinales([-1.0, 0.0, 2.0], np.array([-1.0, 0.0, 1.0]))
    assert np.allclose(p.sum(axis=1), 1) and (p > 0).all()


def test_los_empates_se_reparten_a_partes_iguales():
    p = rendimiento.probabilidad_mejor(np.full(4, 0.1), np.zeros(4))
    assert np.allclose(p, 0.25)
