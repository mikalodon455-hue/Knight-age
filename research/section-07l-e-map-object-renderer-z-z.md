# Sección 07L-E — Render de objeto/NPC de mapa: Z/z.c0() y Z/z.l1()

## Identidad y relación con el draw global

Clase `LZ/z;` extiende `Lb0/e;`. Cada instancia representa un objeto de mapa con datos visuales `k5:LZ/A`.

Dos métodos forman una única unidad de render:
- **Cuerpo/sprite/efectos:** `LZ/z;->c0(La0/b;)V`, `Z/z.smali` líneas 843–2970.
- **Texto/etiqueta:** `LZ/z;->l1(La0/b;)V`, líneas 2972–4027.

En `b0/l.d(La0/b;)`:
- la primera pasada de `H1` llama `c0(canvas)` para cada objeto;
- una pasada posterior llama `l1(canvas)` para cada objeto.
El orden es intencional: el cuerpo/efecto se dibuja antes y la etiqueta se coloca en una capa posterior.

El update `Z/z.O0()` ya está documentado en 07D; aquí se analiza únicamente la composición visual.

---

## 1. Modelo de datos usado por los renderers

`Z/A` tiene campos:
- `a:I`: tipo visual/ramificación;
- `b:String`: texto mostrado por `l1()`;
- `c/d/e:I`: índices usados para seleccionar atlas/capas;
- `f:[[String`: tabla adicional que estos dos métodos no recorren directamente.

Campos de `Z/z` usados por las pasadas:
- `k5`: descriptor `Z/A`;
- `l5`: ocultación del objeto;
- `m5`: índice de frame para las variantes especiales;
- `n5`: offset vertical que comparten las dos pasadas;
- `o5[]`: secuencia de IDs de sprite para tipos especiales;
- `p5`: ID localizado usado en una ruta especial;
- `t5/u5` (estáticos): control/contador de una secuencia especial.

El constructor de `Z/z` fija `p/q/W2/X2`, estado `w`, `C0` y el descriptor `k5=s5[p5]` cuando el índice no es -1. Para los índices de configuración 0x17 y 0x2A fija `b0/e.b0=45`; para 0x33 limpia `S0` y establece `m5`. El String `k5.b` se normaliza con `b0/C.c()`.

---

## 2. Primera pasada — Z/z.c0(canvas)

### 2.1 Guardas iniciales

Retorna sin dibujar si:
- `b0/e.c5` está activo;
- `l5==true`;
- `U()` devuelve false (culling/estado de render de la entidad base);
- el estado heredado `w==15`;
- `k5==null`.

Si `B0!=0`, delega a `super.c0(canvas)` (`b0/e.c0()`, descrito en 07L-A) y retorna. Por tanto, en esa variante se usa el renderer base de entidad, no las ramas especiales de `Z/z`.

### 2.2 Marcador de suelo

Lee `k5.a`. Para tipos distintos de 4, 0x32 y 0x33 dibuja `b0/J.C` en las coordenadas `p/q` con modo 3.

Los tipos 4, 0x32 y 0x33 omiten ese marcador inicial.

### 2.3 Tipo 3

- Dibuja el sprite short `0x109` en `(p,q)`, modo 0x21.
- Si el jugador principal tiene `H0` igual a este objeto y no existe diálogo `m/b.H`, dibuja `b0/u.u0` como globo/indicador asociado, usando `q-b0+4`.
- Establece `n5=0x3C` (60).

### 2.4 Tipo 4

No dibuja el marcador inicial ni entra en la composición genérica de capas. Pasa directamente al cierre/animación auxiliar `j2/k2`.

### 2.5 Tipos 0x32 y 0x33 — secuencia especial o animada

Si `o5[]` existe:
- para el tipo 0x32, cuando `t5` está activo:
  - incrementa `u5`;
  - cada 3 frames crea una instancia `m/e` ID 0x13 en una posición X aleatoria alrededor de `p`, Y=`q`, con parámetros (2,1,-1);
  - cada 10 frames crea `m/e` ID 0x12 con posición aleatoria X/Y alrededor de `p/q`;
  - al llegar `u5==100`, llama a `b0/l.J().j(p,q)` para iniciar la transición visual;
  - al llegar `u5==110`, limpia `t5` y cambia `k5.a=4`.
- Obtiene el ID de sprite actual desde `o5[m5]`; consulta `h0/h.c[]` y, si el atlas existe, calcula su altura por frame.
- Dibuja el sprite con offset X aleatorio y Y=`q`.
- Si el objeto está seleccionado por `H0` y no hay diálogo, dibuja `b0/u.u0` con un offset dependiente de la altura del frame.
- Dibuja el texto localizado `LM/a.t(p5)` sobre el objeto, con estilo `h0/j.n`.
- La función no elimina el objeto ni cambia su posición; sí avanza `u5`, crea efectos y puede iniciar una transición desde el propio draw.

Si `o5[]` es null, la rama no intenta dibujar el frame especial.

### 2.6 Tipo 6

- Dibuja el sprite short `0x221` en `(p,q+5)`, modo 0x21.
- Si el objeto es el seleccionado `H0` y no hay diálogo `m/b.H`, dibuja el indicador `b0/u.u0` por encima del objeto.
- Dibuja `b0/J.s` convertido a String con `D/a.g()`, en la posición `p, q-b0+0x13-fontHeight`, estilo `h0/j.n`.
- Establece `n5=0x41` (65).

### 2.7 Resto de tipos — composición por tres capas

Para los demás tipos:
1. Lee los índices `c/d/e` del descriptor `k5`.
2. Obtiene las entradas de atlas `b0/l.x1[c]`, `x1[e]` y `x1[d]`.
3. Usa `b0/e.X4[g0]` para seleccionar tres piezas de `Z/D[]`.
4. Si `b0/e.x==1`:
   - dibuja las tres piezas con offsets positivos desde `p/q`;
   - cada pieza usa `Z/D.a` como short de sprite y `Z/D.b/c` como offsets.
5. En la otra orientación:
   - usa offsets horizontales negativos;
   - aplica flip/mode 2 en `h0/h.b`.
6. Si el mapa no es `q==0x33`, el objeto es el seleccionado `H0` y no existe `m/b.H`, dibuja `b0/u.u0` por encima. Los tipos 0x1C y 0x29 usan un offset vertical especial (-12); otros usan el offset base.
7. Establece `n5=0x41` (65).

Los índices de `X4` y `Z/D` se conservan como índices de atlas: no se inventa el nombre de cada pieza.

### 2.8 Animación adicional j2/k2

Después de las ramas de tipo:
- si `j2>=0`, `k2!=null` y `B0==0`, obtiene `Z/e[j2]`;
- dibuja su sprite `c` en `p + frame.a`, `q + frame.b - n5`, modo 3;
- cada 2 frames incrementa `j2`;
- al llegar al final del array vuelve a `j2=-1`.

Esta pasada consume el offset `n5` producido por las ramas de tipo.

---

## 3. Segunda pasada — Z/z.l1(canvas)

### 3.1 Guardas

Retorna si:
- `b0/e.c5` activo;
- `l5` activo;
- `U()` false;
- `w==15`;
- `k5==null`.

No vuelve a dibujar el cuerpo ni el marcador de suelo.

### 3.2 Tipo 3

- Si el objeto es el seleccionado `H0`, dibuja `k5.b` con estilo `h0/j.y`, en `x=p`, `y=q-b0-fontHeight-5`.
- Si no es el seleccionado, usa el mismo texto con desplazamiento Y alternativo `q-b0-3-fontHeight`.
- Establece `n5=60`.

### 3.3 Tipo 4

No dibuja etiqueta. Salta al final.

### 3.4 Tipos 0x32/0x33

- Si `o5[]` existe, obtiene la altura del frame `h0/h.c[o5[m5]]`.
- Si el objeto es el seleccionado, dibuja `k5.b` sobre el frame, usando el alto calculado y estilo `h0/j.z`.
- Si no está seleccionado, usa una posición base con `q-b0-8-fontHeight-0x14-frameHeight+0x10`.
- No altera `m5` ni `u5`; esos contadores se actualizan en `O0()`/la pasada `c0()`.

### 3.5 Tipo 6

- Dibuja `k5.b` con estilo `h0/j.y`.
- Si está seleccionado, usa `q-b0-fontHeight-0x10`; si no, `q-b0-8-fontHeight`.
- No modifica el descriptor ni el estado de selección.

### 3.6 Resto de tipos

- Si el mapa es `q==0x71`, omite la etiqueta.
- Si el objeto es el seleccionado `H0`, aplica offset X especial para tipos 0x1C y 0x29 (uno de ellos usa -12); ajusta Y según el tipo y el alto de fuente.
- Si no está seleccionado, usa la posición estándar `p, q-b0-6-fontHeight`, con ajuste de 40 px para tipo 0x2F.
- Dibuja `k5.b` con `h0/j.y`.
- Establece `n5=0x41` (65).

La segunda pasada actualiza `n5` para la siguiente composición de `c0()`; por el orden del draw global, el cuerpo de este frame ya fue dibujado antes de que `l1()` escriba ese offset.

---

## 4. Helpers y efectos directos

- `b0/e.U()`: culling y guardas de visibilidad de la entidad base (documentado en 07L-A).
- `b0/e.c0(canvas)`: renderer base al que se delega cuando `B0!=0` (07L-A).
- `b0/e.a0()`: obtiene el singleton del jugador principal para comparar `H0`.
- `h0/h.b(...)`: dibuja sprites short `0x109/0x221` y las piezas de atlas.
- `h0/j.a/b(...)`: renderiza el texto/etiqueta `k5.b` o texto localizado.
- `m/e` + `m/c.a`: registra efectos ID 0x13 y 0x12 en la secuencia especial.
- `b0/C.j(min,max)`: produce el offset aleatorio para esas instancias de efecto.
- `b0/l.J().j(p,q)`: inicia la transición visual `b0/l.j` (descrita en 07L).
- `LM/a.t(p5)`: obtiene el texto localizado para la variante especial.
- `h0/h.c[]`: atlas de sprites utilizado por `o5[]`.

No hay serialización ni envío de paquetes dentro de `c0()` o `l1()`. La interacción/selección del objeto se consume mediante `b0/e.H0`, pero la asignación del seleccionado pertenece al update/control `O0()` de 07D.

---

## 5. Hechos, side effects y límites

### Hechos confirmados
- `c0()` y `l1()` son dos pasadas complementarias del mismo objeto `Z/z`.
- Ambas usan guardas de entidad y visibilidad, y dependen del descriptor `Z/A`.
- Los tipos 3, 4, 6, 0x32 y 0x33 tienen rutas de render específicas; el resto usa tres capas de atlas.
- El objeto seleccionado puede mostrar un indicador `b0/u.u0` y la etiqueta se desplaza para no solaparse con el cuerpo.
- La secuencia 0x32 puede crear efectos y disparar una transición desde el propio método de dibujo.
- `n5` coordina la altura de la animación adicional `j2/k2` con la etiqueta.

### Límites
- Los IDs de tipo y los índices de atlas se mantienen como identificadores técnicos.
- No se infiere que todos los tipos correspondan a NPCs, tiendas, portales o misiones; solo se documenta lo que hace cada rama.
- La función `O0()` de update y los productores de `H0/k5/o5` están en 07D; no se repite su análisis.
- No se ejecutó el cliente ni se modificó el APK.
