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

El selector de personajes existentes sigue sin estar localizado de forma concluyente. No se inventa una semántica para paquetes que no se han trazado completamente.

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

## 3. Diferencia entre tres estados que no deben mezclarse

| Estado | Evidencia | Lo que sí permite afirmar |
|---|---|---|
| Resultado positivo de opcode 1 | Booleano true; limpia `userAo+B`; llama `h0/d.j()` | La operación de autenticación de esa ruta fue aceptada por el servidor/dispatcher. |
| Apertura de `b0/j` por opcode 2 | `b0/j.o=true`; factory `b0/j.j()`; `b0/j.f()` | El cliente entra en el formulario de creación de personaje. |
| Selección de personaje existente | No localizada todavía | No se puede afirmar qué opcode entrega la lista, qué clase la dibuja ni qué paquete selecciona un elemento. |

## 4. Evidencia y límites

- `smali/a0/a.smali`: dispatcher `n(LY/a;)V`, cabecera del opcode en torno a 19239; rama opcode 2 en torno a 38548–38593; rama opcode 1 en torno a 38594–38620.
- `smali/b0/j.smali`: clase de creación/configuración; factory `j()`, activación `f()`, dibujo `d()` y eventos `e(int,Object)`.
- `smali/f0/a.smali`: destino de la respuesta negativa `A(String)` y transición auxiliar `j()`.
- `smali/h0/d.smali`: método `j()` vuelve a evaluar credenciales guardadas; ya documentado en Sección 04.

### No demostrado

1. Qué opcode o combinación de paquetes entrega la colección de personajes existentes.
2. Si la respuesta positiva de opcode 1 precede siempre a la lista, o si hay rutas alternativas/auto-login.
3. La estructura de cada registro de personaje (ID, nombre, clase, nivel u otros campos).
4. La clase que presenta el selector real, los eventos de selección y el mensaje saliente que elige un personaje.
5. La transición posterior a la selección y el punto exacto en que empieza el estado de mundo.

No se atribuyen nombres de negocio a opcodes desconocidos ni se infiere el comportamiento del servidor a partir de una sola rama cliente.

## 5. Próximo tramo de investigación

Para cerrar esta sección hay que seguir, desde `a0/a.n(LY/a;)`, las demás ramas que modifican el estado de sesión después de la autenticación; localizar las clases que almacenan colecciones de personajes y los mensajes salientes relacionados con elegir/entrar; después enlazar esa elección con la inicialización de mundo. Este seguimiento debe excluir el gameplay propiamente dicho y coordinarse en PR #1 antes de reservar nuevas clases que puedan coincidir con el trabajo de otro agente.

## Estado

**PARCIAL — bifurcación autenticación → creación de personaje demostrada; selector de personajes existentes pendiente.**

Este documento registra evidencia estática del APK original. No se modificó el código del juego ni se ejecutó REA/runtime en este bloque.
