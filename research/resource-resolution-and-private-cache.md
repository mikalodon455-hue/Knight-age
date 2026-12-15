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
