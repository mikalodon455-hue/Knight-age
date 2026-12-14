# Sección 07F — Secuencias de efectos asociados: m/e.e()

## Contexto en el update global

El ciclo `b0/l.g()` recorre `m/c.a`, una `Vector` de instancias `m/e`, y llama a `e()` en cada una.

- `m/c.a(Lm/e;)` agrega una instancia.
- `m/c.b(La0/b;III)` recorre la misma colección para dibujar.
- `m/e` es un efecto animado configurable, que puede estar asociado a una entidad `b0/e` o a coordenadas del mundo.
- No es el manager ambiental `m/a`, ni las listas polimórficas `m/d`.

**Función raíz:** `m/e.e()V`, `smali/m/e.smali`, aprox. líneas 1336–2482.

---

## 1. Modelo de datos

| Campo | Uso observado |
|---|---|
| `a` | ID/tipo de efecto |
| `b` | modo de actualización |
| `c/d` | parámetros de frame/estado |
| `e` | flag de finalización/estado |
| `f` | entidad propietaria/asociada `b0/e`, puede ser null |
| `g` | índice de frame |
| `h` | frame/valor actual |
| `i/j` | coordenadas |
| `k/l` | cantidad/intervalo de repetición |
| `m` | contador de temporización |
| `n` | flag de reproducción/visibilidad |
| `o/p` | parámetros finales de rango/cantidad |
| `q` | variante aleatoria/seleccionada |
| `r` | contador largo |
| `s/t/u/v/w` | arrays de secuencia para efectos especiales |
| `x` | flag de inicialización |
| `y` | tabla de frames en shorts |

La configuración externa es `m/f`, que contiene:
- sprite `Ld0/a`;
- arrays de frames `m/k[]` y `H/b[]`;
- tablas de offsets/frames;
- dimensiones y parámetros de animación.

---

## 2. Creación, carga y registro

### 2.1 Constructor con coordenadas

`m/e(int,int,int,int,int,int)`:
- guarda el ID del efecto y sus parámetros de posición/rango/repetición;
- consulta la caché `m/e.b(id)`;
- si no existe configuración completa, intenta cargar:
  - `/x<quality>/effectdata/<id>/data`;
  - `/x<quality>/effectdata/<id>/img.png`;
- parsea el descriptor mediante `m/f` y lo guarda en la caché estática `m/e.z`;
- si faltan datos, llama a `La0/b.H(short)`, que envía opcode firmado `-0x42` (-66) con el ID como short;
- deja la instancia lista para el update/render cuando el recurso está disponible.

### 2.2 Constructor asociado a entidad

`m/e(int,b0/e,int,int,int,byte)`:
- conserva una referencia `f` al personaje/entidad;
- inicializa la posición relativa y el modo de reproducción;
- usa la misma configuración `m/f`;
- permite que el update siga al propietario o seleccione frames según su estado.

### 2.3 Registro

`m/c.a(m/e)` agrega la instancia a `m/c.a`. El update global no crea efectos aquí; únicamente avanza las instancias ya registradas.

---

## 3. m/e.e() — update de la secuencia

### 3.1 Ruta especial de IDs 42–46

Si `a` está entre 42 y 46 (0x2A–0x2E), llama a `c()` y retorna.

`c()` usa los arrays estáticos `s/t/u/v/w` para avanzar la secuencia especial, actualizar coordenadas y controlar la duración. Es una ruta separada del motor genérico de `m/f`.

### 3.2 Validación de configuración

Para el resto:
- consulta `m/e.b(a)`;
- si no existe `m/f` o el sprite `m/f.a` está ausente, retorna sin intentar avanzar;
- toma el modo `b` y ejecuta la rama correspondiente.

### 3.3 Modos de reproducción

El switch de `b` define cómo se posiciona y avanza la secuencia:

- **Modo 0:** efecto relativo al jugador principal. Usa las coordenadas del jugador, comprueba visibilidad/viewport y avanza la animación.
- **Modo 1:** secuencia temporal de frames; actualiza el índice y el contador de demora.
- **Modo 2:** secuencia cíclica con selección de variante `q`; actualiza el temporizador `m` y reinicia/elige frames cuando vence el intervalo.
- **Modo 3:** secuencia temporal alternativa; comparte el avance de frames, pero con distinta condición de cierre/repetición.
- **Modo 4:** efecto asociado a `f`; recalcula la posición a partir del propietario para mantenerlo anclado.
- **Modo 5:** elige la secuencia de frames a partir del estado `w` del propietario, usando `m/f.e[][]`.

En los modos que siguen al jugador/propietario, el update recalcula coordenadas antes de avanzar el frame.

### 3.4 Avance, repetición y fin

- `g` indexa el frame actual.
- `m` regula el tiempo entre avances.
- `k/l/o/p` controlan los rangos y repeticiones configurados.
- `q` conserva la variante elegida cuando el modo lo requiere.
- Al agotar la secuencia, la función decide entre repetir, reiniciar una variante o marcar el efecto como inactivo.
- El flag `n` controla si la instancia debe dibujarse; no se elimina automáticamente de la colección en todas las rutas.

### 3.5 Efectos de pantalla

Algunas familias de IDs (observadas entre `0x3E` y `0x41`) ejecutan una transición de pantalla al alcanzar una etapa de la secuencia mediante `LM/a.L(30,0.5f)`. La transición es un side effect visual; no es una operación de red.

### 3.6 Manejo de errores

El método contiene una ruta de excepción que registra el ID y modo del efecto y evita que una secuencia malformada interrumpa todo el update global.

---

## 4. Helpers de la clase

### 4.1 a(b0/e) — retirar efectos de una entidad

Recorre `m/c.a` y elimina las instancias cuyo campo `f` referencia la entidad indicada. Es el cleanup por propietario cuando una entidad deja de estar disponible.

### 4.2 b(int) — buscar configuración

Busca en la caché estática `m/e.z` el descriptor `m/f` correspondiente al ID. La carga inicial se realiza desde los constructores.

### 4.3 c() — update especial

Actualiza las secuencias de los IDs 42–46 con tablas estáticas propias, sin pasar por el switch genérico de modos `b`.

### 4.4 d(La0/b;) — draw

Dibuja el frame actual usando el descriptor `m/f`, el sprite y los offsets. El renderer separado no forma parte del update `e()`.

---

## 5. Integración con b0/l.g()

El orden de ejecución observado es:

1. `b0/l.g()` obtiene `m/c.a`.
2. Recorre la colección.
3. Ejecuta `m/e.e()` por instancia.
4. El render posterior recorre la misma colección mediante `m/c.b(...)` y llama a `m/e.d(...)`.

La actualización de efectos es, por tanto, independiente de la actualización de entidades, aunque los efectos pueden depender del estado/posición de una entidad propietaria.

---

## 6. Protocolo y recursos

- Solicitud de efecto: `La0/b.H(short)`.
- Opcode observado: `-0x42` (-66).
- Payload: ID de efecto como short.
- Rutas de datos: `/x<quality>/effectdata/<id>/data` y `img.png`.
- Configuración parseada en `m/f`.
- Caché de configuraciones: `m/e.z`.
- Colección de instancias activas: `m/c.a`.

El significado remoto de la respuesta al opcode -66 queda para el bloque de recursos; aquí se documenta el caller y el requisito de datos.

---

## 7. Pendientes

1. Seguir el parser `m/f` para documentar todos los campos del archivo `effectdata`.
2. Seguir la respuesta del opcode -66 y su escritura a disco/cache (bloque de recursos).
3. Confirmar los nombres semánticos de los modos 0–5 mediante sus creadores/callers.
4. Estudiar el renderer `m/e.d()` y cómo el compositor usa `m/c.b()`.
5. Verificar qué callers limpian instancias inactivas de `m/c.a`.

Este documento cubre el update `m/e.e()`, sus modos, su ruta especial y sus helpers directos. El update global `b0/l.g()` sigue abierto por las listas `m/d`, sus subclases y los helpers restantes de `b0/l`.
