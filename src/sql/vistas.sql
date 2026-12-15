-- Una fila por equipo y partido, desde su punto de vista.
-- d = puntos reales menos puntos esperados según las cuotas sin margen.
DROP VIEW IF EXISTS partidos_equipo;
CREATE VIEW partidos_equipo AS
WITH lados AS (
    SELECT id, liga, temporada, fecha,
           local AS equipo, visitante AS rival, 1 AS en_casa,
           goles_local AS gf, goles_visitante AS gc,
           p_local AS p_victoria, p_empate, fuente_cuota
    FROM partidos
    UNION ALL
    SELECT id, liga, temporada, fecha,
           visitante, local, 0,
           goles_visitante, goles_local,
           p_visitante, p_empate, fuente_cuota
    FROM partidos
)
SELECT *,
       CASE WHEN gf > gc THEN 3 WHEN gf = gc THEN 1 ELSE 0 END AS puntos,
       3 * p_victoria + p_empate AS esperados,
       CASE WHEN gf > gc THEN 3 WHEN gf = gc THEN 1 ELSE 0 END
           - (3 * p_victoria + p_empate) AS d
FROM lados;

-- Partidos de cada técnico: desde < fecha <= hasta (PREREGISTRO, sección 0).
DROP VIEW IF EXISTS partidos_tecnico;
CREATE VIEW partidos_tecnico AS
SELECT e.id AS etapa_id, e.entrenador, e.grupo, p.*
FROM etapas e
JOIN partidos_equipo p
  ON p.liga = e.liga_fd
 AND p.equipo = e.equipo_fd
 AND p.fecha > e.desde
 AND p.fecha <= e.hasta
WHERE e.tipo = 'club'
  AND e.grupo <> 'no_evaluado';   -- p. ej. quien ha fichado por un club

-- Partidos por etapa, incluidas las que se quedan a cero.
DROP VIEW IF EXISTS resumen_etapas;
CREATE VIEW resumen_etapas AS
SELECT e.id AS etapa_id, e.entrenador, e.club, e.liga_fd, e.desde, e.hasta,
       COUNT(t.id) AS partidos,
       COUNT(t.d) AS con_cuotas
FROM etapas e
LEFT JOIN partidos_tecnico t ON t.etapa_id = e.id
WHERE e.tipo = 'club' AND e.liga_fd <> ''
GROUP BY e.id;
