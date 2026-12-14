# Sección 18 — Complemento UI del catálogo P2 (D=23 → D=24)

## Alcance y relación con la cobertura previa

Este documento **no vuelve a reconstruir el parser ni el protocolo del catálogo**. Es un complemento de navegación, renderer y lectura local para el flujo ya resumido en `research/protocol-baseline.md`, entradas **Outer 50 / 0x32, sección 161** y **Outer +50 / 0x32, sección 267 (workflow #440)**.

La auditoría se limita a verificar y completar:
- navegación entre la lista D=23 y la vista de detalle D=24;
- callers de entrada/retorno;
- configuración de selección y scroll;
- renderers específicos de ambas vistas;
- indicador de lectura en la lista y su lector secundario en el menú padre;
- precisión del significado del flag local y del nombre del archivo privado.

No se amplía a los subsistemas excluidos ni al framework UI genérico.

## Identidad de la evidencia

- APK original: Chú Bé Rồng 2.5.0.
- Paquete: `com.bluedragonss.boysss`.
- versionCode: 292.
- SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- Fuente: Smali estático del APK original; no se ejecutó el juego ni se modificó el APK.

## 1. Modelo y marcador local — referencia verificada

`b0/k` contiene cuatro campos:
- `a: String`: texto usado como título de fila.
- `b: String`: cuerpo/descripción que se muestra en el detalle.
- `c: short`: identificador corto recibido y usado como clave local.
- `d: boolean`: marcador local de lectura.

El parser que repuebla `b0/y.P2` está en `a0/a.n(LY/a;)`, outer `0x32`, Smali aprox. 35225–35325. La entrada de red ya está documentada en el baseline y aquí solo se usa como referencia. Allí se crean objetos `b0/k`; el flag `d` se calcula después de leer los campos recibidos, consultando `LM/a.D(String(id))`. No es un cuarto campo booleano del paquete.

### Persistencia: clave lógica y nombre físico

- El llamador construye la clave lógica como `String(id)`, a partir del short `c`.
- `LM/a.D(String)` llama a `LM/a.C(String)` y devuelve el primer byte del archivo, o `-1` si la lectura del archivo falla/no existe.
- `LM/a.C(String)` añade internamente el sufijo literal `2.5.0` al nombre lógico antes de llamar a `openFileInput`.
- `LM/a.Z(int,String)` convierte el entero en un byte y llama a `LM/a.Y(String,byte[])`; `Y` añade el mismo sufijo `2.5.0` y escribe el byte en almacenamiento privado de la aplicación.

Por tanto, el código de UI pasa `String(id)` como clave lógica; el nombre físico es `String(id) + "2.5.0"`. No debe describirse como una clave con un punto/espacio añadido.

## 2. Entrada a D=23 y retorno desde D=24

### `b0/y.C()` — entrada desde el menú padre

`C()` (Smali 9737–10773) despacha la selección actual `x0` mediante dos tablas de selección, según la rama de estado que esté activa. En ambas tablas existe una rama para `x0 == 2` que llama a `b1()` (call sites aprox. 10224 y 10735). La llamada no construye un paquete outbound: configura el estado local de la lista.

No se atribuye aquí un nombre funcional al elemento padre únicamente por su índice.

### `b0/y.b1()` — configuración de la lista D=23

`b1()` (31914–31972):
1. lee el tamaño de `P2` y lo copia a `R`;
2. fija `e = 24` como altura de fila;
3. inicializa `x0` a `-1` si `Lf0/a.u` está activo, o a `0` si no lo está;
4. calcula el máximo de desplazamiento como `max(0, P2.size * 24 - r0)`;
5. limita el scroll actual `i` al intervalo válido y reinicia `h/i` a cero si el valor es negativo;
6. fija `D = 23` y llama a `S0(0)`.

Esto demuestra la configuración de una lista con filas de 24 unidades y scroll limitado por la altura visible; no demuestra una medida en píxeles físicos ni un comportamiento runtime.

### `b0/y.M()` — botón/acción de retorno

`M()` (13022–aprox. 13390) realiza primero limpieza y mantenimiento común del estado. Luego:
- si `D == 24`, llama a `b1()`: vuelve de la descripción a la lista P2;
- si `D == 23`, llama a `e1()`: abandona el par de vistas y vuelve al estado padre;
- los demás valores de `D` siguen ramas distintas, fuera del alcance de esta sección.

`e1()` (42011–42059) restablece `D = 0`, llama a `S0(0)` y ejecuta la preparación de retorno condicionada por `E`. Por ello, salir desde D=23 no equivale a volver desde D=24: el primer retorno va a la lista; el segundo sale al estado superior.

## 3. Renderer D=23: lista de títulos y estado de lectura

`b0/y.T(La0/b;)` (16346–19927) contiene las ramas de dibujo para `D=23` y `D=24`. Para D=23 recorre `P2`:
- cada fila usa `b0/k.a` como texto;
- la altura proviene de `e`, configurada a 24 por `b1()`;
- el índice `x0` determina el resaltado de selección;
- el renderer filtra las filas que quedan fuera de la zona visible y aplica el desplazamiento vertical;
- si `b0/k.d == false`, puede dibujar el icono `k2` cuando `Lf0/a.M % 20 > 10`.

El short `b0/k.c` no se dibuja en esta rama; se usa como clave lógica de persistencia. El cuerpo `b0/k.b` tampoco se presenta en las filas de D=23.

## 4. Selección de una fila: D=23 → D=24

En `b0/y.o1()` (51892–55124), la rama de D=23 procesa el índice seleccionado:
1. valida que exista una fila seleccionada;
2. guarda el índice en `n1`;
3. obtiene el `b0/k` de `P2` y pone `d = true`;
4. construye `String(id)` a partir de `c` y llama a `LM/a.Z(1, String(id))`;
5. toma `b0/k.b` y lo divide en líneas mediante `h0/j.f(q0 - 0x28, body)`, guardando el resultado en `b0/y.Q2`;
6. fija `R = Q2.length`, `e = 16`, `D = 24`, ajusta la selección/scroll a los límites y llama a `S0(0)`.

La transición es local: la rama marca el elemento como leído, persiste el byte y abre el texto dividido. No se observa construcción de un paquete de confirmación de lectura en este call site.

## 5. Renderer D=24: cuerpo dividido en líneas

En la misma función `T()`, la rama D=24 recorre `Q2` y dibuja cada línea. El paso vertical del bucle es de 15 unidades; `e` queda en 16 para el cálculo de contenido/scroll. La zona de dibujo se recorta al viewport y el texto se obtiene de `Q2`, que fue creado desde `b0/k.b`.

En esta vista no se vuelve a recorrer `P2` ni se muestra el short ID como una columna. La acción de retorno `M()` vuelve a D=23 mediante `b1()`.

## 6. Indicador secundario en el menú padre

`b0/y.t0(La0/b;)` (68596–68946) también consulta `P2`:
- recorre las etiquetas `r2`;
- cuando la etiqueta de la fila coincide con la constante localizada `LZ/Y.J1`, recorre `P2` y comprueba si existe algún `b0/k.d == false`;
- si encuentra uno, usa el mismo umbral temporal `Lf0/a.M % 20 > 10` para dibujar `k2`.

`T()` llama a `t0()` en ramas concretas del menú padre (por ejemplo, cuando `E == 2` con `J.length == 5`, o cuando `E == 3`; call sites aprox. 19809 y 19824). Es un lector secundario del mismo marcador local, no otro parser ni otro almacenamiento.

## 7. Correcciones de precisión al resumen del baseline

La lectura conjunta del código permite precisar tres puntos:

1. **`d` significa leído/no leído en el flujo cliente**, no descargado/no descargado. La prueba es que se inicializa desde el marcador local; la selección de una fila lo cambia a `true` y persiste byte `1`.
2. **D=23 y D=24 son vistas distintas.** D=23 presenta la lista de títulos `a`; D=24 presenta las líneas `Q2` generadas desde el cuerpo `b`. No se encontró que estas dos ramas dibujen el short ID como texto.
3. **La clave lógica y el archivo físico no son la misma cadena.** El llamador usa `String(id)`; `LM/a.C` y `LM/a.Y` añaden `2.5.0` internamente al abrir el archivo privado.

## 8. Límites y cierre

- El análisis del parser outer `0x32`, la forma de los registros y la colección P2 queda remitido a las entradas 161/267 de `protocol-baseline.md`; no se repite aquí.
- No se asigna un nombre de dominio al catálogo más allá de las cadenas localizadas que consume la UI.
- No se afirma sincronización servidor, confirmación de lectura, ni efecto remoto.
- No se ejecutó el juego, no se midieron tiempos reales y no se modificó el APK.
- Los métodos genéricos de Canvas, clipping, fuentes y controles permanecen fuera del alcance.

**Estado: COMPLEMENTO UI COMPLETADO.** La Sección 18 queda cerrada como complemento de navegación/render/lectura local, junto con la cobertura previa del protocolo en `protocol-baseline.md`.
