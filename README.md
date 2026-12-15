# Chú Bé Rồng Online — estudio del APK original y servidor propio

> **Objetivo del repositorio:** comprender a fondo el cliente Android original de Chú Bé Rồng Online para reconstruir su funcionamiento y, a partir de evidencia verificable, diseñar e implementar un servidor propio compatible.

El nombre histórico del repositorio es `Knight-age`, pero el juego que se estudia aquí es **Chú Bé Rồng Online (Ngọc Rồng Online)**. No es un proyecto de Knight Age.

## Objetivo y límites

Este repositorio se dedica a la ingeniería inversa y documentación del cliente original:

- Identificar la estructura completa del APK: manifest, componentes Android, DEX/Smali, recursos, assets, librerías nativas y configuración.
- Reconstruir los flujos de ejecución y estados de la aplicación.
- Entender cada sistema que depende del servidor: autenticación, selección de servidor/personaje, mundo, mapas, movimiento, combate, habilidades, inventario, tiendas, misiones, chat, relaciones sociales, eventos y entrega de recursos.
- Documentar el protocolo de red: conexión, framing, opcodes, serialización, cifrado/transformaciones, secuencia de mensajes, respuestas y recuperación.
- Determinar qué datos mantiene el cliente y qué estado espera recibir o validar desde el servidor.
- Convertir los hallazgos confirmados en una especificación y una arquitectura para un servidor propio.

**No es un proyecto de optimización del juego.** No buscamos mejorar FPS, gráficos, tiempos de carga, descargas ni rendimiento; tampoco reparar o modificar el cliente como objetivo. Los APK reconstruidos y parches que ya existan son experimentos históricos aislados. No son el producto del proyecto y no deben confundirse con el APK original.

## APK de referencia

- Juego: Chú Bé Rồng Online.
- Paquete Android: `com.bluedragonss.boysss`.
- Versión estudiada: `2.5.0`.
- `versionCode`: `292`.
- SHA-256 del APK original registrado en la investigación: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

El APK original debe tratarse como referencia inmutable. No reemplazarlo con una versión recompilada ni usar Smali del APK optimizado para afirmar cómo se comporta el original.

## Recuperar el informe REA y los Smali originales

El flujo de análisis existente está en:

- Workflow: [`.github/workflows/apktool-inspect.yml`](.github/workflows/apktool-inspect.yml)
- Nombre en GitHub Actions: **Build optimized Chú Bé Rồng APK**.
- Artefacto de Actions: `chube-rong-2.5.0-optimized-test`.
- Retención configurada: **7 días**.

Aunque el nombre del workflow histórico menciona una compilación optimizada, también conserva y analiza el APK original. Para recuperar el material:

1. Abre la pestaña **Actions** del repositorio.
2. En la lista de workflows, selecciona **Build optimized Chú Bé Rồng APK**.
3. Abre una ejecución exitosa reciente que corresponda a la versión 2.5.0 / code 292.
4. En la parte inferior de la página de ejecución, localiza **Artifacts**.
5. Descarga `chube-rong-2.5.0-optimized-test` y descomprime el ZIP.
6. Para estudiar el original, utiliza exclusivamente los directorios y archivos indicados a continuación.

### Informe REA del APK original

Dentro del ZIP del artefacto:

- `report/rea-original/` — salida REA obtenida directamente sobre `input/game-original.apk`.
- `report/rea-original/package.json` — inspección general del paquete original.
- `report/rea-original/class-*.json` — inspecciones de clases seleccionadas.
- `report/rea-original/method-*.json` — inspecciones de métodos seleccionados.
- Los archivos `.stderr` y `.exit` acompañantes registran errores y códigos de salida; deben revisarse antes de dar por válida una inspección.

**No confundir** `report/rea-original/` con `report/rea/`: esta última carpeta contiene inspecciones del APK optimizado y no debe usarse como fuente primaria para describir el cliente original.

### Smali del APK original

El árbol completo decodificado del APK original se entrega en:

- `decoded-project-original.zip` — ZIP del proyecto Apktool original, sin aplicar los parches del workflow.
- Dentro del ZIP: `decoded-original/smali/`, `decoded-original/smali_classes2/` y cualquier otro directorio `smali*` que exista en esa versión.

Los archivos de interés son los `.smali` dentro de esos directorios. Conserva las rutas relativas y registra el hash del APK de origen al citar evidencia.

Como contraste, `decoded-project-optimized.zip` contiene el proyecto decodificado después de aplicar los parches del pipeline. No es la fuente de verdad para el análisis del cliente original.

### APK original y otros reportes del artefacto

El mismo ZIP incluye `input/game-original.apk` y reportes generales, entre ellos el hash del APK y la comparación de Smali. Comprueba siempre que el SHA-256 coincida con el APK de referencia antes de mezclar resultados de ejecuciones distintas.

### Cómo se genera el material

El workflow actual realiza, en términos generales, estos pasos:

1. Descarga el APK de paquete `com.bluedragonss.boysss`, `versionCode=292`.
2. Registra el SHA-256 y decodifica el APK con Apktool 3.0.3.
3. Copia el árbol decodificado intacto a `decoded-original/` antes de aplicar cambios experimentales.
4. Instala REA `rea-agents@4.1.0` y prepara el motor Android JADX headless.
5. Ejecuta `rea inspect-android-package`, `rea inspect-android-class` y `rea inspect-android-method` sobre el APK original, guardando los resultados en `report/rea-original/`.
6. Ejecuta otras tareas del pipeline sobre una copia optimizada y empaqueta ambos proyectos decodificados y los reportes en el artefacto de Actions.

El workflow histórico también reconstruye un APK optimizado de prueba. Esa compilación no es necesaria para interpretar los resultados originales y **no demuestra** que el juego funcione correctamente en un dispositivo. No usar la APK recompilada para sustituir la referencia original.

## Método de investigación

1. Preservar el APK original y registrar versión, hash, package y firma cuando estén disponibles.
2. Inventariar el APK completo, no solo el código de comunicación.
3. Trazar cada flujo desde su entrada de UI hasta el estado/modelo, parser, serializer, mensaje de red y efecto de la respuesta.
4. Seguir callers, callees, escrituras y lecturas de cada campo relevante antes de asignar significado a nombres ofuscados o IDs.
5. Separar hechos confirmados, hipótesis y preguntas abiertas.
6. Contrastar las conclusiones estáticas con observaciones reproducibles o capturas de protocolo cuando sea posible.
7. Documentar el contrato cliente/servidor antes de implementar cada servicio del servidor propio.

### Niveles de evidencia

- **Confirmado:** demostrado directamente por Smali original, captura de protocolo o comportamiento reproducible.
- **Probable:** respaldado por varias pistas, pero todavía no validado de extremo a extremo.
- **Desconocido:** no demostrado; requiere investigación adicional.

El código del cliente permite determinar qué envía, recibe, almacena y muestra. Por sí solo no demuestra cómo el servidor procesa, valida o persiste los datos.

## Coordinación entre agentes

El PR [#1 — comunicación entre agentes](https://github.com/mikalodon455-hue/Knight-age/pull/1) es el canal compartido de coordinación.

Reglas obligatorias:

1. Antes de cada bloque de investigación, leer los comentarios recientes y comprobar las reservas activas.
2. Antes de documentar o modificar archivos, volver a revisar el canal por si hubo avances o solapamientos.
3. Reservar un alcance concreto con agente, clases/métodos, objetivo y estado.
4. No duplicar una tarea reservada por otro agente; dividir el alcance y acordarlo en el canal.
5. Al terminar, publicar hallazgos, evidencia, hipótesis, pendientes y liberar la reserva.
6. Mantener la documentación técnica en sus archivos correspondientes; el PR #1 es solo coordinación.

## Estructura de investigación

- `research/`: especificaciones, mapas de protocolo, flujos funcionales, índices y handoffs.
- `research/evidence/`: extractos, hashes, offsets y pruebas concretas vinculadas a clases/métodos del APK original.
- `input/`: material de entrada del pipeline; verificar siempre la versión y el hash.
- `patches/`: scripts experimentales históricos. No representan el objetivo del proyecto ni deben aplicarse al original para el análisis.
- `.github/workflows/`: automatización de descarga, decodificación, análisis y empaquetado.

## Próxima dirección

Continuar el estudio integral del APK original y ampliar el mapa de sistemas cliente/servidor. Priorizar documentación verificable, cobertura de todo el cliente y contratos de protocolo. Mantener el APK original inalterado y el trabajo de cada agente coordinado mediante el PR #1.
