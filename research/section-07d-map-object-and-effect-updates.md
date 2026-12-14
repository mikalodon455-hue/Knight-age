# Sección 07D — Actualización de objetos del mapa y efectos Z: Z/z.O0, Z/u.O0 y Z/m.i

## Contexto en el ciclo global

En `b0/l.g()`:
- `b0/l.H1` contiene objetos de mapa; el update global llama virtualmente a `O0()`.
- `b0/l.E1` contiene efectos `Z/m`; el update global llama a `i()`.

El tipo 4 de objeto leído por `a0/a.g` crea `Z/u`, que extiende `Z/z`. Los demás objetos aceptados se crean como `Z/z`.

---

## 1. Z/z.O0() — update de objeto base de mapa

Archivo `smali/Z/z.smali`, líneas aproximadas 273–841.

### 1.1 Temporizador especial de plantilla 0x33

- Lee el ID de plantilla `k5.a`.
- Si vale `0x33` (51), usa `q5` como marca temporal.
- Cada 1000 ms reduce `p5`; al quedar negativo lo fija en 0.

### 1.2 Actualización del estado base

- Si el flag heredado `S0` está activo, llama a `b0/e.d1()`.
- Si el objeto no tiene animación `k2`, consulta el jugador principal:
  - nivel/campo `A` dentro del intervalo 9–10;
  - un byte de `k0.b` comparado contra la tabla `[-1,9,9,10,10,11,11]);
  - estado de `q0`.
- Según esas condiciones selecciona una animación de `b0/l.y1` (índices observados 57, 62 y 98) y reinicia `j2`.
- Delega en `b0/e.O0()` mediante la llamada base, por lo que también ejecuta el update de entidad/estado de `b0/e`.

### 1.3 Regla especial del mapa 0x33

Si el ID actual del mapa `b0/J.q` es 51:
- orienta el objeto hacia el jugador principal según X;
- para IDs de plantilla pares, alterna el frame `g0` entre 0 y 1.

Conclusión: `Z/z.O0` no es solo un contador de objeto estático; aplica una animación condicionada por plantilla, estado del jugador y mapa, y luego actualiza la base `b0/e`.

---

## 2. Z/u.O0() — objeto interactivo tipo 4

Archivo `smali/Z/u.smali`, líneas aproximadas 144–985. `Z/u` extiende `Z/z` e implementa callbacks de control.

### 2.1 Estado de diálogo y temporizador

- Copia el flag estático `Z/u.L5` a `D5.k` para activar/desactivar el diálogo `Z/G`.
- Usa `H5` y `G5` para reducir un contador una vez por segundo.
- Si el objeto no está en modo `A5`, el progreso `w5` sigue por debajo de `y5` y el contador llega a 0, activa `I5`.
- Si `A5` está activo y vence el contador, limpia `A5` y vuelve a activar `I5`.

### 2.2 Envío de acción al servidor

Cuando `I5` está activo:
- incrementa `J5` por tick;
- al llegar a 20, crea paquete `LY/a(-0x22)` (opcode firmado -34);
- escribe un byte `2`;
- envía por `Lg0/b`;
- reinicia `J5` e `I5`.

Es un envío distinto del callback de botón descrito abajo.

### 2.3 Mensaje/progreso del diálogo

Cuando se activa `E5`:
- consume el flag para que la preparación ocurra una vez;
- según `G5`, `w5/y5`, `A5` y `F5`, construye cadenas de progreso o usa constantes de `LZ/Y`;
- resuelve una cadena de estado mediante `LM/a.t(G5)`;
- coloca/actualiza el diálogo `D5` con `Z/G.d(String[],x,y)`.

Si el objeto alcanza el umbral de progreso y no está en el modo alternativo, actualiza el texto del diálogo con los valores actuales de `w5/y5`.

### 2.4 Movimiento/animación del objeto

Cuando `F5` está activo:
- activa el estado del diálogo;
- calcula posición de un efecto a partir de arrays `B5/C5` y de `h0/h.a[v5]`;
- crea efecto `0x62` mediante `Lm/o.c(...)`;
- decrementa `w5`;
- cada dos frames actualiza un contador de `h0/c`;
- al llegar a `x5`, ajusta flags `E5/F5` y el diálogo.

Al final llama a `super.O0()` (`Z/z.O0`), que a su vez ejecuta el update base de entidad.

### 2.5 Callback e(int,Object)

- Para evento 1, llama a `La0/b.X(1)`: opcode firmado `-34` con byte 1.
- Este callback es independiente del envío opcode `-34` + byte 2 que dispara el temporizador `J5`.

**Hecho comprobado:** el objeto tipo 4 tiene al menos dos etapas de comunicación cliente-servidor con el mismo opcode y distinto byte de payload (1 y 2). El significado de negocio de esas dos etapas no se asigna sin seguir el handler del servidor.

---

## 3. Z/m.i() — update de efecto/objeto móvil

Archivo `smali/Z/m.smali`, líneas aproximadas 1143–1530.

### 3.1 Retirada al completar movimiento

- Si `j == 2` y las coordenadas actuales `a/b` ya son iguales a las finales `c/d`:
  - elimina el objeto de `b0/l.E1`;
  - comprueba si el jugador principal tiene `J0` apuntando a este mismo objeto;
  - si coincide, limpia `J0`;
  - retorna.

### 3.2 Interpolación de coordenadas

Si `j > 0`:
- si `e == 0`, fija X actual `a` al destino `c`;
- si `f == 0`, fija Y actual `b` al destino `d`;
- si X no coincide, suma `e` y limita el resultado para no sobrepasar `c`;
- si Y no coincide, suma `f` y limita el resultado para no sobrepasar `d`.

Si `j <= 0`:
- reduce `j` en 4;
- cuando baja de -12, desplaza Y 12 px y fija `j=1`.

### 3.3 Efecto periódico adicional

- Llama a `e()`; devuelve true cuando la configuración `i.b` del efecto vale `0x16`.
- Si está activo, incrementa `u/v`; `v` vuelve a 0 al alcanzar 40 y `u` se reinicia al llegar a `p`.
- Cada 10 pasos, y si `Lf0/a.r()` no suprime efectos, crea un efecto `0x72` en `(a-5,b-30)` mediante `Lm/o.c(...)`.

La clase `Z/m` también contiene la configuración `Z/q` del efecto, recursos y rutinas de dibujo; aquí se documenta solo su actualización.

---

## 4. Colecciones y efectos de red

| Ruta | Colección/campo | Efecto |
|---|---|---|
| `a0/a.g` tipo 4 | `b0/l.H1` | agrega `Z/u` |
| `a0/a.g` otros tipos aceptados | `b0/l.H1` | agrega `Z/z` |
| `b0/l.g` | `H1` | llama `O0()` virtual |
| `Z/u.e(1)` | — | opcode -34, byte 1 |
| `Z/u.O0()` | — | opcode -34, byte 2 al vencer `J5` |
| `a0/a.g` efectos | `b0/l.E1` | agrega `Z/m` |
| `b0/l.g` | `E1` | llama `Z/m.i()` |
| `Z/m.i()` | `E1` | elimina el efecto al completar la condición de llegada |

---

## 5. Límites y pendientes

1. El objeto `Z/u` tiene dos etapas de opcode -34 (bytes 1 y 2), pero el significado remoto de cada etapa requiere estudiar el handler del servidor.
2. La tabla `h0/h.a` y los arrays `B5/C5` controlan parte del movimiento/animación; no se asigna nombre a sus entradas sin rastrear sus productores.
3. `Z/z.O0` solo tiene una regla explícita para plantilla/mapa 0x33 en este método; otros tipos de plantilla pueden tener reglas en draw o callbacks.
4. `Z/m.i` actualiza interpolación y efectos; su dibujo y la configuración completa `Z/q` quedan fuera de este bloque.
5. No se estudió aún `b0/l.d(La0/b;)` ni el renderer de `Z/z`, `Z/u` y `Z/m`.

Este bloque cierra el análisis de update de las clases `Z/z`, `Z/u` y `Z/m` consumidas por el update global, pero no cierra Sección 07.
