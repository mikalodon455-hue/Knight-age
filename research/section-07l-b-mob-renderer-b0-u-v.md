# Sección 07L-B — Renderer de mob: b0/u.v(La0/b;)V

## Identidad y relación con el draw global

**Función raíz:** `Lb0/u;->v(La0/b;)V`  
**Archivo:** `decoded-original/smali/b0/u.smali`  
**Rango exacto:** líneas 7812–9151 (1.340 líneas de archivo).  
**Caller:** `b0/l.d(La0/b;)`, que recorre `G1` y llama a este renderer por mob.

No es el update `b0/u.D()` descrito en 07B/07C. Este método dibuja el mob y, si corresponde, su barra de vida de objetivo.

---

## 1. Guardas y rutas especiales

### 1.1 Ocultación absoluta

- Si `j0==true`, retorna sin dibujar nada.

### 1.2 Modo alternativo K

Si `K==true`:
- Si `a==false`, obtiene `Lb0/u.r0[C].f` (descriptor `m/f`) y llama a `m/f.a(T,L,M,orientation,2,canvas)`.
- Si `a==true`, dibuja el short `b` con `h0/h.b` en `(L,M)`; la orientación `l==1` selecciona flip 0 y otra orientación selecciona 2.
- Retorna. Esta ruta no pasa por el culling `r()` ni dibuja la barra de objetivo.

No se asigna un nombre semántico al flag `K`; se documenta como una variante de render que usa las coordenadas `L/M`.

### 1.3 Máscara de clipping por tiles: R

Si `R==true` y `n!=0`, prepara clipping de acuerdo con los tiles alrededor de `N/O`:
- prueba colisiones con `b0/J.p(...,4)` y `b0/J.o(tileX,tileY)`;
- calcula el origen de celda en múltiplos de 24 px;
- usa `canvas.z0(...)`, `p0()` y `b(...)` para restringir el dibujo a una o varias celdas según el resultado de las pruebas;
- dibuja el marcador `b0/J.C` en `N/O`;
- si el mob está dentro de una de las celdas que requiere liberar el clip, llama a `canvas.n0()`;
- al terminar, restablece el clip al viewport `h1/i1/X0/Y0`, ajustado por `Lf0/a.R0`.

La ruta no cambia el mapa ni el estado de colisión; solo limita qué porción del sprite queda visible.

### 1.4 Visibilidad y recurso disponible: r()

Después de la máscara:
- llama a `r()`;
- si devuelve false, retorna;
- si `n==1`, `q>0` y `Lf0/a.M%3==0`, retorna para ese frame (parpadeo intermitente);
- si no, continúa.

#### Helper completo: b0/u.r()Z — líneas 7513–7646

Devuelve false cuando:
1. `j` está a la izquierda de `h1` o a la derecha de `h1+X0`;
2. `k` está por encima de `i1` o por debajo de `i1+Y0+30`;
3. `r0[C]` no existe;
4. `r0[C].f` (descriptor `m/f`) no existe;
5. `r0[C].f.a` (sprite principal) no existe;
6. `n==0`.

Solo devuelve true si supera todos los filtros. No dispara carga de recursos ni altera la entidad.

---

## 2. Dibujo del sprite principal

Una vez visible:

1. Traslada el canvas verticalmente con `D0(0,Lf0/a.R0)`.
2. Selecciona la fuente del sprite:
   - `a==false`: usa `r0[C].f` y llama a `m/f.a(T,j,k+W,flip,2,canvas)`;
   - `a==true`: dibuja el short `b` mediante `h0/h.b` en `(j,k+W-9)`, con flip según `l`.
3. Restaura la traslación con `D0(0,-Lf0/a.R0)`.

La configuración del mob está indexada por `C` en `b0/u.r0[]`; el frame actual es `T`; las coordenadas de pantalla son `j/k`; `W` es un offset vertical aplicado en esta capa.

---

## 3. Barra de vida del mob objetivo

Solo dibuja la barra cuando se cumplen todas:
- el jugador principal existe y su `E0` apunta exactamente a este mob;
- `n!=1`;
- `h>0`;
- el sprite de barra `h0` está cargado.

### 3.1 Cálculo del ancho

- obtiene el ancho del bitmap `h0` y lo divide por el número de celdas `La0/b.h`;
- calcula el ancho objetivo a partir de `f0` (porcentaje usado por el renderer);
- compara `g0` con `f0`. Si `g0>=f0`, reduce `g0` de forma animada, incrementando `i0` según `Lf0/a.M%6`; limita `g0` para que no baje de `f0` ni de cero;
- cuando `i0>=3`, lo deja en 3;
- si `g0<f0`, usa directamente el ancho calculado desde `f0`.

`f0/g0/i0` se usan aquí para representar el ancho y la transición visual de la barra. No se asigna otra semántica a esos contadores.

### 3.2 Composición

- dibuja el fondo `b0/l.P2` encima del mob, centrado por la mitad del ancho de frame y desplazado por `u);
- establece el color blanco y dibuja el relleno con ancho `frameWidth*g0/100`;
- dibuja el bitmap `h0` en el mismo punto con el frame de barra correspondiente.

El helper `b0/u.E()V` (líneas 4596–4715) calcula `f0 = h*100/i`, copia el valor inicial a `g0` cuando llega a 100 o más, reinicia `i0` y selecciona `h0` entre `b0/l.N2`, `O2` y `Q2` según `f0`: menos de 30, de 30 a 59, o 60 o más. El código demuestra tres variantes visuales de barra por umbral; no hace falta inferir su nombre cromático. `E()` es llamado desde el update base y los overrides de mob, ya cubiertos en 07B/07C.

---

## 4. Helpers y dependencias

- `m/f.a(...)`: renderer de secuencias/atlas; su contrato y los rectángulos `Z/D` están documentados en 07L.
- `h0/h.b(...)`: dibuja el short de sprite cuando `a==true`.
- `b0/J.p/o/C`: pruebas de tile, consulta de celda y sprite de máscara; se usan solo en la rama `R`.
- `La0/b.z0/p0/b/n0/D0`: operaciones de clipping y transformación del canvas.
- `b0/e.E0`: referencia del objetivo actual en el jugador principal; esta función solo compara la referencia para decidir si dibuja la barra.

No hay envío de paquetes, cambio de objetivo, cálculo de daño ni modificación del estado de combate en `v()`. La única mutación local observada ocurre en la animación del ancho de barra (`g0/i0`).

---

## 5. Flujo completo resumido

1. `j0` → return.
2. `K` → dibuja variante `m/f` o short y return.
3. `R && n!=0` → calcula máscara de clipping por tiles y restaura viewport.
4. `r()` → si el mob no está visible, no tiene sprite o `n==0`, return.
5. `n==1 && q>0 && frame%3==0` → omite ese frame.
6. Aplica offset vertical y dibuja sprite principal por `m/f` o short.
7. Restaura canvas.
8. Si este mob es el objetivo del jugador, `n!=1`, `h>0` y hay barra, anima el ancho y dibuja fondo/relleno/marco.
9. Return.

---

## 6. Hechos y límites

### Hechos confirmados
- `b0/l.d()` llama a `v(canvas)` para cada elemento de `G1`.
- `v()` tiene rutas separadas para ocultación, modo alternativo `K`, máscara de tiles `R`, render normal y barra del objetivo.
- `r()` solo comprueba viewport, estado `n` y disponibilidad de la configuración/sprite; no solicita recursos.
- La barra solo se dibuja para el mob referenciado por `b0/e.E0`.

### Límites
- No se asigna significado de gameplay a `j0/K/R/a/n` más allá de las ramas observadas.
- La semántica remota de `n`, `f0` o `h` no se infiere.
- No se ejecutó el juego ni se capturó tráfico; el análisis es estático del APK original.
- La función `D()` de update del mob permanece en 07B/07C; este documento cubre solo render.
