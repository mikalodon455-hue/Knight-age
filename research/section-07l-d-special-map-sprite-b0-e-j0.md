# Sección 07L-D — Sprite auxiliar en mapa especial: b0/e.j0(La0/b;III)V

## Identidad y caller

**Función:** `Lb0/e;->j0(La0/b;III)V`  
**Archivo:** `decoded-original/smali/b0/e.smali`  
**Rango exacto:** líneas 35724–35816.  
**Parámetros:** canvas, X, Y, orientación/modo entero. Retorno void.

Caller: `b0/l.d(La0/b;)`:
- recorre `D1` (jugadores remotos);
- para cada entidad con `M2==true` y mapa `b0/J.q==0x80`, llama `j0(canvas,p,q,0)`;
- después comprueba la entidad principal y, si también tiene `M2==true` en ese mapa, llama al mismo método con sus `p/q).

No se llama para todas las entidades ni para todos los mapas: la combinación `M2 && q==0x80` es obligatoria.

---

## 1. Selección de atlas y pieza

1. Obtiene `b0/l.x1[e2]`, una entrada `La0/b` del atlas asociado al índice visual `e2`.
2. Lee el campo `a` de esa entrada y lo convierte a `Z/D[]`.
3. Obtiene la primera fila/primera secuencia de `b0/e.X4[0][0]`.
4. Usa el primer entero de esa secuencia como índice de `Z/D[]`.
5. De ese descriptor `Z/D` toma:
   - `a:S`: ID short del sprite;
   - `b:B`: offset horizontal adicional.
6. Toma el segundo entero de la secuencia `X4[0][0]` como otro offset horizontal.

La función no busca otra secuencia ni recorre todas las piezas: usa explícitamente `X4[0][0]` y el elemento indicado por su primer entero.

---

## 2. Cálculo de posición y dibujo

- X final = parámetro X + segundo entero de `X4[0][0]` + byte `Z/D.b` - 3.
- Y final = parámetro Y + 3.
- Orientación = parámetro recibido sin reinterpretación.
- Llama a `h0/h.b(spriteId,xFinal,yFinal,orientation,0x24,canvas)`.

El parámetro de modo de dibujo es exactamente `0x24` (36). La función no hace clipping, no calcula frames y no llama a `m/f`.

---

## 3. Efectos y estado

- No modifica campos de la entidad.
- No altera `M2`, `p/q`, `e2` ni `X4`.
- No crea efectos ni envía paquetes.
- Solo lee la tabla de atlas/descriptor y emite una llamada de dibujo mediante `h0/h.b`.

---

## 4. Hechos y límites

### Hechos confirmados
- Es una capa de sprite auxiliar usada únicamente para entidades `M2` en mapa `0x80`.
- La pieza se selecciona con `b0/l.x1[e2]` y `b0/e.X4[0][0]`.
- La posición incorpora dos offsets horizontales y el desplazamiento fijo -3/+3.
- El render final usa `h0/h.b` con modo 36.

### Límite
El significado de `M2` y del mapa `0x80` no se deduce de este renderer. Tampoco se nombra el sprite a partir de su índice; queda documentado como pieza de atlas.
