# Sección 07C — Sobrescrituras de actualización de mobs especiales

## Por qué existen estas rutas

El parser `a0/a.g` crea objetos de tipo `b0/u`, pero para algunos registros usa subclases. El update global `b0/l.g()` recorre `G1` y llama virtualmente a `D()`; por eso el comportamiento real depende de la clase concreta.

| Selector del parser | Clase | Método de update ejecutado |
|---|---|---|
| tipo `C=0x46` (70) | `b0/d` | `b0/d.D()` |
| tipo `C=0x47` (71) | `b0/a` | `b0/a.D()` |
| tipo `C=0x48` (72) | `b0/c` | `b0/c.D()` |
| booleano especial true | `b0/x` | `b0/x.D()` |
| resto | `b0/u` | `b0/u.D()` |

Estas clases no son nombres de mobs; son tipos de implementación observados en el parser.

---

## 1. b0/a — tipo 0x47 / 71

### D()

`b0/a.D()` (aprox. líneas 562–1142) no llama al `b0/u.D()` base.

1. Comprueba `u()`; si el mob no está activo/configurado, retorna.
2. Guarda la posición actual y calcula una corrección vertical basada en colisión con tiles:
   - consulta `b0/J.p(...)` y `b0/J.o(...)`;
   - si hay obstáculo, activa el flag `z0`;
   - avanza `y0` por pasos de 24 px, con un límite de iteraciones, y ajusta a la cuadrícula.
3. Despacha por `n`:
   - `n=6`: aumenta `o/k` y al alcanzar `s` pasa a `n=5`;
   - `n=5`: llama a `G()`;
   - `n=3`: llama a `F()`;
   - `n=4`: actualiza animación y se desplaza hacia `v0/w0`;
   - `n=0/1`: usa otra animación, genera periódicamente efecto `0xA7` y se desplaza hacia `v0/w0`.

### F() — ataque por lotes

- Usa `G0` como modo de ataque (se observan los modos 3 y 4).
- Selecciona la tabla de animación correspondiente y avanza `C0`.
- Se desplaza hacia el primer objetivo del array `E0:[Lb0/e;`.
- Cuando llega al frame de impacto, recorre los objetivos y llama a `b0/e.z(...)` con el ID asociado de `F0:[J`.
- Crea efectos locales `0x66` en las posiciones de los objetivos.
- Al finalizar, cambia el estado `n` y limpia contadores.

### G() — aproximación al punto

- Usa la animación `I0`.
- Desplaza X hacia `v0` a pasos de 2 px y fija Y en `w0`.
- Actualiza dirección.
- Al alcanzar el destino, pone `n=2`.

### H()

Es un método vacío (retorna inmediatamente); no añade comportamiento de update.

### Configuración de la acción

- `I(short)` establece el destino `v0` y activa estado `n=5`.
- `J([Lb0/e;,[J,byte)` registra el array de objetivos, sus IDs y el modo `G0`, y prepara los estados de ataque/movimiento.
- La clase mantiene varias entidades objetivo; no se debe resumir como un mob genérico de un solo objetivo.

---

## 2. b0/c — tipo 0x48 / 72

### D()

`b0/c.D()` (aprox. líneas 660–1315) implementa su propio update, sin llamar al método base.

- Comprueba `u()` y corrige posición vertical mediante colisión con el grid.
- Despacha estados 0–6:
  - 0/1: animación base `K0`, efecto periódico `0xA7` y desplazamiento hacia `v0/w0`;
  - 2: otra animación y desplazamiento hacia el destino;
  - 3: llama a `F()`;
  - 4: si `E0` está activo, baja por pasos y al llegar al límite cambia de estado y activa `b0/l.m3`;
  - 5: estado de espera/temporizador;
  - 6: incrementa desplazamiento y pasa a estado 5 al alcanzar `s`.

### F() — ataque multiobjetivo con tres modos

- Usa `J0` como modo (se observan 0, 1 y 2).
- Selecciona secuencias de animación distintas según modo y flags `E0/F0/G0`.
- Mantiene una lista de objetivos `H0:[Lb0/e;` y sus IDs `I0:[J`.
- Avanza `C0`; en el frame de impacto recorre la lista, llama a `b0/e.z(...)` y genera efectos `0x46` o `0x66` según modo.
- Al terminar cambia el estado `n` y limpia contadores.

### G() — aproximación al destino

- Avanza la animación `L0`.
- Desplaza X hacia `v0` a pasos de 2 px, fija Y en `w0` y actualiza orientación.
- Al llegar, cambia a `n=2`.

### H()

Es un método vacío (retorna inmediatamente).

### Configuración de la acción

- `I(short)` establece destino y estado de movimiento.
- `J([Lb0/e;,[J,byte)` carga objetivos/IDs y selecciona el modo `J0`.
- `b0/c` es otra implementación de ataque coordinado sobre varias entidades.

---

## 3. b0/d — tipo 0x46 / 70

### D()

`b0/d.D()` (aprox. líneas 1028–1776) es un update específico y no delega en `b0/u.D()`.

- Comprueba configuración/actividad y prepara tablas de animación.
- Corrige posición con consultas al mapa y actualiza flags de movimiento.
- Mantiene estados de animación/ataque propios; el estado de ataque delega en `F()`.
- Incluye modos que seleccionan tablas distintas y temporizadores propios.

### F() — ataque/efecto con varios modos

- Usa `K0` como modo y arrays de objetivos `I0:[Lb0/e;` y `J0:[J`.
- Modos 0/1 usan secuencias diferentes y, al alcanzar el frame de impacto, aplican la acción a los objetivos y crean efectos `0x46` o `0x66`.
- Modo 2 elige entre secuencias alternativas (`O0/P0` o `Q0/R0`) según el flag `w0`.
- Modo 7 avanza una animación y emite periódicamente el efecto `0x46`.
- La función actualiza el índice `C0` y el estado `n` para cerrar la secuencia.

### G() / H()

Ambos métodos están vacíos (retornan inmediatamente). Esta subclase no implementa aquí el movimiento/chase general del mob base.

### I() — carga de efecto especial

- Intenta cargar datos de `/effectdata/100/data` y la imagen `/effectdata/100/img.png`, con variante de calidad.
- Si falta el recurso, solicita el tipo `C` mediante `La0/b.l0(C)`.
- Al terminar, inicializa estado/temporizadores y prepara la animación especial.

### J() — configurar objetivos

- Recibe el array de entidades objetivo, el array de IDs y el modo.
- Guarda la configuración y selecciona el estado de ataque/movimiento.
- En ciertos modos invoca directamente la acción sobre las entidades registradas.

---

## 4. b0/x — subtipo del booleano especial

### D()

`b0/x.D()` (aprox. líneas 1052–1560):

1. Si la tabla `I0` no está cargada, llama a `e()`; si sigue ausente, retorna.
2. Comprueba `u()` y corrige la posición vertical mediante colisión con tiles, avanzando por pasos de 24 px con límite.
3. Despacha por `n`:
   - `n=7`: delega explícitamente en `super.D()` (`b0/u.D()`);
   - `n=6`: incrementa desplazamiento y pasa a estado 5 al alcanzar `s`;
   - `n=5`: llama a `G()`;
   - `n=3`: llama a `F()`;
   - `n=2`: usa una tabla de `I0` y se desplaza hacia `v0/w0`;
   - `n=0/1`: usa otra tabla de `I0`, actualiza contadores `A0/B0` y se desplaza hacia `v0/w0`.

### F() — secuencia de ataque

- Usa matrices `I0:[[I` y el selector `E0` para elegir la animación.
- Avanza frames mediante `i(array)`.
- Al llegar al frame indicado, recorre `C0:[Lb0/e;` y `D0:[J`, llama a `b0/e.z(...)` y genera efectos en las posiciones de los objetivos.
- Puede cambiar `n` al estado 2 al completar la secuencia.

### G() — desplazamiento hacia destino

- Avanza la animación base `I0[1]`.
- Usa la velocidad de configuración `r0[C].b` para mover X hacia `v0`.
- Fija Y en `w0`, actualiza dirección y pasa a `n=2` al llegar.

### H()

Es un método vacío (retorna inmediatamente).

---

## 5. Conclusiones de despacho

1. Los tipos 70–72 no usan el update genérico `b0/u.D()`: cada uno implementa su propio ciclo de movimiento/ataque.
2. Los tres tipos mantienen arrays de objetivos/IDs y pueden aplicar efectos a varias entidades en un mismo frame de impacto.
3. `b0/d` carga un recurso de efecto especial `effectdata/100`; no debe confundirse con los datos genéricos `/Mob/<C>`.
4. `b0/x` es el único de estos subtipos cuyo `D()` observado delega en `b0/u.D()`, pero solo en el estado 7.
5. La clase concreta es seleccionada por el parser; el update global no decide el subtipo.

## 6. Pendientes

- Seguir el productor de los arrays de objetivos/IDs (`J`, `I0`, `D0`, `E0`, etc.) para saber qué paquetes los llenan.
- Seguir `b0/e.z(...)` hasta el cálculo de daño y la actualización de HP.
- Seguir `Lm/n.c(...)` y los efectos `0x46/0x66/0xA7` hasta sus clases de update/render.
- Verificar todos los modos de `b0/d.F()` y los helpers de carga de `effectdata/100` con sus productores de datos.
- El render de estos subtipos sigue pendiente; aquí se estudió update/IA, no draw.

Esta rama completa la identificación de los cuatro despachos concretos creados por el parser, pero el update global `b0/l.g()` sigue abierto por las demás entidades y managers.


## Follow-up from Section 25 — damage/HP path traced

The former pending item “seguir `b0/e.z(...)` hasta el cálculo de daño y la actualización de HP” is now traced at the client level in [Section 25 evidence](evidence/section-25/damage-and-hp-resolution-smali.md) and baseline §460.

Key closure: `b0/e.z(JJZZ)` is an application sink, not the damage formula; inbound outer -10/-11, -60, and -95 paths supply deltas or new-HP values, and animation actors may defer application until impact. Outer -95 modes 3/5 write mob current HP directly. The remaining unresolved work is server-side semantics, full special-actor mode coverage, and the effect/render chain; this does not close the other pending bullets in this document.


## Follow-up from Section 26 — projectile/effect runtime chain traced

The pending item to follow `Lm/n.c(...)` and the 0x46/0x66/0xA7 effects through their update/render classes is traced in [Section 26 evidence](evidence/section-26/projectile-and-effect-render-smali.md) and baseline §461.

The key distinction is now explicit: `m/n` is a moving projectile that may apply stored damage through `b0/e.z` on impact; `m/o` is a timed sprite effect that draws descriptors from `b0/l.y1` and does not itself mutate HP. The world update/draw loops are `b0/l.g()` and `b0/l.d(La0/b;)`. Asset-loader and descriptor-content questions remain separate.


## Follow-up from Section 27 — outer -4 / outer -112 dispatch clarified

[Section 27 evidence](evidence/section-27/mixed-target-outer-minus4.md) corrects the working classification: the mixed mob/player `L0/M0` target-list event is inbound outer -4. Outer -112 is a separate mode-0/mode-1/boolean handler and does not populate those arrays. The local -4/+0x43 sender branch in `b0/e.u0()` requires both target vectors, while the method constructs one or the other; no other -4 sender was found.


## Follow-up from Section 28 — special actor damage arrays traced

[Section 28 evidence](evidence/section-28/special-multitarget-actor-modes.md) maps the array-bearing modes for outer 0x65/0x66 and the `b0/x` / `b0/s` consumers. These paths resolve player IDs plus long amounts, store them on actor controllers, and later call `b0/e.z` at animation-state gates. Non-array transitions and semantic mode names remain open; the observed `b0/s.l1` target/amount producer is outer 0x33.


## Follow-up from Section 29 — non-array modes and effectdata/100 traced

[Section 29 evidence](evidence/section-29/special-actor-transitions-effectdata100.md) maps the principal non-array transitions of the 0x65/0x66 controllers and the effectdata/100 consumer: outer 0x65 mode 6 initializes `b0/d.W0` (`m/f`), and `b0/d.v()` draws it. The outer 0x65 mode-4 null-array exception is also recorded. Semantic mode names and broader asset contents remain open.
