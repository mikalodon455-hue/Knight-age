# Sección 17 — Menú contextual D=20 (b0/y.T0)

## Identidad y método

- Juego: Chú Bé Rồng Online 2.5.0.
- Paquete: `com.bluedragonss.boysss`, versionCode 292.
- APK original SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- Fuente: Smali decodificado del APK original.
- Alcance: callers de `b0/y.T0()`, construcción de `t2`, renderer D=20, acciones de `b0/y.o1()`, handoffs directos y cierre.
- No se ejecutó el juego, no se capturó tráfico y no se modificó el APK.

## Resultado ejecutivo

D=20 es un menú contextual local de `b0/y`, distinto del widget genérico `b0/t` asociado al opcode entrante 0x1B que ya se documentó en Sección 05. D=20 se construye a partir de un array local `b0/y.t2`; no se recibe como una lista de opciones en el parser.

Las etiquetas localizadas corresponden a:
- Security password;
- Friends;
- Enemies;
- Message;
- Forum and Buy more gems;
- y, de forma opcional, Auto function.

La cantidad y posición de filas dependen de `LM/a.m` (clave de preferencia `clienttype`), del flag `b0/l.b3` y de una condición sobre `LZ/Y.r5`. **Corrección de precisión:** no es correcto describir esta variación como dependiente solo del idioma; las etiquetas sí son localizadas, pero la forma del array se controla por clienttype/flags.

Las acciones directas del menú son heterogéneas: contraseña de seguridad (outer -104 + int), lista Friends (outer -80 + byte 0), lista Enemies (outer -99 + byte 0), un prompt de texto con callback condicionado por el tipo de prompt, acceso a foro/tienda de gemas y, si existe la sexta fila, transición a D=22 / panel de auto-función. Se documentan los handoffs sin reabrir las secciones de chat, amigos, billing ni los paneles ya investigados.

## 1. Entrada, callers y retorno

### Callers de `T0()`

Búsqueda global de referencias a `Lb0/y;->T0()V` en el Smali:

1. `b0/y.C()` — una rama selecciona el índice 6 y llama a `T0()`. El mismo destino existe en los dos caminos de selección controlados por `b0/e.M1`.
2. `b0/y.M()` — al cerrar ciertos estados (D=8, D=11 o D=16), el método vuelve a abrir D=20 mediante `T0()` y reinicia `m/n`.

No se encontró un caller adicional de `T0()` fuera de esos puntos.

### Preparación en `b0/y.T0()`

Archivo `smali/b0/y.smali`, aprox. líneas 19928–20195.

- Escribe `D=20`.
- Llama a `S0(0)` para la geometría común.
- Construye `b0/y.t2` desde constantes `LZ/Y`.
- Define `R=t2.length`, altura de fila `e=24`.
- Inicializa `x0=-1` si `Lf0/a.u` es true; de lo contrario, `x0=0`.
- Calcula el máximo de scroll como `max(0, 24*R-r0)`, restaura el scroll guardado para el índice de página y lo limita al máximo.
- Reinicia `m/n`.

### Cierre y retorno

En `b0/y.M()`, D=20 pertenece al grupo D=18–21 que llama a `e1()`. `e1()` establece D=0 y llama a `S0(0)`, después restaura el panel según `E`:
- E=1 → `H0(true)`;
- E=2 → `N0()`;
- E=3 → `P0()` o `D0()`, según la cantidad de arrays en `J`;
- E=4 → `P0()`.

Por separado, al cerrar D=8, D=11 o D=16, `M()` llama a `T0()` en lugar de salir directamente. Esto explica los retornos a D=20 desde esos tres estados.

## 2. Construcción de `t2` y condiciones

### Fuentes

- `LM/a.m`: se carga desde la clave local `clienttype` en `MainActivity.onCreate()`.
- `b0/l.b3`: flag booleano que también es escrito por el parser `a0/a.j(LY/a;)`, en su subcomando 4, leyendo un byte y asignando true solo cuando el byte es 1.
- `LZ/Y.r5`: byte consultado por el handler de índice 4. El documento conserva la condición exacta `r5==2`, sin atribuirle una semántica de plataforma/servidor no demostrada.

### Tabla de filas

Las traducciones de `LZ/Y` confirman estas etiquetas en las variantes localizadas revisadas:

| Índice base | Campo | Texto traducido observado |
|---:|---|---|
| 0 | `LZ/Y.N5` | Security password |
| 1 | `LZ/Y.E1` | Friends |
| 2 | `LZ/Y.F1` | Enemies |
| 3 | `LZ/Y.Z` | Message |
| 4 | `LZ/Y.J5` | Forum and Buy more gems |
| fila opcional | `LZ/Y.n` | Auto function |

Construcción final en `T0()`:

- Si `LM/a.m==5`: base de cuatro filas `[N5,E1,F1,Z]`; si `b3=true`, agrega `n` en el índice 4.
- En los demás clienttype: base de cinco filas `[N5,E1,F1,Z,J5]`; si `b3=true`, agrega `n` en el índice 5.
- Para `clienttype==2` o `clienttype==7`, cuando `r5!=2`, el método vuelve a construir explícitamente la misma base de cinco filas (y añade `n` si `b3=true`). El resultado observable sigue siendo cinco o seis filas.

Por tanto:
- clienttype 5 → cuatro filas, o cinco si `b3=true`;
- otros clienttype → cinco filas, o seis si `b3=true`.

### Caveat de correspondencia índice/etiqueta

El handler `o1()` tiene una rama específica para índice 5 que abre D=22. Sin embargo, para clienttype 5 con `b3=true`, la fila `n` (“Auto function”) se añade en índice 4, mientras que el handler de índice 4 es el camino Forum/Buy more gems. No hay una guarda local que impida esa combinación. La posibilidad real de que el servidor entregue `b3=true` con clienttype 5 no queda demostrada aquí; se registra como una posible discrepancia estática de índice, no como un bug confirmado.

## 3. Renderer D=20

Archivo `smali/b0/y.smali`, método `T(La0/b;)V`, aprox. líneas 16346–19920.

El packed-switch del campo `D` dirige D=20 a la rama `:pswitch_6`. Esa rama:
- aplica clipping al rectángulo de la lista;
- desplaza el canvas según `i`;
- itera sobre `b0/y.t2`;
- omite las filas fuera del viewport;
- dibuja el fondo con color de selección distinto para `x0`;
- dibuja el texto de cada fila mediante `h0/j.q`;
- llama a `LD/a.i(canvas, y, canvas)` para completar/restaurar la composición.

El renderer consume el array ya construido; no consulta red ni parsea una colección de opciones entrante.

## 4. Despacho de acciones en `b0/y.o1()`

Archivo `smali/b0/y.smali`, método `o1()V`, aprox. líneas 51892–54990.

La tabla de `o1()` asigna D=20 a `:pswitch_1`. Cuando el contador de confirmación `J0` llega a cero, el método procesa `x0` con seis ramas (0–5). La sexta solo tiene sentido cuando el array tiene seis filas.

### Índice 0 — Security password

- Llama a `Lf0/a.j()`.
- Abre/reutiliza `h0/b`, limpia el campo de texto y establece el título estático `h0/b.m=LZ/Y.O5` (“Enter Security password”).
- El callback `b0/y.b(String,String)` reconoce ese título, intenta convertir el texto con `Integer.parseInt`, cierra el prompt/menú y comprueba que la cadena tenga exactamente seis caracteres.
- Si cumple la longitud, crea outer `-104` (byte firmado; 0x98) y escribe el valor como int32. Si no cumple la longitud, muestra `LZ/Y.P5` (“Security password must be 6 number.”). Si el parseo falla, muestra el mensaje localizado genérico `LZ/Y.N`.
- El valor se transmite como entero; los ceros iniciales no sobreviven a `parseInt` + `writeInt`.
- No se encontró en este bloque una respuesta/ACK que pruebe que el servidor aceptó o guardó la contraseña.

### Índice 1 — Friends

Llama a `La0/b.C((byte)0, -1)` y después `b0/H.c()`.

El helper `La0/b.C(BI)` crea outer `-80` (0xB0), escribe el byte subcomando 0 y, como el segundo argumento es -1, no escribe int32. El contenido saliente de esta llamada es, por tanto, outer -80 + byte 0. La lista/relaciones posterior queda remitida a Sección 11; no se repite aquí.

### Índice 2 — Enemies

Llama a `La0/b.w((byte)0, -1)` y después `b0/H.c()`.

El helper `La0/b.w(BI)` crea outer `-99` (0x9D), escribe el byte subcomando 0 y solo agrega int32 si el byte subcomando es 1 o 2. Para esta llamada no agrega int32. Se registra el envío exacto; no se infiere que la respuesta del servidor sea una lista de enemigos sin examinar su parser/contexto.

### Índice 3 — Message

- Llama a `h1()`, que establece D=8 y prepara el panel de entrada.
- Abre/reutiliza `h0/b` como prompt de texto.
- El callback común `b0/y.b(String,String)` tiene una rama para el título `h0/b.m==LZ/Y.r4` (“Chat on world channel (5 gems)” en la traducción inglesa); esa rama crea outer `-71` y escribe el texto como UTF.

**Límite importante:** la rama D=20 de índice 3 no asigna explícitamente `h0/b.m=LZ/Y.r4`; por ello, el envío outer -71 queda condicionado al título que tenga el prompt al recibir el callback. No se afirma que toda entrada por esta fila produzca necesariamente ese paquete. La semántica de chat y su sender se remiten a Sección 08.

### Índice 4 — Forum and Buy more gems / ruta condicional

- Si `LZ/Y.r5==2`: construye la URL `http://dragonball.indonaga.com/coda/?username=<username>`, llama a `N()` y abre el enlace mediante `LH/g.d(String)`. Ese helper usa un Intent `ACTION_VIEW`.
- En otro caso: llama a `N()`, consulta `b0/e.a0().q0.c` (short). Si `c<=10`, muestra `LZ/Y.K5` (“You must finish the mission find 6 star dragon ball to recharge” en inglés); si `c>10`, abre `b0/v.i().f()`, el punto de entrada del flujo de gem top-up documentado en Sección 12.

No se atribuye efecto de compra ni resultado del sitio web a partir del código cliente.

### Índice 5 — Auto function (fila opcional)

- Cambia a D=22.
- Usa `b0/y.u2`, array estático de un elemento con `LZ/Y.m` (“Auto reborn” en inglés).
- D=22 es, por tanto, una pantalla de una fila distinta de D=20.
- La selección de la única fila vuelve por el handler común de confirmación `b0/y.C()`; el caso `x0=0` llama `M()` y luego `E()`.
- `E()` revisa `b0/A.c0`. Si la colección está vacía, envía outer `0x7F` con byte subcomando 0 (llamada `La0/b.d(0,-1)`; sin short adicional). Después abre `b0/A.o().f()`. Si la colección ya contiene elementos, abre el panel sin enviar ese paquete inicial.
- `b0/A.f()` establece `b0/l.U0=true` y delega en el panel base.

El resultado confirmado de esta rama es el handoff al panel `b0/A` y, bajo la condición de colección vacía, el envío outer 0x7F + byte 0. La lógica interna del panel de auto-función queda fuera de esta sección.

## 5. Integración y límites de subsistemas

| Opción | Handoff observado | Frontera |
|---|---|---|
| Security password | outer -104 + int32 | Acción de cuenta; no se infiere respuesta del servidor |
| Friends | outer -80 + byte 0 | Sección 11 |
| Enemies | outer -99 + byte 0 | Solo se registra el sender; respuesta no inferida |
| Message | prompt; callback puede enviar outer -71 + UTF si el título es `r4` | Sección 08 |
| Forum / gem top-up | ACTION_VIEW o `b0/v.f()` | Sección 12 para billing |
| Auto function | D=22 → `E()` → `b0/A.f()`; opcional outer 0x7F + byte 0 | Panel independiente, sin reabrir sus internals |

Este menú no es el menú genérico opcode 0x1B de Sección 05: ese protocolo alimenta `b0/t`; D=20 usa `b0/y.t2` y el dispatcher `b0/y.o1()`.

## 6. Resultados negativos y límites

- No hay parser inbound que rellene `t2`; la lista se construye localmente.
- `clienttype`, `b3` y `r5` cambian el array o el destino de índice 4; no se asigna significado adicional a esos valores.
- La fila “Message” abre un prompt, pero el callback de outer -71 depende del título estático `h0/b.m`; la rama D=20 no lo asigna explícitamente.
- La fila opcional `n` puede caer en índice 4 o 5 según clienttype. El handler de índice 4 es Forum/Shop; el de índice 5 abre D=22. La combinación clienttype 5 + b3 true queda como discrepancia estática no resuelta.
- Outer -80/ -99/ -104/ -71/0x7F describen paquetes construidos por el cliente, no respuestas ni efectos del servidor.
- No se ejecutó el juego ni se midió comportamiento runtime.

## 7. Evidencia principal

| Archivo | Método/rango aproximado | Uso |
|---|---:|---|
| `b0/y.smali` | `C()`, 9737–10828 | Entrada por índice 6 y confirmación de D=22 |
| `b0/y.smali` | `M()`, 13022–13380 | Retorno a D=20 desde D=8/11/16 y cierre D=20 |
| `b0/y.smali` | `T(La0/b;)`, 16346–19920 | Renderer D=20 consume `t2` |
| `b0/y.smali` | `T0()`, 19928–20220 | Construcción D=20 / `t2` |
| `b0/y.smali` | `o1()`, 51892–54990 | Despacho D=20 por índice |
| `b0/y.smali` | `b(String,String)`, 29450–31380 | Callback de prompt, password y ramas de texto |
| `b0/y.smali` | `h1()`, 45445–45480 | Entrada al estado D=8 |
| `b0/y.smali` | `e1()`, 42011–42055 | Retorno a D=0 |
| `a0/b.smali` | `C(BI)`, 904–aprox. 955 | Outer -80 |
| `a0/b.smali` | `w(BI)`, 10091–aprox. 10155 | Outer -99 |
| `a0/b.smali` | `d(II)`, 5236–aprox. 5280 | Outer 0x7F |
| `a0/a.smali` | `j(LY/a;)`, 16753–aprox. 17740 | Carga de `b0/l.b3` desde subcomando 4 |
| `M/a.smali` | `D(String)` y `MainActivity.onCreate` | Lectura de `clienttype` |
| `Z/S.smali`, `Z/Q.smali`, `Z/Y.smali` | asignaciones de `N5/E1/F1/Z/J5/n/m/r4` | Textos localizados y labels |

## Estado

**Sección 17 — D=20: COMPLETADA para el alcance descrito.** Análisis estático del APK original; no se afirma ejecución, aceptación del servidor ni comportamiento no demostrado por el código.
