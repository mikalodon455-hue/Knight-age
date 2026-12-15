# Project scope — reverse engineering Chú Bé Rồng Online

## Mission

Study the **untouched original Chú Bé Rồng Online Android APK** to understand the client comprehensively and use that knowledge to build an independent server compatible with the original client.

The repository is historically named `Knight-age`, but the actual target is **Chú Bé Rồng Online**, not Knight Age.

## What success means

Produce a source-backed technical specification of the original client's server-facing behavior, sufficient to design, implement, and test a compatible private server. Separate:
- facts established by APK/static analysis;
- behavior confirmed by controlled runtime tests;
- hypotheses that still require packet captures, server responses, or device experiments.

The deliverable is understanding and server compatibility—not a modified client.

## Explicit non-goals

- Do not optimize the game.
- Do not patch gameplay, rendering, performance, resource loading, or connection behavior as product work.
- Do not make a “fixed”, “optimized”, or replacement APK the deliverable.
- Do not modify the original APK or replace the untouched original/decoded tree as the reference baseline.
- Do not treat a client-side workaround as equivalent to understanding or implementing the server.

Previous patches, rebuilt APKs, and candidate fixes are historical experiments that may be inspected as evidence. They are not the project direction and must not be merged as client improvements.

## Whole-APK research workstreams

1. **Artifact and architecture map:** original APK identity, package/version, DEX files, classes, libraries, resources, assets, application startup, activities, and initialization.
2. **Connection lifecycle:** server/host selection, DNS, socket creation, handshake, reconnect, keepalive, disconnect, and session teardown.
3. **Wire protocol:** framing, encryption/obfuscation, opcodes, lengths, serialization primitives, packet construction, parsing, dispatch, and exact client responses.
4. **Authentication and identity:** login, account/session identifiers, character selection, authentication state, and error responses.
5. **World and gameplay:** maps, coordinates, movement, entities, NPCs, monsters, combat, inventory, equipment, skills, chat, shops, parties, guilds, quests, and all other server-authoritative actions.
6. **Resources and data formats:** version negotiation, file manifests/paths, caches, maps, sprites, effects, and serialization.
7. **State machines:** client states, transitions, timers, retries, counters, and server-packet preconditions.
8. **Runtime evidence:** controlled captures/logging and repeatable tests to validate static deductions. Keep credentials and personal account data out of committed documentation.
9. **Server specification:** convert verified findings into message schemas, state transitions, compatibility tests, and a staged independent-server architecture.

## Evidence standard

For every protocol claim, record the supporting APK class/method or runtime observation. Capture direction (client→server or server→client), opcode/subcommand, field order, primitive type, length/encoding, state preconditions, side effects, and client response. Mark unknowns explicitly.

Do not infer that a packet is a normal user action solely because a handler exists; trace the UI/event path or confirm it at runtime. Do not infer server-side validation or timing from client code alone.

## Working rules

- Study the **entire original APK**, not only the communication/network branch.
- Follow call chains across UI handlers, game loops, data models, resources, and native/library code where relevant.
- Preserve the original APK and decoded tree as immutable reference artifacts.
- Keep research notes separate from experiments and any future server implementation.
- Use Git branches/PRs for documentation and reproducible analysis; do not make product patches to the game client.
- Prioritize what the original client expects from a server over changing how the client behaves.

## Current status and immediate next phase

Completed research notes:
- [Whole-APK architecture map](whole-apk-architecture-map.md): manifest, Android entrypoint, engine/render/input path, package-group inventory and coverage ledger.
- [Startup/server/login flow](startup-server-login-flow.md): server list/cache, selection, primary/secondary TCP channels, handshake endpoint handoff, client-info, manual/token login, reauthentication, character-creation request and first concrete map/world snapshot.
- [UI screen and account/profile flows](ui-screen-and-account-flows.md): h0/k lifecycle and subclass inventory, account profile form, generic server-driven list/input prompt, guild lookup, radar, map and world UI panels.
- [Outbound packet helper index](outbound-packet-helper-index.md): 61 a0/b packet send helpers and 272 callsites, with outer types and primitive write sequences.
- [Direct outbound senders](direct-outbound-senders.md): 25 packet constructors outside a0/b, including world HUD, profile, resource, lifecycle and combat senders.
- [Artifact and original Smali access](analysis-artifacts-and-original-smali.md), [original APK structure/assets](apk-original-structure-and-assets.md), and [resource resolution/private cache](resource-resolution-and-private-cache.md).

The DEX header and decoded Smali tree both contain 580 class definitions/descriptors, and their descriptor sets match exactly. REA/JADX reports 562; that report undercounts the original DEX by 18, while the precise reason for the analysis-tool discrepancy remains unknown.

Next:
1. Trace the real outer -125 title/options in normal login to determine whether b0/g is the existing-character selector; trace the response to outer -28/subcommand 2 and login/create rejection paths.
2. Continue caller tracing for b0/A, b0/D, b0/K, b0/i and b0/v; identify every h0/k subclass's open/close route and outbound packet.
3. Build the semantic inventory of all 580 classes: superclass, methods, callers/callees, packet/resource/model references, subsystem and confidence.
4. Expand both outbound indexes into full semantic payload schemas; map b0/y and b0/l UI/world actions, Z/c control packets, resource requests, and app lifecycle messages to inbound handlers and state preconditions.
5. Resolve the server-supplied secondary channel's service purpose and cross-channel routing.
6. Continue all remaining subsystems until every class and meaningful data path has a documented role or an explicit unresolved status.

Combat/actor analysis remains separately reserved by IA_Buenita. Do not patch the APK or turn client-side behavior changes into the project deliverable.
