"""Cambios de entrenador en LaLiga y Segunda, 2012-13 a 2025-26.

Uso: python -m src.cambios

Fuente: tabla "Managerial changes" del artículo de cada temporada en la
Wikipedia en inglés. Se guarda el artículo crudo y se genera
datos/manual/cambios_entrenador.csv con un enlace a la revisión exacta.
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

from src import config

CARPETA = config.CRUDOS / "wikipedia"
SALIDA = config.MANUAL / "cambios_entrenador.csv"
TEMPORADAS = range(2012, 2026)
MESES = ("January|February|March|April|May|June|July|August|September|"
         "October|November|December")


def titulos() -> dict[str, str]:
    """{título del artículo: nombre local}."""
    salida = {}
    for a in TEMPORADAS:
        s = f"{a}–{(a + 1) % 100:02d}"
        salida[f"{s} La Liga"] = f"SP1_{a}"
        salida[f"{s} Segunda División"] = f"SP2_{a}"
    return salida


def descargar() -> None:
    """Pide todos los artículos en una sola llamada a la API."""
    nombres = titulos()
    if all((CARPETA / f"{n}.json").exists() for n in nombres.values()):
        return
    CARPETA.mkdir(parents=True, exist_ok=True)
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "prop": "revisions", "rvprop": "ids|content",
        "rvslots": "main", "titles": "|".join(nombres), "redirects": 1,
        "format": "json", "formatversion": 2})
    peticion = urllib.request.Request(
        url, headers={"User-Agent": "analisis-futbol-academico/1.0"})
    for intento in range(4):
        try:
            with urllib.request.urlopen(peticion, timeout=60) as respuesta:
                datos = json.load(respuesta)["query"]
            break
        except urllib.error.HTTPError as error:
            if error.code != 429 or intento == 3:
                raise
            time.sleep(int(error.headers.get("Retry-After") or 30))
    anterior = {c["to"]: c["from"]
                for clave in ("normalized", "redirects") for c in datos.get(clave, [])}
    for pagina in datos["pages"]:
        titulo = pagina["title"]
        while titulo not in nombres and titulo in anterior:
            titulo = anterior[titulo]
        revision = pagina["revisions"][0]
        (CARPETA / f"{nombres[titulo]}.json").write_text(json.dumps({
            "titulo": pagina["title"], "revid": revision["revid"],
            "wikitext": revision["slots"]["main"]["content"]},
            ensure_ascii=False), encoding="utf-8")


def limpiar(texto: str) -> str:
    """Quita referencias, comentarios, plantillas decorativas y enlaces."""
    texto = re.sub(r"<!--.*?-->", "", texto, flags=re.S)
    texto = re.sub(r"<ref[^>]*/>", "", texto)
    texto = re.sub(r"<ref[^>]*>.*?</ref>", "", texto, flags=re.S)
    texto = re.sub(r"\{\{(?:dts|date)\|(?:[^{}|]*=[^{}|]*\|)*([^{}]*)\}\}", r"\1", texto,
                   flags=re.I)
    texto = re.sub(r"\{\{sort\|[^{}|]*\|([^{}]*)\}\}", r"\1", texto, flags=re.I)
    texto = re.sub(r"\{\{(?:flagicon|flag icon|efn|refn|sfn|cite)[^{}]*\}\}", "", texto,
                   flags=re.I)
    texto = re.sub(r"\[\[(?:[^\[\]|]*\|)?([^\[\]|]*)\]\]", r"\1", texto)
    return re.sub(r"<[^>]+>|''+", " ", texto)


def leer_tabla(tabla: str) -> list[list[str]]:
    """Convierte una tabla wiki en cuadrícula, repitiendo celdas con rowspan."""
    filas, pendientes = [], {}   # pendientes: {columna: (filas restantes, valor)}
    for bloque in re.split(r"^\s*\|-.*$", tabla, flags=re.M):
        celdas = []
        for linea in bloque.split("\n"):
            linea = linea.strip()
            if linea.startswith(("{|", "|}", "|+")):
                continue
            if linea.startswith(("|", "!")):
                celdas.extend(re.split(r"\|\||!!", linea[1:]))
            elif celdas and linea:
                celdas[-1] += " " + linea
        if not celdas:
            continue
        fila, columna = [], 0
        while celdas or any(c >= columna for c in pendientes):
            if columna in pendientes:
                quedan, valor = pendientes.pop(columna)
                if quedan > 1:
                    pendientes[columna] = (quedan - 1, valor)
            elif celdas:
                celda = celdas.pop(0)
                atributos, separador, contenido = celda.partition("|")
                if not (separador and "=" in atributos and "{{" not in atributos):
                    atributos, contenido = "", celda
                valor = " ".join(contenido.split()).lstrip("| ")
                repetir = re.search(r"rowspan\s*=\s*\"?(\d+)", atributos)
                if repetir and int(repetir.group(1)) > 1:
                    pendientes[columna] = (int(repetir.group(1)) - 1, valor)
            else:
                valor = ""
            fila.append(valor)
            columna += 1
        filas.append(fila)
    return filas


def fecha(texto: str) -> str | None:
    m = re.search(rf"(\d{{1,2}})\s+({MESES})\s+(\d{{4}})", texto)
    if m:
        return pd.Timestamp(f"{m[1]} {m[2]} {m[3]}").strftime("%Y-%m-%d")
    m = re.search(rf"({MESES})\s+(\d{{1,2}}),?\s+(\d{{4}})", texto)
    if m:
        return pd.Timestamp(f"{m[2]} {m[1]} {m[3]}").strftime("%Y-%m-%d")
    m = re.search(r"(\d{4})[-|](\d{1,2})[-|](\d{1,2})", texto)
    if m:
        return f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}"
    return None


def extraer(wikitexto: str) -> list[dict]:
    """Filas de la tabla de cambios: equipo, entrante y fechas."""
    inicio = re.search(r"^=+\s*Managerial changes\s*=+", wikitexto, flags=re.M | re.I)
    resto = limpiar(wikitexto[inicio.end():])
    tabla = resto[resto.index("{|"):]
    tabla = tabla[:re.search(r"^\s*\|\}", tabla, flags=re.M).start()]
    filas = leer_tabla(tabla)
    cabecera = [c.lower() for c in filas[0]]

    def columna(*claves):
        return next(i for i, c in enumerate(cabecera) if any(k in c for k in claves))

    equipo = columna("team", "club")
    saliente = columna("outgoing")
    vacante = columna("vacancy")
    entrante = columna("replaced", "incoming", "replacement")
    nombramiento = columna("appointment")
    salida = []
    for fila in filas[1:]:
        fila = fila + [""] * (len(cabecera) - len(fila))
        salida.append({
            "equipo_wiki": fila[equipo], "saliente": fila[saliente],
            "entrante": fila[entrante], "fecha_vacante": fecha(fila[vacante]),
            "fecha_nombramiento": fecha(fila[nombramiento])})
    return salida


def main():
    descargar()
    todos = []
    for nombre in titulos().values():
        articulo = json.loads((CARPETA / f"{nombre}.json").read_text(encoding="utf-8"))
        liga, anio = nombre.split("_")
        enlace = f"https://en.wikipedia.org/w/index.php?oldid={articulo['revid']}"
        for fila in extraer(articulo["wikitext"]):
            todos.append({"liga": liga, "temporada": f"{anio}-{(int(anio) + 1) % 100:02d}",
                          **fila, "fuente_url": enlace})
    tabla = pd.DataFrame(todos)
    tabla.to_csv(SALIDA, index=False)
    sin_fecha = tabla[tabla["fecha_nombramiento"].isna() & tabla["fecha_vacante"].isna()]
    print(f"{len(tabla)} cambios; sin ninguna fecha: {len(sin_fecha)}")
    if len(sin_fecha):
        print(sin_fecha[["liga", "temporada", "equipo_wiki", "saliente", "entrante"]]
              .to_string(index=False))


if __name__ == "__main__":
    main()
