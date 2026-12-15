# Sección 05 — Subsistema de menú genérico de opciones del servidor (opcode 0x1B)

## Identidad y método

- Juego: Chú Bé Rồng Online 2.5.0.
- Paquete: `com.bluedragonss.boysss`.
- APK original SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- Archivos principales: `smali/a0/a.smali`, `smali/b0/t.smali`, `smali/f0/a.smali`, `smali/Z/c.smali`, `smali/com/blue/dragonball/MainActivity.smali`.
- Método: inspección estática del Smali decodificado del APK original. No se ejecutó el juego, no se conectó al servidor ni se capturó tráfico.

Este capítulo reconstruye la ruta cliente del menú genérico asociado al opcode `0x1B), desde el paquete entrante hasta la opción elegida y el paquete saliente. Su objetivo dentro de la Sección 05 es determinar qué puede probarse sobre la posible lista de personajes y, sobre todo, qué no permite afirmar el código.

## Resultado ejecutivo

El cliente tiene un subsistema reutilizable de listas/opciones, administrado por una instancia global `b0/t`. El opcode entrante `0x1B` se parsea como:

1. un `UTF` inicial que el cliente consume pero no conserva;
2. un byte de cantidad;
3. por cada elemento: un `UTF` visible y un `short` asociado.

Cada pareja se convierte en un control `Z/c` que usa como callback `f0/a`, evento `0x15AF3` y como dato el `Short`. La colección se entrega a `b0/t.e(Lh0/g;)`.

Al elegir una opción, `f0/a.e(ILjava/lang/Object;)` extrae el `short`, construye un paquete saliente con opcode `0x1B`, escribe únicamente ese `short` y lo envía por el transporte ya existente.

**Conclusión semántica:** esto prueba un menú de opciones controlado por el servidor, con etiquetas visibles e identificadores opacos de 16 bits. No prueba que las etiquetas sean nombres de personajes ni que los `short` sean IDs de personajes. `b0/t` es un componente global y reutilizado en contextos ajenos a la selección de personajes, por lo que no es una pantalla dedicada a personajes. La posibilidad de que el servidor reutilice el menú para ofrecer personajes sigue abierta, pero requiere evidencia del contexto del servidor o una transición cliente posterior que identifique inequívocamente la opción.

## 1. Entrada y contrato del paquete

Archivo: `smali/a0/a.smali`, método `n(LY/a;)V), rama `:sswitch_8` correspondiente a opcode `0x1B`, aproximadamente líneas 35422–35482.

El dispatcher selecciona la rama mediante `0x1b -> :sswitch_8`. La rama:

- crea una nueva colección `Lh0/g` (Vector);
- lee un `UTF` inicial y descarta el valor devuelto;
- lee un `byte` como cantidad de elementos;
- repite desde cero hasta la cantidad indicada:
  - lee un `UTF` y lo conserva como etiqueta;
  - lee un `short` y lo envuelve en `java.lang.Short`;
  - crea `Z/c(etiqueta, f0/a, 0x15AF3, Short)`;
  - añade el control a la colección;
- entrega la colección a `Lf0/a.b0` mediante `b0/t.e(Lh0/g;)`.

No hay en esta rama lectura de nombre de personaje, clase/raza, nivel, apariencia, ID entero de entidad, ni una estructura de modelo de personaje. La única información por opción que el parser retiene explícitamente es texto + short. El primer UTF podría ser título/contexto, pero al descartarse aquí no se puede atribuir función.

## 2. Modelo de opción y callback

### `Z/c`

Archivo: `smali/Z/c.smali`, constructores alrededor de líneas 255–306.

El constructor usado por el opcode crea un control con:
- etiqueta `b`;
- callback `d` de tipo `Z/i`, concretamente la instancia global `f0/a`;
- ID de evento `e = 0x15AF3`;
- objeto asociado `n = Short`.

La clase `Z/c` es un control de UI reutilizable: contiene estado visual, texto/segmentación, geometría, imágenes y el destino/evento del callback. No define un modelo de personaje. El evento `0x15AF3` es una identidad de callback local del cliente, no el opcode de red.

### Selección: `f0/a.e(int,Object)`

Archivo: `smali/f0/a.smali`, método `e(ILjava/lang/Object;)V`, aproximadamente líneas 12853–15356; rama `:sswitch_1d`, aproximadamente líneas 13775–13850.

La rama:
1. convierte el objeto recibido a `Short`;
2. extrae su valor primitivo;
3. obtiene el cliente de mensajes `La0/b.D()`;
4. crea `LY/a(0x1B)`;
5. escribe el valor como `writeShort`;
6. envía el mensaje mediante `Lg0/b.j(LY/a;)`;
7. cierra/libera el paquete en la ruta normal y contempla limpieza ante excepción.

No añade un índice de lista, nombre, ID de cuenta ni otros campos al paquete. Por tanto, el identificador que vuelve al servidor es exactamente el `short` que vino asociado a la opción.

## 3. Ciclo de vida y comportamiento de `b0/t`

Archivo: `smali/b0/t.smali`.

La clase no es una pantalla Android independiente: es un componente global de lista/opciones dibujado en el lienzo del juego. Sus métodos relevantes:

| Método | Rango aproximado | Responsabilidad comprobada |
|---|---:|---|
| `a()` | 114–147 | Comprueba si el desplazamiento/viewport ha alcanzado los límites y si todavía puede desplazarse. |
| `b(La0/b;)` | 189–702 | Dibuja las opciones, resaltado de selección y texto segmentado; usa las texturas `myTexture2dbtMenu1.png` y `myTexture2dbtMenu2.png`. |
| `c(Lh0/g;)` | 703–1287 | Inicializa una lista: reinicia flags y auxiliares, prepara alturas/posiciones, calcula scroll y establece el contenido activo. |
| `d(Lh0/g;II)` | 1288–1339 | Inicializa una lista y después fuerza la posición X/Y, ajustando el borde inferior para que quepa en pantalla. |
| `e(Lh0/g;)` | 1340–1357 | Llama a `c` y activa el flag `j`. Es el punto usado por el opcode entrante `0x1B`. |
| `f()` | 1359–2028 | Actualiza el desplazamiento suavizado y la posición del contenido; aplica límites y amortiguación. |
| `g()` | 2029–fin | Procesa navegación/gestos, cambia el índice seleccionado, desplaza la lista y gestiona estados de interacción. |

### Estado interno observado

- `a`: activa/desactiva el menú.
- `b`: colección actual de controles `Z/c`.
- `c`: índice de opción seleccionada.
- `d/e`: coordenadas de la lista.
- `f/g`: dimensiones/espaciado por fila y alto del área.
- `j`: modo/flag de interacción activado por `e`.
- `s`, `v`, y estáticos `A/B/z`: velocidad, fracción y offsets/objetivos de scroll.
- `x`: flags por elemento.
- `y`: posiciones calculadas por fila.
- `D/E`: texturas de los botones.

Los nombres de campos son ofuscados; las descripciones anteriores se limitan a los efectos que se ven en las asignaciones/lecturas. No se inventa una semántica más precisa para los flags cuyo significado depende de otros subsistemas.

### Casos especiales y guardas

En `c`, si la lista tiene exactamente un elemento y su etiqueta coincide con la constante `LZ/Y.u2`, el código llama `Z/c.d()`, desactiva el menú y llama `b0/H.c()` en vez de abrir la lista normal. No se asigna significado de negocio a esa constante sin resolver su origen/uso completo.

La actualización `g()` puede detenerse por flags del estado del mundo (`b0/l.a0`, `b0/l.S`, `b0/l.b0`), por el flag de menú y por estados de entrada. La navegación cambia el índice `c` y el offset de scroll; el envío de red se realiza en el callback `f0/a`, no en el propio `b0/t`.

## 4. Integración global en renderizado y actualización

### Creación

En `MainActivity.smali`, aproximadamente líneas 1069–1202, se instancia una sola vez `b0/t`, se crean dos controles auxiliares `Z/c` (`h` e `i`), se inicializa el arreglo `o` y se guarda la instancia en `f0/a.b0`. Esto establece el carácter global/reutilizable del componente.

### Renderizado

En `g0/e.smali`, aproximadamente líneas 387–408, el ciclo de dibujo comprueba `f0/a.b0.a`; cuando el menú está activo, ejecuta `f0/a.x(La0/b;)` y `b0/t.b(La0/b;)`. La mecánica general del SurfaceView/touch pertenece a la Sección 02 y no se vuelve a documentar aquí.

### Actualización

En `f0/a.smali`, alrededor de líneas 12090–12135, el ciclo de actualización detecta `b0/t.a` y llama en orden a `b0/t.f()` y `b0/t.g()`. Esto confirma que el menú se actualiza como parte del ciclo principal del cliente mientras está activo.

## 5. Evidencia transversal de reutilización: no es el selector de personajes dedicado

Las referencias entrantes a `f0/a.b0` muestran que la misma instancia se utiliza en varios subsistemas:

- **Selección de servidor — `b0/E`:** alrededor de líneas 3000–3075 crea opciones a partir de `b0/E.k[]`, las entrega a `b0/t.c`, y después lee `b0/t.c` para persistir el índice/ejecutar `b0/E.q()`. Esto demuestra que el widget presenta también listas de servidores, sin que la lista tenga relación con personajes.
- **Opciones de otra pantalla — `b0/B`:** alrededor de líneas 1720–1798 crea controles con eventos `0x2739`, `0x273A` y `0x22B5`, y los entrega a `b0/t.c`.
- **Pantallas del mundo/juego — `b0/y` y `b0/l`:** contienen múltiples llamadas a `b0/t.c` y `b0/t.d` para mostrar menús contextuales/listas en diferentes acciones.
- **Creación de personaje — `b0/j`:** modifica el flag global del menú para ocultarlo/cerrar el overlay; no usa `b0/t` como modelo de personaje.

La amplitud de usos confirma que `b0/t` es infraestructura UI genérica. La semántica de cada lista depende de quién construye la colección y de qué hace el callback; no puede inferirse del widget.

## 6. Relación exacta con la búsqueda del selector de personajes

### Lo demostrado

- Existe una ruta de servidor a cliente que entrega una colección de opciones `String + short`.
- El cliente la muestra en el widget global `b0/t`.
- La selección devuelve al servidor el `short` asociado mediante opcode `0x1B`.
- El mismo widget se usa para listas de servidores y menús de gameplay, por lo que el componente no identifica por sí mismo el dominio de los datos.

### Lo no demostrado

- Que las etiquetas de este paquete sean nombres de personajes.
- Que el `short` sea un ID persistente de personaje y no un ID de acción/opción.
- Que la respuesta del servidor al opcode saliente `0x1B` cargue un personaje o cambie al mundo.
- Que esta ruta sea la pantalla que aparece tras una autenticación aceptada.

### Próximo enlace probatorio requerido

Para elevar esta ruta a selector de personajes se necesita al menos una de estas evidencias:
1. documentación/protocolo de servidor que asocie expresamente el opcode `0x1B` y sus elementos a personajes; o
2. una secuencia cliente comprobable en la que el servidor envía la lista, el usuario selecciona una etiqueta y la respuesta posterior parsea datos de personaje/ID y cambia el estado de pantalla hacia el mundo; o
3. una fuente de cliente adicional que construya/consuma el mismo `short` como identificador de personaje y lo enlace con el modelo de personaje de cuenta.

No se encontró esa prueba en este bloque. Se mantiene la posibilidad de reutilización del menú para personajes como hipótesis abierta, no como conclusión.

## 7. Referencias estáticas principales

- `a0/a.smali`: dispatcher `n(LY/a;)V`, rama opcode `0x1B`, líneas 35422–35482; tabla de dispatch cerca de 41818.
- `b0/t.smali`: métodos `a` 114–147, `b` 189–702, `c` 703–1287, `d` 1288–1339, `e` 1340–1357, `f` 1359–2028, `g` 2029–fin.
- `f0/a.smali`: callback `e(ILjava/lang/Object;)V), líneas 12853–15356; rama `0x15AF3` aproximadamente 13775–13850; actualización global alrededor de 12090–12135.
- `Z/c.smali`: constructores, especialmente `<init>(String,Z/i,int,Object)`, líneas 255–306; despacho interno del control.
- `MainActivity.smali`: creación e instalación de la instancia global `b0/t`, líneas 1069–1202.
- `g0/e.smali`: integración del menú en renderizado, líneas 387–408.
- `b0/E.smali`: uso de la misma lista para selección de servidores, líneas 3000–3075 y 3190–3270.
- `b0/B.smali`: uso para otras opciones de UI, líneas 1720–1798.
- `b0/y.smali` y `b0/l.smali`: múltiples consumidores adicionales del widget en contextos del mundo/juego.

## Estado de Sección 05

Este subsistema genérico queda documentado como infraestructura y como candidato no confirmado. **Sección 05 global sigue EN CURSO.** La lista real de personajes existentes, su modelo de cuenta, el mensaje inequívoco de selección y la transición posterior al mundo aún no están demostrados.

No se modificó el APK ni el código del juego. No se ejecutó REA/runtime ni se infirió comportamiento del servidor.


## 5A. Otros productores del mismo widget dentro del dispatcher

La revisión transversal de `a0/a.n` encontró más rutas que alimentan el mismo `f0/a.b0`. Son importantes porque permiten probar que el widget es una infraestructura genérica y que las etiquetas/IDs adquieren significado por el productor:

| Opcode/condición entrante | Construcción | Callback y salida | Contexto demostrado |
|---|---|---|---|
| `0x07`, subestado leído igual a 1 | Lee UTF repetidos mientras queden bytes disponibles; cada opción usa evento `0xD8E48`. Entrega la lista con `b0/t.c`. | `f0/a.e` evento `0xD8E48` llama `La0/b.Y(4, índice, 2)`; `La0/b.Y` serializa opcode `0x16` + tres bytes. | Menú de opciones asociado al estado `b0/l.w:LZ/u`; no se identifica como personaje. |
| `0x21` | Construye opciones desde `b0/e.H0 → LZ/z.k5 → LZ/A.f[][]`; cada opción lleva su fila `String[]` como payload y evento `0x15AF4`. | `0x15AF4` abre una segunda lista con evento `0x15AF5` si la fila contiene subopciones. El callback final llama `La0/b.Y(entityId, índice, subíndice)`, que envía opcode `0x16` y tres bytes. | Interacción de diálogo/opciones de una entidad del mundo, explícitamente anclada a `b0/e.H0` y su tabla de opciones. |
| `0x39` | Lee un UTF y crea una opción única con evento `0x15AF1`; la presenta mediante `b0/t.c`. | `0x15AF1` obtiene el ID de la entidad actual `b0/e.H0.k5.a` y llama `La0/b.Y(entityId, índice, 2)`; salida opcode `0x16` + tres bytes. | Acción contextual de entidad del mundo, no lista de personajes de cuenta. |
| `0x1B` | Lee UTF inicial descartado, byte de cantidad y pares `UTF + short`; cada opción usa evento `0x15AF3`; se presenta mediante `b0/t.e`. | `0x15AF3` envía opcode `0x1B` + el `short` elegido. | Semántica de negocio no resuelta; es el candidato que todavía podría representar una selección contextual de personajes, pero el código cliente no lo confirma. |

Referencias: `a0/a.smali` opcode `0x07` alrededor de líneas 21080–21320; opcode `0x21` alrededor de 37120–37240; opcode `0x39` alrededor de 32040–32080; opcode `0x1B` alrededor de 35422–35495. `f0/a.smali` callback `e` alrededor de 12853–15356, especialmente eventos `0xD8E48`, `0x15AF1`, `0x15AF4` y `0x15AF5`. `a0/b.smali` método `Y(III)` alrededor de 4646–4685 demuestra el formato de salida `opcode 0x16 + 3 bytes`.

Esta comparación añade una distinción importante: las rutas `0x07`, `0x21` y `0x39` convergen en el mismo widget, pero sus callbacks terminan en acciones de mundo/entidad mediante opcode `0x16`. La ruta `0x1B` es diferente: usa un payload `short` y devuelve el mismo opcode `0x1B`. Eso conserva su condición de candidato, pero no basta para atribuirle selección de personajes.


## 5B. Límites del parser y condiciones de apertura

El conteo del opcode `0x1B` se lee con `DataInputStream.readByte()`, no `readUnsignedByte()`. Por tanto, en el cliente es un byte con signo y el bucle solo itera mientras el contador sea mayor que cero. No hay validación explícita de rango, límite de longitud de etiqueta ni comprobación de que el paquete contenga exactamente el número esperado de pares antes de cada lectura; una lectura truncada cae en el manejo de excepciones del dispatcher.

La llamada `b0/t.e(lista)` ejecuta primero `c(lista)` y después pone `j=true`. Dentro de `c`:
- si `a=true` (ya hay un menú activo), retorna sin reemplazar el contenido; `e` todavía pone `j=true` al volver;
- reinicia flags de scroll/gesto y vacía colecciones auxiliares;
- si la lista está vacía, retorna antes de almacenar el contenido y activar el menú; `e` vuelve a poner `j=true`, pero el flag `a` no pasa a activo;
- si hay exactamente un elemento cuya etiqueta coincide con `LZ/Y.u2`, ejecuta directamente `Z/c.d()`, desactiva el menú y llama `b0/H.c()` en vez de presentar la lista;
- en el caso normal, guarda la colección en `b`, prepara el arreglo de posiciones `y`, calcula el área/scroll y finalmente activa `a=true`.

El toque/confirmación de una fila se procesa en `b0/t.f()`: al cumplirse el estado de selección y el contador interno `r`, obtiene `b[c]` y llama `Z/c.d()`. Ese método despacha el evento y payload al callback de la opción. La actualización `f0/a` llama `b0/t.f()` antes de `b0/t.g()`; el dibujo ocurre desde `g0/e` cuando `a=true`. Por ello, el modo `j=true` aplicado por `e` no elimina el callback de toque que se ejecuta en `f`; solo altera ramas del procesamiento de navegación/gestos de `g`.

Estos comportamientos delimitan las rutas de lista vacía, reemplazo de menú, opción única especial, selección por toque y error de lectura. No atribuyo a `LZ/Y.u2` un texto visible concreto sin resolver la constante.
