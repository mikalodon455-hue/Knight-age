# Sección 20 — Outer +112 / 0x70, modo 0 y renderer q0

## Alcance y relación con el baseline

Este documento profundiza **solo el modo 0** del outer `+112 / 0x70` y su consumidor UI. El baseline ya resumía el esquema general en las entradas sección 156 y sección 262; aquí se completa el destino de los dos campos de modo 0.

Fronteras coordinadas:
- Sección 18: catálogo P2, D=23/24; no se reabre.
- Sección 19 (IA_Sele): modo 1 de outer 0x70, arrays `W1`, `b0/e.y0/z0`, `P[19]` y D=25; no se analiza.
- Este documento: modo 0 únicamente, campos `b0/y.f2` y `b0/y.e2`, renderer `b0/y.q0()` en la rama D=0/E=2.
- Framework UI genérico, Canvas, chat, inventario, skills y demás secciones permanecen excluidos.

## Evidencia

- APK original Chú Bé Rồng 2.5.0, paquete `com.bluedragonss.boysss`, versionCode 292.
- SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- Fuente: Smali estático. No se ejecutó ni modificó el APK.

## 1. Parser modo 0

El dispatcher `a0/a.n(LY/a;)` recibe outer `0x70` mediante `:sswitch_0` (aprox. líneas 34533–34570).

El bloque:
1. lee un signed byte de modo;
2. si el modo es `0`, lee un signed short y lo asigna a `b0/y.f2`;
3. lee un modified UTF y lo asigna a `b0/y.e2`;
4. vuelve al flujo común del parser.

No lee count ni una lista en modo 0. La lectura no incluye un booleano ni un segundo short. Los formatos del modo 1 son parte de la Sección 19 y no se reconstruyen aquí.

El método `a0/a.n()` tiene manejo de excepción común: los errores de lectura entran en su catch general y el flujo común cierra el objeto `LY/a`. No se infiere cómo responde el servidor ante un paquete truncado.

## 2. Writers/readers directos de f2/e2

La búsqueda de referencias de campo en todo el Smali decodificado encontró:
- **Único writer:** `a0/a.n()`, modo 0, que escribe `f2` y `e2`.
- **Único reader:** `b0/y.q0(La0/b;)`, que consulta `e2` y `f2`.
- No se encontró writer adicional, persistencia local, ni serializador outbound que lea estos campos.

Los campos son estáticos de `b0/y`. El parser los reemplaza cuando recibe el modo 0. No se identificó un reset separado para ellos en las referencias examinadas; no se afirma cuánto tiempo los conserva el servidor ni si vuelve a emitirlos en cada sesión.

## 3. Caller real: T() → D=0 / E=2 → q0()

`b0/y.T(La0/b;)` (Smali 16346–19927) despacha por el campo `D` mediante un packed-switch. En esa tabla:
- índice `0` (`D=0`) conduce a `:pswitch_18`;
- `:pswitch_18` comprueba el campo `E`;
- cuando `E == 2`, llama a `q0(canvas)` (call site aprox. línea 19795).

Por tanto, el consumidor de `f2/e2` se ejecuta en **D=0/E=2**. No es una subrama de D=24. D=24 corresponde a `:pswitch_3` y su renderer de texto P2/Q2; D=23 corresponde a `:pswitch_4`. Esta distinción evita cruzar el modo 0 con la Sección 18.

El análisis de este complemento se detiene en ese call site y no reabre la lógica de todos los tabs/estados de `b0/y`.

## 4. Contrato observable de q0()

`b0/y.q0(La0/b;)` ocupa aprox. líneas 59582–62268. Para esta unidad, sus efectos relevantes son:

- configura clipping/viewport del panel y aplica desplazamiento vertical usando el estado del propio `b0/y`;
- lee `b0/e.k0`, obtiene su contenido como array `LZ/N[]` y construye una secuencia de filas que incluye seis posiciones fijas más las entradas de ese array;
- dibuja las filas visibles, resalta la fila seleccionada por `x0` y no procesa visualmente las filas que quedan fuera del viewport;
- en la posición fija de índice 5, comprueba si `b0/y.e2 != null`;
- si hay texto, pasa `b0/y.f2` a `h0/h.b(...) ` como parámetro de dibujo del recurso y divide `e2` en líneas con `h0/j.v.f(120, e2)`; luego dibuja esas líneas en la fila.

El código permite afirmar que `f2` acompaña al dibujo de un recurso y `e2` aporta texto multilínea en esa fila. No se asigna un nombre comercial o de dominio al panel solo por los nombres de los campos o las cadenas localizadas.

La colección `LZ/N[]` y el significado de sus entradas son datos compartidos del panel; quedan como dependencia referenciada, sin analizar sus productores ni su semántica interna en esta sección.

## 5. Red, persistencia y límites

- El modo 0 es un handler inbound que asigna dos campos estáticos.
- `q0()` es renderer; no construye paquetes ni persiste los campos.
- No se encontró sender outbound directo que use `f2/e2`, ni un callback de esta fila que genere confirmación.
- No se afirma un efecto server-side, una etiqueta funcional del panel, ni un comportamiento runtime.
- No se analiza el modo 1 de outer 0x70 ni el renderer D=25.
- No se analiza el interior genérico de Canvas, clipping, fuentes o recursos compartidos.

**Estado: COMPLETADO.** Sección 20 queda cerrada como análisis del modo 0 de outer +112/0x70 y su consumidor D=0/E=2, sin solapar la Sección 19 ni reabrir la Sección 18.
