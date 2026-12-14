# Sección 07H — Diálogo/texto de mundo: m/b.b() y ciclo de mensaje

## Contexto

`m/b` extiende `m/d`. Sus instancias se registran en las listas de efectos `m/d.b` y `m/d.d`; `b0/l.g()` recorre esas listas y llama a `b()`.

La clase no es el transporte de chat de jugadores. Es un motor de mensajes/diálogo visual asociado a un objeto `Z/z`, con texto dividido en líneas, controles `Z/c` y un panel `Z/J`.

---

## 1. Estado de la clase

Campos estáticos:
- `H/I`: instancias de mensaje actuales para dos flujos.
- `J`: texto pendiente en cola.
- `K`: propietario `Z/z` del texto pendiente.
- `L`: panel/diálogo `Z/J` activo.
- `M`: modo que afecta la restauración de opciones.
- `N/O`: temporizadores/posición de scroll compartidos.
- `G`: marca temporal.

Campos de instancia principales:
- `j[]`: líneas ya partidas para dibujar.
- `q[]`: secuencia de líneas que se debe mostrar.
- `o`: objeto `Z/z` asociado.
- `r/s/t`: controles `Z/c`.
- `g`: ancho del panel.
- `m`: alto calculado.
- `k/l`: posición del panel.
- `h/i`: temporizadores.
- `p`: índice de línea actual.
- `D/E/F`: modo, estado y control de interacción.
- `y[20]`: flags de interacción.

---

## 2. Creación de mensajes

### 2.1 Constructor

`m/b.<init>()`:
- inicializa ancho base `g=100`;
- pone bytes de estado `u/v=0`;
- crea `y` con 20 flags;
- limpia `z/A/B/E/F).

### 2.2 d(String,int,Z/z) — construir una instancia

- inicializa el temporizador global `N=10`;
- calcula el ancho máximo según el ancho de pantalla y el estado del teclado;
- limita el ancho a 320 px y usa 64 px para textos muy cortos;
- divide el texto en líneas mediante `h0/j.f(width-10,text)`;
- guarda duración `h`, propietario `o` y publica la instancia en `b0/e.G4`;
- calcula alto `m` a partir del número de líneas y limita el panel a la altura de pantalla menos 80 px;
- registra la instancia en `m/d.b`;
- si el propietario existe y su campo `y==5`, activa `M` y llama a `b0/l.E2.a(1,"")`;
- guarda la marca temporal estática `G`.

### 2.3 c(String,Z/z) — mensaje breve

- convierte el texto en un array de una sola línea;
- activa `b0/e.b5`;
- crea una instancia con duración especial `0x186A0`;
- la guarda en `m/b.I`, asigna `D=5` y posiciona el panel en el centro inferior;
- guarda el texto en `q[]`;
- crea un panel `Z/J` y lo registra como `L`;
- incrementa el contador visual `LD/a.d(13,0.5f)`.

### 2.4 f(String,Z/z) — mensaje multilínea con botón de avance

- divide el texto por saltos de línea usando `b0/C.n`;
- activa `b0/e.b5`;
- crea una instancia de larga duración y la guarda en `H`;
- almacena el array de líneas en `q[]`;
- crea un botón `Z/c` con evento `0x1F40` (8000), texto localizado `LZ/Y.e1` o `LZ/Y.c1`;
- posiciona el botón en la zona inferior;
- incrementa el mismo contador visual de transición.

---

## 3. m/b.b() — update de la instancia

Archivo `smali/m/b.smali`, líneas 2932–3440.

### 3.1 Estado del panel global

- Si existe `L` (`Z/J`), desactiva `b0/l.E2.m` y llama a `L.d()`.
- Si no existe `L`, activa `b0/l.E2.m`.
- Esto sincroniza la presencia del diálogo con el estado del control/panel de juego.

### 3.2 Posicionamiento según teclado y controles

- Si el teclado/puente Android está activo (`Lf0/a.b0.a`), pone `D=0` y calcula `k/l` usando `Lf0/a.T`, el ancho `g` y el alto `m`, además de `Lb0/t.e`.
- Si no está activo, consulta los controles principales de `b0/l.J()` (`c/a/b`) y los controles propios `r/s`.
- Si no hay controles que requieran separación, centra el panel y lo coloca en la parte inferior.
- Si existen controles, usa `D=5` y sube el panel para no superponerse con ellos.

### 3.3 Temporizadores y transición de opciones

- Reduce `h` si es positivo.
- Reduce el temporizador estático `N`; mientras `N>0`, no procesa la transición de opciones.
- Cuando `N) llega a 0:
  - pone `b0/l.E2.b.f=1`;
  - recorre las opciones `b0/p` del panel;
  - conserva las de tipo 70 y cambia las demás a tipo 10.
- Reduce `i` cuando es positivo.

### 3.4 Retirada

- Si el propietario `o` y la instancia global `b0/e.G4` ya no justifican mantener el mensaje, y `h<=0`, elimina la instancia de `m/d.d` y `m/d.b`.
- Por tanto, una instancia puede registrarse en ambas listas para distintas fases de composición/update.

---

## 4. e(int,Object) — eventos del diálogo

### Evento 1000

- Intenta pasar el String recibido a `LH/g.d(String)`.
- Después finaliza `MainActivity` y llama a `f0/a.j()`.
- Es una acción de salida/transferencia de control, no un evento de chat.

### Evento 1001

- Limpia `L`, `b0/e.G4` y `I`.
- Reactiva `b0/l.E2.m`.
- Limpia `b0/e.b5`.
- Si `M` estaba activo, restaura el estado del menú/opciones.

### Evento 8000 (0x1F40)

- Si `N>0`, ignora el avance.
- Si `H` tiene otra línea:
  - crea una nueva instancia `m/b.d(q[p+1],h,o)`;
  - conserva el array `q` y el botón `r`;
  - actualiza `H` y el índice `p`.
- Si ya no quedan líneas:
  - limpia `b0/e.G4` y `H`;
  - reactiva `b0/l.E2.m` y limpia `b0/e.b5`;
  - si hay texto pendiente `J`, crea el siguiente mensaje con propietario `K` y limpia la cola;
  - si `M` está activo, restablece el índice/estado de opciones del menú.

---

## 5. h() — interacción táctil y scroll

- Solo opera la ruta de arrastre/scroll cuando `E) está activo.
- Usa flags de toque `Lf0/a.y[8]` y `y[2]` para incrementar/decrementar el offset global `O) en pasos de 12, limitado entre 0 y `n`.
- Comprueba si el toque cae dentro del rectángulo del panel `k/l/g/m`.
- Si el modo de arrastre está habilitado (`Lf0/a.E`), usa `Lf0/a.G` y el campo `F` para desplazar `O` según el delta del dedo.
- Si existe `L) (`Z/J`), procesa flags de entrada de `Lf0/a.u` y `Lf0/a.z[0/8]` para animar/recorrer el panel.

Esta función implementa interacción del panel, no el transporte de mensajes.

---

## 6. Relación con el update/render

- `b0/l.g()` llama a `m/b.b()` desde las listas de `m/d`.
- `m/b.a(La0/b;)` y `m/b.g(La0/b;,int)` forman parte de la composición visual del texto/panel.
- `m/b.e(int,Object)` recibe los eventos de los controles `Z/c`.
- `m/b.h()` procesa desplazamiento táctil/scroll.

El flujo es: creador `c/d/f` → registro en listas `m/d` → update `b` → draw `a/g` → evento `e` y scroll `h`.

---

## 7. Límite respecto del chat

No se ha encontrado en este flujo un envío de mensaje de jugador ni un parser de paquetes de chat. El método 1000 pasa texto a `LH/g` y termina la Activity; el 8000 avanza líneas de diálogo; los controles `Z/c` pertenecen al panel local.

Por eso se documenta como **diálogo/texto de mundo**, no como chat. La Sección 08 debe seguir los paquetes y el panel específico de chat sin duplicar este motor, salvo que un caller concreto demuestre que lo reutiliza.

---

## 8. Pendientes

1. Seguir quién escribe `m/b.J` y `m/b.K` para reconstruir la cola de mensajes.
2. Seguir productores de eventos 1000/1001/8000 y el origen de las opciones `b0/p`.
3. Estudiar draw `a/g` para documentar layout y render completo.
4. Confirmar qué tipos de objeto `Z/z` crean estos mensajes y cómo se enlazan con diálogos de NPC.
5. Seguir `LH/g.d(String)` solo si se requiere cerrar la ruta del evento 1000; no asumir que es chat.

Este documento cubre el update, creación y eventos principales de `m/b`. El update global `b0/l.g()` sigue abierto por las listas restantes y helpers de cámara/input/auto-combate.
