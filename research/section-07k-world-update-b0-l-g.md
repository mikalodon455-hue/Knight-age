# Sección 07K — Ciclo de actualización del mundo: b0/l.g()V

## Alcance, identidad y evidencia

**Función raíz:** `Lb0/l;->g()V`  
**Archivo:** `decoded-original/smali/b0/l.smali`  
**Rango exacto:** líneas 28718–32852 (4.135 líneas de archivo).  
**Tipo:** método de instancia, sin parámetros, retorno void.

Se estudió el cuerpo completo de `g()`, todas sus ramas, los bucles de sus colecciones y los helpers propios de `b0/l` que invoca. También se inspeccionaron los métodos de actualización delegados que todavía no tenían documentación propia. Las rutinas de personaje, mob, diálogo/efectos y objeto de mapa ya descritas en 07A–07J se reutilizan aquí como dependencias, sin duplicar su análisis completo.

La evidencia es estática del Smali del APK original 2.5.0. No se ejecutó el cliente ni se capturó tráfico real. Los opcodes y payloads que siguen son los construidos por el cliente, no una afirmación sobre la respuesta del servidor.

---

## 1. Resumen del contrato de g()

`g()` es el ciclo de actualización lógico del mundo. En una llamada normal:

1. Ejecuta una rama condicional de autoacción/selección de objetivo cuando `a3` está activo y el contador global cumple el intervalo.
2. Avanza una secuencia temporizada de datos recibidos del servidor (`L0` y arrays `E0[]`–`I0[]`).
3. Actualiza temporizadores, controles, entidades, objetos del mapa, efectos y mensajes.
4. Reconstruye las coordenadas de la interfaz de skills y actualiza sus animaciones.
5. Actualiza cámara/scroll y temporizadores asociados.
6. Limpia listas y cachés expiradas.
7. Actualiza cuatro colecciones globales `Z/f`.

**Importante:** la rama de autoacción no sustituye al ciclo normal. Sus salidas internas saltan al punto `:goto_10`, que continúa con el resto de `g()`. El ciclo de mundo se ejecuta aunque la autoacción esté desactivada o bloqueada.

---

## 2. Primera fase: guardas y autoacción

### 2.1 Ajuste de estado por mapa

Al comienzo:
- Si `Lf0/a.M % 100 == 0` y `b0/J.q == 0x89`, establece `b0/l.m3 = 30`.
- Lee `a3`, el vector de mobs `G1` y las constantes de intervalo.
- Solo entra en la fase de autoacción si `a3 == true` y `Lf0/a.M % 20 == 0`.
- Si `h0 > 0`, decrementa `h0` una unidad.

### 2.2 Guardas que bloquean la autoacción

Sale de esta fase y continúa con el ciclo general si se cumple cualquiera:
- `b3 == false`;
- `c3 == true`;
- estado del jugador principal `w == 14` o `w == 5`;
- flags del jugador `Y0` o `H2` activos;
- `b0/e.X() == true`.

Si pasa las guardas, recorre `G1` y comprueba si existe al menos un mob cuyo campo `n` sea distinto de 0 y 1. Si no encuentra ninguno, no ejecuta la selección automática.

### 2.3 Comprobación de inventario y solicitud de datos

Recorre `b0/e.t0[]`:
- busca una entrada no nula cuyo `Z/l.b.q.b == 6`;
- si la encuentra, evita enviar la solicitud periódica;
- si no la encuentra y `Lf0/a.M % 150 == 0`, construye y envía un paquete con opcode firmado `-0x72` (-114), sin campos adicionales en el payload.

No se puede fijar el significado de negocio del tipo 6 solo con esta función; aquí únicamente se comprueba ese byte de tipo.

### 2.4 Umbral de vida/energía y helper z()

Lee:
- vida actual `b0/e.L` y máximo `b0/e.M`;
- energía actual `b0/e.K` y máximo `b0/e.N`.

Calcula el 20% de cada máximo. Si vida está por encima del 20% y energía también, no invoca `z()`. Si cualquiera de los dos valores está en o por debajo de su umbral, llama a `z()`.

#### Subfunción completa: b0/l.z()V — líneas 53921–54217

`z()`:
1. Retorna si `b0/e.O3` o `b0/e.L3` están activos, si `b0/e.z3 > 0), o si no han pasado 10.000 ms desde `b0/l.O`.
2. Recorre `b0/e.t0[]` buscando una entrada no nula de tipo 6.
3. Si la encuentra:
   - llama a `La0/b.K0(0,1,-1,itemId)`;
   - crea dos efectos ligados al jugador principal: `m/o.d(0x0B, player, 5)` y `m/o.d(0x68, player, 4)`;
   - actualiza `b0/l.O`;
   - incrementa el contador de la transición `D/a.d(12,0.5f)`.
4. Si no encuentra entrada válida, muestra el texto localizado `LZ/Y.N0` mediante `b0/l.E2.a(0,text)`.

El helper `La0/b.K0(B,B,B,S)` (archivo `a0/b.smali`, líneas 2782–2849) bloquea el envío si el jugador está en estado `w=14`; de lo contrario envía opcode `-0x2B` (-43) con tres bytes y un short. Para esta llamada concreta, el payload es byte 0, byte 1, byte -1, short ID del objeto. La función no decrementa localmente la cantidad del inventario.

### 2.5 Mantener o reemplazar el mob objetivo

Si `b0/e.E0` (mob objetivo actual) existe:
- si su flag `J` está activo, se pasa a la ruta de búsqueda/reemplazo;
- en caso contrario se comprueba su tiempo `h` y estado `n`;
- si `h <= 0`, o `n == 1`, o `n == 0`, limpia `E0`.

Cuando no hay objetivo válido, recorre `G1` en orden y elige el primer mob que cumpla:
- `n != 0` y `n != 1`;
- `h > 0`;
- `J == false`.

Al seleccionarlo:
- copia sus coordenadas `j/k` a las coordenadas de objetivo del jugador `b0/e.p/q`;
- asigna la instancia a `b0/e.E0`;
- llama a `La0/b.i()` para sincronizar movimiento.

No es una selección por distancia mínima: el bucle termina al encontrar el primer candidato que satisface las condiciones.

### 2.6 Selección automática de skill

Solo continúa si:
- `E0 != null`;
- `h0 == 0`;
- no se cumple la condición de bloqueo del panel/estado `H0()`, `l2`, `z2`, `y2`.

Elige el array:
- `W2` cuando `Lf0/a.u == true`;
- `V2` en caso contrario.

Para cada `LZ/K`:
- omite null;
- omite `K.j == true`;
- omite los tipos `N.a` 10, 11, 14, 23 y 7;
- omite si `b0/e.H0()` devuelve una colección no nula;
- omite si `K.a.N.a()` devuelve true;
- calcula el coste según `K.a.N.d`:
  - tipo 2: coste 1;
  - tipo distinto de 1 y 2: coste `K.i`;
  - tipo 1: `K.i * b0/e.N / 100`.
- exige que la energía actual `b0/e.K` cubra ese coste.

Entre las skills válidas conserva la de menor `K.e`. Si encuentra una:
1. llama a `y(skill)`;
2. vuelve a obtener `b0/e.E0`;
3. llama a `w(E0)`.

#### Subfunción completa: b0/l.y(LZ/K;)V — líneas 53251–53919

- Retorna si `b0/e.A2` está activo, si `S()` indica que el jugador está ocupado o si el catálogo `q0.c <= 1`.
- Asigna la skill a `b0/e.p0`.
- Si ya había una skill seleccionada distinta, envía `La0/b.r0(skillId)` (opcode 0x22, short ID), limpia el estado de input mediante `B0()`, asigna `k0`, reinicia `j0=-1` y `P=0`.
- Si la skill seleccionada tiene `N.a()` activo, construye opcode `-0x2D` (-45), subopcode byte 20, byte ID de skill, short X/Y del jugador, byte dirección y short X/Y del objetivo. Para las coordenadas usa el mob `E0` y, si corresponde y es válido, el jugador `I0`. Envía por `Lg0/b`, libera el mensaje y actualiza la skill seleccionada.
- Si no entra en esa ruta, consulta `b0/e.W()`; cuando es true delega en `B(skill)`.
- En la ruta restante reinicia `j0`, puede enviar el cambio de skill si cambió, respeta las guardas de jugador remoto `I0`/métodos `V()`, y llama a `x(true)` si `C()` lo requiere. Finalmente guarda `k0`.

#### Subfunción completa: b0/l.w(Lb0/n;)V — líneas 47440–47937

- No cambia el objetivo si el objetivo propuesto no es el jugador principal y ya hay otro mob en `v`.
- Llama a `q(target)`; si detecta obstrucción vertical, retorna.
- Usa `s0` como cooldown de selección; si es positivo no repite.
- Calcula la distancia horizontal entre jugador y objetivo y la clasifica en cuatro bandas: hasta 80, 81–200, 201–400 y más de 400 px.
- Comprueba si el objetivo es `E0`, `I0`, `H0` o `J0` para elegir el efecto de selección `m/o.c(0x87/0x88,...)`.
- Limpia el waypoint `N1`, reinicia estado de movimiento/ataque del jugador, llama a `target.b()`, establece `P=1`, ejecuta `x(false)`, guarda coordenadas `J/K` y actualiza flags `H/I`.

#### Helper directo: b0/l.q(Lb0/n;)Z — líneas 46027–46143

- Devuelve false si el target es null.
- Obtiene su coordenada Y con `target.g()`.
- Si está por debajo del jugador, recorre el intervalo vertical en pasos de 5 px y llama a `b0/J.p(playerX,stepY,0x2000)`.
- Si encuentra obstáculo, limpia `P` y `N1` y devuelve true; si no, false.

#### Helpers de skill utilizados por y()

- `S()` (23767–23816) devuelve true si cualquiera de `H2/G2/I2/x3`, el flag `V` del controlador o `X0` del jugador principal bloquea una acción nueva.
- `B0()` (19052–19294) desactiva el puente de input `b0/t.a`, limpia el texto del singleton `h0/b`, limpia su flag, llama a `LM/a.m()` y restablece flags/indicadores de skill.
- `B(skill)` (18896–18970) valida mediante `t()`, envía el cambio de skill con `r0(id)`, asigna `p0`, llama a `b0/e.i1()` y reinicia `P`.
- `t()` (46317–46594) valida coste de energía para la skill seleccionada; en insuficiencia muestra `LZ/Y.z1`, limpia `P` y devuelve false.

La ruta de movimiento/ataque posterior se delega en `x(false)`, ya descrita en 07J; no se vuelve a atribuir aquí un significado nuevo a sus opcodes.

---

## 3. Segunda fase: secuencia temporizada L0

Si `L0 != 0`, el método actualiza un conjunto de arrays `E0[]`, `F0[]`, `G0[]`, `H0[]`, `I0[]` y los contadores `J0/L0/f3`.

- Usa `System.currentTimeMillis()` y `e3` para aumentar `f3` cuando pasa más de un segundo.
- Si `f3 > 20`, copia todos los valores de `E0[]` a `F0[]`, decrementa `L0` y, si llega a cero, limpia `S0`, presenta `K0` mediante `E2.a(0,K0)` y reinicia `f3`.
- Si `J0` supera el último índice válido, decrementa `L0`; si termina, ejecuta la misma limpieza/aviso.
- Para el índice actual:
  - cuando `G0[index] == 15`, compara `F0` con `E0-1`/ `E0`, actualiza `I0`, marca `G0=-1` y avanza `J0` cuando llega al valor final;
  - en la ruta normal, cada 5 frames incrementa `G0[index]`;
  - para cada índice activo (`G0 != -1`) incrementa `H0`; al superar `G0 + I0`, reinicia `H0`, incrementa `F0` y reinicia el contador cuando alcanza 10.

El método `G0(String,String)` (líneas 19492–19598) crea los cinco arrays desde la primera cadena UTF recibida, convierte cada carácter a short y establece `L0=100`, `J0=0`, `K0` y `e3`. Su caller localizado está en `M/a` al procesar dos cadenas UTF. Por falta de un nombre de dominio demostrado para el contenido, aquí se denomina **secuencia temporizada recibida**, no barra de carga ni animación de skill.

---

## 4. Tercera fase: mantenimiento de efectos de interfaz y red

### 4.1 Lista temporal h0/h.c[]

Cada 1.000 frames:
- recorre `h0/h.c[]`;
- incrementa el contador `LZ/P.d`;
- cuando supera `LZ/P.c`, comprueba si el ID del efecto aparece en las tablas `b0/e.X4` para los tres conjuntos de recursos actuales (`e2/f2/g2`);
- si no aparece, elimina esa entrada de `h0/h.c[]`.

Si el número de entradas recorridas supera 200 y `Lf0/a.q` está activo, recrea `h0/h.c[]` con la capacidad `h0/h.h`. Esto es limpieza/limitación de la colección, no un envío de red.

### 4.2 Contador de paquetes de movimiento y opcode -78

- Incrementa `b0/l.x` y lo reinicia al llegar a 100.
- Si `h0/d.C` está activo, lo limpia.
- Cuando `M1 == 1`, guarda `d3 = currentTimeMillis()`.
- Cuando `M1 == 100`, calcula los segundos enteros transcurridos desde `d3`, reinicia `M1=0` y envía opcode `-0x4E` (-78) con ese entero como payload.
- `M1` aumenta en el helper de envío `La0/b.i()`; por tanto, el contador está vinculado a llamadas de ese helper, no al contador global de frames.

### 4.3 Temporizador z1 y estado de input

Si `z1 > 0`, decrementa una unidad. Cuando llega a cero pone `La0/a.d=false`.

### 4.4 M0() — interpolación de viewport/scroll

`M0()` (5209–5633):
- retorna si `U0` está activo;
- interpola `h1/i1` hacia `l1/m1` usando acumuladores fraccionales `j1/k1` y un paso fijo de 4/16 por tick;
- limita `h1` al rango `[24,n1]` y `i1` a `[0,o1]`;
- convierte las coordenadas a celdas de 24 px y actualiza `p1/q1`, `r1/s1`;
- recalcula `b0/J.H/I` a partir de las coordenadas del jugador, límites del mapa y offsets `X0/Y0`;
- llama a `LZ/J.d()` para las dos estructuras `L1/K1`.

Es el cálculo de interpolación de cámara/viewport que usa el resto del update.

---

## 5. Cuarta fase: orden de actualización de entidades y objetos

Después de `M0()`:
1. `h0/b.f()`: actualiza el modelo de entrada compartido llamando a `h0/i.j()`; el puente Android genérico de texto queda cubierto en Sección 02/PR #2.
2. Recorre `b0/l.D1` y llama a `b0/e.O0()` para cada jugador remoto.
3. Recorre `Z/V.u` y llama a `Z/V.b()`.
4. Llama a `b0/e.O0()` para el jugador principal.
5. Si el estado del jugador es `w==1` y el frame es múltiplo de 100, ejecuta `System.gc()`.
6. Si `C0` existe, llama a `Z/H.b()`.
7. Recorre `m/c.a` y llama a `m/e.e()`.
8. Recorre `G1` y llama a `b0/u.D()` para cada mob.
9. Recorre `H1` y llama a `Z/z.O0()` para cada objeto de mapa.

### 5.1 Subfunciones de actualización no duplicadas

- `b0/e.O0()`: actualización de jugador/entidad, ya documentada en 07A.
- `b0/u.D()`: actualización base de mob y sus overrides, 07B–07C.
- `Z/V.b()`: actualiza objetos móviles de mundo de la lista estática `Z/V.u`. Avanza `b` hacia `f` mediante pasos/aceleración, alterna flags `j/k/m/n`, usa `o` y `r` como temporizadores y comprueba proximidad horizontal (<50 px) y colisión `b0/J.p(x,y,2)`. En los tipos `d==1` ajusta la posición/estado del jugador principal o de la entidad remota `g`, cambia `w` a 4, actualiza los offsets de viewport `l1/m1` y puede pausar/reanudar el reproductor de audio. En el cierre limpia el estado `e` de la entidad asociada y elimina la instancia de `Z/V.u` al completar su recorrido; si `m` está activo y está cerca, crea secuencias `m/e` de ID 0x13. Rango del método: `Z/V.smali` 1239–1967.
- `Z/H.b()`: recoloca el control asociado según ancho de pantalla, decrementa `g` una vez por segundo y, al llegar a cero, limpia `b0/l.C0`. Rango: `Z/H.smali` 353–428.
- `m/e.e()`: update de secuencias de efectos configurables; ya descrito en 07F.
- `Z/z.O0()`, `Z/u.D()` y `Z/m.i()`: actualización de objetos/efectos de mapa, ya descrita en 07D. `Z/m.i()` interpola coordenadas hacia el destino, actualiza frames y elimina la instancia al alcanzar el punto final.

---

## 6. Quinta fase: interfaz, animaciones, cámara y colecciones de efectos

### 6.1 Colecciones y controles

- Si `C0` existe, actualiza su temporizador mediante `Z/H.b()`.
- `Z/f.d/b/c/a.f()`: actualiza las cuatro colecciones estáticas de efectos `Z/h` (una por singleton). El método `Z/f.f()` recorre cada lista en sentido inverso, despacha según el tipo `Z/h.f` a `r/s/t/u/v/w/x/y`, retira elementos terminados y captura excepciones por elemento.
- `Z/G.c()`: recorre la lista estática `Z/G.m`, actualiza visibilidad según viewport y modo de cámara, reduce temporizadores `i`, dispara el control `j.d()` al vencer y cambia el flag `k` de acuerdo con `q0.c/a` o el estado alternativo de mapa. Es el mantenimiento de triggers/controles asociados a esas instancias, no el parser de recursos.
- `Lf0/a.E()`: si el modo `q` no bloquea la entrada, actualiza dos pares de contadores de dirección; cada contador activo dura cinco ticks y modifica los arrays `n/o` en sentido opuesto para las dos direcciones. No envía paquetes por sí mismo.

### 6.2 Temporizadores/animaciones auxiliares de b0/l

- `P0()` (5727–5904): recorre cinco slots `K3`; si un slot supera `H3`, incrementa `M3` y al llegar a 25 lo limpia y restablece `K3=-1` y arrays asociados. En la otra rama ajusta `K3` usando `J3` y avanza los acumuladores `F3/G3/I3`.
- `Z/G.c()`: descrito arriba.
- `R0()` (6512–6639): recorre dos slots `P3`, incrementa sus tiempos, actualiza `N3/O3` usando `R3`; al llegar a seis ticks marca el slot como libre (`-1`), y mientras está activo actualiza la fase `Q3=(P3>>1)%3`.
- `F0()` (2662–3226): reconstruye `A3/B3` a partir del array de skills `W2` o `V2`, el ancho/alto lógico de pantalla y la configuración `S2/T2`. Calcula posiciones de cada slot, cambia tamaño/offsets para pantallas estrechas y para los modos alternativos de controles. No envía red.
- `f0/a.E()` y `F0()` se ejecutan después de limpiar referencias nulas al final de `W2`; `F0()` vuelve a dimensionar los arrays para la lista de skills actual.

### 6.3 Cámara y objetos temporales

- Interpola `a4/b4` hacia cero mediante un acumulador de punto fijo; usa `O0()` para procesar cooldown/efecto de selección.
- `O0()` (20157–20283) decrementa `s0`. Si `H` está activo, valida el objeto de destino `G(J,K)` contra `b0/e.H0` y el mapa especial `b0/J.q==0x33`; cuando corresponde crea el efecto `m/o.c(0x86,x,y+screenHeight/2,3)`.
- Recorre `E1` y llama a `Z/m.i()`.
- Limpia `m/d.c` en sentido inverso y elimina cada mismo objeto de `m/d.b`; después actualiza por orden `m/d.b`, `m/d.d`, `m/d.e`, `m/d.f`, `m/d.a` llamando a `m/d.b()` virtualmente.
- Llama a `m/a.k()` para actualizar efectos ambientales.
- Actualiza los temporizadores `b0/l.E2` y `F2` con `b0/q.d()`.
- Si `O1` no es null y no representa al jugador principal, llama a `O1.O0()`.
- Incrementa `p0` y lo limita a 0–3.

### 6.4 Cámara, mensajes y expiración

- Si `y0` está activo, incrementa `x0`; al llegar a 20 lo reinicia y limpia `y0`. Si no, aproxima `w0` a la coordenada horizontal `b0/e.L` con una reducción de la diferencia desplazada un bit (mínimo 1).
- La misma estructura se aplica a `v0/u0/t0` y la coordenada vertical `b0/e.K`.
- Decrementa `m` si es positivo.
- Si `b0/l.b0` está activo, ajusta `i1` respecto de `e0-100`.
- Recorre `b0/e.L4` y `b0/l.p3`, llamando a `Z/s.h()`; esos helpers comparan temporizadores y retiran las entradas vencidas de sus colecciones.
- Llama a `N0()` para avanzar el scroll del texto de diálogo.

#### N0() — líneas 19952–20061

Si `O0` está activo:
- desplaza `M0` dos unidades por tick;
- cuando rebasa el límite negativo `-N0`, restablece `M0` a la altura de pantalla y retira el primer texto de `d4`;
- si la cola aún tiene elementos, mide el siguiente String con `h0/j.e()` y guarda la altura;
- si queda vacía, limpia los flags `D0/O0`.

### 6.5 Captura de errores y limpieza final

El bloque grande de actualización está protegido por una captura de `Exception`; si una actualización falla, imprime la excepción y continúa con el mantenimiento final. Hay capturas internas específicas alrededor de algunos pasos de animación y del reporte periódico.

Cada 4.000 frames:
- recorre `m/l.a` (Dictionary);
- compara `Lf0/a.s / 1000` con la marca temporal `h0/e.b`;
- acumula claves cuya antigüedad supera 600 segundos;
- elimina esas claves después del recorrido para no modificar la enumeración mientras itera.

En todas las llamadas de `g()`, después de esa limpieza, actualiza en orden `Z/f.d`, `Z/f.b`, `Z/f.c`, `Z/f.a` mediante `f()`.

---

## 7. Orden de ejecución consolidado

1. Ajuste especial de mapa `q==0x89`.
2. Autoacción cada 20 frames si `a3` y guardas permiten.
3. Solicitud de inventario tipo 6 cada 150 frames si falta.
4. Umbral de vida/energía y uso de objeto tipo 6 con cooldown 10 s.
5. Mantener/buscar mob objetivo y sincronizar coordenadas.
6. Elegir skill disponible y ejecutar `y()` → `w()` → `x(false)`.
7. Procesar secuencia temporizada `L0`.
8. Cada 1.000 frames, limpiar `h0/h.c[]`.
9. Reportar duración asociada a `M1` cada 100 llamadas al helper `La0/b.i()` (opcode -78).
10. Actualizar input, entidades remotas, objetos móviles, jugador principal, mobs, mapa y efectos.
11. Interpolar cámara/viewport y animaciones de skills.
12. Actualizar `m/d` y `m/a`, temporizadores, mensajes y listas de objetos.
13. Cada 4.000 frames, limpiar claves de `m/l.a` con más de 600 s.
14. Actualizar las cuatro colecciones `Z/f`.

---

## 8. Hechos, deducciones y límites

### Hechos demostrados
- `g()` contiene una fase de autoacción con intervalos 20/100/150 frames.
- Busca mobs por estado y los asigna a `E0`; la primera coincidencia elegible gana.
- Usa umbrales de 20% para vida y energía y llama a `z()` si cualquiera no supera el umbral.
- `z()` envía opcode -43 con un ID short de inventario tipo 6, sujeto a guardas y cooldown.
- La selección automática de skill evalúa tipo, disponibilidad y coste de energía; después llama a `y()` y `w()`.
- El update general recorre las colecciones y llama a los métodos virtuales en el orden descrito.
- Hay un paquete -114 sin payload y un paquete -78 con segundos transcurridos como entero.
- Los bloques principales de actualización tienen manejo de excepciones y la limpieza final se ejecuta después de la captura.

### Deducciones razonables, no nombres de protocolo
- La primera fase implementa un comportamiento de autoacción/autoataque asistido: se apoya en el objetivo mob, la skill disponible y el uso de consumible tipo 6. El nombre exacto de la opción visible que activa `a3/b3/c3` debe vincularse a sus setters/controles.
- El opcode -78 parece reportar duración acumulada asociada a movimiento; el código solo demuestra el contador y payload, no su finalidad del lado servidor.
- La secuencia `L0` es un efecto/animación temporal alimentada por dos Strings recibidos; su semántica exacta depende del productor del paquete y no se asigna aquí.

### No demostrado
- No se ejecutó el juego para confirmar la frecuencia real de cada rama.
- No se conoce la respuesta del servidor a los opcodes -114, -78 o -43.
- No se puede afirmar que el objeto tipo 6 sea siempre una poción ni que todos los mapas usen la autoacción.
- No se afirma que `System.gc()` garantice liberación de memoria.

---

## 9. Documentación relacionada y pendientes restantes de Sección 07

- 07A–07C: update de jugador, mobs y overrides.
- 07D: objetos de mapa y efectos.
- 07E: `m/a.k()`, efectos ambientales.
- 07F: `m/e.e()`, secuencias de efectos.
- 07G: subclases temporales de `m/d`.
- 07H: `m/b`, diálogo/texto de mundo.
- 07I: manager polimórfico `m/d`.
- 07J: `b0/l.x(Z)`, controlador de objetivo/acción.
- 07K: este documento, ciclo `b0/l.g()`.

**Sección 07 no se declara cerrada todavía.** El update `g()` está reconstruido, pero falta completar la función de dibujo global `b0/l.d(La0/b;)` y verificar el encadenamiento de `g()` con el bucle externo que lo invoca. La siguiente unidad funcional natural será el draw global, sin entrar todavía en inventario ni repetir los sistemas ya cubiertos.
