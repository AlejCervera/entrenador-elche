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
