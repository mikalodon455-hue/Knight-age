# Sección 08 — Chat y mensajería in-game

**Estado:** reconstrucción del lado cliente basada en Smali estático del APK original.  
**APK objetivo:** Chú Bé Rồng 2.5.0, versionCode 292, paquete com.bluedragonss.boysss.  
**SHA-256 del APK original:** 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448.

## 1. Alcance y criterio de evidencia

Este documento reconstruye el sistema de mensajería de extremo a extremo en el cliente: entrada de texto, callbacks, paquetes salientes, handlers entrantes, modelo de mensaje, colas, listas recientes, renderizado y límites de persistencia.

No se vuelve a estudiar el framework Android de entrada de texto: la clase h0/i y su puente EditText están documentados en android-text-input-bridge.md. Aquí se describe únicamente cómo el chat utiliza ese puente.

Tampoco se reconstruye el motor genérico de diálogos b0/w, el efecto m/b ni el render de burbujas de texto ancladas a entidades que está cubriendo la Sección 07. Cuando el chat comparte estructuras con esas áreas, se registra el contrato y se deja el detalle interno fuera de esta sección.

**Convención:** “demostrado” significa que la ruta estática está conectada en Smali. No se ejecutó el juego, no se capturó tráfico real y no se probó ningún servidor. Los nombres semánticos de opcodes que no están confirmados por el servidor se mantienen descriptivos y prudentes.

## 2. Resumen arquitectónico

El cliente no implementa un único objeto que sea simultáneamente input, historial y transporte. El sistema está repartido en estas piezas:

| Pieza | Responsabilidad demostrada |
|---|---|
| h0/b | Controlador de entrada de chat: abre/cierra el input, mantiene el contexto de envío, limita la frecuencia y llama al callback. |
| h0/i | Input Android/teclado subyacente. Se reutiliza como dependencia; véase android-text-input-bridge.md. |
| b0/m | Contrato de callback: a() y b(texto, contexto). |
| b0/l | Callback del chat en el mundo: envía el chat general o responde a un privado. |
| b0/y | Callback de formularios del menú: mensaje privado, chat de clan y World Channel premium, además de otros formularios. |
| a0/b.j(int,String) | Serializador/transmisor de mensaje privado. |
| a0/b.m(int,int,String) | Serializador de submensajes del opcode -0x33; el contexto de chat de clan usa subopcode 0 + texto. |
| a/c | Modelo y lista estática de mensajes/eventos del chat de clan. |
| b0/q | Contenedor visual/cola de mensajes. Hay dos instancias estáticas en b0/l: E2 y F2. |
| Z/j | Cola de registros de mensaje y renderer del mensaje actual. |
| b0/p | Registro individual de texto y metadatos de visualización/remitente. |
| b0/y.a0 | Lista en memoria de mensajes privados recientes con datos del remitente; alimenta la vista de mensajes recientes. |
| a0/a.n | Dispatcher principal de paquetes entrantes; contiene las rutas 0x5C, 0x5E, -25 y -51. |
| a0/a.q | Parser de registros del canal de clan, con tipos de mensaje/evento. |

### Dos buckets de visualización, no dos protocolos equivalentes

b0/l crea dos instancias de b0/q en su inicializador estático:

- E2: feed general. Recibe texto de varias rutas, incluidos mensajes sin remitente explícito y avisos generados por otros subsistemas.
- F2: feed de mensajes privados. Recibe mensajes cuyo paquete incluye un remitente identificado. Su campo o conserva el ID del último remitente privado recibido.

E2 no es un historial puro de mensajes escritos por jugadores: también recibe avisos de objetos, combate, habilidades, objetos y otros subsistemas. Por eso se denomina aquí “feed general”, no “chat público puro”.

El chat de clan no usa E2/F2: mantiene su propia lista estática La/c.m y se dibuja en la vista de clan de b0/y. El World Channel premium tiene un contexto de input propio en b0/y y un paquete saliente separado (-71); no se identificó un bucket de historial exclusivo para él.

Referencias: b0/l.smali, líneas 878–891; b0/q.smali, constructor y métodos a/b/c/d.

## 3. Protocolo observado

### 3.1 Envío: mensaje general

Ruta principal: b0/l.b(String,String), invocada por el callback del controlador h0/b.

1. h0/b entrega el texto y su contexto al callback b0/l.
2. Si el contexto es G2 (“Chat dengan pemain”, literal de la localización: “Chat con jugador”), la ruta no es general: se procesa como privado, descrito más abajo.
3. En cualquier otro contexto, el método ignora texto vacío.
4. Crea un paquete LY/a con opcode 0x2C.
5. Escribe un único campo UTF con el texto.
6. Envía el paquete por la conexión activa mediante g0/b.j.

El paquete general no añade ID de remitente, destinatario ni selector de canal. El remitente queda implícito en la sesión/conexión. No se ve un eco local: b0/l.b no inserta el texto en E2 antes de enviar.

Hay tres comparaciones locales de texto antes del envío:
- pingABCD activa operaciones locales de diagnóstico/ping y alterna b0/l.c4; el método continúa y también envía el texto por 0x2C.
- icon y big se comparan, pero en este método no se transforma el cuerpo ni se agrega un campo al paquete. Su semántica final queda del lado servidor/no demostrada.
- No se encontró una selección explícita de canal dentro del payload 0x2C.

Referencia: b0/l.smali, método b(String,String), líneas 24069–24405; creación de 0x2C y writeUTF cerca de 24290–24320.

### 3.2 Envío: mensaje privado

Serializador central: a0/b.j(int,String).

Payload demostrado:
1. Opcode firmado -0x48, equivalente a -72.
2. writeInt(recipientId).
3. writeUTF(messageText).
4. Envío por g0/b.j sobre la conexión actual.

El método atrapa excepciones, imprime el stack trace y libera el paquete. No se observa una cola de reintentos, estado de entrega ni callback de confirmación.

Hay dos rutas de UI que llegan a este mismo serializador:

**A. Respuesta desde el chat del mundo**
- Z/j.e(ILjava/lang/Object;) recibe el evento 0x3E8 y abre el controlador h0/b con el contexto G2.
- El callback activo es b0/l.
- b0/l.b detecta G2 y toma el destinatario desde b0/l.F2.o.
- Si ese ID coincide con el ID del jugador local (b0/e.a0().y), aborta el envío.
- En otro caso llama a a0/b.j(F2.o,texto).

F2.o se asigna al recibir un mensaje privado identificado, en b0/q.b. Por tanto, esta ruta responde al último remitente privado que actualizó F2.o; no selecciona el destinatario desde cada registro histórico individual.

**B. Respuesta desde la lista de mensajes recientes**
- b0/y.e(ILjava/lang/Object;) maneja el evento 0x1F41 de un registro b0/p.
- Abre su propio h0/b, configura el callback b0/y, establece el contexto G2 y prepara un placeholder localizado con el nombre del remitente.
- b0/y.b(String,String), en la rama G2, obtiene el registro seleccionado y extrae b0/p.c.y como ID del destinatario.
- La ruta de estado D == 8 selecciona desde b0/y.a0, la lista de mensajes privados recientes.
- La rama D == 11 intentaría seleccionar desde b0/y.c0; sin embargo, c0 se inicializa vacío y no se encontró ningún productor que lo alimente en el árbol Smali. Se marca como ruta no demostrada/posiblemente heredada, no como una función operativa confirmada.
- Comprueba que el destinatario no sea el jugador local y llama al mismo a0/b.j(id,texto).

Referencias:
- a0/b.smali, método j(int,String), líneas 6795–6926.
- b0/l.smali, método b(String,String), líneas 24069–24405.
- Z/j.smali, método e(ILjava/lang/Object;), líneas 2157–2193.
- b0/y.smali, método b(String,String), líneas 29450–31442; rama G2 y selección de a0/c0 alrededor de 30350–30495.
- b0/y.smali, método e(ILjava/lang/Object;), líneas 35423–40161; apertura del input para un registro alrededor de 36404–36590.
- Z/Y.smali, inicialización de G2 alrededor de 1727 y 4749.

### 3.3 Recepción: paquete 0x5C

El dispatcher a0/a.n(LY/a;)V enruta el opcode 0x5C a sswitch_2.

Orden de lectura:
1. readUTF(): nombre del remitente.
2. readUTF(): texto del mensaje.
3. El texto pasa por b0/C.c antes de mostrarse.
4. Si el nombre del remitente está vacío:
   - No se leen los campos de identidad/avatar posteriores.
   - El texto se agrega a E2 mediante b0/q.a.
   - Se trata como aviso sin remitente identificado en el cliente; el significado exacto lo decide el servidor.
5. Si el nombre no está vacío:
   - readInt(): ID del remitente.
   - readShort() cinco veces: cinco valores de apariencia/identificación usados para construir el descriptor b0/e.
   - readByte(): flag adicional. El cliente lo invierte al convertirlo a booleano (true cuando el byte leído es cero); la semántica del flag no está demostrada.
   - Construye un objeto b0/e parcial con ID, nombre y los cinco shorts.
   - Envía el texto, el descriptor y el booleano a b0/l.F2.b(texto,remitente,flag).
   - La ruta se clasifica como mensaje privado identificado.

El objeto b0/e creado aquí debe entenderse como descriptor de remitente para la interfaz: este paquete solo aporta el ID, nombre y cinco shorts de apariencia. No demuestra que se esté creando o insertando una entidad completa del mundo.

Referencias: a0/a.smali, método n(LY/a;)V, sswitch_2 alrededor de 34815–34995; b0/q.smali, método b(String,b0/e,boolean), líneas 330–362.

### 3.4 Recepción: paquetes -25 y 0x5E

Dos rutas adicionales del dispatcher leen un solo UTF y agregan el texto a E2:

- Opcode firmado -25: pswitch_6, alrededor de a0/a.smali línea 20666.
- Opcode 0x5E: sswitch_1, alrededor de a0/a.smali línea 34795.

Ambas usan b0/q.a(0,texto). No incluyen nombre/ID del remitente ni metadatos de destinatario en el payload que consume este handler. Por eso el cliente no puede clasificarlas por sí solo como “mensaje de jugador” o “anuncio de sistema” únicamente a partir de esos campos. Es posible que el texto ya llegue formateado desde el servidor, pero eso no se prueba estáticamente.

### 3.5 Feed general: productores que no son chat de jugador

El feed E2 también se alimenta desde rutas de notificación de otros sistemas. Ejemplos observados:

- a0/a.k: un subevento de actualización agrega un texto localizado asociado a una habilidad/objeto.
- a0/a.x: una actualización de habilidad agrega al feed un texto construido con nombre y nivel.
- a0/a.j: determinadas ramas agregan texto recibido o un aviso de estado/PK.
- a0/a.n, opcode 0x3A: agrega un aviso construido con el nombre de una entidad y la cadena localizada “menyerangmu” (“te está atacando”).

Estos son productores de avisos del juego, no rutas de envío de chat entre jugadores. El detalle interno de esos subsistemas se deja en sus secciones correspondientes. Además, existen rutas de texto/diálogo de entidades que pueden compartir el feed; su motor de burbujas no se duplica aquí por la frontera acordada con Sección 07.


### 3.6 Envío y recepción: chat de clan

El texto localizado LZ/Y.l3 es “Chat clan”. b0/y usa ese contexto para abrir su controlador h0/b y asigna b0/y como callback.

**Envío**
1. El usuario abre el input del chat de clan desde la vista de clan.
2. b0/y.b(String,String) detecta que h0/b.m coincide con LZ/Y.l3.
3. Si el texto no está vacío, llama a a0/b.m(0,-1,texto).
4. a0/b.m crea un paquete con opcode firmado -0x33 (-51).
5. Para subopcode 0 escribe byte 0 y luego writeUTF(texto); no escribe ID de clan en este payload.
6. Envía por la conexión activa. El callback no inserta localmente el texto en La/c.m: la lista se actualiza por el paquete entrante -51.

**Recepción**
- En a0/a.n, el opcode -51 entra por pswitch_19 (la tabla packed-switch que comienza en -0x35).
- Ese handler llama a a0/a.q(packet,0).
- a0/a.q crea un registro La/c y lee, en orden: byte tipo, int ID del registro, int ID asociado al remitente, UTF nombre/texto principal, byte estilo y un int de tiempo al que suma 1.000.000.000 antes de guardarlo como long.
- Para tipo 0 lee otro UTF como cuerpo del mensaje, lo divide en líneas usando el helper de texto y lee un byte adicional. Es la ruta de mensaje de texto con remitente.
- Para tipo 1 lee dos bytes de estado y un booleano; construye metadatos/etiquetas de estado cuando el remitente no es el jugador local.
- Para tipo 2 puede generar etiquetas de sistema según el estado del jugador local.
- El parser añade/actualiza el registro mediante La/c.a.
- Si la vista de clan está activa (b0/y.C0 y D == 5), el dispatcher llama a b0/y.Q() para refrescarla.

**Modelo y vista**
- La/c.m es un Vector estático compartido.
- La/c.a identifica registros por el ID de La/c.a: si ya existe, lo sustituye/actualiza; también elimina ciertos registros que han alcanzado su estado terminal.
- La lista se limita a 20 registros.
- b0/y.X(La0/b;) recorre La/c.m cuando C0 está activo y llama a La/c.b(...) para dibujar cada registro.
- La/c.b renderiza el nombre/etiqueta principal y las líneas del cuerpo, con estilo según el byte h.
- La/c.e(ILjava/lang/Object;) no implementa acciones (retorna directamente).

Este canal tiene, por tanto, un feed separado del general E2 y del privado F2. La lista se mantiene en memoria; no se encontró persistencia en disco.

Referencias:
- Z/Y.smali, inicialización de l3 (“Chat clan”), alrededor de 5093.
- b0/y.smali, apertura del input de clan alrededor de 72537; callback b(String,String), rama l3 alrededor de 29556–29596; render de la lista en X(La0/b;), líneas 23558–25750.
- a0/b.smali, método m(int,int,String), líneas 7611–7700.
- a0/a.smali, handler -51 pswitch_19 alrededor de 26093–26119; parser q(LY/a;I), líneas 13216–13800.
- a/c.smali, modelo, lista y renderer, líneas 40–900.

### 3.7 Envío: World Channel premium

El cliente distingue otra entrada de texto con el contexto LZ/Y.r4. La cadena de interfaz dice “Chat di world channel (5 gem)” (“Chat en el World Channel, 5 gemas”) y existe otra cadena de error para falta de gemas.

1. b0/y configura h0/b.m con LZ/Y.r4 y usa b0/y como callback.
2. b0/y.b(String,String) detecta r4.
3. Si el texto no está vacío, crea LY/a con opcode firmado -0x47 (-71).
4. Escribe únicamente writeUTF(texto) y envía por la conexión activa.
5. Cierra el input.

El payload no contiene ID de destinatario, ID de canal ni cantidad de gemas. La etiqueta de interfaz indica un coste de 5 gemas, pero no se encontró una deducción local ni un campo de coste en el paquete: la validación/cobro final queda del lado servidor.

No se identificó un handler entrante dedicado a -71 en el dispatcher a0/a.n. No debe suponerse que la respuesta del servidor usa ese mismo opcode; podría llegar por una de las rutas generales, pero esa correlación no está demostrada.

Referencias:
- Z/Y.smali, cadenas r4 y el aviso de gemas alrededor de 5533–5545.
- b0/y.smali, configuración del contexto r4 alrededor de 10095 y 10478; rama de envío r4 y paquete -0x47 alrededor de 30145–30225.

**Conclusión de clasificación:** el cliente tiene una ruta general que mezcla mensajes sin remitente explícito y avisos del juego; una ruta privada identificada (0x5C); un canal de clan separado (-51); y un envío al World Channel premium (-71). No debe interpretarse cada elemento visible en E2 como un mensaje escrito por otro jugador.

## 4. Modelo de datos, colas e historial

### 4.1 b0/q: contenedor por feed

Cada instancia de b0/q inicializa:
- Una matriz de tres grupos de valores visuales.
- Un objeto Z/j que contiene los registros de mensajes.
- Un flag m habilitado inicialmente.
- Un campo o usado por F2 como ID del último remitente privado.
- Un objeto de UI p asociado al render del feed.

Métodos relevantes:
- a(int,String): normaliza el texto con b0/C.c, evita repetir el último texto idéntico del feed general, administra la cola y añade un registro tipo 0.
- b(String,b0/e,boolean): guarda el ID del remitente en o y añade un registro tipo 3 con descriptor de remitente. No realiza la deduplicación del método a.
- c(La0/b): render del feed.
- d(): actualización temporal/animación y avance de la cola.

Referencias: b0/q.smali, constructor y métodos a/b/c/d, líneas 41–2095.

### 4.2 Z/j y b0/p: cola de mensajes

Z/j mantiene un Vector de b0/p y una referencia al registro actualmente activo.

El método Z/j.a(texto,tipo,remitente,flag):
- Si la cola supera 10 elementos antes de insertar, elimina el primero; al insertar puede quedar en 11.
- Construye un b0/p con el texto.
- Para tipo 0 calcula el valor inicial a partir de la longitud del texto.
- Para tipo 3 (usado por F2) fija un valor de duración 300, guarda currentTimeMillis en el registro y limita el contador de longitud a un rango de 15–100.
- Si hay remitente, guarda el objeto b0/e y el booleano en el registro.
- Inserta el registro privado en b0/y.a0 al principio de la lista.
- Limita b0/y.a0 a 20 registros eliminando el más antiguo.
- En ciertas condiciones de UI móvil configura un control asociado al registro para abrir la respuesta privada.

El registro b0/p conserva texto y estado visual; cuando hay remitente conserva también el descriptor b0/e y un booleano. No se encontró una tabla persistente por destinatario ni una estructura de conversaciones independientes.

La comparación de igualdad que aparece dentro de Z/j.a no tiene una rama que descarte el mensaje; la deduplicación efectiva del feed general está en b0/q.a. No atribuir deduplicación a Z/j.a.

Referencias: Z/j.smali, método a(String,int,b0/e,boolean), líneas 98–562; b0/p.smali, campos y constructor; b0/y.smali, inicialización de a0 en el constructor alrededor de 2351.

### 4.3 Historial real del cliente: límites

Se observan dos estructuras diferentes:

1. Cola visual de cada feed Z/j: alrededor de 11 registros; se procesa como una secuencia transitoria.
2. b0/y.a0: hasta 20 registros privados recientes, insertados al principio, que alimentan la vista de mensajes recientes y permiten seleccionar un remitente para responder.

No se encontró persistencia de estos registros en SharedPreferences, archivos o base de datos dentro de las rutas de chat revisadas. Las estructuras son Vectors/objetos en memoria. La lista reciente tampoco es una agenda normalizada de contactos: se añade un registro por mensaje privado entrante, por lo que un mismo remitente puede aparecer más de una vez.

F2.o es un único ID, no un mapa de conversaciones. Cada mensaje privado entrante identificado actualiza ese campo. La cola F2 tampoco se particiona por remitente. En consecuencia, si llegan mensajes privados de distintos jugadores, el feed privado es una cola compartida y la respuesta rápida del mundo usa el último ID recibido. La vista reciente b0/y.a0 sí conserva cada registro y la ruta D == 8 puede tomar el ID del registro seleccionado.

### 4.4 Chat de clan: modelo separado

La/c no reutiliza b0/q ni Z/j. Su Vector estático La/c.m conserva registros propios de clan. El registro contiene, como mínimo, ID de mensaje, tipo, ID de remitente/entidad, texto principal, estilo, tiempo y arrays de líneas/etiquetas generadas por el parser. El parser diferencia tipos 0, 1 y 2, por lo que la vista de clan puede mezclar texto de jugadores con eventos/estados del clan.

La/c.a actualiza por ID, puede reemplazar un registro existente en su posición o moverlo al principio según el parámetro de orden, elimina registros que llegan a un estado terminal y limita la lista a 20. No se encontró escritura a SharedPreferences, archivos o base de datos. b0/y.X dibuja la lista; la clase La/c no implementa una acción de click propia.

## 5. Entrada de texto y ciclo de envío

h0/b es el controlador, no el almacén de mensajes. Su constructor crea h0/i y configura el límite de texto en 40 caracteres. La implementación Android/teclado queda descrita en android-text-input-bridge.md.

h0/b.d(String) abre el input y conserva el contexto en k. El callback c implementa b0/m. En el juego existen al menos dos propietarios de callback relevantes:
- b0/l para el chat en el mundo.
- b0/y para responder desde la vista de mensajes recientes.

En h0/b.e(ILjava/lang/Object;):
- El evento 0x1F40 es el envío. Si existe callback y el tiempo desde el envío anterior es menor de 1000 ms, retorna sin enviar; en otro caso actualiza la marca temporal y llama a b0/m.b(texto,k).
- Tras retornar del callback, limpia el texto del input.
- El evento 0x1F41 ejecuta la operación de retroceso/borrado del carácter. Si el texto queda vacío, oculta el controlador y llama a b0/m.a().
- El texto vacío no produce un paquete.

El límite de 40 caracteres y la espera de un segundo son controles del cliente. No demuestran límites ni rate limits del servidor.

### Flujo general

1. b0/l.Q0 detecta la acción de abrir chat en el mundo y prepara el contexto general.
2. El controlador h0/b recibe el texto.
3. h0/b.e aplica validación de vacío y el throttle.
4. b0/l.b recibe el texto.
5. El método crea 0x2C + UTF y lo envía por la conexión activa.
6. No hay eco local; el feed se actualiza cuando una ruta entrante agrega el mensaje.

### Flujo privado desde el mundo

1. Un registro privado mostrado por Z/j recibe el evento 0x3E8.
2. Z/j.e abre h0/b con G2.
3. El callback b0/l recibe texto y contexto.
4. b0/l.b toma F2.o como destinatario.
5. a0/b.j envía -72 + int ID + UTF texto.
6. El input se limpia después del callback; no se registra una confirmación local.

### Flujo de chat de clan

1. La vista de clan habilita el input h0/b con contexto l3 y callback b0/y.
2. El usuario envía texto no vacío.
3. b0/y.b llama a a0/b.m(0,-1,texto).
4. a0/b.m envía -51 + byte 0 + UTF texto.
5. El servidor entrega un paquete -51 estructurado; a0/a.n lo pasa a a0/a.q.
6. a0/a.q construye La/c, La/c.a actualiza La/c.m y b0/y.Q refresca la vista si está activa.

### Flujo de World Channel premium

1. b0/y abre h0/b con contexto r4.
2. El usuario envía texto no vacío.
3. b0/y.b crea -71 y escribe UTF texto.
4. El paquete se envía por la conexión actual; el coste indicado por la UI es 5 gemas, sin campo de coste visible en el payload.
5. No hay eco local visible en el callback; no se identificó una ruta entrante dedicada para -71.

### Flujo privado desde mensajes recientes

1. La ruta 0x5C con remitente identificado genera b0/p.
2. Z/j.a añade el registro a la cola F2 y a b0/y.a0.
3. b0/y dibuja la lista de mensajes recientes; cuando está vacía muestra el texto localizado “Tidak ada pesan” (“No hay mensajes”).
4. Al seleccionar un registro con 0x1F41, b0/y.e abre h0/b y muestra un placeholder que incluye el nombre del remitente.
5. b0/y.b selecciona el registro, toma su ID y llama a a0/b.j.
6. El envío usa el mismo opcode privado -72.

Referencias: h0/b.smali, constructor líneas 40–140, d(String) líneas 488–632 y e(ILjava/lang/Object;) líneas 634–796; b0/l.smali, Q0 alrededor de 20310 y W alrededor de 7033; b0/y.smali, P() líneas 14616–14733, e() líneas 35423–40161 y b() líneas 29450–31442.

## 6. Renderizado y ciclo de vida visual

El feed no es una ventana de chat convencional con historial persistente y scrollback ilimitado.

- b0/q.c dibuja el feed y delega la representación del registro activo en Z/j.c.
- b0/q.d avanza el estado temporal/animación, actualiza el mensaje activo y retira elementos cuando termina su ciclo.
- El renderer compartido g0/e invoca b0/q.c para E2 y F2. El framework de render se referencia como dependencia y no se vuelve a estudiar.
- Los bucles de actualización de b0/l y f0/a invocan b0/q.d para los feeds.
- Z/j.e contiene la acción que abre la respuesta privada desde el mensaje actual.
- b0/y.P y la ruta de dibujo relacionada presentan la lista a0 de mensajes privados recientes. Es una vista de registros recientes, no una persistencia de conversaciones por usuario.

El objeto b0/e asociado a un mensaje privado proporciona identidad y datos visuales parciales del remitente. No se detalla aquí el motor de animación/render de burbujas sobre entidades, porque está en la frontera de Sección 07.

Referencias: b0/q.smali, c(La0/b;) líneas 364–778 y d() líneas 780–2095; Z/j.smali, c(La0/b;III) líneas 795–2051 y e() líneas 2157–2193; g0/e.smali alrededor de 419–428; b0/l.smali alrededor de 32101–32110; f0/a.smali alrededor de 12810–12824.

## 7. Filtros, límites y errores

### 7.1 Transformación de texto entrante

b0/C.c(String) no es un filtro genérico de insultos. Es una transformación condicional de nombres/términos del universo Dragon Ball:
- Solo se aplica cuando LM/a.m == 7.
- Si existe el jugador local y su campo q0.c es al menos 10, retorna el texto original.
- En el resto de los casos ejecuta una lista extensa de sustituciones de nombres y técnicas (por ejemplo Gohan → Hango, Namek → Mecda, Vegeta → Tageve, Kamejoko → Kojomeka, entre otras).

b0/q.a y b0/q.b pasan el texto recibido por esta función antes de mostrarlo. No se encontró una llamada equivalente en los dos serializadores salientes de chat; por tanto, no se debe afirmar que el cliente aplique la misma transformación al texto escrito por el usuario.

### 7.2 Límites y controles

- Input h0/b: máximo configurado de 40 caracteres.
- Envío mediante h0/b: throttle de 1000 ms por instancia del controlador.
- Feed general: deduplicación del último texto idéntico y recorte de cola.
- Cola Z/j: alrededor de 11 registros.
- Lista reciente b0/y.a0: máximo 20 registros privados entrantes.
- Lista de clan La/c.m: máximo 20 registros/eventos.
- Mensaje privado: destinatario por ID entero; texto UTF.
- Mensaje general: solo texto UTF.
- Chat de clan: opcode -51, byte subopcode 0 y texto UTF.
- World Channel premium: opcode -71 y texto UTF; el coste de 5 gemas solo está indicado por la UI.

### 7.3 Errores y confirmaciones

- Los métodos de envío capturan excepciones e imprimen stack trace.
- No se encontró mensaje de error específico del chat, reintento, cola de salida persistente ni estado de “entregado/leído”.
- El input se limpia después de que retorna el callback, incluso si el serializador capturó internamente una excepción.
- El cliente no hace eco local de los mensajes salientes.
- No se identificó un ACK dedicado al envío de chat. El cliente depende de los paquetes entrantes para que aparezca el texto en el feed.

## 8. Canales y semántica que sí/no se puede afirmar

**Demostrado en cliente:**
- Chat general saliente (0x2C + UTF).
- Mensaje privado saliente (-72 + ID entero + UTF).
- Chat de clan saliente (-51 + byte 0 + UTF), con recepción estructurada por -51.
- World Channel premium saliente (-71 + UTF), rotulado en la interfaz con coste de 5 gemas.
- Feed general E2 que mezcla texto recibido y notificaciones del juego.
- Feed privado F2 con remitente identificado y una lista de mensajes privados recientes.
- Feed de clan independiente La/c.m, con registros de texto y eventos.

**No demostrado:**
- La correspondencia entrante exacta de los mensajes enviados por 0x2C.
- Que 0x2C sea exactamente “chat mundial” y no un canal general con semántica adicional del servidor.
- La diferencia semántica exacta entre los mensajes entrantes -25 y 0x5E.
- Si el servidor entrega una confirmación separada o si el eco entrante es la única confirmación.
- El significado del byte booleano invertido del paquete 0x5C.
- Un canal de party/grupo separado. Sí existe un canal de clan específico (-51), pero no se ha demostrado otro canal de grupo.
- La ruta D == 11 de b0/y, ya que c0 no tiene un productor visible en el árbol Smali revisado.
- La ruta entrante que actualiza el World Channel premium (-71); no se localizó un handler dedicado para ese opcode.
- La validación y el cobro real de las 5 gemas del World Channel premium.
- Retención de historial al reiniciar el juego o cambiar de servidor.

## 9. Matriz de evidencia Smali

| Área | Archivo y método/rango | Hecho probado |
|---|---|---|
| Inicialización de feeds | b0/l.smali 878–891 | Crea E2 y F2 como instancias distintas de b0/q. |
| Controlador de entrada | h0/b.smali 40–140, 488–632, 634–796 | Input de 40 caracteres, contexto, callbacks, eventos y throttle de 1 s. |
| Envío general | b0/l.smali 24069–24405 | Contexto no G2: opcode 0x2C y writeUTF. |
| Envío privado | a0/b.smali 6795–6926 | Opcode -72, writeInt destinatario y writeUTF texto. |
| Envío chat clan | a0/b.smali 7611–7700; b0/y.smali 29556–29596 | Opcode -51, byte 0 y writeUTF texto. |
| Envío World Channel | b0/y.smali 30145–30225 | Contexto r4; opcode -71 y writeUTF texto. |
| Recepción chat clan | a0/a.smali 26093–26119 y 13216–13800 | Handler -51 y parser de tipos de registro La/c. |
| Modelo/render clan | a/c.smali 40–900; b0/y.smali 23558–25750 | Lista La/c.m, máximo 20, render en vista de clan. |
| Dispatcher entrante | a0/a.smali 19239–41980 | Dispatcher de paquetes; rutas 0x5C, 0x5E, -25 y eventos adicionales. |
| Feed privado entrante | a0/a.smali 34815–34995 | Parser 0x5C, remitente, texto, ID, cinco shorts y byte. |
| Feed general -25 | a0/a.smali alrededor de 20666 | Lee UTF y agrega a E2. |
| Feed general 0x5E | a0/a.smali alrededor de 34795 | Lee UTF y agrega a E2. |
| Feed y cola | b0/q.smali 41–2095 | Dos tipos de inserción, render y actualización. |
| Registro/cola | Z/j.smali 98–562, 795–2051, 2157–2193 | Crea registros, dibuja el activo y abre respuesta privada. |
| Lista de mensajes recientes | b0/y.smali constructor 2351–2377, P() 14616–14733 | Inicializa a0/c0; presenta a0 y texto “No hay mensajes”. |
| Contextos de canales | Z/Y.smali 5093, 5533–5545; b0/y.smali 10095, 10478, 72537 | Etiquetas Chat clan y World Channel de 5 gemas; configuración de sus inputs. |
| Respuesta desde lista | b0/y.smali 29450–31442, 35423–40161 | Rama G2 selecciona registro, abre input y envía al ID del remitente. |
| Transformación de texto | b0/C.smali 307–1991 | Sustituciones condicionales de términos en mensajes entrantes. |
| Render/actualización | g0/e.smali 419–428; b0/l.smali 32101–32110; f0/a.smali 12810–12824 | El renderer dibuja E2/F2 y los ciclos de actualización avanzan las colas. |

## 10. Cierre del bloque y pendientes externos

La ruta cliente de chat general, privado, clan y World Channel premium está conectada desde sus contextos de input hasta los paquetes salientes. El canal de clan también está reconstruido desde su handler entrante hasta su modelo, lista y renderer. Para el World Channel premium no se identificó una respuesta entrante dedicada. También queda delimitada la diferencia entre el feed general mixto y el feed privado identificado.

El bloque queda reconstruido hasta el límite del cliente estático. No se declara probado el comportamiento del servidor, la semántica final de todos los opcodes ni la entrega real de mensajes. Para cerrar esas incógnitas harían falta capturas de tráfico autorizadas o código del servidor; no se ha ejecutado REA/runtime ni se han enviado mensajes reales.

**Límites de coordinación respetados:** no se modifica el APK; no se profundiza en el framework UI genérico de Sección 02; no se rehace el puente de texto; no se estudia el motor m/b ni las burbujas de entidades de Sección 07; no se asume ni se toca el caché general de recursos.
