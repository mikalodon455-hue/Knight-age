# Inventario estructural del APK original — Chú Bé Rồng Online 2.5.0

## Alcance y fuente

Este inventario se realizó sobre el árbol `decoded-original/` recuperado de `decoded-project-original.zip` en el artefacto de Actions 49446119356. El APK de origen es `com.bluedragonss.boysss`, versionName 2.5.0, versionCode 292, SHA-256:

```text
10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448
```

La nota describe estructura y rutas de carga observables. No atribuye significado funcional a directorios o archivos ofuscados solo por su nombre y no usa el APK optimizado como fuente.

## Resumen cuantitativo

| Área del proyecto Apktool | Archivos | Tamaño total |
|---|---:|---:|
| `assets/` | 2.842 | 45.729.395 bytes |
| `res/` | 218 | 389.987 bytes |
| `smali/` | 580 | 10.045.006 bytes |
| `original/` | 1 | 6.368 bytes |
| `unknown/` | 43 | 51.322 bytes |

El árbol raíz también contiene `AndroidManifest.xml` y `apktool.yml`.

No se encontró directorio `lib/` en el proyecto decodificado ni entradas `lib/...` dentro del APK original inspeccionado. Por tanto, en esta versión no hay bibliotecas nativas ABI empaquetadas que inventariar.

## Manifest y componentes Android

Identidad y configuración observadas:

- Manifest package: `com.bluedragonss.boysss`.
- Activity de entrada: `com.blue.dragonball.MainActivity`.
- La activity principal está declarada `exported=true`, con intent MAIN/LAUNCHER.
- `screenOrientation=sensorLandscape`.
- `installLocation=preferExternal`.
- Apktool reporta minSdk 24, targetSdk 35, versionCode 292 y versionName 2.5.0.
- `MainActivity` conserva una referencia estática al `AssetManager` en `MainActivity.e`.

Permisos declarados:

- `android.permission.INTERNET`
- `android.permission.DISABLE_KEYGUARD`
- `android.permission.READ_PHONE_STATE`
- `android.permission.ACCESS_NETWORK_STATE`
- `com.android.vending.BILLING`
- Permiso propio `com.bluedragonss.boysss.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`

Componentes del manifest:

| Tipo | Nombre | Exportado |
|---|---|---|
| Activity | `com.blue.dragonball.MainActivity` | Sí |
| Activity | `com.android.billingclient.api.ProxyBillingActivity` | No |
| Activity | `com.android.billingclient.api.ProxyBillingActivityV2` | No |
| Activity | `com.google.android.gms.common.api.GoogleApiActivity` | No |
| Service | `com.google.android.datatransport.runtime.backends.TransportBackendDiscovery` | No |
| Service | `com.google.android.datatransport.runtime.scheduling.jobscheduling.JobInfoSchedulerService` | No |
| Receiver | `com.google.android.datatransport.runtime.scheduling.jobscheduling.AlarmManagerSchedulerBroadcastReceiver` | No |

No se declararon providers en el manifest inspeccionado. Los metadatos incluyen Google Play Billing Client 7.0.0, Google Play Services y el backend CCT de Android Data Transport.

## Topología Smali

El proyecto original contiene 580 archivos `.smali` en un único directorio `smali/` (no se observaron `smali_classes2/` u otros secundarios en esta versión).

Las raíces con más clases son:

| Raíz | Archivos | Observación |
|---|---:|---|
| `com` | 100 | Incluye `com/blue/dragonball/MainActivity`, billing y clases Google |
| `androidx` | 57 | Dependencias AndroidX |
| `Z` | 50 | Código con nombres ofuscados |
| `b0` | 37 | Código con nombres ofuscados |
| `H` | 29 | Código con nombres ofuscados |
| `G` | 26 | Código con nombres ofuscados |
| `s` | 24 | Código con nombres ofuscados |
| `A` | 16 | Código con nombres ofuscados |
| `g` | 16 | Código con nombres ofuscados |
| `m` | 16 | Código con nombres ofuscados |

El resto se distribuye entre más de cuarenta raíces pequeñas. Esta tabla es un índice físico, no una asignación de responsabilidades funcionales. Para el análisis del cliente, cada clase debe seguirse desde sus callers y sus escrituras/lecturas de estado.

## Recursos Android convencionales: res/

`res/` contiene 218 archivos:

- 134 XML.
- 82 PNG.
- 1 archivo `.binarypb`.
- 1 archivo sin extensión.

Hay recursos drawable en densidades Android (hdpi, xhdpi, xxhdpi, xxxhdpi y otras), layouts, menús, valores multilenguaje, raw, XML y color. Estos recursos deben distinguirse de `assets/`, que contiene la mayor parte del material gráfico/datos propios del juego.

## Assets: inventario

`assets/` contiene 2.842 archivos, aproximadamente 45,7 MB:

| Tipo de archivo | Cantidad |
|---|---:|
| `.png` | 2.718 |
| Sin extensión | 87 |
| `.wav` | 26 |
| `.mp3` | 7 |
| `.ttf` | 3 |
| `.txt` | 1 |

Los directorios de primer nivel son:

- `x1/`, `x2/`, `x3/`, `x4/`: cuatro árboles de recursos paralelos.
- `mymap/`: seis archivos binarios visibles.
- `sound/`: 30 archivos de audio.
- `music/`: 3 archivos de audio.
- `myfont/`: tres TTF y cuatro ficheros de fuentes/datos sin extensión.
- `info.txt`: pese a la extensión, el encabezado es de un archivo RAR v4; contiene una entrada cuyo nombre registrado es `info_4.txt`. No se extrajo ni se asignó significado al contenido en este bloque.

Conteo por árbol:

| Árbol | Archivos | Carpetas destacadas |
|---|---:|---|
| `x1/` | 407 | SmallImage, bg, e, effectdata, img, mainImage, myfont, radar, t |
| `x2/` | 313 | SmallImage, bg, e, effectdata, mainImage, myfont, radar, t |
| `x3/` | 1.467 | SmallImage, bg, e, effectdata, img, mainImage, mapBackGround, myfont, pc, radar, t, tWater |
| `x4/` | 608 | SmallImage, bg, e, effectdata, img, mainImage, mapBackGround, myfont, pc, radar, tWater |

Las carpetas no son copias exactas: los árboles difieren en cantidad y en las rutas relativas presentes. No se debe asumir que cada carpeta tiene el mismo inventario.

### Selección del árbol x1–x4

La selección de recursos estáticos por escala sí está demostrada por el código:

1. `La0/b.h` está inicializado a 1.
2. En `com/blue/dragonball/MainActivity.onCreate()`, el cliente obtiene ancho y alto del display y puede asignar `La0/b.h` a 2, 3 o 4 según umbrales de dimensiones.
3. `h0/c.d(String)` construye la ruta `/x{La0/b.h}{rutaRelativa}` y la abre con el `AssetManager` guardado en `MainActivity.e`.
4. `d0/a.c()` y `d0/a.e()` dividen las dimensiones del bitmap por `La0/b.h`.

Los umbrales estáticos observados en `MainActivity.onCreate()` son:

- `h=4`: ancho ≥ 1280 y alto ≥ 960.
- `h=3`: ancho ≥ 720 y alto ≥ 960, o ancho ≥ 960 y alto ≥ 720.
- `h=2`: ancho > 400 y alto > 600, o ancho > 600 y alto > 400.
- Si no se cumple ninguno, conserva el valor inicial `h=1`.

Por tanto, `x1`–`x4` son variantes de escala seleccionadas según dimensiones del dispositivo; no se debe describirlas como niveles de calidad gráfica sin evidencia adicional.

### Codificación de imágenes

El loader `h0/c.d(String)` no trata todas las imágenes de la misma manera:

- Abre el archivo en `assets/x{h}/...`.
- Lee sus bytes.
- Aplica `h0/c.j(byte)` a cada byte.
- Intenta decodificar el resultado con `d0/a.a(byte[])` / `BitmapFactory.decodeByteArray`.
- Si no obtiene bitmap, vuelve a abrir el mismo asset y usa `BitmapFactory.decodeStream` directamente.

La clave cíclica de siete bytes en `h0/c.b` es:

```text
EA 02 0C 04 05 02 F6
```

El método `h0/c.j(byte)` XOR-ea cada byte con la clave y avanza cíclicamente. El análisis de los 2.718 archivos con extensión PNG encontró:

- 2.207 comienzan directamente con la firma PNG.
- 511 no tienen firma PNG en reposo, pero sí la obtienen tras aplicar el XOR cíclico anterior.
- No se encontraron PNG con extensión que quedaran sin firma después de ambas comprobaciones.

Esto confirma que una parte de los PNG del APK está ofuscada mediante XOR simple y se decodifica en tiempo de carga. No implica cifrado criptográfico ni prueba que todos los datos de recursos descargados usen el mismo formato.

## Recursos de mapa y lectura directa de assets

Hay una ruta de lectura distinta para ciertos datos de mapa:

- `M/a.Q(String)` quita una barra inicial si existe y llama directamente a `MainActivity.e.open(path)`. No añade el prefijo `x{h}` ni aplica el XOR del loader `h0/c.d`.
- `b0/D.j(byte[])` construye rutas `/mymap/{id}` y lee los archivos como `DataInputStream`; el método actualiza estructuras estáticas de `Z/v`.
- `b0/D.k(byte[])` construye rutas `/mymap/mapTable{id}` y usa también la carpeta `/mapBackGround/`.
- En el APK original se observaron `mymap/39`, `mymap/40`, `mymap/41` (706 bytes cada uno) y `mapTable39`, `mapTable40`, `mapTable41` (50–80 bytes).

En esta nota se confirma el acceso a esas rutas y el formato binario a nivel de archivo; no se asigna todavía semántica a cada campo de mapa ni se afirma que esos seis ficheros representen todos los mapas que el servidor puede entregar.

## Otros datos y límites

- `assets/sound/` contiene 30 archivos; `assets/music/` contiene 3.
- `assets/myfont/` contiene `barmeneb.ttf`, `chelthm.ttf`, `staccato.ttf` y cuatro archivos de datos sin extensión (`number`, `tahoma_7`, `tahoma_7b`, `tahoma_8b`).
- `assets/info.txt` es RAR v4, no texto plano.
- `unknown/` contiene 43 archivos de metadatos/dependencias (Kotlin, AndroidX, Google Play Services, Billing y Data Transport, entre otros).
- `original/` conserva `AndroidManifest.xml` original de Apktool.
- `apktool.yml` registra Apktool 3.0.3, minSdk 24, targetSdk 35 y los recursos que Apktool no comprime (`arsc`, `mp3`, `png`, `wav`, además de ciertos ficheros raw de Billing).

No se inspeccionó el contenido interno de cada uno de los 2.842 assets ni se identificó el significado de todos los archivos sin extensión. Ese trabajo debe hacerse por familias y con referencias a sus consumidores Smali, no por inferencia de nombres.

## Evidencias y referencias de código

- Manifest: `decoded-original/AndroidManifest.xml`.
- Metadata Apktool: `decoded-original/apktool.yml`.
- Activity y selección de escala: `smali/com/blue/dragonball/MainActivity.smali`, `onCreate(Bundle)`.
- Campo de escala: `smali/a0/b.smali`, `h:I`.
- Loader de imágenes por escala y XOR: `smali/h0/c.smali`, `d(String)`, `j(byte)`; clave estática `b:[B`.
- Bitmap y dimensiones: `smali/d0/a.smali`, `a([B)`, `c()`, `e()`.
- Apertura directa de assets: `smali/M/a.smali`, `Q(String)`.
- Lectura de datos de mapa: `smali/b0/D.smali`, `j([B)`, `k([B)`.
- SHA-256 del APK original: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

## Conclusiones de este bloque

1. El APK contiene un conjunto considerable de recursos estáticos propios del juego: 2.842 assets y 218 recursos Android convencionales.
2. La selección de `x1`–`x4` depende de un factor `La0/b.h` calculado en el arranque a partir de dimensiones del display.
3. Parte de las imágenes PNG está ofuscada con XOR cíclico de siete bytes; el loader soporta tanto bytes transformados como PNG en claro.
4. Los datos `mymap` y `mapTable` siguen una ruta distinta de apertura directa del AssetManager.
5. No se encontraron bibliotecas nativas empaquetadas en el APK.
6. La presencia de assets en el APK no demuestra que todos los recursos del mundo o los datos dinámicos se obtengan localmente. La frontera entre recursos embebidos y recursos servidos por backend requiere continuar trazando los loaders y el protocolo de recursos.
