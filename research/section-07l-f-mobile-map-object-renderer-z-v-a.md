# Sección 07L-F — Renderer de objeto móvil Z/V.a(La0/b;)V

## Identidad y relación con el update

**Función:** `LZ/V;->a(La0/b;)V`  
**Archivo:** `decoded-original/smali/Z/V.smali`  
**Rango exacto:** líneas 554–1237 (684 líneas).  
**Caller:** `b0/l.d(La0/b;)`, que recorre la colección estática `Z/V.u`; solo llama a este renderer cuando `i>2` y `s==true`.

El update complementario `Z/V.b()` está descrito dentro de 07K. Aquí se estudia el render, no se repite el movimiento ni la lógica de interacción.

---

## 1. Guarda de canvas y culling horizontal

1. Si `b0/e.c5` está activo, retorna.
2. Lee `a` como coordenada horizontal.
3. Exige `a >= b0/l.h1`.
4. Exige `a <= b0/l.h1 + Lf0/a.T`.
5. Si queda fuera de ese rango, salta al final sin dibujar.

No realiza un culling vertical en este método.

---

## 2. Selección de atlas y offsets por tipo i

Obtiene `b0/l.x1[c]`, donde `c` es el índice de atlas guardado en la instancia. Según `i` inicializa los offsets de la primera capa:

| `i` | offset X base | offset Y |
|---:|---:|---:|
| 0 | 15 | 40 |
| 1 | 7 | 55 |
| 2 | 18 | 52 |
| otro | 0 | 0 |

El valor `h` determina el sentido:
- `h==1`: usa el offset X positivo y flip 2;
- otro valor: invierte el offset X y usa flip 0.

---

## 3. Capa auxiliar de atlas cuando n está activo

Si `n==true` y `i<3`:
1. Convierte `x1[c].a` a `Z/D[]`.
2. Obtiene el índice de pieza de `b0/e.X4[0][0][0]`.
3. Lee el short `Z/D.a` de esa pieza.
4. Calcula X como `a ± offsetX` según `h`.
5. Calcula Y como `b-offsetY`.
6. Llama a `h0/h.b(spriteId,x,y,flip,0x11,canvas)`.

Esta capa no modifica `n`, `i`, `a` ni `b`; solo añade el sprite auxiliar.

---

## 4. Sprite principal según i y el estado de transición

La clase conserva un array estático `Z/V.v[]` de sprites.

### 4.1 i = 0, 1 o 2

- Obtiene el ancho/alto del sprite `v[i]` mediante `La0/b.K/J`.
- Calcula flip 2 si `h==1`, en caso contrario 0.
- Dibuja el sprite centrado en `(a,b)` con `La0/b.u(...,mode=0x21)`.
- Retorna.

### 4.2 i >= 3 y k == true

- Si `o > 10`, dibuja `v[4]`:
  - X = `a-11` cuando `h==1`, o `a+11` en caso contrario;
  - Y = `b+2`;
  - flip 2/0 según `h`.
- Si `o <= 10`, dibuja `v[3]` centrado en `(a,b)`.

### 4.3 i >= 3 y k == false

- Si `o < 20`, dibuja `v[4]` con el mismo desplazamiento lateral ±11 y vertical +2.
- Si `o >= 20`, dibuja `v[3]` centrado en `(a,b)`.

La condición produce una transición con umbrales distintos:
- cuando `k` es true, cambia de `v[3]` a `v[4]` después de `o>10`;
- cuando `k` es false, conserva `v[4]` hasta `o>=20`.

El método no incrementa `o` ni cambia `k`; ambos valores llegan desde el update `Z/V.b()`.

---

## 5. Efectos y helpers

- `h0/h.b(...)`: dibuja la capa auxiliar short del atlas cuando `n && i<3`.
- `La0/b.u(...)`: dibuja el sprite principal desde el atlas `Z/V.v[]`, con tamaño y flip.
- `La0/b.K/J(...)`: obtiene las dimensiones del sprite para centrarlo.
- `b0/e.X4` y `b0/l.x1[]`: proporcionan el índice de pieza y el atlas.
- `Z/V.b()`: produce `a/b/c/i/h/k/o/n`; ya descrito en 07K.

No se crean efectos `m/e`, no se modifica la entidad, no se cambian temporizadores y no se envían paquetes desde `a()`.

---

## 6. Hechos y límites

### Hechos confirmados
- El objeto se dibuja solo dentro del viewport horizontal.
- `i=0..2` usa sprites `v[0..2]` y puede añadir una pieza auxiliar de `X4).
- `i>=3` elige entre `v[3]` y `v[4]` según `k/o`, con una transición de histéresis 10–20.
- `h` controla el flip y el signo del desplazamiento lateral.
- La función no modifica el estado actualizado por `b()`.

### Límite
Los nombres de los sprites `v[0..4]` y el significado de `i/k/n` se conservan como identificadores técnicos; no se infiere que representen una plataforma, transporte o efecto específico. No se ejecutó el juego.
