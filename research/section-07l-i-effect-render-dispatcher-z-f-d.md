# Sección 07L-I — Renderer de colecciones Z/f.d(La0/b;)V

## Identidad y relación con el update

**Función raíz:** `LZ/f;->d(La0/b;)V`  
**Archivo:** `decoded-original/smali/Z/f.smali`  
**Rango exacto:** líneas 78–691.  
**Caller:** `b0/l.d(La0/b;)`, que invoca `d(canvas)` sobre cuatro instancias/singletons `Z/f` en orden `d,b,c,a`.

Cada `Z/f` es un `Vector` de `Z/h`. El update complementario `Z/f.f()` (752–1189) recorre las mismas instancias y actualiza sus contadores/estados; está documentado en 07K. Este método solo decide qué renderer ejecutar y con qué parámetros.

---

## 1. Guardas por entrada

Para cada índice de la colección:
1. obtiene el elemento;
2. omite null;
3. omite `Z/h.G==true`;
4. vuelve a comprobar `G` dentro del try;
5. omite `Z/h.s<0`.

La llamada al renderer concreto está protegida por `try/catch Exception`. Si cualquier renderer lanza excepción:
- convierte el error a String (el resultado no se conserva);
- lee `b0/C.a`;
- marca `Z/h.G=true`.

Así, un efecto que falla deja de dibujarse en llamadas posteriores, pero la instancia no se elimina desde `d()`; la eliminación corresponde al update `f()`.

---

## 2. Dispatcher por tipo Z/h.f

### 2.1 Tipos 0, 1 y 2

Si `f` es 0, 1 o 2:
- obtiene el atlas `Z/h.b:Lg0/a`;
- si no existe, no dibuja;
- calcula frame `(s/k) % atlas.c`;
- dibuja en `(l,m)`, con `q` como parámetro de tamaño/offset y modo `0x21`.

### 2.2 Tipo 3

- recorre `Z/h.a` (Vector de `Z/F`);
- para cada registro calcula `i-j`;
- si `i-j > -1` y `p:Lg0/a` existe:
  - frame = `((i-j)/3) % p.c`;
  - dibuja en `(b,c)`, modo 3.

### 2.3 Tipos 9–11

El primer packed-switch tiene base 9:
- `f==9` → `Z/h.d(canvas)`;
- `f==10` o `f==11` → recorre `Z/h.a` y dibuja cada `Z/F` mediante el atlas `Z/h.b`, usando `k` como frame, coordenadas `b/c` y modo 3.

### 2.4 Tipos 16–26

El segundo packed-switch tiene base 16:

| `f` | Subrenderer | Parámetros |
|---:|---|---|
| 16 | `i(canvas,mode)` | mode `0x21` si `g==0`, si no mode 3 |
| 17 | `i(canvas,0)` | sprite base |
| 18, 19, 20 | `e(canvas)` | frame desde `c[]` o `s/k` |
| 21, 22, 23 | `Y[0].a(...)` | frame `(s/k)%Y[0].c`, posición `l/m`, `q`, mode 3 |
| 24 | `g(canvas)` | panel/atlas de tres segmentos |
| 25 | `f(canvas)` | secuencia de registros `Z/F` |
| 26 | `h(canvas)` | sprite base y segunda capa opcional |

Los tipos no incluidos en estas tablas no tienen renderer en este dispatcher y se saltan.

---

## 3. Subrenderers Z/h llamados por el dispatcher

### 3.1 d(canvas) — segmentos de línea/rectángulo

`Z/h.d(La0/b;)`, líneas 2822–3003:
- recorre `Z/h.a` como `Z/t`;
- omite null;
- selecciona color desde `U[index/2]` (si el índice excede la tabla usa 0);
- convierte `Z/t.a/b/c/d` de milésimas a coordenadas enteras dividiendo por 1000;
- dibuja el rectángulo/línea con `La0/b.r(x1,y1,x2,y2)`;
- si `Z/t.g` está activo, dibuja una segunda línea desplazada +1 en X y +1 en el extremo X.
No modifica los registros.

### 3.2 e(canvas) — frame de atlas con índice cíclico

`Z/h.e(La0/b;)`, líneas 3004–3116:
- requiere `Y[0]`;
- si `c[]` existe, usa `c[s % c.length]` como índice de frame;
- si no, usa `(s/k) % Y[0].c`;
- dibuja `Y[0]` en `(l,m)`, parámetro `q`, modo `0x21`.

### 3.3 f(canvas) — registros Z/F con una o dos capas

`Z/h.f(La0/b;)`, líneas 3117–3382:
- recorre `Z/h.a`;
- requiere `Z/F.n==true`, `m==false`;
- si `o==false`, requiere atlas `p`:
  - calcula el número de frames por tercio del atlas;
  - usa `i/3` y `s[k]` para seleccionar la subanimación;
  - para atlas de más de 3 frames alterna el offset de frame según `(i/3)%2`;
  - dibuja en `b/c`, modo 3.
- si `o==true`, dibuja una segunda capa desde `q`, frame `(i/k)%q.c`, misma posición y modo 3.
Las banderas `n/m/o` y los contadores de `Z/F` llegan del update.

### 3.4 g(canvas) — panel de tres segmentos

`Z/h.g(La0/b;)`, líneas 3383–4343:
1. retorna si `Y[]` no existe;
2. define clipping en `(l,m-o/2,n,o)`, guarda y restaura el rectángulo;
3. obtiene tres atlas `Y[0],Y[1],Y[2]`, el frame desde `c[s]`, posición `l/m`, ancho total `A` y altura `o`;
4. calcula si el panel necesita un número de segmentos centrales:
   - si `p==-1`, dibuja la sección central repetida hasta cubrir el ancho;
   - si `p!=-1`, usa la variante de repetición/offset según el número de segmentos;
5. dibuja el borde inicial y final cuando sus atlas existen;
6. libera clipping, restaura la traslación del canvas y el clip de viewport;
7. si `p==-1` y `Y[0]` existe, dibuja además el sprite base en el extremo calculado.

La función no cambia `A/o/p/s`; solo calcula cómo componer los atlas para el tamaño configurado.

### 3.5 h(canvas) — sprite base más overlay opcional

`Z/h.h(La0/b;)`, líneas 4344–4517:
- retorna si `Y[]` es null;
- si `c[]` existe, dibuja `Y[0]` usando `c[t]` en `(w,x)`, modo `0x21`;
- si no, la primera capa se omite;
- si `C==1` o `C==2`, lee `d[u]` y selecciona el modo:
  - valor 0 o 1 → modo 3;
  - otro valor → modo `0x21` y offset vertical `D`;
- dibuja `Y[1]` en `(l,m+D+v)`.

### 3.6 i(canvas,mode) — sprite base por contador

`Z/h.i(La0/b;,I)`, líneas 4518–4577:
- obtiene `Y[0]`;
- calcula frame `(s/k)%Y[0].c`;
- dibuja en `(l,m)`, usa `p` como parámetro adicional y el modo recibido.

---

## 4. Estructuras de datos auxiliares

- `Z/t`: rectángulo/línea con cuatro coordenadas en milésimas y flag `g` para la segunda línea.
- `Z/F`: registro de animación con atlas `p/q`, coordenadas `b/c`, contadores `i/j/k`, arrays `s/t` y flags `n/m/o`.
- `Lg0/a`: atlas de sprites, con ancho/alto/frame count y método `a(...,canvas)`.
- `Z/h.Y[]`: hasta tres atlas usados por los renderers de una misma instancia.
- `Z/h.b`: atlas principal de algunos tipos.
- `Z/h.c[]` y `d[]`: tablas de frames/variantes.

El renderer no solicita recursos: si falta un atlas, omite esa capa.

---

## 5. Relación con el update y efectos

- `Z/f.f()` actualiza/retira instancias y registros; `Z/f.d()` solo dibuja.
- `Z/h.G` bloquea instancias que fallaron al dibujar.
- `Z/h.s<0` impide renderizar un efecto fuera de su intervalo.
- Los subrenderers no envían paquetes ni crean efectos nuevos.
- Las llamadas a `La0/b` y `Lg0/a` son primitivas de dibujo; no se re-documenta el framework Canvas.

---

## 6. Hechos y límites

### Hechos confirmados
- `Z/f.d()` es un dispatcher por el campo `Z/h.f`, no un renderer único.
- Los tipos 0–2 comparten `b); 3, 9–11 y 16–26 tienen subrutas diferenciadas.
- Una excepción de render marca `G=true` y suprime el dibujo posterior, pero no elimina el objeto en este método.
- `Z/h.d/e/f/g/h/i` son los renderers concretos del dispatcher.
- Los atlas ausentes causan omisión de la capa, no solicitud de red.

### Límites
- No se asigna un nombre semántico a cada tipo `f` o a los IDs de atlas.
- La vida útil/creación de los objetos se deja al update `Z/f.f()` y a sus productores.
- No se ejecutó el juego ni se modificó el APK.
