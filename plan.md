# Plan: ¿qué entrenador encaja mejor en el Elche CF?

Fecha de corte de los datos: **10/12/2026**.

## 1. Estado

| Fase | Contenido | Estado | Parada para aprobar |
|---|---|---|---|
| 0 | Prensa, disponibilidad, etapas | Hecha (`candidatos.csv`, `etapas.csv`) | Parada 1 |
| 1 | `PREREGISTRO.md` | Aprobado y congelado | Parada 2 (superada) |
| 2 | Descarga, SQLite, cobertura real | Hecha | Parada 3 (superada) |
| 3 | Rendimiento, contracción, Elo | **Hecha (aquí estamos)** | |
| 4 | Llegadas a media temporada, estilo, plantilla, coste | Pendiente | |
| 5 | Scorecard, sensibilidad, 4 gráficos | Pendiente | |
| 6 | Notebook, README, post, informe `.docx` | Pendiente | |

`PREREGISTRO.md` se congeló con un commit antes de descargar ningún resultado.

## 2. Candidatos

**Evaluados: 17.**

| Grupo | Nombres |
|---|---|
| A. Varios medios | Coudet, Berizzo, Rubi, Montanier |
| B. Algún medio | Francisco Rodríguez, Beccacece, Ramis |
| C. Propuestas previas al cese | Vojvoda, Dabove |
| D. Filtro propio (sin club + experiencia como primer entrenador) | Manolo González, Garitano, Diego Martínez, Paco López, **Calero, Corberán, Marcelino, Valverde** |

Los cuatro en negrita no estaban en el encargo: salen de aplicar el mismo filtro a más nombres (Fase 0).

**Citados pero no evaluados: 7.** Heinze (noticia de la vacante anterior), Calleja (Eldense), Míchel (Ajax), Luis García Plaza (Sevilla), García Pimienta (tiene club: Almería), Pepe Contreras (interino), Anselmi (solo referencia).

**Barrido del filtro D descartados por tener equipo:** Alguacil, Vicente Moreno, Paunović, Xabi Alonso, Almeyda, Lisci, Arbeloa, Almada.

## 3. Decisiones ya aprobadas (10/12/2026)

- **"Experiencia en Primera"** (filtro D): alguna etapa como primer entrenador en LaLiga, Premier, Bundesliga, Serie A, Ligue 1, primeras de Portugal, Países Bajos, Bélgica, Turquía, Grecia o Escocia, más Segunda española y Championship. Lista cerrada.
- **Barrido del filtro D:** solo nombres citados en prensa para esta vacante y primeros entrenadores no interinos de LaLiga 2025-26 y 2026-27 hoy sin club.
- **Cobertura:** días en ligas con datos / días como primer entrenador profesional (primeras divisiones, segundas de la lista, selecciones absolutas). Sin filiales ni categorías amateur.
- **Fechas:** Wikipedia como base; prensa si hay conflicto.
- **Bragarnik–Coudet:** "Varios medios describen a Christian Bragarnik, máximo accionista del Elche, como representante de Coudet. Coudet dijo en 2021 que es un amigo y abogado que gestiona sus contratos, pero que no pertenece a su agencia. Existe un posible conflicto de interés."
- **Diseño:** notas de 0 a 100 con anclas fijas, contracción bayesiana y veredictos con umbrales fijados antes de calcular.

## 4. Cobertura preliminar

Calculada solo con las fechas de `etapas.csv`. La cifra definitiva sale en la Fase 2, con partidos reales.

| Técnico | Cobertura | Técnico | Cobertura |
|---|---|---|---|
| Coudet | 100 % | Manolo González | 100 % |
| **Berizzo** | **42 %** | Garitano | 100 % |
| Rubi | 100 % | Diego Martínez | 100 % |
| Montanier | 100 % | Paco López | 100 % |
| Francisco Rodríguez | 100 % | Calero | 100 % |
| Beccacece | 69 % | Corberán | 93 % |
| Ramis | 100 % | Marcelino | 100 % |
| Vojvoda | 86 % | Valverde | 100 % |
| Dabove | 100 % | Anselmi (ref.) | 54 % |

Berizzo está por debajo del 50 % porque dirigió en Chile y a dos selecciones (Paraguay y Chile).

### Cobertura definitiva (Fase 2)

Coincide con la preliminar. Detalle en `salida/cobertura.csv`, con partidos y partidos con estadísticas de cada técnico.

## 5. Fases

### Fase 2. Datos (puntos 1, 5 y 6 hechos)

Los puntos 2, 3 y 4 son datos que solo usa un bloque concreto: se recogen justo antes de calcularlo (el 2 en la Fase 3; el 3 y el 4 en la Fase 4).

1. Descargar Football-Data.co.uk (resultados, cuotas, tiros) a `datos/crudos/`, sin modificar.
2. Recoger la tabla de cambios de entrenador de LaLiga y Segunda (artículos de temporada de Wikipedia, con URL).
3. Descargar Understat (solo grandes ligas; descriptivo).
4. Recoger plantilla del Elche, sistema habitual de cada técnico y salarios, cada dato con URL.
5. Cargar todo en SQLite y cruzar nombres de equipos con una tabla explícita.
6. Informe de cobertura. **Parar** si una descarga falla, un equipo no coincide o alguien baja del 50 %.

### Fase 3. Rendimiento (hecha)

**Resultado:** τ² = 0. Al corregir el azar, los 17 candidatos reciben la misma nota de rendimiento (51,5). Detalle y consecuencias en `explicacion.md`, paso 9.

Puntos reales menos esperados (SQL), bootstrap por bloques, contracción, probabilidad de ser el mejor, repetición con Elo propio. Desglose ataque/defensa y local/visitante.

### Fase 4. Resto de bloques
Llegadas a media temporada con grupo de control, permanencias, perfiles de estilo y PCA, rúbrica de plantilla, coste y disponibilidad.

### Fase 5. Scorecard
Nota total, intervalos, ranking global y por grupos, 10.000 combinaciones de pesos, repetición quitando cada bloque. 4 gráficos legibles en móvil.

### Fase 6. Entregables
`notebooks/analisis.ipynb`, `README.md` (APA 7), `post_linkedin.md` (≤150 palabras), `informe_entrenadores.md` y `.docx` (resumen, método, 17 fichas iguales, anexo).

## 6. Estructura del código

```
src/
  config.py          constantes, pesos, anclas (copia del prerregistro)   [hecho]
  descarga.py        descarga y guarda crudos                             [hecho]
  base_datos.py      carga en SQLite                                      [hecho]
  vistas.sql         agregaciones en SQL                                  [hecho]
  cobertura.py       porcentaje de carrera con datos                      [hecho]
  cambios.py         cambios de entrenador desde Wikipedia                [hecho]
  poblacion.py       etapas de todos los entrenadores de España           [hecho]
  desglose.sql       casa/fuera, ataque/defensa                           [hecho]
  rendimiento.py     puntos esperados, bootstrap, contracción
  elo.py             segunda expectativa
  llegadas.py        antes/después con control; permanencias
  estilo.py          estandarización, PCA, distancias
  plantilla.py       rúbrica de posiciones
  scorecard.py       notas, veredictos, sensibilidad
  graficos.py
tests/               un test por transformación
datos/crudos/        sin modificar
datos/manual/        tablas recogidas a mano, con URL por fila
salida/
```

`elche_entrenadores.py` se conserva como punto de partida.

## 7. Qué cambia respecto a tu script

| Script actual | Problema | Cambio |
|---|---|---|
| Bootstrap partido a partido | Trata como independientes partidos de un mismo equipo y temporada; intervalos demasiado estrechos | Bloques por equipo-temporada |
| Sin contracción | Con 17 técnicos, alguien destaca por azar | Contracción bayesiana |
| Fechas aproximadas; faltan River (Coudet) y Valenciennes (Montanier) | Resultados incompletos | Se usa `etapas.csv`, con URL por fila |
| Nombre de equipo que no coincide: avisa y sigue | Se pierden etapas sin darse cuenta | Se detiene |
| Etapas dentro del código | Difícil de auditar | CSV y SQLite |

## 8. Riesgos conocidos

- **El rendimiento no discrimina (visto en la Fase 3):** el 30 % del peso es igual para todos, así que el resultado final lo decidirán estilo, plantilla, permanencia, coste y disponibilidad. Además, el filtro "P(θ > 0) ≥ 75 %" del veredicto Recomendado lo cumplen todos. El informe tiene que decirlo bien claro.

- **Vojvoda y Dabove (visto en la Fase 2):** no tienen ningún partido con tiros ni han dirigido en Europa, así que les faltan los bloques de estilo (20 %) y permanencia (15 %). Si además no hay salario publicado, solo queda el 55 % del peso y, por la regla prerregistrada del 65 %, serán "Sin datos suficientes".

- **Coste:** los salarios de entrenadores rara vez se publican. El bloque puede quedar vacío para muchos.
- **Estilo:** Argentina, Brasil y México no traen tiros. Dabove no tendrá bloque de estilo, y otros solo en parte.
- **Llegadas a media temporada:** Football-Data no dice quién entrenaba. El grupo de control solo puede construirse donde recojamos los cambios (LaLiga y Segunda).
- **Resultado probable:** los intervalos se solapan y no hay un único recomendado. Es un resultado válido.
