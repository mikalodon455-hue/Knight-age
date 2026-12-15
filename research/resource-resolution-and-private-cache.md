# Resolución de recursos y caché privada — APK original 2.5.0

## Alcance y fuente

Análisis estático del APK original Chú Bé Rồng Online 2.5.0, package `com.bluedragonss.boysss`, versionCode 292, SHA-256:

```text
10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448
```

Este bloque sigue la resolución local de recursos y el almacenamiento privado. El protocolo exterior de transferencia -74 ya está documentado en `research/evidence/resource-transfer-framing-audit.md`; aquí se usa solo para enlazar el punto de escritura, sin volver a describir el framing ni cambiar el cliente.

## 1. Tres caminos distintos de lectura

### 1.1 Imágenes: recurso empaquetado primero, caché privada como fallback

La ruta general observada es:

```text
caller
  -> M/a.B(String)
      -> h0/c.d(String)
          -> AssetManager.open("x" + La0/b.h + rutaRelativa)
          -> XOR cíclico y BitmapFactory
      -> si no se obtuvo bitmap:
          -> M/a.C(nombreDeCache)
              -> Context.openFileInput(nombreDeCache + "2.5.0")
              -> bytes
          -> d0/a.a(bytes) / BitmapFactory.decodeByteArray
```

Hechos del código:

- `M/a.B(String)` construye la ruta estática `/x{h}{rutaRelativa}` y llama primero a `h0/c.d(String)`.
- `h0/c.d(String)` abre el asset del APK mediante `MainActivity.e` (`AssetManager`), aplica el XOR de siete bytes ya documentado y prueba el decode; si el decode transformado falla, prueba el asset en claro.
- Solo si el loader empaquetado devuelve null, `M/a.B` deriva una clave de caché y llama a `M/a.C(String)`.
- `M/a.C(String)` lee bytes desde el almacenamiento privado y `d0/a.a(byte[])` los entrega directamente a `BitmapFactory.decodeByteArray`. En este fallback no se aplica el XOR del loader empaquetado.
- Hay callsites de `M/a.B` en `h0/h`, `b0/y`, `b0/l`, `b0/J`, `m/a`, `f0/a` y otras clases. Por tanto, es un loader compartido por distintos consumidores gráficos, no una ruta exclusiva de una pantalla.

**Consecuencia confirmada:** cuando existe una imagen en el árbol estático `assets/x{h}/...`, esa imagen se usa antes de consultar la caché privada. La caché solo sirve como fallback cuando el recurso empaquetado no se pudo cargar por esa ruta. No se ha demostrado que una descarga pueda sobrescribir una imagen que ya está presente en el APK mediante `M/a.B`.

### 1.2 Lectura directa de assets: sin fallback a la caché

`M/a.Q(String)` hace lo siguiente:

1. Obtiene `MainActivity.e` (`AssetManager`).
2. Si la ruta empieza con `/`, quita esa primera barra.
3. Llama a `AssetManager.open(path)`.
4. Si ocurre `IOException`, devuelve null.

No llama a `M/a.C`, no consulta archivos privados y no añade `x{h}`. Los callsites observados incluyen `b0/D`, `b0/j`, `b0/J`, `h0/j`, `m/e` y `m/f`. Entre las rutas solicitadas por los consumidores aparecen `/mymap/`, `/mapBackGround/` y archivos de datos de efectos/entidades.

**Consecuencia delimitada:** la lectura directa de mapa/datos por `M/a.Q` solo queda demostrada contra assets empaquetados en el APK. No se ha localizado en este método un fallback a los archivos descargados.

### 1.3 Carga directa de bitmap: M/a.z

`M/a.z(String)` es un wrapper que llama a `h0/c.d(String)` y devuelve el resultado, capturando excepciones. A diferencia de `M/a.B`, este wrapper no incorpora el fallback explícito a `M/a.C` en el cuerpo del método.

No confundir estos métodos:
- `M/a.B`: asset empaquetado y, si falta, fallback a archivo privado.
- `M/a.z`: delega directamente al loader de asset empaquetado.
- `M/a.Q`: abre cualquier ruta directa del AssetManager como InputStream, sin prefijo de escala ni caché.

## 2. Clave exacta de los archivos descargados

En el branch de transferencia de recursos de `a0/a.n(LY/a;)`, subcomando 2:

1. Lee del paquete una ruta UTF.
2. La divide por `/` mediante `b0/C.n(0, path, "/")`.
3. Conserva solo el último segmento de la ruta.
4. Construye el nombre local concatenando `"x"` + `La0/b.h` + ese último segmento.
5. Lee el int32 de longitud, crea el array y realiza una llamada `DataInputStream.read(byte[], 0, length)`.
6. Llama a `M/a.Y(nombre, bytes)`.
7. Incrementa el contador de archivos recibidos y actualiza el porcentaje.

No se conserva el directorio original en el nombre local. La escritura termina en el almacenamiento interno de la aplicación.

### 2.1 Escritura y lectura privadas

`M/a.Y(String, byte[])`:

- Usa `MainActivity.f.openFileOutput(nombre + "2.5.0", 0)`.
- Escribe el array completo recibido.
- Cierra el stream.
- El modo `0` corresponde al modo privado predeterminado de `openFileOutput`.

`M/a.C(String)`:

- Usa `MainActivity.f.openFileInput(nombre + "2.5.0")`.
- Lee en bloques de 1024 bytes hasta EOF.
- Acumula el contenido en `ByteArrayOutputStream`.
- Devuelve el array resultante; si falla, devuelve null.

Por tanto, el archivo almacenado es un archivo plano dentro del directorio privado de la app, con nombre:

```text
x{La0/b.h}{últimoSegmentoDeLaRuta}2.5.0
```

La clave incluye el factor de escala actual y el sufijo de versión `2.5.0`.

### 2.2 Relación entre el nombre descargado y el nombre buscado por M/a.B

Hay un detalle importante que queda como contrato a validar:

- El parser de descarga conserva el último segmento de la ruta UTF **verbatim**.
- El fallback de `M/a.B` construye su clave desde la ruta estática `/x{h}{rutaRelativa}`, elimina la extensión separando por `.`, luego elimina los directorios separando por `/`, y antepone `x{h}`.

Ejemplo de la clave que busca el loader para `/mainImage/sprite.png`:

```text
x{h}sprite2.5.0
```

Para que el archivo descargado coincida con esa clave, el último segmento recibido por el parser debe coincidir con el nombre base esperado por el loader. Si el servidor entrega `sprite.png` con extensión, el parser guardaría `x{h}sprite.png2.5.0`, que no coincide con `x{h}sprite2.5.0`.

No hay captura de un paquete real que permita fijar si el servidor envía el último segmento con o sin extensión. **No asumir ese formato al implementar el servidor**: hace falta capturar una transferencia o localizar una especificación de servidor independiente.

### 2.3 Riesgo de colisión de nombres

Como el nombre privado conserva solo el último segmento, dos rutas distintas con el mismo nombre base y el mismo factor `h` producirían la misma clave de archivo. El inventario estático ya contiene nombres repetidos en distintas carpetas; por ejemplo, dentro de `x3/` hay 57 grupos de archivos con basename duplicado.

Esto demuestra que el esquema de nombres es potencialmente ambiguo, pero no prueba que el servidor entregue dos rutas colisionantes en una misma sesión. Registrar como riesgo pendiente, no como fallo confirmado.

## 3. Limpieza de caché y persistencia de preferencias

`M/a.e()` enumera `Context.getFilesDir().listFiles()` y elimina los archivos cuyo nombre no sea exactamente uno de estos:

- `2.5.0`
- `svselect`
- `acc`
- `pass`
- `check`

Antes de borrar, lee los valores de `svselect`, `acc`, `pass` y `check`; después vuelve a escribirlos mediante los helpers de almacenamiento. Esto preserva esos datos de selección/credenciales mientras borra el resto de los archivos privados.

Como los archivos de recursos terminan en `2.5.0` pero su nombre completo es, por ejemplo, `x4sprite2.5.0`, no coinciden con el nombre exacto `2.5.0` y son eliminados. También se elimina `ResVersion2.5.0` cuando este método se ejecuta.

Callsites confirmados de `M/a.e()`:

- `b0/E.e(ILjava/lang/Object;)`: cuando el callback recibe evento 1 o 4, cierra el canal principal, reinicia varios flags de estado, limpia archivos privados y vuelve a preparar el componente; también existe una llamada para evento 15.
- `b0/y.e(ILjava/lang/Object;)`: el evento `0x29997` limpia archivos y luego guarda `levelScreenKN`.
- `a0/a.n(LY/a;)`: una rama de configuración recibe un byte `clienttype`; si ya existe el valor guardado de `acc`, limpia archivos, luego guarda `clienttype` y `lastZoomlevel`.

La nota registra los eventos y sus efectos locales; no les asigna nombres de negocio más específicos que los demostrados por las condiciones y los métodos.

## 4. Marcador ResVersion y configuración relacionada

En el parser de recursos, el cliente lee `ResVersion` mediante el helper de texto `M/a.E("ResVersion")`. En la ruta de finalización de la transferencia, convierte el int recibido a texto y llama a `M/a.a0("ResVersion", valor)`.

`M/a.a0(String, String)` codifica el texto como UTF-8 y delega en `M/a.Y`, por lo que el marcador se almacena como:

```text
ResVersion2.5.0
```

El método de limpieza `M/a.e()` no conserva ese nombre y por tanto lo elimina junto con la caché. El cliente también guarda los valores `clienttype` y `lastZoomlevel` con el mismo esquema de archivo privado versionado.

Esto implica que el cliente usa el almacenamiento privado tanto para:
- recursos descargados;
- marcador de versión de recursos;
- preferencias/valores simples.

No son almacenes físicamente separados en el código observado; comparten `Context.getFilesDir()` y los helpers de `M/a`.

## 5. Qué implica para reconstruir el servidor

Hechos que una implementación compatible debe respetar o validar:

1. El cliente selecciona una variante `x1`–`x4` mediante `La0/b.h`; el nombre local de caché incluye ese valor.
2. Las imágenes estáticas se cargan primero desde assets empaquetados; el archivo privado solo se consulta cuando falla el loader del APK.
3. El parser de descarga elimina los directorios del path y usa solo el último segmento para nombrar el archivo privado.
4. El archivo se guarda en el directorio privado de la app con el sufijo de versión `2.5.0`.
5. El fallback de bitmap decodifica los bytes cacheados directamente, sin la transformación XOR que sí se usa para los assets empaquetados.
6. El marcador `ResVersion` se persiste en el mismo almacén de archivos y puede desaparecer en las rutas de limpieza.
7. `M/a.Q` no consulta la caché privada: los datos leídos por esa ruta deben estar disponibles en AssetManager, salvo que exista otro loader no cubierto aquí.

No implementar todavía una distribución de recursos basada solo en el nombre del archivo: primero confirmar el formato real del path enviado por el servidor y si el servidor entrega extensiones, nombres base, rutas completas o rutas lógicas.

## 6. Preguntas abiertas

- ¿El path UTF del subcomando 2 termina en un basename con extensión o sin extensión?
- ¿El servidor solo entrega recursos que faltan del APK, o puede actualizar archivos que ya están empaquetados? El orden asset-first de `M/a.B` hace que una copia privada no reemplace un asset existente por esa ruta.
- ¿Qué familias de archivos usan realmente el fallback `M/a.C` además de imágenes?
- ¿Hay otros loaders que lean datos descargados sin pasar por `M/a.B`?
- ¿La limpieza de `M/a.e()` está destinada a cambios de cuenta, de tipo de cliente, de servidor u otros eventos? Los callsites muestran los eventos técnicos, pero no todas sus semánticas.
- ¿El servidor garantiza que los nombres de recurso no colisionan al reducir rutas distintas a un basename?

## Evidencias de código

- `smali/M/a.smali`: `B(String)`, `C(String)`, `Q(String)`, `Y(String, byte[])`, `Z(int,String)`, `a0(String,String)`, `e()`, `z(String)`.
- `smali/h0/c.smali`: `d(String)`, `j(byte)`.
- `smali/a0/a.smali`: `n(LY/a;)`, branch de recursos subcomando 2 y persistencia de `ResVersion`.
- `smali/b0/C.smali`: `n(int,String,String)`, split recursivo usado para separar path.
- `smali/b0/E.smali`: callbacks que invocan limpieza.
- `smali/b0/y.smali`: callback `0x29997` que invoca limpieza.
- `smali/d0/a.smali`: `a(byte[])`, decode directo de bytes a bitmap.

## Estado

Análisis estático del APK original. No se modificó el APK, Smali ni workflow. No se capturó una transferencia real, por lo que el formato exacto del path enviado por el servidor y las reglas de actualización de recursos siguen sin confirmación runtime.


## 7. Otras familias persistentes de datos del juego

El helper `M/a.C(String)` no se usa solo para imágenes. En el APK original se encontraron lectores y escritores de conjuntos binarios que también viven en el directorio privado de la aplicación y usan el mismo sufijo `2.5.0`.

### 7.1 Tablas NR_* y marcadores de versión

El inicializador de `b0/l` lee cuatro marcadores de un byte mediante `M/a.C`:

| Archivo privado | Campo de versión en memoria |
|---|---|
| `NRdataVersion2.5.0` | `Lb0/l;->Z1:B` |
| `NRmapVersion2.5.0` | `Lb0/l;->a2:B` |
| `NRskillVersion2.5.0` | `Lb0/l;->b2:B` |
| `NRitemVersion2.5.0` | `Lb0/l;->c2:B` |

Los datos relacionados que el cliente lee y analiza desde caché incluyen:

| Clave privada (antes del sufijo) | Consumidor observado |
|---|---|
| `NR_dart` | `b0/l.w0()` |
| `NR_arrow` | `b0/l.v0()` |
| `NR_effect` | `b0/l.x0()` |
| `NR_image` | `b0/l.R()` |
| `NR_part` | `b0/l.R()` |
| `NR_skill` | `b0/l.z0()` |
| `NRmap` | `a0/a.b(DataInputStream)` analiza la tabla cargada |
| `NRskill` | `a0/a.c(DataInputStream)` analiza la tabla cargada |
| `NRitem0`, `NRitem1`, `NRitem100`, `NRitem101` | `a0/a.j()` vuelve a abrirlos y los entrega a `a0/a.h()` |

Los escritores encontrados son:

- `a0/a.a(DataInputStream)`: lee el byte de versión `NRdataVersion` y persiste `NR_dart`, `NR_arrow`, `NR_effect`, `NR_image`, `NR_part` y `NR_skill`.
- `a0/a.j(LY/a;)`: en ramas de datos concretas persiste `NRmap` + `NRmapVersion` y `NRskill` + `NRskillVersion`.
- `a0/a.h(DataInputStream, boolean)`: persiste los bloques `NRitem0`, `NRitem1`, `NRitem100`, `NRitem101` y `NRitemVersion`.

Esto demuestra que la actualización de datos del juego no depende exclusivamente del paquete de archivos -74: hay ramas de protocolo separadas que actualizan tablas con claves lógicas propias.

### 7.2 Formato de los bloques NR

`M/a.P(DataInputStream)`, usado por `a0/a.a()`, lee un int32 de longitud, crea el array y realiza una llamada a `DataInputStream.read(byte[])`. No comprueba el valor devuelto por esa lectura. En cambio, algunos caminos de `a0/a.h()` y `a0/a.j()` reconstruyen el bloque restante con `available()` + `readFully()` antes de guardarlo.

Los lectores de `b0/l` envuelven cada archivo `NR_*` en `ByteArrayInputStream` y `DataInputStream`, y parsean registros/arrays para poblar estructuras de memoria. El contenido no es una imagen PNG: son tablas binarias estructuradas que alimentan los modelos del cliente.

No se asigna todavía semántica completa a cada campo de esas tablas; los nombres de archivo y los métodos consumidores están confirmados, pero los esquemas deben documentarse por separado.

### 7.3 Otras claves persistentes identificadas

Además de las familias anteriores, se observaron estas escrituras a través de `M/a.Y`:

- `NRlink3` y `NRlink_extra` en `b0/E.m(String)` y `b0/E.p()`.
- `ImageSource` en `b0/o.b()`.
- `area_select` en `b0/F.e(ILjava/lang/Object;)`.
- Claves construidas con un ID numérico en `M/a.V(LY/a;)`.
- `x{h}bgItem{id}` y `x{h}Small{id}` en ramas de `a0/a.n(LY/a;)`, para valores de escala `h>1`.
- `x{h}blend{id}layer{layer}` en `M/a.c(Ld0/a;II)`, que comprime a PNG una imagen compuesta y la guarda en caché.

Estas claves comparten el mismo mecanismo de escritura y sufijo `2.5.0`; no todas son recursos gráficos. Algunas son tablas binarias, listas/configuración o preferencias.

### 7.4 Caché de imágenes compuestas por capas

`M/a.c(Ld0/a;II)` produce un bitmap transformado, lo comprime como PNG y lo guarda mediante `M/a.Y` con una clave `x{h}blend{id}layer{layer}`.

`M/a.d(short, Ld0/a;)` recorre las capas registradas en `Lb0/J;->A`:
- comprueba la caché en memoria `Lh0/a;->m`;
- intenta cargar el archivo privado `x{h}blend{id}layer{layer}2.5.0`;
- si no existe, genera el bitmap combinado mediante `M/a.c()` y lo guarda;
- inserta el resultado en la tabla de imágenes en memoria.

Esto es una caché derivada local, distinta de los archivos que llegan directamente del servidor.

### 7.5 Payloads de imagen por ID y variantes de pantalla

- `M/a.V(LY/a;)` contiene una rama que lee un discriminador, un int32 de ID, un short de longitud y los bytes; persiste el contenido bajo la clave decimal del ID (más `2.5.0`). El consumidor concreto de esa familia aún debe clasificarse.
- `a0/a.n(LY/a;)` tiene ramas que guardan imágenes de elementos de fondo como `x{h}bgItem{id}` y pequeñas imágenes como `x{h}Small{id}`, solo cuando `h>1`.
- Estas familias están versionadas por el sufijo del cliente y se almacenan en el mismo directorio privado plano.

No asumir que todos estos archivos se entregan por el subcomando -74. Algunos se escriben en otros branches de `a0/a.n()` o en handlers distintos.

## 8. Modelo de almacenamiento resultante

La evidencia estática permite separar, al menos, cuatro clases:

1. **Assets estáticos del APK:** `assets/x{h}/...`, `assets/mymap/`, `assets/mapBackGround/`, audio, fuentes y datos empaquetados.
2. **Recursos binarios/imágenes descargados:** archivos privados con clave basada en escala, basename o ID, y sufijo `2.5.0`.
3. **Tablas de datos versionadas:** claves `NR_*` y marcadores `NR*Version`, parseadas a arrays/objetos en memoria.
4. **Cachés derivadas y preferencias:** blends de imágenes, `bgItem`, `Small`, `ImageSource`, `NRlink*`, `area_select` y preferencias de servidor/cuenta.

El código comparte un único almacén de archivos privados para estas categorías. La limpieza `M/a.e()` elimina la mayoría de las claves salvo la pequeña lista de preferencias preservadas; por ello puede borrar recursos, tablas y marcadores de versión al mismo tiempo.

## 9. Ampliación de preguntas abiertas

- ¿Qué opcodes y condiciones exactas solicitan/entregan cada familia `NR_*`? El lector/escritor y la clave están trazados; falta congelar el esquema de cada mensaje.
- ¿Qué consume el payload almacenado por ID decimal en `M/a.V()`?
- ¿Qué ramas de `a0/a.n()` originan `bgItem` y `Small`, y cómo se relacionan con el mapa/escenario?
- ¿Los archivos `NR_*` se actualizan de forma atómica o pueden quedar mezclados entre versiones si una transferencia falla?
- ¿La versión del cliente `2.5.0` es el único namespace de caché o existe un mecanismo de migración entre versiones?


### 7.6 Named-image cache and request path (m/l.b)

A separate named-image path exists outside the outer -74 resource-file handler:

1. m/l.b(name, dictionary) looks up name in an in-memory h0/f dictionary. If absent, it creates an h0/e record.
2. It tries M/a.C("ImgByName_Erree" + name). M/a.C reads the private file whose exact name is that key plus "2.5.0". If bytes exist, byte 0 is stored in h0/e.d and the bytes are decoded through d0/a into h0/e.a.
3. If h0/e.a is still null, it decrements h0/e.c. When the countdown reaches zero or below, it sends outer 0x42 with one UTF string: the requested name. It then resets h0/e.c to 200. This is a per-name retry/throttle interval, not a transfer length.
4. The record's timestamp field h0/e.b is refreshed from f0/a.s / 1000, and the h0/e object is returned to the caller.

Important unresolved boundary:
- The only writer found for h0/e.a is m/l.b itself, from the private file. No other Smali assignment to h0/e.a was found.
- The inbound outer 0x42 branch in a0/a.n only loads the static b0/C.a short array and consumes no image name or image bytes; it does not look like the named-image response handler.
- The generic private-file writer M/a.Y stores name + "2.5.0". The outer -74/subcommand 2 path supplies a name prefixed with x{h} plus the final path segment. That does not obviously match the named-image key "ImgByName_Erree" + name, which has no x{h} prefix.

Therefore outer 0x42 is confirmed as a request-by-name signal, but the response path that populates the corresponding private cache file remains unresolved. Do not claim that outer -74 is its response without evidence. The feature may use another response route, an older/legacy path, or server-side behavior not represented by the handlers inspected so far.

Sources: m/l.smali:125–508; M/a.smali:296–370 (C), 2721–2765 (O), 9285–9345 (Y); a0/a.smali:41617–41623 (outer 0x42 branch).
