# Sección 07G — Efectos temporales m/g, m/o y m/n

## Contexto

Las tres clases extienden `m/d` y se actualizan desde las listas estáticas del manager `m/d` dentro de `b0/l.g()`.

- `m/g` registra instancias en `m/d.a`.
- `m/o` y `m/n` registran instancias en `m/d.b`.
- El update global llama a `b()`; el draw llama a `a(La0/b)`.

No son el mismo motor que `m/e) (secuencias configurables) ni `m/a` (efectos ambientales).

---

## 1. m/g — animación de sprite con repeticiones

Archivo `smali/m/g.smali`.

### Creador c(int spriteId,int x,int y)

1. Crea una instancia `m/g`.
2. Obtiene el sprite `Lb0/l.y1[spriteId-1]`.
3. Guarda las coordenadas `i/j`.
4. Inicializa `k=2` (número de reproducciones).
5. La agrega a `m/d.a`.

### Update b()

- Incrementa `h`, índice de frame.
- Obtiene el array `Z/e[]` asociado al sprite.
- Cuando `h` alcanza la longitud:
  - decrementa `k`;
  - si `k<=0`, elimina la instancia de `m/d.a`;
  - si quedan repeticiones, reinicia `h=0`.
- No mueve la posición ni crea efectos secundarios de red.

### Draw a(La0/b)

- Si el contador global de draw lo permite y `b0/l.R2 < 8`, toma el frame `Z/e[h]`.
- Dibuja el frame en `(i + frame.a, j + frame.b)` con `h0/h.b(...)`.
- `R2` limita la cantidad de estos sprites dibujados en el ciclo.

**Conclusión:** es una animación corta de sprite en coordenadas fijas, reproducida dos veces y luego retirada.

---

## 2. m/o — animación vinculada a entidad o coordenadas

Archivo `smali/m/o.smali`.

### Creadores

- `c(int spriteId,int x,int y,int repeat)`: instancia en coordenadas fijas, con repeticiones `m=repeat`.
- `d(int spriteId,b0/e owner,int repeat)`: instancia vinculada a una entidad de jugador `k`.
- `f(int spriteId,b0/u owner)`: instancia vinculada a un mob `l`, con repetición inicial 1.
- `g(int spriteId,int x,int y,int n)`: instancia en coordenadas fijas con parámetro adicional `n`.

Todos obtienen el sprite desde `b0/l.y1[spriteId-1]` y agregan la instancia a `m/d.b`.

### Update b()

1. Incrementa el índice de frame `h`.
2. Si alcanza la longitud del array `Z/e[]`:
   - decrementa el contador de repeticiones `m`;
   - si `m<=0`, elimina la instancia de `m/d.b`;
   - si quedan repeticiones, reinicia `h=0`.
3. Cada 11 frames, si existe un propietario remoto `k` distinto del jugador principal:
   - comprueba si el propietario sigue en `b0/l.D1`;
   - si ya no está, elimina la animación.
4. Si existe propietario `k` o mob `l`, el draw toma sus coordenadas actuales y suma el offset vertical de cámara `Lf0/a.R0`.

### Draw a(La0/b)

- Usa el frame `Z/e[h]`.
- Calcula posición desde coordenadas fijas o desde `k.p/k.q` o `l.j/l.k`.
- Comprueba visibilidad mediante `Lf0/a.n(x,y)`.
- Dibuja con `h0/h.b(...)`, aplicando `n` como parámetro adicional cuando corresponde.

**Conclusión:** es una animación temporal que puede estar fija en el mundo o anclada a un personaje/mob; limpia automáticamente efectos cuyo propietario remoto desaparece de la lista de jugadores.

---

## 3. m/n — proyectil/efecto direccional con subpartículas

Archivo `smali/m/n.smali`.

### 3.1 Datos

- `h:LZ/d`: configuración de sprite/animación.
- `k/l`: coordenadas del proyectil.
- `i`: ángulo/dirección.
- `g`: magnitud de velocidad/aceleración.
- `j`: componente horizontal calculada.
- `n/o`: dos valores long asociados a la acción/objetivo.
- `p`: entidad propietaria `b0/e`.
- `q`: colección de subpartículas `m/p`.
- `r/s`: diferencias de coordenadas hacia el propietario.
- `m`: temporizador de vida.

### 3.2 Creador c(int x,int y,long targetA,long targetB,b0/e owner,int configIndex)

1. Crea la instancia y su vector de subpartículas.
2. Obtiene `LZ/d` desde `b0/l.w1[configIndex]`.
3. Guarda posición inicial, dos valores long y propietario.
4. Lee la magnitud inicial `g) desde la configuración.
5. Calcula el vector desde la posición inicial hasta el propietario y obtiene el ángulo con `b0/C.b(dx,dy)`.
6. Calcula velocidad inicial con las tablas trigonométricas `b0/C.d/m`.
7. Si el origen está dentro del viewport:
   - reproduce una transición de pantalla mediante `LM/a.L(...)`;
   - actualiza el contador de audio `h0/c`, con variante distinta cuando `configIndex==13`.
8. Crea/añade la instancia a `m/d.b`.

### 3.3 Draw a(La0/b)

- Dibuja los frames de `LZ/d` en la posición `k/l`.
- Dibuja las subpartículas `m/p` usando offsets de la configuración `Z/d`.
- Utiliza los arrays de frames/offsets para formar la estela o impacto.

### 3.4 Update b()

El update realiza un movimiento de trayectoria hacia el propietario:

1. Recorre el número de partículas configurado en `Z/d.h`.
2. Si la configuración lo requiere, crea registros `m/p` en la posición actual.
3. Recalcula `r/s` como diferencia entre la posición del propietario y la del proyectil; si no hay propietario, usa el origen como referencia.
4. Incrementa el temporizador `m`.
5. Si el propietario está en estados `w=5` o `w=14`, corrige la posición objetivo con una interpolación de dos píxeles.
6. Calcula la dirección actual con `b0/C.b`; corrige el ángulo hacia el objetivo usando el umbral angular `0x10) y un paso `0x0F`.
7. Aumenta `g` hasta un máximo `0x2000`, recalcula velocidad horizontal/vertical mediante tablas seno/coseno y actualiza `k/l` con acumuladores de punto fijo (10 bits fraccionales).
8. Si la distancia/tiempo supera los límites:
   - si existe propietario y los long permiten una acción de impacto, llama a `b0/e.z(long,long,false,true)`;
   - en la variante alternativa puede crear animaciones `m/o.d(0x50,owner,1)` y `m/o.d(0x51,owner,1)`;
   - elimina el proyectil de `m/d.b`;
   - en una condición de viewport activa además un efecto de pantalla `D/a.d(0x11,0.5f)`.
9. Recorre `q`, incrementa el frame de cada `m/p` y elimina las subpartículas que superan la longitud de `Z/d.c[]`.

La ruta de impacto puede invocar `b0/e.z(...)`; esa función pertenece al cálculo de impacto/entidad y debe estudiarse aparte antes de atribuirle una fórmula de daño.

---

## 4. Registro en el update global

| Clase | Lista | Creador | Update |
|---|---|---|---|
| `m/g` | `m/d.a` | `m/g.c(...)` | `m/g.b()` |
| `m/o` | `m/d.b` | `m/o.c/d/f/g(...)` | `m/o.b()` |
| `m/n` | `m/d.b` | `m/n.c(...)` | `m/n.b()` |

El loop global también recorre otras listas `m/d.c/d/e/f`; no se asigna a estas tres clases una lista que no usen sus creadores.

---

## 5. Pendientes

1. Seguir `b0/e.z(long,long,boolean,boolean)` para conocer el efecto de impacto sobre el personaje.
2. Seguir `LZ/d` y su parser para conocer las tablas exactas de cada `configIndex`.
3. Seguir `m/p` como registro de subpartícula y su representación.
4. Confirmar callers de `m/o` y `m/n` para identificar qué acciones/skills crean cada efecto.
5. Estudiar `m/b.b()`, que es otra subclase de `m/d` y contiene el motor de texto/diálogo.

Este documento cubre el update completo de `m/g`, `m/o` y `m/n` y sus creadores directos. El update global `b0/l.g()` sigue abierto por `m/b`, las listas restantes y los helpers de `b0/l`.
