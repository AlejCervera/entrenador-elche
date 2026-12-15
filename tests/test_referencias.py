"""Pruebas de las referencias APA y del informe."""
import pandas as pd

from src import config, referencias


def test_fuentes_prensa_cubren_todas_las_urls_de_candidatos():
    cand = pd.read_csv(config.MANUAL / "candidatos.csv")
    prensa = set(pd.read_csv(config.MANUAL / "fuentes_prensa.csv")["url"])
    urls = set()
    for celda in cand["url"].dropna():
        urls.update(u.strip() for u in str(celda).split(";"))
    faltan = [u for u in urls if u.startswith("http") and "wikipedia.org" not in u and u not in prensa]
    assert faltan == []


def test_sufijos_unicos_por_autor_y_anio():
    filas = referencias.todas()
    claves = [(f["autor"], f["anio_cita"]) for f in filas]
    assert len(claves) == len(set(claves))


def test_letras_continua_tras_la_z():
    assert [referencias.letras(i) for i in (0, 25, 26, 27)] == ["a", "z", "aa", "ab"]


def test_referencia_apa_sin_doble_punto_y_con_cursiva():
    f = {"autor": "Alomoto, D.", "anio": "2026", "anio_cita": "2026", "fecha": "2026, 11 de noviembre",
         "titulo": "Un título", "sitio": "El Futbolero", "url": "https://x.es", "tipo": "prensa"}
    ref = referencias.referencia_apa(f)
    assert ref.startswith("Alomoto, D. (2026, 11 de noviembre). *Un título*.")
    assert ".." not in ref
    assert referencias.cita_texto(f) == "(Alomoto, 2026)"


def test_fecha_apa():
    assert referencias.fecha_apa("2026-12-08") == ("2026", "2026, 8 de diciembre")
    assert referencias.fecha_apa("s. f.") == ("s. f.", "s. f.")
