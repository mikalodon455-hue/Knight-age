# Sección 07I — Manager polimórfico de efectos m/d

## Clase base

Archivo `smali/m/d.smali`.

`m/d` es una clase abstracta para elementos que tienen dos operaciones:
- `a(La0/b;)`: dibujar;
- `b()`: actualizar.

Mantiene seis colecciones estáticas `a/b/c/d/e/f` de tipo `h0/g` (Vector). No implementa por sí misma ni el update ni el render de las instancias.

---

## 1. Update desde b0/l.g()

El método global `b0/l.g()` recorre las colecciones en este orden observado:

1. `m/d.c`
2. `m/d.b`
3. `m/d.d`
4. `m/d.e`
5. `m/d.f`
6. `m/d.a)

Para cada vector:
- toma su tamaño;
- obtiene cada elemento;
- invoca `m/d.b()` virtualmente;
- aísla los errores por bloque con las rutas de excepción del update global.

Las instancias que terminan suelen retirarse a sí mismas desde su `b()); el manager global no usa una condición de expiración común.

---

## 2. Productores localizados

| Colección | Productores observados | Función |
|---|---|---|
| `m/d.a` | `m/g.c(...)` | animación corta de sprite |
| `m/d.b` | `m/o.c/d/f/g(...)`, `m/n.c(...)`, `m/b.d(...)` y otros creadores de `m/b` | efectos vinculados a entidades, proyectiles y diálogos |
| `m/d.c` | no se encontró `addElement` en el Smali original | se actualiza, pero no se identificó productor |
| `m/d.d` | no se encontró `addElement` en el Smali original | algunas rutinas de `m/b` intentan retirarse de aquí, pero no se localizó productor |
| `m/d.e` | no se encontró `addElement` en el Smali original | se actualiza, pero no se identificó productor |
| `m/d.f` | no se encontró `addElement` en el Smali original | se actualiza, pero no se identificó productor |

La ausencia de un `addElement` localizado no demuestra que la lista nunca se use en runtime; solo significa que no apareció un productor directo en el código Smali inspeccionado.

---

## 3. Subclases concretas

- `m/g`: animación fija con contador de repeticiones; se retira de `m/d.a`.
- `m/o`: animación temporal fija o asociada a jugador/mob; se retira de `m/d.b`.
- `m/n`: proyectil/efecto direccional con subpartículas; se retira de `m/d.b`.
- `m/b`: texto/diálogo de mundo con panel y controles; se registra en `m/d.b` y sus rutinas de cleanup también comprueban `m/d.d`.

Cada subclase implementa su propia política de duración, por lo que el vector común no puede reducirse a una sola clase de partículas.

---

## 4. Draw

El render global tiene que recorrer las mismas capas y llamar a `a(La0/b;)` en el orden de composición. Los métodos de draw de cada subclase están documentados por separado o pendientes:
- `m/g.a(...)`;
- `m/o.a(...)`;
- `m/n.a(...)`;
- `m/b.a(...)` y `m/b.g(...)`.

No se declara cerrado el orden visual hasta estudiar `b0/l.d(La0/b;)`.

---

## 5. Conclusión

`m/d` es un manager de colecciones heterogéneas, no una clase de efecto concreta. El update global ejecuta `b()` virtualmente por capas; la clase concreta decide cómo avanzar, cuándo finalizar y desde qué vector retirarse.

La Sección 07 sigue abierta por el render global, los helpers de `b0/l` y la función `b0/l.x(Z)`.
