# Sección 07L-C — Capa auxiliar de entidad: b0/e.n0(La0/b;)V

## Identidad y relación con el draw global

**Función raíz:** `Lb0/e;->n0(La0/b;)V`  
**Archivo:** `decoded-original/smali/b0/e.smali`  
**Rango exacto:** líneas 38223–38909 (687 líneas de archivo).  
**Caller:** `b0/l.d(La0/b;)`, que la invoca para el jugador principal y entidades remotas en una capa distinta del cuerpo `c0()`.

Este método no dibuja el cuerpo, el nombre ni las barras de vida. Dibuja un sprite marcador en `W2/X2` con clipping dependiente de los tiles y del mapa.

---

## 1. Guardas de salida

Retorna sin tocar el canvas si cualquiera:
- `M2==true`;
- `e2==0x179`;
- `f2==0x1D7`;
- `e==true`;
- `d1==true`.

Las dos comparaciones de `e2/f2` son valores concretos de apariencia/estado; no se les asigna nombre semántico.

---

## 2. Primera selección de clipping por mapa y tile

Obtiene `b0/J.q` y usa como excepciones de mapa los valores:
- rango `0x72..0x78`;
- `0x7F`;
- `0x80`.

Si el mapa no está en ese conjunto:
1. Comprueba `b0/J.p(W2+12,X2+1,4)`.
2. Si no se activa esa guarda, calcula la celda `((W2-12)/24,(X2+1)/24)` y consulta `b0/J.o(tileX,tileY)`.
3. Según el resultado:
   - si es 0, define un clip de 100×100 px anclado al origen de celda, llama a `p0()` y restablece el rectángulo con `b(...)`;
   - si no, prueba la celda vecina con `b0/J.o((W2+12)/24,(X2+1)/24)`; cuando esa consulta devuelve 0, define un clip de 24×100 px y lo restaura;
   - si no se activa ninguna condición, comprueba `b0/J.p(W2-12,X2+1,8)`; si es true aplica el clip de 24×100 px.
4. Si el mapa está en el conjunto especial, salta esta primera selección.

Todas las dimensiones usan celdas de 24 px y un desplazamiento vertical de -30 px para el origen del clip.

---

## 3. Sprite marcador

Después de la primera selección:
- obtiene `b0/J.C`;
- dibuja ese sprite en `(W2,X2)` con modo 3.

No hay un cálculo de frame ni una animación local de sprite en esta parte.

---

## 4. Segunda selección de clipping y restauración del viewport

Vuelve a leer `b0/J.q`. Para mapas fuera de `0x72..0x78`, `0x7F` y `0x80`:
1. prueba `b0/J.p(W2+12,X2+1,4)`; si da true, salta a restaurar viewport;
2. si no, consulta `b0/J.o((W2-12)/24,(X2+1)/24)`;
3. si la celda devuelve 0, llama a `n0()` del canvas para liberar el clip;
4. en caso contrario, consulta la celda derecha `b0/J.o((W2+12)/24,(X2+1)/24)`; si devuelve 0, llama también a `n0()`;
5. si ninguna de esas rutas lo resuelve, prueba `b0/J.p(W2-12,X2+1,8)`; si da true, llama a `n0()`.

Finalmente establece el clip al viewport:
- izquierda `b0/l.h1`;
- arriba `b0/l.i1 - Lf0/a.R0`;
- ancho `b0/l.X0`;
- alto `b0/l.Y0 + 2*Lf0/a.R0`.

La función retorna void después de restaurar ese rectángulo.

---

## 5. Efectos y estado

- No escribe campos de `b0/e`.
- No crea instancias `m/e` ni `m/d`.
- No modifica posición ni estado de la entidad.
- No envía paquetes.
- Los únicos efectos son los comandos de clipping/dibujo sobre el canvas.

---

## 6. Hechos y límites

### Hechos confirmados
- `n0()` se bloquea por flags/IDs concretos antes de consultar el mapa.
- Dibuja exclusivamente `b0/J.C` en `W2/X2`.
- Usa dos pasadas de comprobaciones de tile para definir y liberar clipping.
- Los mapas `0x72..0x78`, `0x7F` y `0x80` omiten ambas rutas de selección de clipping por tile, pero conservan el dibujo del sprite y el clip final del viewport.

### Límite
El significado visual de `J.C` y los IDs de mapa se conserva como dato técnico; no se infiere que sea una sombra, marca de suelo o indicador de misión sin revisar el recurso y sus productores. El método queda reconstruido estáticamente de extremo a extremo.
