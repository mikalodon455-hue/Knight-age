# Sección 07L-L — Render de capas de mapa: b0/J.n() y b0/J.k()

## Identidad y orden de ejecución

Dos métodos forman las pasadas base del mapa:

- **Primera pasada:** `Lb0/J;->n(La0/b;)V`, `b0/J.smali` líneas 2121–2773.
- **Segunda pasada:** `Lb0/J;->k(La0/b;)V`, líneas 1299–1924.

`b0/l.d(La0/b;)` llama primero a `n(canvas)` y después a `k(canvas)`, antes de dibujar entidades.

Datos globales usados:
- `b0/J.g[]`: ID de tile por celda;
- `b0/J.h[]`: flags de render/colisión por celda;
- `b0/J.a`: ancho del mapa en celdas;
- `b0/J.e`: clase/tipo de mapa;
- `b0/J.q`: ID de mapa;
- `b0/l.p1/r1`: límites verticales de tiles visibles;
- `b0/l.q1/s1`: límites horizontales;
- `b0/l.h1`: offset horizontal de cámara;
- `b0/l.Z0`: offset auxiliar de cámara.

Las celdas se representan con paso de 24 px.

---

## 1. Primera pasada — b0/J.n(canvas)

### 1.1 Guarda y overlay previo

- Si `b0/e.c5` está activo, retorna.
- Obtiene `b0/l.J()` y llama a `b0/l.e0(canvas,1)` antes del recorrido de tiles. Esta llamada dibuja los overlays `h0/a` cuyo tipo `h==1` (ver 07L, helper `e0`).

### 1.2 Recorrido de tiles visibles

Recorre:
- filas `y=p1..r1-1`;
- columnas `x=q1..s1-1`.

Omite:
- la primera fila `y==0`;
- la última fila `y==J.a-1`.

Para cada celda:
1. Lee `J.g[y*J.a+x]-1` como índice de tile. Si es -1, omite la celda.
2. Lee flags con `J.o(x,y)`.
3. Si está activo el bit `0x100`, omite la celda.
4. Si está activo `0x20`:
   - usa textura `J.j`;
   - frame fuente = `(Lf0/a.M % 8) >> 1`;
   - dibuja un tile 24×24 en `(x*24,y*24)`;
   - salta al siguiente tile.
5. Si está activo `0x80`:
   - usa textura `J.k`;
   - mismo frame `(M%8)>>1`;
   - dibuja 24×24 y salta al siguiente tile.
6. Si `J.e==13` y el tile ID es válido, omite la ruta de tiles normal.
7. Si `J.e==2`, el bit `0x200` está activo y el tile ID es válido:
   - llama a `m(canvas,tileId,x*24,y*24)`;
   - vuelve a llamar a `m` en Y+1.
   - Esta rama cae después a las pruebas comunes: si `0x10` no está activo, la condición común `0x200` vuelve a dibujar dos pasadas. Por tanto, en `J.e==2` + `0x200` sin `0x10` se ejecutan cuatro llamadas `m` en total.
8. Si está activo el bit `0x10`:
   - calcula X con parallax:
     [
     x' = Z0 + h1 + \frac{(x\cdot24-h1-Z0)\cdot22}{24}
     ]
   - llama a `m(canvas,tileId,x',y*24)`;
   - salta al siguiente tile.
9. Si está activo `0x200`:
   - si tile ID válido, dibuja dos pasadas con `m` en Y y Y+1.
10. En otro caso, si tile ID válido, llama a `l(canvas,tileId,x,y)`.

Los bits se tratan como flags independientes, pero las ramas `0x100/0x20/0x80` tienen prioridad y hacen `continue`; no se ejecutan las rutas inferiores para esas celdas.

### 1.3 Columnas de borde

Después del recorrido principal:
- Si `h1<24`, recorre todas las filas visibles y dibuja la primera columna usando `l(canvas,tileId,0,y)`.
- Si `h1>n1`, toma la columna `J.a-2` y la dibuja en el borde derecho usando `l(canvas,tileId,J.a-1,y)`.

Estas dos rutas completan el tile que puede quedar cortado por el borde horizontal del viewport.

---

## 2. Helpers de tile — l() y m()

### 2.1 l(canvas,tileId,tileX,tileY)

`b0/J.l(La0/b;III)`, líneas 1926–2022:
- retorna si `J.i[]` es null;
- si `J.i.length==1`, usa la única textura como atlas:
  - origen X=0;
  - origen Y=`tileId*24`;
  - tamaño fuente 24×24;
  - destino `(tileX*24,tileY*24)`;
- si hay más de una textura, selecciona `J.i[tileId]` y dibuja en `(tileX*24,tileY*24)`.

Esta variante recibe coordenadas de celda y las convierte a píxeles.

### 2.2 m(canvas,tileId,pixelX,pixelY)

`b0/J.m(La0/b;III)`, líneas 2024–2119:
- retorna si `J.i[]` es null;
- si hay una sola textura, usa el mismo atlas con origen Y=`tileId*24`, tamaño 24×24, pero coloca el destino exactamente en `(pixelX,pixelY)`;
- si hay varias texturas, selecciona `J.i[tileId]` y dibuja directamente en las coordenadas recibidas.

A diferencia de `l()`, esta variante recibe coordenadas ya convertidas a píxeles. La ruta parallax y los tiles con bit `0x200` usan `m()`.

---

## 3. Segunda pasada — b0/J.k(canvas)

### 3.1 Guarda

- Llama a `Lf0/a.r()`.
- Si devuelve true (modo gráfico reducido), retorna inmediatamente: no dibuja los tiles animados ni crea el efecto auxiliar.

### 3.2 Recorrido y filtro

Recorre las mismas filas/columnas visibles `p1..r1`, `q1..s1`.
- Para cada celda consulta `J.o(x,y)`.
- Solo procesa celdas cuyo bit `0x40` está activo.

### 3.3 Selección de textura y frame

Según `J.e`:
- `5` → textura `J.m`;
- `8` → textura `J.n`;
- cualquier otro valor → textura `J.l`.

Si `J.g()` devuelve false:
- dibuja dos segmentos auxiliares en Y=`tileY*24-1` y `tileY*24-3`.

Después, en todos los casos:
- frame = `(Lf0/a.M % 8) >> 2`;
- dibuja la textura elegida en `(tileX*24,tileY*24-12)`, tamaño 24×24.

### 3.4 Creación de efecto m/a tipo 10

Después de dibujar el tile, evalúa:
- `J.L==0`;
- `J.g()==true`.

Si ambas se cumplen:
1. fija `J.L=tileX*24`;
2. selecciona color según `Lf0/a.Q0`:
   - 2 → `0xA5E1F7`;
   - 4 → `0x7BC56E`;
   - 7 → `0x56DEC5`;
   - 19 → `0xFF0000`;
   - otro → `0xFFFFFF`;
3. crea `new m/a(10)`;
4. asigna color a `m/a.w`;
5. asigna `J.L+15` a `m/a.v`;
6. agrega la instancia a `m/a.z`.

La creación ocurre desde el renderer; el movimiento de sus 30 elementos lo hace después `m/a.k()` en el update global. La instancia se dibuja a continuación en esta misma función.

### 3.5 Render de instancias m/a tipo 10

Al terminar el recorrido:
- itera `m/a.z`;
- procesa solo instancias con `q==10`;
- establece el color de canvas desde `m/a.w`;
- recorre `m/a.e` partículas:
  - primera mitad usa textura `m/a.L`;
  - segunda mitad usa `m/a.K`;
  - posición desde arrays `a[]/b[]), con `m/a.v` como offset vertical;
- si `m/a.O!=0` y `m/a.P==null`, obtiene `h0/h.c[O].a` y lo guarda como `m/a.P`;
- si `P` existe, dibuja esa textura para la primera mitad de las partículas.

El renderer no avanza posiciones ni temporizadores; el update `m/a.k()` ya documentado en 07E lo hace.

---

## 4. Helpers de control — g() y o()

### 4.1 g() — exclusión de mapas

`b0/J.g()Z`, líneas 697–769:
- devuelve false para IDs de mapa `0x36,0x37,0x38,0x39,0x8A,0xA7`;
- devuelve true para los demás.

En `n()` no se llama a `g()`; en `k()` controla si se dibujan los dos segmentos auxiliares y si se crea el efecto `m/a(10)`.

### 4.2 o(x,y) — flags de tile

`b0/J.o(II)I`, líneas 2775–2809:
- calcula índice `y*J.a+x`;
- devuelve `J.h[index]`;
- si cualquier acceso falla, devuelve sentinel decimal 1000 (`0x3E8`).

El sentinel contiene el bit `0x100`, por lo que la primera pasada `n()` lo omite. En `k()` no activa el bit `0x40`, por lo que tampoco crea ni dibuja la capa animada.

---

## 5. Efectos y estado

- `n()` es una pasada de tiles y overlays; no cambia el mapa.
- `k()` dibuja tiles animados y puede crear una instancia `m/a(10)`; modifica `J.L` como sentinel y agrega la instancia a `m/a.z`.
- Ninguno de los dos métodos envía paquetes.
- Los helpers `l/m` no mutan las tablas `J.g/h/i`.
- Los bits `0x10/0x20/0x40/0x80/0x100/0x200` se conservan como flags técnicos; no se les asigna nombre de gameplay.

---

## 6. Hechos y límites

### Hechos confirmados
- El orden global es `n()` y luego `k()`.
- `n()` dibuja los tiles base, flags especiales `0x20/0x80`, rutas parallax `0x10`, doble pasada `0x200) y columnas de borde.
- `k()` procesa solo el bit `0x40`, con texturas distintas según `J.e`, y puede crear/dibujar un efecto `m/a` tipo 10.
- Los gráficos reducidos suprimen completamente `k()`.
- `g()` excluye seis IDs de mapa de la creación/segmentos auxiliares.
- `o()` devuelve 1000 ante error de índice.

### Límites
- No se asigna significado semántico a los bits de tile ni a las seis exclusiones de mapa.
- No se vuelve a analizar la colisión del mundo `J.p` ni los handlers de carga del mapa; solo se describe el acceso a flags necesario para el draw.
- No se ejecutó el juego ni se modificó el APK.
