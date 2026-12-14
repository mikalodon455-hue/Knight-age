# Sección 07A — Actualización de entidad/personaje: b0/e.O0()

## Estado y alcance

**Función raíz:** `b0/e.O0()V`, `smali/b0/e.smali`, líneas aproximadas 10796–15781.

Es la actualización por tick de una entidad de personaje `b0/e`. El método se utiliza para el jugador local y para entidades de jugador remotas; las rutas de sincronización de red están protegidas por flags del objeto, entre ellos `f0`. La función combina timers/estados, movimiento, selección de objetivo, secuencias de habilidad y animaciones.

Esta función es una dependencia directa del update global `b0/l.g()`. No debe confundirse con `b0/u.D()`, que actualiza la subclase de mobs.

---

## 1. Modelo de estado de la entidad

Campos que el método consulta/modifica repetidamente:

| Campo | Uso observado |
|---|---|
| `p/q` | posición X/Y |
| `r/s` | componentes de velocidad/desplazamiento |
| `x` | dirección/orientación |
| `w` | estado principal de movimiento/acción |
| `t/u` | contadores y temporizadores de acción |
| `g0` | frame/índice de animación |
| `N1` | destino/waypoint de movimiento |
| `o0` | colección asociada a ruta/objetos temporales |
| `B2` | descriptor de habilidad/acción activa |
| `C2` | secuencia de animación seleccionada para la acción |
| `D2` | registros de objetivos/impactos de una acción |
| `E0` | referencia a objetivo tipo actor/mob |
| `H0` | referencia a objeto de mapa |
| `I0` | referencia a jugador/entidad de jugador |
| `J0` | referencia a otra categoría de objetivo/efecto |
| `f0` | flag que separa rutas de entidad local y no local; las emisiones de red se condicionan con él |
| `U1/M2` | flags de estado especial que pueden detener el update normal |

Los nombres de campos están ofuscados; la tabla describe su uso por los consumidores de esta función, no nombres de dominio inventados.

---

## 2. Esqueleto completo de O0()

El método se puede dividir en seis fases:

1. **Guardas tempranas:** estados terminales/especiales, timers de muerte/teletransporte y condiciones que detienen la actualización normal.
2. **Objetos asociados:** actualiza el objeto `k` asociado, conserva posiciones previas y corrige límites.
3. **Estados temporizados:** avanza contadores de efectos, estados visuales y flags temporales.
4. **Habilidades:** mantiene `B2/C2/D2`, actualiza la animación activa, procesa impactos y termina secuencias.
5. **Movimiento dirigido:** procesa `N1` y la ruta, y llama al helper de selección de objetivo `t0()` cuando corresponde.
6. **Despacho de estado `w`:** delega el movimiento/acción a una de las rutinas específicas descritas abajo.

El método tiene múltiples rutas de salida temprana; por eso no todos los subsistemas se ejecutan en todos los ticks.

### 2.1 Guardas y temporizadores

- Un contador `C4` limita una transición especial; al vencer, cambia el estado de animación y termina el tick.
- `U1` y `M2` son guardas de estado especial: si están activos, el método retorna sin procesar el flujo normal.
- Si existe el objeto asociado `k`, se actualiza en una frecuencia reducida, se orienta respecto al personaje y se limita a los bordes del mapa.
- Si el personaje local no está muerto ni en ciertos estados (`w=14/5)), actualiza/sincroniza la posición previa mediante `J0(p,q)`.
- `S1`, `Q3`, `K1` y otros contadores se reducen o vencen según su temporización.
- Flags `N3/K3/L3/B3/C3` crean/actualizan efectos visuales, texto o estados temporales en coordenadas del personaje.
- Cuando un efecto se vence, se limpian sus referencias o se vuelve a un estado normal.

No se atribuye significado exacto a cada flag sin seguir todos sus escritores; sí queda documentado que la función los usa como timers/estados visuales.

### 2.2 Secuencias de habilidad

La función mantiene el descriptor `B2`, la animación `C2`, contadores `G2/H2/I2` y la colección `D2`. Según el estado de la secuencia:

- comprueba si el objetivo sigue disponible;
- actualiza el frame actual;
- calcula orientación y posición del efecto;
- crea/actualiza efectos visuales o proyectiles;
- procesa impactos y objetivos asociados;
- finaliza la secuencia mediante `u0()` cuando se agotan los frames.

El helper `e1()` es el actualizador central de la secuencia de habilidad; se detalla en la sección 4.

### 2.3 Movimiento dirigido y objetivos

Cuando hay un destino `N1` o una ruta pendiente, O0 actualiza el movimiento, calcula la siguiente posición y recurre a `t0()` para revisar/seleccionar objetivos según el modo activo.

Los métodos `J0(short,short)` y `F0(int,int)` preparan destinos:
- `J0` establece el destino `u/v`, pone `w=5` y reinicia contadores de movimiento;
- `F0` limpia la ruta anterior y puede poner `w=16` para el desplazamiento especial a coordenadas.

### 2.4 Despacho del estado principal w

La tabla packed-switch usa base 1. El estado `w` elige:

| `w` | Rama | Comportamiento observado |
|---:|---|---|
| 1 | `W0()` | comportamiento temporizado/scripted; incluye rama especial de mapa 50 que emite un texto al vencer el contador |
| 2 | `V0()` | desplazamiento horizontal, velocidad, colisión con tiles y sincronización de posición |
| 3 | `U0()` | movimiento vertical/diagonal con gravedad, velocidad y comprobaciones de colisión |
| 4 | `R0()` | física base/caída y aterrizaje; es el estado asignado por el finalizador de entrada al mundo |
| 5 | `Q0()` | aproximación a un destino `u/v`, corrección de velocidad y transición al llegar |
| 6 | inline | espera/transición temporizada; actualiza frame o vuelve a estado neutral cuando vence el contador |
| 7–8 | rama vacía | no se ejecuta helper de estado en esta tabla |
| 9 | `P0()` | movimiento/impulso vertical temporizado; al completar cambia a otro estado y actualiza objetos asociados |
| 10 | `S0()` | movimiento especial con componentes horizontal/vertical, colisión y efecto al terminar |
| 11 | rama vacía | sin helper en esta tabla |
| 12 | `f1()` | movimiento especial con velocidad, gravedad/colisión y corrección de posición |
| 13 | rama vacía | sin helper en esta tabla |
| 14 | inline | contador y ciclo de animación temporizada |
| 15 | rama vacía | sin helper en esta tabla |
| 16 | `c1()` | procesa la cola/array `D2` de acciones/objetivos asociados |

No se renombran los estados como “caminar”, “saltar” o “muerte” sin un mapeo inequívoco de todos sus escritores. La tabla describe el comportamiento que se observa en las rutinas.

---

## 3. Helpers de movimiento y estado

### 3.1 W0() — estado 1

- Avanza contadores `t` y `g0` para una secuencia temporizada.
- Llama a helpers de actualización de animación y de objetos asociados.
- Tiene una rama especial cuando el mapa actual es 50 y el flag de entidad local está activo: consulta otra entidad y, al vencer el intervalo, emite el texto UTF observado `Cắc cùm cum`.
- Es un comportamiento programado/temporizado; no se interpreta como movimiento ordinario.

### 3.2 V0() — estado 2

- Modifica X usando dirección/velocidad.
- Consulta flags de tiles y límites del mapa para evitar atravesar obstáculos.
- Si hay colisión, corrige coordenada y estado.
- Para entidad local, sincroniza la posición cuando corresponde.
- Es un estado de desplazamiento lateral con comprobación de colisión.

### 3.3 U0() — estado 3

- Actualiza posición vertical y horizontal a partir de velocidades.
- Aplica gravedad/variación de velocidad.
- Comprueba colisión con el grid y corrige el movimiento.
- Cambia de estado al aterrizar o al alcanzar una condición de borde.

### 3.4 R0() — estado 4

- Rutina física usada por el estado asignado durante la entrada al mundo.
- Actualiza posición con la velocidad actual.
- Comprueba suelo/obstáculos usando `b0/J` y aplica correcciones.
- Controla el aterrizaje y la transición a un estado estable.
- Cuando el objeto es local, las correcciones relevantes pueden producir sincronización de posición.

### 3.5 Q0() — estado 5

- Usa `u/v` como destino.
- Calcula el desplazamiento restante y aplica movimiento suavizado.
- Comprueba colisión con el mapa.
- Al llegar al destino, cambia el estado y puede llamar a `b0/l.B0()`/helpers de finalización.
- Es la rutina asociada al movimiento dirigido a coordenadas.

### 3.6 P0() — estado 9

- Actualiza un impulso/desplazamiento vertical mediante `C1` y contadores de animación.
- Cuando termina, cambia a otro estado y actualiza entidades/objetos asociados.
- No se asigna un nombre semántico más concreto.

### 3.7 S0() — estado 10

- Actualiza desplazamiento horizontal/vertical y orientación.
- Consulta colisiones y flags del grid.
- Al terminar puede crear un efecto de tipo `0x6F` y sincronizar la posición si la entidad es local.
- Es un estado de movimiento especial, distinto del desplazamiento lateral ordinario.

### 3.8 f1() — estado 12

- Avanza un movimiento especial con temporizador y velocidad.
- Realiza comprobaciones de pared/suelo y corrige coordenadas.
- Cambia de estado al finalizar la secuencia.

### 3.9 c1() — estado 16

- Recorre `D2`, una colección de registros asociados a acciones/objetivos.
- Actualiza cada registro y sus entidades relacionadas.
- Usa `b0/l.K0(x,y,direction)` para aplicar la acción/posición asociada.
- Elimina o termina entradas que completaron su secuencia.

### 3.10 Estados inline 6 y 14

- Estado 6: espera o transición condicionada por un contador/byte de `F2`; puede reiniciar el frame.
- Estado 14: incrementa el contador y cicla el frame de animación en un intervalo fijo.

---

## 4. Subfunciones de habilidad y objetivos

### 4.1 G0(LZ/M;I) — iniciar/validar una acción de habilidad

Archivo `b0/e.smali`, aproximadamente líneas 8282–9595.

- Recibe un descriptor de habilidad `LZ/M` y un entero auxiliar.
- Valida estado del personaje, habilidad, disponibilidad y objetivo.
- Usa categorías/IDs de habilidad para aplicar rutas específicas.
- En ciertos tipos envía `La0/b.C0(byte)`, que construye un paquete con opcode `-45` y un byte de estado.
- Crea/actualiza efectos locales para categorías de habilidad concretas.
- Selecciona la secuencia de animación mediante `v0(LZ/M;I)`.
- Actualiza campos `B2/C2` y flags que luego consume `e1()`.

### 4.2 v0(LZ/M;I) — seleccionar animación

- Consulta tablas de animaciones de `b0/l`.
- Usa el ID de habilidad y flags del personaje para elegir una secuencia `LZ/L`.
- Algunas familias seleccionan una variante aleatoria dentro de un rango.
- Guarda la secuencia elegida en `C2`; no ejecuta por sí sola el ciclo completo.

### 4.3 e1() — avanzar animación/impactos de habilidad

Archivo `b0/e.smali`, aproximadamente líneas 29261–30688.

- Lee el descriptor activo `B2` y la secuencia `C2`.
- Avanza frames/etapas de la habilidad.
- Usa los datos de `LZ/L` y recursos de `b0/l.y1`.
- Calcula dirección/posición respecto al objetivo.
- Crea o actualiza efectos `LZ/b`/`LZ/E` y registros de impacto.
- Cuando la secuencia termina o el objetivo deja de ser válido, llama a `u0()`.

### 4.4 u0() — construir/cerrar objetivos de una acción

Archivo `b0/e.smali`, aproximadamente líneas 43918–45090.

- Recorre referencias de objetivos `E0/H0/I0/J0` y construye `D2`.
- Cada entrada de `D2` conserva la información necesaria para procesar impactos/objetivos relacionados.
- En la ruta de entidad local envía paquetes de listas/IDs:
  - opcode positivo `0x36` (54 decimal) para una lista de IDs;
  - opcode firmado `-0x3C` (-60) para otra variante de IDs.
- En la ruta no local actualiza la estructura local sin emitir esos paquetes.
- Marca el estado de cierre de la acción.

### 4.5 I0() — audio/efectos de habilidad

- Consulta el descriptor de acción y el frame actual.
- Inicializa/reproduce sonidos cuando la categoría de habilidad lo requiere.
- Usa los helpers de audio `h0/c` y `LM/a.K`.
- Actualiza contadores para no reproducir el mismo sonido en cada frame.

### 4.6 t0() — búsqueda/selección automática de objetivo

Archivo `b0/e.smali`, aproximadamente líneas 40786–43916.

- Está condicionado por el flag estático `d5` y por el estado de la acción actual.
- Obtiene el jugador principal mediante `a0()`.
- Revisa objetivos actuales y limpia referencias que dejaron de ser válidas.
- Busca candidatos en colecciones de objetos del mapa y jugadores remotos.
- Usa límites de pantalla/viewport, diferencias de X/Y y distancia tipo `max(abs(dx),abs(dy))`.
- Aplica rangos más estrechos a ciertos tipos de objeto (por ejemplo, tipo 6).
- Selecciona el candidato más cercano por categoría y llama a `u(int)` para limpiar las referencias incompatibles.

Las referencias se separan por categoría:
- `E0`: actor/mob;
- `H0`: objeto de mapa;
- `I0`: jugador;
- `J0`: otra referencia de objetivo/efecto.

`u(int)` conserva una categoría y limpia las otras. El helper `O()` devuelve un trigger `Z/X` dentro del área del personaje cuando no hay un diálogo activo que lo bloquee.

### 4.7 Movimiento a coordenadas y limpieza

- `J0(short,short)`: prepara un destino en `u/v`, pone `w=5`, limpia contadores y estado previo.
- `F0(int,int)`: limpia la ruta anterior y prepara movimiento especial con `w=16`.
- `K0()`: pone `w=6` y limpia velocidades/contadores.
- `L0()`: limpia la acción/habilidad y referencias de objetivo, además de reiniciar un estado de UI.
- `N0()`: avanza la colección `V3` de efectos `Lm/e`.
- `D0(short,short,byte)`: establece una posición/destino auxiliar y activa un flag de movimiento.
- `E0(String,short,short,short)`: configura un texto/bocadillo y su ubicación.
- `B0()`: examina piezas/objetos asociados y configura flags especiales que afectan movimiento/estado.

---

## 5. Relación con el update global

`b0/l.g()` llama a `b0/e.O0()` para el jugador principal y para las entidades de jugador de la colección `D1`. El método O0 no es el update de mobs: los mobs se actualizan por `b0/u.D()`.

El update de personaje ocurre dentro del ciclo general:
1. `b0/l.g()` decide si hay auto-acción/objetivo.
2. `b0/e.O0()` procesa estado, movimiento, habilidades y objetivos.
3. Las rutinas de estado actualizan posición/colisión.
4. Los helpers de habilidad avanzan animación y objetivos.
5. El ciclo global continúa con mobs, objetos de mapa, efectos y cámara.

---

## 6. Paquetes y efectos observados

| Acción | Paquete/efecto |
|---|---|
| sincronizar posición | `La0/b.i()`, opcode `-7`, payload de coordenadas/estado |
| comunicar estado/categoría de habilidad | `La0/b.C0(byte)`, opcode `-45`, un byte |
| enviar lista de IDs de objetivos | opcode `0x36` |
| enviar variante de lista de IDs | opcode `-0x3C` |
| iniciar efectos visuales | objetos `Lm/e`, `LZ/b`, `LZ/E` y registros `D2` |
| sonido | `h0/c` / `LM/a.K` |

Los opcodes se describen por el valor observado; no se les asigna nombre de protocolo no demostrado.

---

## 7. Incógnitas y siguientes subfunciones

1. Los nombres semánticos exactos de cada estado `w` requieren seguir todos los escritores y consumidores, no solo el update.
2. Los bits/IDs de las familias de habilidad requieren estudiar sus tablas de recursos y el renderer.
3. `b0/e.t0()` selecciona objetivos, pero los criterios completos de cada categoría deben contrastarse con el input handler y el update global.
4. La función `b0/e.O0()` es solo la actualización de entidades de personaje; no cubre el comportamiento de mobs `b0/u.D()`.
5. Las subrutinas de render `b0/e.d(...)` y `b0/l.d(...)` quedan fuera de este bloque de update.

Este documento cubre el flujo de `O0()` y las subfunciones de estado/habilidad que determinan su comportamiento. La Sección 07 sigue abierta hasta terminar `b0/u.D()`, los objetos/efectos y el resto de dependencias del update global `b0/l.g()`.
