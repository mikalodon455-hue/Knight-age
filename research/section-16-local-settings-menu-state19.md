# Sección 16 — Menú local de ajustes (b0/y, estado D=19)

## Identidad, fuente y alcance

- APK: Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode 292.
- APK original SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- Fuente inspeccionada: Smali decodificado del APK original.
- Alcance: entrada local a `b0/y.i1()`, estado D=19, productor `h0/c.g()`, renderer de filas en `b0/y.T()`, confirmación/acciones en `b0/y.o1()`, preferencias y efectos directos.
- No se ejecutó el juego, no se capturó tráfico y no se modificó el APK.

## Resultado ejecutivo

D=19 es un submenú local de ajustes construido en memoria. No es una lista enviada por el servidor: `b0/y.i1()` fija D=19, obtiene cinco etiquetas desde `b0/y.s2`, y `h0/c.g()` recompone esas etiquetas a partir de flags/preferencias del cliente. El renderer `b0/y.T()` dibuja las cinco filas con resaltado y scroll.

Las cinco filas, en el orden que construye `h0/c.g()`, corresponden a:
1. `isPaintAura` (`b0/e.g5`);
2. `isPaintAura2` (`b0/e.h5`);
3. `isPlaySound` (`Lf0/a.j1`);
4. `lowGraphic` (`Lf0/a.q`);
5. una opción dependiente de `Lf0/a.u`: `serverchat` (`b0/l.e4`) cuando es false, o `analog` (`b0/l.T2`) cuando es true.

Las cuatro primeras y la quinta se actualizan desde el handler local de estado D=19. Las escrituras de preferencias observadas usan archivos privados locales con una clave formada por el nombre de la opción más `2.5.0`; no se encontró un paquete de red emitido por estas ramas. El caso `lowGraphic` abre además un diálogo cuyo callback termina la Activity actual; el código observado no relanza explícitamente la aplicación.

## 1. Entrada y preparación del estado

### Entrada desde el menú padre

Archivo `smali/b0/y.smali`, método `C()V` (aprox. 9737–10828).

- `C()` toma `x0` como índice seleccionado y usa dos packed-switch equivalentes según el flag `b0/e.M1`.
- En ambos caminos, el índice 7 llama a `b0/y.i1()`; el índice 6 llama a `b0/y.T0()`, que abre D=20 y queda fuera de esta sección.
- No se encontró otro caller directo de `i1()` fuera de esas ramas de `C()`.

### `b0/y.i1()`

Archivo `smali/b0/y.smali`, aprox. líneas 45508–45585.

1. Escribe `D=19`.
2. Llama a `S0(0)` para preparar la geometría/estado común de lista.
3. Obtiene el singleton `h0/c` y llama a `h0/c.g()`, que reconstruye `b0/y.s2`.
4. Define `R = s2.length` (cinco filas en el productor actual) y altura de fila `e=24`.
5. Inicializa `x0=-1` si `Lf0/a.u` es true; en caso contrario, `x0=0`.
6. Calcula el máximo de scroll como `max(0, 24*R-r0)`, restaura el scroll guardado para el índice de página y lo limita al máximo.
7. Reinicia los offsets de interpolación `m/n`.

La selección inicial -1 en el modo `u=true` significa que no se resalta una fila al abrir; no se interpreta como una opción adicional.

## 2. Productor de las cinco etiquetas: `h0/c.g()`

Archivo `smali/h0/c.smali`, método `g()V`, aprox. líneas 462–890.

El método compone strings con prefijos literales `[  ]` o `[x]` y constantes localizadas `LZ/Y`. Después coloca cinco elementos en `b0/y.s2` mediante `filled-new-array {v3, v4, v5, v1, v0}`.

| Índice | Clave/flag consultado | Campo |
|---:|---|---|
| 0 | `isPaintAura` | `b0/e.g5` |
| 1 | `isPaintAura2` | `b0/e.h5` |
| 2 | `isPlaySound` | `Lf0/a.j1` |
| 3 | `lowGraphic` | `Lf0/a.q` |
| 4 | `serverchat` si `Lf0/a.u=false`; `analog` si `Lf0/a.u=true` | `b0/l.e4` o `b0/l.T2` |

La fila 4 es deliberadamente condicional: cuando `u=false`, el productor reemplaza el string inicial por el estado de `b0/l.e4` y la etiqueta localizada `LZ/Y.O1`; cuando `u=true`, conserva el estado de `b0/l.T2` y la etiqueta asociada al modo analógico. No se debe presentar ambas opciones como simultáneas.

## 3. Renderer D=19

Archivo `smali/b0/y.smali`, método `T(La0/b;)V`, aprox. líneas 16346–19920.

El packed-switch del campo `D` dirige el valor 19 a la rama que:
- aplica clipping al rectángulo de la lista;
- desplaza el canvas según el offset vertical `i`;
- itera sobre `s2`;
- descarta filas fuera del viewport;
- dibuja el fondo de fila con un color distinto para `x0` seleccionado;
- dibuja el string de la fila mediante `h0/j.q`;
- llama a `LD/a.i(canvas, y, canvas)` para completar/restaurar la composición del componente.

No hay una colección de opciones recibida por parser ni un modelo de datos remoto para D=19. Las etiquetas se regeneran localmente con `h0/c.g()`.

## 4. Acciones al seleccionar una fila

Archivo `smali/b0/y.smali`, método `o1()V`, aprox. líneas 51892–54990.

El ciclo de actualización procesa la selección cuando el contador de confirmación `J0` llega a cero. La tabla de packed-switch de `o1()` mapea D=19 a la rama `:pswitch_2`. Dentro de ella, `x0` se interpreta así:

### Índice 0 — `isPaintAura`

- Invierte `b0/e.g5`.
- Persiste 0/1 bajo la clave `isPaintAura`.
- Vuelve a llamar a `h0/c.g()` para reconstruir las etiquetas.

El flag es leído por renderers de `b0/e`; el nombre de la clave se conserva como evidencia, sin imponer una interpretación visual más específica que la que prueban esos usos.

### Índice 1 — `isPaintAura2`

- Invierte `b0/e.h5`.
- Persiste 0/1 bajo `isPaintAura2`.
- Reconstruye las etiquetas con `h0/c.g()`.

El flag también tiene lectores en renderers de `b0/e`.

### Índice 2 — `isPlaySound`

- Invierte `Lf0/a.j1`.
- Al habilitarlo, inicializa recursos de audio mediante `h0/c.i()`.
- Al deshabilitarlo, llama a `LM/a.c0()`, recorre `LM/a.g` y libera los `MediaPlayer` no nulos, y limpia las referencias a `SoundPool` y `MediaPlayer`.
- Persiste 0/1 bajo `isPlaySound`.
- Reconstruye las etiquetas.

El loader `b0/G.g()` también consulta la clave `isPlaySound`; cuando existe y vale 1, establece `Lf0/a.j1=true` e inicializa audio.

### Índice 3 — `lowGraphic`

- Invierte `Lf0/a.q`.
- Persiste 0/1 bajo `lowGraphic`.
- Llama a `Lf0/a.z(0x22b5, LZ/Y.C2)`, que crea un diálogo local con callback 0x22b5.
- El callback 0x22b5 en `f0/a.e()` llama a `LH/g.c()`. Ese método pone `g0/e.f=false`, ejecuta GC y llama a `MainActivity.finish()`.
- Después se reconstruyen las etiquetas.

El callback observado termina la Activity actual; no se encontró en esa ruta una llamada explícita a `startActivity`, reinicio del proceso o envío de un paquete de red. No se infiere que el cambio se aplique inmediatamente a todos los componentes antes de salir.

### Índice 4 — opción condicionada por `Lf0/a.u`

- Si `u=false`: invierte `b0/l.e4`, persiste 0/1 bajo `serverchat` y reconstruye las etiquetas.
- Si `u=true`: conmuta `b0/l.T2` entre 0 y 1, persiste bajo `analog`, llama a `b0/l.F0()` para actualizar la configuración del control y reconstruye las etiquetas.

El flag `T2` se consulta en varias rutas de controles del mundo; la sección no atribuye semántica adicional a cada consumidor. La rama `serverchat` cambia el flag `e4` que también es leído por `b0/l`; no se encontró envío de mensaje al servidor en esta rama.

## 5. Persistencia local y carga inicial

### Escritura

- `LM/a.Z(int,String)` convierte el valor a un byte y llama a `LM/a.Y(String,[B)`.
- `LM/a.Y` usa `MainActivity.openFileOutput(key + "2.5.0", 0)`, escribe el byte y cierra el stream.
- Por tanto, las escrituras de las opciones de este menú son archivos privados de la aplicación, no una llamada de red ni una escritura directa de SharedPreferences.
- `LM/a.Z` captura `Exception` sin propagarla; la rama del menú no verifica el resultado de la escritura.

### Lectura/inicialización

Los flags se cargan desde el mismo helper `LM/a.D(String)`, que lee el primer byte del archivo correspondiente, con distintos puntos de inicialización:

- `MainActivity.onCreate()` carga `lowGraphic`, `serverchat`, `isPaintAura` e `isPaintAura2`.
- `b0/G.g()` carga `serverchat` e `isPlaySound` cuando el valor persistido existe; si el sonido queda habilitado, inicializa `h0/c.i()`.
- El constructor de `b0/l` carga `analog` en `b0/l.T2`.

El valor ausente de `LM/a.D` es -1. Las rutinas de inicialización aplican sus propias reglas/defaults; no se asume que todos los flags tengan el mismo default cuando el archivo falta.

## 6. Límites y resultados negativos

- No se encontró un parser inbound que alimente `s2`, ni un sender de red asociado a las ramas de selección D=19.
- Las llamadas `LM/a.Z` son escrituras locales en archivo privado.
- El diálogo del caso `lowGraphic` tiene un callback local que termina la Activity; el Smali no demuestra un reinicio automático.
- `Lf0/a.u` decide cuál de las dos opciones aparece en la fila 4. No se debe describir la pantalla como si mostrara simultáneamente `serverchat` y `analog`.
- El texto localizado exacto depende de las constantes `LZ/Y`; este documento identifica las opciones por sus claves de persistencia y flags.
- No se infiere que los nombres `isPaintAura`, `isPaintAura2`, `serverchat` o `analog` describan por sí solos todos los efectos de sus flags.

## 7. Evidencia principal (Smali original)

| Archivo | Método/rango aproximado | Uso en esta sección |
|---|---:|---|
| `b0/y.smali` | `C()`, 9737–10828 | Entrada desde el menú padre; índice 7 abre D=19 |
| `b0/y.smali` | `T(La0/b;)`, 16346–19920 | Renderer; rama D=19 consume `s2` |
| `b0/y.smali` | `i1()`, 45508–45585 | Inicialización D=19 |
| `b0/y.smali` | `o1()`, 51892–54990 | Confirmación y toggles por índice |
| `h0/c.smali` | `g()`, 462–890 | Productor de las cinco etiquetas |
| `b0/G.smali` | `g()`, 237–380 | Carga de preferencias de chat/sonido |
| `b0/l.smali` | constructor, aprox. 500–555 | Carga de `analog` |
| `MainActivity.smali` | `onCreate()`, aprox. 1850–2075 | Carga de lowGraphic/serverchat/aura |
| `M/a.smali` | `D(String)`, 414–426 | Lectura del byte de preferencia |
| `M/a.smali` | `Y(String,[B)`, 9285–9324 | Escritura de archivo privado |
| `M/a.smali` | `Z(int,String)`, 9326–9340 | Wrapper de escritura de un byte |
| `f0/a.smali` | `z(int,String)`, 11111–11137; callback 0x22b5, 15173–15183 | Diálogo de lowGraphic y su callback |
| `H/g.smali` | `c()`, 27–39 | Finaliza MainActivity |

## Estado

**Sección 16 — D=19: COMPLETADA para el alcance descrito.** Análisis estático del APK original. No se afirma ejecución del juego, interacción real, aceptación del servidor ni comportamiento no demostrado por el código.
