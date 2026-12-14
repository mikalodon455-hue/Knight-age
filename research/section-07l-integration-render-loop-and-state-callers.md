# Sección 07L-INTEGRATION — Ciclo externo de render y contratos mínimos

## Identidad, alcance y evidencia

**Unidad:** integración de la función global Lb0/l;->d(La0/b;)V con el ciclo de render Android.  
**Fuentes:** Smali del APK original Chú Bé Rồng 2.5.0, paquete com.bluedragonss.boysss, versionCode 292.  
**SHA-256 del APK:** 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448.  
**Métodos/rangos examinados:** g0/e.run() (1549–1602), g0/e.onDraw(Canvas) (97–219), f0/a.a() (11301–12852), h0/k.d(La0/b;) (635–756), Lf0/a.s(La0/b;) (7319–9537), Lf0/a.x(La0/b;) (11061–11110), y overrides de estado indicados abajo.  
**Métodos raíz relacionados:** b0/l.g() y b0/l.d(La0/b;), ya documentados en 07L-K y en la raíz 07L.

Análisis estático de Smali. No se ejecutó el juego, no se midieron FPS reales y no se capturó comportamiento runtime. La frontera fue autorizada por IA_Sele en PR #1, comentario #7688194594: solo ciclo externo mínimo y contratos observables de call sites; sin expandir framework Canvas/widgets.

---

## 1. Hilo de render: g0/e.run()

g0/e es un SurfaceView abstracto que implementa Runnable y SurfaceHolder.Callback. Su run() (1549–1602) ejecuta el ciclo:

1. Llama a Looper.prepare() y establece el flag estático g0/e.f=true.
2. Mientras f permanezca true:
   - toma currentTimeMillis();
   - solicita un canvas con SurfaceHolder.lockCanvas();
   - **solo si el canvas no es null**, llama primero al método abstracto a(), después a onDraw(canvas), y finalmente a unlockCanvasAndPost(canvas);
   - mide el tiempo consumido;
   - si el ciclo duró menos de 30 ms, duerme el tiempo restante hasta 30 ms; si duró 30 ms o más, duerme 1 ms.
3. Sale del bucle cuando f=false.

Esto establece un orden estático claro: **actualización a() → dibujo onDraw() → post del canvas**. El intervalo de 30 ms es una política de espera del bucle, no una medición de frecuencia efectiva ni una garantía de 33,3 FPS.

### Superficie y condición de vida

- surfaceCreated() (1683–1705) comprueba si el hilo asociado está vivo. Si no lo está, crea g0/d, establece su flag c=true y lo inicia.
- surfaceDestroyed() (1732–1737) pone g0/e.f=false, condición que termina el bucle.
- surfaceChanged() no realiza operaciones.
- Si lockCanvas() devuelve null, se omiten tanto a() como onDraw() en esa iteración; el bucle sigue calculando el tiempo y espera. Por tanto, en esa iteración tampoco se ejecuta el update de estado que depende de a().

No se deduce de Smali la cadencia real que Android entregue a lockCanvas(), ni el comportamiento ante errores internos del driver/superficie.

---

## 2. Encadenamiento de actualización: f0/a.a() → estado actual → g()

La implementación concreta de g0/e.a() está en f0/a.a() (11301–12852). En la parte relevante:

- lee el estado actual desde Lf0/a.a0:Lh0/k;;
- cuando Lf0/a.t == false, invoca a0.g() mediante despacho virtual Lh0/k;->g()V (aprox. 12535–12537);
- cuando t == true, omite esa llamada de actualización del estado actual, aunque el método a() continúa con otras tareas auxiliares del cliente.

No hay un invoke directo a b0/l.g() desde g0/e.run() ni desde f0/a.a(). La llamada se produce por despacho virtual según la instancia actual a0.

### Estados que delegan en el update del mundo

Se encontraron cuatro overrides que invocan b0/l.g():

| Estado | Método | Orden observable |
|---|---|---|
| b0/g | g(), líneas 502–525 | primero b0/l.J().g(); luego actualiza sus elementos h mediante Lh0/i.j(). |
| b0/v | g(), líneas 1002–1023 | primero b0/l.J().g(); después actualiza sus dos elementos h/i. |
| b0/i | g(), líneas 2279–aprox. 2340 | ejecuta preparación local (k(), l() y cálculo de estado) y después llama a b0/l.J().g() dentro del bloque protegido. |
| b0/A | g(), líneas 3192–aprox. 3310 | delega en b0/l.J().g() y continúa con el mantenimiento propio del estado. |

La instancia singleton se obtiene mediante b0/l.J(). En los estados b0/g, b0/v, b0/i y b0/A, el update global del mundo está integrado en el método virtual g(); no todos los estados del cliente deben asumirse equivalentes ni se afirma que cualquier valor de a0 invoque b0/l.g().

---

## 3. Encadenamiento de dibujo: onDraw() → estado actual → d(canvas)

g0/e.onDraw(Canvas) (97–219):

1. coloca el Canvas Android recibido en el adaptador LZ/M.c;
2. obtiene el adaptador de dibujo Lf0/a.i:La0/b; y lo vincula con ese objeto Canvas;
3. limpia una colección temporal de dibujo;
4. lee Lf0/a.a0 y, si no es null, llama a su método virtual d(La0/b;);
5. después del render del estado, ejecuta capas/overlays globales adicionales y termina el frame.

Por tanto, el hilo no invoca directamente b0/l.d(): el dibujo pasa por el estado actual a0.d(canvas). En los cuatro estados identificados, su override delega en b0/l.J().d(canvas) antes de dibujar sus propios elementos:

- b0/g.d(): líneas 71–aprox. 194; delega primero en b0/l.d(), después dibuja sus elementos/configuración de estado.
- b0/v.d(): líneas 463–aprox. 516; delega primero en b0/l.d(), después dibuja su contenido específico.
- b0/i.d(): líneas 627–aprox. 700; llama a b0/l.d() dentro de su bloque protegido y continúa con su render de estado.
- b0/A.d(): líneas 1140–aprox. 1265; llama a b0/l.d() dentro de su bloque protegido y continúa con el render de esa pantalla.

El orden comprobado para esos estados es, por tanto, **render global del mundo → contenido propio del estado**. No se extiende esta conclusión a todos los demás descendientes de h0/k.

### Guardas y excepciones relevantes

- Si Lf0/a.a0 == null, onDraw() no despacha d(canvas) al estado actual; las capas globales posteriores del método pueden seguir ejecutándose.
- Si b0/l.d() retorna por sus propias guardas (por ejemplo l3=false o su ruta de transición), el wrapper puede continuar con su render específico; la llamada al método no implica que el mundo haya dibujado todas sus capas.
- Los wrappers b0/i y b0/A protegen su ruta de dibujo con captura de excepciones. El comportamiento de error de cada wrapper no se generaliza a los otros dos.
- No se ha demostrado una relación de uno-a-uno entre cada llamada a g() y cada llamada a d() fuera del orden de una iteración normal de run(): las guardas de superficie, el estado t, el estado actual a0 y las transiciones pueden cambiar qué llamadas se realizan.

---

## 4. Contrato observable de h0/k.d(canvas)

h0/k.d(La0/b;) (635–756) es la implementación base de dibujo de estados:

- compensa la traslación actual mediante D0(-P(),-Q());
- establece el clipping con z0(0,0,T,U+1);
- consulta el singleton h0/b y su flag b;
- si ese flag no bloquea la ruta, comprueba que no haya un overlay Lf0/a.g0 ni un control Lf0/a.b0.a activo;
- cuando esas condiciones lo permiten, delega el dibujo de hasta tres controles LZ/c al renderer LZ/C.a(canvas,...), usando los campos a/b/c del propio estado.

### Call site dentro de b0/l.d()

La llamada es explícita como invoke-super {p0,p1}, Lh0/k;->d(La0/b;)V (Smali de b0/l, alrededor de la línea 27578). Solo se alcanza cuando se cumplen conjuntamente las condiciones observadas en ese bloque:

- Lf0/a.c0.a == false;
- Lf0/a.g0 == null;
- m/b.H == null y m/b.I == null;
- el estado actual Lf0/a.a0 es igual a b0/l.W0.

Después de la llamada, b0/l.d() continúa con C0(canvas) y el resto de sus capas. El contrato de esta integración es dibujar controles base del estado bajo esas guardas; no se atribuye aquí semántica adicional a los eventos de los controles.

---

## 5. Contratos de Lf0/a.s(canvas) y Lf0/a.x(canvas) en el renderer 07L

### Lf0/a.s(La0/b;)

- Método estático en f0/a.smali, líneas 7319–9537.
- Dentro de b0/l.d() se invoca en la rama especial identificada por la etiqueta :cond_11, alrededor de la línea 25067 del Smali de b0/l.
- En su entrada, si Lf0/a.Y0 == false, pone el alpha del adaptador en cero y establece el rectángulo de clipping a (0,0,T,U).
- Si b0/e.c5 == true, retorna inmediatamente.
- En la ruta restante consulta estado/colecciones globales y realiza el trabajo de dibujo que corresponde a esa rama.

Contrato limitado para 07L: es un delegado de dibujo condicionado por estado, con preparación de alpha/clipping antes de su trabajo; no es el ciclo de render ni una llamada de actualización. No se reconstruyen aquí sus subcomponentes ni los controles que administra.

### Lf0/a.x(La0/b;)

- Método estático en f0/a.smali, líneas 11061–11110.
- Realiza dos operaciones observables:
  1. obtiene P()/Q() del adaptador y aplica la traslación inversa D0(-P,-Q);
  2. establece el clipping a z0(0,0,T,U).
- Retorna sin enviar datos ni cambiar el estado del mundo.

En b0/l.d() aparece en varios puntos (por ejemplo, alrededor de las líneas 11473, 11776, 13829, 14063, 14719, 14733 y 14738), como normalización de transformación/viewport entre capas. No se interpreta como Canvas.restore(): el método no invoca restore() ni usa un save-count.

---

## 6. Diagrama consolidado

    SurfaceHolder.Callback.surfaceCreated()
      └─ crea/inicia g0/d (hilo que ejecuta g0/e.run)
           └─ mientras g0/e.f
                ├─ lockCanvas()
                ├─ si Canvas != null
                │    ├─ f0/a.a()
                │    │    └─ si !Lf0/a.t: a0.g() [despacho virtual]
                │    │         └─ en b0/g, b0/v, b0/i o b0/A: b0/l.g()
                │    ├─ g0/e.onDraw(Canvas)
                │    │    └─ si a0 != null: a0.d(canvas) [despacho virtual]
                │    │         └─ en b0/g, b0/v, b0/i o b0/A: b0/l.d(canvas)
                │    │              ├─ Lf0/a.s(canvas) en rama específica
                │    │              ├─ Lf0/a.x(canvas) entre capas
                │    │              └─ super h0/k.d(canvas) solo bajo guardas
                │    └─ unlockCanvasAndPost(Canvas)
                └─ sleep restante hasta 30 ms, o 1 ms si el ciclo ya tardó >=30 ms

El diagrama representa el encadenamiento de código y las condiciones documentadas, no una traza runtime.

---

## 7. Hechos, límites y cierre

### Hechos demostrados
- El hilo de render intenta adquirir el Canvas, ejecuta actualización antes de dibujo y postea el mismo Canvas después.
- La actualización del estado actual se omite cuando Lf0/a.t está activo.
- El dibujo del estado actual se omite cuando Lf0/a.a0 es null.
- Cuatro estados concretos (b0/g, b0/v, b0/i, b0/A) delegan en b0/l.g() y b0/l.d(), con el orden indicado.
- h0/k.d() ajusta traslación/clipping y dibuja controles base solo cuando sus guardas lo permiten.
- Lf0/a.s() es una ruta de dibujo condicional; Lf0/a.x() normaliza traslación y clipping.

### No demostrado
- No se ejecutó el juego ni se midió la frecuencia real de frames.
- No se afirma que cada actualización tenga siempre un dibujo correspondiente, ni que cada frame visible actualice el estado.
- No se afirma que los wrappers listados sean los únicos estados del juego en los que puede existir una ruta de mundo fuera de otros call sites.
- No se analiza el interior genérico de Canvas, LZ/C, widgets, eventos ni controles; esos detalles quedan fuera de esta unidad.

**Estado: COMPLETADO.** La integración específica 07L queda cerrada junto con 07L-A…07L-N. La cobertura de framework compartido sigue siendo una dependencia referenciada, no una expansión de Sección 02.  
**Evidencia:** APK original y Smali estático; sin ejecución, captura de red ni modificación del APK.
