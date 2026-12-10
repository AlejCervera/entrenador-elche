-- Descriptivo (no puntúa): rendimiento en casa y fuera, ataque y defensa.
-- Los goles se comparan con la media de su liga y temporada:
-- ataque > 0 marca más que la media; defensa > 0 encaja menos que la media.
WITH media AS (
    SELECT liga, temporada, AVG(gf) AS goles
    FROM partidos_equipo
    GROUP BY liga, temporada
)
SELECT t.entrenador,
       COUNT(*) AS partidos,
       ROUND(38 * AVG(CASE WHEN t.en_casa = 1 THEN t.d END), 2) AS pts38_casa,
       ROUND(38 * AVG(CASE WHEN t.en_casa = 0 THEN t.d END), 2) AS pts38_fuera,
       ROUND(AVG(t.gf - m.goles), 3) AS ataque_goles_partido,
       ROUND(AVG(m.goles - t.gc), 3) AS defensa_goles_partido
FROM partidos_tecnico t
JOIN media m USING (liga, temporada)
GROUP BY t.entrenador
ORDER BY t.entrenador
