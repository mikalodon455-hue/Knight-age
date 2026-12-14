# Sección 19 — Outer +0x70: aviso auxiliar D=0/E=2 y panel tabulado D=25

## Identidad y método

- Juego: Chú Bé Rồng Online 2.5.0.
- Paquete: `com.bluedragonss.boysss`, versionCode 292.
- APK original SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- Fuente: Smali decodificado del APK original.
- Alcance: outer positivo `0x70`, submodos 0 y 1. Para el submodo 0 se cubren solo los dos campos leídos y su consumidor D=0/E=2; para el submodo 1 se cubren arrays, entrada D=25, pestañas/categorías, renderer y rutas de interacción.
- No se ejecutó el juego, no se capturó tráfico y no se modificó el APK.

## Resultado ejecutivo

El handler `a0/a.n(LY/a;)` distingue outer `+0x70` de outer `-0x70`: son dos claves separadas en el sparse-switch. Esta sección cubre solo la clave positiva `+0x70`.

El primer byte de `+0x70` es un submodo:
- **Submodo 0:** lee un short y un UTF y los guarda en `b0/y.f2` y `b0/y.e2`. El renderer `b0/y.q0()` consume esos campos cuando `T()` está en D=0 y E=2: dibuja el recurso indicado por `f2` y el texto `e2` envuelto a un ancho de 0x78. No se amplía aquí el análisis del resto de D=0 ni de sus otras pestañas.
- **Submodo 1:** recibe un conjunto de categorías. Cada categoría tiene un encabezado textual de hasta dos líneas y una lista de filas, cada una con un short usado como identificador de icono y un texto UTF. El parser coloca los encabezados en `b0/y.P[25]`, los iconos/textos en `b0/e.z0/y0`, abre D=25 y refresca el panel.

D=25 es un panel tabulado de datos recibidos. El usuario puede cambiar la categoría/pestaña; el renderer muestra las filas y sus iconos. En el dispatcher de selección `b0/y.o1()` no hay una rama D=25: no se encontró una acción de fila ni un sender de red asociado a tocar una fila. No se asigna un nombre comercial/funcionalidad al panel porque las cadenas son suministradas por el servidor y el código no les atribuye un dominio estable.

## 1. Identificación del paquete y frontera de submodos

Archivo `smali/a0/a.smali`, método `n(LY/a;)`.

El sparse-switch del parser contiene ambas claves:
- `0x70 -> :sswitch_0`
- `-0x70 -> :sswitch_10`

No son equivalentes. El primer byte de `+0x70` selecciona el submodo:
- byte 0: lee un short y un UTF; los guarda en los campos estáticos `b0/y.f2` y `b0/y.e2`;
- byte 1: entra al parser tabulado descrito abajo;
- otros valores: no se encontró una rama de procesamiento de datos para ellos en `:sswitch_0`.

### Submodo 0: campos auxiliares y consumidor exacto

- El parser lee `readShort()` → `b0/y.f2` y `readUTF()` → `b0/y.e2`. Este submodo no llama a `l1()` ni a `n1()` ni cambia `D`; solo actualiza los campos estáticos.
- El dispatch de `b0/y.T()` asigna `D=0` a `:pswitch_18`. Dentro de esa rama, cuando `E==2`, llama a `b0/y.q0(La0/b;)`.
- En `q0()`, el slot interno de índice 5 comprueba `e2 != null`; si existe, dibuja el recurso seleccionado por `f2` y divide/dibuja `e2` con ancho 0x78.
- La búsqueda global de referencias del APK no encontró otros writers para estos dos campos ni otros readers aparte de `q0()`.

Esto **no** pertenece a D=24: el renderer D=24 es `:pswitch_3`; la llamada a `q0()` está en D=0/E=2. Sección 18 queda intacta. La cobertura de este submodo se limita a su contrato de datos y a ese consumidor exacto, sin rehacer el resto del panel D=0.

## 2. Estructura de datos del submodo 1

### Nivel superior: categorías

El parser lee un byte signed `categoryCount` y lo usa para dimensionar:
- `b0/y.W1`: `String[categoryCount][2]`, encabezados por categoría;
- `b0/e.y0`: `String[categoryCount][]`, textos de las filas por categoría;
- `b0/e.z0`: `short[categoryCount][]`, identificadores cortos paralelos a los textos.

No hay una comprobación previa de que `categoryCount` sea positivo.

### Encabezado de cada categoría

Por cada categoría:
1. Lee un UTF.
2. Lo divide recursivamente por `\n` mediante `b0/C.n(0, text, "\n")`.
3. Si la división produce exactamente dos elementos, copia ambos a `W1[i]`.
4. Si produce exactamente un elemento, guarda ese texto en `W1[i][0]` y una cadena vacía en `W1[i][1]`.
5. Después lee un byte signed `rowCount` para esa categoría.

El helper `b0/C.n` realiza una división recursiva por el delimitador recibido; no es un filtro de texto.

**Caso no cubierto por el parser:** si el UTF contiene dos o más saltos de línea, la división devuelve más de dos segmentos. El código solo copia los casos de longitud 1 o 2, por lo que la pareja `W1[i]` permanece con sus dos posiciones inicialmente nulas. El renderer común de pestañas lee una de esas cadenas y llama a `String.equals`; por tanto, un encabezado con más de un salto de línea puede dejar un valor nulo que provoque una excepción al renderizar. Es un riesgo estático condicionado por el contenido recibido, no un fallo observado en runtime.

### Filas de cada categoría

El byte signed `rowCount` dimensiona dos arrays paralelos:
- `b0/e.z0[i]`: shorts;
- `b0/e.y0[i]`: strings.

Por cada fila, el parser lee:
1. `readShort()` → `z0[i][row]`;
2. `readUTF()` → `y0[i][row]`.

El renderer pasa el short a `Lh0/h;->b(IIIIILa0/b;)` como selector de recurso/icono y dibuja el texto UTF. No se encontró una tabla que permita traducir todos los shorts a nombres semánticos; se conservan como IDs/índices de recurso.

### Instalación en el panel

Al terminar el bucle:
1. Copia `W1` en `b0/y.P[25]`.
2. Llama a `b0/y.l1()`.
3. `l1()` establece `D=25`, llama a `S0(0)`, llama a `O0()` y deja `E=0`.
4. El parser llama a `n1()` para refrescar la composición del panel.

## 3. Inicialización, categorías y scroll

### `b0/y.S0(0)`

- Prepara geometría común del panel y fija altura base de fila a 24.
- Fija `E=0`.
- Lee `H=P[D]`; para D=25, `H=P[25]=W1`, el array de encabezados.
- Crea los arrays de selección/scroll por categoría, restaura el índice guardado para D=25 y lo limita al rango disponible.
- El layout de pestañas usa la cantidad de categorías de `H`.

### `b0/y.O0()`

- Fija `e=24`.
- Obtiene `R = b0/e.y0[E].length`.
- Calcula `k=max(0, 24*R-r0)`.
- Restaura el scroll guardado en `l[E]`, lo limita al máximo y asigna `h/i`.
- Establece `x0=-1` en el modo controlado por `Lf0/a.u`; en el otro modo comienza en 0.

### Cambio de categoría: `b0/y.q1()`

`q1()` es llamado desde el controlador de entrada `f0/a`. En el tramo común de pestañas:
- recorre `H`;
- hit-testea cada tab en la franja superior (x basado en `F + index*f`, y alrededor de `0x34`);
- al confirmar una tab, asigna `E=index`, guarda la categoría en `G[D]`, restaura `x0` desde `S[index]` y reinicia el estado de desplazamiento;
- para D=25, llama a `O0()` para reconstruir el número de filas y el scroll de la categoría seleccionada.

No se encontró en ese camino un sender de red ni una petición de datos al cambiar de pestaña; el cambio usa los arrays ya recibidos.

## 4. Renderer D=25

Archivo `smali/b0/y.smali`, método `T(La0/b;)`.

El packed-switch sobre `D` dirige el valor 25 (`0x19`) a la rama `:pswitch_2`.

El renderer:
- dibuja la franja superior de categorías desde `H=P[25]`, usando los dos strings del encabezado;
- aplica clipping al viewport y desplaza el canvas por el scroll actual;
- si `R==0`, delega en `n0()`, que recorre la colección compartida `b0/y.b0`; no hay un texto vacío específico de D=25 en esta rama;
- si hay filas, calcula el intervalo visible a partir de `i`, `r0` y altura 24;
- pinta fondo seleccionado/no seleccionado según `x0`;
- dibuja el short `z0[E][row]` mediante `h0/h.b`;
- divide el texto `y0[E][row]` para presentarlo en líneas de ancho 0x8c y lo dibuja bajo el icono.

Los datos visibles de cada pestaña vienen de `y0/z0`; los encabezados de pestaña vienen de `W1/P[25]`.

## 5. Selección de filas y red

### Categorías

El cambio de categoría se gestiona por `q1()` y es local, sobre arrays que ya están cargados.

### Filas

El dispatcher `b0/y.o1()` procesa D=0–4, 7–21, 23 y 26 mediante sus ramas explícitas. D=25 no aparece en las comparaciones ni en el rango del packed-switch (que cubre 7–21). Por tanto, en el código inspeccionado no existe una acción de fila D=25 en `o1()`.

La fila puede tener un resaltado visual por `x0`, pero no se encontró:
- callback asociado a la fila;
- sender de red asociado a la selección de una fila D=25;
- actualización local de `y0/z0` por seleccionar una fila.

No se infiere que el servidor no tenga otra vía para actualizar estos datos; el resultado es únicamente que este panel no serializa una acción de fila en el dispatcher revisado.

## 6. Casos límite y robustez del parser

- `categoryCount` y cada `rowCount` se leen como byte signed.
- `categoryCount<0` intenta crear arrays de tamaño negativo y produce una excepción antes de abrir D=25.
- `categoryCount=0` crea arrays vacíos; el parser asigna `P[25]` y llama a `l1()`. `l1()` establece D=25 y `O0()` intenta acceder a `y0[0]`, que no existe. Esa excepción cae en el catch general del parser antes de `n1()`. No se ve rollback de D ni restauración de arrays en ese catch.
- `rowCount<0` produce una excepción al dimensionar los arrays de esa categoría; el catch general cierra el wrapper y no se observa rollback de las estructuras que ya se habían asignado.
- `rowCount=0` es representable: la categoría tiene cero filas; `O0()` deja `R=0` y el renderer D=25 delega en `n0()`.
- Un encabezado con más de un `\n` puede dejar `W1[i]` con strings nulos, que luego son leídos por el renderer de pestañas.

El parser tiene catch de `Exception` y cierre del wrapper `LY/a`; no hay una transacción que revierta las asignaciones parciales antes del error.

## 7. Evidencia principal

| Archivo | Método/rango aproximado | Uso |
|---|---:|---|
| `a0/a.smali` | `n(LY/a;)`, sparse-switch y `:sswitch_0`, aprox. 19239 y 34533–34792 | Outer +0x70, submodos 0/1, arrays y entrada D=25 |
| `b0/C.smali` | `n(ILjava/lang/String;Ljava/lang/String;)`, 3456–3494 | División recursiva de encabezados |
| `b0/y.smali` | `l1()`, 47472–47496 | Entrada D=25 |
| `b0/y.smali` | `S0(I)`, 15958–16129 | Pestañas, selección y layout general |
| `b0/y.smali` | `O0()`, 14478–14615 | Filas/scroll de la categoría |
| `b0/y.smali` | `T(La0/b;)`, 16346–19927; rama D=25 cerca de 18477 | Renderer de tabs y filas |
| `b0/y.smali` | `q1()`, 62269–65393 | Interacción con pestañas; D=25 → O0 |
| `b0/y.smali` | `o1()`, 51892–55120 | Ausencia de rama D=25 para acción de fila |
| `b0/y.smali` | `n1()`, 51355–51534 | Refresh común después del parser |
| `b0/y.smali` | `T(La0/b;)`, 16346–19927, D=0 → `:pswitch_18`, E=2 cerca de 19795 | Call site exacto de `q0()` |
| `b0/y.smali` | `q0(La0/b;)`, 59582–62268 | Reader de `e2/f2`, dibuja recurso y texto |
| `b0/y.smali` | `T(La0/b;)`, D=24 → `:pswitch_3` | Contraste para descartar el cruce erróneo con Sección 18 |

## Estado

**Sección 19 — outer +0x70, submodo 1 y panel D=25: COMPLETADA para el alcance descrito.** Análisis estático del APK original; no se afirma ejecución, contenido real de paquetes, aceptación del servidor ni comportamiento no demostrado por el código.
