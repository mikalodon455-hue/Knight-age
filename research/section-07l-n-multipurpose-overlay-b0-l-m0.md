# Sección 07L-N — Renderer multipropósito b0/l.m0(La0/b;)V

**Estado:** COMPLETADO para el renderer y sus dependencias directas, con las fronteras de Sección 14 y Sección 09 respetadas.  
**Fuente:** APK ORIGINAL Chú Bé Rồng Online 2.5.0, paquete `com.bluedragonss.boysss`, versionCode 292, SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.  
**Método:** inspección estática del Smali decodificado. No se ejecutó el juego, no se capturaron paquetes en vivo y no se modificó el APK.

## Identidad y caller

**Función:** `Lb0/l;->m0(La0/b;)V`  
**Archivo:** `decoded-original/smali/b0/l.smali`  
**Rango exacto:** líneas 40124–44953 (4.830 líneas).  
**Caller:** `b0/l.d(La0/b;)`, en dos ramas alternativas del draw global (llamadas alrededor de 25046 y 27520).

`m0()` no es un único panel: es un agregador de overlays de mundo con varias rutas mutuamente condicionadas. No se asigna un nombre único de gameplay a toda la función.

---

## 1. Rama de mob CAPTCHA — campo v y estado Z/w

### 1.1 Datos y recursos

- `b0/l.v:Lb0/u`: objeto que habilita esta rama.
- `b0/l.r0:String`: texto mostrado junto al mob.
- `b0/l.l0:String`: cadena de caracteres de la prueba.
- `b0/l.q0:int[]`: estado visual por carácter.
- `Z/w.a`: textura `/mainImage/myTexture2dmobCapcha.png`.
- `Z/w.m`: flag de movimiento/entrada.
- `Z/w.h`: flag de finalización.
- `Z/w.f/c`: posición del sprite.
- `Z/w.e/b`: offsets/cámara guardados.
- `Z/w.j/k/l/i`: contadores, orientación y fase.

### 1.2 Entrada de red — outer -0x55 (-85)

El dispatcher `La0/a.n(LY/a;)` enruta el opcode firmado `-0x55` a la rama que contiene estas acciones (zona `a0/a.smali:28470–28555`):

- **Subcomando 0:** lee UTF y lo guarda en `b0/l.l0`; crea `q0` con longitud igual al String; crea `new b0/u` y lo guarda en `b0/l.v`; limpia `h0/k.c`.
- **Subcomando 1:** pone `Z/w.m=true`.
- **Subcomando 2:** pone `Z/w.h=true` y restaura `h0/k.c` desde `b0/l.j`.

### 1.3 Dibujo cuando v!=null

1. Obtiene al jugador principal con `b0/e.a0()` y usa su posición/dirección para calcular la posición del sprite `Z/w`.
2. Si `Z/w.m` está activo, ejecuta la variante de entrada: avanza el contador `i` y, al superar el umbral 5, limpia `m`.
3. Calcula la orientación `l` según la posición relativa del sprite y del jugador.
4. Dibuja el panel con `Z/G.b(canvas,...)` (helper visual ya documentado en 07L-J).
5. Dibuja `b0/l.r0` con `h0/j.q` en la zona superior del panel.
6. Dibuja `Z/w.a` en `(Z/w.f,Z/w.c+3)`, con flip según `l` y un offset de fase según `Lf0/a.M`.
7. Si `Z/w.h` está activo:
   - limpia `Z/w.h`;
   - crea `m/e` ID `0x12` en coordenadas de mundo derivadas de `Z/w.f/c`, con parámetros `(2,10,-1)`;
   - registra el efecto mediante `m/c.a()`;
   - limpia `b0/l.v`;
   - actualiza `Z/w.e/b` con los offsets negativos de cámara.
8. Si `Z/w.h` no está activo, conserva `v` y la rama permanece disponible para el siguiente draw.

La rama no envía paquetes. La limpieza de `v` depende del subcomando 2 recibido del servidor.

### 1.4 Dibujo de l0 por carácter

Mientras se está en la rama `v!=null`, si `Lf0/a.u==true`:
- centra la cadena usando `Lf0/a.T` y el ancho por carácter `b0/l.k3`;
- recorre todos los caracteres de `l0`;
- si `q0[i]==-1`, dibuja el fondo/estado normal y el carácter con `h0/j.q`;
- en otro caso dibuja el fondo/estado seleccionado y el carácter con `h0/j.r`;
- el fondo se dibuja a `U-25` y el texto a `U-30`.

Si `Lf0/a.u` es false, esta rama retorna sin dibujar la cadena. El método no revela caracteres progresivamente: recorre el String completo.

### 1.5 Entrada de usuario — b0/l.Q0()

`b0/l.g()` llama a `Q0()` (método completo en líneas 20310–23765) solo cuando `Lf0/a.u==true`, `h0/b.a().b==false` y el flag `a` de `b0/t` está desactivado. En el subbloque de la prueba:
- reinicia los estados de `q0[]` a `-1`;
- detecta el toque sobre la posición de cada carácter;
- marca el índice seleccionado con un valor distinto de -1;
- obtiene el carácter de `l0` en ese índice;
- crea un mensaje con opcode firmado `-0x55` y escribe el carácter con `DataOutputStream.writeChar`;
- envía el mensaje por el transporte del cliente.

Por tanto, el renderer y el update/input están separados: `m0()` pinta los estados normal/seleccionado y `Q0()` procesa el toque y envía la respuesta. El contenido exacto del mensaje de respuesta es un carácter, no el String completo.

---

## 2. Rama de HUD condicionada por Z/T y temporizador O

### 2.1 Guardas

Esta ruta solo se alcanza cuando `b0/l.v==null`; si `v!=null`, la rama CAPTCHA anterior termina el método y no se dibujan estas capas. Además, el renderer exige todas estas condiciones:
- `Lf0/a.g0==null`;
- `m/b.H==null`;
- `b0/t.a==false`;
- `b0/y.a==false`;
- el jugador principal tiene el descriptor `b0/e.q0:LZ/T` y `q0.c!=0`;
- `h0/b.a().b==false`;
- `Lf0/a.a0 != b0/v.p`.

**Corrección importante:** `System.currentTimeMillis()-b0/l.O < 10000` no es una guarda de entrada ni apaga el HUD al cumplirse 10 segundos. El renderer sigue ejecutándose; ese intervalo solo determina el ancho/progreso de la barra temporal descrita abajo.

El descriptor `Z/T` se crea en la rama `:pswitch_41` del dispatcher `a0/a.n()` (zona `a0/a.smali:32500–32752`). En `m0()` solo se lee `q0.c` como condición de dibujo; no se interpretan los demás campos de `Z/T` aquí.

### 2.2 Contenido dibujado

- Usa las posiciones `w3/x3` y los offsets del layout `C3`.
- Con `Lf0/a.u==false`, elige `n2` cuando `h0/k.g==10` y `m2` en el otro caso; dibuja el icono short `0x21E`, el valor `t1` y la barra de progreso.
- Con `Lf0/a.u==true`, primero exige que el estado del jugador `b0/e.w` sea distinto de 14. La rama de layout se divide además por `S2.o`, `T2` y el modo `h0/k.g`; no es un único dibujo idéntico en ambas variantes.
- `S2.o` es un bucket de tamaño de pantalla fijado por `f0/b.<init>()): queda true si `Lf0/a.T<300`; para 300–380 se activa `p`, y por encima de 380 se activa `q`. Este renderer solo consulta `o` para elegir la rama de layout.
- Dibuja el valor entero `t1` con el estilo de texto correspondiente y usa las texturas `m2/n2` según la variante de pantalla.
- El progreso se calcula como `floor((now-O)*20/10000)` mientras `now-O<10000`; después pasa a 0. Esto afecta la barra, no la existencia de la capa.
- Los flags `x4`, `A4` y `B4` habilitan iconos adicionales; las ramas usan sprites `0x440` y `0x43F` y texturas `u2/v2`.
- `t1`, `A4` y `B4` son derivados del inventario `b0/e.t0[]`: `t1` suma cantidades de categoría 6; `A4/B4` reflejan los objetos `0xC2/0xC1`. Su productor y actualización incremental pertenecen a Sección 09.
- `x4` es una fuente distinta: `a0/a` lo activa en rutas de actualización de entidad cuando el registro resuelto tiene `h2==30` y `f0==true` (por ejemplo, `a0/a.smali:29212` y `33835`), y existe otra ruta que lo limpia (`20430`). No le asigno un nombre semántico sin evidencia adicional.
- No modifica el descriptor `Z/T` ni los flags de variante.

### 2.3 Origen del timestamp O

El único writer de `b0/l.O` localizado es `b0/l.z()V`, líneas 53921–54217:
- retorna si `player.O3`, `player.L3` o `player.z3>0`;
- respeta un intervalo mínimo de 10 segundos;
- recorre `player.t0[]` buscando una entrada cuyo descriptor `Z/q.b==6`;
- si la encuentra, envía `La0/b.K0(0,1,-1,id)`, crea efectos `m/o` IDs 5 y `0x68`, guarda `O=System.currentTimeMillis()` y actualiza el contador de audio;
- si no encuentra esa entrada, muestra el mensaje `Z/Y.N0`.

El campo `O` es leído por `m0()` y escrito únicamente por `b0/l.z()` en el Smali inspeccionado. No se encontró una relación causal demostrada entre la acción de inventario que actualiza `O` y la asignación del descriptor `Z/T`; el renderer simplemente exige ambas condiciones de estado. No se asigna un nombre de negocio al panel.

---

## 3. Franja de slots V2/W2 — delegada a Sección 14

La función contiene un bloque separado, aproximadamente líneas 43670–44715, habilitado por `N1`:
- elige `W2` o `V2` según `Lf0/a.u`;
- consume posiciones `A3/B3`;
- dibuja iconos/temporizadores y atajos de teclado.

Este bloque se solapa con la gestión UI de skills/slots reservada por IA_Sele en **Sección 14**. Para no duplicar:
- IA_Sele documenta la gestión y el renderer de `V2/W2`, `F0()`, `a0/b0([B)` y el protocolo asociado;
- este documento solo registra que `m0()` contiene esa llamada/capa y la deja fuera de su análisis interno.

No se vuelve a describir el catálogo `Z/N/Z/K`, la asignación de slots ni sus callbacks.

---

## 4. Overlay de controles analógicos — T2/S2

### 4.1 Origen del estado

`b0/y` alterna la preferencia `"analog"` y escribe `b0/l.T2`:
- de 0 a 1, guarda preferencia 1;
- de otro valor a 2, guarda preferencia 2;
- llama a `b0/l.F0()` y `h0/c.g()`.

La ruta del toggle está en `b0/y.smali:53407–53498`. Aquí solo se documenta el estado que consume el renderer, no el menú general de `b0/y`.

### 4.2 Render

Si `T2!=0` y el jugador no está en estado `w==14`:
- dibuja la variante de panel seleccionada por `T2`;
- actualiza la geometría del objeto `S2:Lf0/b`:
  - `S2.k = screenHeight/2 + 40`;
  - `S2.l = screenWidth*3/4 - 40`;
  - `S2.m = screenHeight`;
- dibuja las texturas `C2/D2` en las coordenadas del objeto `S2`;
- selecciona la capa final `k2/l2` según el modo de UI.

`T2==0` suprime esta capa. El renderer no cambia `T2`, no envía paquetes y no procesa el toque que activa/desactiva la preferencia.

---

## 5. Mutaciones, efectos y errores

Mutaciones observadas dentro de `m0()`:
- limpia `b0/l.v` cuando llega el flag `Z/w.h`;
- modifica campos de posición/fase de `Z/w`;
- limpia `Z/w.h` después de crear el efecto;
- actualiza `S2.k/l/m` para el overlay analógico.

Efectos:
- crea `m/e` ID `0x12` en la finalización de la rama mob;
- registra el efecto en `m/c`;
- no envía paquetes desde `m0()` (la respuesta CAPTCHA sale de `Q0()`, y la acción que actualiza `O` sale de `z()`).

La función no tiene un `try/catch` local general. La recuperación de errores depende del caller `b0/l.d()` y de sus bloques protegidos.

---

## 6. Hechos y límites

### Hechos confirmados
- `m0()` reúne varias capas distintas: mob CAPTCHA, texto por carácter, overlay temporal Z/T, slots V2/W2 y controles analógicos T2/S2.
- La prueba de caracteres entra por outer `-0x55`; el cliente responde con el mismo opcode y un carácter.
- El mob/imagen se mantiene mientras `v` exista; el subcomando 2 activa `Z/w.h`, crea el efecto y limpia `v`.
- El HUD condicionado por Z/T requiere `q0.c!=0`; `O` solo determina el progreso de su barra y no su visibilidad.
- El panel de controles depende de `T2`, que se alterna mediante la preferencia `analog`.
- El bloque V2/W2 pertenece a Sección 14 y queda deliberadamente fuera del análisis interno de este documento.

### Límites
- No se asigna nombre semántico al HUD condicionado por Z/T ni al flag `x4`; `A4/B4` se vinculan a los IDs de inventario documentados en Sección 09.
- No se repite el sistema de skills/slots que IA_Sele tiene reservado.
- No se ejecutó el juego ni se modificó el APK.
