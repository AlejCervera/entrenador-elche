# Explicación paso a paso: qué se hace y por qué

Este documento es para que puedas defender cada decisión. Se irá ampliando en cada fase con lo que salga.

## La idea en una frase

Comparar lo que cada entrenador consiguió con lo que **se esperaba** de sus equipos, añadir si encaja con el Elche, y decir con honestidad cuánta duda queda.

---

## Paso 0. Leer tu script

**Qué:** `elche_entrenadores.py` descarga resultados y cuotas, calcula puntos reales menos esperados y dibuja tres gráficos.

**Por qué es un buen punto de partida:** la idea central (comparar con las cuotas) es correcta y se mantiene.

**Qué hay que mejorar:** el bootstrap trata cada partido como independiente, no corrige que se comparan muchos técnicos a la vez, faltan etapas (River de Coudet, Valenciennes de Montanier) y las fechas eran aproximadas.

## Paso 1. Verificar quién está disponible (hecho)

**Qué:** buscar en prensa cada nombre y registrarlo con medio, fecha y URL en `candidatos.csv`.

**Por qué:** no tiene sentido recomendar a alguien con contrato.

**Resultado:** García Pimienta entrena al Almería, así que no se evalúa. Al aplicar el mismo filtro a más nombres entraron Calero, Corberán, Marcelino y Valverde. Son 17 evaluados.

**Por qué el filtro es una lista cerrada:** si decides qué cuenta como "experiencia en Primera" después de ver resultados, puedes meter o sacar a quien quieras.

## Paso 2. Registrar las etapas (hecho)

**Qué:** `etapas.csv` con club, fechas y fuente en cada fila.

**Por qué:** todo el análisis depende de asignar cada partido al entrenador correcto. Un error de fechas le regala o le quita partidos.

## Paso 3. Prerregistro (aprobado y congelado)

**Qué:** escribir en `PREREGISTRO.md` todas las fórmulas antes de ver un solo resultado.

**Por qué:** con seis bloques y muchas decisiones pequeñas, siempre se puede encontrar una combinación que haga ganar a tu favorito. Fijarlas antes lo impide. Se usa en investigación médica y en psicología.

**Cómo defenderlo:** el archivo tiene su propio commit, anterior a la descarga de datos. El historial de Git demuestra que las reglas son anteriores a los resultados.

**Dos decisiones que tomé al delegármelas tú:**

- **Berizzo queda como "Sin datos suficientes"** porque solo tenemos el 42 % de su carrera. Cambiar la regla para que un candidato concreto entre sería justo lo que el prerregistro quiere evitar.
- **La referencia para la contracción y el grupo de control son LaLiga y Segunda.** Para saber cuánto varían los entrenadores hay que saber quién dirigía cada partido, y Football-Data no lo dice. Recogerlo a mano en España es asumible y es la liga que nos interesa. Contrapartida: las llegadas a media temporada en otros países no se miden.

## Paso 4. Descargar los datos (hecho)

**Cómo ejecutarlo:** `python -m src.descarga`

**Qué:** 214 ficheros CSV de Football-Data.co.uk, de 11 ligas, guardados tal cual en `datos/crudos/`.

**Por qué sin modificar:** si algo sale raro, siempre puedes volver al original. Todas las limpiezas están en el código, a la vista.

**Para qué el manifiesto:** `datos/manifiesto.csv` guarda la URL y una huella (SHA-256) de cada fichero. Los CSV no se suben a GitHub, pero cualquiera puede descargarlos y comprobar que son idénticos.

**Incidencia:** fallaron cinco ficheros de Grecia (2000 a 2005), porque la web no los sirve. No se necesitan: la primera etapa griega analizada empieza en 2008. Quedan excluidos de forma explícita en `src/config.py`.

## Paso 5. Cargar en una base de datos (hecho)

**Cómo ejecutarlo:** `python -m src.base_datos`

**Qué:** 93.197 partidos y las etapas de los técnicos en SQLite.

**Por qué SQL:** la pregunta "¿qué partidos dirigió cada uno?" es un cruce entre dos tablas (`JOIN`) por equipo y fechas. En `src/vistas.sql` se lee en diez líneas.

**Tres problemas que aparecieron y cómo se resolvieron:**

1. **Filas rotas.** Muchos ficheros antiguos tienen filas con comas de más. Tu script las descartaba en silencio (304 partidos solo en Segunda 2003-04). Ahora se recortan las columnas sobrantes tras comprobar que están vacías; si alguna tuviera datos, el programa se detiene.
2. **Nombres distintos.** "Athletic Club" es "Ath Bilbao" en la fuente. Las equivalencias están en `datos/manual/equipos.csv`, una por fila y con su motivo. Si aparece un nombre sin pareja, el programa se detiene.
3. **Mismo club escrito de dos formas** (por ejemplo "Las Palmas" y "U.Las Palmas"). Se unifican, porque si no el Elo los trataría como dos equipos.

**Comprobaciones superadas:** cada temporada completa de LaLiga tiene 380 partidos y cada una de Segunda 462; ningún equipo juega dos veces el mismo día.

**Cuotas:** 5.671 partidos no tienen ninguna de las cuotas prerregistradas. Entre los partidos de los candidatos son muy pocos: 12.

## Paso 6. Cobertura (hecho)

**Cómo ejecutarlo:** `python -m src.cobertura`

**Qué:** para cada técnico, qué parte de su carrera podemos ver.

**Resultado:**

- Todos al 100 % salvo Corberán (93 %), Vojvoda (86 %), Beccacece (69 %) y **Berizzo (42 %)**.
- Berizzo queda como "Sin datos suficientes", como decía el prerregistro.
- **Dabove y Vojvoda no tienen ni un partido con tiros**, porque Argentina y Brasil no los publican en esta fuente. No tendrán nota de estilo. Tampoco de permanencia, que solo se mide en Europa. Si no encontramos su salario, no llegarán al 65 % de datos mínimo.
- En España las estadísticas de tiros empiezan en 2005-06 en Primera y en 2017-18 en Segunda.

**Ojo al defenderlo:** "Sin datos suficientes" no significa que sean peores. Significa que con estas fuentes no se puede saber.

## Paso 7. Tests (hecho)

**Cómo ejecutarlo:** `python -m pytest`

**Qué:** siete pruebas con ejemplos que puedes calcular a mano. Por ejemplo, con cuotas 2, 4 y 4 las probabilidades tienen que ser 50 %, 25 % y 25 %.

**Por qué:** un error en estas transformaciones no da ningún aviso; simplemente salen números falsos que parecen razonables.

## Paso 8. Saber quién entrenaba a cada equipo (hecho)

**Cómo ejecutarlo:** `python -m src.cambios` (no hace falta para reproducir los resultados: la tabla ya está en el repositorio).

**Qué:** 583 cambios de entrenador en LaLiga y Segunda entre 2012-13 y 2025-26, sacados de la tabla "Managerial changes" de Wikipedia. Cada fila de `datos/manual/cambios_entrenador.csv` enlaza a la versión exacta del artículo.

**Para qué:** para medir cuánto se diferencian los entrenadores entre sí hace falta mirarlos a todos, no solo a tus 17.

**Cómo se comprobó que está bien:** se cruzó con las etapas de tus candidatos, recogidas por separado. 54 de 56 aparecen como cambio con menos de 20 días de diferencia; las otras 2 no son relevos (Garitano y Calero ya entrenaban al equipo cuando subió de Segunda B).

**Un hueco:** Córdoba 2013-14 (Pablo Villa por Albert Ferrer) no tiene fecha en el artículo. No se ha inventado; ese cambio queda fuera.

## Paso 9. Rendimiento (hecho): el resultado principal

**Cómo ejecutarlo:** `python -m src.rendimiento`

### Lo que consiguió cada uno

Puntos por temporada de 38 partidos por encima de lo que esperaban las apuestas, **sin corregir el azar**:

| Técnico | Partidos | Puntos extra | Intervalo 95 % | Con Elo |
|---|---|---|---|---|
| Calero | 188 | +7,1 | +1,9 a +10,6 | +3,8 |
| Diego Martínez | 228 | +5,2 | 0,0 a +10,3 | +3,5 |
| Marcelino | 665 | +5,2 | +2,1 a +8,0 | +5,8 |
| Corberán | 259 | +4,3 | −1,9 a +10,8 | +3,6 |
| Dabove | 278 | +4,2 | −1,5 a +10,5 | +4,8 |
| Rubi | 413 | +3,6 | +0,3 a +6,5 | +4,9 |
| Ramis | 302 | +2,9 | −2,7 a +7,8 | +2,5 |
| Montanier | 523 | +2,8 | −0,1 a +5,8 | +4,1 |
| Francisco Rodríguez | 274 | +1,9 | −3,2 a +6,2 | +0,1 |
| Valverde | 685 | +1,9 | −1,5 a +5,1 | +2,5 |
| Beccacece | 192 | +1,7 | −5,5 a +9,9 | +4,0 |
| Garitano | 347 | +1,5 | −4,6 a +6,5 | +0,9 |
| Vojvoda | 254 | +1,1 | −5,3 a +6,3 | +0,8 |
| Paco López | 214 | +0,7 | −9,4 a +9,0 | −2,4 |
| Manolo González | 98 | +0,7 | −7,5 a +5,0 | +0,2 |
| Coudet | 342 | 0,0 | −5,1 a +4,9 | +2,4 |
| Berizzo (42 % de cobertura) | 186 | −0,4 | −5,9 a +3,8 | −1,7 |
| *Anselmi (referencia)* | 82 | +1,7 | −3,5 a +4,7 | +6,0 |

Solo tres intervalos quedan enteros por encima de cero: Calero, Marcelino y Rubi.

### Lo que queda al corregir el azar: nada distingue a unos de otros

El prerregistro obliga a estimar cuánto se diferencian **de verdad** los entrenadores (τ²). Ha salido **cero**.

**Qué significa:** en 537 etapas de entrenadores en España, las diferencias entre ellos frente a las apuestas no son mayores que las que saldrían tirando dados. De hecho son un poco menores (0,050 observado frente a 0,057 esperado por puro azar).

**Consecuencias, aplicando el prerregistro tal cual:**

- Todos reciben la misma estimación (+0,3 puntos) y la misma nota de rendimiento: **51,5**.
- Cada uno tiene la misma probabilidad de ser el mejor en rendimiento: 1 de 16.
- El bloque de más peso (30 %) no decide nada. El ranking final dependerá de los otros bloques.

**Qué NO significa:**

- No significa que los entrenadores den igual. Significa que **las apuestas ya cuentan con quién entrena** y que, con estos datos, no se puede demostrar que alguno las supere de forma sostenida.
- No significa que la tabla de arriba sea falsa. Eso es lo que pasó. Lo que no se puede asegurar es que vaya a repetirse.

**Comprobado que no es un fallo:** sale cero con la fórmula prerregistrada, con una más simple y exigiendo un mínimo de 20, 38 o 76 partidos por etapa. Con el Elo en lugar de las cuotas, también.

**Un efecto raro que hay que declarar:** al ser τ² cero, el modelo da un 100 % de probabilidad de que cada técnico esté por encima de lo esperado (todos en +0,3, sin margen). Ese número no informa de nada. En la práctica, la condición "P(θ > 0) ≥ 75 %" del veredicto **Recomendado** la cumplirá todo el mundo. El prerregistro no preveía este caso; no se cambia, pero hay que decirlo en el informe.

**Cómo defenderlo en una frase:** "Antes de mirar los datos fijé que corregiría la suerte; al hacerlo, la ventaja de unos sobre otros desaparece, y prefiero contarlo a inventarme un ganador."

### Exploratorio: ¿y si sí hubiera diferencias?

Esto **no estaba en el prerregistro** y no cambia ningún veredicto. Se supone que los entrenadores se diferencian en cierta cantidad y se mira quién saldría primero:

| Diferencia supuesta (puntos por temporada) | Primero | Probabilidad de ser el mejor |
|---|---|---|
| Pequeña (1,5) | Marcelino | 26 % (Calero 12 %) |
| Media (3) | Marcelino y Calero | 21 % cada uno |
| Grande (5) | Calero | 28 % (Diego Martínez y Marcelino 14 %) |

Incluso suponiendo diferencias grandes, nadie pasa del 28 %. Detalle en `salida/exploratorio_tau.csv`.

### Robustez con Elo

El Elo es una segunda forma de calcular lo esperado, usando solo resultados anteriores. La correlación prerregistrada entre los dos rankings no se puede calcular (todos empatan). Como dato exploratorio, sin corregir el azar la correlación es 0,73: ambos métodos coinciden bastante.

**Una precisión de implementación:** el prerregistro decía que los ascendidos empiezan con 1400, pero no qué pasa con los descendidos. Se les da 1500 cuando conocemos la división de la que bajan (Segunda española y francesa). El Elo no puntúa.

### Casa, fuera, ataque y defensa

En `salida/desglose.csv`. Es descriptivo y no puntúa. Ejemplo: Rubi suma +9,7 en casa y −2,5 fuera; Calero rinde parecido en ambos (+6,9 y +7,3).

---

## Las decisiones, explicadas

### ¿Por qué puntos frente a cuotas y no puntos a secas?

Ganar 1,4 puntos por partido es malo en un grande y excelente en un recién ascendido. Las cuotas resumen lo que el mercado esperaba de cada partido, teniendo en cuenta plantilla, rival, campo y lesiones.

**Ejemplo:** si las cuotas dan 50 % de victoria, 25 % de empate y 25 % de derrota, lo esperado son 3×0,50 + 0,25 = 1,75 puntos. Si gana, suma +1,25. Si pierde, −1,75.

**"Quitar el margen":** las probabilidades que salen de las cuotas suman más de 100 % porque la casa cobra comisión. Se reescalan para que sumen 100 %.

**Pega que te pueden señalar:** las cuotas ya incluyen la opinión del mercado sobre el entrenador. Por eso se repite todo con un Elo, que solo mira resultados pasados.

### ¿Qué es el bootstrap por bloques?

Para saber cuánto podría variar una media, se vuelve a sortear la muestra muchas veces. Se sortean **temporadas enteras** y no partidos sueltos, porque los partidos de una misma temporada se parecen (misma plantilla, mismas lesiones). Si se sortean sueltos, la duda parece menor de lo que es.

### ¿Qué es la contracción?

Un técnico con 30 partidos muy buenos probablemente tuvo algo de suerte. La contracción acerca cada nota a la media, **más cuanto menos datos hay**. Con 17 candidatos es imprescindible: entre tantos, alguno destaca por puro azar.

**Analogía:** un restaurante con un solo voto de 5 estrellas no es mejor que otro con 4,7 y mil votos.

### ¿Por qué "probabilidad de ser el mejor"?

Un ranking dice que A va delante de B, pero no si por mucho o por casi nada. "A es el mejor con un 18 % y B con un 15 %" deja claro que están empatados.

### ¿Qué es el grupo de control en las llegadas a media temporada?

A un entrenador se le ficha cuando el equipo va mal, y un equipo que va muy mal suele mejorar solo (**regresión a la media**). Para saber qué aporta el técnico, se compara con equipos que iban igual de mal y **no** cambiaron.

### ¿Cómo se mide el estilo?

Con tiros, córners y faltas, comparados con la media de su liga y año (10 tiros por partido no significan lo mismo en todas partes). El **PCA** resume esas variables en dos o tres ejes y permite dibujar un mapa: los puntos cercanos juegan parecido.

**Límite:** son datos gruesos. No capturan la presión ni la salida de balón.

### ¿Y la plantilla?

Se mira si el Elche tiene dos jugadores para cada puesto del sistema habitual del técnico. No mide si son buenos, y así hay que contarlo.

### ¿Por qué 0 a 100 con anclas fijas?

Porque la alternativa (el mejor = 100, el peor = 0) hace que la nota de uno cambie al añadir otro candidato, y exagera diferencias mínimas.

### ¿Qué pasa si falta un dato?

Su peso se reparte entre los otros bloques. No se inventa ni se pone un cero. Si falta demasiado, el veredicto es "Sin datos suficientes", que no es lo mismo que "No recomendado".

### ¿Para qué 10.000 combinaciones de pesos?

Los pesos (30 %, 20 %…) son una elección discutible. Si el mismo técnico gana con casi cualquier reparto parecido, la conclusión es sólida. Si cambia con facilidad, hay que decirlo.

### ¿Por qué no hay machine learning?

El encargo es comparar personas con pocos datos, no predecir partidos. Un modelo complejo sería más difícil de defender y no está claro que mejorase a las cuotas.

---

## Bitácora

| Fecha | Qué pasó |
|---|---|
| 10/12/2026 | Fase 0: disponibilidad y etapas verificadas. Decisiones de filtro, cobertura y Bragarnik aprobadas. |
| 10/12/2026 | Redactados `plan.md`, `PREREGISTRO.md` (borrador) y este documento. Cobertura preliminar: Berizzo se queda en 42 %. |
| 10/12/2026 | Prerregistro aprobado y congelado (commit `7bae854`). |
| 10/12/2026 | Fase 2: descarga, base de datos, cobertura y tests. Todavía no se ha calculado ningún rendimiento. |
| 10/12/2026 | Fase 3: cambios de entrenador, rendimiento y Elo. τ² = 0: el rendimiento no distingue entre candidatos. |
