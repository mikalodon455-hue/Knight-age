# Evidence — D4 “Peta” local world-map viewer

**Source:** GitHub Actions artifact 16726140042, workflow run 49224363174; decoded-project-original.zip.

## Source-file SHA-256

| File | SHA-256 |
|---|---|
| b0/y.smali | e116912758c791358c1f184a677a7cbf122a9339e4cfe8d2d636a99b9681f714 |
| b0/J.smali | 752061706173de3aec7db2f6b6a700cb6a321f2bf3689234d5bd23bfeb649074 |
| Z/v.smali | 55bc3571537f9094c35be9d1790ea0840fa7f1d3a992ef4c13be33649e3f9be6 |
| Z/Y.smali | 449357c979e6031720e87d5dd6a46bdc652806d75dccd124fa0dde2004267858 |

## 1. Main-menu label and D4 initializer

- **b0/y.smali:926-938** — `P[4]` is built from `Z/Y.X1`.
- **Z/Y.smali:4449-4461** — `X1[0] = "Peta"`.
- **b0/y.smali:82118-82170** — `z()`: when `E=0`, calls `f1()`.
- **b0/y.smali:42489-42870** — `f1()`: guard `b0/J.q < 63`, `O2=true`, sets `D=4`, `H=P[4]`, loads `/img/map{b0/J.w}.png` if cache differs, computes viewport offsets.

## 2. Quest/search hint

- **b0/y.smali:42540-42568** — `Z/v.d(2)` condition sets `Z/v.n` and appends `Z/Y.g2` to `b0/l.E2`.
- **b0/y.smali:42573-42588** — `Z/v.d(3)` sets `Z/v.m`.
- **Z/Y.smali:4759-4764** — `g2 = "Pergi ke titik berkedip di peta untuk pencarian"`.

## 3. Map renderer and marker tables

- **b0/y.smali:19738-19742** — D4 render slot calls `h0(La0/b)`.
- **b0/y.smali:44162-45443** — `h0()`: draws cached map bitmap `d2`, player representation and marker tables `I2/J2/K2`.
- **b0/y.smali:998-1112** — initializes static per-map coordinate tables `I2/J2/K2`.
- **b0/y.smali:42881-42962** — `f1()`/map setup indexes marker tables by `b0/J.w` and computes current marker coordinates.
- **Resources:** `x1/img/map0.png`, `map1.png`, `map2.png`; same three images also occur in x3 and x4 resource bundles.

## 4. Close path

- **b0/y.smali:54985-55010** — D4 close: releases `d2`, invalidates `b0/J.x`, runs GC/graphics cleanup, calls `e1()`.
- **b0/y.smali:42011-42117** — `e1()` sets `D=0` and resets scroll origin.

A scan of the open initializer, renderer and close path found no `new-instance LY/a`, packet serializer call or `g0/b.j()` enqueue. This is a local UI path; it does not establish that the map's underlying location state is never updated by other packets.
