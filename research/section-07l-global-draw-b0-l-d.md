# Sección 07L — Dibujo global del mundo: b0/l.d(La0/b;)V

## Identidad y estado

**Función raíz:** `Lb0/l;->d(La0/b;)V`  
**Archivo:** `decoded-original/smali/b0/l.smali`  
**Rango exacto:** líneas 24726–28417 (3.692 líneas).  
**Parámetros:** canvas interno `La0/b`; retorno void.

Este documento reconstruye el flujo y el orden de capas de la función. Se inspeccionaron sus helpers directos de `b0/l` y los renderers de efectos ambientales/configurables. Los renderers de entidades `b0/e.c0()` y sus subcapas están cubiertos por 07L-A/07L-C/07L-D; la integración con el ciclo externo de render y los contratos mínimos de framework se completaron en `section-07l-integration-render-loop-and-state-callers.md`.

---

## 1. Guardas y rama de transición/fade

1. Reinicia el contador estático `b0/l.R2=0`.
2. Si `b0/l.l3 == false`, retorna inmediatamente: no se dibuja el mundo.
3. Evalúa la rama de transición cuando:
   - `b0/l.R == true`, o
   - `b0/l.S == true` y no hay diálogo `m/b.H`.
4. En esa rama incrementa `Q` y dibuja una pantalla blanca según el ritmo:
   - antes de 30, solo cuando `Lf0/a.M % 4 == 0`;
   - de 30 a 50, cuando `Lf0/a.M % 3 == 0`;
   - después de 50, la rama termina sin volver a pintar en cada frame.
5. Cuando `Q > 50` y `S` estaba activo:
   - limpia `S` y `Q`;
   - si `a0` está activo, llama a `n(d0,e0)` para iniciar un efecto;
   - si no, limpia `T`, busca en `m/c.a` un efecto ID 17 y lo retira; si `U` está activo también busca y retira ID 25;
   - ejecuta `j0(canvas)`, restablece el offset de cámara y dibuja una capa reducida del jugador/efectos mediante `b0/e.c0`, `C0` y `m0`;
   - retorna.
6. Si la transición no está activa, sigue la ruta normal.

**Efectos de transición:**
- `n(x,y)` (44955–45030) llama a `C()`, crea `m/e` con ID 25 si `U` está activo o ID 17 en caso contrario, en `(x,y-77)`, y registra la secuencia en `m/c.a`.
- `j(x,y)` (38293–38378) inicia una transición visual: si `V` no estaba activa, incrementa un contador de audio/efecto `LD/a.d(25,0.5f)`, activa `V`, reinicia `W/Z` y guarda la posición objetivo relativa a cámara en `X/Y`.

---

## 2. Preparación de canvas, cámara y fondo

En la ruta normal:

1. Llama a `Lf0/a.s(canvas)` para preparar el canvas del frame.
2. Si `LM/a.m == 5`:
   - si `o4` existe, dibuja el fondo centrado;
   - si no existe, elige `/bg/bg_ios_1.png` o `/bg/bg_ios_2.png` según paridad de `b0/J.t`, carga el recurso y lo guarda en `o4`.
3. Si `T` o `D0` están activos y el mapa no es tipo 3, llama a `f0(canvas)` para el overlay semitransparente.
4. Si `m3 > 0`, aplica un desplazamiento de cámara por frame usando `n3[]` y `o3[]`, y decrementa `m3`; si no, aplica el offset normal `-h1/-i1`.
5. Si `V` está activo, desplaza horizontalmente el canvas 3 px en uno u otro sentido según `Lf0/a.M % 3`.
6. Comienza el render de elementos ambientales, entidades, mapa y efectos.

### C0(canvas) — reset de transformación y clipping

`C0(La0/b;)` (2234–2290):
- lee traslación actual `P()/Q()` y la invierte con `D0(-P,-Q)`;
- establece clipping desde `(0,-200)` hasta `(screenWidth,screenHeight+200)`.
Se invoca entre capas para evitar que el clip/transform de una capa contamine la siguiente.

### f0(canvas) — flash semitransparente

`f0(La0/b;)` (9868–9961):
- retorna si `Lf0/a.r()` indica modo gráfico reducido;
- establece color y alpha 90 en el `Paint` de `LZ/M`;
- dibuja un rectángulo de pantalla completa.
No crea una entidad ni modifica estado de red.

---

## 3. Orden de dibujo del mundo

El orden importa: los elementos se dibujan en capas distintas para controlar qué queda delante/detrás.

### 3.1 Efectos ambientales iniciales

- `m/a.e(canvas)`: si `LM/a.m != 1`, no está activo `Lf0/a.q`, `S>0` y la textura `T` existe, dibuja los puntos de `Lf0/a.E0[]/F0[]`.
- Recorre `m/a.z` y dibuja las instancias de tipo `q=8` mediante `m/a.d(canvas)`; para `q=13` llama `m/a.e(canvas)` cuando el flag global `R` está activo.
- Recorre `m/c.a` y dibuja efectos `m/e` cuyo campo de capa `o==1`.

### 3.2 Tiles, capas de mapa y entidades en primer plano

- Llama a `b0/J.n(canvas)` y `b0/J.k(canvas)` para las capas del mapa.
- Recorre jugadores remotos `D1`; si el jugador tiene `M2` y el mapa usa `q==0x80`, llama a `b0/e.j0(canvas,p,q,0)`.
- Dibuja la instancia principal de jugador en condiciones equivalentes.
- Llama a `e0(canvas,2)` para dibujar los elementos `h0/a` de tipo 2.
- Si el jugador tiene un control `c0` y `Lf0/a.u` está activo, dibuja el sprite de control `i2/h2` en la posición del control más los offsets `h1/i1`.
- Dibuja `m/a.d(canvas)` y el singleton `Z/f.a`.
- Recorre `m/d.f` y llama a `a(canvas)` virtualmente en cada elemento.
- Recorre `Z/V.u`; para los elementos con `i>2` y `s==true`, dibuja el sprite `Z/V.w`.
- Recorre `H1` (objetos `Z/z`): primero llama a `b0/e.n0(canvas)` cuando su timer `L>0`, luego a `Z/z.c0(canvas)`.

### 3.3 Jugadores y mobs

- Restaura el offset `R0`.
- Recorre `D1` y dibuja el overlay `b0/e.n0(canvas)` para entidades que pasan la guarda `Lb0/y.R()` y el flag `S0`.
- Dibuja el jugador principal con `b0/e.n0(canvas)`.
- Recorre `m/c.a` y dibuja efectos `m/e` con `o==2`.
- Recorre `G1` y llama a `b0/u.v(canvas)` para dibujar mobs.
- Recorre `Z/V.u` y llama a `Z/V.a(canvas)`.
- Recorre otra vez `D1`; si la entidad no está excluida por el modo `Lb0/y.R()`, llama a `b0/e.c0(canvas)`.
- Dibuja `b0/e.c0(canvas)` para el jugador principal.
- Cuando el jugador tiene `B2` y un array de skills `H0()` válido, dibuja `b0/e.f0(canvas)` y `b0/e.l0(canvas)`; aplica la misma condición a jugadores remotos.
- Recorre `E1` y llama a `Z/m.h(canvas)`.

### 3.4 Efectos y objetos en capas posteriores

- Restaura offset vertical `R0`.
- Llama a `n0(canvas)` para dibujar efectos temporales globales.
- Recorre `m/d.b`, dibujando todos salvo `m/b` (diálogo/texto de mundo) en esta capa.
- Si `Lf0/a.r()` indica gráficos completos, recorre `m/d.e`.
- Recorre `m/d.d`.
- Llama a `e0(canvas,0)`.
- Recorre `H1` y llama a `Z/z.l1(canvas)`.
- Dibuja efectos `m/e` con `o==0`.
- Para cada objeto `Z/z` con componente `n:LZ/j`, llama a `Z/j.c(canvas,p,q-b0,e0,x)`.
- Para cada jugador remoto con `n:LZ/j`, llama al mismo método; luego dibuja el `LZ/j` del jugador principal.
- Dibuja `Z/f.c`, `Z/f.b` y `m/a.h(canvas)`.
- Recorre `b0/J.A` y dibuja cada `h0/a` cuyo `c!=-1` y `h>0`.
- Llama a `Z/G.a(canvas)`.
- Si el mapa y el estado especial cumplen la condición, dibuja el recurso de overlay `L2/I2` y puede crear efectos `m/e` IDs 0x13/0x12 a intervalos de 10/15 frames; al contador 100 llama a `j(screenCenter,300)`, y al 110 reinicia `R0/Q0`.
- Llama a `m/a.g(canvas)` para la capa de agua/superficie.
- Si corresponde y no hay modo de calidad reducida, dibuja la textura repetida `J` dentro del viewport.
- Llama a `LM/a.J(canvas)`, `d0(canvas)`, `j0(canvas)`, `C0(canvas)`, `r0(canvas)` y `o0(canvas)` en el orden observado.

---

## 4. HUD y overlays de la función raíz

### 4.1 j0(canvas) — HUD versus/duelo

`j0(La0/b;)` (38380–40122):
- retorna si `b0/e.c5` está activo;
- si el mapa es `q==0x82` y encuentra dos participantes `E()/F()`, dibuja sus paneles opuestos con `h0(canvas,player)` e `i0(canvas,player)`, y los sprites de personaje mediante `b0/e.j0`;
- si no, pero `V()` y el jugador tiene rival `I0`, dibuja el panel para el jugador local y su rival;
- en otra ruta, si `i4` coincide con el mapa actual, su estado `a==0` y la pantalla es estrecha, dibuja el panel `i_vs`, las barras `i_hp/i_charlife` y los textos de nombre/valores;
- restaura la traslación del canvas;
- si `V()` y `A0>0`, decrementa el contador una vez por segundo y dibuja el número restante;
- si `m0` (flag distinto del método `m0()`) está activo, dibuja el icono `Z/m.w`, decrementa `n0` y al llegar a cero limpia el flag.

Helpers:
- `E()` (2440–2500) devuelve el primer jugador de `D1` con `B0!=0`.
- `F()` (2588–2660) devuelve el siguiente jugador con `B0!=0`, distinto de `E()`.
- `h0(canvas,entity)` (36628–37429) dibuja barras de vida/energía y estado del participante; calcula proporciones con máximos `M/N`, usa valores interpolados para el jugador local y datos `Q3/P3` para el remoto, y representa un estado especial `K1/I1/J1`.
- `i0(canvas,entity)` (37517–38291) dibuja el marco de barras, recorta el sprite de `G2`, y representa vida/energía actual del participante con las proporciones `L/M` y `K/N`.

### 4.2 m0(canvas) — overlay de mob-captcha y controles

`m0(La0/b;)` (40124–44953) tiene dos grupos:
- Si `b0/l.v` contiene una entidad, calcula su posición respecto del jugador/cámara, actualiza el estado de animación `Z/w`, dibuja el recurso literal `/mainImage/myTexture2dmobCapcha.png` y el texto `r0`. Si `Z/w.h` se activa, crea un efecto `m/e` ID 0x12 en la posición del marcador, limpia `Z/w.h` y borra la entidad de `b0/l.v`.
- Dibuja el panel de controles/entrada asociado al modo especial: usa recursos `w2/x2`, `h3/i3`, `m2/n2`, `o2/p2`, `s2/t2`, `k2/l2`, arrays `A3/B3`, y el objeto de configuración `S2`. Incluye teclas/labels literales `*`, `7`, `8`, `9`, `1`, `3`, el estado de la entrada `h0/b` y texto auxiliar `h0/h`. El modo `Lf0/a.u/v`, la presencia de paneles y los flags del jugador deciden qué subpanel se dibuja.

El nombre del recurso contiene “mobCapcha”; se documenta como etiqueta literal del asset. No se asigna significado de seguridad/anti-bot sin estudiar los productores y handlers que activan `b0/l.v`.

### 4.3 d0(canvas) — indicador direccional de objetivo

`d0(La0/b;)` (8872–9678):
- retorna si existe diálogo `m/b.H` o si `N()` devuelve el sentinel que bloquea el indicador;
- recorre `H1` buscando el objeto cuyo `k5.a` coincide con el byte devuelto por `N()`;
- si no hay objeto objetivo válido, no dibuja;
- compara posición del objetivo y jugador principal con los límites de viewport `h1/i1/X0/Y0`;
- calcula el lado del borde (izquierda/derecha/arriba/abajo) mediante las diferencias absolutas X/Y;
- dibuja el sprite `q3` con recorte `La0/b.u` en la posición de borde elegida.
Toda la función está dentro de `try/catch Exception`: una referencia de mapa incompleta no interrumpe el draw global.

### 4.4 e0(canvas,type) — overlays h0/a y mapa especial

`e0(La0/b;,I)` (9680–9866):
- recorre `b0/J.A`;
- dibuja cada `h0/a` cuyo `c!=-1` y cuyo tipo `h` coincide con el parámetro;
- para el mapa `q==0x30` y `type==3`, dibuja además una tira de sprites `Lf0/a.j0[0]` en la zona inferior, usando `m0[0]` y `n0[0]` como paso/offset.

### 4.5 l0(x,y,canvas) y q0(canvas,x)

- `l0(I,I,La0/b;)` (10566–12503) requiere `i4:LZ/k`, `U0==false`, `g3==1`, gráficos completos, y que `i4.l` coincida con `b0/J.q` y `i4.a==0`. Calcula un panel centrado a partir de `i4`, `j4/k4` (spritesheets), `m4/n4` (`i_charlife/i_khung`) y el estado `p4/q4/s4`. Dibuja segmentos de barra con `Lg0/a`, recortes `La0/b.t/u` y textos de `i4.j/k` y valores numéricos. Se trata de un panel/gauge condicionado por mapa y objeto `LZ/k`; no se asigna nombre de evento.
- `q0(La0/b;,I)` (13075–14744) dibuja otro panel de gauge/lista: limita la coordenada horizontal, compone marco con `n4/m4`, `j4/k4` y `U2`; calcula relleno desde `q4/s4`; cuando hay entradas en `v4`, recorre hasta `w4`, divide cada String por `|` y dibuja sus dos campos con estilos distintos para primera, intermedias y última fila. Al final llama a `Lf0/a.x(canvas)` para restaurar el estado de dibujo.

### 4.6 n0(canvas), o0(canvas), r0(canvas), p0(canvas), g0(canvas)

- `n0(canvas)` (12766–12950): recorre los slots `P3`; dibuja el sprite `S3[Q3]` en `N3/O3`, en modo recortado o completo según `R3`.
- `o0(canvas)` (12952–13073): no dibuja si `U()`, `b0/J.d()` o `V()` lo bloquean; si el layout `h0/k.g` coincide con el modo 20, dibuja `i2`, en otro caso `h2`, en `s3/t3`.
- `r0(canvas)` (14897–15039): dibuja una línea de 2 px en la parte inferior; el ancho de relleno es `player.Q * screenWidth / 10000`, más marcas divisorias cada décima. No se modifica `Q`.
- `p0(canvas)` (45861–46025): si `L0!=0`, compone un String a partir de `F0[]`, lo dibuja con `Z/G.b` y añade textos localizados `Z/Y.l` y una cadena derivada de `L0`.
- `g0(canvas)` (32854–33014): si `d4` contiene Strings y `e4` está activo, dibuja una franja inferior de 15 px, presenta el primer String de `d4` en `M0` y restaura el canvas. La lógica de creación/cola de mensajes se documenta en el sistema de mensajería; aquí solo se describe el renderer.

---

## 5. Renderers delegados

### 5.1 Efectos ambientales m/a

La función raíz llama a `m/a.d/e/g/h` en cuatro momentos distintos:

- `m/a.d(canvas)` (2380–2887): recorre `m/a.z`; para los tipos 1,2,5,6,7,11,15 dibuja cada elemento de arrays `a/b` usando sprites ambientales y offsets de cámara; el tipo 15 puede obtener su textura desde `h0/h.c[0x2b70]`. Respeta viewport y modo de gráficos.
- `m/a.e(canvas)` (2889–2995): dibuja los puntos de `Lf0/a.E0/F0` con textura `m/a.T`, excepto cuando `LM/a.m==1`, `Lf0/a.q` o `S==0`.
- `m/a.g(canvas)` (3276–3390): dibuja la textura `m/a.U` repetida horizontalmente desde `W`, cada `Y` px, con posición vertical `X`, si `Q` está activo.
- `m/a.h(canvas)` (3392–3796): recorre `m/a.z` y dibuja instancias por tipo; maneja tipos 0,1,2,5,6,7,13,14,15, con clipping/offset de cámara y rutas especiales de niebla/agua. Cada instancia se aísla con captura de excepción.

El update de estas instancias está documentado en 07E; este documento cubre la composición de sus imágenes.

### 5.2 Secuencias configurables m/e y renderer m/f

- `m/e.d(canvas)` (1228–1334) obtiene la configuración `m/f` por ID, valida sus arrays y llama a `m/f.a(frame,x,y,mode,offset,canvas)`; captura y registra excepciones por efecto.
- `m/f.a(...)` (60–704) recorre las entradas `LH/b` del frame actual, obtiene el ID de sprite y busca su rectángulo en `m/k[]`; dibuja la porción del atlas `m/f.a` con offsets X/Y de los arrays short. Los modos `-1`, 0, 3 y 4 usan variantes de recorte/offset; errores de índice o frame se imprimen con el ID/configuración, sin propagar el error al draw global.
- Las instancias se dibujan en tres pasadas de `m/c.a`, filtradas por `o==1`, `o==2` y `o==0`. El orden define la profundidad visual.

### 5.3 Otras capas externas

- `m/d.a(canvas)`: dispatch virtual a los renderers `m/g`, `m/o`, `m/n`, `m/b`; sus clases y capas están descritas en 07G–07I. La clase `m/b` se excluye expresamente de la primera pasada de `m/d.b` y se dibuja en su capa posterior.
- `Z/f.d(canvas)`: dibuja los efectos `Z/h` de las cuatro colecciones; cada singleton representa una categoría de efecto.
- `b0/u.v(canvas)`: renderer de mob; el update base/overrides está en 07B–07C.
- `Z/V.a(canvas)`, `Z/z.c0/l1(canvas)`, `Z/m.h(canvas)`, `Z/G.a(canvas)`: renderers de objetos/activadores de mapa ya referenciados en 07D.
- `b0/e.c0(La0/b;)` y sus helpers directos `g0/e0/f0/l0/k0/o0`: reconstruidos de extremo a extremo en **07L-A** (`section-07l-a-entity-renderer-b0-e-c0.md`). Esa unidad ya está COMPLETADA; no debe quedar listada como pendiente. La cobertura de `b0/e.n0()` está en 07L-C; `b0/e.j0()` en 07L-D. Los contratos de capas restantes deben consultarse en sus subdocumentos correspondientes, sin duplicar sus análisis.

---

## 6. Orden final de overlays

Después de las capas de mundo y objetos, la función:
1. restaura la transformación del canvas;
2. dibuja `m/a.h`, `h0/a` y `Z/G.a`;
3. puede dibujar panel especial de mapa y crear efectos temporizados;
4. dibuja `m/a.g` y la textura de fondo repetida si aplica;
5. llama a `LM/a.J`;
6. dibuja indicador direccional `d0`;
7. dibuja HUD de duelo/versus `j0`;
8. dibuja línea de progreso `r0`;
9. dibuja control contextual `o0`;
10. dibuja panel de estado de `l0` si la condición exterior lo activa;
11. dibuja panel/lista `q0` solo en la rama especial de mapa y ventana temporal.

La función termina después de esas capas; no realiza envíos de paquetes de juego.

---

## 7. Hechos y límites

### Hechos
- `d()` no dibuja si `l3` está apagado.
- Tiene una ruta separada de fade/transición gobernada por `R/S/Q`.
- El mundo se dibuja con tres pasadas de `m/e` y con capas diferenciadas de `m/d`.
- La función alterna entre render de mapa, entidades, efectos, UI, paneles de estado y overlays.
- `m/a` y `m/e` tienen renderers específicos, independientes de sus métodos de update.
- `d0` dibuja un indicador en el borde para un objetivo fuera de la zona visible; `r0` dibuja una barra inferior proporcional a `b0/e.Q`.

### Pendiente para cerrar 07L
1. ~~Reconstruir `b0/e.c0(La0/b;)` completo y sus helpers directos de render.~~ **COMPLETADO en 07L-A**.
2. ~~Reconstruir `b0/e.n0/f0/l0/k0/j0` en la medida en que se usan desde el render global.~~ **COMPLETADO por subunidades 07L-A, 07L-C y 07L-D**, con referencias cruzadas a las demás capas.
3. ~~Revisar el contrato mínimo de `h0/k.d(canvas)` y los call sites de `Lf0/a.s/x(canvas)`.~~ **COMPLETADO** en `section-07l-integration-render-loop-and-state-callers.md`.
4. ~~Verificar el caller externo de `b0/l.d()` y su relación con el update `b0/l.g()`.~~ **COMPLETADO** en `section-07l-integration-render-loop-and-state-callers.md`; se documentaron las guardas y los cuatro wrappers de estado observados.

**Estado: COMPLETADO.** Las subunidades específicas 07L-A…07L-N y la integración externa 07L-INTEGRATION están documentadas. La cobertura genérica de framework queda fuera de 07L y no se reabrió Sección 02. No se ha modificado el APK ni ejecutado el juego.
