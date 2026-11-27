-- Historial completo con nombres de usuario y estados legibles.
SELECT usuario, tipo, descripcion, estado, detalle, fecha_hora
FROM bienestar_historial_legible
ORDER BY fecha_hora DESC;

-- Historial de una cuenta en particular (cambia alex123 por el usuario).
SELECT usuario, tipo, descripcion, estado, detalle, fecha_hora
FROM bienestar_historial_legible
WHERE usuario = 'alex123'
ORDER BY fecha_hora DESC;

-- Resumen de registros por usuario y tipo.
SELECT usuario, tipo, COUNT(*) AS total_registros
FROM bienestar_historial_legible
GROUP BY usuario, tipo
ORDER BY usuario, tipo;

-- Consulta directa de la tabla física (incluye identificadores técnicos).
SELECT * FROM bienestar_historial ORDER BY fecha DESC;
