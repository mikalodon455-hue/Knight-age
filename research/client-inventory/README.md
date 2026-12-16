# Original client inventory

This folder contains an independent, evidence-based inventory of the original Chú Bé Rồng Online 2.5.0 APK. It is not a modification or optimization of the client.

**Reference APK:** package `com.bluedragonss.boysss`, version `2.5.0` (versionCode `292`), SHA-256 `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`.

## Documents

1. [Original APK structural inventory](original-apk-structural-inventory.md) — APK/DEX/Smali counts, manifest, permissions, Smali groups, native/dynamic-loader scan and assets.
2. [Embedded Android integrations](embedded-android-integrations.md) — Play Billing handoff, opcode 0x72, DataTransport/CCT backend and dependency boundaries.
3. [Smali call-graph reconnaissance](original-smali-callgraph-reconnaissance.md) — class-to-class invocation graph and high-connectivity hubs.
4. [External web navigation](external-web-navigation.md) — ACTION_VIEW helper and external URL references.
5. [Audio subsystem](audio-subsystem.md) — music/SFX loading, callsites and missing-but-referenced sound IDs.
6. [Internal file store](internal-file-store.md) — app-private versioned files, account/settings keys and cache cleanup.
7. [Multi-slot currency-gated screen and auto worker](upgrade-screen-auto-worker.md) — seven-slot checks and timed worker; exact feature semantics remain unresolved.
8. [Embedded server endpoints](server-endpoint-inventory.md) — static endpoint variants, dynamic server-list parser, exact `NRlink3` decoder and per-server `NRlink_extra` metadata.
9. [TCP transport, framing, handshake and opcode index](tcp-transport-framing-and-opcode-index.md) — socket lifecycle, reader/writer workers, 16-bit and special 24-bit frame lengths, rolling XOR key negotiation and outbound opcode catalog.
10. [Map, tile-table and effect asset formats](map-tile-and-effect-asset-formats.md) — packaged map 39–41 grids, decoration records and effect sprite/frame data.
11. [Bitmap font and image decoder](bitmap-font-and-image-decoder.md) — Vietnamese glyph repertoire, 224-glyph bitmap metadata, scale-specific atlases, TTF fallback and seven-byte image XOR transform.
12. [Dynamic image and effect resource protocol](dynamic-image-and-effect-resource-protocol.md) — named-image/effect request and response structures with nested 32-bit blob lengths.
13. [Account bootstrap and login flow](account-login-request-response.md) — per-server/global credential paths, opcodes -101/-102, credential packet -29 and inbound status opcode 1.
14. [Versioned resource bundle and readiness acknowledgement](versioned-resource-bundle-and-ready-ack.md) — opcode -87 six-blob package, version equality gate, local table reload and outbound opcode -28/subcommand 13.
15. [Entity model and spawn packet](entity-model-and-spawn-packet.md) — shared entity class hierarchy, opcode -5 record construction and base entity field sequence.
16. [Entity lifecycle, movement and action updates](entity-lifecycle-movement-and-action-updates.md) — opcodes -6/-7/-8 for removal/movement/state and first-pass mapping of transient action-object opcodes -9 through -13.
17. [Local-player movement packet](local-player-movement-packet.md) — client-to-server opcode -7, coordinate/flag payload, last-reported position cache and the distinction from inbound -7.
18. [NR_part / NR_image deferred-load callsites](nr-part-and-image-deferred-load-callers.md) — exact callers and guards for the shared table loader, cross-referenced to the established resource and world-entry reports.
19. [Game-surface frame tick](game-surface-frame-tick-f0-a.md) — frame-thread cadence, f0/a.a() update orchestration, deferred map-image requests, timed messages and active-screen hooks.
20. [MainActivity lifecycle and Android input bridge](main-activity-lifecycle-and-input-bridge.md) — root view startup, fullscreen/display scaling, custom text-input handoff, key handling, resume restoration and destruction order.
21. [World-entry map-cache fallback and screen transition](world-entry-map-cache-fallback-and-screen-transition.md) — original-APK cross-check of normal local-map loading, outer-10 fallback request, retained outer-`-24` packet replay through outer-`-28`/10, shared scene-tail parsing and screen activation.
22. [Timed world-scene event object Z/u and opcode -34](timed-world-event-z-u-opcode-34.md) — deep-dive supplement to protocol-baseline sections 375–377: type-4 scene-record creation, H1 lifecycle, Z/G hit/countdown path, timed progress state, choice-menu callback chain and outbound -34/0x16 messages.
23. [World-surface touch routing, target selection and click-to-move](world-touch-target-selection-and-click-movement.md) — b0/n target interface, registry priority, b0/u eligibility, Z/G and b0/q hit tests, Z/X zone callbacks, Z/y waypoint creation, map-bit collision correction and the existing -7 movement sender.
24. [Entity effect sprite-group lookup: h2 and outer -63](entity-effect-sprite-group-opcode-minus-63.md) — original-APK deep dive extending protocol-baseline sections 183–185: lazy h2 lookup, -63 request/response, La/b.g cache, b0/e.d0 frame selection and separation from -66 effectdata / -62 pending assets.
25. [Item/appearance catalogue and pending sprite-group loader: -47/-46/-62](item-catalogue-pending-assets-opcodes-minus-47-minus-46-minus-62.md) — original-APK completion of protocol-baseline sections 251–255: La/a catalogue records, La/b pending vector, exact -62 response parser, lazy icon requests and b0/I loading/preview overlay.
26. [Data-driven effect instance lifecycle and world render](data-driven-effect-instance-lifecycle-and-world-render.md) — supplement to the effect asset/protocol reports: m/e instance constructors, m/f definition cache, global m/c layer pass, entity V3/P1/Q1 updates, six update modes, frame rendering, cleanup and h2 effect attachment.
27. [NR_effect transient frame animations: m/o and m/g](nr-effect-transient-frame-animations-m-o-m-g.md) — closes the NR_effect → b0/l.y1 → m/o/m/g path: binary frame records, six m/d manager vectors, fixed/entity/action anchors, per-frame update/removal, render caps, reset and producer callsite inventory.
28. [NR_dart projectile flight, trails and entity hit completion](nr-dart-projectile-flight-and-impact-callback.md) — original-APK validation supplement to protocol-baseline sections 49–50/187: Z/d parser, m/n steering and fixed-point substeps, particle trails, -1/-100 terminal sentinels, b0/e.z K/L callback, m/o impact effects and producer inventory.
29. [Entity-owned NR_dart projectile: Z/E descriptor lifecycle](entity-owned-nr-dart-projectile-z-e-descriptor-lifecycle.md) — original-APK validation supplement to protocol-baseline section 189: NR_skill Z/M/Z/L selector, k>=100 → w1[k-100], b0/e.z2 owner slot, O0/c0 update-render, 20px arrival, I0.z callback, u0 attachment rebuild and input gates.
30. [Entity-owned NR_arrow helper: Z/b descriptor lifecycle](entity-owned-nr-arrow-helper-z-b-descriptor-lifecycle.md) — original-APK validation supplement to protocol-baseline section 188: NR_arrow three-sprite parser, Z/L.k 1–99 selector, y2 owner slot, two-update interpolation, unreachable divisor-2 branch, direction renderer and u0 attachment rebuild.
31. [Descriptor target collections, D2 linked animations and selection roundtrip](descriptor-target-collections-d2-linked-animation-roundtrip.md) — original-APK closure of L0/M0 producers, inbound 0x36/-60 assignments, u0 local serializers, D2/Z/g one-shot child activation and frame draw, plus K0/R0/n0 two-slot marker animation.
32. [Dialogue message, popup and choice UI: m/b lifecycle](dialogue-popup-choice-ui-m-b-and-network-callbacks.md) — original-APK closure of outer 0x26/-70/0x20 presentation modes, multi-page timer, choice-list callback 0x2b31, server-supplied external URL, markup, scrolling, input and overlay rendering.
33. [Staged progress/dialogue state: Z/T and outer 40/41/43](staged-progress-dialogue-state-z-t-outer-40-41-43.md) — original-APK validation supplement to protocol-baseline section 163: exact Z/T payload, stage/progress updates, M0 text routing, Q1/R1 readers, b0/y progress panel, NPC visual refresh and Z/X map-zone gates.
34. [m/d transient-object manager and screen dispatch](m-d-transient-object-manager-and-screen-dispatch.md) — original-APK census of four direct subclasses, six vector roles, deferred-removal queue, world/UI update and render routes, special m/b overlay handling and reset coverage.
35. [Character CAPTCHA challenge: outer -85 original-APK cross-check](captcha-character-challenge-outer-minus-85-original-apk.md) — deep-dive supplement to protocol-baseline section 209: local CAPTCHA background asset, server image/string, q0 hit testing, five-dash answer rotation, per-character -85 response, mode-1 animation and mode-2 m/e completion effect.

## Evidence and limits

- Source artifact: original analysis artifact ID `16835765677`, workflow run `49443539419`.
- DEX class definitions: 580, verified from the DEX header and Apktool output. REA/JADX reports 562; that undercount is recorded as an unresolved tool discrepancy.
- No APK, Smali or workflow code was changed.
- All claims are static unless a document explicitly says otherwise. Packaged code and a reachable static callsite do not prove that a path runs in a normal session.
- The folder is a growing inventory, not a declaration that the whole client is already understood.

## Coverage still required

- Complete first-party class/method map for all 580 class definitions.
- Full first-party method-to-method graph and packet opcode → handler → state → consumer map. The m/b dialogue/popup path and outer -70 external URL source are now traced; the f0/a callback-8881 variable URL source remains open.
- Full world-screen runtime: `b0/l.g()` update, `b0/l.d()` rendering, `b0/l.h()` input, and all remaining entity/effect/action subfunctions and exceptional branches. The CAPTCHA branch inside `Q0()` is now cross-checked in the original; the separate action-bar/drag branch remains cross-referenced to the protocol baseline. The `m/d` manager and all four direct subclasses are now inventoried; other world-screen update/render dependencies remain open. The `Z/u` event, world-surface target/movement, h2/-63 sprite group and -47/-46/-62 item-resource branches are documented separately; they do not close the world runtime.
- Remaining non-combat gameplay, UI, account, world, map, resource and cache flows not already documented in the project baseline or parallel research. The Z/T outer-40/41/43 staged-progress path is now cross-checked in the original APK; other stage/menu and NPC interaction branches still require closure. The global m/n and entity-owned Z/E NR_dart consumers are now cross-checked against the original APK; the NR_arrow/Z/b sibling for 1–99 descriptors is now also cross-checked against the original APK. The data-driven m/e/m/f effect lifecycle is now covered; the separate m/o transient-effect family and its producers remain open.
- Full callsite map for dynamic audio IDs and complete music scene/state semantics.
- Remaining custom binary asset formats and all effect variants with loader schemas.
- Full semantic mapping of entity/action fields and all inbound/outbound opcode payloads.
- Full movement input timing/rate rules and all client-to-server gameplay actions.
- Runtime verification of static hypotheses using the original client, where possible.

Use the original APK hash above when comparing any evidence. Do not mix the original APK with the optimized test APK or infer runtime behavior from the optimized artifact.
