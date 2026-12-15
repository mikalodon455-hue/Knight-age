# Sección 05 — Bifurcación posterior al login y búsqueda del selector de personajes existentes

## Identidad y método

- Juego: Chú Bé Rồng Online 2.5.0.
- Paquete: `com.bluedragonss.boysss`.
- APK original SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- Método: inspección estática del Smali decodificado del APK original. No se ejecutó el cliente contra un servidor, no se capturó tráfico y no se modificó el APK.
- Este bloque continúa el límite de la Sección 04. No vuelve a describir el formulario `h0/d`, el puente EditText/IME de PR #2 ni el transporte TCP.

## Resultado ejecutivo

Se confirma una bifurcación importante del dispatcher de paquetes: la respuesta entrante con opcode `2` activa explícitamente el estado `b0/j`. El análisis de esa clase confirma que es una interfaz para **crear/configurar un personaje nuevo**, no una lista para elegir personajes ya existentes.

También se identificó el manejo del opcode `1` como una respuesta con booleano de resultado: en la rama falsa se lee un UTF y se entrega a `f0/a.A(String)`; en la rama verdadera se limpia el indicador `h0/d.y`, se borra la preferencia `userAo + B`, se actualiza el estado global y se vuelve a evaluar el flujo de credenciales mediante `h0/d.j()`. Eso es evidencia de aceptación de la operación de autenticación en esa ruta, pero **no demuestra por sí solo** que la lista de personajes haya sido recibida ni que el usuario haya entrado al mundo.

Se ha localizado además un **selector genérico de opciones enviado por el servidor** (opcode entrante y saliente `0x1B`). Es un candidato real para transportar una lista de personajes, pero el código cliente no identifica semánticamente sus elementos como personajes: solo recibe etiquetas y valores `short`. La sección permanece abierta hasta confirmar qué representa esa lista en el flujo de cuenta.

## 1. Dispatcher: dos respuestas distintas

Archivo: `smali/a0/a.smali`, método `n(LY/a;)V`, aproximadamente líneas 19239–.

El método lee `LY/a.a` como opcode y distribuye el paquete entre ramas. En el tramo final del dispatcher:

### Opcode 1 — respuesta booleana asociada al login

En la rama `:cond_17d` (código alrededor de las líneas 38594–38620):

1. Lee un booleano desde el flujo de datos.
2. Si el booleano es falso, lee un UTF y llama `Lf0/a;->A(Ljava/lang/String;)V`. La rutina recibe el texto de respuesta/error; no se traduce aquí porque la cadena puede depender del servidor.
3. Si el booleano es verdadero:
   - obtiene `Lf0/a.e0` (instancia de `h0/d`) y pone `h0/d.y = false`;
   - construye la clave `userAo` concatenada con `Lb0/E.B` y la elimina/limpia mediante `LM/a.a0(key, "")`;
   - llama `Lf0/a.j()`;
   - vuelve a obtener `h0/d` y llama `h0/d.j()`.

Lectura estricta: la rama positiva representa un resultado exitoso para esta operación de autenticación y reevalúa el estado de credenciales. La eliminación de `userAo+B` impide tratar ese valor como un token persistente posterior en esta ruta. El código inspeccionado no contiene aquí un parseo explícito de una colección de personajes.

### Opcode 2 — activa el flujo de creación

En la rama `:cond_17b` (aproximadamente líneas 38548–38593):

1. Pone `Lb0/e.c5 = false`.
2. Consulta flags de estado de recursos/UI y, si `Lb0/l.V0` no está activo, ejecuta `Lb0/l.J()` y `Lb0/l.R()`.
3. Consulta `Lh0/a.m`.
4. Llama `Lf0/a.j()`.
5. Pone `Lb0/j.o = true`.
6. Obtiene la instancia `Lb0/j.j()` y llama `Lb0/j.f()`.

La llamada explícita a `b0/j.f()` es el punto de entrada visible a ese componente. No se debe confundir este opcode con una selección de personaje existente.

## 2. Verificación semántica de b0/j

Archivo: `smali/b0/j.smali`.

La clase `b0/j` mantiene un campo de texto `h0/i` para el nombre y opciones booleanas/estado `q/r`. Su flujo de interacción valida el nombre antes de enviar:

- no permite nombre vacío;
- comprueba una longitud entre 5 y 15 caracteres;
- el evento de confirmación construye un mensaje con opcode `-28`;
- dentro del mensaje escribe subopcode `2`, el nombre como UTF y dos bytes derivados de las opciones.

Esto caracteriza `b0/j` como formulario de creación/configuración de un personaje nuevo. No contiene, en el flujo analizado, un modelo de lista de personajes existentes ni una acción de elegir uno ya creado.

Por tanto, el hecho de que opcode 2 lleve a `b0/j` no permite concluir que el servidor haya enviado cero personajes, salvo que se inspeccione el protocolo de aplicación de esa respuesta y se pruebe la condición del servidor. La conclusión comprobada es más estrecha: **el cliente abre la interfaz de creación**.

## 3. Diferencia entre estados que no deben mezclarse

| Estado | Evidencia | Lo que sí permite afirmar |
|---|---|---|
| Resultado positivo de opcode 1 | Booleano true; limpia `userAo+B`; llama `h0/d.j()` | La operación de autenticación de esa ruta fue aceptada por el servidor/dispatcher. |
| Apertura de `b0/j` por opcode 2 | `b0/j.o=true`; factory `b0/j.j()`; `b0/j.f()` | El cliente entra en el formulario de creación de personaje. |
| Menú de opciones opcode `0x1B` | Lista de textos + identificadores `short`; selección devuelve el `short` | Existe un selector genérico de opciones controlado por el servidor; su semántica de personaje aún no está demostrada. |
| Selección de personaje existente | No localizada de forma concluyente | No se puede afirmar todavía qué elementos del menú son personajes ni qué respuesta confirma la elección. |

## 4. Ruta candidata: menú de opciones enviado por el servidor (opcode 0x1B)

### 4.1 Entrada y construcción de opciones

Archivo: `smali/a0/a.smali`, método `n(LY/a;)V`, rama `:sswitch_8`, alrededor de las líneas 35430–35495. La tabla `:sswitch_data_0` asigna el opcode `0x1B` a esa rama.

Orden de lectura comprobado:

1. Lee un primer valor UTF. El resultado no se almacena ni se pasa a la interfaz.
2. Lee un byte que determina el número de opciones.
3. Por cada opción:
   - lee un UTF, que se usa como etiqueta visible;
   - lee un `short`, que se envuelve en `java.lang.Short`;
   - crea `LZ/c(label, f0/a, 0x15af3, Short)`;
   - agrega ese control a un `Lh0/g`.
4. Entrega la colección a `Lf0/a.b0` mediante `Lb0/t.e(Lh0/g;)`.

No se lee aquí un objeto de personaje, clase, nivel, apariencia ni otros campos. La estructura visible del paquete es una colección de pares **texto + identificador short**.

### 4.2 Controlador de la lista: b0/t

Archivo: `smali/b0/t.smali`. La instancia global se crea en `MainActivity` y se asigna a `Lf0/a.b0` (aproximadamente líneas 1068–1202). En esa inicialización también se crean los controles generales “Select” y “Close”; por tanto, `b0/t` es un componente de selección reutilizable, no una clase de datos de personaje.

La función raíz de preparación es `c(Lh0/g;)V` (líneas 703–1286):

- Si el componente ya está activo, retorna sin reemplazar la lista.
- Reinicia flags de scroll/gesto y el contador de animación.
- Si recibe una sola opción cuyo texto coincide con el sentinel `LZ/Y.u2`, ejecuta directamente su `LZ/c.d()`, desactiva el menú y limpia estado auxiliar; no presenta una lista normal.
- Si la colección está vacía, prepara el estado inicial y retorna sin activar el menú.
- Para una lista normal:
  - guarda la colección en `b`;
  - fija alto de fila `f=60` y alto de contenido `g=60`;
  - calcula el texto multilínea de cada opción con `h0/j`;
  - crea el arreglo estático `y[]` de posiciones verticales;
  - calcula límites de scroll y coordenadas;
  - activa `a=true`, selecciona inicialmente el índice 0 y reinicia desplazamientos.

La envoltura `e(Lh0/g;)V` (líneas 1340–1357) llama a `c()` y después pone `j=true`. Ese flag diferencia esta entrada de servidor de otras listas creadas por llamadas directas a `c()`; el método de interacción tiene una rama específica cuando `j` está activo. No equivale por sí mismo a “selector de personaje”.

### 4.3 Ciclo visual y de interacción

Métodos de `b0/t`:

- `a()Z` (114–187): comprueba si el desplazamiento puede seguir moviéndose respecto a los límites superior/inferior.
- `b(La0/b;)V` (189–701): dibuja la lista. Recorre las opciones, dibuja el fondo normal o resaltado según el índice `c`, y representa las líneas de texto calculadas para cada `LZ/c`. Restaura la traslación del canvas al terminar.
- `d(Lh0/g;II)V` (1288–1338): llama a `c()` y ajusta la geometría vertical para que el contenido quepa en la pantalla.
- `f()V` (1359–2027): actualiza la inercia/animación del scroll, limita las posiciones a los extremos, gestiona temporizadores y, cuando se cumple la condición de activación, llama `LZ/c.d()` sobre la opción actual.
- `g()V` (2029–3368): procesa navegación e interacción. Considera flags globales de entrada (teclas/gestos), cambia el índice seleccionado con límites circulares, actualiza el desplazamiento, reconoce la interacción sobre la zona del menú y prepara la activación. Al final limpia/actualiza el estado global de entrada mediante helpers de `f0/a`.

El ciclo global confirma que no es una lista pasiva: cuando `b0/t.a` está activo, `f0/a.a()` llama a `b0/t.f()` y `b0/t.g()` (alrededor de 12090–12140); el dibujo del hilo de render llama a `b0/t.b(La0/b;)` cuando no hay una superposición prioritaria (`g0/e.smali`, alrededor de 387–410).

### 4.4 De la opción elegida al paquete saliente

El control `LZ/c` conserva:
- `b`: texto visible;
- `d`: destinatario de callback de tipo `LZ/i`;
- `e`: identificador de evento;
- `n`: payload, en este caso `Short`.

Cuando se activa, `LZ/c.d()` (alrededor de líneas 1190–) invoca `LZ/i.e(event,payload)`. En esta ruta el destinatario es `f0/a`, que implementa el callback.

Archivo: `smali/f0/a.smali`, método `e(ILjava/lang/Object;)V`, rama `0x15af3` / `:sswitch_1d`, líneas aproximadas 13775–13910:

1. Convierte el payload a `Short` y obtiene su valor primitivo.
2. Crea un paquete `LY/a` con opcode `0x1B`.
3. Escribe únicamente ese `short` en el cuerpo.
4. Lo envía mediante `Lg0/b.j(LY/a;)`.
5. Cierra el paquete. Las excepciones se imprimen y se garantiza el cierre en las ramas de error.

El callback **no envía el texto de la opción** ni un objeto de personaje: devuelve solo el identificador `short` que acompañaba a la etiqueta recibida.

### 4.5 Qué significa y qué no significa esta ruta

Hechos comprobados:

- El servidor puede enviar una lista de opciones como texto + `short`.
- El cliente la muestra en un menú modal reutilizable.
- La selección devuelve el `short` al servidor con el mismo opcode `0x1B`.
- El menú tiene un modo especial de entrada por servidor (`e()` pone `j=true`).
- `Lb0/t.c()` también se usa desde otros contextos (formulario de login, selector de servidor y pantallas del mundo), lo que confirma que el controlador es genérico.

No demostrado:

- Que las etiquetas de una instancia concreta de opcode `0x1B` sean nombres de personajes.
- Que el `short` sea un ID de personaje y no un ID de otra opción.
- Que la respuesta posterior a seleccionar sea necesariamente opcode `-28`/subopcode `10`.
- Que la lista contenga todos los personajes de la cuenta o que la selección sea el único camino de entrada.

El parser del opcode `-28` estudiado en la Unidad 1 tiene una rama subopcode `10` que delega en el parser extenso de mundo y acaba activando `b0/l`; eso establece un camino de entrada a mundo, pero el código cliente estático no enlaza causalmente esa respuesta con el envío anterior de `0x1B`. La relación queda como hipótesis de secuencia servidor-cliente, no como hecho.

## 5. Próximo tramo de investigación

La ruta `0x1B` queda identificada como **candidato de selección de personaje, no confirmado**. Para cerrar la Sección 05 hay que correlacionar el momento en que el servidor envía esta lista con la respuesta de login; localizar otros modelos/colecciones de sesión/personaje y comparar sus IDs; seguir las respuestas que llegan después del `short` elegido; y determinar si se produce la transición a `b0/l` o a otro estado. Debe distinguirse la lista de opciones genérica de las colecciones de entidades que aparecen una vez cargado el mundo.

## Estado

**PARCIAL — creación de personaje nuevo demostrada; localizado un selector genérico de opciones del servidor que puede transportar personajes, pero su semántica de personaje y su correlación con la entrada al mundo siguen sin demostrarse.**

Este documento registra evidencia estática del APK original. No se modificó el código del juego ni se ejecutó REA/runtime en este bloque.


## Actualización: alcance del opcode 0x1B y descarte del widget como selector dedicado

Se reconstruyó de extremo a extremo el subsistema global `b0/t` asociado al opcode entrante/saliente `0x1B`. El paquete contiene un UTF inicial descartado, un byte de cantidad y elementos `UTF + short`; el callback `0x15AF3` devuelve el `short` elegido mediante un paquete `0x1B` con ese único campo. El documento detallado es [`section-05-server-option-menu-subsystem.md`](section-05-server-option-menu-subsystem.md).

La revisión transversal de referencias entrantes demuestra que `b0/t` es un widget global reutilizado por la selección de servidores (`b0/E`), otras opciones de UI (`b0/B`) y múltiples pantallas del mundo/juego (`b0/y`, `b0/l`). Por tanto, no es una pantalla dedicada a personajes. El opcode `0x1B` sigue siendo un candidato posible para transportar opciones que podrían representar personajes en cierto contexto, pero el cliente inspeccionado no etiqueta los elementos como personajes ni prueba que el `short` sea un ID de personaje. No se asigna esa semántica sin evidencia del flujo posterior o del servidor.

Estado global de Sección 05: **EN CURSO**. La lista real de personajes existentes y su transición inequívoca al mundo siguen sin localizarse.


## Corrección de estado — roster real localizado y frontera de creación

Las conclusiones tempranas de este archivo que indicaban que la lista de personajes existentes aún no estaba localizada quedan **superadas** por el documento [`section-05-character-roster-opcode-0x18-0x7f.md`](section-05-character-roster-opcode-0x18-0x7f.md). La ruta confirmada del roster es opcode `0x18` / subopcode `0x7F`, con una ranura de preview por servidor y selección que inicia login en ese servidor. El opcode `0x1B` se conserva como menú genérico, no como selector dedicado.

La frontera posterior al formulario de creación también queda ampliada en [`section-05-create-character-response-and-world-entry.md`](section-05-create-character-response-and-world-entry.md): el envío `-28/2` está confirmado, pero no se identificó un ACK entrante exclusivo de creación. El opcode `1` es una respuesta booleana compartida con autenticación; la transición cliente a mundo se enlaza con el parser de recursos/mapa y la marca de un solo uso `b0/j.o`, sin afirmar una secuencia de servidor no observada.


La búsqueda negativa de gestión posterior por personaje (borrar/renombrar/cambiar personaje y persistencia de ID) está registrada en [`section-05-character-management-negative-search.md`](section-05-character-management-negative-search.md). No se halló un control dedicado de gestión individual en el flujo cliente de roster/preview; el texto `Delete account` pertenece a otro menú y no debe confundirse con `Delete character`.
