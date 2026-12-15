"""Genera las referencias APA 7 (en español) y el fichero BibTeX para Zotero.

Solo se citan fuentes que se abrieron y se leyeron: los 39 artículos de prensa
de `datos/manual/fuentes_prensa.csv`, las páginas de Wikipedia que alimentan
`etapas.csv`, `candidatos.csv` y `cambios_entrenador.csv`, y Football-Data.co.uk.
No se citan artículos metodológicos que no se abrieron (regla del encargo).

Uso:  python -m src.referencias   (escribe REFERENCIAS.md y referencias.bib)
"""
import json
import re
import string
import urllib.parse
from datetime import date

import pandas as pd

from . import config

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
CONSULTA = "10 de diciembre de 2026"
FOOTBALL_DATA = "https://www.football-data.co.uk"


def fecha_apa(texto):
    """'2026-12-08' -> '2026, 8 de diciembre'; 's. f.' se deja igual."""
    if not isinstance(texto, str) or texto.strip() in ("", "s. f.", "s.f."):
        return "s. f.", "s. f."
    d = date.fromisoformat(texto)
    return str(d.year), f"{d.year}, {d.day} de {MESES[d.month - 1]}"


def titulo_wikipedia(url):
    """Título de la página a partir de la URL (decodificado, con espacios)."""
    resto = url.split("/wiki/", 1)[1]
    return urllib.parse.unquote(resto).replace("_", " ")


def fuentes_prensa():
    t = pd.read_csv(config.MANUAL / "fuentes_prensa.csv", dtype=str, keep_default_na=False)
    filas = []
    for _, f in t.iterrows():
        autor = f["autor"] or f["medio"]
        sitio = "" if autor == f["medio"] else f["medio"]
        anio, dia = fecha_apa(f["fecha_publicacion"])
        filas.append({"id": f"prensa{int(f['id']):02d}", "autor": autor, "anio": anio,
                      "fecha": dia, "titulo": f["titulo"], "sitio": sitio, "url": f["url"],
                      "tipo": "prensa"})
    return filas


def fuentes_wikipedia():
    """Páginas de entrenadores (etapas y candidatos) y artículos de temporada."""
    urls = set()
    for nombre, col in (("etapas.csv", "fuente_url"), ("candidatos.csv", "url")):
        s = pd.read_csv(config.MANUAL / nombre, dtype=str)[col].dropna()
        for celda in s:
            for u in str(celda).split(";"):
                u = u.strip()
                if re.match(r"https://(en|es)\.wikipedia\.org/wiki/", u):
                    urls.add(u)
    filas = [{"id": "wiki_" + re.sub(r"\W+", "_", titulo_wikipedia(u)).strip("_").lower(),
              "autor": "Colaboradores de Wikipedia", "anio": "s. f.", "fecha": "s. f.",
              "titulo": titulo_wikipedia(u), "sitio": "Wikipedia", "url": u,
              "tipo": "wikipedia"} for u in sorted(urls)]
    # Artículos de temporada: versión concreta (revid) usada por src/cambios.py
    for ruta in sorted((config.CRUDOS / "wikipedia").glob("*.json")):
        a = json.loads(ruta.read_text(encoding="utf-8"))
        filas.append({"id": "wikitemp_" + ruta.stem.lower(),
                      "autor": "Colaboradores de Wikipedia", "anio": "s. f.", "fecha": "s. f.",
                      "titulo": f"{a['titulo']} [versión {a['revid']}]", "sitio": "Wikipedia",
                      "url": f"https://en.wikipedia.org/w/index.php?oldid={a['revid']}",
                      "tipo": "wikipedia"})
    return filas


def fuentes_datos():
    return [{"id": "footballdata", "autor": "Football-Data.co.uk", "anio": "s. f.",
             "fecha": "s. f.", "titulo": "Football results, statistics & soccer betting odds data",
             "sitio": "", "url": FOOTBALL_DATA, "tipo": "datos"}]


def letras(i):
    """a, b, ..., z, aa, ab, ... (hay más de 26 páginas de Wikipedia sin fecha)."""
    abc = string.ascii_lowercase
    return abc[i] if i < 26 else abc[i // 26 - 1] + abc[i % 26]


def todas():
    """Todas las fuentes con su sufijo a/b/c cuando comparten autor y año."""
    filas = fuentes_datos() + fuentes_prensa() + fuentes_wikipedia()
    grupos = {}
    for f in filas:
        grupos.setdefault((f["autor"], f["anio"]), []).append(f)
    for (_, anio), g in grupos.items():
        g.sort(key=lambda f: (f["titulo"].lower(), f["url"]))
        for i, f in enumerate(g):
            sufijo = letras(i) if len(g) > 1 else ""
            f["anio_cita"] = f"{anio}-{sufijo}" if (sufijo and anio == "s. f.") else anio + sufijo
    return filas


def referencia_apa(f):
    """Una referencia en Markdown (cursiva con asteriscos)."""
    fecha = f["fecha"] if f["anio"] != "s. f." else "s. f."
    if f["anio_cita"] != f["anio"]:
        fecha = fecha.replace(f["anio"], f["anio_cita"], 1) if f["anio"] != "s. f." else f["anio_cita"]
    autor = f["autor"] if f["autor"].endswith(".") else f["autor"] + "."
    partes = [f"{autor} ({fecha}). *{f['titulo']}*."]
    if f["sitio"]:
        partes.append(f"{f['sitio']}.")
    if f["tipo"] in ("wikipedia", "datos") or f["anio"] == "s. f.":
        partes.append(f"Recuperado el {CONSULTA}, de {f['url']}")
    else:
        partes.append(f["url"])
    return " ".join(partes)


def cita_texto(f):
    """Cita en el texto: (Autor, año)."""
    autor = f["autor"].split(",")[0] if re.match(r"^[^,]+, [A-Z]\.", f["autor"]) else f["autor"]
    return f"({autor}, {f['anio_cita']})"


def clave_bibtex(f):
    return f["id"]


def bibtex(f):
    anio = f["anio"] if f["anio"] != "s. f." else "s.f."
    autor = f["autor"] if "," in f["autor"] else "{" + f["autor"] + "}"
    campos = [f"  author = {{{autor}}}", f"  title = {{{f['titulo']}}}",
              f"  year = {{{anio}}}", f"  url = {{{f['url']}}}",
              f"  urldate = {{2026-12-10}}"]
    if f["sitio"]:
        campos.append(f"  howpublished = {{{f['sitio']}}}")
    return f"@misc{{{clave_bibtex(f)},\n" + ",\n".join(campos) + "\n}"


def ordenar(filas):
    return sorted(filas, key=lambda f: (f["autor"].lower(), f["anio"] == "s. f.", f["anio_cita"], f["titulo"].lower()))


def escribir():
    filas = ordenar(todas())
    secciones = {"datos": "Datos", "prensa": "Prensa", "wikipedia": "Wikipedia"}
    md = ["# Referencias (APA 7)", "",
          "Generado por `python -m src.referencias`. Fuentes abiertas y leídas hasta el "
          "10/12/2026; solo el artículo de Fichajes.net sobre Paco López es posterior "
          "(15/12/2026) y se usó únicamente para retirarlo de la lista.", ""]
    for clave, titulo in secciones.items():
        md += [f"## {titulo}", ""]
        md += [f"{referencia_apa(f)}\n" for f in filas if f["tipo"] == clave]
    (config.RAIZ / "REFERENCIAS.md").write_text("\n".join(md), encoding="utf-8")
    (config.RAIZ / "referencias.bib").write_text("\n\n".join(bibtex(f) for f in filas) + "\n",
                                                 encoding="utf-8")
    return filas


if __name__ == "__main__":
    n = len(escribir())
    print(f"{n} referencias escritas en REFERENCIAS.md y referencias.bib")
