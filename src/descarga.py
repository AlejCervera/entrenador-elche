"""Descarga los CSV de Football-Data.co.uk sin modificarlos.

Uso: python -m src.descarga

Cada fichero se baja una sola vez. En datos/manifiesto.csv queda su URL,
tamaño, huella SHA-256 y fecha de descarga, para que cualquiera pueda
comprobar que parte de los mismos datos.
"""
import csv
import datetime as dt
import hashlib
import time
import urllib.request

from src import config

MANIFIESTO = config.RAIZ / "datos" / "manifiesto.csv"


def ficheros() -> list[tuple[str, str]]:
    """Lista de (nombre local, URL) de todo lo que necesita el análisis."""
    lista = []
    for liga in config.LIGAS_EUROPA:
        primera = config.PRIMERA_TEMPORADA_LIGA.get(liga, config.PRIMERA_TEMPORADA)
        for a in range(primera, config.ULTIMA_TEMPORADA + 1):
            t = f"{a % 100:02d}{(a + 1) % 100:02d}"
            lista.append((f"{liga}_{t}.csv", f"{config.URL_BASE}/mmz4281/{t}/{liga}.csv"))
    for liga in config.LIGAS_UNICAS:
        lista.append((f"{liga}.csv", f"{config.URL_BASE}/new/{liga}.csv"))
    return lista


def bajar(url: str) -> bytes:
    peticion = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(peticion, timeout=60) as respuesta:
        contenido = respuesta.read()
    # Una página de error en HTML no es un CSV de partidos
    if b"HomeTeam" not in contenido[:2000] and b"Home," not in contenido[:2000]:
        raise ValueError("la respuesta no parece un CSV de partidos")
    return contenido


def main():
    config.CRUDOS.mkdir(parents=True, exist_ok=True)
    previas = {}
    if MANIFIESTO.exists():
        with MANIFIESTO.open(encoding="utf-8") as f:
            previas = {fila["fichero"]: fila for fila in csv.DictReader(f)}

    filas, fallos = [], []
    for nombre, url in ficheros():
        destino = config.CRUDOS / nombre
        if not destino.exists():
            try:
                destino.write_bytes(bajar(url))
                time.sleep(0.3)   # cortesía con el servidor
            except Exception as error:
                fallos.append((nombre, url, str(error)))
                continue
        contenido = destino.read_bytes()
        huella = hashlib.sha256(contenido).hexdigest()
        previa = previas.get(nombre)
        fecha = (previa["fecha_descarga"] if previa and previa["sha256"] == huella
                 else dt.date.today().isoformat())
        filas.append({"fichero": nombre, "url": url, "bytes": len(contenido),
                      "sha256": huella, "fecha_descarga": fecha})

    with MANIFIESTO.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(
            f, fieldnames=["fichero", "url", "bytes", "sha256", "fecha_descarga"])
        escritor.writeheader()
        escritor.writerows(filas)

    print(f"{len(filas)} ficheros disponibles, {len(fallos)} fallos")
    for fallo in fallos:
        print("FALLO:", *fallo)
    if fallos:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
