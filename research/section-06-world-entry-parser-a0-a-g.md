# Sección 06 — Parser de entrada al mundo (a0/a.g) y activación inicial

## Estado

**Función raíz estudiada:** `a0/a.g(LY/a;)V`, líneas aproximadas 3700–7644 de `smali/a0/a.smali`.

La función no es un simple lector de posición: consume el resto del paquete de estado de mundo y reconstruye listas de actores, objetos interactivos, efectos y decoración de fondo. Al final delega en `a0/a.f(B)V` para aplicar reglas del mapa y preparar al jugador.

Se localizaron dos entradas al mismo parser:

1. **Entrada inicial:** opcode externo `-28`, subopcode `10`, en `a0/a.j(LY/a;)V`.
2. **Cambio de mapa durante sesión:** opcode externo `0x1C`, en `a0/a.n(LY/a;)V).

No se modifica el APK ni el código del juego. El análisis es estático del APK original 2.5.0; no se capturó tráfico real.

---

## 1. Dos rutas de entrada al mismo parser

### 1.1 Entrada inicial: -28 / subopcode 10

Archivo `a0/a.smali`, método `j(LY/a;)V`, aproximadamente líneas 16961–17320.

Antes de llamar a `a0/a.g`, la rama:

1. Reinicia flags de transición y el estado `b0/e.c5`.
2. Limpia `b0/J.g` y `b0/J.h`.
3. Lee ancho y alto del mapa como bytes y los guarda en `b0/J.a` y `b0/J.b`.
4. Calcula `width * height` y crea `b0/J.g:[I` y `b0/J.h:[I`.
5. Lee un byte por celda, lo convierte a valor sin signo y lo guarda en `b0/J.g`.
6. Llama a `a0/a.g(p1)` para consumir el resto del paquete.
7. Al regresar, lee un byte y lo guarda como booleano en `b0/J.o`.
8. Cierra el paquete y llama a `b0/l.f()` para activar la pantalla del mundo.

Por tanto, el prefijo del paquete de entrada inicial contiene una cuadrícula de tiles en línea: dos dimensiones byte y luego `width × height` bytes de ID de tile. `a0/a.g` empieza después de esa cuadrícula.

### 1.2 Cambio de mapa: opcode 0x1C

Archivo `a0/a.smali`, método `n(LY/a;)V`, rama `:pswitch_5`, aproximadamente líneas 20460–20630. La tabla packed-switch confirma que `:pswitch_5` corresponde a `0x1C`.

La rama:

1. Limpia listas y flags de mundo/escena, incluidas las colecciones de objetos y triggers.
2. Lee y establece:
   - `b0/J.q`: ID de mapa;
   - `b0/J.w`, `e`, `t`: parámetros auxiliares del mapa;
   - `b0/J.p`: nombre UTF del mapa;
   - `b0/J.s`: byte de estado auxiliar.
3. Ejecuta `b0/J.j()` para cargar la cuadrícula local `/mymap/<q>`.
4. Si el archivo no existe/no se puede cargar, llama a `La0/b.k0(q)`: petición de mapa por opcode saliente `0x0A`, con el ID como byte, y sale de la rama.
5. Si la cuadrícula existe, llama a `a0/a.g(p1)`.
6. Lee el byte final para `b0/J.o`, guarda estado de transición y programa un retraso aproximado de 1000 ms mediante `f0/a.w0=2` y `x0=currentTime+1000`.

La diferencia principal es la fuente de la cuadrícula: la entrada inicial `-28/10` la trae dentro del paquete; el cambio `0x1C` intenta cargarla desde el archivo local y solicita el mapa si falta. Ambos reutilizan `a0/a.g` para el resto de objetos/escena.

### 1.3 Dependencia del archivo local de mapa

Archivo `b0/J.smali`, método `j()Z`, aproximadamente líneas 1138–1298.

- Construye la ruta `/mymap/<b0/J.q>`.
- Intenta abrir el recurso local.
- Lee ancho y alto y luego los bytes de tiles.
- Guarda el grid en `b0/J.g` y crea `b0/J.h`.
- Devuelve true si pudo cargarlo; false si no.

La solicitud de fallback `La0/b.k0(int)` crea un paquete con opcode `0x0A` y un byte de ID de mapa. No se asigna significado adicional a la respuesta porque su handler no se ha seguido en este bloque.

---

## 2. Orden de lectura de a0/a.g

Archivo `a0/a.smali`, método `g(LY/a;)V`, aproximadamente líneas 3700–7644.

### Fase A — Estado inicial del jugador

1. Si `La0/b.h == 1`, limpia una colección auxiliar `Lh0/h.d` y prepara `LZ/P[]` usando `Lh0/h.h`.
2. Obtiene el jugador principal mediante `b0/e.a0()`.
3. Lee dos shorts:
   - primer short → `b0/e.p` y `D1`;
   - segundo short → `b0/e.q` y `E1`.
4. Copia las coordenadas a `W2/X2` para conservar una referencia previa.
5. Según la coordenada horizontal y los límites del mapa, ajusta `b0/e.x` a dirección 1 o -1.
6. Si el flag de cámara `b0/l.E2.l` no está activo, prepara la cámara/seguimiento con las coordenadas del jugador.

Las coordenadas se almacenan en el objeto global del jugador; no se crea un jugador nuevo en este parser.

### Fase B — Triggers y diálogos de mapa

Lee un byte de cantidad. Cada entrada contiene:

- cuatro shorts;
- dos booleanos;
- un UTF.

Por cada entrada crea `Z/X(SSSSZZLjava/lang/String;)V`.

El constructor `Z/X`:
- guarda coordenadas/parámetros y flags;
- puede crear un objeto de diálogo `Z/G` cuando el mapa pertenece a ciertos IDs (por ejemplo `0x15–0x17`) y el parámetro lo permite;
- registra el trigger en `b0/J.y` y el diálogo en `Z/G.m`.

El callback `Z/X.e(int,Object)` tiene dos eventos:
- evento 1: establece un destino `b0/e.N1`, ajusta dirección y crea un control `LZ/c` para el desplazamiento/interacción;
- evento 2: reinicia un flag de mundo y, según los resultados de `b0/e.O()/P()`, envía actualización de posición mediante `La0/b.i()`, ejecuta acciones de diálogo/estado o prepara un destino de movimiento.

Conclusión delimitada: son triggers interactivos/textuales vinculados a posiciones del mapa; no son los NPC/mobs del siguiente bloque.

### Fase C — Actores/mobs del mundo

Lee un byte de cantidad, limpia `b0/l.G1` y el registro auxiliar `b0/u.t0`. Cada entrada consume:

| Orden | Tipo leído | Destino del constructor |
|---|---|---|
| 1 | boolean | ignorado por este parser |
| 2 | boolean | `b0/u.x` |
| 3 | boolean | ignorado |
| 4 | boolean | `b0/u.y` |
| 5 | boolean | `b0/u.z` |
| 6 | short | `b0/u.C`, tipo de actor |
| 7 | byte | `b0/u.G` |
| 8 | long | `b0/u.h`, valor usado como HP actual |
| 9 | byte | ignorado |
| 10 | long | `b0/u.i`, valor usado como HP máximo |
| 11 | short | `b0/u.j`, coordenada/parámetro |
| 12 | short | `b0/u.k`, coordenada/parámetro |
| 13 | byte | `b0/u.n` |
| 14 | byte | `b0/u.H` |
| 15 | boolean | flag de selección de subtipo |

El índice del bucle se pasa como `b0/u.w`.

El constructor `b0/u(IZZZIIJJSSBB)V`:
- conserva el ID/índice, flags, tipo, parámetros, HP y coordenadas;
- inicializa estructuras internas y animación;
- llama a `n()` para cargar datos/imágenes del mob;
- llama a `E()` para derivar el indicador/barra de HP.

Helpers relevantes:
- `b0/u.n()`: busca datos del tipo `C` en la cache/tabla `r0`; si no están, intenta cargar `/Mob/<C>/data` y `/Mob/<C>/img.png`; si falta el dato, solicita el tipo con `La0/b.l0(C)`.
- `La0/b.l0(int)`: envía opcode `0x0B` con el ID como short.
- `b0/u.E()`: calcula porcentaje `h * 100 / i` y selecciona estado de barra según umbrales.
- `b0/u.p()/q()`: pruebas de tipo/estado para clases especiales.

Despacho de subclases en el parser:
- `C == 0x46` (70): crea `b0/d`;
- `C == 0x47` (71): crea `b0/a`;
- `C == 0x48` (72): crea `b0/c`;
- si no coincide y el booleano final es true: crea `b0/x`;
- en otro caso conserva `b0/u`.

El objeto resultante se agrega a `b0/l.G1`. Los nombres de las subclases están ofuscados; se documentan los códigos y las clases sin inventar etiquetas de negocio como “jefe” o “NPC”.

### Fase D — Actor asociado al jugador

Después del bucle de mobs, consulta `b0/e.F0`. Si no es null y `b0/l.I(id)` no encuentra un actor con ese ID en `G1`:

- ajusta su posición horizontal al jugador;
- coloca su posición vertical aproximadamente 40 px por encima (`q - 40`);
- lo añade a `b0/l.G1`.

Es un actor secundario asociado al jugador. El código aquí no basta para etiquetarlo de forma definitiva como mascota o montura.

A continuación lee un byte de cantidad y ejecuta un bucle que solo incrementa el contador: no consume datos adicionales ni crea objetos. Se conserva como campo reservado/ignorado por el cliente.

### Fase E — Objetos de mapa

Lee un byte de cantidad. Cada entrada contiene:

- byte de tipo;
- short de ID/parámetro;
- short X;
- short Y;
- byte de orientación/flag;
- short adicional.

Filtros observados:
- tipo 6 se omite;
- algunos tipos (7, 8, 9 y 16) dependen de condiciones de nivel/estado del jugador;
- tipo 4 crea `Z/u`, lo guarda además en `b0/l.w` y en `b0/l.H1`, y envía `La0/b.X(2)`;
- los demás tipos aceptados crean `Z/z` y se agregan a `b0/l.H1`.

`Z/z` extiende `b0/e` y conserva tipo, coordenadas y referencia a una plantilla de objeto. `Z/u` extiende `Z/z`, implementa interacción y añade un diálogo/control. La lista `H1` es la colección de objetos de mapa; `w` conserva el objeto especial de tipo 4.

`La0/b.X(byte)` envía opcode firmado `-0x22` (decimal -34) con un byte. En esta ruta el argumento es 2. No se asigna semántica adicional al opcode sin el handler remoto.

### Fase F — Efectos del mundo

Lee un byte de cantidad. Cada entrada consume:

- cuatro shorts;
- un int;
- si el int vale `-2`, un short adicional.

Crea `Z/m(ISSIIS)`. La clase `Z/m` implementa la interfaz de entidad/render `b0/n` y usa configuración `Z/r` y recursos de efectos (entre sus recursos estáticos aparecen sprites de flare/aura).

Los objetos se agregan a `b0/l.E1`, evitando duplicados mediante el campo `Z/m.h`.

### Fase G — Decoración/background del mapa

1. Limpia `b0/J.A` (objetos de fondo activos) y `h0/a.n` (lista auxiliar de recursos).
2. Según `Lf0/a.q`, `b0/J.f()` y el ID de mapa, puede consumir dos secciones específicas:
   - una lista short con triples de shorts;
   - otra lista short con pares UTF/UTF.
   En esta ruta el cliente solo consume esos datos; no los guarda.
3. Lee un short de cantidad de placements. Cada placement contiene:
   - short de ID de plantilla;
   - short X en tiles;
   - short Y en tiles.
4. Busca la plantilla mediante `b0/J.a(id)`, que consulta `b0/J.z`.
5. Si existe, crea una copia `h0/a` y copia:
   - ID `a`;
   - ID de recurso `c`;
   - dimensiones `f/g`;
   - capa/blend `h`.
6. Convierte X/Y de tiles a píxeles multiplicando por 24.
7. Para ciertos IDs, `b0/J.b(id)` activa un blend alterno (0/2) que puede depender de la paridad del placement y del mapa.
8. Resuelve la imagen en la cache `h0/a.m`; usa archivos locales `/mapBackGround/` o variantes de blend cuando existen.
9. Si falta el recurso, solicita el ID con `La0/b.F(short)`.
10. Finaliza el objeto con `h0/a.a()` y lo agrega a `b0/J.A`.

La clase `h0/a` mantiene:
- `m`: Hashtable de imágenes/cache;
- `n`: vector auxiliar de recursos pendientes;
- `o`: vector de claves usadas;
- `p/q`: tablas estáticas de IDs especiales;
- `a/b/c/d/e/f/g/h`: identidad, blend, recurso, posición, tamaño y capa.

Helpers:
- `h0/a.b(String)`: comprueba si una clave aparece en el vector auxiliar `n`.
- `h0/a.a()`: prepara la capa blend; usa la imagen base cacheada y busca `<quality>blend<id>layer<layer>`; si no existe, puede generar la mezcla con `LM/a.c(...)`.
- `h0/a.d(La0/b;)`: dibuja el objeto de fondo.
- `b0/J.a(id)`: busca la plantilla por ID.
- `b0/J.b(id)`: identifica IDs que requieren tratamiento especial de blend.

### Fase H — Efectos configurados por pares clave/valor

Lee un short de cantidad y, por cada entrada, dos UTF: clave y valor. Llama a `a0/a.e(key,value)`.

`a0/a.e(String,String)` reconoce:
- `eff`: si el nivel de recursos `b0/y.v2` permite, parsea valores numéricos separados por puntos y crea efectos `Lm/e`, agregándolos mediante `Lm/c.a(...)`.
- `beff`: parsea un entero y llama a `Lm/a.a(int)`, sujeto a otro umbral de `b0/y.v2`.

Al final de `g`:
- lee un byte y lo guarda en `b0/J.u`;
- lee otro byte y llama a `a0/a.f(byte)` como modo de inicialización/spawn.

---

## 3. Productores de recursos que alimentan el parser

El parser usa tablas/cache que se rellenan por otros paquetes. Se siguieron los productores directamente usados por `a0/a.g` y `a0/a.f`.

### 3.1 Plantillas de background: opcode 0x21

En `a0/a.n(LY/a;)V`, rama `:pswitch_b`, la tabla packed-switch confirma opcode `0x21`.

- Limpia `b0/J.z`.
- Lee un short de cantidad.
- Por cada plantilla crea `h0/a`:
  - `a`: índice de plantilla;
  - `c`: short de ID de recurso;
  - `h`: byte de capa/blend;
  - `f/g`: shorts de ancho/alto;
  - byte de cantidad de pares;
  - arrays `i/j` con los bytes de esos pares.
- Agrega cada plantilla a `b0/J.z`.

Es la tabla consultada después por `b0/J.a(id)` durante la creación de placements.

### 3.2 Imágenes de background: opcode 0x20

En `a0/a.n`, rama `:pswitch_c`, opcode `0x20`.

- Lee short ID y longitud int.
- Lee el byte array y lo decodifica como `Ld0/a`.
- Guarda la imagen en `h0/a.m` con clave basada en ID + sufijo blend.
- Si no puede decodificarla, guarda una imagen placeholder.
- Cuando corresponde, escribe el recurso en disco mediante `LM/a.Y(...)` y registra la imagen mediante `LM/a.d(short,image)`.

Es la ruta de recepción que llena la cache usada por `h0/a.a()` y `h0/a.d()`.

### 3.3 Reglas de propiedades de tiles: opcode 0x5E

En `a0/a.n`, rama `:pswitch_1f`, la tabla packed-switch confirma opcode `0x5E`.

- Lee byte de cantidad de grupos.
- Crea `b0/J.E:int[][]` y `b0/J.F:int[][][]`.
- Por cada grupo lee una cantidad de reglas.
- Cada regla contiene un int de máscara/flags y una lista de bytes con IDs de tile.

`a0/a.f(B)` usa la fila `b0/J.e - 1`: recorre las reglas, compara cada ID de `F` contra los tiles de `b0/J.g` y hace OR de la máscara `E` correspondiente en `b0/J.h`.

El resultado es una tabla de propiedades/flags por celda del mapa. No se asigna significado exacto a cada bit de máscara sin mapear todos los consumidores de `J.h`.

### 3.4 Solicitudes salientes observadas

| Helper | Opcode | Payload | Contexto |
|---|---:|---|---|
| `La0/b.k0(int)` | `0x0A` | byte ID de mapa | falta `/mymap/<id>` |
| `La0/b.l0(int)` | `0x0B` | short tipo de mob | falta data de `/Mob/<tipo>` |
| `La0/b.F(short)` | `-0x20` (-32) | short ID de background | falta imagen/parte de background |
| `La0/b.X(byte)` | `-0x22` (-34) | byte | objeto de mapa tipo 4 / parámetro 2 |
| `La0/b.i()` | `-0x07` (-7) | coordenadas/estado de posición | corrección de spawn del jugador |
| `b0/l.f()` | `-0x27` (-39) | sin payload | activación inicial del mundo, condicionado por flag |

No se afirma que estos opcodes tengan el nombre semántico de los recursos; la tabla describe el byte firmado y el payload observado.

---

## 4. Finalizador de mapa: a0/a.f(byte)

Archivo `a0/a.smali`, método `f(B)V`, líneas aproximadas 2509–3700. Es llamado al final de `a0/a.g`.

### 4.1 Dimensiones y propiedades de tiles

- Convierte ancho/alto en tiles a píxeles multiplicando por 24 y guarda `b0/J.c` y `b0/J.d`.
- Prepara `b0/J.h` con una entrada por tile.
- Aplica las reglas `b0/J.E/F` recibidas por opcode `0x5E`: cada tile de `b0/J.g` se compara con las listas de IDs; las máscaras correspondientes se combinan en `b0/J.h`.
- Si faltan las tablas o hay una incompatibilidad, el bloque de reglas captura la excepción y continúa por su ruta de recuperación; no se prueba aquí el significado individual de los flags.

### 4.2 Reinicio del jugador

Obtiene `b0/e.a0()` y reinicia estado de entrada al mapa:
- `r=0`, `w=4`;
- limpia referencias de acciones/objetos temporales (`N1/E0/I0/H0/J0/B2/C2));
- reinicia `M2`;
- configura cámara con `b0/l.W(...)`;
- carga sprites del jugador con `b0/J.i()`;
- limpia/actualiza flags de movimiento y llama a helpers de UI/estado.

Si la coordenada Y del jugador está cerca del borde inferior del mapa, marca el flag correspondiente, corrige X con un desplazamiento aleatorio de hasta 80 px y llama a `La0/b.i()` para sincronizar la posición corregida.

### 4.3 Modo de aparición

El byte recibido por `a0/a.f(B)` controla efectos de spawn:

- Para ciertos valores distintos de 0 y 2, si el jugador está en la zona superior (`q <= 10`), crea un objeto `Z/V` con datos de posición/tipo y lo agrega a `Z/V.u`; también cambia un flag del jugador.
- Si el byte vale 2, activa `b0/e.U1` y crea un efecto `Lm/e` de tipo `0x6B` cerca del jugador (`x=p`, `y=q+25`).
- Si `b0/l.T` está activo y los IDs de mapa coinciden, actualiza cámara/posición con `b0/l.n(d0,e0)`.
- Si el ancho lógico lo requiere, llama a `b0/l.C()`.
- Llama a `b0/H.a()` y, si `b0/J.p` tiene nombre, prepara un banner de mapa usando el nombre y un valor `b0/J.s` durante 30 ciclos.

Al final llama a `f0/a.j()` y limpia `f0/a.t`.

### 4.4 Guardia anómala

La función comprueba el tamaño de `b0/e.o0`. Si la colección no está vacía, el código intenta obtener el primer elemento y termina lanzando explícitamente `ClassCastException`. La excepción sube a `a0/a.g`, cuyo catch activa la ruta de recuperación. El flujo normal presupone que `o0` esté vacía en este punto.

---

## 5. Activación: b0/l.f()

Archivo `b0/l.smali`, método `f()V`, aproximadamente líneas 28419–28716.

- Revisa efectos activos y puede inicializar audio/reproducir un sonido si hay efectos de tipos concretos.
- Limpia `h0/d.C` y `b0/e.c5`.
- Si `b0/l.U0` es false, crea un paquete `LY/a(-0x27)` y lo envía sin payload.
- Resuelve un estado auxiliar de `b0/j.o` y controles si corresponde.
- Activa flags de los paneles `E2/F2`, pone `V0=true`, `U0=false`, reinicia estado local y llama a `super.f()`.
- `h0/k.f()` establece `Lf0/a.a0` como pantalla activa y aplica el modo de pantalla completa.

Observación de flujo: en el camino inicial `-28/10`, `a0/a.f()` puede llamar a `b0/l.f()` antes de regresar; después `a0/a.j()` vuelve a llamar a `b0/l.f()` tras leer `b0/J.o`. El envío `-39` está condicionado por `U0`; el número de paquetes depende del valor de ese flag al entrar en cada llamada.

Una vez activo `b0/l`, el hilo de render ya documentado (`g0/e`) invoca el update y draw de la pantalla actual. La primera llamada efectiva de gameplay será `b0/l.g()` y `b0/l.d(La0/b;)`; son funciones enormes y quedan fuera de este bloque, que termina en la activación.

---

## 6. Colecciones resultantes

| Colección/campo | Contenido que añade este parser |
|---|---|
| `b0/l.G1` | actores/mobs `b0/u` y subclases; puede incluir actor asociado `b0/e.F0` |
| `b0/l.H1` | objetos de mapa `Z/z` y `Z/u` |
| `b0/l.E1` | efectos `Z/m`, deduplicados por `h` |
| `b0/J.y` | triggers `Z/X` |
| `Z/G.m` | diálogos asociados a triggers |
| `b0/J.A` | placements de decoración/background `h0/a` |
| `b0/J.g` | IDs de tiles del grid |
| `b0/J.h` | flags/properties por tile derivados de E/F |
| `b0/J.z` | plantillas de background `h0/a`, cargadas por opcode 0x21 |
| `h0/a.m` | cache de imágenes/blends de background |
| `h0/a.n/o` | listas auxiliares de recursos pendientes/usados |

---

## 7. Manejo de errores y límites

1. `a0/a.g` tiene un catch amplio: ante error de parseo/índice, llama `f0/a.g()`, marca `b0/E.y=true`, llama `f0/a.j()` y limpia el flag de transición. No se puede asumir que un paquete parcialmente parseado deje el mundo válido.
2. Los counts de triggers, mobs, objetos, efectos y backgrounds provienen de red; no se observan límites máximos explícitos en el parser antes de crear arrays/objetos.
3. Los índices de `b0/J.E/F`, `b0/J.z` y recursos deben ser coherentes; varios errores se manejan con catch, pero no todos los accesos tienen guard local.
4. El bucle reservado después del actor asociado al jugador consume solo el byte de cantidad y no procesa registros.
5. El parser de mob usa tipos 70–72 para subclases concretas; el resto puede ser `b0/u` o `b0/x` según un booleano. El significado de ese booleano no está nombrado.
6. El tipo 4 de objeto de mapa genera `Z/u` y envía opcode -34 con byte 2; no se asigna nombre de acción a ese paquete.
7. El byte `p0` de `a0/a.f` controla spawn/efectos, pero no se ha capturado una sesión para asociar cada valor a un evento de servidor concreto.
8. `b0/J.q` arranca en 0 y se actualiza explícitamente en la ruta de cambio de mapa `0x1C`; la ruta inicial `-28/10` no lo escribe en el fragmento observado, así que depende del estado previo/default.

---

## 8. Conclusión del bloque

La entrada al mundo es una reconstrucción de estado en varias capas:

1. Se prepara la cuadrícula de tiles (en línea en `-28/10`, o desde `/mymap/<id>` en `0x1C`).
2. `a0/a.g` actualiza al jugador y reconstruye triggers, mobs, objetos de mapa, efectos y decoración.
3. Los recursos de background se resuelven desde plantillas `0x21`, imágenes `0x20`, cache local o solicitud `-32`; los mobs pueden solicitar sus datos con `0x0B`.
4. `a0/a.f` calcula flags de tiles, reinicia el estado de aparición del jugador y prepara cámara/efectos.
5. `b0/l.f` activa la pantalla de mundo y puede enviar el paquete vacío `-39`.
6. El siguiente paso es el update/draw de gameplay `b0/l.g/d`, que queda como bloque posterior.

**No se ha analizado todavía combate, IA de mobs ni el ciclo completo de gameplay.** Este documento termina en el primer estado de mundo activo y separa las dependencias de recursos de las rutinas posteriores.
