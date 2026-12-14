# Sección 07L-J — Renderer de burbuja anclada: Z/j.c(La0/b;III)V

## Identidad y frontera con Sección 08

**Función:** `LZ/j;->c(La0/b;III)V`  
**Archivo:** `decoded-original/smali/Z/j.smali`  
**Rango exacto:** líneas 795–2050 (1.256 líneas).  
**Caller:** `b0/l.d(La0/b;)`, para jugadores y objetos que tienen `b0/e.n:LZ/j`.

La Sección 08 reconstruye el transporte, input, modelo `b0/p`, cola/historial y callbacks del chat. Su propio documento deja fuera las burbujas de texto ancladas a entidades y las asigna a Sección 07. Este bloque cubre exclusivamente el renderer visual; no repite transporte ni modelo de mensajes.

---

## 1. Modelo de render y recursos

Campos de `Z/j` que consume `c()`:
- `a:Lh0/g`: cola/vector; se comprueba que no esté vacío;
- `b:Lb0/p`: registro actual;
- `e:String[]`: líneas del texto que se dibujan;
- `h`: estado que puede suprimir el render si vale 1;
- `d`: posición vertical base;
- `i/j/k/l`: rectángulo de la burbuja;
- `m:Ld0/a`: sprite de cola/puntero, cargado desde `/mainImage/myTexture2dgocnhon.png`.

El registro `b0/p` puede tener `c:Lb0/e` como entidad remitente. El renderer usa esa referencia para decidir entre burbuja genérica y burbuja con avatar/nombre.

Parámetros:
- `p2/p3`: traslación X/Y aplicada al canvas al entrar y revertida al salir;
- `p4`: orientación/variante de colocación del puntero y de la caja.

---

## 2. Guardas y preparación

1. Si `a.size()==0`, retorna.
2. Aplica `canvas.D0(p2,p3)`.
3. Si `e[]` es null, está vacío o `h==1`, salta directamente a restaurar la traslación y retorna.
4. Calcula un offset vertical de 0 o 10 px según `La0/b.h`.
5. Lee `b.c` (entidad remitente):
   - null → burbuja genérica;
   - no null → burbuja asociada a entidad.

---

## 3. Burbuja genérica cuando no hay entidad remitente

Si `b.c==null`:
- llama a `Z/G.b(canvas,i,j,k,l,0xFFFFFF,false)` para dibujar el marco/fondo;
- según `p4`, calcula el offset del puntero;
- dibuja `Z/j.m` (gocnhon) en `(0,d-18)` con modo 0x11.

### Helper Z/G.b(canvas,x,y,width,height,color,textureMode)

`Z/G.b(La0/b;IIIIIZ)`, líneas 887–1372:
- si `textureMode==false`:
  - pinta el fondo y los bordes con rectángulos;
  - dibuja cuatro esquinas usando la textura estática `Z/G.n`;
  - los márgenes de borde son 6–13 px y el relleno interior usa el color recibido.
- si `textureMode==true`:
  - elige `Z/G.q` cuando el estilo vale 1; en otro caso `Z/G.p`;
  - dibuja esquinas de 10×10;
  - calcula cuántos segmentos centrales hacen falta según ancho/alto;
  - repite los segmentos de borde para cubrir el rectángulo;
  - aplica color `0xB7E8B0` para estilo 1 o `0xFFE5C7` para el resto.
- no modifica estado ni conserva clipping.

En esta llamada concreta `textureMode=false`, por lo que la burbuja usa el fondo sólido y las esquinas de `Z/G.n`.

---

## 4. Burbuja asociada a entidad

Si `b.c!=null`:

### 4.1 Caja y barra de progreso

- calcula el rectángulo desde `i/j/k/l`, con offsets distintos según `Lf0/a.u`;
- dibuja un fondo oscuro con color `0x442211`;
- calcula el ancho de relleno como `b.f * k / b.g`, lo limita a cero si queda negativo;
- dibuja el relleno con color `0xAAEE`;
- si `b.f==0`, retorna inmediatamente.

**Nota de control de canvas:** esta salida anticipada ocurre después de `D0(p2,p3)` y antes de la inversión `D0(-p2,-p3)` que está al final del método. La función no restaura localmente la traslación en esa rama; el caller debe garantizar que la siguiente capa restablezca el canvas.

### 4.2 Avatar del remitente

- obtiene `b.c` como `b0/e`;
- usa `b0/l.x1[entity.e2]` para obtener `Z/D[]`;
- usa `b0/e.X4[0][0][0]` para seleccionar la primera pieza del atlas;
- dibuja el short `Z/D.a` con `h0/h.b` en la zona superior izquierda de la burbuja, modo 10.

### 4.3 Nombre del remitente

- toma `b.c.X` como String del nombre;
- usa estilo `h0/j.h` cuando `b.d==true`, si no `h0/j.i`;
- en `La0/b.h==1`, dibuja en `(i+12,j+3)`;
- en el otro modo, dibuja en `(i+12,j-3)`.

### 4.4 Indicación de chat

Si `Lf0/a.u==false`, dibuja el literal `"Nhấn # để chat"` centrado en la parte inferior de la burbuja, con estilo `h0/j.j`.

---

## 5. Estilos y parseo del texto

Para cada String de `e[]`:
- por defecto usa `h0/j.v`;
- si empieza con `|`, divide con `b0/C.n(0,string,"|")`;
- si el resultado tiene 3 campos, usa el tercero como texto;
- si tiene 4 campos, usa el cuarto como texto y parsea el tercer campo como entero;
- parsea el segundo campo como código de estilo.

Mapeo de estilo observado:
| Código | Estilo |
|---:|---|
| 0 | `h0/j.q` |
| 1 | `h0/j.s` |
| 2 | `h0/j.m` |
| 3 | `h0/j.A` |
| 4 | `h0/j.C` |
| 5 | `h0/j.B` |
| 7 | `h0/j.l` |
| otro | `h0/j.v` |

El campo entero adicional del formato de cuatro partes se parsea, pero el resultado no modifica la posición/estilo en el recorrido visible de este método.

---

## 6. Posición y render del texto

### 6.1 Burbuja sin entidad

- centra las líneas dentro del rectángulo `i/j/k/l`;
- separa líneas por 12 px;
- usa el estilo elegido en la tabla anterior;
- llama a `h0/j.a(canvas,text,x,y,2)`.

### 6.2 Burbuja con entidad, modo de pantalla `La0/b.h==1`

- calcula el área interior a partir de `i+14`, `j+l/2+2`, `k-16`, `l-0x10`;
- llama a `Z/v.g(canvas,text,x,y,width,height,h0/j.k)`.

#### Helper Z/v.g(canvas,text,x,y,width,height,style)

`Z/v.g(La0/b;String;IIIILh0/j;)`, líneas 1796–2110:
1. mide la altura del texto con `style.e(text)`;
2. si cambió el texto o su altura respecto a los estáticos `y/w`, reinicia `u=0`, `v=0` y `x=false`;
3. establece clipping al rectángulo y guarda el canvas;
4. si el texto cabe, lo centra verticalmente; si excede el alto, lo dibuja desplazado por `u`;
5. restaura clipping/transformación y llama a `Lf0/a.x(canvas)`;
6. si el texto excede el alto y `x==false`, incrementa `v`; cada más de 50 frames avanza `u) un píxel hasta el final;
7. al llegar al final coloca `u=-height+30` y activa `x=true`;
8. en la fase de retorno mueve `u` gradualmente hacia 0; cuando llega a 0 espera 50 frames y reinicia `x=false`.

Los contadores `u/v/w/x/y` son estáticos, compartidos entre llamadas de `Z/v.g`; no son campos de una burbuja individual.

### 6.3 Burbuja con entidad, otro modo de pantalla

- divide el texto con `h0/j.f(120,text)`;
- dibuja cada línea a partir de `i+12`, con Y `j+12+index*12-3`;
- usa estilo `h0/j.k`;
- al terminar llama a `Lf0/a.x(canvas)` para restaurar el estado de dibujo.

---

## 7. Restauración, errores y efectos

- En la ruta normal, invierte la traslación con `D0(-p2,-p3)`.
- No modifica el Vector `a`, ni el registro `b`, ni el texto `e[]`.
- No avanza la cola ni elimina mensajes.
- No envía paquetes ni abre el input.
- No tiene un `try/catch` local alrededor del parseo de `|`, `Integer.parseInt` o el cálculo `b.f*k/b.g`; un dato malformado puede lanzar excepción al caller.
- La excepción y la restauración de canvas dependen de la ruta que lo invoque; no se atribuye al renderer una recuperación que no está en su método.

---

## 8. Hechos y límites

### Hechos confirmados
- `Z/j.c()` dibuja el texto asociado a una entidad; el registro actual y la cola pertenecen al modelo descrito en Sección 08.
- Si no hay entidad remitente, dibuja una burbuja genérica con `Z/G.b` y el puntero `gocnhon.png`.
- Si hay entidad, dibuja barra/fondo, avatar, nombre, hint de chat y texto.
- El formato de texto puede codificar un estilo con prefijo `|codigo|...`.
- En un modo de pantalla, el texto largo hace scroll vertical con estado estático compartido.
- El renderer no envía chat ni procesa respuestas.

### Límites
- No se reinterpreta el significado del campo entero adicional del formato de cuatro partes.
- No se documentan aquí los opcodes, el input ni las colas/historial; están en Sección 08.
- No se ejecutó el juego ni se modificó el APK.
