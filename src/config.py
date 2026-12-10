"""Constantes del proyecto. Las cifras de análisis copian PREREGISTRO.md."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CRUDOS = RAIZ / "datos" / "crudos"
MANUAL = RAIZ / "datos" / "manual"
SQL = RAIZ / "src" / "sql"
BD = RAIZ / "datos" / "elche.sqlite"
SALIDA = RAIZ / "salida"

FECHA_CORTE = "2026-12-10"
SEMILLA = 42
N_SIM = 10_000

URL_BASE = "https://www.football-data.co.uk"
# Ligas europeas: un CSV por temporada, con tiros, córners y faltas
LIGAS_EUROPA = ["SP1", "SP2", "E1", "F1", "F2", "B1", "G1", "P1"]
# Resto: un único CSV con todos los años, solo resultados y cuotas
LIGAS_UNICAS = ["ARG", "BRA", "MEX"]
PRIMERA_TEMPORADA = 2000   # 2000-01
ULTIMA_TEMPORADA = 2026    # 2026-27
# Football-Data no sirve Grecia antes de 2005-06. No afecta: la primera etapa
# griega analizada empieza en 2008 y el Elo solo necesita dos temporadas previas.
PRIMERA_TEMPORADA_LIGA = {"G1": 2005}

# Ternas 1X2 por orden de preferencia (PREREGISTRO, sección 2.1):
# cierre Pinnacle, cierre medio, media BetBrain, media previa, cierre Bet365, Bet365
CUOTAS_EUROPA = [
    ("PSCH", "PSCD", "PSCA"),
    ("AvgCH", "AvgCD", "AvgCA"),
    ("BbAvH", "BbAvD", "BbAvA"),
    ("AvgH", "AvgD", "AvgA"),
    ("B365CH", "B365CD", "B365CA"),
    ("B365H", "B365D", "B365A"),
]

# Estadísticas de partido (local, visitante) usadas en el bloque de estilo
ESTADISTICAS = {
    "tiros": ("HS", "AS"),
    "tiros_puerta": ("HST", "AST"),
    "corners": ("HC", "AC"),
    "faltas": ("HF", "AF"),
}

PESOS = {
    "rendimiento": 0.30,
    "estilo": 0.20,
    "plantilla": 0.20,
    "permanencia": 0.15,
    "coste": 0.10,
    "disponibilidad": 0.05,
}
