# Sección 05 — Roster de personajes por servidor (opcode 0x18 / subopcode 0x7F)

## Estado y alcance

**Hallazgo confirmado:** el cliente 2.5.0 recibe una tabla de registros de personaje indexada por servidor y, si el servidor elegido tiene un registro, abre una pantalla de previsualización con el nombre y el avatar, además de acciones “Select” y “Back”.

**Límite importante:** el protocolo cliente no expone una lista anidada de varios personajes por servidor. La estructura visible contiene una sola ranura `b0/e` por índice de servidor. La acción “Select” no transmite explícitamente un ID de personaje; inicia el login en el servidor seleccionado. Por tanto, lo demostrado es una previsualización/selección de personaje existente asociada al servidor, no un selector de varios personajes dentro del mismo servidor.

Juego: Chú Bé Rồng Online 2.5.0  
Paquete: `com.bluedragonss.boysss`  
APK original SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`

Inspección estática del Smali decodificado del APK original. No se ejecutó el cliente contra un servidor ni se capturó tráfico real.

---

## 1. Ruta completa de entrada

### 1.1 Opcode externo

Archivo: `smali/a0/a.smali`, método `n(LY/a;)V`.

La tabla sparse-switch del dispatcher asigna el opcode entrante `0x18` a `:sswitch_9`. Esa rama llama:

```smali
invoke-static {p1}, La0/a;->y(LY/a;)V
```

El método `n` es el dispatcher de paquetes; el opcode `0x18` no es el opcode `-28` que se estudió para bootstrap/creación.

### 1.2 Subdispatcher

Método `a0/a.y(LY/a;)V`, líneas aproximadas 15871–16710.

1. Lee un byte del `DataInputStream` del paquete.
2. Procesa localmente varios subcomandos de estado/UI.
3. Para los subcomandos que no coinciden con sus casos explícitos, delega el byte leído a `a0/a.r(B,LY/a;)V`.
4. El valor `0x7F` llega a `r`, que es el caso que procesa el roster de servidores/personajes.

Los subcomandos bajos de `y` actualizan estados de juego/UI (mensajes, datos de sesión/entidades y temporizadores). No deben confundirse con el roster: la rama `0x7F` es una ruta separada.

### 1.3 Parser del roster

Método `a0/a.r(B,LY/a;)V`, líneas aproximadas 13720–14300.

Solo procesa el valor de subcomando `0x7F`; los demás valores retornan sin hacer el parseo de roster.

Orden de lectura:

1. Llama a `f0/a.j()` para limpiar/restablecer estado global de la capa UI.
2. Lee un UTF y lo guarda en `b0/E.v`. Este UTF es la cadena de configuración de servidores, no el nombre de personaje.
3. Llama a `b0/E.m(b0/E.v)` para analizar la configuración de servidores.
4. Lee un byte `count`.
5. Si `count > 0`, crea:
   - `b0/E.q = new byte[count]`
   - `b0/E.r = new b0/e[count]`
6. Recorre los índices `i = 0 .. count-1`:
   - lee un byte y lo guarda en `q[i]`;
   - accede a `b0/E.k[i]` (el resultado se descarta; el acceso también impone el límite de la lista de servidores);
   - si `q[i] > -1`, marca `b0/E.s = true`, crea `new b0/e()` en `r[i]` y carga:
     - `b0/e.z = q[i]` (byte);
     - `b0/e.e2` (short);
     - `b0/e.g2` (short);
     - `b0/e.f2` (short);
     - `b0/e.h2` (short);
     - `b0/e.X` (UTF, nombre mostrado).
   - si `q[i] <= -1`, no crea registro: la posición queda sin personaje.
7. Llama a `b0/E.p()` para serializar el roster y resolver el servidor inicial.
8. Reinicia algunos flags de sesión/UI (`b0/e.c5`, `h0/d.C`, `b0/E.y`).
9. Comprueba si hay algún registro de personaje y si existen credenciales guardadas.
10. Lee la preferencia `svselect`:
    - si vale `127`, abre el selector de región/tipo de servidor `b0/F.f()`;
    - si es otro índice, lo guarda en `b0/E.B`;
    - si `r[B]` existe, llama a `b0/D.i(r[B])`;
    - si `r[B]` es null, llama a `b0/E.j()` para continuar por el flujo de login.
11. Si el parseo/índice falla, la rama `catch` llama a `b0/F.f()` como fallback.

La estructura no es `server -> lista de personajes`. Es un arreglo plano `r[]` indexado por el mismo índice `B` que el cliente usa para elegir servidor.

---

## 2. Modelo de datos

### 2.1 Campos estáticos de b0/E

Archivo: `smali/b0/E.smali`.

- `k:[String]`: nombres de servidores.
- `l:[String]`: hosts.
- `n:[short/int]`: puertos.
- `p:[byte]`: flags/versiones de servidor que se aplican mediante `LZ/Y.a`.
- `t/u:[byte]`: parámetros auxiliares por servidor.
- `m:int`: índice de servidor predeterminado leído de la configuración.
- `B:int`: servidor seleccionado actualmente; se usa como índice en `k/l/n/p/t/u` y también en `r`.
- `q:[byte]`: marcador/tipo de personaje por servidor.
- `r:[b0/e]`: registro de previsualización por servidor.
- `s:boolean`: flag que se pone a true cuando el parser encuentra al menos un registro válido.

### 2.2 Registro b0/e

Cada registro creado por `a0/a.r` contiene solo estos datos de roster:

| Campo | Fuente | Uso comprobado |
|---|---|---|
| `z` | byte `q[i]` | Se usa como selector de tipo/modelo para cargar tablas y sprites del avatar. No está demostrado que sea un ID único de personaje. |
| `e2` | short | Se copia al modelo de previsualización y participa en la selección/carga de partes gráficas. |
| `g2` | short | Se copia y se utiliza por el render del personaje. |
| `f2` | short | Se copia y se utiliza por el render del personaje. |
| `h2` | short | Se copia; el render puede solicitar el recurso asociado si no está cargado. |
| `X` | UTF | Nombre del personaje mostrado en la pantalla de previsualización. |

El parser no lee nivel, experiencia, estadísticas completas ni una colección de IDs de personaje. Es un descriptor compacto de avatar/preview.

### 2.3 Relación con el índice de servidor

`b0/E.B` es inequívocamente el índice de servidor: los métodos de `b0/E` lo usan para seleccionar host, puerto, flags y nombre del servidor, y lo persisten como `svselect`.

El mismo `B` se usa para acceder a `b0/E.r[B]`. El parser crea una sola ranura por índice; no existe un segundo nivel de arrays para varios personajes en el mismo servidor. La interpretación más sólida es: **una previsualización de personaje asociada a cada servidor**, con marcador negativo cuando no hay personaje para ese servidor.

El código accede a `b0/E.k[i]` durante el bucle de roster y más tarde usa `r[B]`; no comprueba explícitamente que `count == k.length`, pero presupone longitudes compatibles. Si el count excede el número de servidores, el acceso falla y se cae al fallback `b0/F.f()`.

---

## 3. Dependencias de configuración y persistencia

### 3.1 b0/E.m(String): configuración de servidores

Método `b0/E.m(Ljava/lang/String;)V`, líneas aproximadas 777–1382.

- Divide la cadena recibida por comas.
- Cada entrada de servidor se divide en campos separados por `:`.
- Construye los arrays `k/l/n/p/t/u`.
- Interpreta los tokens finales como configuración global/índice predeterminado `m`.
- Guarda la cadena de configuración en `NRlink3`.

La cadena `NRlink3` sí tiene una ruta de lectura en el arranque (`b0/G`), a diferencia del cache de roster descrito abajo.

### 3.2 b0/E.p(): cache del roster

Método `b0/E.p()V`, líneas aproximadas 1383–1620.

- Crea un `DataOutputStream`.
- Escribe el tamaño de `q`.
- Por cada índice escribe `q[i]`.
- Si `q[i] > -1`, escribe en orden `e2`, `g2`, `f2`, `h2` como shorts y `X` como UTF.
- Persiste los bytes en `NRlink_extra`.
- Después llama a `b0/G.i()` para resolver/aplicar el servidor seleccionado.

Búsqueda transversal en el Smali: `NRlink_extra` aparece como escritura en `b0/E.p()`; no se encontró un lector de esa clave en los archivos Smali inspeccionados. Por tanto, se puede afirmar que se serializa y persiste, pero no que el cliente lo recargue en el siguiente arranque.

### 3.3 b0/G.i(): resolución del servidor inicial

Método `b0/G.i()V`, líneas aproximadas 42–111.

- Lee `svselect` y lo copia a `b0/E.B`.
- Si no existe selección guardada (`-1`), usa `b0/E.m` como servidor predeterminado y llama `b0/E.k(m,true)` para persistirlo.
- Llama a `b0/E.i()` para aplicar el servidor.

### 3.4 b0/E.i(): aplicación del servidor

Método `b0/E.i()V`, líneas aproximadas 276–414.

- Copia `l[B]` a `LH/g.b` (host).
- Copia `n[B]` a `LH/g.c` (puerto).
- Aplica `p[B]` mediante `LZ/Y.a`.
- Actualiza `h0/d.I` con `k[B]` (nombre de servidor).
- Actualiza el estado de la pantalla/lista de servidores.

### 3.5 b0/E.k(int,boolean): persistencia de selección

Método `b0/E.k(IZ)V`, líneas aproximadas 748–776. Actualiza `b0/E.B`; cuando el segundo parámetro lo solicita, guarda el índice como `svselect`.

---

## 4. Decisión después de parsear el roster

La rama final de `a0/a.r` combina tres dimensiones:

- `b0/E.s`: se encontró al menos un registro con marcador positivo;
- `acc` y `userAo+B`: hay o no credenciales/token guardado;
- `svselect`: servidor seleccionado o sentinel `127`.

Comportamiento comprobado:

1. Si no se encontró ningún registro y no hay credenciales/token, llama a `b0/E.j()`.
2. Si `svselect == 127`, abre `b0/F.f()` (selección de región/tipo de servidor).
3. Si hay un índice de servidor válido y `r[B]` no es null, abre la previsualización con `b0/D.i(r[B])`.
4. Si el servidor elegido no tiene registro (`r[B] == null`), llama a `b0/E.j()` para continuar con login.

El código no salta directamente desde un registro inexistente al formulario de creación `b0/j`. Primero continúa por login; la apertura del formulario de creación ocurre por una respuesta de servidor distinta (opcode externo `2`, ya documentado en el archivo principal).

---

## 5. Pantalla de previsualización: b0/D

Clase: `smali/b0/D.smali`. Extiende `h0/k` e implementa `Z/i`. La instancia global se crea en `MainActivity` y se asigna a `Lf0/a.m1`.

### 5.1 Carga del registro

Método `b0/D.i(Lb0/e;)V`, líneas aproximadas 759–1140.

1. Crea un nuevo `b0/e` y lo guarda en `b0/D.h`.
2. Copia desde el registro recibido `z`, `e2`, `d2`, `g2`, `f2`, `h2` y `X`.
3. Copia `z` a `b0/D.i`; se usa como índice de tipo/modelo.
4. Desactiva el menú genérico `b0/t`, llama a `f0/a.j()` y obtiene la instancia singleton de `b0/l`.
5. Llama a `b0/l.R()` para cargar la tabla de partes `NR_part` en `b0/l.x1`.
6. Activa `b0/D` como pantalla actual mediante `super.f()`.
7. Carga las tablas de modelo correspondientes a `z` desde `LZ/v` y prepara los campos estáticos de `b0/J`.
8. Llama a `b0/J.i()` para cargar la secuencia de sprites del personaje.
9. Llama a `f0/a.q(m[z])` y a `b0/l.W(j,k)` para configurar el modo gráfico y el viewport/cámara del preview.
10. Marca `b0/e.c5 = true` y crea los controles de pantalla: “Select” (evento 100), “Back” (101) y nombre del servidor (102).

### 5.2 Modelo y recursos gráficos

- `b0/J.i()V`, líneas aproximadas 812–1136: usa el tipo/modelo configurado en `b0/J` y carga la secuencia de sprites desde `/t/<tipo>.png` o `/t/<tipo>$<frame>.png`. Mantiene la secuencia de animación para el preview.
- `b0/l.R()V`, líneas aproximadas 5946–6511: lee la preferencia/cache `NR_part` y construye `b0/l.x1:[La0/b]`, la tabla de partes gráficas.
- `b0/l.W(II)V`, desde línea aproximada 7033: calcula centro, dimensiones y posición de cámara/viewport para la pantalla.
- `b0/e.e0(...)`, líneas aproximadas 27964–29259: dibuja el modelo del personaje usando el tipo y los índices de partes `e2/g2/f2/h2`. Si el recurso indicado por `h2` falta, puede solicitarlo mediante el protocolo de recursos. Los nombres exactos de cada parte no están codificados en estos campos y no se asignan semánticas como “pelo”, “armadura” o “arma” sin examinar los assets.

### 5.3 Dibujo y actualización

- `b0/D.d(La0/b;)V`, líneas 230–538: dibuja el fondo/escena del preview, el personaje `h`, su nombre `h.X`, los controles heredados de `h0/k` y el botón con el nombre del servidor.
- `b0/D.g()V`, líneas 629–758: actualiza la animación del personaje y comprueba el estado de conexión. En la ruta desconectada usa un contador y vuelve a aplicar el servidor mediante `b0/E.i()`; cuando está conectado, avanza la animación y procesa el control auxiliar de servidor.
- `b0/D.j([B)V` y `b0/D.k([B)V`, llamados desde la inicialización de `MainActivity`, cargan datos estáticos del escenario/mapa usado detrás del avatar. No son el roster recibido por red.

### 5.4 Eventos visibles

Método `b0/D.e(int,Object)V`, líneas 539–628. Los botones se crean con estos eventos:

| Evento | Etiqueta/función | Acción |
|---|---|---|
| 100 | “Select” | Llama a `b0/E.j()` y comienza el flujo de login para el servidor seleccionado. |
| 101 | “Back” | Llama a `b0/E.f()` para volver a la pantalla/lista de servidores. |
| 102 | Nombre del servidor | Pone `B=-1`, persiste el cambio y llama a `b0/F.f()` para abrir la selección de región/tipo de servidor. |

La etiqueta “Select” es la constante `LZ/Y.p1`; “Back” es `LZ/Y.t1`. El personaje y el nombre se muestran antes de pulsar Select.

---

## 6. Qué hace realmente Select: login del servidor elegido

Método `b0/E.j()V`, líneas aproximadas 415–745.

1. Asegura que exista la instancia `h0/d` y activa/prepara el formulario.
2. Construye la clave `userAo + B` para el servidor seleccionado.
3. Comprueba si existen `acc` y `userAo+B`.
4. Prepara la pantalla y envía el paquete de inicialización de cliente mediante `La0/b.y0()`.
5. Si no hay credenciales/token, usa `La0/b.W()` para solicitar el flujo de login.
6. Si hay token o credenciales, llama al flujo de autenticación (`h0/d.j()` o `La0/b.V(...)`) según el estado.
7. Persiste `B` como `svselect`.
8. Actualiza el nombre del servidor en `h0/d.I` y el estado de conexión/UI.

Importante: el mensaje de login `La0/b.V(...)` contiene los datos de cuenta, versión de cliente y un byte de modo; no escribe `b0/e.z`, `b0/e.X` ni un identificador de registro de personaje. El evento Select tampoco serializa el registro de preview.

Conclusión: el cliente selecciona el servidor `B` y muestra el personaje asociado a esa ranura; después inicia el login en ese servidor. La asociación cuenta+servidor→personaje parece estar resuelta por el servidor, no por un ID de personaje explícito en el paquete de login visible.

---

## 7. Bifurcación completa conocida

```mermaid
flowchart TD
    A["Servidor envía opcode 0x18"] --> B["Subopcode 0x7F"]
    B --> C["Parsear configuración de servidores"]
    C --> D["Parsear q[] y r[]: un registro por ranura"]
    D --> E["Persistir roster y resolver svselect"]
    E --> F{"svselect = 127?"}
    F -- Sí --> G["b0/F: selector de región/tipo"]
    F -- No --> H{"r[B] existe?"}
    H -- Sí --> I["b0/D: preview de personaje y nombre"]
    I --> J{"Acción del usuario"}
    J -- Select --> K["b0/E.j: login al servidor B"]
    J -- Back --> L["b0/E.f: lista de servidores"]
    J -- Servidor --> G
    H -- No --> M["b0/E.j: flujo de login"]
    M --> N["Respuesta posterior del servidor"]
    N --> O["Opcode 2: b0/j, creación de personaje nuevo"]
```

La última arista hacia opcode 2 representa la bifurcación cliente conocida para abrir creación, no una garantía de que toda ausencia de registro produzca inmediatamente ese paquete. La condición exacta que decide el servidor no está disponible en el APK.

---

## 8. Riesgos y límites encontrados

1. **Flag sticky:** `b0/E.s` se pone en true cuando encuentra un registro válido, pero en la ruta Smali inspeccionada no se encontró una asignación de vuelta a false. Si `a0/a.r` se ejecuta varias veces durante la misma vida del proceso, el flag puede conservar un “hay personaje” anterior. Falta confirmar si el protocolo solo envía este roster una vez por sesión.
2. **Arrays no vaciados con count cero:** `q/r` se reasignan solo cuando `count > 0`. Si llega count cero, los arrays previos no se limpian explícitamente.
3. **Sin validación explícita de igualdad:** el parser fuerza un acceso a `k[i]` en cada iteración, pero no comprueba `count == k.length`. Si excede la lista, la excepción lleva a `b0/F.f()`.
4. **Índice de servidor sin guard explícito:** `r[B]` se indexa dentro de un bloque try/catch. Un índice fuera de rango termina en el fallback a `b0/F.f()`.
5. **Cache de roster sin lector Smali localizado:** `NRlink_extra` se escribe, pero la búsqueda en Smali no encontró un punto de lectura. No se afirma que se recupere al reiniciar.
6. **Semántica de campos parcialmente opaca:** `z` funciona como selector de modelo; los cuatro shorts alimentan recursos gráficos. No se les asignan nombres anatómicos/equipamiento sin mapear los assets.

---

## 9. Conclusión

La ruta de personajes existentes queda localizada y reconstruida a nivel cliente:

- Entrada: **opcode `0x18`, subopcode `0x7F`**.
- Colección: `b0/E.q:[B` + `b0/E.r:[Lb0/e`, una ranura por índice de servidor.
- Registro: tipo/modelo `z`, cuatro referencias short y nombre UTF `X`.
- Selección/previsualización: `b0/D.i(r[B])`.
- UI: avatar y nombre, botones Select/Back y nombre de servidor.
- Acción Select: login al servidor `B`, sin ID de personaje explícito en el paquete de login.
- Ausencia de registro en el servidor elegido: flujo de login; la creación nueva se abre después por la ruta de respuesta opcode `2` → `b0/j`.

**Resultado clave:** el cliente no presenta una lista de varios personajes por servidor en este protocolo. Presenta el personaje asociado al servidor elegido y permite entrar a ese servidor. El opcode `0x1B` analizado en el documento de menú es un selector genérico de opciones y no debe confundirse con este roster real.

Queda pendiente confirmar el comportamiento exacto del servidor tras el login y verificar en runtime si el flag `s` y el cache `NRlink_extra` tienen efectos adicionales fuera de los lectores Smali localizados.


## Addendum: el selector de servidores también representa el tipo de personaje

Se siguió el uso transversal de `b0/E.q[]` y se encontró una segunda confirmación independiente del significado de sus bytes.

Archivo: `smali/b0/F.smali`.

- `b0/F.f()V` (aprox. líneas 1532–1991) carga exactamente tres imágenes `/iconHead_0.png`, `/iconHead_1.png` y `/iconHead_2.png` en `b0/F.e0:[Ld0/a]`.
- `b0/F.i(BB)V` (líneas 3871–4862) construye las opciones de servidor. Para cada índice `i`, consulta `b0/E.q[i]`. Si el valor es mayor que `-1`, usa ese valor como índice de `b0/F.e0[]` y asigna la imagen resultante a `LZ/c.h` del control que representa ese servidor.
- Por tanto, `q[i]` no es un ID opaco de personaje: funciona como índice de uno de los tres iconos de cabeza disponibles. El valor negativo representa ausencia de personaje en esa ranura.
- La rama no comprueba que el valor sea menor que 3 antes de indexar `e0[]`; el protocolo presupone que el servidor envía solo 0, 1 o 2.
- `b0/F.e(ILjava/lang/Object;)V` (líneas 1131–1531) maneja la selección de una opción de servidor: cierra/reinicia el transporte, guarda el índice seleccionado en `b0/E.B` y `svselect`, aplica host/puerto con `b0/E.i()`, actualiza la lista con `b0/E.q()` y activa `b0/E.f()`.

Esto confirma que el cliente marca visualmente qué servidores tienen un personaje y qué tipo de avatar está asociado. El siguiente paso de previsualización completa sigue siendo `b0/D.i(r[B])`. La interfaz de `b0/F` es un selector de región/tipo de servidor con iconos de personaje, no una lista de varios personajes dentro del mismo servidor.


## Addendum: límite de login y entrada al mundo después de Select

Esta parte enlaza el evento 100 de `b0/D` con los handlers de autenticación ya estudiados en Sección 04 y con la transición de mundo.

### 1. Select inicia login, no envía el descriptor del personaje

`b0/D.e(100,...)` llama a `b0/E.j()`. Esa rutina prepara `h0/d`, envía la inicialización de cliente `La0/b.y0()`, usa el servidor `B` y la clave de token `userAo+B`, y luego:

- si hay cuenta/contraseña guardadas, `h0/d.j()` construye el login normal;
- si no hay cuenta pero sí token por servidor, usa la ruta de token;
- si no hay credenciales/token, envía `La0/b.W()` y deja disponible el formulario manual.

El mensaje `La0/b.V(...)` escribe usuario/token, contraseña o cadena auxiliar, versión `2.5.0` y un byte de modo. No serializa `b0/e.z`, `X`, ni un ID de personaje. La elección visible del preview es, por tanto, el servidor `B`; el personaje se asocia a ese usuario+servidor del lado servidor.

### 2. Opcode 1 no es la entrada al mundo

En `a0/a.n(LY/a;)V`, la respuesta opcode `1` lee un booleano:

- false: lee un UTF y lo presenta mediante `f0/a.A(String)`;
- true: limpia `h0/d.y`, elimina `userAo+B`, llama `f0/a.j()` y vuelve a invocar `h0/d.j()`.

La rama true no cambia directamente a `b0/l` ni abre el mundo. Su efecto visible es limpiar el token y reevaluar el login con las credenciales que queden. No debe describirse como confirmación definitiva de entrada al juego.

### 3. Bootstrap de recursos: opcode -28 / subopcode 4

En `a0/a.j(LY/a;)V`, la rama subopcode `4`:

- llama a `h0/d.k()` para persistir el estado de credenciales;
- actualiza flags de bootstrap/descarga;
- lee cuatro bytes de versión de recursos;
- compara la versión remota con la local;
- solicita/coordina actualización de recursos cuando corresponde.

Esto es un estado posterior al login en el protocolo, pero por sí solo no activa el mundo.

### 4. Entrada efectiva al mundo: opcode -28 / subopcode 10

En el mismo `a0/a.j(LY/a;)V`, la rama subopcode `10`:

- lee dimensiones y datos de la estructura de mundo;
- delega el parseo extenso a `a0/a.g(LY/a;)V`;
- procesa el byte/estado final de la respuesta;
- llama a `b0/l.f()` para activar la pantalla del mundo.

Este es el punto de transición visible a la pantalla de juego. El parser `a0/a.g` y el estado de mundo quedan como siguiente bloque de gameplay; aquí solo se usa como frontera de entrada.

### 5. Bifurcación que queda del lado servidor

El cliente demuestra estos caminos:

- **Hay registro para B:** preview `b0/D` → Select → login al servidor B → bootstrap `-28/4` → mundo `-28/10`.
- **No hay registro para B:** `b0/E.j()` → login/formulario. Una respuesta opcode `2` abre el formulario de creación `b0/j`; su envío `-28/2` y respuesta posterior están siendo estudiados en el bloque complementario de otro agente.

No hay evidencia estática suficiente para afirmar qué condición exacta del servidor decide entre `-28/4`, `-28/10` y opcode `2`; el APK solo muestra cómo reacciona el cliente a cada mensaje.
