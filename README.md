# ¿Qué entrenador encaja mejor en el Elche CF?

Análisis reproducible en Python y SQL de 16 candidatos al banquillo, con datos a **10 de diciembre de 2026**.

> **Estado: análisis completo.** Resultado en una frase: **no hay un único recomendado**; tres nombres quedan por delante y sus intervalos se solapan.
>
> Para leerlo: [notebook de análisis](notebooks/analisis.ipynb) · [referencias APA 7](REFERENCIAS.md) (y [referencias.bib](referencias.bib) para Zotero). El informe con una ficha por entrenador se genera con `python -m src.informe` (ver «Informe»).

## Primer resultado

**Con estos datos no se puede afirmar que ningún candidato rinda mejor que otro.**

Se compara lo que cada técnico consiguió con lo que esperaban las cuotas de apuestas. En bruto hay diferencias, pero al descontar el efecto del azar desaparecen: en 537 etapas de entrenadores en LaLiga y Segunda, la dispersión entre ellos no supera la que produciría la pura suerte. Con un Elo propio en lugar de las cuotas ocurre lo mismo.

No significa que los entrenadores den igual. Significa que las cuotas ya tienen en cuenta quién entrena y que, con estos datos, nadie demuestra superarlas de forma sostenida.

### Lo que consiguió cada uno (sin corregir el azar)

Puntos por cada 38 partidos de liga por encima de lo esperado según las cuotas.

| Técnico | Partidos | Puntos extra | Intervalo 95 % |
|---|---:|---:|---|
| Julián Calero | 188 | +7,1 | +1,9 a +10,6 |
| Diego Martínez | 228 | +5,2 | 0,0 a +10,3 |
| Marcelino García Toral | 665 | +5,2 | +2,1 a +8,0 |
| Carlos Corberán | 259 | +4,3 | −1,9 a +10,8 |
| Diego Dabove | 278 | +4,2 | −1,5 a +10,5 |
| Rubi | 413 | +3,6 | +0,3 a +6,5 |
| Luis Miguel Ramis | 302 | +2,9 | −2,7 a +7,8 |
| Philippe Montanier | 523 | +2,8 | −0,1 a +5,8 |
| Francisco Rodríguez | 274 | +1,9 | −3,2 a +6,2 |
| Ernesto Valverde | 685 | +1,9 | −1,5 a +5,1 |
| Sebastián Beccacece | 192 | +1,7 | −5,7 a +10,0 |
| Gaizka Garitano | 347 | +1,5 | −4,6 a +6,5 |
| Juan Pablo Vojvoda | 254 | +1,1 | −5,3 a +6,3 |
| Manolo González | 98 | +0,7 | −7,5 a +5,0 |
| Eduardo Coudet | 342 | 0,0 | −5,1 a +4,9 |
| Eduardo Berizzo * | 186 | −0,4 | −5,9 a +3,8 |

\* Solo el 42 % de su carrera está en los datos.

Los intervalos se solapan casi por completo, y con 16 técnicos comparados es esperable que alguno destaque por casualidad.

## Scorecard

![Scorecard por bloques](figuras/3_scorecard.png)

| Técnico | Veredicto | Nota | Intervalo 95 % | Prob. de ser el mejor | Confianza |
|---|---|---:|---|---:|---|
| Diego Martínez | Recomendado | 69 | 61 a 76 | 45 % | Media |
| Garitano | Recomendado | 69 | 63 a 74 | 33 % | Media |
| Ramis | Recomendado | 67 | 61 a 72 | 12 % | Media |
| Montanier | Alternativa | 65 | 56 a 71 | 8 % | Media |
| Francisco Rodríguez | Alternativa | 64 | 59 a 68 | 1 % | Media |
| Manolo González | Alternativa | 63 | 57 a 68 | 0 % | Media |
| Calero | Alternativa | 63 | 54 a 67 | 0 % | Media |
| Marcelino | Alternativa | 60 | 54 a 64 | 0 % | Media |
| Coudet | Alternativa | 58 | 53 a 63 | 0 % | Media |
| Corberán | Alternativa | 54 | 49 a 58 | 0 % | Media |
| Rubi | No recomendado | 49 | 45 a 54 | 0 % | Media |
| Beccacece | No recomendado | 43 | 39 a 49 | 0 % | Media |

**Sin datos suficientes** (no puntúan): Berizzo (42 % de cobertura), Dabove, Vojvoda y Valverde (les faltan bloques).

**Cómo leerlo, con cautela:**

- **Martínez, Garitano y Ramis** salen por delante, pero sus intervalos se solapan casi por completo. No se puede declarar un ganador.
- **Sin el bloque de estilo, el primero sería Calero.** Y cambiando los pesos, Martínez gana en el 61 % de las combinaciones y Garitano en el 39 %. La clasificación no es estable.
- **El estilo mide parecido con el Elche actual, no calidad.** «No recomendado» (Rubi, Beccacece) significa que puntúa bajo en estos criterios, no que sea peor entrenador. Rubi, por ejemplo, tiene un rendimiento en bruto de los mejores.
- El rendimiento (30 % del peso) vale lo mismo para todos, así que el orden lo deciden el estilo y unas pocas permanencias y llegadas a media temporada (1 a 4 casos por técnico).
- Los intervalos y la «probabilidad de ser el mejor» **no incluyen la incertidumbre del estilo ni de la disponibilidad**, así que son demasiado optimistas.
- La condición del veredicto «probabilidad de rendir por encima de lo esperado ≥ 75 %» la cumplen todos por construcción (τ² = 0), así que no filtra nada.

![Rendimiento](figuras/1_rendimiento.png)
![Mapa de estilos](figuras/2_estilos.png)
![Sensibilidad](figuras/4_sensibilidad.png)

## Método

Las reglas se fijaron en [PREREGISTRO.md](PREREGISTRO.md) y se guardaron en Git **antes de descargar ningún resultado**, para no poder ajustarlas a un favorito.

1. **Puntos esperados** por partido a partir de las cuotas, quitando el margen de las casas.
2. **Incertidumbre** con bootstrap por bloques (equipo y temporada).
3. **Contracción** (bayes empírico): cuanto menos informativos son los datos de un técnico, más se acerca su estimación a la media.
4. **Robustez** con un Elo calculado sin usar información futura.

Pesos del scorecard: rendimiento 30 %, estilo 20 %, plantilla 20 %, permanencia 15 %, coste 10 %, disponibilidad 5 %. Plantilla y coste no se pudieron medir, y su peso se reparte entre los demás bloques.

## Reproducirlo

Requiere Python 3.10 o superior.

```bash
pip install -r requirements.txt
python -m src.descarga       # baja los CSV de Football-Data (unos minutos)
python -m src.base_datos     # los carga en SQLite
python -m src.cobertura      # qué parte de cada carrera está en los datos
python -m src.rendimiento    # resultados en salida/
python -m src.estilo         # perfiles de juego y PCA
python -m src.permanencia    # permanencias en temporadas de riesgo
python -m src.llegadas       # efecto de llegar a media temporada
python -m src.scorecard      # notas, veredictos y sensibilidad
python -m src.graficos       # los cuatro gráficos en figuras/
python -m src.referencias    # REFERENCIAS.md y referencias.bib
python -m src.informe        # docs/informe_entrenadores.md
python -m pytest             # tests
```

Los datos descargados no se incluyen en el repositorio. [datos/manifiesto.csv](datos/manifiesto.csv) guarda la huella SHA-256 de cada fichero usado. La fuente actualiza la temporada en curso, así que las huellas de esos ficheros pueden cambiar; el código descarta los partidos posteriores a la fecha de corte.

## Estructura

```
├── PREREGISTRO.md          reglas fijadas antes de ver resultados
├── CAMBIOS_POSTERIORES.md  lo decidido después, marcado como exploratorio
├── REFERENCIAS.md          referencias APA 7 (referencias.bib para Zotero)
├── notebooks/analisis.ipynb  análisis comentado, ejecutado
├── src/
│   ├── config.py           constantes y rutas
│   ├── descarga.py         descarga de datos crudos
│   ├── base_datos.py       limpieza y carga en SQLite
│   ├── cobertura.py        cobertura de datos por técnico
│   ├── cambios.py          cambios de entrenador desde Wikipedia
│   ├── poblacion.py        etapas de todos los entrenadores de España
│   ├── elo.py              expectativa alternativa
│   ├── rendimiento.py      puntos frente a lo esperado
│   ├── estilo.py           perfiles de juego, PCA y distancias
│   ├── permanencia.py      temporadas de riesgo
│   ├── llegadas.py         relevos a media temporada con control
│   ├── scorecard.py        notas, veredictos y sensibilidad
│   ├── graficos.py         los cuatro gráficos
│   ├── referencias.py      referencias APA 7 y BibTeX
│   ├── informe.py          informe en Markdown con una ficha por entrenador
│   └── sql/                agregaciones
├── figuras/                gráficos para móvil
├── tests/                  pruebas de las transformaciones
├── datos/
│   ├── manual/             tablas recogidas a mano, con su fuente
│   └── manifiesto.csv      huellas de los ficheros descargados
└── prototipo/              primer script, conservado como punto de partida
```

| Tabla en `datos/manual/` | Contenido |
|---|---|
| `candidatos.csv` | Cada nombre, con medio, fecha y URL |
| `etapas.csv` | Equipos y fechas de cada técnico, con URL por fila |
| `cambios_entrenador.csv` | Relevos en LaLiga y Segunda, 2012-13 a 2025-26 |
| `disponibilidad.csv` | Nota de disponibilidad, con motivo y fuente |
| `fuentes_prensa.csv` | Las 39 noticias usadas: autor, fecha, título y qué se comprobó en cada una |
| `equipos.csv`, `equipos_wikipedia.csv` | Equivalencias entre nombres de equipos |

## Limitaciones

- Solo partidos de liga. Selecciones, copas y algunas ligas (como la chilena) no están.
- Las cuotas incorporan la opinión del mercado sobre el entrenador, así que miden si supera su reputación, no solo lo bueno que es.
- Que no se detecten diferencias no demuestra que no existan: puede que sean demasiado pequeñas para estos datos.
- Argentina, Brasil y México no tienen estadísticas de tiros en la fuente.
- **Plantilla y coste no se han podido medir** con fuentes citables y comparables, y no se estiman. Por la regla de datos mínimos, algunos técnicos quedarán como «Sin datos suficientes».
- La disponibilidad de los técnicos se basa en prensa y puede cambiar en cualquier momento.

## Aviso

Es un ejercicio académico de análisis de datos hecho con información pública. No es una valoración personal ni profesional de ninguna de las personas citadas, no refleja información privilegiada y no tiene relación con el Elche CF ni con ningún candidato. Cada afirmación sobre una persona lleva su fuente en `datos/manual/`; si alguna es incorrecta, se corrige abriendo una incidencia.

## Licencia

Código con licencia MIT ([LICENSE](LICENSE)). Los datos no están cubiertos por ella: `cambios_entrenador.csv` procede de Wikipedia (CC BY-SA 4.0, atribución en las referencias), los resultados y cuotas son de Football-Data.co.uk y no se redistribuyen (se descargan con `src/descarga.py`), y las noticias solo se citan con enlace.

## Cambios posteriores al prerregistro

Están listados en [CAMBIOS_POSTERIORES.md](CAMBIOS_POSTERIORES.md).

## Posible conflicto de interés

Varios medios describen a Christian Bragarnik, máximo accionista del Elche, como [representante de Eduardo Coudet](https://officialpress.es/eduardo-coudet-candidato-al-banquillo-del-elche-cf-con-el-respaldo-de-su-vinculo-con-christian-bragarnik/). Coudet [dijo en 2021](https://www.diariolibre.com/actualidad/internacional/coudet-explica-su-relacion-con-bragarnik-KA24352796) que es un amigo y abogado que gestiona sus contratos, pero que no pertenece a su agencia.

## Informe

`python -m src.informe` escribe `docs/informe_entrenadores.md`: tabla resumen, método sin fórmulas, una ficha igual para cada uno de los 16 entrenadores (origen y disponibilidad, nota por bloque con su dato, argumentos a favor y en contra, riesgos, qué dato cambiaría el veredicto), opinión del analista en sección aparte, y anexos de no evaluados, sensibilidad, cobertura y referencias. Para el Word: `pandoc docs/informe_entrenadores.md -o docs/informe_entrenadores.docx`. La carpeta `docs/` y los `.docx` están en `.gitignore`, así que el informe no se sube salvo que se quite esa regla.

## Fuentes de datos (APA 7)

Lista completa, generada por `src/referencias.py`, en [REFERENCIAS.md](REFERENCIAS.md): Football-Data.co.uk, las 39 noticias y las páginas de Wikipedia usadas. Solo se citan fuentes que se abrieron y leyeron; no se citan artículos metodológicos que no se hayan abierto.

Ejemplo: Football-Data.co.uk. (s. f.). *Football results, statistics & soccer betting odds data*. Recuperado el 10 de diciembre de 2026, de https://www.football-data.co.uk

`cambios_entrenador.csv` procede de los artículos de cada temporada de Wikipedia (licencia CC BY-SA); cada fila enlaza a la revisión exacta utilizada.
