# Sección 07L-K — Renderer de avisos flotantes: M/a.J(La0/b;)V

## Identidad y caller

**Función:** `LM/a;->J(La0/b;)V`  
**Archivo:** `decoded-original/smali/M/a.smali`  
**Rango exacto:** líneas 1550–2026 (477 líneas).  
**Caller:** `b0/l.d(La0/b;)`, después de las capas de mundo/efectos y antes de terminar el draw global.

No es un overlay de transición. Es un renderer de hasta cinco avisos flotantes guardados en arrays estáticos de `b0/l`.

---

## 1. Recorrido de slots

La función recorre exactamente cinco índices: 0 a 4.

Para cada slot:
1. Lee `b0/l.K3[i]`.
2. Si el valor es -1, omite el slot.
3. Lee `F3[i]` y `G3[i]`.
4. Llama a `Lf0/a.n(F3[i],G3[i])`.
5. Si el punto no está dentro del viewport, omite el slot.
6. Si está visible, lee `L3[i]` como código de estilo y `E3[i]` como texto.
7. Dibuja el texto con el renderer `h0/j.c(canvas,text,x,y)`.

El valor de `K3[i]` se usa únicamente como sentinel de slot activo; no se suma a la posición ni se pasa al renderer.

---

## 2. Culling: Lf0/a.n(x,y)

`Lf0/a.n(II)Z`, `f0/a.smali` líneas 2664–2730:
- X debe ser mayor o igual que `b0/l.h1`;
- X debe ser menor o igual que `b0/l.h1 + b0/l.X0`;
- Y debe ser mayor o igual que `b0/l.i1`;
- Y debe ser menor o igual que `b0/l.i1 + b0/l.Y0 + 30`.

Devuelve false al salir de cualquiera de esos límites; true si el punto está dentro. Es una comprobación de viewport, no de colisión ni de proximidad a una entidad.

---

## 3. Mapeo de estilos L3

| Código `L3[i]` | Estilo `h0/j` |
|---:|---|
| 0 | `G` |
| 1 | `I` |
| 2 | `J` |
| 3 | `I` |
| 4 | `D` |
| 5 | `K` |
| 6 | `I` |
| 7 | `n` |
| 8 | `C` |
| 9 | `A` |
| 10 | `w` |
| otro | no dibuja el slot |

Cada rama obtiene `E3[i]`, `F3[i]`, `G3[i]` y llama a `h0/j.c(canvas,text,x,y)`. No hay cálculo adicional de ancho/alto ni de alpha en `M/a.J()`.

---

## 4. Efectos y estado

- No modifica `K3/E3/F3/G3/L3`.
- No decrementa temporizadores ni elimina slots.
- No crea efectos `m/e` ni sprites.
- No envía paquetes.
- No aplica clipping adicional; el único filtro es `Lf0/a.n`.
- No contiene un `try/catch` local.

La vida útil y el contenido de cada aviso dependen de los productores de esos arrays en `b0/l`; este método solo representa los slots activos y visibles.

---

## 5. Hechos y límites

### Hechos confirmados
- Hay cinco slots fijos.
- `K3[i]!=-1` habilita el slot.
- `F3/G3` son coordenadas de pantalla y se validan contra el viewport.
- `L3` selecciona un estilo de texto entre 11 códigos conocidos.
- `E3` contiene el String dibujado.
- El renderer no cambia el estado de los avisos.

### Límites
- No se asigna significado de negocio a cada estilo.
- No se reconstruyen aquí los productores ni los temporizadores que escriben los arrays; eso corresponde a los métodos de notificación del cliente.
- No se ejecutó el juego ni se modificó el APK.
