# Sección 07E — Efectos ambientales: m/a.k() y construcción por tipo

## Contexto

`m/a` mantiene una colección estática `m/a.z` de instancias de efectos ambientales. El método estático `m/a.a(int)` crea una instancia según el ID y la agrega a esa colección, salvo las guardas de calidad gráfica. El update global `b0/l.g()` llama a `m/a.k()` cada tick.

**Función raíz:** `m/a.k()V`, `smali/m/a.smali`, aprox. líneas 3798–5584.

No es el mismo sistema que `m/e` (secuencias de efectos ligadas a entidades) ni que las listas `m/d` (partículas/proyectiles/textos).

---

## 1. Modelo de datos

La instancia conserva arrays paralelos para partículas/elementos:
- `a/b`: coordenadas de cada elemento;
- `c/d`: velocidades/desplazamientos;
- `s/t`: velocidades o contadores auxiliares;
- `u`: flags por elemento;
- `x/y`: tablas auxiliares;
- `e/l/p`: cantidades y parámetros de inicialización;
- `q`: tipo de efecto;
- `f/g/h/i/j/k/m/v/w`: contadores, estado y parámetros usados por cada tipo.

El constructor `m/a(int)` inicializa tamaños, posiciones aleatorias, velocidades y texturas según `q`. El método `k()` actualiza las mismas arrays in-place.

---

## 2. Tipos y recursos inicializados por el constructor

La tabla packed-switch del constructor tiene base 0. Se observan estas familias:

| ID `q` | Inicialización observada |
|---:|---|
| 0, 12 | familia de lluvia; usa `/bg/mua.png`, `/bg/mua1.png`, `/bg/mua2.png` |
| 1, 2, 5, 6, 7, 11, 15 | familia de elementos ambientales; ramas con `/bg/lacay.png`, `lacay2–5.png`, `/bg/tuyet.png`, o sprite del índice `0x2b70` |
| 3 | activa el flag global `Lf0/a.N0` y termina la inicialización de instancia |
| 4 | familia de estrellas; usa `/bg/sao.png` |
| 8 | familia de barco/fuego; usa `/bg/ship.png`, `/bg/fire1.png`, `/bg/fire2.png` |
| 9 | familia de círculos; usa `/bg/cham-tron1.png` y `/bg/cham-tron2.png` |
| 10 | crea una estructura de 30 elementos con posiciones/velocidades aleatorias |
| 13, 14 | modifican flags globales de niebla y llaman al cargador estático `c()` |

La clase también carga `/mainImage/myTexture2dwater1.png` y `water2.png` en campos estáticos. El helper `c()` administra `/bg/fog1.png` y `/bg/fog0.png` según flags globales y el parámetro `S`.

No se deduce el nombre de gameplay de cada ID: se conservan los nombres de recursos y las ramas observadas.

---

## 3. m/a.k() — recorrido por la colección

1. Obtiene la colección estática `z`.
2. Recorre cada instancia y lee su tipo `q`.
3. Despacha mediante packed-switch con base 0:
   - `q=0,12` → `:pswitch_8`;
   - `q=1,2,5,6,7,11,15` → `:pswitch_7`;
   - `q=3` → `:pswitch_0`;
   - `q=4` → `:pswitch_6`;
   - `q=8` → `:pswitch_5`;
   - `q=9` → `:pswitch_4`;
   - `q=10` → `:pswitch_3`;
   - `q=13` → `:pswitch_2`;
   - `q=14` → `:pswitch_1`.
4. Cada rama actualiza arrays y contadores de la instancia; no crea una instancia nueva dentro del recorrido.
5. Varias operaciones de array están protegidas por `catch Exception`; ante una excepción, la función continúa el recorrido desde el siguiente elemento en lugar de propagar el error.

### 3.1 q = 0 y 12 — lluvia

- Recorre los elementos de los arrays paralelos.
- Actualiza posición vertical/horizontal y temporizadores.
- Consulta colisión con el grid mediante `b0/J.p(...)`.
- Cuando un elemento colisiona o supera el umbral de vida/posición, reinicia sus contadores y genera una nueva posición aleatoria relativa al viewport/cámara.
- Los límites usan dimensiones de pantalla y offsets `b0/l.h1/i1`.

### 3.2 q = 1, 2, 5, 6, 7, 11 y 15 — elementos ambientales con deriva

- Usa un recorrido de arrays compartido.
- Comprueba colisiones con tiles para ciertos índices (patrón `index % 3`).
- Consulta objetos de `Z/V.u` que estén activos y cerca; desplaza lateralmente el elemento para evitar superposición.
- Actualiza las posiciones con las velocidades de `c/d`.
- Incrementa timers por elemento; cuando alcanzan el umbral correspondiente, reinicia posición/velocidad y limpia el flag de colisión.
- Para los tipos 11 y 15 hay umbrales de temporizador distintos.

### 3.3 q = 3 y 4

- q=3 es una rama de control global: activa `Lf0/a.N0` durante la inicialización; en `k()` la rama no ejecuta un ciclo de partículas.
- q=4 usa la inicialización de estrellas. La rama `:pswitch_6` recorre sus elementos, incrementa contadores individuales, cambia el frame/posición al alcanzar el umbral y reinicia la fase de cada estrella.

### 3.4 q = 8 — barco/fuego

- Usa el conjunto de recursos `ship/fire1/fire2`.
- Mantiene temporizadores `j/k` para alternar fases.
- Según el estado de cada elemento (campos `h/n`), mueve las coordenadas del barco o de la llama mediante el desplazamiento `m`.
- Cuando el elemento sale de su rango, llama a `j()` para reiniciar dirección, posición y velocidad.
- No es un simple loop de frames: contiene un pequeño ciclo de movimiento y reinicio.

### 3.5 q = 9 — círculos

- Usa los recursos `cham-tron1/2`.
- Actualiza arrays de posición y contadores propios.
- Al alcanzar límites de pantalla/temporizador, reinicia las posiciones con valores aleatorios.
- El movimiento se calcula respecto a los offsets de cámara.

### 3.6 q = 10 — conjunto de 30 elementos

- Trabaja con una colección de 30 elementos inicializados por el constructor.
- Actualiza posiciones/contadores y reinicia valores al superar los umbrales.
- Los elementos usan posiciones aleatorias dentro del área de juego y offsets de cámara.
- La rama es independiente de los arrays de lluvia/hojas.

### 3.7 q = 13 y 14 — niebla

- q=13 recorre el array de elementos de niebla y avanza/reinicia el índice/posición de cada elemento según los límites configurados.
- q=14 actualiza el offset vertical global `W` cuando el flag `Q` está activo; desplaza el fondo de niebla por el paso `Y` y lo reinicia cuando supera el límite negativo.
- Ambos tipos dependen de flags globales `S/Q/R` y de `m/a.c()`, que carga/libera `fog1/fog0`.
- No deben tratarse como una simple lista de sprites independientes: parte del estado es estático y compartido.

### 3.8 Helpers usados por k()

- `j()`: reinicia el estado de una instancia de barco/fuego: selecciona dirección, reposiciona elementos en límites aleatorios, recalcula velocidad y limpia flags de fase.
- `c()`: carga/libera las texturas estáticas de niebla según los flags y el estado de calidad.

---

## 4. Creación y registro

`m/a.a(int)`:
- comprueba el modo de calidad gráfica `Lf0/a.r()`;
- crea `new m/a(id)`;
- agrega la instancia a `m/a.z`.

Llamadores localizados:
- `a0/a` procesa una cadena numérica y la convierte a ID antes de llamar a `m/a.a(I)`;
- varias ramas de `f0/a` llaman a `m/a.a(I)` al cambiar estados/modos de presentación.

La colección es persistente durante la sesión; `k()` actualiza los elementos, mientras las rutinas `m/a.d/e/f/g/h` pertenecen al render.

---

## 5. Relación con el update global

El ciclo `b0/l.g()` ejecuta `m/a.k()` después de actualizar varias colecciones de entidades/efectos. Esto hace que los elementos ambientales se actualicen en el mismo tick que personajes, mobs, objetos y efectos.

La clase `m/a` no representa:
- las secuencias `m/e` asociadas a entidades;
- los objetos de mapa `Z/z` o `Z/u`;
- los proyectiles/textos de las listas `m/d`.

---

## 6. Pendientes

1. Completar la correlación de cada ID `q` con su caller/valor de mapa y con la configuración que lo activa.
2. Seguir `a0/a` y `f0/a` para determinar cuándo se crea y cuándo se elimina cada efecto ambiental.
3. Estudiar los métodos de dibujo `m/a.d(La0/b;)` y auxiliares para confirmar la composición visual de cada familia.
4. Confirmar si los flags estáticos `N0/Q/R/S` afectan otras pantallas además del mundo.

Este documento cubre el update `m/a.k()` y el registro básico. No cierra el subsistema de efectos global: `m/e` y las listas `m/d` siguen pendientes.
