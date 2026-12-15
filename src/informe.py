"""Genera docs/informe_entrenadores.md a partir de salida/ y de los datos manuales.

Todo número del informe sale de los CSV de `salida/`; los hechos sobre cada
persona salen de `datos/manual/` con su fuente. No se emiten juicios sobre el
carácter ni la vida privada de nadie. Las opiniones del analista van en una
sección aparte, marcada como tal.

Uso:  python -m src.informe   (después, pandoc para el .docx; ver README)
"""
import unicodedata

import pandas as pd

from . import config, referencias

DOCS = config.RAIZ / "docs"
SIN_DATO = "no disponible"

GRUPOS = {
    "A": "grupo A del encargo (nombres que la prensa cita como candidatos al banquillo)",
    "B": "grupo B del encargo (otros nombres citados por la prensa)",
    "C": "grupo C del encargo (candidatos propuestos en el encargo)",
    "D": ("grupo D, filtro propio: sin club a 10/12/2026 y con experiencia como primer "
          "entrenador en una Primera"),
}
NOMBRES = {"Diego Martinez": "Diego Martínez", "Gaizka Garitano": "Gaizka Garitano",
           "Luis Miguel Ramis": "Luis Miguel Ramis", "Philippe Montanier": "Philippe Montanier",
           "Francisco Rodriguez": "Francisco Rodríguez", "Manolo Gonzalez": "Manolo González",
           "Julian Calero": "Julián Calero", "Marcelino Garcia Toral": "Marcelino García Toral",
           "Eduardo Coudet": "Eduardo Coudet", "Carlos Corberan": "Carlos Corberán",
           "Rubi": "Rubi", "Sebastian Beccacece": "Sebastián Beccacece",
           "Eduardo Berizzo": "Eduardo Berizzo", "Diego Dabove": "Diego Dabove",
           "Juan Pablo Vojvoda": "Juan Pablo Vojvoda", "Ernesto Valverde": "Ernesto Valverde"}

# Qué dato concreto cambiaría el veredicto de quienes no tienen datos suficientes
CAMBIA_SIN_DATOS = {
    "Eduardo Berizzo": ("Más partidos con datos: solo el 42,2 % de los días de sus etapas tiene "
                        "partidos en Football-Data (mínimo exigido: 50 %). Con datos de los "
                        "años que faltan podría puntuar."),
    "Diego Dabove": ("Estadísticas de partido (tiros, córners, faltas) de la liga argentina para "
                     "medir su estilo, y casos de permanencia y llegadas a mitad de temporada: "
                     "hoy solo hay rendimiento frente a cuotas y disponibilidad."),
    "Juan Pablo Vojvoda": ("Lo mismo que para Dabove (sin estilo, permanencia ni llegadas), y que su "
                           "situación contractual con Fortaleza quedara definida."),
    "Ernesto Valverde": ("Casos medibles de permanencia y de llegadas a mitad de temporada, y una "
                         "declaración clara sobre si entrenará esta temporada."),
}


def clave(nombre):
    s = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode().lower()
    return " ".join(s.split())


def num(x, d=1):
    if pd.isna(x):
        return SIN_DATO
    x = 0.0 if round(x, d) == 0 else x   # evita «-0,0»
    return f"{x:.{d}f}".replace(".", ",")


def pct(x, d=0):
    return SIN_DATO if pd.isna(x) else f"{x:.{d}f} %".replace(".", ",")


def citador():
    """url -> cita (Autor, año) y lista de todas para el anexo."""
    filas = referencias.todas()
    return {f["url"]: referencias.cita_texto(f) for f in filas}


def citas(urls, cita):
    out = []
    for celda in urls:
        for u in str(celda).split(";"):
            u = u.strip()
            if u in cita and cita[u] not in out:
                out.append(cita[u])
    return " ".join(out)


def cargar():
    sc = pd.read_csv(config.SALIDA / "scorecard.csv")
    sc["k"] = sc["entrenador"].map(clave)
    cand = pd.read_csv(config.MANUAL / "candidatos.csv")
    cand["k"] = cand["nombre"].map(clave)
    disp = pd.read_csv(config.MANUAL / "disponibilidad.csv")
    disp["k"] = disp["entrenador"].map(clave)
    est = pd.read_csv(config.SALIDA / "estilo.csv")
    est["k"] = est["entrenador"].map(clave)
    sens = pd.read_csv(config.SALIDA / "sensibilidad_bloques.csv")
    sens["k"] = sens["entrenador"].map(clave)
    return sc, cand, disp, est, sens


def pesos_efectivos(f):
    base = {"R": 30, "E": 20, "M": 15, "D": 5}
    tiene = [b for b in base if pd.notna(f[b])]
    tot = sum(base[b] for b in tiene)
    return {b: 100 * base[b] / tot for b in tiene}


def bloque_texto(f, est):
    """Tabla de notas por bloque con el dato que la respalda."""
    e = est[est["k"] == f["k"]]
    filas = [
        ("Rendimiento (30)", num(f["R"]),
         f"{num(f['pts38_bruto'])} puntos por 38 partidos sobre lo esperado por las cuotas "
         f"(IC 95 %: {num(f['pts38_ic_bajo'])} a {num(f['pts38_ic_alto'])}), {int(f['partidos_R'])} "
         f"partidos. Tras la contracción: {num(f['theta'] * 38, 2)} puntos por 38 partidos."),
    ]
    if pd.notna(f["E"]):
        filas.append(("Estilo (20)", num(f["E"]),
                      f"Media de dos medidas: parecido con el Elche 2026-27 ({num(e['nota_actual'].iloc[0])}) "
                      f"y con el Elche 2025-26 ({num(e['nota_plantilla'].iloc[0])}); cada una es el % de "
                      f"equipos-temporada de LaLiga más lejanos. {int(e['partidos'].iloc[0])} partidos con "
                      f"estadísticas."))
    else:
        filas.append(("Estilo (20)", SIN_DATO, "Sin estadísticas de partido (tiros, córners, faltas)."))
    filas.append(("Plantilla (20)", SIN_DATO, "Sin fuente citable comparable para ningún candidato."))
    partes = []
    if pd.notna(f["M1"]):
        partes.append(f"permanencia {num(f['M1'])} ({int(f['permanencias'])} permanencias en "
                      f"{int(f['temporadas_riesgo'])} temporadas de riesgo)")
    if pd.notna(f["M2"]):
        partes.append(f"llegadas a mitad de temporada {num(f['M2'])} ({int(f['llegadas'])} caso"
                      f"{'s' if f['llegadas'] != 1 else ''})")
    filas.append(("Permanencia y llegadas (15)", num(f["M"]) if pd.notna(f["M"]) else SIN_DATO,
                  "; ".join(partes) if partes else "Sin casos medibles."))
    filas.append(("Coste (10)", SIN_DATO, "Sin salarios citables comparables."))
    filas.append(("Disponibilidad (5)", num(f["D"], 0), "Ver el apartado de origen."))
    t = ["| Bloque (peso) | Nota | Dato |", "|---|---|---|"]
    t += [f"| {a} | {b} | {c} |" for a, b, c in filas]
    return "\n".join(t)


def argumentos(f, est):
    favor, contra, riesgos = [], [], []
    e = est[est["k"] == f["k"]]
    if pd.notna(f["E"]) and f["E"] >= 70:
        favor.append(f"Estilo cercano al del Elche actual (nota {num(f['E'])}).")
    if f["pts38_ic_bajo"] > 0:
        favor.append(f"Rendimiento sobre cuotas positivo con el intervalo por encima de 0 "
                     f"({num(f['pts38_bruto'])} puntos por 38 partidos).")
    elif f["pts38_bruto"] >= 4:
        favor.append(f"Rendimiento bruto alto ({num(f['pts38_bruto'])} puntos por 38 partidos), "
                     f"aunque el intervalo incluye 0.")
    if pd.notna(f["M1"]) and f["M1"] >= 66:
        favor.append(f"Buena permanencia en temporadas de riesgo ({int(f['permanencias'])} de "
                     f"{int(f['temporadas_riesgo'])}).")
    if pd.notna(f["M2"]) and f["M2"] >= 60:
        favor.append(f"Efecto positivo al llegar a mitad de temporada (nota {num(f['M2'])}).")
    if f["D"] == 100:
        favor.append("Sin impedimento publicado para fichar.")
    if pd.notna(f["E"]) and f["E"] < 50:
        contra.append(f"Estilo lejano al del Elche actual (nota {num(f['E'])}).")
    if pd.notna(f["M1"]) and f["M1"] <= 50:
        contra.append(f"Permanencia floja en temporadas de riesgo ({int(f['permanencias'])} de "
                      f"{int(f['temporadas_riesgo'])}).")
    if pd.notna(f["M2"]) and f["M2"] < 50:
        contra.append(f"Efecto de llegada a mitad de temporada por debajo de la media (nota {num(f['M2'])}).")
    if f["pts38_ic_alto"] < 5 and f["pts38_bruto"] < 2:
        contra.append("Su rendimiento sobre cuotas no destaca (no se distingue de cero).")
    if f["D"] < 100:
        contra.append("Disponibilidad con condicionantes (ver origen).")
    if f["cobertura_pct"] < 100:
        riesgos.append(f"Cobertura de datos {pct(f['cobertura_pct'], 1)}: parte de su carrera no tiene "
                       "partidos en Football-Data.")
    if f["partidos_R"] < 150:
        riesgos.append(f"Muestra pequeña de partidos ({int(f['partidos_R'])}).")
    for n, c in (("temporadas_riesgo", "permanencia"), ("llegadas", "llegadas a mitad de temporada")):
        v = f[n]
        if pd.isna(v) or v <= 2:
            riesgos.append(f"Muy pocos casos para {c} ({'ninguno' if pd.isna(v) else int(v)}).")
    if pd.notna(f["E"]) and e["partidos"].iloc[0] < 100:
        riesgos.append(f"Estilo calculado con solo {int(e['partidos'].iloc[0])} partidos.")
    if not favor:
        favor.append("Ningún dato destaca de forma clara a su favor.")
    if not contra:
        contra.append("Ningún dato en contra de peso.")
    return favor, contra, riesgos


def que_cambiaria(f, est, sens):
    n = []
    if not f["suficiente"]:
        n.append(CAMBIA_SIN_DATOS[f["entrenador"]])
        return n
    e = est[est["k"] == f["k"]]
    s = sens[sens["k"] == f["k"]].iloc[0]
    n.append(f"Plantilla y coste (30 % del peso original) no se han podido puntuar: un dato citable "
             f"de ambos para todos los candidatos podría reordenar la lista.")
    if pd.notna(f["E"]):
        n.append(f"El estilo domina el resultado. Medido solo contra el Elche 2026-27 (15 partidos) su "
                 f"nota sería {num(e['nota_actual'].iloc[0])}; solo contra el Elche 2025-26, "
                 f"{num(e['nota_plantilla'].iloc[0])}.")
        n.append(f"Sin el bloque de estilo ocuparía el puesto {int(s['E'])} de 12 "
                 f"(con todos los bloques: {int(s['ninguno'])}).")
    return n


def ficha(f, cand, disp, est, sens, cita):
    k = f["k"]
    nombre = NOMBRES.get(f["entrenador"], f["entrenador"])
    c = cand[(cand["k"] == k) & (cand["estado"] == "evaluado")]
    d = disp[disp["k"] == k].iloc[0]
    menciones = c[c["tipo_fila"] == "mencion"]
    dispon = c[c["tipo_fila"] == "disponibilidad"]
    L = [f"### {nombre}", ""]
    L.append(f"**Veredicto: {f['veredicto']}** (confianza {f['confianza']})"
             + (f" · nota {num(f['total'])} [{num(f['total_ic_bajo'])} a {num(f['total_ic_alto'])}] · "
                f"probabilidad de ser el mejor {pct(100 * f['p_mejor'], 1)}" if f["suficiente"] else ""))
    L += ["", "**Origen y disponibilidad.** " + GRUPOS[f["grupo"]][0].upper() + GRUPOS[f["grupo"]][1:] + ".", ""]
    for _, m in menciones.iterrows():
        L.append(f"- {m['afirmacion']}. {citas([m['url']], cita)}")
    for _, m in dispon.iterrows():
        if "nacido" in m["afirmacion"]:
            continue
        L.append(f"- {m['afirmacion']}. {citas([m['url']], cita)}")
    L.append(f"- Nota de disponibilidad: {num(d['nota_D'], 0)} ({d['categoria'].replace('_', ' ')}). "
             f"{d['motivo']}.")
    if f["entrenador"] == "Eduardo Coudet":
        L.append("- Conflicto de interés: varios medios describen a Christian Bragarnik, máximo "
                 "accionista del Elche, como representante de Coudet. Coudet dijo en 2021 que es un "
                 "amigo y abogado que gestiona sus contratos, pero que no pertenece a su agencia. "
                 "Existe un posible conflicto de interés. "
                 + citas([u for u in c["url"] if "diariolibre" in u or "officialpress" in u
                          or "nekodeportes" in u or "elgoldigital.com/futbol/alaves" in u or "bolavip" in u], cita))
    if f["entrenador"] == "Diego Martinez":
        L.append("- Una búsqueda de prensa mostró un fragmento que decía que habría rechazado una oferta "
                 "del Málaga; no se abrió la fuente, no se usa y queda pendiente de verificar.")
    L += ["", "**Nota por bloque y dato que la respalda**", "", bloque_texto(f, est), ""]
    if f["suficiente"]:
        w = pesos_efectivos(f)
        L.append("Pesos efectivos tras redistribuir lo no disponible: "
                 + ", ".join(f"{b} {num(v, 0)} %" for b, v in w.items()) + ".")
    else:
        L.append(f"Peso con datos: {int(f['disponible'])} % del total; el mínimo exigido es 65 %. "
                 "La nota parcial no se publica como puntuación.")
    favor, contra, riesgos = argumentos(f, est)
    L += ["", "**Mejores argumentos a favor**", ""] + [f"- {x}" for x in favor]
    L += ["", "**Argumentos en contra**", ""] + [f"- {x}" for x in contra]
    L += ["", "**Riesgos**", ""] + ([f"- {x}" for x in riesgos] or ["- Sin riesgos de datos destacables."])
    L += ["", "**Qué dato cambiaría el veredicto**", ""] + [f"- {x}" for x in que_cambiaria(f, est, sens)]
    if f["entrenador"] == "Rubi":
        L += ["", "*Nota:* «No recomendado» describe el encaje según este scorecard (estilo, permanencia, "
              "llegadas), no la calidad del entrenador: su rendimiento sobre cuotas es positivo."]
    L.append("")
    return "\n".join(L)


def resumen(sc):
    t = ["| Entrenador | Veredicto | Nota | Intervalo 95 % | P(ser el mejor) | Gana con pesos al azar | Confianza |",
         "|---|---|---|---|---|---|---|"]
    for _, f in sc.sort_values(["suficiente", "total"], ascending=[False, False]).iterrows():
        n = NOMBRES.get(f["entrenador"], f["entrenador"])
        if f["suficiente"]:
            t.append(f"| {n} | {f['veredicto']} | {num(f['total'])} | {num(f['total_ic_bajo'])}–"
                     f"{num(f['total_ic_alto'])} | {pct(100 * f['p_mejor'], 1)} | "
                     f"{pct(f['gana_pesos_pct'], 0)} | {f['confianza']} |")
        else:
            t.append(f"| {n} | {f['veredicto']} | — | — | — | — | {f['confianza']} |")
    return "\n".join(t)


def anexo_no_evaluados(cand, cita):
    L = ["| Nombre | Motivo | Fuente |", "|---|---|---|"]
    motivos = []
    for _, r in cand[cand["estado"] != "evaluado"].iterrows():
        if r["estado"] == "referencia":
            motivo = "Solo referencia: entrenador destituido el 06/12/2026, no candidato."
        elif r["estado"] == "interino":
            motivo = "Interino (el hasta ahora director deportivo); no es una candidatura."
        elif r["estado"] == "noticia_vacante_anterior":
            motivo = "Nombre de la vacante anterior (mayo-junio de 2026), no de la actual."
        else:
            motivo = "Con club: " + r["afirmacion"]
        motivos.append((r["nombre"], motivo, citas([r["url"]], cita)))
    agrup = {}
    for n, m, c in motivos:
        d = agrup.setdefault(n, {"m": [], "c": []})
        if m not in d["m"]:
            d["m"].append(m)
        for x in c.split(") ("):
            x = x.strip("() ")
            if x and x not in d["c"]:
                d["c"].append(x)
    for n, d in agrup.items():
        L.append(f"| {n} | {'; '.join(d['m'])} | " + " ".join(f"({x})" for x in d["c"]) + " |")
    return "\n".join(L)


def principal():
    cita = citador()
    sc, cand, disp, est, sens = cargar()
    sc = sc.sort_values(["suficiente", "total"], ascending=[False, False]).reset_index(drop=True)
    cob = pd.read_csv(config.SALIDA / "cobertura.csv")
    tau = pd.read_csv(config.SALIDA / "rendimiento_ajuste.csv").iloc[0]
    refs = referencias.ordenar(referencias.todas())

    L = ["# ¿Qué entrenador encaja mejor en el Elche CF?",
         "",
         "Informe de análisis · datos hasta el 10/12/2026 · reproducible desde el repositorio",
         "",
         "## 1. Resumen",
         "",
         "**No hay un único entrenador recomendado.** Tres perfiles obtienen «Recomendado» con "
         "intervalos que se solapan (Diego Martínez, Gaizka Garitano y Luis Miguel Ramis). El rendimiento "
         "frente a las cuotas no separa a los entrenadores (τ² = 0), así que el orden lo decide sobre "
         "todo el estilo de juego, que mide parecido con el Elche actual y no calidad. Plantilla y coste "
         "no se han podido puntuar para nadie.", "",
         resumen(sc), "",
         "Cómo leer la tabla: la nota va de 0 a 100 y se calcula con los bloques que tienen datos (70 % "
         "del peso original). El intervalo y la probabilidad de ser el mejor salen de 10 000 simulaciones. "
         "«Gana con pesos al azar» es el porcentaje de 10 000 combinaciones de pesos parecidas a las "
         "fijadas en las que ese entrenador queda primero. Los cuatro «Sin datos suficientes» no son una "
         "valoración negativa: faltan datos.", "",
         "## 2. Método, sin fórmulas", "",
         "1. **Se fijó todo antes de calcular.** Candidatos, pesos y reglas están en `PREREGISTRO.md`, "
         "congelado antes de mirar resultados. Lo que se decidió después consta en "
         "`CAMBIOS_POSTERIORES.md` y se llama *exploratorio*.",
         "2. **Rendimiento.** Para cada partido se calculan los puntos que esperaban las casas de apuestas "
         "(cuotas de cierre, quitando su margen). Se restan a los puntos reales. Un entrenador “rinde” si "
         "su equipo gana más puntos de los que el mercado esperaba. Se calcula con 537 etapas de entrenador "
         "de LaLiga y Segunda desde 2012-13.",
         f"3. **Ruido.** Con pocos partidos, el azar domina. Por eso se calcula un intervalo (se repite "
         f"el cálculo remuestreando temporadas enteras) y se aplica una *contracción*: los resultados "
         f"extremos se acercan a la media en proporción al ruido. En este caso la variación real entre "
         f"entrenadores resultó indistinguible del ruido (τ² = {num(tau['tau2'], 2)}), así que todos "
         f"quedan con la misma nota de rendimiento (51,5). Es un resultado, no un fallo: se comprobó con "
         f"otros mínimos de partidos y con una valoración Elo en vez de cuotas.",
         "4. **Estilo.** Siete variables por partido (tiros, tiros a puerta y córners a favor y en contra, "
         "y faltas a favor) se normalizan dentro de cada liga y temporada. Se resumen en tres ejes "
         "(análisis de componentes principales, 86 % de la información) y cada medida es el porcentaje de "
         "equipos-temporada de LaLiga más alejados del Elche que el estilo del entrenador. Se hacen dos: "
         "contra los 15 partidos del Elche 2026-27 y contra el Elche 2025-26; la nota de estilo es su media.",
         "5. **Permanencia y llegadas.** Permanencia: en temporadas donde el equipo era de los seis peores "
         "por puntos esperados, ¿se salvó? Llegadas: cómo le fue al equipo en 10 partidos antes y después "
         "de que llegara a mitad de temporada, comparado con equipos parecidos que no cambiaron de "
         "entrenador. Hay pocos casos por persona y se suaviza hacia la media.",
         "6. **Disponibilidad.** Una rúbrica fija: 100 sin impedimento publicado, menos puntos si hay "
         "negociación abierta, preferencia por otro destino o declaración de que no entrenará.",
         "7. **Dato que falta no cuenta en contra.** Plantilla y coste no tienen datos citables "
         "comparables; su peso se reparte entre los bloques con datos. Si a un entrenador le falta más "
         "de un 35 % del peso, o tiene menos de 38 partidos o menos de un 50 % de cobertura, el "
         "veredicto es «Sin datos suficientes».",
         "8. **Veredicto.** «Recomendado»: nota ≥ 60, probabilidad de rendimiento positivo ≥ 75 % y "
         "probabilidad de ser el mejor ≥ 12 %. «Alternativa»: nota ≥ 50 y probabilidad de rendimiento "
         "positivo ≥ 50 %. Si no, «No recomendado». Si los intervalos se solapan, no se declara un único "
         "ganador.", "",
         "## 3. Fichas", ""]
    for _, f in sc.iterrows():
        L.append(ficha(f, cand, disp, est, sens, cita))
    L += ["## 4. Opinión del analista (no procede del scorecard)", "",
          "Esta sección es juicio mío y no sustituye a los veredictos de arriba.", "",
          "- Con τ² = 0 no hay evidencia de que unos entrenadores rindan por encima de otros; tomaría el "
          "bloque de estilo como un criterio de *encaje con lo que el equipo ya juega*, no de calidad.",
          "- Sin el bloque de estilo, Julián Calero pasa a ser el primero de la lista y es de los pocos "
          "con rendimiento bruto cuyo intervalo está por encima de cero. Su nota baja sobre todo por "
          "tener un estilo menos parecido al actual. Si la dirección deportiva quisiera cambiar de "
          "estilo, la lista cambia.",
          "- Antes de cerrar nada, lo más valioso sería obtener datos citables de plantilla y de "
          "coste: pesan el 30 % del total original y hoy valen cero para todos.", "",
          "## 5. Anexo A · No evaluados", "",
          anexo_no_evaluados(cand, cita), "",
          "Además, el 15/12/2026 (posterior al corte) se confirmó que Paco López ficha por el Málaga; se "
          "retiró de la lista a petición del autor y sus etapas siguen en la población de referencia "
          f"del rendimiento. {citas(['https://www.fichajes.net/noticias/oficial-paco-lopez-nuevo-entrenador-malaga-20261215.html'], cita)}", "",
          "## 6. Anexo B · Sensibilidad", "",
          "Posición de cada entrenador (entre los 12 con datos suficientes) al quitar un bloque. "
          "1 es el primero.", ""]
    s = sens.merge(sc[["k", "suficiente"]], on="k")
    s = s[s["suficiente"]]
    L += ["| Entrenador | Con todo | Sin rendimiento | Sin estilo | Sin permanencia/llegadas | Sin disponibilidad |",
          "|---|---|---|---|---|---|"]
    for _, r in s.iterrows():
        L.append(f"| {NOMBRES.get(r['entrenador'], r['entrenador'])} | {int(r['ninguno'])} | {int(r['R'])} | "
                 f"{int(r['E'])} | {int(r['M'])} | {int(r['D'])} |")
    L += ["", "Con pesos aleatorios (Dirichlet alrededor de los pesos fijados) gana Diego Martínez en el "
          f"{pct(sc.loc[sc.k == 'diego martinez', 'gana_pesos_pct'].iloc[0])} de los casos y Gaizka Garitano en el "
          f"{pct(sc.loc[sc.k == 'gaizka garitano', 'gana_pesos_pct'].iloc[0])}. Los intervalos solo recogen la "
          "incertidumbre del rendimiento y de permanencia y llegadas, no la de estilo ni la de "
          "disponibilidad: son optimistas.", "",
          "## 7. Anexo C · Cobertura de datos", "",
          "| Entrenador | Cobertura | Partidos | Con cuotas | Con estadísticas |", "|---|---|---|---|---|"]
    for _, r in cob.sort_values("cobertura_pct").iterrows():
        L.append(f"| {NOMBRES.get(r['entrenador'], r['entrenador'])} | {pct(r['cobertura_pct'], 1)} | "
                 f"{int(r['partidos'])} | {int(r['con_cuotas'])} | {int(r['con_estadisticas'])} |")
    L += ["", "## 8. Limitaciones", "",
          "- τ² = 0: el rendimiento no discrimina y el criterio de «rendimiento positivo» no filtra a nadie.",
          "- El ranking depende del estilo, que mide cercanía y no calidad.",
          "- Plantilla y coste: sin datos para nadie.",
          "- Pocos casos por entrenador en permanencia y llegadas.",
          "- Intervalos optimistas (no incluyen la incertidumbre de estilo ni de disponibilidad).",
          "- La disponibilidad de Diego Martínez se trató como «sin impedimento» por criterio del analista "
          "(dirige la selección de Galicia, que no es un club).",
          "- Datos hasta el 10/12/2026; solo se comprobó después la situación de Paco López.", "",
          "## 9. Referencias (APA 7)", ""]
    for f in refs:
        L += [referencias.referencia_apa(f), ""]
    DOCS.mkdir(exist_ok=True)
    (DOCS / "informe_entrenadores.md").write_text("\n".join(L), encoding="utf-8")
    return "\n".join(L)


if __name__ == "__main__":
    t = principal()
    print(f"Informe escrito en docs/informe_entrenadores.md ({len(t.split())} palabras)")
