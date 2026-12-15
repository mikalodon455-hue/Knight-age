# Sección 07L-M — Panel especial de mapa: b0/l.q0(La0/b;I)V

## Identidad y caller

**Función:** `Lb0/l;->q0(La0/b;I)V`  
**Archivo:** `decoded-original/smali/b0/l.smali`  
**Rango exacto:** líneas 13075–14744 (1.670 líneas).  
**Caller:** `b0/l.d(La0/b;)`, dentro de un `try/catch Exception`.

El draw global solo llama a `q0()` si se cumplen todas:
1. `b0/J.q==0xAA`;
2. `b0/l.t4==true`;
3. `b0/l.r4 > LM/a.i()` (la marca de fin todavía está en el futuro);
4. `b0/l.s4/2 > 0).

El parámetro X que recibe es `Lf0/a.T/2` (centro horizontal de pantalla). Si `q0()` falla, el caller captura la excepción y continúa el draw.

**Fronteras:** esta lista usa `b0/l.v4/w4`. No es la lista de estado 14 `b0/y.K/L` de Sección 10, ni la lista de amigos/relaciones `b0/y.c0` de Sección 11, ni el transporte/chat de Sección 08.

---

## 1. Datos que consume

| Campo | Uso en q0 |
|---|---|
| `p4` | valor de progreso de la segunda barra |
| `q4` | valor de progreso de la primera barra |
| `s4` | denominador compartido; el método usa `s4/2` |
| `r4` | timestamp absoluto de finalización |
| `u4` | byte mostrado en la etiqueta `Tầng` |
| `v4` | Vector de registros String |
| `w4` | número de filas dibujadas; inicializado estáticamente en 2 |

Recursos:
- `n4`: textura usada para fijar el límite horizontal mínimo del panel;
- `m4`: se consulta con `La0/b.J(m4)`, pero el resultado se descarta en este método;
- `j4/k4`: atlas `Lg0/a` usados para dimensiones y bordes;
- `U2`: textura repetida para componer el panel;
- sprites `0x915` y `0x913`: iconos junto a los valores numéricos.

---

## 2. Posicionamiento y composición del marco

1. Limita X a `screenWidth-0x55`.
2. Obtiene el ancho útil de `n4`; si X queda demasiado a la izquierda, lo eleva a `width(n4)/frameCount + 0x5F`.
3. Calcula el alto y ancho del panel desde `j4/k4`; también consulta `La0/b.J(m4)`, pero no conserva el resultado.
4. Calcula cuántos segmentos de `U2` hacen falta para cubrir el ancho.
5. Dibuja los segmentos centrales repetidos y los extremos izquierdo/derecho con `La0/b.t(...)`.
6. Usa los márgenes de 15 px y segmentos de 20 px de alto para construir el marco.
7. Dibuja las dos capas de borde desde `j4/k4` con `Lg0/a.a(...)`.
8. Llama a `Lf0/a.x(canvas)` para restablecer el estado de dibujo antes de las barras/textos.

La composición es un panel escalable: el número de repeticiones cambia según el ancho de pantalla y el ancho del atlas. No modifica `p4/q4/s4).

---

## 3. Primera barra — q4

Calcula el ancho de relleno:

[
w_q = \left\lfloor \frac{q4\cdot100}{s4/2}\cdot\frac{0x42}{100}\right\rfloor
]

- Si el resultado es positivo pero menor que 6, lo eleva a 6.
- Usa clipping `z0(...)` para limitar el relleno a ese ancho.
- Dibuja 11 segmentos de fondo/contorno con `U2`; el primer segmento usa origen X=0x3C y los siguientes avanzan en pasos de 6 px.
- Restablece el canvas con `Lf0/a.x`.

El valor `q4` se muestra también como texto y con el icono `0x915`.

---

## 4. Segunda barra — p4

Calcula el ancho con la misma normalización, sustituyendo `q4` por `p4`:

[
w_p = \left\lfloor \frac{p4\cdot100}{s4/2}\cdot\frac{0x42}{100}\right\rfloor
]

- Calcula el relleno desde el extremo opuesto del panel.
- Si el resultado es positivo pero menor que 6, lo eleva a 6.
- Dibuja 11 segmentos con origen X=0x1E para el primer segmento y pasos de 6 px para los siguientes.
- Restablece el canvas.

El valor `p4` se muestra como texto y con el icono `0x913`.

No hay guardas locales contra `s4/2==0`; el caller atrapa la excepción si el denominador resulta cero.

---

## 5. Temporizador y etiqueta de piso

- Calcula segundos restantes como `(r4 - System.currentTimeMillis()) / 1000`.
- Pasa ese entero a `LM/a.t(seconds)` para convertirlo a texto.
- Dibuja el resultado con estilo `h0/j.o` en la parte superior del panel.
- Construye el texto literal `"Tầng " + u4` y lo dibuja con `h0/j.z`.

El método no decrementa `r4`; el texto se recalcula a partir del reloj del sistema cada vez que se dibuja.

---

## 6. Dos filas de datos — v4/w4

El campo `w4` se inicializa a 2. El renderer recorre `i=0..w4-1`:
1. Selecciona estilo:
   - índice 0 → `h0/j.A`;
   - índice 1 → `h0/j.y`;
   - índice 2 → `h0/j.B`;
   - si es la última fila, sobrescribe el estilo con `h0/j.C`.
   Con `w4==2`, las dos filas visibles usan efectivamente `A` y `C`; las ramas de índice 2 no se alcanzan.
2. Obtiene `v4.elementAt(i)`.
3. Divide el String por `|` mediante `b0/C.n(0,string,"|")`.
4. Dibuja solo los dos primeros campos:
   - campo 0 en X base;
   - campo 1 en X base + 0x12.
5. Calcula Y con separación basada en la altura de `h0/j.v`, comenzando en 0x28.

Los campos 2 y 3 de cada String no se dibujan en esta función.

Si `v4` tiene menos de dos elementos o algún registro no contiene dos campos, `elementAt/aget-object` puede lanzar excepción; el caller de `q0()` la captura.

---

## 7. Origen de los datos — a0/a.y() y opcode 0x18

El dispatcher de paquetes `La0/a.n(LY/a;)` enruta el opcode `0x18` a `La0/a.y(LY/a;)` (`a0/a.smali:15871–16709`). `LM/a.i()` devuelve directamente `System.currentTimeMillis()`. Los subcomandos que alimentan el panel son:

### Subcomando 0
- lee un String UTF que no usa el renderer;
- lee un byte `v`;
- asigna `p4=v`, `q4=v`, `s4=2*v`;
- deja `t4=false`.

### Subcomando 1
- lee un entero de segundos;
- lee un byte y lo asigna a `u4`;
- calcula `r4=LM/a.i()+seconds*1000`;
- pone `t4=true`.

### Subcomando 2
- lee un byte para `q4`;
- lee otro byte para `p4`;
- limpia `v4);
- lee un byte de cantidad;
- por cada registro lee, en orden: byte, UTF, short e int;
- serializa los cuatro valores como String `byte|UTF|short|int` y lo agrega a `v4).

El renderer muestra únicamente los dos primeros campos de cada registro; short e int quedan almacenados pero no son consumidos por `q0()`.

### Manejo de errores del parser

La ruta de error de `a0/a.y()` limpia `u4=0`, `r4=0` y `t4=false`, impidiendo que el caller mantenga el panel activo por el timestamp anterior. No se asigna significado a los subcomandos restantes, que no son necesarios para reconstruir el draw.

---

## 8. Efectos y estado

- `q0()` no modifica `p4/q4/s4/r4/u4/v4/w4`.
- No envía paquetes ni responde a toques.
- No decrementa el temporizador: solo calcula el tiempo restante.
- El único estado que consume es el recibido por opcode `0x18`.
- La función usa varias llamadas de clipping/restauración `Lf0/a.x`; no contiene un `try/catch` local.
- El caller envuelve la llamada en `try/catch Exception`.

---

## 9. Hechos y límites

### Hechos confirmados
- Solo se dibuja en mapa `0xAA), con `t4=true`, timestamp futuro y `s4/2>0).
- El panel se centra en pantalla y se ajusta al ancho disponible.
- Tiene dos barras, temporizador, etiqueta `Tầng u4` y dos filas de datos.
- `w4` es 2, por lo que solo se dibujan dos registros de `v4`.
- El parser guarda cuatro campos por registro, pero el renderer muestra byte y UTF solamente.

### Límites
- No se infiere el nombre del evento/mapa ni la semántica exacta de las dos barras.
- No se interpreta el short/int extra de cada registro.
- No se documentan aquí las otras acciones del opcode 0x18 que no alimentan el panel.
- No se ejecutó el juego ni se modificó el APK.
