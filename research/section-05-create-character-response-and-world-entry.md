# Sección 05 — Respuesta a creación (-28/2) y transición hacia el mundo

## Alcance y límites de coordinación

Este bloque continúa el formulario de creación `b0/j` ya documentado en [`character-selection-flow.md`](character-selection-flow.md). No vuelve a estudiar su constructor, dibujo, selección de planeta/cabello, puente de texto, validación ni callback de envío. La otra IA mantiene reservados el roster `0x18/0x7F`, `a0/a.y/r`, `b0/E` (roster/cache), `b0/D` y el renderer/avatar `b0/e`/`b0/J); aquí solo se sigue el límite posterior al envío `-28/2`.

- Juego: Chú Bé Rồng Online 2.5.0.
- Paquete: `com.bluedragonss.boysss`.
- APK original SHA-256: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.
- Método: inspección estática del Smali decodificado. No hubo ejecución runtime, conexión al servidor oficial ni captura de tráfico.

## Resultado ejecutivo

El cliente envía la creación como:

`opcode externo -28` → `subopcode 2` → `UTF nombre` → `byte planeta/género` → `byte headId`.

En el cliente original no se localizó un ACK de creación inequívoco que pueda vincularse exclusivamente a ese envío. Hay una respuesta booleana entrante por opcode `1` (error UTF o éxito), pero también pertenece al flujo de autenticación y no contiene correlación con la petición `-28/2`. El parser entrante del opcode `-28` no maneja subopcode `2`; maneja bootstrap/recursos y subcomandos de mundo.

Sí existe una transición cliente coherente con la finalización de creación: el opcode entrante `2` activa `b0/j.o=true`; más tarde, el parser de mundo reinicia el singleton `b0/j.n`, y `b0/l.f()` consume el flag `o` cuando el modelo `b0/J` está listo. Esto enlaza la pantalla de creación con la inicialización del mundo, pero **no demuestra por sí solo qué paquete exacto confirma el alta**.

## 1. Petición saliente y límite del formulario

El formulario `b0/j` y su evento de confirmación están documentados en `character-selection-flow.md`. El paquete se crea con opcode `-0x1C` (-28); escribe subopcode `2`, nombre UTF, índice de planeta/género y el ID de cabeza seleccionado.

La correspondencia semántica del payload se ve en las constantes locales del APK:
- `Z/Y.E0`: `Earth`, `Namekian`, `Saiyan`.
- `Z/Y.f5`: nombres de selección por planeta: `Gohan/Krillin/Yamcha`, `Dende/Piccolo/Kami`, `Vegeta/Raditz/Kakarot`.
- `b0/j.t[q][r]`: tabla de IDs de cabeza que se serializa como segundo byte de opción.

La UI no cambia de pantalla ni marca localmente la creación como exitosa después de enviar. El resultado depende de paquetes posteriores del servidor.

## 2. Respuesta booleana entrante: opcode 1

Archivo: `smali/a0/a.smali`, método `n(LY/a;)V`, rama `:cond_17d`, aproximadamente líneas 38594–38652.

Contrato de lectura:
1. Lee un booleano.
2. Si es `false`, lee un UTF y lo pasa a `f0/a.A(String)`.
3. Si es `true`:
   - pone `h0/d.y=false`;
   - construye la clave `userAo + b0/E.B` y limpia su valor persistido;
   - llama a `f0/a.j()` para limpiar la superposición/modal global;
   - llama a `h0/d.j()` para reevaluar el estado de credenciales.

### Rama negativa

`f0/a.A(String)`, en `f0/a.smali` alrededor de líneas 445–466:
- crea un control de cierre con evento `0x22B2`;
- llama a `b0/w.c(mensaje, ...)` con el UTF recibido;
- asigna esa superposición a `f0/a.g0`.

El texto del servidor se presenta como mensaje/modal; el cliente no lo traduce ni clasifica aquí como “nombre ocupado”, “creación fallida” o “login incorrecto”. No hay limpieza de `b0/j.n` en esta rama.

### Rama positiva

La rama positiva limpia el indicador de estado temporal `h0/d.y`, borra la preferencia `userAo+B`, limpia el modal y actualiza el estado de credenciales. No llama directamente a `b0/j.n=null`, no invoca el parser de roster y no activa por sí sola `b0/l`.

**Límite semántico:** el opcode 1 se usa en la ruta de autenticación estudiada en Sección 04. Su formato es compatible con un resultado genérico, pero el Smali no contiene un ID de petición, opcode de origen ni estado que permita atribuirlo inequívocamente a la creación `-28/2`. Por ello se registra como respuesta booleana compartida/candidata, no como ACK confirmado de creación.

## 3. No existe ACK entrante -28/2 en el parser de subcomandos

Archivo: `smali/a0/a.smali`, método `j(LY/a;)V`, rama usada por el opcode externo `-28`.

El parser inspeccionado distribuye los subcomandos `4`, `6–10`, `16–18`, `20`, `35` y `36`. No tiene rama para subcomando `2`.

Esto significa que no se encontró un mensaje entrante `-28/2` procesado como respuesta a la petición de creación. El uso local comprobado de `-28/2` es saliente, desde `b0/j`; no se debe confundir con los paquetes entrantes de bootstrap de recursos que comparten el opcode externo `-28`.

## 4. Transición de creación a estado de mundo

Aunque el ACK específico no está aislado, el cliente contiene un enlace de estado entre la pantalla de creación y la activación del mundo.

### 4.1 Marca de entrada a creación

En `a0/a.n(LY/a;)V`, rama de opcode entrante `2`, aproximadamente líneas 38573–38592:
- limpia el modal con `f0/a.j()`;
- pone `b0/j.o=true`;
- obtiene el singleton `b0/j.j()`;
- llama a `b0/j.f()` para activar la pantalla de creación.

La marca `b0/j.o` se asigna antes de activar la pantalla.

### 4.2 Reinicio del singleton de creación durante el cambio de mundo

Método `a0/a.f(B)V`, aproximadamente líneas 2509–2675. Se invoca desde el parser de estado/mapa `a0/a.g(LY/a;)V` (llamada en torno a la línea 7582).

Entre otros reinicios de estado, este método:
- pone `b0/j.n=null`, liberando la referencia singleton de la pantalla de creación;
- restablece flags de mundo/escena;
- reinicializa estado del modelo mediante `b0/J.i()`;
- actualiza el estado de la escena/cámara a partir del byte recibido.

El método forma parte del límite de inicialización de mapa/mundo; no es una respuesta dedicada a `-28/2`. La reconstrucción completa de `b0/l.f()` queda fuera de este documento y pertenece a Sección 06.

### 4.3 Consumo de la marca en la activación de mundo

Método `b0/l.f()V`, aproximadamente líneas 28419–28695. **Límite de alcance:** la Sección 06 está reservada a la otra IA para reconstruir este método completo y el primer ciclo de mundo. Aquí solo se registra el cruce puntual del flag `b0/j.o`; no se reanaliza el resto del método.

En el tramo relevante:
1. llama a `b0/J.e()` para comprobar una condición de disponibilidad del modelo;
2. si el resultado es true y `b0/j.o` sigue true:
   - pone `b0/j.o=false`;
   - limpia `h0/k.c` (control/foco actual de la pantalla);
3. continúa la activación de `b0/l` mediante `super.f()` y restablece flags del mundo.

La marca `b0/j.o` tiene solo dos usos de lectura/escritura localizados: se pone true al entrar por opcode 2 y se limpia en este punto de `b0/l.f`. Es, por tanto, un marcador de un solo uso que cruza la pantalla de creación hacia la activación del mundo. El gate `b0/J.e()` se trata como dependencia del subsistema de avatar/modelo reservado a la otra IA; no se reimplementa aquí.

### 4.4 Relación con el parser de recursos/mapa

El método `a0/a.j(LY/a;)V` procesa subcomandos del opcode externo `-28`. El subcomando de mapa/escena delega en `a0/a.g(LY/a;)V`; este parser llega al límite que activa `b0/l.f()`. **No se reconstruye aquí `a0/a.g` ni `b0/l.f`**: la Sección 06 los tiene reservados como sistema completo. El análisis previo de subcomandos está en `section-05-parser-a0-a-j.md`; este documento solo registra el borde de limpieza de `b0/j` y el consumo de `b0/j.o`.

Por tanto, el camino local de transición estático es:

`opcode 2 → b0/j`  
`b0/j → petición -28/2`  
`[respuesta específica no identificada] → bootstrap de recursos/mapa`  
`a0/a.g → a0/a.f(B) limpia b0/j.n → b0/l.f consume b0/j.o → mundo activo`

Los corchetes son intencionales: el cliente no revela qué respuesta exacta al envío `-28/2` inicia el bootstrap.

## 5. Corroboración externa de familia de protocolo (no autoritativa)

Se encontró una implementación pública distinta del servidor NRO: [`nvt25/Online_nro — Controller.java`](https://github.com/nvt25/Online_nro/blob/main/NgocRongOnline-Server/src/server/Controller.java), rama `main` (código público antiguo/fork, no el servidor oficial que atiende al APK 2.5.0).

En esa implementación:
- `Controller.login` consulta si existe una fila `player` para la cuenta; si no existe, envía el opcode `2` al cliente.
- `messageNotMap` enruta el subcomando `2` del opcode `-28` a `createChar`.
- `createChar` lee exactamente `UTF name`, `byte gender`, `byte head`; valida el rango del género, comprueba el nombre y, al crear, inicializa el jugador, actualiza recursos/versiones y envía la información inicial.

Esto coincide estrechamente con el contrato binario del cliente 2.5.0: opcode `2` abre el formulario, y el envío `-28/2` lleva nombre + dos bytes de opción. Es una corroboración fuerte del diseño del protocolo NRO, pero **no demuestra el comportamiento exacto del servidor oficial de esta compilación** ni identifica su ACK específico.

## 6. Errores, retorno y estados que permanecen abiertos

- **Error del servidor:** opcode 1 con booleano false muestra el UTF recibido en una superposición; no se clasifica la causa.
- **Éxito compartido:** opcode 1 con booleano true limpia `userAo+B`, actualiza `h0/d.y` y vuelve a evaluar credenciales; no cierra por sí mismo la pantalla de creación.
- **Salida/cancelación:** los botones Back/confirmación de salida y el cambio de servidor pertenecen al callback de `b0/j` ya documentado en `character-selection-flow.md`; no se reescriben aquí.
- **Cierre real de la pantalla:** la referencia singleton `b0/j.n` se limpia en el cambio de estado/mapa mediante `a0/a.f(B)`, no en la rama positiva de opcode 1.
- **Marca potencialmente persistente:** `b0/j.o` solo se limpia en `b0/l.f()` en el Smali inspeccionado. La ruta de Back de `b0/j` no la limpia explícitamente. Si el usuario cancela la creación y no llega a la transición de mundo, el flag puede permanecer true durante la vida del proceso; el efecto posterior no está probado.
- **No se localizó un handler entrante específico para “nombre ocupado”** en este APK. La cadena de error llega como UTF genérico a `f0/a.A`; la semántica depende del servidor.
- **No se probó runtime:** no hay secuencia real de paquetes que confirme el orden temporal entre `-28/2`, opcode 1 y bootstrap de mapa.

## 7. Conclusión

El formulario de creación ya estaba documentado en `character-selection-flow.md`; este bloque cierra su frontera de red y ciclo de vida:

1. El cliente envía `-28/2` con nombre + planeta/género + head ID.
2. No se encontró un ACK dedicado `-28/2` entrante.
3. Opcode 1 es una respuesta booleana compartida con autenticación; puede mostrar error o limpiar el estado de credenciales, pero no se puede atribuir en exclusiva a la creación.
4. La transición hacia el mundo ocurre por el parser de recursos/mapa: el singleton `b0/j.n` se limpia y la marca `b0/j.o` se consume al activar `b0/l`.
5. Una implementación pública de servidor NRO de otra rama/version respalda el significado del formato, pero no sustituye evidencia del servidor oficial.

**Estado:** respuesta específica de `-28/2` no identificada; enlace de estado cliente desde creación a mundo reconstruido con límites explícitos. No se afirma que la creación se haya ejecutado ni aceptado en runtime.
