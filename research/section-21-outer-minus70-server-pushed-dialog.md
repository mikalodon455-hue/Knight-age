# Sección 21 — Outer -70 (0xBA): diálogo remoto con acción URI

## Identidad y método

- Juego: Chú Bé Rồng Online 2.5.0.
- Paquete: `com.bluedragonss.boysss`, versionCode 292.
- APK original SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- Fuente: Smali decodificado del APK original.
- Alcance: rama inbound outer signed `-70` (`0xBA`) de `a0/a.n(LY/a;)`, su payload, objeto contextual `Z/z`, integración con el modal y callbacks 0x3E8/0x3E9.
- Exclusión: internals genéricos del framework de modal `m/b`, `Z/c` y widgets, reservados en Sección 02.
- No se ejecutó el juego, no se capturó tráfico y no se modificó el APK.

## Resultado ejecutivo

Outer signed `-70` (`0xBA`) es un mensaje inbound que instala un diálogo local mediante `m/b.c(body, Z/z)`. El payload reconstruido es:

1. signed short `icon/resource selector`;
2. UTF `bodyText`;
3. signed byte `buttonMode`;
4. solo si `buttonMode==1`: UTF `actionUri`, seguido de UTF `actionLabel`.

El short se copia a `Z/z.C0`. El renderer de `m/b` lee ese campo y lo pasa a `h0/h.b` como selector de sprite; por eso no se etiqueta como ID de diálogo/entidad sin más evidencia.

Modos observados:
- **0:** crea un único botón localizado de cierre, callback local `0x3E9`.
- **1:** crea un botón de acción cuyo texto es el segundo UTF y cuyo payload es el primer UTF; callback local `0x3E8`. También añade el botón de cierre `0x3E9`.
- **Otros valores:** el cuerpo se entrega al modal, pero esta rama no crea botones para esos valores.

El callback `0x3E8` pasa la URI a un helper que crea un Intent `ACTION_VIEW` y llama a `MainActivity.startActivity()`; después finaliza la Activity del juego y ejecuta limpieza local, incluso si el helper atrapó una excepción al abrir la URI. El callback `0x3E9` limpia referencias/estado del modal localmente. No se encontró un paquete saliente en esos dos callbacks.

## 1. Identificación del outer y dispatch

Archivo `smali/a0/a.smali`, método `n(LY/a;)`.

- El método toma el byte de tipo de `LY/a.a`.
- El packed-switch `pswitch_data_0` comienza en `-0x46`; su primera entrada `-70` dirige a `:pswitch_4f`.
- `-70` decimal equivale al byte `0xBA`.
- No debe confundirse con outer `-0x70` (decimal -112), que es otra rama del sparse-switch del mismo método.

La rama `:pswitch_4f` comienza con `Lf0/a.j()` y luego consume el payload del diálogo.

## 2. Payload y contexto `Z/z`

En `:pswitch_4f`:

1. `readShort()` → registro local `v2`.
2. `readUTF()` → `bodyText`.
3. Construye `new Z/z(-1,0,0,0,0,0)`.
4. Copia el short recibido a `Z/z.C0` (campo heredado de `b0/e`).
5. Llama a `m/b.c(bodyText, Z/z)`.
6. Lee `buttonMode` mediante `readByte()`.

### Uso observable del short

El renderer de `m/b` consulta `m/b.o` (el `Z/z` entregado al modal), lee `C0` y lo pasa a `h0/h.b` para dibujar un sprite en la zona del diálogo. Por tanto, el short funciona como selector de recurso visual en esta ruta. No se encontró en esta unidad una resolución de ese valor a nombre de entidad, jugador o tipo de diálogo.

### Handoff al framework

`m/b.c(String,Z/z)` es el punto de integración específico del mensaje:
- recibe el cuerpo y el objeto contextual;
- instala/actualiza el singleton modal `m/b.I`;
- conserva el objeto contextual en el modal;
- después el parser agrega los botones `s/t` según `buttonMode`.

La implementación general de layout, animación, hit-testing y render de `m/b` queda fuera de esta sección por la reserva de Sección 02.

## 3. Construcción de botones

### `buttonMode == 0`

- Crea `Z/c` con label `LZ/Y.c1` (texto localizado de cierre).
- El listener es el modal `m/b.I`.
- Callback local: `0x3E9`.
- Payload: `null`.
- Lo almacena en `m/b.I.s`.

No hay un botón de acción/URI en esta rama.

### `buttonMode == 1`

Lee dos UTF consecutivos:
- primer UTF → payload de callback (URI);
- segundo UTF → label visible del botón.

Crea:
- `m/b.I.s`: `Z/c(actionLabel, modal, 0x3E8, actionUri)`;
- `m/b.I.t`: `Z/c(LZ/Y.c1, modal, 0x3E9, null)`.

La posición de cada botón se establece en el parser; no cambia el orden del payload. El primer UTF no es el label: se conserva como el objeto de callback.

### Otros valores

La rama solo compara 0 y 1. Para cualquier otro byte no se construye `s` ni `t` en este bloque. `m/b.c` ya fue invocado antes de leer el byte, por lo que el cuerpo/contexto del modal se instalaron antes de esa decisión. No se infiere cómo se verá un modal sin botones fuera del código de render disponible.

## 4. Callbacks y efectos directos

Archivo `smali/m/b.smali`, método `e(ILjava/lang/Object;)V`.

### Callback `0x3E8` — acción URI

1. Convierte el payload a `String`.
2. Llama a `LH/g.d(String)`.
3. `LH/g.d` construye un `Intent("android.intent.action.VIEW")`, hace `Uri.parse(uri)`, aplica `setData` y llama a `MainActivity.startActivity(intent)`.
4. El helper atrapa `Exception` y hace `printStackTrace()`.
5. Después, independientemente de que el helper haya podido abrir la URI, el callback llama a `MainActivity.finish()` y a `Lf0/a.j()`.

**Límite de validación:** en `LH/g.d` no se observa una allowlist de esquema o dominio antes de `Uri.parse`/ `ACTION_VIEW`. El cliente entrega la cadena recibida al resolver de Android; no se afirma qué aplicación la abrirá ni que la navegación tenga éxito.

### Callback `0x3E9` — cierre local

- Limpia `m/b.L`, `b0/e.G4` y `m/b.I`.
- Actualiza `b0/l.E2.m` y `b0/e.b5`.
- Si `m/b.M` está activo, reinicia además los campos de estado asociados a ese modo.

No se encontró en esta rama una llamada a un serializer `a0/b`, `La0/b` o un envío de red. El callback es local.

## 5. Callers, writers y límites de la unidad

- Búsqueda global de `Lm/b;->c(String,Z/z)`: el único call site directo es la rama outer -70 de `a0/a.n`.
- Los botones `s/t` creados en esta rama apuntan a `m/b.I` y usan los callbacks 0x3E8/0x3E9.
- El callback 0x3E8 es también un callback local de `m/b`; el significado probado aquí es el efecto directo de esta rama, no una semántica general de todos los modales del juego.
- `Z/z.C0` tiene otros writers/readers en el APK para otras entidades/rutas. Esta sección solo cubre la instancia construida por outer -70 y el uso de `C0` por el renderer del modal.
- No se encontró un request saliente asociado a la recepción del diálogo ni una respuesta/ACK después de pulsar los botones.

## 6. Manejo de errores y resultados negativos

- El parser global `a0/a.n` tiene handlers de `Exception`/ `Throwable` y cierra el wrapper `LY/a` en su salida de error; no se ve una transacción que revierta un modal ya instalado.
- Si la lectura del short o del UTF falla, no se completa la instalación del modal.
- Si falla la lectura del byte o de los dos UTF de modo 1, el parser cae en el manejo general de error; el código no demuestra que el modal parcialmente creado se retire automáticamente.
- Si `buttonMode` no es 0 ni 1, el cuerpo ya fue entregado a `m/b.c`, pero no se agregan los botones definidos por esta rama.
- La apertura de URI puede fallar; el callback atrapa la excepción en `LH/g.d`, pero continúa con `finish()` y `Lf0/a.j()`.

## 7. Evidencia principal

| Archivo | Método/rango aproximado | Uso |
|---|---:|---|
| `a0/a.smali` | `n(LY/a;)`, `:pswitch_4f`, 34321–34531 | Payload, contexto `Z/z`, modos y botones |
| `a0/a.smali` | `n(LY/a;)`, `:pswitch_data_0`, aprox. 41820–41842 | Mapeo signed -70 → `:pswitch_4f` |
| `Z/z.smali` | constructor, 33–80 | Inicialización del objeto contextual |
| `m/b.smali` | `c(String,Z/z)`, 147–371 | Handoff al modal |
| `m/b.smali` | `a(La0/b;)`, aprox. 827–1000 | Reader de `Z/z.C0` para el sprite |
| `m/b.smali` | `e(ILjava/lang/Object;)`, 3442–3836 | Callbacks 0x3E8 y 0x3E9 |
| `H/g.smali` | `d(String)`, 55–95 | Intent ACTION_VIEW y apertura URI |
| `Z/c.smali` | constructor/callback listener | Estructura común de botón; framework fuera de alcance |

## Estado

**Sección 21 — outer -70 / diálogo remoto: COMPLETADA para el alcance descrito.** Análisis estático del APK original. No se afirma que la URI sea confiable, que Android la abra con éxito, que el servidor reciba confirmación ni que el usuario haya visto/activado el diálogo en runtime.
