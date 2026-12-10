# Prerregistro: ¿qué entrenador encaja mejor en el Elche CF?

**Estado: APROBADO y congelado el 10/12/2026.** El autor del proyecto delegó las decisiones pendientes en el asistente de IA (Claude), que lo aprobó con dos elecciones:

1. Berizzo: se mantiene la regla general (cobertura inferior al 50 % = "Sin datos suficientes").
2. μ, τ² y el grupo de control se calculan solo con LaLiga y Segunda, porque la fuente de resultados no identifica al entrenador. Esto es más estrecho que el diseño inicial ("todas las ligas incluidas").

Escrito antes de descargar resultados o cuotas. En ese momento ya se conocían la lista de candidatos, sus etapas y la cobertura preliminar.

A partir de aquí no se modifica. Todo análisis añadido después se marca como **"exploratorio"** y no cambia notas ni veredictos.

## 0. Reglas comunes

- **Fecha de corte:** 10/12/2026.
- **Partidos:** solo liga. Un partido pertenece a una etapa si `desde < fecha ≤ hasta`. Se excluyen interinidades, filiales y selecciones.
- **Semilla:** 42. **Remuestreos y simulaciones:** 10.000.
- **Candidatos:** los 17 de `candidatos.csv` con estado `evaluado`.

## 1. Pesos (fijados por el encargo)

| Bloque | Peso |
|---|---|
| R. Rendimiento frente a lo esperado | 30 % |
| E. Encaje de estilo | 20 % |
| P. Encaje con la plantilla | 20 % |
| M. Permanencia y llegadas a media temporada | 15 % |
| C. Coste | 10 % |
| D. Disponibilidad y riesgo contractual | 5 % |

Función usada abajo: `recorta(x)` limita x al intervalo [0, 100].

## 2. R: rendimiento (30 %)

1. **Cuotas**, primera terna completa y mayor que 1: cierre Pinnacle, cierre medio, media BetBrain, media previa, cierre Bet365, Bet365.
2. **Quitar el margen:** `p_k = (1/cuota_k) / Σ(1/cuota)`.
3. **Por partido:** `d = puntos − (3·p_victoria + p_empate)`.
4. **Por técnico:** `x = media(d)` y su varianza `s²`, el mayor de: (a) varianza bootstrap remuestreando bloques equipo-temporada; (b) `var(d de todos los partidos) / n`. Así, quien tiene pocos bloques no parece más preciso de lo que es.
5. **Contracción (bayes empírico):** `B = τ² / (τ² + s²)`; media a posteriori `θ = μ + B·(x − μ)`; varianza `B·s²`.
6. **μ y τ²:** método de momentos (DerSimonian-Laird) sobre todas las etapas de al menos 10 partidos de **todos** los entrenadores de LaLiga y Segunda, 2012-13 a 2025-26.
7. **Nota:** `R = recorta(50 + 50 · (38·θ) / 10)`. Es decir, −10 puntos por 38 partidos = 0; lo esperado = 50; +10 = 100.

Se publica además el IC 95 % bootstrap sin contraer.

### Robustez: Elo propio (no puntúa)

Elo por liga, inicio 1500, K = 20, ventaja local 60, regresión de un tercio a la media entre temporadas, ascendidos a 1400, dos temporadas de calentamiento. Las probabilidades de victoria, empate y derrota salen de una regresión logística ordinal sobre la diferencia de Elo, ajustada solo con temporadas anteriores. Se repiten los pasos 3 a 5 y se informa la correlación de Spearman entre ambos rankings.

## 3. E: estilo (20 %)

- **Variables** (media por partido): tiros a favor y en contra, tiros a puerta a favor y en contra, córners a favor y en contra, faltas cometidas.
- **Estandarización:** puntuación z respecto a los equipos de la misma liga y temporada.
- **Perfil del técnico:** media de sus z, ponderada por partidos, en ligas europeas con estas columnas. Mínimo 19 partidos.
- **PCA** ajustado con todos los equipos-temporada europeos; se usan los componentes que explican al menos el 80 % de la varianza.
- **Dos objetivos:** (1) Elche 2026-27 hasta el 06/12; (2) como aproximación a la plantilla, Elche 2025-26.
- **Nota por objetivo:** `100 × (proporción de equipos-temporada de LaLiga más lejos del objetivo que el técnico)`, con distancia euclídea. `E` = media de las dos.
- **Supuesto declarado:** más cercanía = mejor encaje (menos transición a media temporada). No dice que ese estilo sea bueno.
- xG y PPDA (Understat) se muestran como descripción y no puntúan, porque no existen para todos.

## 4. P: plantilla (20 %)

- **Medido:** sistema más usado por el técnico en sus dos últimas etapas (fuente citada) y posiciones de los jugadores del Elche (fuente citada, a 10/12/2026). Sin lesionados de larga duración confirmados.
- **Rúbrica:** el sistema define 11 puestos y se necesitan 2 jugadores por puesto (22 plazas). Cada jugador ocupa como máximo una plaza. Vale 1 en su posición principal y 0,5 en una secundaria. Se elige la asignación que maximiza la suma.
- **Nota:** `P = 100 × suma / 22`.
- **No mide** calidad de los jugadores. Las valoraciones cualitativas van en el informe, marcadas como opinión, y no puntúan.

## 5. M: permanencia y llegadas a media temporada (15 %)

`M` = media de M1 y M2; si falta una, vale la otra.

**M1. Permanencias** (ligas europeas). Temporada de riesgo: el equipo está entre los 6 de su liga con menos puntos esperados. Cuenta para el técnico que dirigió el último partido y al menos 10. Éxito: no desciende. Con `k` éxitos en `n` temporadas: `M1 = 100 × (k+1)/(n+2)`. Si `n = 0`, no disponible.

**M2. Llegadas a media temporada** (LaLiga y Segunda).
- Llegada válida: relevo con la temporada empezada, 10 partidos de liga del equipo antes y 10 del técnico después.
- `Δ = media(d, 10 posteriores) − media(d, 10 anteriores)`.
- **Control:** equipos de la misma liga que no cambiaron de técnico en esos 20 partidos, con puntos en los 10 anteriores a ±2 y jornada a ±5.
- `efecto = Δ − media(Δ de los controles)`; se promedia entre las `m` llegadas y se contrae: `efecto × m/(m+3)`.
- `M2 = recorta(50 + 50 × efecto / 0,5)`.

## 6. C: coste (10 %)

Salario bruto anual `S` (millones de €) publicado por una fuente citable en los últimos 36 meses:
`C = recorta(100 × (ln 3 − ln S) / (ln 3 − ln 0,3))`. Así, 0,3 M€ o menos = 100 y 3 M€ o más = 0. Sin cifra publicada: no disponible.

## 7. D: disponibilidad (5 %)

| Situación documentada a 10/12/2026 | Nota |
|---|---|
| Sin club y sin impedimento publicado | 100 |
| Sin club, pero con negociación abierta o preferencia declarada por otro destino | 50 |
| Compromiso temporal vigente, o declaración de que no entrenará esta temporada | 25 |
| Con contrato en un club | No se evalúa |

Si las fuentes se contradicen, se aplica la nota más baja respaldada y se explica.

## 8. Datos ausentes

- Un bloque sin datos queda como "no disponible" y **su peso se reparte proporcionalmente entre los demás** de ese técnico. Equivale a suponer que en ese bloque rinde como en el resto: ni premia ni castiga.
- Nunca se imputan cifras.

## 9. Total, incertidumbre y sensibilidad

- **Total:** media ponderada de las notas disponibles.
- **Intervalo 95 % y probabilidad de ser el mejor:** 10.000 simulaciones sacando R, M1 y M2 de sus distribuciones a posteriori (normal, Beta y normal). E, P, C y D se mantienen fijos, así que el intervalo **infravalora** la incertidumbre total.
- **Pesos:** 10.000 vectores de una Dirichlet con parámetros `50 × peso`. Se cuenta cuántas veces gana cada uno.
- **Sin cada bloque:** 6 repeticiones.
- Se publica el ranking global y por grupos A, B, C y D.

## 10. Veredictos

Se aplican en este orden:

| Veredicto | Criterio |
|---|---|
| **Sin datos suficientes** | Menos de 38 partidos con cuotas, **o** cobertura inferior al 50 %, **o** bloques disponibles que sumen menos del 65 % del peso |
| **Recomendado** | Total ≥ 60 **y** P(θ > 0) ≥ 75 % **y** probabilidad de ser el mejor ≥ 12 % (el doble que al azar entre 17) |
| **Alternativa** | No es Recomendado, total ≥ 50 **y** P(θ > 0) ≥ 50 % |
| **No recomendado** | El resto |

- Puede haber cero, uno o varios recomendados. Si sus intervalos se solapan, se dice y no se declara ganador.
- Los técnicos "Sin datos suficientes" no entran en la probabilidad de ser el mejor.

**Nivel de confianza**

| Nivel | Criterio |
|---|---|
| Alta | ≥ 100 partidos, cobertura ≥ 75 %, bloques disponibles ≥ 90 % del peso y mismo signo de θ con cuotas y con Elo |
| Media | ≥ 60 partidos, cobertura ≥ 50 % y bloques disponibles ≥ 70 % del peso |
| Baja | El resto |

## 11. Qué no se hace

- No hay modelo predictivo de machine learning.
- Ataque, defensa, local y visitante se describen, pero no puntúan.
