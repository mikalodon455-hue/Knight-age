# Sección 07L-G — Renderer de aura/objeto Z/m.h(La0/b;)V

## Identidad y relación con el update

**Función:** `LZ/m;->h(La0/b;)V`  
**Archivo:** `decoded-original/smali/Z/m.smali`  
**Rango exacto:** líneas 586–1142.  
**Caller:** `b0/l.d(La0/b;)`, que recorre `E1` y llama a `h(canvas)` para cada instancia `Z/m`.

El update complementario `Z/m.i()V` está en líneas 1143–1530 y ya se describe en 07D. El método `h()` no avanza el movimiento; dibuja el objeto según el estado producido por `i()`.

---

## 1. Modelo de datos y recursos

Campos usados por el renderer:
- `a/b`: posición actual X/Y;
- `j`: desplazamiento vertical/estado de transición;
- `i:LZ/q`: descriptor visual;
- `u/v`: contadores de animación;
- `p`: límite de la secuencia;
- `r[]`: índices/slots de partículas;
- `s[]/t[]`: coordenadas de las partículas;
- `i.f`: short ID del sprite principal.

Texturas estáticas cargadas por `Z/m.<clinit>()`:
- `w`: `/mainImage/myTexture2dflare.png`;
- `x`: `/mainImage/myTexture2ditemaura1.png`;
- `y`: `/mainImage/myTexture2ditemaura2.png`;
- `z`: `/mainImage/myTexture2ditemaura3.png`.

### e() — clasificador del descriptor

`Z/m.e()Z`, líneas 530–563:
- lee `i.b`;
- devuelve true solo cuando `i.b==0x16` (22).
Es la condición que distingue la ruta de aura de la ruta de flare normal.

---

## 2. Ruta aura: e()==true

### 2.1 Marcador base

Dibuja `b0/J.C` en `(a+3,b)`, modo 3.

### 2.2 Aura principal

Lee `j` y `v`:
- si `j<=0`:
  - cuando `v<10`, dibuja textura `x` en `(a,b+j+3)`;
  - si no, dibuja textura `y` en `(a,b+j+3)`.
- si `j>0`:
  - cuando `v<10`, dibuja `x` en `(a,b+3)`;
  - si no, dibuja `y` en `(a,b+3)`.

La transición de textura depende del contador `v`; el offset vertical depende de `j`.

### 2.3 Partícula activa (solo gráficos completos)

Si `Lf0/a.r()` devuelve false:
- recorre `r[]`;
- solo procesa el índice que coincide con `u`;
- si `v<=20`, dibuja la textura `z` en `(s[index],t[index]+3)`;
- si `v>20`, dibuja el sprite short `i.f` con `h0/h.b` en la misma posición y modo 0x21.

En modo de gráficos reducidos esta partícula secundaria no se dibuja, pero el aura principal sí.

---

## 3. Ruta normal: e()==false

- Cada cuatro frames (`Lf0/a.M % 4 == 0`) dibuja la textura `w` (`myTexture2dflare.png`) en `(a,b+j+13)`, modo 0x21.
- Dibuja el sprite principal `i.f` con `h0/h.b` en `(a,b+j+3)`, flip 0 y modo 0x21.
- No recorre `r[]` ni dibuja las texturas `x/y/z`.

---

## 4. Indicador cuando el objeto está seleccionado

Después de cualquiera de las rutas anteriores:
- obtiene el jugador principal con `b0/e.a0()`;
- compara su campo `J0` con esta instancia;
- si son iguales y `j!=2`, dibuja `b0/u.u0` en `(a,b-17)`;
- usa el rectángulo de recorte/medida 24×9 y modo 3.

Este indicador es una capa visual de selección. No cambia `J0` ni selecciona el objeto.

---

## 5. Mutaciones, helpers y límites

- `h()` no modifica `a/b/j/u/v), ni elimina la instancia.
- No crea nuevos efectos `m/e` y no envía paquetes.
- `i()` es el método que interpola `a/b`, avanza `j/u/v`, administra el ciclo de duración y puede crear partículas `m/o`; eso está en 07D y no se repite.
- Helpers directos: `e()` clasifica el descriptor; `h0/h.b` dibuja el short `i.f`; `La0/b.q/u` dibuja las texturas/atlas; `b0/e.a0()` permite comprobar si la instancia es `J0).

---

## 6. Hechos y límites

### Hechos confirmados
- `i.b==0x16` activa la ruta de aura con texturas `itemaura1/2/3`.
- El resto usa el flare `myTexture2dflare.png` y el sprite `i.f`.
- `v<10` selecciona la textura principal `x`; a partir de 10 usa `y`.
- En la ruta aura, los gráficos completos pueden mostrar una partícula adicional desde `r/s/t`.
- El indicador `b0/u.u0` solo se dibuja si el jugador principal tiene `J0` igual a esta instancia y `j!=2`.

### Límites
- El método no determina el origen de la instancia ni el significado de todos los campos de `Z/q`; eso pertenece al constructor/update `Z/m.i()` y a sus productores.
- No se ejecutó el juego ni se modificó el APK.
