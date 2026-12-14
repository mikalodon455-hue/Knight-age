# Sección 07B — Actualización base de mobs: b0/u.D()

## Estado y alcance

**Función raíz:** `b0/u.D()V`, `smali/b0/u.smali`, aproximadamente líneas 1606–4593.

La función es el update por tick de un mob de clase base `b0/u`. El update global `b0/l.g()` recorre `b0/l.G1` y llama virtualmente a `D()`; por tanto, el objeto real puede ejecutar una sobrescritura de subclase en lugar de este método base.

Este documento cubre el comportamiento de `b0/u.D()` y sus helpers de IA/animación. Las sobrescrituras de `b0/a`, `b0/c`, `b0/d` y `b0/x` se registran como ramas dinámicas que requieren sus propios análisis completos.

---

## 1. Campos y estado de mob observados

| Campo | Uso observado |
|---|---|
| `C` | tipo/ID de mob; indexa `r0` y recursos `Mob/<C>` |
| `w` | índice/ID de instancia usado también para temporización |
| `h/i` | HP actual y máximo |
| `j/k` | posición X/Y del mob |
| `n` | estado principal de IA/movimiento (1–7 en el switch) |
| `o` | contador/velocidad auxiliar de movimiento |
| `p` | contador de animación/acción |
| `q` | variante/modo de animación |
| `s` | umbral de desplazamiento/acción |
| `v` | temporizador de estado |
| `T/S` | frame/índice de animación |
| `D/k0/m0` | referencias a entidades usadas como objetivo/atacante/actor relacionado; la semántica exacta de cada una depende de sus escritores |
| `K` | guarda que detiene el update |
| `A` | flag de reinicio/duplicado |
| `d/e` | flag y temporizador de efecto |
| `g` | ID de efecto periódico |
| `o0/p0` | flags de efectos periódicos |
| `x/y/z` | flags de comportamiento/estado |
| `Y` | flag que participa en secuencias de acción |

La tabla no asigna nombres de dominio no demostrados a campos ofuscados.

---

## 2. Flujo completo de D()

### 2.1 Guardas y preparación

1. Si `K` está activo, retorna inmediatamente.
2. Llama a `e()` para cargar/preparar las tablas de animación del tipo de mob cuando corresponda.
3. Ejecuta efectos periódicos:
   - `o0`: cada cinco frames genera el efecto `0x71` en la posición del mob;
   - `p0`: cada diez frames crea un `Lm/e` de tipo `0x29`;
   - `g != 0`: cada cinco frames crea el efecto cuyo ID está en `g`, a la altura aproximada `k+24`;
   - `d`: mantiene el efecto `0x71` y reduce el temporizador `e`; al vencer, limpia el flag.
4. Si el cliente no está en el modo global que suprime este trabajo, el mob no está en estados 0/1 y vence el intervalo derivado de `2*w+15`, revisa jugadores visibles en `b0/l.D1`. Cuando detecta jugadores en una animación/flag de ataque concreta (`H2` y `g0 == 32`), crea entidades/efectos temporales en sus coordenadas y en la posición del mob.
5. Comprueba configuración, target y estado de actividad antes de entrar al switch principal.

Los efectos se crean mediante helpers locales `Lm/e`, `Lm/n.c(...)` y `Lm/o.c(...)`; no son paquetes de red por sí mismos.

### 2.2 Switch de IA n

El packed-switch tiene base 1 y cubre los estados 1–7:

| `n` | Rama | Comportamiento observado |
|---:|---|---|
| 1 | `:pswitch_6` | reinicia flags auxiliares, actualiza desplazamiento/animación y posición; puede eliminar una instancia duplicada y restaurar valores de configuración |
| 2 | `:pswitch_5` | selecciona/actualiza una animación mediante `i(array)` y evalúa condiciones de objetivo/estado |
| 3 | `:pswitch_4` | cuando no hay flags que bloqueen la acción, llama a `F()` (rutina de ataque) |
| 4 | `:pswitch_3` | incrementa temporizador y desplazamiento; al superar un umbral cambia a estado 5 |
| 5 | `:pswitch_2` | cuando las guardas lo permiten, llama a `G()` (rutina de movimiento/IA) |
| 6 | `:pswitch_1` | incrementa contadores de desplazamiento; al alcanzar `s`, transiciona a estado 5 |
| 7 | `:pswitch_0` | mantiene una animación temporizada, reduce `v` y al vencer decide si vuelve a estado neutral o continúa según objetivo/flags |

El método `B()` puede colocar `n=7` con `v=4` cuando el mob recibe una condición de impacto y tiene HP; por eso el estado 7 participa en una reacción temporizada. No se asigna un nombre como “aturdido” o “muerte” sin revisar todos los escritores.

---

## 3. Helpers directos

### 3.1 e() — cargar tablas de animación

- Consulta el flag de carga y el registro de configuración del tipo `C`.
- Cuando corresponde, recupera desde `La0/a.f` seis arrays de animación/acción y los asigna a `Z/a0/b0/c0/d0/e0`.
- La selección depende de la configuración de tipo `Z/x` y del resultado de `t()`.
- No genera el movimiento por sí sola; prepara las secuencias que consumen `D/F/G`.

### 3.2 i(int[]) — avanzar frame de animación

- Recibe un array de frames.
- Usa `S` como índice, toma el valor actual y lo guarda en `T`.
- Incrementa el índice y lo reinicia cuando supera la longitud.
- Es el helper común para seleccionar el frame que dibuja el mob.

### 3.3 F() — secuencia de ataque

- Selecciona la tabla de frames según la variante `q` (por ejemplo `c0/d0`).
- Avanza `S/T` con `i(array)`.
- Usa referencias de objetivo `D` o `m0` para calcular posición, dirección y distancia del ataque.
- Controla el contador `p` y el flag `Y`.
- Cuando la secuencia alcanza su etapa de impacto, llama a la rutina de acción de la entidad objetivo o crea un efecto `Lm/n.c(...)`.
- Ajusta orientación y reinicia contadores para la siguiente acción.
- Incluye una rama especial para ciertas combinaciones de tipo/estado/mapa, que puede activar el timer global `b0/l.m3`.

Es la rutina de ataque consumida por el estado `n=3).

### 3.4 G() — movimiento/IA del mob

- Si `l0` está activo, prepara movimiento hacia la entidad asociada y puede establecer `n=1`.
- Si flags de estado impiden el movimiento, retorna.
- Consulta el tipo de comportamiento de `r0[C]` (registro `Z/x`) y aplica distintas rutas.
- Calcula dirección y desplazamiento a partir de las coordenadas del objetivo y del mob.
- Usa `b0/J.p(...)` y `b0/J.q(...)` para comprobar colisiones/propiedades del mapa.
- Cambia `j/k`, `o/p`, dirección y estado `n` según distancia, obstáculos y temporizadores.
- Selecciona la animación con `i(array)`.
- Puede pasar a estado 2, 4 o 5 según el resultado de la ruta.

Es la rutina de movimiento/chase consumida por el estado `n=5).

### 3.5 H() — efectos especiales

Según el campo `X`, genera efectos en intervalos distintos:
- valor 0: efecto `0x72` con intervalo largo;
- valor 1: efecto `0x84` con intervalo corto;
- valor 2: efecto `0x83` con otro intervalo.

No cambia por sí sola el estado principal de IA.

### 3.6 B() — reacción a impacto

- Comprueba HP actual y estados `n`.
- Si el mob tiene HP y no está en los estados protegidos, establece `n=7` y un temporizador corto `v=4`.
- Si la configuración lo requiere y el atacante está cerca, ajusta la posición horizontal.
- Es una transición externa al estado temporizado 7.

### 3.7 o(), p(), q(), r(), s(), t(), u()

- `o()`: devuelve la configuración `Z/x` indexada por `C`.
- `p()`: verdadero para tipos `C >= 73`, excepto 76.
- `q()`: verdadero para tipo `C == 76`.
- `s()`: verdadero para el conjunto observado `58–65, 67, 68`.
- `t()`: comprueba una variante de configuración de animación (`Lm/f.g == 2`).
- `u()`: comprueba que exista configuración y que el mob no esté en estado 0.
- `r()`: comprueba visibilidad/posición dentro del área de juego y que los datos necesarios estén disponibles.

Estas funciones clasifican tipos y condiciones; no deben interpretarse como nombres de mobs.

---

## 4. Despacho dinámico: subclases de mob

El parser `a0/a.g` no crea siempre `b0/u`. Según el tipo `C` y un booleano del registro, crea:

| Condición del paquete | Clase concreta |
|---|---|
| `C == 0x46` (70) | `b0/d` |
| `C == 0x47` (71) | `b0/a` |
| `C == 0x48` (72) | `b0/c` |
| booleano especial true, fuera de los anteriores | `b0/x` |
| resto | `b0/u` |

El update global llama virtualmente a `D()` sobre cada objeto de `G1`, por lo que:

- `b0/a.D()`, `b0/c.D()` y `b0/d.D()` sobrescriben el método base y no llaman a `b0/u.D()` en el cuerpo observado.
- `b0/x.D()` añade lógica propia y después sí invoca `b0/u.D()`.

También sobrescriben `F()` y/o `G()`; por eso el mismo estado puede ejecutar un comportamiento distinto según la clase concreta.

**Consecuencia:** estudiar únicamente `b0/u.D()` no equivale a estudiar todos los mobs del juego. Las cuatro sobrescrituras son dependencias necesarias para cerrar el árbol del update de mobs.

---

## 5. Relación con el update global

`b0/l.g()` itera `b0/l.G1` y ejecuta `D()` para cada elemento. El despacho dinámico decide entre `b0/u.D` y las sobrescrituras.

El orden global observado es:
1. preparar estado/efectos de mundo;
2. actualizar entidades de jugador;
3. iterar mobs `G1` y ejecutar `D()`;
4. actualizar objetos `H1`;
5. actualizar efectos `E1` y partículas.

La función `D()` no dibuja el mob; el render queda en las funciones `d(La0/b;)` de las clases correspondientes.

---

## 6. Pendientes para cerrar esta rama

1. Estudiar íntegramente `b0/a.D()`, `b0/c.D()`, `b0/d.D()` y `b0/x.D()`, junto con sus sobrescrituras `F/G`.
2. Seguir el origen de las referencias `D/k0/m0` y confirmar qué entidad representa cada una.
3. Seguir el productor de los registros `Z/x` y de los arrays de animación `La0/a.f`.
4. Seguir los efectos creados por `Lm/n.c` y `Lm/o.c` hasta su update/render.
5. Estudiar `Z/z.O0()`, `Z/m.i()` y los managers `Lm/e`, `Lm/d` que también actualiza `b0/l.g()`.

La rama base queda reconstruida, pero **la actualización de mobs no se declara completa** hasta documentar las sobrescrituras concretas.
