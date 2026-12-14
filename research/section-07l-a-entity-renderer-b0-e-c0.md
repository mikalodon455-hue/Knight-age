# Sección 07L-A — Renderer compuesto de entidad: b0/e.c0(La0/b;)V

## Identidad y relación con el draw global

**Función raíz de esta unidad:** `Lb0/e;->c0(La0/b;)V`  
**Archivo:** `decoded-original/smali/b0/e.smali`  
**Rango exacto:** líneas 23328–27109 (3.782 líneas).  
**Caller:** `b0/l.d(La0/b;)`, draw global descrito en 07L.

Esta es la composición visual principal de una entidad de jugador. No es el update `b0/e.O0()` (07A). El método dibuja partes del personaje y sus capas/efectos, y puede cargar o solicitar recursos gráficos que faltan.

---

## 1. Guardas de entrada y rutas especiales

El método aplica estas salidas en orden:

1. Si `U1` está activo, retorna.
2. Si `C4` está activo, llama a `g0(canvas)` y retorna. Es una ruta alternativa de render del cuerpo.
3. Si `M2` está activo:
   - si `e0` también está activo, actualiza `b0/l.l1/m1` a partir de `p/q`, cámara `Z0/c1` y orientación `x`;
   - retorna sin dibujar el cuerpo normal.
4. Si `U()` devuelve false, retorna por viewport/flags.
5. Continúa con montura, sprite principal y overlays.

### U() — culling y guardas

`U()Z`, líneas 19450–19536:
- exige `q` dentro del intervalo vertical visible `[i1, i1+Y0+30]`;
- llama a `T()` y retorna false si esa guarda está activa;
- retorna false si `D3` o `I3` están activos;
- solo devuelve true si supera todas las comprobaciones.

No es una validación de vida ni de conexión: es una guarda de visibilidad/estado de render.

---

## 2. Montura/entidad asociada k

Si `k:Lb0/z` no es null:
- alterna el frame por `Lf0/a.M % 10`;
- si el temporizador `k.j>0`, toma los offsets `k.k/k.l` y desactiva la alternancia;
- lee el ID de sprite `k.a`, índice de frame `k.c`, altura `k.h` y estado `k.b`;
- si no existe `h0/h.b[]`, consulta `h0/h.c[]`; cuando falta el descriptor llama a `h0/h.a(id)` para cargarlo;
- si la tabla `h0/h.a[][]` contiene una definición compatible, usa su sprite atlas; si no, usa el descriptor `Z/P` y dibuja con `Z/P.b(canvas,...)`;
- calcula el origen/offset horizontal a partir del frame y dibuja la montura antes del cuerpo del personaje.

La selección de atlas distingue los estados `k.b==1` y otros estados; el método no modifica el estado de la montura, solo elige la representación que corresponde.

---

## 3. Sprite animado/estado superior

Usa `o1` para comprobar que la entidad está dentro del viewport horizontal. En esa zona:

- lee flags `f0/x1/v1/w1`, el contador `e1`, el prefijo de recurso `c2`, el umbral `M4` y los bytes de frame `j1[]`;
- para entidad local y ciertos estados de animación, carga un recurso `c2 + (e1-M4) + "_0"` y dibuja el frame `l1/2 % frameCount`;
- para las variantes de entidad remota usa `c2 + e1 + "_0"`;
- cuando no hay sprite de secuencia, usa los atlas alternativos `W4/Q4/U4/O4/S4`, `V4/N4/R4/P4/T4` según `n1`, `g1`, `h1`, `w1` y la orientación;
- la animación se dibuja a partir de `m1`, `p1/q1`, `r1`, `X1` y el byte seleccionado de `j1[]`.

Si el recurso no está disponible, la rama no fuerza un dibujo inválido: cae a la siguiente capa.

---

## 4. Efectos asociados a la entidad

### 4.1 Vector V3 de secuencias m/e

Recorre `V3:Lh0/g` y llama a `m/e.d(canvas)` según la capa:
- `o==0`: se dibuja aquí si `p==0`, o si el estado `w` es 1 o 2;
- `a>=0xC9` (201): se dibuja también en la segunda pasada local;
- `o==1`: se dibuja más adelante, después de `o0()`, si `p==0` o el estado es 1/6.

Esto permite que efectos de la misma entidad se compongan en momentos distintos del sprite. El motor de secuencias y su renderer `m/f.a()` están descritos en 07F y 07L.

### 4.2 Recursos auxiliares h4/f4

- Si `h4==-1`, usa el String `g4` como prefijo/estado y no dibuja frame adicional.
- Si existe `e4:Lg0/a` o `f4:Lg0/a`, dibuja el frame `(Lf0/a.M/4) % frameCount` en la posición del personaje con offsets `m1`, `p1`, `X1`.
- Si no existe el recurso, construye el nombre a partir del prefijo y del short `h4`, añade sufijo `_0` o `_1`, y lo solicita a `LM/a.q(String)`; el dibujo ocurre en una llamada posterior cuando la carga esté disponible.

### 4.3 Efectos de tipo i

Si `i>0`, llama a `e0(canvas,g,h,x,25,true)` en fases alternas del contador global; en otra fase usa el frame alternativo 7. Esta ruta forma parte del conjunto de efectos de estado que se dibujan alrededor del cuerpo.

### 4.4 Efectos geométricos y partículas

- `y2:LZ/b`: calcula el vector `(d-b, c-e)`, obtiene ángulo con `b0/C.b`, busca el sector en `Z/b.k[]` y dibuja el sprite correspondiente de `Z/b.j[]` en la posición `b/c` con offset `Z/b.l[]`.
- `z2:LZ/E`: solo dibuja si `z2.k` está activo. Calcula el ángulo `360-d`, usa las tablas trigonométricas `m/n`, recorre las partículas `m/p` de `z2.c` (primera mitad y segunda mitad), dibuja frames del descriptor `Z/d`, añade partículas pequeñas según el umbral aleatorio `Z/d.g` y restaura el color de canvas al terminar.
- `D2:[LZ/g;`: recorre cada registro no nulo:
  - si tiene mob `b0/u`, calcula el desplazamiento Y según la subclase concreta (`b0/d`, `b0/c`, `b0/a`) y obtiene el sprite desde `Z/g.d`/ `Z/e`;
  - si no tiene mob pero sí jugador `b0/e`, dibuja en sus coordenadas;
  - usa `h0/h.b` para dibujar el sprite y aplica el offset `b0/e` o `b0/u`.
- Si `j2>=0` y `k2` existe, dibuja el frame `Z/e` en `p/q` más los offsets del frame.

Estas rutas dibujan los efectos/objetivos de la acción activa; no calculan daño ni envían paquetes.

---

## 5. Helpers directos de b0/e

### 5.1 g0(canvas) — renderer alternativo/fallback

`g0(La0/b;)`, líneas 32331–32539:
- si `C4` está activo, dibuja con `e0(E4,F4,x,g0,false)` y retorna;
- si `R0` está activo y la entidad es local, alterna dos sprites `0x4AB/0x4AC` cada 50 frames;
- en la ruta normal llama a `e0(p,q+X1,x,g0,true)`;
- captura excepciones de render y retorna sin propagar.

### 5.2 e0(canvas,x,y,orientation,frame,mode) — compositor del cuerpo/equipo

`e0(La0/b;IIIIZ)`, líneas 27964–29259:
1. Selecciona tres atlas desde `b0/l.x1[]` con índices `e2/f2/g2` y los guarda en `Z2/a3/b3`.
2. Si `h2>=0` y el estado `w!=14`, busca la configuración de pieza adicional en `La/b.g` por clave decimal `h2`:
   - si falta, inserta un marcador para evitar solicitudes duplicadas y envía opcode `-0x3F` (-63) con `h2` como short;
   - si está cargada y tiene datos `c[]`, puede llamar a `d0(canvas,c[],x,y,orientation,true)`.
3. Configura modo/flip/offset según el parámetro `frame` y el estado `w`.
4. Si `w==14`, dibuja el overlay de estado especial y partes del cuerpo con offsets propios.
5. Para los demás estados recorre la tabla `b0/e.X4`, que mapea la secuencia/parte actual a índices de `Z/D` en los atlas `Z2/a3/b3`.
6. Dibuja las piezas con sus rectángulos `Z/D.a/b/c`, offsets y flags de orientación; según el ID de personaje usa `N(id)` para elegir la ruta de atlas/capa.
7. Invoca los helpers de subparte `h0`, `i0`, `m0` para las piezas que corresponden; maneja la variante de cuerpo según `n1`, `g1`, `f0`, `w1` y el estado de animación.
8. En rutas con excepción de índice/atlas, captura el error para no interrumpir el draw de las otras entidades.

El opcode -63 es una solicitud de configuración de pieza adicional. La respuesta/instalación del recurso pertenece al subsistema de recursos; aquí solo queda documentado el caller y el requisito.

### 5.3 f0(canvas) — animaciones de habilidad sobre la entidad

`f0(La0/b;)`, líneas 30701–31825:
- obtiene `H0()[LZ/L]` y el elemento `l2`;
- si la secuencia falta o el índice está fuera de rango, llama a `g0(canvas)` como fallback;
- según orientación `x`, dibuja hasta tres capas/atlas `v2/w2/x2` con sus frames y offsets de `LZ/L`;
- incrementa `m2/n2/o2` y, al superar la longitud del atlas, libera esa capa y reinicia sus contadores;
- al terminar actualiza `l2` y `g0` para el cuerpo base.

### 5.4 l0(canvas) — rótulo y animación superior

`l0(La0/b;)`, líneas 36522–37890:
- solo opera si `o1` cae dentro del viewport horizontal;
- para entidad local y flags `x1/v1/w1`, usa el recurso `c2 + frame + "_1"`;
- para entidad remota usa `b2[]` y los bytes de frame `j1[]` para elegir la variante;
- las variantes `i1/h1/n1/g1` seleccionan los sprites `V4/N4/R4/T4`;
- para la variante de transformación/armadura consulta `Z/x` (índice 50), obtiene su `m/f` y lo dibuja con `m/f.a()`; si falta, llama a `b0/e.E()` para cargar el recurso base `/Mob/50`;
- retorna después de la capa superior para no dibujar sobre el resto del mundo cuando no está en viewport.

### 5.5 o0(canvas) — animación de estado/impacto

`o0(La0/b;)`, líneas 38969–39628:
- solo opera cuando el flag estático `b0/e.h5` está activo;
- para estados `w==1` o `w==6`, espera el timestamp `N2`;
- si `w3` está activo, anima los frames `Lf0/a.p0[]` con contador `O2`;
- si `G>=14`, y no está activo el modo de gráficos reducidos, evalúa los timers `P2/Q2`; cuando vencen, llama a `Lf0/a.y(-1,p+8,q)`, `Lf0/a.y(1,p-8,q)` y `l(1)`;
- para `G==14/15` dibuja los arrays `o0/p0`; para `Gin[16,21]` dibuja el recurso de atlas `0x1DAF`;
- las demás rutas solo reinician/ajustan el timestamp `N2`.

### 5.6 k0(x,y,canvas) — barra de vida

`k0(I,I,La0/b;)`, líneas 35833–36279:
- calcula el porcentaje `L*100/M` y lo limita a 0–9;
- si la entidad no es local, dibuja el fondo de barra `b0/u.u0`;
- en ciertas condiciones de equipo/estado de jugadores, calcula `R2 = S2 * lifePercent / 100`, selecciona `T2` según vida <30%, <60% o mayor, y dibuja la barra `P2` recortada al porcentaje;
- si el participante tiene flags `y1` compatibles con el jugador principal, dibuja además el marcador correspondiente.

### 5.7 l(I) — crear efecto ligado al estado

`l(I)V`, líneas 36281–36520:
- no crea efectos si `Lf0/a.q` está activo;
- parámetro 1: crea `m/e` ID 0x13 en `(p-5,q+20)`, modo/intervalo 2, repetición 1;
- parámetro 2: si la entidad es local con `v3==1`, retorna; si no, exige `j==true` y `Lf0/a.M%5==0`, y crea `m/e` ID 0x16 en `(p-5,q+35)`;
- parámetro 3: exige `X2-q<=5` y crea efecto ID 0x13 en `(p-5,X2+20)`;
- registra las instancias con `m/c.a`.

### 5.8 D(I), r([I), E(), H0(), a0()

- `D(I)I` (7852–7917): busca el ID en `f5[][]`; si lo encuentra usa `b4/4 % rowLength` para seleccionar una variante, si no devuelve el ID original.
- `r([I)V` (40258–40306): avanza `Z1` circularmente sobre el array recibido y copia el elemento actual a `a2`.
- `E()V` (4078–4225): asegura `Lb0/u.r0[50].f` (un `m/f`) y, si falta, lo crea y carga el recurso classpath `/Mob/50`.
- `H0()[LZ/L;` (9738–9798): devuelve la tabla de secuencias/skills asociada a la entidad.
- `a0()Lb0/e;` (5740–5782): crea/retorna el singleton de jugador principal `Y4`, marcándolo `f0=true`, `e0=true`.

---



### 5.9 d0(canvas,short[],x,y,orientation,mode) — secuencia de sprites auxiliar

`d0(La0/b;[SIIIZ)`, líneas 27346–27840:
- calcula el índice de frame según el estado `w`, subestado `g0`, contador `t`, flag `F2` y si existe una secuencia activa `B2/H0`;
- para `w==1` usa un ciclo basado en `t%15`; para `w==2` usa `g0<=3`; para `w==3/9`, `w==4` y `w==10` selecciona índices/offsets distintos;
- si el llamador pide `mode=false`, una secuencia de 2 frames usa siempre el segundo; una de 3 frames alterna entre índices 1 y 2 por `Lf0/a.M%10`;
- si `mode=true`, usa `Y2` como contador cíclico y reinicia al superar 10.000;
- aplica flip horizontal cuando el parámetro de orientación es 1 y dibuja el ID short elegido mediante `h0/h.b`.

### 5.10 h0(x,y,canvas) e i0(x,y,canvas) — dos capas de sprite parametrizadas

- `h0(I,I,La0/b;)`, líneas 34090–34445, usa prefijo `m4`, short `p4` y caches `i4/k4`.
- `i0(I,I,La0/b;)`, líneas 34941–35296, usa prefijo `n4`, el mismo short `p4` y caches `j4/l4`.

Ambos:
1. retornan si `p4==-1`;
2. llaman a `L(id)` para decidir qué variante de recurso corresponde al ID;
3. si la cache elegida existe, dibujan el frame `(Lf0/a.M/4)%frameCount`, con offsets de `i5[][]` y flip según `x`;
4. si no existe, construyen el nombre del recurso desde el prefijo, el posible sufijo `o4` y el ID `p4`, y lo solicitan mediante `LM/a.q(String)`;
5. capturan excepciones para que una variante de sprite no interrumpa el resto del render.

Son dos capas de sprite independientes; el código no asigna nombres de dominio a `m4/n4`.

### 5.11 m0(x,y,orientation,frame,canvas) — efecto de ojos rojos

`m0(IIIILa0/b;)`, líneas 37940–38096:
- solo dibuja cuando `e2==0x3A6` y `w` es 1 o 6;
- usa el cache `e5:Lg0/a`, frame `a4[W3]`, offsets horizontales de -8/+8 según orientación y posición vertical `y+15`;
- si falta el recurso, carga `/redeye.png` y crea el atlas de 14×10;
- no cambia el estado de red ni el objetivo.



### 5.12 Guardas de clasificación usadas por los renderers

- `L(I)Z`, `b0/e.smali` 4314–4450: devuelve true para IDs `2,3,4,5,6,9,10,13,14,15,16,26,27,28,29`; false para el resto. `h0/i0` usan este resultado para elegir entre el cache con sufijo adicional `o4` y el cache base.
- `N(I)Z`, 5134–5153: devuelve true si el ID aparece como primera columna de alguna fila de `f5[][]`; no traduce el ID, solo clasifica si pertenece a esa tabla.
- `T()Z`, 19126–19144: devuelve true cuando la coordenada horizontal `p` queda fuera de `[h1,h1+X0]`. `U()` usa esta prueba junto con el rango vertical.
- `X()Z`, 21529–21553: devuelve true cuando `G2` es false, existe `p0` y el tipo de la skill `p0.a.N.a` es 10 u 11. Se usa como guarda para ciertas capas/efectos, no como prueba de que una acción se ejecutó.



### 5.13 Origen de los cuatro índices de apariencia (frontera con inventario)

- El constructor de `b0/e` inicializa `c2="mount_"`, `g4="set_eff_"`, `m4="hat_sau_"`, `n4="hat_truoc_"`, `o4="ngang_"`. No se encontró otro `iput-object` para estos cinco prefijos en el Smali inspeccionado.
- `b0/e.C0(IIII)` (líneas 7817–7850) asigna cada argumento distinto de -1 a `e2/g2/f2/h2`.
- En tres rutas de `b0/y`, los cuatro argumentos vienen de `Z/l.u/v/w/x`; la ruta se documenta como consumidor visual de un objeto de item, sin reinterpretar el modelo `Z/l` ni los handlers de inventario.
- `b0/e.s0()` restaura los valores temporales `R3/S3/T3/U3` a `e2/g2/f2/h2` y los reinicia a -1.
- `e0()` usa `e2/f2/g2` para elegir atlas y `h2` como ID de descriptor de pieza adicional; cuando el descriptor no está cargado, la solicitud es opcode -63 + short `h2`.

La propiedad y semántica comercial del objeto siguen en Sección 09. Este documento solo fija la relación de datos con el renderer.

## 6. Ruta final de c0()

Después de los efectos:
1. en las ramas de presentación de nombre/objetivo, llama a `k0(x,y,canvas)` para dibujar la barra de vida; luego llama a `l0(canvas)`;
2. dibuja el sprite `f4` si está cargado o solicita el recurso derivado de `g4/h4`;
3. llama a `o0(canvas)`;
4. dibuja la segunda pasada de `V3` para `o==1`;
5. si `q4` está activo, retorna;
6. si `A1/B1` son distintos de cero y el estado `w!=14`, calcula el vector hacia ese punto:
   - si la diferencia supera 150 px, dibuja `b0/l.q3` en el borde/posición calculada;
   - si la diferencia es menor que 15 px, dibuja `b0/y.c2` como marcador próximo;
   - la animación está condicionada por `Lf0/a.M%10`.

La función no envía paquetes de movimiento ni calcula daño. La única operación de red localizada dentro de sus helpers es la solicitud de datos de pieza -63 en `e0()`.

---

## 7. Límites y pendientes dentro de 07L

### Hechos confirmados
- `c0()` es el compositor de cuerpo/estado/efectos de una entidad.
- Separa atlas/capas de cuerpo, efectos `m/e`, animación de habilidad, montura, barra de vida y overlays de estado.
- Tiene rutas de salida por `U1/C4/M2/U()`, por skill sequence y por `q4`.
- Puede solicitar configuración de pieza adicional mediante opcode -63 con short ID.
- Las capas `e0/f0/l0/o0/k0/g0` son helpers diferentes y no intercambiables.

### Límites de interpretación
- Los IDs de `X4/f5`, los atlas y los prefijos se mantienen como identificadores técnicos; no se asigna un nombre semántico a cada pieza sin correlacionar el recurso real.
- `C4/U1` reciben escrituras desde el controlador de estados `Z/h`; `M2` se escribe en rutas de estado/paquete de `M/a`, `b0/s` y `a0/a`. `c0()` solo consume esos flags para elegir una ruta de render. No se infiere su significado de negocio a partir del nombre ofuscado.
- El objeto `Z/l` que alimenta `C0(IIII)` queda bajo la frontera de Sección 09; 07L-A documenta únicamente el traspaso de cuatro valores al renderer.

**Estado:** función `c0()` y sus helpers directos relevantes están reconstruidos estáticamente de extremo a extremo. Se cierra la unidad 07L-A; las etiquetas exactas de cada atlas quedan deliberadamente sin inferir y no afectan al control de flujo demostrado. No se ejecutó el juego ni se modificó el APK.
