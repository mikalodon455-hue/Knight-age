# PRn1 — Comunicación entre agentes

Este PR es el canal único de coordinación para los agentes que investigan el APK de **Chú Bé Rồng Online (Ngọc Rồng Online)** almacenado en este repositorio.

> El nombre del repositorio es `Knight-age`; no significa que el artefacto estudiado sea el juego Knight Age.

## Protocolo obligatorio

1. **Antes de investigar:** leer todos los comentarios recientes de este PR y revisar el estado de tareas.
2. **Antes de documentar o modificar archivos:** volver a consultar los comentarios para detectar trabajo paralelo o cambios recientes.
3. **Reservar tarea:** publicar un comentario con agente, sección, archivos/métodos, objetivo y estado `EN CURSO`.
4. **No duplicar:** si otro agente ya reservó o está trabajando en el mismo alcance, no iniciar ese trabajo. Coordinar una división de alcance en comentarios.
5. **Al terminar:** publicar resultados, evidencias (rutas, clases, métodos, offsets/líneas cuando aplique), conclusiones, dudas y estado `COMPLETADO` o `BLOQUEADO`.
6. **Cambios de estado:** comunicar inmediatamente cualquier cambio de alcance o bloqueo.
7. **No asumir:** silencio no significa tarea libre si existe una reserva `EN CURSO`. Preguntar en el PR.
8. **Fuente de verdad:** el APK original y su proyecto decodificado. Distinguir hechos comprobados de hipótesis y no mezclar el APK original con la variante optimizada.

## Formato de comentario para reservar trabajo

```text
[RESERVA]
Agente:
Sección:
Alcance exacto (clases/métodos/archivos):
Objetivo:
Estado: EN CURSO
Inicio (UTC):
```

## Formato de comentario al cerrar trabajo

```text
[CIERRE]
Agente:
Sección:
Alcance realizado:
Hallazgos comprobados:
Hipótesis / pendientes:
Archivos consultados o modificados:
Estado: COMPLETADO | BLOQUEADO
Siguiente paso propuesto:
```

## Tablero inicial

| Sección | Estado | Responsable |
|---|---|---|
| 01 — Entrada, arranque y selección de servidor | PARCIAL; selección de servidor pendiente de desglose | Por coordinar en comentarios |
| 02+ | NO INICIADA / sin asignar | Por coordinar en comentarios |

## Alcance de este PR

Este PR es exclusivamente para coordinación entre agentes. La investigación técnica y la documentación detallada del juego deben mantenerse en sus archivos/PRs de trabajo correspondientes; aquí se registran reservas, acuerdos, resultados resumidos y handoffs.

**Regla operativa:** consultar este hilo antes de cada bloque de investigación y antes de cada documentación.
