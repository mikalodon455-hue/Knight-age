# Sección 05 — Búsqueda transversal de operaciones de gestión de personaje

## Objetivo y límites

Este documento registra la búsqueda de operaciones posteriores al roster inicial: eliminar un personaje, renombrarlo, cambiar entre personajes y persistir una selección de personaje separada del servidor.

No reabre:
- el roster `0x18/0x7F`, `a0/a.y/r`, `b0/E.q/r`, cache ni servidor seleccionado;
- la previsualización `b0/D` ni el renderer/avatar `b0/e`/`b0/J);
- el formulario de creación `b0/j);
- el parser de mundo `a0/a.g` reservado como Sección 06;
- el sistema separado de eliminación de cuenta.

Juego: Chú Bé Rồng Online 2.5.0  
Paquete: `com.bluedragonss.boysss`  
APK original SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`

Método: búsqueda estática transversal en el Smali decodificado y revisión de los puntos de UI/protocolo identificados en los documentos de roster y creación. No hubo ejecución runtime ni tráfico real.

## Resultado ejecutivo

**No se localizó una operación cliente dedicada para borrar un personaje individual, renombrarlo o cambiar a otro personaje dentro del mismo servidor.** La UI de preview del roster ofrece Select/Back/cambio de servidor; el roster representa una sola ranura por servidor y no expone un ID de personaje independiente. La única persistencia identificada es la selección de servidor (`svselect`) y el cache serializado de roster (`NRlink_extra`), no una selección separada de personaje.

La búsqueda sí encontró un texto **“Delete account”** en el menú de juego `b0/y.P0()`. Es una acción de eliminación de cuenta, no una operación de personaje individual; se deja fuera de este bloque y no se le asigna semántica adicional. También queda una ruta de callback no clasificada que envía `-28/0x29 + int`; no se la etiqueta como borrado/renombrado de personaje sin seguir el flujo de cuenta correspondiente.

## 1. Búsqueda de etiquetas y controles

Se buscaron términos y variantes visibles en el Smali, incluyendo:
- inglés: `delete character`, `delete player`, `rename`, `change name`, `remove character`;
- indonesio: `hapus`, `ganti nama`, `ubah nama`, `nama karakter`;
- vietnamita: `xóa nhân vật`, `đổi tên`, `nhân vật`.

Resultados relevantes:
- `Z/Y.smali` contiene las etiquetas de creación: “Nama karakter”, “Nama karakter tidak dimasukkan”, “Nama karakter terlalu pendek” y “Nama karakter tidak bisa lebih dari 15 huruf” (aprox. líneas 3321–3345).
- No se encontró una etiqueta “Delete character”, “Rename character” ni equivalente.
- La cadena “Delete account” existe en `Z/Y.d` (aprox. línea 2509) y también en la tabla de cadenas inglesa `Z/S`. Su único consumidor visible es `b0/y.P0()` (aprox. líneas 15109–15117), donde se agrega al menú de juego si `h0/c.c` está activo.
- El botón de previsualización del roster está documentado en `section-05-character-roster-opcode-0x18-0x7f.md`: eventos 100 Select, 101 Back y 102 cambiar servidor. No aparece un cuarto botón de eliminar/renombrar.

Esto no prueba que el servidor no tenga comandos administrativos ocultos; prueba que no se encontró un control cliente dedicado en el flujo de roster/preview inspeccionado.

## 2. Modelo y persistencia

La documentación de roster demuestra:
- `b0/E.r[]` contiene una sola ranura `b0/e` por índice de servidor.
- `b0/E.B` es el índice de servidor elegido y se usa para host/puerto/nombre y para acceder a `r[B]`.
- `svselect` persiste el índice del servidor, no un ID de personaje.
- `NRlink_extra` serializa `q[]` y los descriptores de preview; la búsqueda en Smali no encontró un lector de esa clave.

No se encontró una preferencia adicional tipo `selectedCharacterId`, un índice de personaje dentro de una lista anidada ni un campo independiente que se envíe al pulsar Select. La selección de preview conduce al login del servidor elegido; la asociación cuenta+servidor→personaje se deja al servidor.

## 3. Campo de nombre del modelo b0/e

Se siguieron referencias a `Lb0/e;->X:Ljava/lang/String;` en todo el Smali:
- El parser de roster asigna el UTF recibido a `b0/e.X`.
- `b0/D` copia `X` para mostrar el nombre en la preview.
- El resto de referencias están en renderizado, mensajes y operaciones de entidades del mundo (`b0/y`, `b0/l`, `b0/e`, etc.).
- No se encontró un editor de nombre de personaje que lea un nuevo texto de UI y lo escriba de vuelta a un registro de roster.

El campo `X` es el nombre mostrado del objeto `b0/e`; su existencia y uso en entidades del mundo no demuestran una operación de renombrado.

## 4. Protocolo saliente: ausencia de operación identificada

La petición explícita de creación es `-28/2` (documentada en `character-selection-flow.md` y en `section-05-create-character-response-and-world-entry.md`). La búsqueda de otros usos del helper `a0/b.a0(B)`, que construye paquetes externos `-28` con un subcomando, encontró subcomandos usados por otras acciones de juego/recursos (`0x06`, `0x07`, `0x08`, `0x0A`, `0x0D`, `0x10`, `0x29)); no se encontró uno que pueda identificarse con certeza como borrar o renombrar un personaje individual.

Hay una rama callback `f0/a.e`, evento `0xD8E47`, que:
- convierte el payload String a entero;
- crea un paquete externo `-28` con subcomando `0x29`;
- escribe un `int` y lo envía.

No se encontró en esta búsqueda un enlace directo entre ese callback y el roster `b0/E.r[]), la preview `b0/D) o el nombre `b0/e.X`. Por ello se registra como **comando no clasificado**, no como eliminación/renombrado de personaje. La coincidencia del subcomando `0x29` con un texto “Delete account” en otro menú no basta para atribuir la misma semántica sin reconstruir el flujo de cuenta.

## 5. Exclusión explícita: “Delete account” no es “Delete character”

`b0/y.P0()` arma opciones del menú de juego y, bajo el flag `h0/c.c`, añade la etiqueta `Z/Y.d = "Delete account"`. Este punto:
- vive en el menú de juego `b0/y`, no en la pantalla de preview `b0/D`;
- no se refiere a un registro individual de `b0/E.r[B]`;
- no permite inferir si elimina una cuenta completa, solicita una confirmación o delega a una acción del servidor sin seguir su propio callback.

El flujo de eliminación de cuenta queda separado y no se documenta como gestión de personaje. Su investigación se coordina en otro bloque para evitar mezclar el alcance.

## 6. Conclusión y estado

Búsqueda negativa completada para el flujo cliente de roster/preview:
- no se encontró botón/handler dedicado para borrar un personaje;
- no se encontró editor/handler dedicado para renombrarlo;
- no se encontró selección de varios personajes por servidor;
- no se encontró persistencia local de un ID/índice de personaje separado de `svselect`;
- sí existe una acción de eliminación de cuenta en otro menú, y un callback `-28/0x29 + int` aún no clasificado, ambos fuera de este alcance.

**Conclusión estricta:** el APK 2.5.0 inspeccionado expone un roster con una ranura por servidor, preview y entrada mediante login. No se encontró una interfaz cliente de gestión individual posterior del personaje. Esto no descarta comandos server-side o rutas ocultas; simplemente no están demostrados en el código cliente revisado.

No se modificó el APK. No se ejecutó REA/runtime ni se validó ningún comando contra el servidor oficial.


La acción separada `Delete account` ya está reconstruida hasta el límite de red en [`account-deletion-client-flow.md`](account-deletion-client-flow.md). El cliente la expone solo cuando el servidor activa `h0/c.c`, y al seleccionarla envía opcode `0x45` sin payload. No debe confundirse con borrar un personaje individual; el efecto final en servidor no está demostrado por el APK.
