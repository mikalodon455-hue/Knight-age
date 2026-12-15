# Sección 07J — Control de objetivo/acción del mundo: b0/l.x(boolean)

## Función raíz y propósito observado

**Función raíz:** `b0/l.x(Z)V`, `smali/b0/l.smali`, líneas aproximadas 47939–53249 (más de 5.300 líneas).

Es el despachador central de acción sobre el objetivo actual. No es únicamente “autoataque”: coordina cuatro categorías de objetivo del jugador y una ruta de skill:

| Campo del jugador principal | Tipo de referencia |
|---|---|
| `E0` | mob `b0/u` |
| `H0` | objeto de mapa `Z/z` |
| `I0` | otro jugador `b0/e` |
| `J0` | objeto móvil/recogible `Z/m` |

También consulta los triggers `O()/P()` de `b0/e` y la skill seleccionada `p0:LZ/K`.

El parámetro booleano p1 tiene un efecto concreto: cuando es false ejecuta primero comprobaciones de los triggers rectangulares O()/P(); si encuentra un trigger compatible y pasan las guardas de E0, despacha su callback y retorna; si no, continúa por el flujo común. Cuando es true omite esas comprobaciones iniciales. La búsqueda global encontró diez call-sites directos: nueve pasan true y uno pasa false (b0/l.h():35041). El caller false se alcanza desde el update global f0/a mediante la llamada virtual Lh0/k.h() cuando el controlador activo es b0/l; no es código muerto.

---

## 1. Flujo completo de x(Z)

### 1.1 Guardas iniciales

- Comprueba si hay un jugador objetivo `I0` y si la diferencia vertical es grande (48 px o más) junto con una condición de colisión del mapa.
- En esa situación limpia referencias/ruta y flags del jugador, reinicia `P` y retorna.
- Si `p1=false`, obtiene los triggers O() y P(); si encuentra uno que contiene la posición del jugador y pasan las guardas de E0, ejecuta el callback Z/c asociado y sale; si no, sigue al despacho común.
- Si el mapa está en el ID especial 51 y hay un objeto `H0` seleccionado, puede salir sin ejecutar la acción general.
- Comprueba estados de movimiento/acción del jugador y si hay una acción de habilidad ya en curso.

### 1.2 Validación de objetivo y habilidad

- Usa `q(Lb0/n;)` para comprobar obstrucción vertical/ruta al objetivo.
- Usa `T(Lb0/u;)` para comprobar si el mob puede ser objetivo.
- Usa `t()` para comprobar que la skill seleccionada tenga recursos disponibles.
- Si el jugador está ocupado según `S()`, no inicia una nueva acción.
- Limpia o conserva `N1` (waypoint) y `P` según el resultado.

### 1.3 Objetivo mob E0

Cuando `E0` está presente:

1. Activa `b0/l.a3=true`, flag que el update global consume para autoacción/autoataque.
2. Valida el mob mediante `T(E0)`.
3. Revisa tipo/estado del mob y las condiciones de la entidad asociada.
4. Calcula distancias X/Y y comprueba colisiones con `b0/J.q(II)` / `b0/J.p(III)`.
5. Si el personaje ya está dentro del rango de la acción:
   - orienta al jugador;
   - valida la skill con `t()`;
   - selecciona/activa mediante `y(LZ/K)` o `b0/e.G0(LZ/M;I)`.
6. Si está fuera de rango:
   - calcula un punto de aproximación;
   - crea/actualiza `N1:LZ/y` como waypoint;
   - configura el control contextual `l0:LZ/c` cuando corresponde;
   - actualiza velocidad/dirección y envía movimiento mediante `La0/b.i()`.
7. Para tipos especiales de mob y estados particulares puede limpiar el target o evitar el movimiento automático.

Esta rama es el núcleo de autoaproximación y uso de skill contra mobs.

### 1.4 Objetivo objeto de mapa H0

Cuando `H0` existe:

- obtiene la posición del objeto y compara distancia con el jugador;
- si está dentro del rango de interacción (40 px en las comprobaciones observadas):
  - comprueba flags de bloqueo y datos de plantilla `Z/A`;
  - si la plantilla permite interacción, llama a `La0/b.c0(templateId)`;
  - `c0(int)` crea paquete opcode `0x21` (33) y escribe el ID como short;
  - actualiza el estado de movimiento/UI y limpia ruta previa.
- si está fuera de rango:
  - calcula una coordenada de aproximación evitando tiles bloqueados;
  - crea `N1:LZ/y` con destino;
  - crea `l0:LZ/c` con evento `0x1F42` (8002) cuando corresponde;
  - envía el estado de movimiento mediante `La0/b.i()`.

Esta ruta maneja la aproximación/interacción con objetos de mapa; el significado de cada ID de plantilla depende del objeto y de su handler remoto.

### 1.5 Objetivo jugador I0

Cuando `I0` está presente:

- comprueba estados del jugador objetivo y las condiciones de visibilidad/acción;
- si la distancia permite interactuar, llama a `t0()` para crear el menú contextual;
- la ruta también puede emitir dos paquetes distintos:
  - `La0/b.N(id)`: opcode firmado `-0x4F` (-79), payload int;
  - `La0/b.b0(id)`: opcode firmado `-0x1E` (-30), payload byte `0x3F` seguido de int.
- si está lejos, crea waypoint `N1`, calcula ruta y usa `La0/b.i()` para sincronizar movimiento.
- la selección de jugador se mantiene en `I0` y se limpia cuando la entidad deja de ser válida.

No se atribuye “trade”, “duelo” o “grupo” a esos opcodes sin seguir sus handlers de respuesta; el hecho comprobado es el payload y el menú que los precede.

### 1.6 Objetivo objeto móvil J0

Cuando `J0:LZ/m` está seleccionado:
- si el objeto no está ya en posición de llegada, usa `s0()`;
- `s0()` compara la distancia entre el jugador y el objeto;
- dentro de 40 px:
  - para el ID de configuración distinto de `0x2A1`, llama a `La0/b.f0(itemId)`;
  - `f0(int)` crea paquete opcode firmado `-0x14` (-20) y escribe el ID como short;
  - para el caso especial `0x2A1`, crea un objeto `Z/z` y un mensaje `m/b` con cadenas localizadas.
- fuera de rango:
  - establece `N1` con las coordenadas del objeto;
  - crea un control `LZ/c` con evento `0x1F42`;
  - prepara el desplazamiento del jugador.
- al completar, limpia `J0` y la ruta.

Esta es la ruta de recogida/alcance de objetos móviles; el significado de cada ID depende de la configuración `Z/q`.

### 1.7 Acción de skill sin objetivo de mundo

Al final, si no hay una ruta de interacción prioritaria:
- valida la skill `p0:LZ/K`;
- consulta el tipo `N.a`, el estado de acción y las condiciones de mapa;
- puede llamar a `b0/e.G0(LZ/M;I)` para iniciar la secuencia de habilidad;
- actualiza `O1`, `j0`, `P` y otros flags del jugador.

---

## 2. Helpers directos de x(Z)

### 2.1 w(Lb0/n;) — seleccionar un objetivo

Archivo `b0/l.smali`, aprox. líneas 47440–47937.

- Evita cambiar a un objetivo si ya hay otro mob en el campo `v`, salvo si el objetivo es el objeto `H0`.
- Llama a `q(target)` para validar obstrucción vertical.
- Usa `s0` como cooldown de selección; si está activo, no repite.
- Calcula distancia horizontal y la clasifica en cuatro bandas:
  - hasta 80 px;
  - 81–200 px;
  - 201–400 px;
  - más de 400 px.
- Crea un efecto de selección `m/o.c(...)` con sprite `0x87` o `0x88`, según categoría del objetivo.
- Limpia `N1`, reinicia velocidades del jugador y llama a `target.b()`.
- Pone `P=1`, llama a `x(false)`, guarda coordenadas objetivo en `J/K` y ajusta flags `H/I`.

Es el punto común de selección de objetivo antes de la acción.

### 2.2 T(Lb0/u;) — validez de mob

- false si el mob es null.
- true si el estado `B0` del jugador principal es 5.
- Si el jugador está en una condición `J()` y el mob no tiene el flag `J`, devuelve false.
- Rechaza el mob que ya coincide con `F0`.
- Busca una entidad remota por el ID `mob.w` mediante `D(int)`.
- Si no existe esa entidad, devuelve true.
- Si existe y su `B0==5`, devuelve true; en otro caso delega en `b0/e.S(entity)`.

### 2.3 q(Lb0/n;) — obstrucción vertical

- Devuelve false si el objetivo es null.
- Obtiene `target.g()` (coordenada Y para `b0/u`, `b0/e` y `Z/m`).
- Si el objetivo está por debajo del jugador, recorre Y en pasos de 5 px.
- En cada paso llama a `b0/J.p(playerX,stepY,0x2000)`.
- Si encuentra obstrucción, limpia `P` y `N1` y devuelve true.
- Si no encuentra obstáculo, devuelve false.

### 2.4 t() — gate de recursos de skill

- Revisa `p0:LZ/K` y la categoría `p0.a.d`.
- Para categorías que consumen recurso, compara el valor `K` del jugador con el coste `p0.i`.
- Para la categoría con coste porcentual, compara `K` con `N * cost / 100`.
- Si falta recurso, muestra `LZ/Y.z1`, limpia `P` y devuelve false.
- Si no hay skill válida o el catálogo `q0:LZ/T` tiene `c<=1`, muestra `LZ/Y.M0` y devuelve false.
- Devuelve true solo cuando pasa las guardas.

### 2.5 t0() — menú contextual de jugador

- Limpia `P` y reinicia estados de input.
- Comprueba que `I0` sea válido y que no exista ya un menú activo en `Lf0/a.c0.b0`.
- Crea botones `LZ/c` según los datos de `I0`, `q0:LZ/T` y el estado `Y/w` del jugador objetivo.
- Se observan eventos `0x2B68`, `0x2B69`, `0x7D3`, `0x7D4`, `0x2EE4` y un evento `0x1AF37` en ciertas condiciones.
- Los textos se obtienen de `LZ/Y`; los controles se agregan a `Lf0/a.c0.b0`.
- Este helper construye el menú; los significados de cada opción deben seguirse desde los handlers de esos eventos.

### 2.6 s0() — recogida de objeto móvil

- Comprueba `J0:LZ/m`.
- Si el jugador está a menos de 40 px en X e Y:
  - si el ID de configuración no es `0x2A1`, envía `La0/b.f0(itemId)`;
  - si es `0x2A1`, crea un objeto `Z/z` y un mensaje `m/b` con textos localizados.
- Si está lejos, crea `N1:LZ/y` con las coordenadas del objeto y un control `LZ/c` de evento `0x1F42`.
- Usa `Lf0/a.c/d()` para actualizar el estado de input y el panel.

### 2.7 y(LZ/K;) — seleccionar/usar skill

- Sale si `A2) está activo, si `S()` indica que el jugador está ocupado o si `q0.c<=1`.
- Asigna `p0) a la skill seleccionada.
- Si cambia la skill seleccionada:
  - envía `La0/b.r0(skillId)`, opcode `0x22` (34) con short;
  - llama a `B0()`;
  - actualiza `k0), `j0) y `P`.
- En la ruta de uso activo:
  - construye paquete opcode `-0x2D` (-45);
  - escribe subopcode byte `20`;
  - escribe skill ID byte;
  - escribe posición del jugador X/Y como shorts;
  - escribe dirección como byte;
  - escribe posición objetivo X/Y como shorts (mob o jugador);
  - envía el paquete por `Lg0/b`.
- Actualiza skill seleccionada y limpia `P).

### 2.8 B(LZ/K;), B0() y S()

- `B(skill)`: valida recursos mediante `t()`; si procede, envía `r0(skillId)`, limpia la selección anterior, asigna `p0), llama a `b0/e.i1()` y reinicia `P`.
- `B0()`: desactiva el puente de input `b0/t.a`, limpia el texto del input compartido `h0/b`, limpia su flag y llama a `LM/a.m()`; también ajusta estados temporales del jugador.
- `S()`: devuelve true cuando cualquiera de los flags de acción/ataque `H2/G2/I2/x3`, el flag `V` del controlador o `X0` del jugador indica que no se debe iniciar otra acción.

### 2.9 D(int) — buscar jugador remoto

Recorre `b0/l.D1` y devuelve la entidad `b0/e` cuyo ID `y` coincide con el argumento. Devuelve null si no hay coincidencia.

### 2.10. D=10 — peer-context menu, renderer/input y ciclo -79/-30

**Entradas D=10:** además de los callers internos de x(), hay dos call-sites directos que preparan D=10 y solicitan datos del peer:
- b0/l.x(Z): después de t0() (aprox. línea 51777) y de las guardas de proximidad/estado/UI, asigna D=10, llama S0(2), L0(), guarda I0 en c0.l0, llama n1() y envía N(I0.y) (outer -79) seguido de b0(I0.y) (outer -30, byte 0x3F + int32).
- Z/c.d() callback 0x2B67 (“Menu”), creado por b0/e como overlay de proximidad: asigna D=10, guarda el peer en c0.l0, llama n1() y envía la misma pareja -79 y -30/0x3F.

El tercer call-site directo de N es la entrada D=13 por inbound -86/1; c1(peer) solo tiene ese caller. El grafo indirecto hacia x() incluye 0x2EE4 (creado localmente por t0() sin listener) a través de A(K,...); 0x2B33 también mapea a A(K,...) en el dispatcher interno listenerless de Z/c, pero su construcción/listener no quedó identificada y permanece como ruta condicional. 0x1F42 llega directamente a x(true) solo cuando el Z/c fue creado sin listener (b0/l.s0()). El mismo ID 0x1F42 con listener b0/y en el menú D=11 entra en b0/y.e() y envía outer -80/2; no llama x(). Todas las rutas a x() siguen sujetas a sus guardas internas.

**Renderer:** b0/y.T(canvas) despacha D=10 a n0(canvas). Antes del branch por D, T() llama v0(canvas) como header común. En v0(), D=10 exige l0 != null, dibuja el peer/portrait y llama W(canvas,l0). W() muestra m con etiqueta localizada Z/Y.Q2 (“Power”) y W0 cuando está disponible. n0() dibuja las filas de b0/y.b0 con Z/c.b como título y Z/c.o como descripción, resaltando x0. D=10 representa un menú contextual del peer con encabezado de metadata y lista de acciones.

**Input:** b0/y.o1() tiene packed-switch base 7; D=10 cae en :pswitch_a. Para una fila válida pone Z0=true y llama M(). El bloque común Z0 calcula el offset entre b0 e i0, asigna el short action ID a I0.B cuando corresponde, invoca el Z/c.d() seleccionado y luego limpia b0, i0 y l0. Esta es la asignación explícita de null a l0 al cerrar por selección D=10; M() por sí mismo no lo limpia. El método C() no es el branch D=10 de ese dispatcher: z() lo llama cuando E==3 y J.length==4, o E==4. D=10 usa o1() para seleccionar sus filas; no afirmar que C() sea imposible si E conserva un valor previo.

**Outer -30 y menú dinámico:** a0/b.b0(int) envía outer -30 con byte 0x3F + int32 peer ID, inmediatamente después de N(-79) en ambos callers D=10. Inbound a0/a.n() mapea outer -30 a a0/a.k(). El subtype 0x3F lee signed byte count; si es positivo limpia i0, llama b0/H.c() y lee por fila UTF label + UTF description + short actionId; agrega el ID a i0, lo copia a I0.B, crea Z/c(label,0x2B6B,I0) con descripción en Z/c.o, añade a c0.b0 y llama H.a()/L0(). Para count<=0 no reconstruye ni limpia. Para count>0 limpia i0 pero no elimina los elementos previos de b0, por lo que respuestas positivas repetidas antes de la limpieza D=10 podrían acumular filas.

La selección de un callback 0x2B6B envía outer -30 con byte 0x40, int32 peer ID y short I0.B; no hay branch 0x40 en el parser inbound a0/a.k(), así que no se asigna outcome de servidor.

**Diferencias de callback y paquetes observados (sin inferir nombres de negocio):**
- 0x2B67 es el botón “Menu” de proximidad que abre D=10 y solicita -79/-30/0x3F.
- 0x2B68 llama a0/b.C(1,peerId): outer -80 (0xB0), byte 1 + int32 peerId.
- 0x2B69 llama a0/b.R(0,peerId,-1,-1): outer -86 (0xAA), byte subcmd 0 + int32 peerId (la invitación Trade ya está documentada).
- 0x2B6B son acciones dinámicas recibidas por -30/0x3F; al seleccionarlas envían -30/0x40 + int32 peerId + short actionId.
- 0x7D3 llama a0/b.g0(0,3,peerId): outer -59 (0xC5), byte 0 + byte 3 + int32 peerId.
- 0x7D4 llama a0/b.g0(0,4,peerId): outer -59, byte 0 + byte 0xD0 + int32 peerId.
- 0x2EE4 es una opción local de t0() que puede redirigir A→x(true) y volver a solicitar -79/-30 si pasan las guardas.
- 0x1AF37 llama a a0/b.l(0,peerId,-1,-1): outer -57 (0xC7), byte 0 + int32 peerId. El submenú local con IDs 0x1AF2D/0x1AF2E/0x1AF2F lo crea el callback distinto 0x2B1E.

**Lifetime:** el handler -79 usa solo c0.l0, descarta el int32 y no valida D/ID. El cierre D=13 por M() conserva l0; la selección D=10 por o1() lo pone null después del callback. El parser -30/0x3F no comprueba D ni l0, por lo que su lista puede actualizarse sin la misma guarda de target. Son límites estáticos, no afirmaciones sobre timing runtime.

**Respuestas/handlers de los otros callbacks (solo estructura de cliente):**
- Outer -80 (0xB0), usado por 0x2B68 como byte 1 + int32 peerId: inbound a0/a.n() → :pswitch_1d lee un byte de modo. El modo 0 reemplaza c0.c0 con count unsigned y registros (int peerId, cinco shorts, UTF X, boolean, UTF adicional); el modo 3 lee int peerId y actualiza el booleano de la fila coincidente; el modo 2 lee int peerId y elimina la fila coincidente. No existe rama inbound modo 1 en este handler, así que no afirmo qué respuesta exacta sigue al request 1.
- Outer -59 (0xC5), usado por 0x7D3/0x7D4 como byte0 + byte3/4 + int peerId: no se encontró branch inbound -59 en a0/a.n ni en M/a.V revisados. El const -0x59 de M/a.V es decimal -89, no -59; no atribuirlo a este sender. El request -59 queda sin handler inbound identificado.
- Callback 0x2B1E crea un submenú local con IDs 0x1AF2D, 0x1AF2E y 0x1AF2F. En Z/c.d(), el packed-switch 0x1AF2E mapea 0x1AF2E a outer -15 sin payload y 0x1AF2F a outer -16 sin payload; 0x1AF2D no tiene branch en el dispatcher Z/c.d() inspeccionado.
- Por separado, 0x1AF37 envía outer -57 (0xC7), byte 0 + int32 peerId. Inbound a0/a.n() mapea -0x39 a :sswitch_d, que lee UTF + int32 + int32 y llama b0/l.u(). u() crea un diálogo con callbacks 0x2EE2/0x2EE3; estos envían outer -57 con byte 1 o 2 y dos int32. No confundirlos con 0x2EE4, que es la opción local t0() → A() → x(true). No se asigna nombre de negocio a estos comandos.


### 2.11. Auditoría del booleano x(Z) y ruta false desde el update global

El escaneo de todas las clases Smali encontró diez referencias exactas a Lb0/l;->x(Z)V:

| Call-site | Argumento |
|---|---|
| b0/l.h():33527 | true |
| b0/l.h():35041 | false |
| b0/l.h():35370 | true |
| b0/l.h():35586 | true |
| b0/l.h():35824 | true |
| b0/l.h():36206 | true |
| b0/l.w():47899 | true |
| b0/l.y():53907 | true |
| b0/l.A():18887 | true |
| Z/c.d():2888 | true |

En b0/l.h(), el registro v6 se inicializa a 0 y no vuelve a escribirse antes del call-site 35041. Bajo la rama b0/e.w==1 y cuando el flag booleano de la posición seleccionada está activo, el método limpia ese flag con v6=0 y llama x(v6). Por tanto es una invocación false real.

No es código muerto: f0/a.smali:12563–12567 llama virtualmente Lh0/k;->h()V sobre el controlador global. b0/l extiende h0/k y su constructor registra la instancia como controlador activo; cuando esa instancia es b0/l, la llamada virtual despacha a b0/l.h(). La llamada del update global está condicionada a que b0/y.a sea false y m/b.I sea null.

#### Qué hace x(false)

El parámetro p1 solo se consulta en dos bloques iniciales de x():
1. consulta b0/e.O(); si devuelve una entrada Z/X compatible y las guardas de E0 permiten la acción, ejecuta el callback Z/X.G.j (Z/c.d) y sale;
2. si no, consulta b0/e.P() con la misma lógica; si encuentra una entrada compatible, ejecuta su callback y sale.

O() y P() recorren b0/J.y. Ambos comparan la posición del jugador con el rectángulo de la entrada (a..c, b..d), requieren la bandera e; O() exige además f=true y P() exige f=false. También verifican el estado de la entrada Z/G asociada. Si ninguno de los callbacks se ejecuta, x(false) continúa por el cuerpo común y todavía puede alcanzar la ruta D=10 según sus otras guardas.

No etiqueto estos registros como “botones” ni asigno un significado de negocio a cada Z/X: la evidencia demuestra disparadores rectangulares con callbacks, no su propósito final. La rama false no es un simple cleanup.

#### Límites

- El valor false se observa en un solo call-site directo, desde h().
- La semántica exacta del flag que activa h():35041 y de cada Z/X permanece abierta.
- El flujo false puede retornar temprano por O/P o continuar a la lógica compartida; no se afirma que cada tick abra D=10.


### 2.12. Follow-up D=11 desde outer -80 y callbacks listener-bound

El callback 0x2B68 del menú D=10 llama a a0/b.C(1,peerId): outer -80 (0xB0), byte 1 + int32 peerId. El inbound outer -80 se despacha en a0/a.n() a :pswitch_1d. El parser lee un byte de modo y soporta:
- modo 0: limpia/reemplaza c0.c0, lee count unsigned y crea registros b0/p con int peerId, cinco shorts, UTF, boolean y UTF adicional; después llama c0.a1() y c0.n1().
- modo 3: lee int peerId y actualiza el booleano de la fila coincidente.
- modo 2: lee int peerId y elimina la fila coincidente.
No hay branch inbound modo 1 en ese handler; no asignar el resultado exacto del request /1 sin evidencia adicional.

c0.a1() abre D=11. En b0/y.o1(), D=11 → :pswitch_9; con selección válida en c0.c0 crea un popup de tres Z/c con listener p0=b0/y, IDs 0x1F41, 0x1F42 y 0x1F44, y el objeto b0/p seleccionado.

Como el listener existe, Z/c.d() deriva a b0/y.e(id,obj), no al switch interno:
- 0x1F41 → a0/b.C(1,peerId): outer -80/1.
- 0x1F42 → a0/b.C(2,peerId): outer -80/2; coincide con la rama inbound modo 2 que elimina por peerId.
- 0x1F44 → crea LY/a outer 0x12, escribe int32 peerId y lo añade a la cola mediante g0/b.j(); j() solo agrega el mensaje a la Vector, no añade más campos.

El mismo ID 0x1F42 tiene otro destino si el Z/c fue creado sin listener: b0/l.s0() crea esa variante y Z/c.d():sswitch_8 llama x(true), pudiendo reentrar en D=10/-79/-30. Por tanto el ID aislado no basta para deducir acción; hay que inspeccionar el campo listener de cada instancia.

El renderer D=11 T()→U() lee e.s0[] (objetos b0/d), mientras el input o1() consulta c0.c0 (objetos b0/p). No afirmo que sean la misma colección; la separación entre fuente visual y colección de selección queda como límite estático.


### 2.12. Separación de 1AF37, 2B1E y el diálogo de muerte/respawn

No mezclar estos dos caminos:

- 1AF37 es una fila condicional del menú contextual t0(), etiquetada Z/Y.F0[4] = “Undang clan”. Su callback envía outer -57/subcmd 0 + peerId. El inbound -57 lee texto UTF + dos int32 server-provided y llama b0/l.u(a,b,text). El diálogo crea callbacks 2EE2 (Sí) y 2EE3 (No): el primero envía -57/subcmd 1 + a,b; el segundo -57/subcmd 2 + a,b. Ambos int32 vienen del servidor; 2EE3 no fuerza a=1.
- 2B1E no es un submenú de acciones sobre el jugador. Los creadores inspeccionados solo lo añaden cuando b0/e.y3 está activo. Z/c.d() construye tres filas 1AF2D/E/F usando Q0; Q0 contiene los textos de muerte/respawn (“Darah habis”, “Kembali ke rumah”, “Revive sekarang (1 gem)”). El dispatcher tiene branches para 1AF2E→outer -15 y 1AF2F→outer -16; no hay branch para 1AF2D. Mantener este popup separado de D=10 y de la invitación de clan.

### 2.13. Payload exacto de 7D3/7D4

La fila 7D3 usa F0[0] = “Tantangan” y envía outer -59 con bytes [0, 3] + peerId. La fila 7D4 usa F0[3] = “Tambah teman”; su segundo byte no es 4: el dispatcher pasa v6=0x7D0 al helper g0(BBI), cuyo writeByte trunca a 0xD0. El payload es [0, 0xD0] + peerId. No confundir la etiqueta F0[1] (“Praktek”) con el callback 7D4.


---

## 3. Paquetes de red observados en el flujo

| Operación local | Helper de red | Opcode | Payload observado |
|---|---|---:|---|
| movimiento | `La0/b.i()` | -7 | posición/estado de movimiento |
| interacción objeto mapa | `La0/b.c0(id)` | 0x21 (33) | short: ID de plantilla |
| recogida objeto | `La0/b.f0(id)` | -0x14 (-20) | short: ID de objeto |
| interacción jugador | `La0/b.N(id)` | -0x4F (-79) | int |
| interacción jugador variante | `La0/b.b0(id)` | -0x1E (-30) | byte 0x3F + int |
| selección de skill | `La0/b.r0(id)` | 0x22 (34) | short: ID de skill |
| uso de skill | paquete de `y()` | -0x2D (-45) | byte 20, byte skill, short X/Y, byte dirección, short objetivo X/Y |

Los nombres de negocio de los paquetes de jugador y de cada ID de objeto quedan pendientes de sus handlers entrantes; no se infieren solo por el nombre del botón.

---

## 4. Relación con el update global

- `b0/l.g()` decide cuándo activar autoacción y puede llamar a `w(target)`.
- `w(target)` marca el objetivo, crea el efecto de selección y llama a `x(true)`.
- `x(true)` también es invocado desde rutas de skill/estado que necesitan forzar el despacho.
- La rama mob activa `a3`, que vuelve a ser consumida por el update global.
- `b0/e.O0()` procesa la animación/movimiento y la secuencia de habilidad después de que este controlador elija la acción.

El flujo completo es, por tanto, selección `w` → validación `T/q` → despacho `x` → aproximación/interacción/skill `t/y/s0/t0` → update de entidad `b0/e.O0()`.

---

## 5. Límites y pendientes

1. El ciclo -79/-30 D=10 y su menú dinámico 0x3F/0x40 están documentados en §2.10; queda sin confirmar el resultado servidor de la selección 0x40 y el opcode de cualquier respuesta posterior.
2. Seguir el opcode 33 para confirmar las acciones remotas de cada plantilla `Z/A`.
3. Seguir el opcode -20 y la respuesta para confirmar el resultado de recoger cada ID `Z/q`.
4. Los formatos outbound/inbound del cliente para 0x2B68, 0x2B69, 0x1AF37/-57 y el submenú 0x2B1E están mapeados en §2.10; 0x7D3/0x7D4 (-59) no tiene handler inbound identificado. Quedan pendientes los significados de negocio y la correlación/resultado del servidor (no hay rama inbound -80/1 ni correlación peer en -59).
5. Callers de x(Z) contrastados en el Smali original: diez invocaciones directas, nueve con true y una con false en b0/l.h():35041. La llamada false se ejecuta desde el update global f0/a mediante Lh0/k.h(); ver §2.11.
6. La ruta de skill se conecta con `b0/e.G0()`, `v0()`, `e1()` y `u0()`, ya documentados en Sección 07A; falta integrar los productores de cada skill y sus tablas de datos.
7. El render/input de D=10 y la dispatch path de Z/c están cubiertos en §2.10; quedan fuera otros menús genéricos que reutilizan el framework LZ/c.

Este bloque documenta el controlador de acción/objetivo y sus helpers directos. La Sección 07 sigue abierta: faltan helpers de cámara/input, la ruta `b0/l.x` aún debe contrastarse con todos sus callers, el draw global y la integración final del update `b0/l.g()`.
