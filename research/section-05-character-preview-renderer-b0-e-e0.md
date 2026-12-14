# Sección 05 — Renderer del personaje de previsualización (b0/e.e0)

## Alcance

Este bloque estudia el renderer de la entidad `b0/e` invocado por la pantalla de previsualización `b0/D`. Se sigue el método completo `e0(La0/b;IIIIZ)V` y los helpers directos relevantes para la ruta de preview. El método también se usa para entidades durante el mundo; las ramas de monturas/estados de gameplay se identifican, pero no se reinterpretan como parte del selector.

Fuente: APK original Chú Bé Rồng Online 2.5.0, Smali decodificado.

## 1. Punto de llamada y argumentos

Archivo `smali/b0/D.smali`, método `d(La0/b;)V`, alrededor de líneas 417–470.

La pantalla obtiene el objeto `b0/D.h` (una copia de la ficha recibida en el roster) y llama:

```smali
invoke-virtual/range {v0 .. v6}, Lb0/e;->e0(La0/b;IIIIZ)V
```

Argumentos observados en el caller:

- Canvas: `La0/b`.
- X: posición horizontal calculada desde `b0/l.h1 + Lf0/a.V`.
- Y: posición vertical de preview, derivada de `b0/D.k + 0x2d`.
- Dirección: `b0/D.n[b0/D.o]`.
- Parámetro de pose/acción: constante `1`.
- Flag extra: `true`.

`b0/D.g()` avanza `o` y lo limita a `n.length`. En `MainActivity`, `n` se inicializa con diez entradas: cinco ceros seguidos de cinco unos. Por tanto, el preview alterna el valor de dirección entre 0 y 1 mientras mantiene la pose/acción 1. `m=[0,4,10]` se usa como mapa de los tres tipos de avatar.

## 2. Campos de la ficha que consume e0

Al inicio, `e0` obtiene `b0/l.x1:[La0/b]` y carga tres referencias de partes:

- `Z2 = x1[e2]`
- `a3 = x1[f2]`
- `b3 = x1[g2]`

Estos índices vienen del registro recibido por `a0/a.r`. No se comprueba que `e2/f2/g2` estén dentro de los límites de `x1` antes de indexar.

El campo `h2` se trata como una referencia opcional a una secuencia adicional de sprites/partes:

- Si `h2 < 0`, no hay recurso adicional.
- Si `h2 >= 0` y el estado `w != 14`, busca la clave decimal de `h2` en `La/b.g`.
- Si no existe, inserta un objeto placeholder para evitar solicitudes repetidas y envía un paquete de recursos.
- Si existe y su campo `c:[S]` ya está cargado, y el flag extra recibido es true, llama a `d0()` para dibujar la secuencia.

No se asignan nombres semánticos como pelo/armadura/arma a los tres índices: el código prueba que son partes gráficas, pero su identidad exacta depende de los recursos `NR_part`.

## 3. Solicitud de recurso opcional h2

Dentro de `e0`, alrededor de líneas 28003–28148:

1. Construye la clave de cache con `h2` convertido a texto.
2. Si no está en `La/b.g`, inserta un placeholder `La/b`.
3. Construye `LY/a` con opcode firmado `-0x3F` (decimal -63).
4. Escribe `h2` como short.
5. Envía el paquete por `Lg0/b.j(LY/a;)`.
6. Cierra el paquete en las rutas normal y de excepción.

La carga de ese recurso es asíncrona: en el mismo ciclo de dibujo no se puede asumir que la secuencia esté lista. Cuando el objeto cacheado contiene `c:[S]`, el renderer puede dibujarla mediante `d0()`.

## 4. Helper d0: secuencia de frames opcional

Método `b0/e.d0(La0/b;[SIIIZ)V`, líneas aproximadas 27346–27840.

- Recibe el canvas, el array de shorts asociado al recurso `h2`, posición, dirección/pose y flag de dibujo.
- Ajusta offsets según el estado `w` y campos como `t`, `g0`, `F2`, `B2` y `l2`.
- Incrementa `Y2`; cuando supera `0x2710`, lo reinicia.
- Calcula el índice de frame usando `(Y2 / 4) % frames.length`.
- Si el flag extra está desactivado, aplica reglas especiales para arrays de 2 o 3 frames y el contador global `Lf0/a.M`.
- Dibuja el frame elegido mediante `Lh0/h.b(...)`.

Es una animación de una parte adicional, no el parser del roster ni un selector de personaje.

## 5. Ramas auxiliares de e0

### 5.1 h0 y i0: secuencias anexas

- `b0/e.h0(IILa0/b;)V`, líneas 34090–34445.
- `b0/e.i0(IILa0/b;)V`, líneas 34941–35296.

Ambos métodos retornan inmediatamente si el campo de entidad `p4 == -1`. Si existe un valor, consultan/crean sprites `Lg0/a` con rutas formadas desde los prefijos `m4/n4`, `o4` y el ID `p4`; seleccionan frame usando `Lf0/a.M / 4` y la longitud de la secuencia; y dibujan mediante `Lg0/a.a(...)`. La carga de imagen se hace con `LM/a.q(...)`, con captura de excepciones.

La ficha de preview se crea con `new b0/e()`; el constructor deja `p4 = -1`. `b0/D.i()` no sobrescribe ese campo. Por tanto, estas dos ramas no dibujan una montura/adjunto en la previsualización actual, aunque sí forman parte del renderer compartido usado por entidades del mundo.

### 5.2 m0: efecto especial de ojos

Método `b0/e.m0(IIIILa0/b;)V`, líneas 37940–38096.

Solo dibuja cuando:

- `e2 == 0x3A6`, y
- `w == 1` o `w == 6`.

Usa el recurso estático `b0/e.e5`; si falta, carga `/redeye.png` y crea el sprite correspondiente. La ficha de preview conserva el estado inicial `w=5`, por lo que esta rama no se activa en la pantalla `b0/D`.

### 5.3 N, D y X: helpers de estado

- `b0/e.N(I)Z`, líneas 5134–5184: busca el valor recibido en la primera columna de `f5:[[I]`; devuelve true si existe.
- `b0/e.D(I)I`, líneas 7852–7917: si encuentra el valor en `f5`, elige un elemento de esa fila mediante `(b4 / 4) % row.length`; si no, devuelve el valor original.
- `b0/e.X()Z`, líneas 21529–21586: devuelve true solo si `G2` es false, existe `p0:LZ/K`, y el estado interno `p0.a.a` es 10 u 11.

Son utilidades para estados/animaciones de entidades; no modifican el roster ni identifican el personaje seleccionado.

## 6. Ruta de preview frente al renderer general

El constructor de `b0/e` inicializa `w=5` y `p4=-1`. `b0/D.i()` crea un objeto nuevo y copia únicamente `z/e2/d2/g2/f2/h2/X` del registro del servidor. Por tanto, al dibujar el preview:

- se cargan las tres partes `e2/f2/g2`;
- `h2` puede disparar la solicitud de recurso `-63` y, cuando esté cargado, la secuencia `d0`;
- `h0/i0` retornan porque `p4=-1`;
- `m0` retorna porque `w=5`, no 1 ni 6;
- `X()` no activa el estado especial si `p0` no existe en la ficha nueva.

El resultado es una representación base del avatar con un pequeño ciclo de orientación, no una reproducción de todos los estados de combate/animación del mundo.

## 7. Validaciones y riesgos

1. `e0` indexa `x1[e2]`, `x1[f2]` y `x1[g2]` sin comprobar límites. Los shorts vienen del paquete de roster.
2. El parser de roster acepta cualquier byte `q[i] > -1`, pero `b0/D.i()` lo usa como índice de arrays de tipo/modelo de longitud 3 y `b0/F` lo usa para indexar `iconHead_0..2`. No hay clamp explícito para valores 3–127.
3. `h2` no tiene límite superior en esta ruta; cualquier valor no negativo puede convertirse en una solicitud opcode `-63`.
4. Las ramas `h0/i0/m0` son tolerantes a excepciones internas o retornan según flags, pero los accesos iniciales a `x1[]` en `e0` no están protegidos por un catch local visible.
5. La respuesta del servidor al opcode `-63` no se sigue en este bloque; queda como dependencia de recursos separada.

## Conclusión

`b0/e.e0` es el renderer compartido del modelo de personaje. En la pantalla de selección/previsualización se invoca con dirección alternada, pose 1 y flag de parte extra activo. Usa tres índices de partes (`e2/f2/g2`), puede pedir una cuarta secuencia opcional (`h2`) con opcode `-63`, y dibuja el nombre por separado desde `b0/D.d()`.

Los helpers de montura/adjunto y efecto de ojos existen en el renderer general, pero quedan inactivos en el preview porque el objeto nuevo conserva `p4=-1` y `w=5`. Esto delimita exactamente qué parte del renderer participa en la selección inicial sin abrir todavía el análisis de todos los estados de gameplay.
