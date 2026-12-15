"""Tests del scorecard: reparto de pesos, veredictos y sensibilidad."""
import numpy as np
import pandas as pd

from src import scorecard


def fila(**kw):
    base = {"suficiente": True, "total": 65.0, "p_positivo": 1.0, "p_mejor": 0.2,
            "partidos_R": 200, "cobertura_pct": 100, "disponible": 70, "theta": 0.1,
            "theta_elo": 0.1}
    return {**base, **kw}


def test_el_peso_de_un_bloque_ausente_se_reparte_entre_los_demas():
    notas = pd.DataFrame({"R": [60.0], "E": [80.0], "P": [np.nan], "M": [np.nan],
                          "C": [np.nan], "D": [100.0]}, index=["x"])
    esperado = (30 * 60 + 20 * 80 + 5 * 100) / 55
    assert np.isclose(scorecard.totales(notas, np.array(list(scorecard.PESOS.values()), float))["x"],
                      esperado)


def test_peso_disponible_suma_solo_los_bloques_con_nota():
    t = pd.DataFrame({b: [50.0] for b in scorecard.BLOQUES})
    t["P"] = np.nan
    t["C"] = np.nan
    assert scorecard.peso_disponible(t).iloc[0] == 70


def test_veredictos_siguen_el_orden_del_prerregistro():
    assert scorecard.veredicto(fila(suficiente=False)) == "Sin datos suficientes"
    assert scorecard.veredicto(fila(total=62)) == "Recomendado"
    assert scorecard.veredicto(fila(total=62, p_mejor=0.05)) == "Alternativa"
    assert scorecard.veredicto(fila(total=62, p_positivo=0.4)) == "No recomendado"
    assert scorecard.veredicto(fila(total=49)) == "No recomendado"


def test_confianza_nunca_es_alta_si_faltan_bloques():
    assert scorecard.confianza(fila()) == "Media"
    assert scorecard.confianza(fila(disponible=100)) == "Alta"
    assert scorecard.confianza(fila(disponible=100, theta_elo=-0.1)) == "Media"
    assert scorecard.confianza(fila(partidos_R=30)) == "Baja"


def test_sensibilidad_reparte_el_cien_por_cien_entre_los_que_compiten():
    t = pd.DataFrame({"R": [50.0, 50.0], "E": [90.0, 10.0], "P": np.nan, "M": [50.0, 50.0],
                      "C": np.nan, "D": [100.0, 100.0], "suficiente": [True, True]},
                     index=["a", "b"])
    r = scorecard.sensibilidad_pesos(t)
    assert np.isclose(r.sum(), 100) and r["a"] > 95
