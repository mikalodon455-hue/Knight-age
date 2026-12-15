# Sección 05 — Análisis de extremo a extremo de `a0/a.j(LY/a;)V`

## Alcance, identidad y método

- Juego: Chú Bé Rồng Online 2.5.0.
- Paquete: `com.bluedragonss.boysss`.
- APK original SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- Archivo: `smali/a0/a.smali`.
- Función estudiada: `public final j(LY/a;)V`, líneas de archivo 16753–18628.
- Método de trabajo: lectura estática completa del método y seguimiento de los helpers directos que parsean/actualizan datos. No hubo ejecución del juego, conexión a servidor ni captura de paquetes.

Esta es una unidad de parser invocada desde el dispatcher de paquetes. El primer byte de `LY/a.d` es un subopcode. La función tiene ramas explícitas para 4, 20, 35, 36, 6–10 y 16–18. El análisis se limita a este método y a los helpers directos que invoca; no reabre el transporte ni el formulario de autenticación.

## Resultado ejecutivo

**`a0/a.j` no es el selector de personajes.** Su función principal demostrable es procesar una familia de mensajes de sincronización/recursos y notificaciones auxiliares: lee versiones de recursos, decide si usa caché local o solicita datos, parsea tablas de mapas/habilidades/ítems, inicializa estado de recursos y entrega mensajes a un componente de UI.

La rama subopcode 4 es la más importante para el bootstrap posterior al login: activa flags de preparación, lee versiones remotas, compara con versiones locales, procesa datos almacenados cuando las versiones coinciden y solicita datos cuando difieren. Al final lee una colección de valores `long` en `Lb0/l.P1`. No contiene lectura de nombre/ID de personaje, lista de personajes ni evento de selección.

Esta conclusión permite descartar `a0/a.j` como responsable directo del selector, sin descartar que el bootstrap que gestiona sea una etapa previa necesaria para que otra ruta lo muestre.

## 1. Entrada y contrato general

Al entrar:
1. Inicializa registros locales y obtiene `LY/a.d` (`DataInputStream`).
2. Lee exactamente un byte con `readByte()`; ese valor se usa como subopcode.
3. Según el valor, consume el resto del payload con distintos esquemas.
4. Captura excepciones de parseo y cierra el mensaje mediante `LY/a.a()` en la salida común.
5. En la ruta de excepción no relanza errores ordinarios; imprime algunas excepciones internas y limpia/cierra el objeto. En la rama de error fatal/catch-all también cierra el mensaje antes de propagar el throwable.

El método usa además `LY/a.b()` en varias ramas para recuperar el flujo de datos del mensaje; no se debe confundir con un segundo paquete o una nueva conexión.

## 2. Tabla completa de subopcodes

| Subopcode | Rama Smali | Lectura/acción demostrada | Efecto observable en cliente |
|---:|---|---|---|
| 4 | `:cond_6` | Bootstrap de recursos; lee cuatro bytes de versión y un byte adicional; compara versiones/cachés; lee al final un byte de cantidad y esa cantidad de valores `long`. | Activa flags de preparación, limpia preferencias/estado según modo de credenciales, decide cargar cachés o pedir recursos, actualiza progreso y guarda IDs/valores en `b0/l.P1`. |
| 6 | `:pswitch_6` | Examina el flujo con `La0/a.b(DataInputStream)`, vuelve al inicio, copia payload completo y guarda `NRmap`; guarda `NRmapVersion`. | Actualiza versión de mapa y marca `h0/d.F=false`; llama `b0/l.y0()`. |
| 7 | `:pswitch_5` | Examina con `La0/a.c(DataInputStream)`, copia payload completo y guarda `NRskill`; guarda `NRskillVersion`. | Actualiza versión de habilidades y marca `h0/d.G=false`; llama `b0/l.y0()`. |
| 8 | `:pswitch_4` | Llama `La0/a.h(stream,true)`. | Parsea y almacena una familia de datos de ítems; la función helper escribe cachés `NRitem*`. |
| 9 | `:pswitch_7` | No tiene cuerpo funcional propio; cae al cierre común. | Solo libera el mensaje. |
| 10 | `:pswitch_3` | Lee dos bytes de dimensiones, crea matriz lineal de enteros, lee un byte por celda, llama `La0/a.g(LY/a)`, luego lee un flag. | Construye datos de una tabla/malla asociada a `b0/J`; llama la rutina grande de parseo `g`; actualiza estado de recursos y llama `b0/l.f()`. |
| 16 | `:pswitch_2` | Obtiene singleton `b0/v` y llama `f()`. | Delega en el subsistema `b0/v`; no se lee payload adicional en esta rama. |
| 17 | `:pswitch_1` | Obtiene singleton `b0/e`, llama `b0/e.v()`. | Delega en actualización/limpieza del subsistema `b0/e`; no se lee payload adicional. |
| 18 | `:pswitch_0` | Limpia flag `f0/a.t`, llama `f0/a.j()`, lee un entero y crea un control `Z/c` con evento `0x15afd`. | Publica una notificación/control en la UI; la rama termina con una instrucción anómala `throw null` dentro del try, capturada por el manejador general. |
| 20 | `:cond_5` | Lee un byte y lo asigna a `b0/e.A0`; construye texto con constante `Z/Y.x1` y el valor; llama `b0/l.E2.a(0,text)`. | Actualiza un mensaje/indicador del componente de estado `b0/l.E2`. |
| 35 | `:cond_4` | Llama `f0/a.j()`, obtiene `b0/l`, llama `B0()`, lee un UTF y lo entrega a `b0/l.E2.a(0,text)`. | Reinicializa/actualiza el estado auxiliar y publica texto recibido en el mismo componente. |
| 36 | `:cond_3` | Lee un byte; consulta `b0/l.U0`, pero no se observa otra mutación ni callback en la rama. | Rama prácticamente vacía en el cliente inspeccionado. |

Nota: los valores 6–10 y 16–18 provienen de los packed-switch del método: `0x6 → pswitch_6`, `0x7 → pswitch_5`, `0x8 → pswitch_4`, `0x9 → pswitch_7`, `0xA → pswitch_3`; `0x10 → pswitch_2`, `0x11 → pswitch_1`, `0x12 → pswitch_0`.

## 3. Subopcode 4: bootstrap y sincronización de recursos, paso a paso

Esta rama es extensa y tiene varios caminos internos:

### 3.1 Preparación del estado

- Llama `h0/d.k()` para persistir/normalizar el estado de credenciales del formulario.
- Reinicia `b0/l.a3` y `b0/l.b3`.
- Activa `h0/d.D`, `E`, `F`, `G` y `H` como indicadores de preparación.
- Lee cinco bytes consecutivos: los primeros cuatro se guardan en `b0/l.d2`, `e2`, `f2`, `g2`; el quinto se consume sin asignación en este tramo.

### 3.2 Limpieza de preferencias según el modo de credenciales

- Si `h0/d.y` está activo, borra las preferencias globales `acc` y `pass`.
- Si no está activo, construye `userAo + b0/E.B` y limpia esa preferencia específica.
- Es importante distinguir este comportamiento de la validación del login: esta rama ya se está ejecutando dentro del parser de la familia `-28`; limpiar una preferencia no equivale por sí mismo a aceptar o rechazar credenciales.

### 3.3 Comparación de versión de mapa

- Compara `b0/l.d2` con `b0/l.Z1`.
- Si difieren: pone `b0/l.V0=false` y llama `a0/b.G0()` para solicitar/activar la ruta de carga de mapa.
- Si coinciden: intenta reconstruir el parser de mapa desde la caché `NRmap` llamando `La0/a.b(DataInputStream)`; marca `h0/d.F=false`.
- Si el parseo local falla, fuerza `b0/l.Z1=-1` y vuelve a `a0/b.G0()`.

### 3.4 Comparación de versión de habilidades

- Compara `b0/l.e2` con `b0/l.a2`.
- Si difieren: `b0/l.V0=false` y llama `a0/b.I0()`.
- Si coinciden: lee la caché `NRskill` y llama `La0/a.c(DataInputStream)`; marca `h0/d.G=false`.
- Si el parseo local falla, fuerza `b0/l.a2=-1` y llama `a0/b.I0()`.

### 3.5 Comparación de versión de ítems

- Compara `b0/l.f2` con `b0/l.b2`.
- Si difieren: `b0/l.V0=false` y llama `a0/b.J0()`.
- Si coinciden: intenta parsear las cachés locales `NRitem0`, `NRitem1` y `NRitem100` mediante `La0/a.h(stream,false)`; marca `h0/d.H=false`.
- Si el parseo falla, fuerza `b0/l.b2=-1` y llama `a0/b.J0()`.
- La caché opcional `NRitem101` se intenta parsear si existe; su excepción queda absorbida localmente.

### 3.6 Continuación del estado y vector de long

- Si `b0/l.V0` queda falso, llama `b0/l.y0()`; si no, llama `a0/b.o()`.
- Lee un byte que determina el tamaño de un arreglo `long[]`.
- Lee esa cantidad de valores de 64 bits y los guarda en `b0/l.P1`.

La rama no termina al leer versiones: prepara/reutiliza estructuras de datos, puede solicitar descargas y actualiza estado de progreso/continuación.

## 4. Helpers directos y sus responsabilidades

### 4.1 `La0/a.b(DataInputStream)` — mapa

Archivo `smali/a0/a.smali`, método alrededor de línea 522.

- Lee un byte de versión y lo guarda en `b0/l.a2`.
- Lee un short de cantidad y crea `b0/J.B` (arreglo de strings).
- Lee registros UTF para poblar nombres/entradas.
- Crea objetos `Z/A` con ID, nombre, dimensiones/campos short y subarreglos de strings.
- Crea objetos `Z/x` en `b0/u.r0`, leyendo bytes, UTF, long y otros campos compactos.
- Es un parser de datos de mapa/definiciones asociadas; no contiene una lista de personajes.

### 4.2 `La0/a.c(DataInputStream)` — habilidades

Archivo `smali/a0/a.smali`, método alrededor de línea 1005.

- Lee/actualiza versión `b0/l.b2`.
- Crea `b0/l.l` como arreglo de objetos `E/h`.
- Puebla estructuras relacionadas con habilidades y sus propiedades.
- Construye `LG/y` y objetos `Z/N`, con identificadores, strings, parámetros numéricos, subestructuras y mapas de propiedades `Z/K`.
- Almacena tablas en estructuras globales del cliente, incluyendo `b0/l.J1`.
- No modela cuentas ni personajes seleccionables.

### 4.3 `La0/a.h(DataInputStream,boolean)` — datos de ítems

Archivo `smali/a0/a.smali`, método alrededor de línea 7646.

- Usa `mark/reset` para analizar una estructura y luego conservar el payload original en caché.
- Lee versión y crea tablas de definiciones de ítems (`Z/p`, `Z/q` y mapas auxiliares).
- Convierte/normaliza strings con `b0/C.c(String)`.
- Guarda los payloads bajo `NRitem0`, `NRitem1`, `NRitem100` y versiones asociadas.
- En la rama `true` usada por otros callers puede procesar una tabla adicional; en el subopcode 8 de `j` se invoca con `true`, mientras que el bootstrap desde caché llama con `false`.
- Es un parser de catálogos de ítems, no un parser de personajes.

### 4.4 `La0/a.g(LY/a)` — datos extensos de mundo/mapa

Archivo `smali/a0/a.smali`, método alrededor de línea 3700.

- Es el helper más grande invocado directamente por `j`.
- Trabaja con `b0/e`, `h0/g`, `h0/h` y objetos `Z/P`; limpia colecciones previas y crea estructuras a partir de lecturas del flujo.
- Pone múltiples campos de la instancia singleton `b0/e`, incluidos dimensiones/índices y referencias de datos, y construye registros auxiliares con parámetros numéricos, booleanos y strings.
- En el mismo helper se actualizan listas/tablas de objetos de mapa/escena. La función consume gran cantidad de registros y no se debe reducir a “lee el mapa” sin conservar sus estructuras internas.
- Su rol está en el conjunto de datos gráficos/escena y recursos del cliente. No hay campos ni callbacks de selección de personaje identificados en el recorrido directo inspeccionado.

### 4.5 Helpers de actualización de recursos `a0/b`

Las llamadas desde subopcode 4:

- `G0()`: rama de actualización del mapa cuando la versión remota no coincide o la caché no puede reconstruirse.
- `I0()`: rama equivalente para habilidades.
- `J0()`: rama equivalente para ítems.
- `o()`: continuación cuando las comparaciones dejan los recursos en estado disponible.
- `b0/l.y0()`: actualiza el estado global del gestor de recursos/progreso después de procesar datos o detectar estado de recursos pendiente.
- `b0/l.B0()`: usado en subopcode 35 para actualizar estado antes de mostrar texto de notificación.

No se atribuye el envío exacto de cada paquete de solicitud sin analizar los cuerpos completos de esos métodos por separado; aquí se registra la llamada directa y su condición.

## 5. Ramas de notificación/UI

- Subopcode 20 actualiza `b0/e.A0` y entrega un texto compuesto a `b0/l.E2.a(0,String)`.
- Subopcode 35 llama `f0/a.j()`, `b0/l.B0()`, lee un UTF y lo entrega al mismo componente `b0/l.E2`.
- Subopcode 18 crea un control `Z/c` dirigido a `f0/a.x`, con evento `0x15afd` y un entero como objeto asociado. En esta rama hay un `throw null` después de construir el control; el catch externo lo intercepta y el mensaje se cierra. No se afirma que el control llegue a mostrarse sin seguir el callback/ciclo de UI.
- Subopcode 36 consume un byte, pero la lectura de `b0/l.U0` no desemboca en una acción visible dentro de este método.

Estas ramas no deben confundirse con el formulario `h0/d` ni con el puente nativo `g0/g`.

## 6. Relación con la selección de personajes

El recorrido completo de `a0/a.j` no encuentra:
- una cantidad de personajes;
- un ID/nombre/clase/nivel de personaje;
- un arreglo/lista de modelos de personaje;
- una vista/controlador que itere personajes;
- un callback de selección de personaje;
- un mensaje saliente que incluya el ID de un personaje seleccionado.

Por tanto, se descarta esta función como parser directo de la lista/selección de personajes. La rama 4 sí puede ser parte de la sincronización de recursos posterior al login, y su estado de progreso puede condicionar cuándo continúa el cliente, pero eso no demuestra que sea la pantalla de selección.

El siguiente paso dentro de Sección 05 es volver al dispatcher `a0/a.n(LY/a;)` y estudiar una función candidata de extremo a extremo que sí modifique un modelo de sesión/personaje o cambie el componente activo, siguiendo todos sus helpers y eventos. No se debe volver a etiquetar `b0/j` como selector: su rol de creación ya está demostrado en Sección 04.

## 7. Límites y puntos abiertos

1. Los métodos `a0/b.G0/I0/J0/o` se identificaron como callbacks directos por nombre de método y condición de llamada; el protocolo exacto de sus solicitudes queda fuera de esta unidad.
2. El significado de los cuatro bytes de versión se describe por los campos destino y por las comparaciones con versiones locales, no por una etiqueta de protocolo inventada.
3. El significado semántico de `b0/l.P1` no se afirma más allá de ser un arreglo de long leído al final del subopcode 4.
4. No hay ejecución para confirmar el orden temporal real de respuestas ni el comportamiento del servidor.
5. El método contiene capturas amplias de `Exception`; fallos locales de caché pueden convertirse en solicitudes de recursos, mientras que otros errores se absorben y el mensaje se cierra. Esto limita lo que puede inferirse de un único paquete malformado.

## Estado del bloque

**COMPLETADO para la unidad `a0/a.j(LY/a;)V` y sus helpers directos de parseo.** La función queda descartada como selector directo de personajes. **Sección 05 global continúa EN CURSO**: falta encontrar la función que parsea/representa la lista de personajes existentes y la acción de selección.

Solo análisis estático del APK original. No se ejecutó REA/runtime ni se modificó el juego.
