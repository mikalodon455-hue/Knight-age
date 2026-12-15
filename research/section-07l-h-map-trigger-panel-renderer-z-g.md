# Sección 07L-H — Renderer de panel de trigger Z/G.a(La0/b;)V

## Identidad y relación con el update

**Función:** `LZ/G;->a(La0/b;)V`  
**Archivo:** `decoded-original/smali/Z/G.smali`  
**Rango exacto:** líneas 427–885 (459 líneas).  
**Caller:** `b0/l.d(La0/b;)`, en la capa posterior de overlays del mundo.

El update complementario `Z/G.c()` (líneas 1374–1971) se estudió en 07K. Aquí se describe el renderer de las instancias guardadas en `Z/G.m`.

---

## 1. Modelo de datos

Campos leídos:
- `b:String[]`: texto ya dividido en líneas;
- `c/d`: origen X/Y del panel;
- `e/f`: ancho/alto;
- `i`: variante de color/estilo;
- `k`: flag que habilita el dibujo;
- `l`: flag que suprime el dibujo;
- `j:LZ/c`: control asociado, no invocado directamente por `a()`.

Textura estática:
- `o:Ld0/a`: fondo/panel de la caja.

El constructor `Z/G(I,I,String)`:
- inicializa `k=true`, `l=false`, `g=false`, `h=0`;
- calcula el ancho `a` (por defecto 100, 60 si el String tiene menos de 10 caracteres, o 128 si `Lf0/a.T==0x80`);
- divide el texto en líneas mediante `h0/j.f(a-10,text)` y guarda el resultado en `b[]`;
- centra el panel horizontalmente alrededor del X recibido y calcula `d` a partir de Y, número de líneas y separación 12 px;
- establece `e=a+2` y `f=(lineCount+1)*12+1`, redondeado hacia arriba a múltiplo de 10.

---

## 2. Guardas por instancia

La función recorre `Z/G.m` en orden y solo dibuja una instancia si:
1. `k==true`;
2. `b[]` no es null;
3. no existe un diálogo `m/b.H`;
4. `l==false`.

Si falla cualquiera, salta a la siguiente instancia sin cambiarla.

---

## 3. Fondo y clipping

### 3.1 Modo de textura

Si `LM/a.m==1`:
- establece clipping en `(c,d-R0,e,f)`;
- guarda el estado con `p0()`;
- restaura el rectángulo `(c,d-R0,e,f)` mediante `b(...)`;
- dibuja la textura estática `Z/G.o` en `(c,d-R0)`, modo 0;
- si `e>0x46`, repite la textura en `c+0x46`;
- si `f>0x1E`, repite en `d-R0+0x1E`; si además `e>0x46`, dibuja también la esquina inferior derecha;
- restaura el estado del canvas con `La0/b.m0(canvas)` y `n0()`;
- establece el clip al viewport `b0/l.h1/i1`, `Lf0/a.T/U`.

Las repeticiones forman el panel cuando el ancho/alto calculado excede el tamaño base de la textura.

### 3.2 Modo de rectángulo sólido

Si `LM/a.m!=1`:
- dibuja un rectángulo en `(c,d-R0,e,f)`;
- color `0` cuando `i==0`;
- color `0xFFFFFF` cuando `i!=0`.

---

## 4. Texto por líneas

Después del fondo:
- recorre todos los elementos de `b[]`;
- usa estilo `h0/j.n` cuando `i==0`;
- usa estilo `h0/j.r` cuando `i!=0`;
- centra cada línea en `x=c+e/2`;
- calcula Y desde `d+f/2 - (lineCount*12)/2 + index*12 - R0`;
- llama a `h0/j.a(canvas,text,x,y,2)`.

No vuelve a partir el String: el constructor ya entregó `b[]` envuelto.

---

## 5. Efectos y estado

- `a()` no modifica `k/l/i/c/d/e/f) ni `b[]).
- No invoca `j.d()` ni cambia el estado del control asociado `j).
- No crea efectos ni envía paquetes.
- Solo emite comandos de clipping, fondo y texto al canvas.

El control `j` y los flags `k/l` se actualizan desde el ciclo de control `Z/G.c()` (07K), no desde el renderer.

---

## 6. Hechos y límites

### Hechos confirmados
- El renderer procesa una colección estática `Z/G.m`.
- Una instancia visible requiere `k=true`, `b[]!=null`, ausencia de diálogo `m/b.H` y `l=false`.
- El fondo cambia entre textura repetida y rectángulo sólido según `LM/a.m).
- `i) selecciona uno de dos estilos de color y texto.
- Las líneas se dibujan centradas con separación fija de 12 px.

### Límites
- El método no identifica qué tipo de trigger creó el panel ni qué acción ejecuta el control `j).
- No se asigna un nombre semántico al panel más allá de “panel de trigger/texto asociado”.
- No se ejecutó el juego ni se modificó el APK.
