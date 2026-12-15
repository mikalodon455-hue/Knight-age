# Recuperación del análisis REA y del Smali del APK original

## Propósito

Esta nota indica cómo recuperar los resultados de REA y el proyecto Apktool decodificado **del APK original de Chú Bé Rồng Online**. Su propósito es evitar que una investigación cite por error el proyecto optimizado como si fuera el original.

## Fuente de verdad y versión

El artefacto de referencia analizado en la verificación de este procedimiento corresponde a:

- Juego: Chú Bé Rồng Online.
- Package: `com.bluedragonss.boysss`.
- Version name: `2.5.0`.
- Version code: `292`.
- APK original dentro del artefacto: `input/game-original.apk`.
- SHA-256 confirmado: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

No sustituir esta referencia por `Chú-Be-Rong-2.5.0-optimized.apk`.

## Dónde obtener el artefacto

Workflow de GitHub Actions:

- Archivo: `.github/workflows/apktool-inspect.yml`.
- Nombre mostrado en Actions: **Build optimized Chú Bé Rồng APK**.
- Artefacto cargado por el workflow: `chube-rong-2.5.0-optimized-test`.
- Retención configurada en `actions/upload-artifact@v4`: 7 días.

Pasos para recuperarlo:

1. Abrir la pestaña **Actions** del repositorio.
2. Elegir **Build optimized Chú Bé Rồng APK**.
3. Abrir una ejecución exitosa correspondiente al APK 2.5.0 / code 292.
4. En la página de la ejecución, bajar a la sección **Artifacts**.
5. Descargar `chube-rong-2.5.0-optimized-test`.
6. Descomprimir el ZIP localmente.

Ejecución concreta usada para verificar las rutas:

- Run: [49446119356](https://github.com/mikalodon455-hue/Knight-age/actions/runs/49446119356).
- Artifact ID: `16836048985`.
- Commit de ejecución: `ae341101759c55794819f5cbf5214099108890d1`.
- Resultado: `success`.
- Artifact name: `chube-rong-2.5.0-optimized-test`.

El enlace de una ejecución es estable; los artefactos descargables caducan según la retención del workflow. Para análisis nuevos, utilizar la ejecución exitosa más reciente cuyo SHA del APK original coincida con la versión que se está estudiando.

## Dónde está REA

Dentro del ZIP del artefacto, los resultados ejecutados contra el APK original están en:

```text
report/
└── rea-original/
    ├── package.json
    ├── package.stderr
    ├── package.exit
    ├── class-<nombre>.json
    ├── class-<nombre>.stderr
    ├── class-<nombre>.exit
    ├── method-<clase>-<método>.json
    ├── method-<clase>-<método>.stderr
    └── method-<clase>-<método>.exit
```

- `package.json`: inspección general del paquete.
- `class-*.json`: inspección de clases seleccionadas.
- `method-*.json`: inspección de métodos seleccionados.
- `.stderr`: salida de error/diagnóstico de cada invocación.
- `.exit`: código de salida; `0` indica que esa invocación terminó correctamente.

En el artefacto de verificación del run 49446119356 se encontraron 23 archivos `.exit` en `report/rea-original/`, todos con valor `0`. Esto valida esas 23 invocaciones concretas, no significa que REA haya analizado automáticamente todos los métodos del APK.

**No confundir con `report/rea/`:** esa carpeta contiene el subconjunto de inspecciones ejecutadas contra el APK optimizado. Para explicar el comportamiento original, comenzar siempre por `report/rea-original/` y contrastar el resultado con Smali original.

## Dónde está el Smali original

En el nivel raíz del ZIP del artefacto se encuentra:

```text
decoded-project-original.zip
```

Al descomprimir ese ZIP, el proyecto Apktool está bajo:

```text
decoded-original/
├── AndroidManifest.xml
├── apktool.yml
├── assets/
├── original/
├── res/
├── smali/
└── unknown/
```

El código Smali original está en:

```text
decoded-original/smali/
```

El artefacto verificado contiene **580 archivos `.smali`** en ese directorio. En esta versión el árbol original inspeccionado tiene un directorio `smali/`; si una versión futura contiene `smali_classesN/`, conservar y revisar también esos directorios.

La ruta de un archivo se expresa desde la raíz del proyecto decodificado, por ejemplo:

```text
decoded-original/smali/a0/a.smali
decoded-original/smali/b0/e.smali
decoded-original/smali/G/i.smali
```

Al documentar un hallazgo, registrar el path, clase, firma exacta del método y líneas Smali. Mantener el hash del APK de origen asociado a la evidencia.

## Qué contiene también el artefacto

El ZIP principal contiene, además:

- `input/game-original.apk`: APK original descargado por el workflow.
- `Chú-Be-Rong-2.5.0-optimized.apk`: APK experimental reconstruido; no es la fuente de verdad.
- `decoded-project-original.zip`: proyecto decodificado antes de aplicar parches.
- `decoded-project-optimized.zip`: proyecto decodificado después de aplicar los parches.
- `report/original-sha256.txt`: hash del APK original.
- `report/original-vs-optimized-smali.tsv`: comparación por archivo Smali.
- `report/original-vs-optimized-summary.txt`: resumen de diferencias.
- `report/rea-original/`: análisis REA del original.
- `report/rea/`: análisis REA del APK optimizado.

En el run 49446119356, la comparación informó 580 archivos originales y 580 optimizados: 571 sin cambios, 9 cambiados, 0 añadidos y 0 eliminados. Los nueve cambios se encuentran en la variante experimental y no deben atribuirse al APK original.

## Cómo prepara el workflow REA

En `.github/workflows/apktool-inspect.yml` la secuencia relevante es:

1. Descarga el APK de `com.bluedragonss.boysss` con `versionCode=292` a `input/game-original.apk`.
2. Registra el hash SHA-256.
3. Decodifica con Apktool 3.0.3 en `decoded/`.
4. Copia el resultado intacto a `decoded-original/` antes de aplicar cualquier parche.
5. Configura Node.js 24.11.0.
6. Instala `rea-agents@4.1.0` globalmente.
7. Descarga el motor JADX headless MCP 0.7.1 en `$HOME/.local/share/rea/android/jadx-headless-mcp-0.7.1-all.jar` y verifica su SHA-256.
8. Define `REA_JADX_MCP_JAR` y `REA_JADX_OPERATION_TIMEOUT_MS=600000`.
9. Ejecuta `rea inspect-android-package`, `rea inspect-android-class` y `rea inspect-android-method` usando explícitamente `input/game-original.apk`, guardando la salida en `report/rea-original/`.
10. Ejecuta análisis separados sobre el APK optimizado y los guarda en `report/rea/`.
11. Empaqueta el proyecto original, el optimizado y los reportes en el artefacto de Actions.

El workflow actual es una automatización histórica combinada: también construye un APK experimental. Que la ejecución termine en `success` demuestra que las etapas de CI finalizaron; no demuestra que el juego funcione en un dispositivo ni que REA haya cubierto clases/métodos no solicitados.

## Regla de uso para las investigaciones

- **Para comportamiento original:** usar `input/game-original.apk`, `decoded-project-original.zip`, `decoded-original/smali/` y `report/rea-original/`.
- **Para estudiar el efecto de un parche:** comparar explícitamente con `decoded-project-optimized.zip` y `report/rea/`, dejando claro que es una comparación experimental.
- Nunca citar un resultado del árbol optimizado como evidencia directa del comportamiento original.
- Si un `.exit` no es cero, revisar su `.stderr` y no dar por válida esa inspección.
- Antes de documentar un nuevo bloque, revisar el canal PR #1 de coordinación para evitar solapamientos.

## Estado de verificación

- [x] Nombre del workflow y ubicación confirmados.
- [x] Nombre del artifact y retención confirmados.
- [x] Run de referencia exitoso y artifact descargado.
- [x] SHA-256 del APK original comprobado.
- [x] Carpeta REA original localizada y códigos de salida revisados.
- [x] ZIP del proyecto Apktool original localizado.
- [x] Conteo de Smali original contrastado.
- [x] Separación entre original y optimizado comprobada.
