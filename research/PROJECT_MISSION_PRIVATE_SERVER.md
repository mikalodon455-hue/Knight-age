# Project mission: reverse-engineer Chú Bé Rồng Online for a self-hosted server

**This is not a game optimization project.** The objective is to study the original Chú Bé Rồng Online Android APK in depth, understand how the client works and communicates with its backend, and use that knowledge to design and build an independent server compatible with the original client.

The GitHub repository name `Knight-age` is historical/misleading. The target application for this research is **Chú Bé Rồng Online**, not Knight Age.

## What we are trying to achieve

Build an evidence-based technical specification of the original client/server contract, including:

- APK identity, package structure, manifest, DEX/Smali, assets, resources, native libraries, embedded configuration.
- Application lifecycle and execution flow across the entire client.
- Login, session establishment, character selection, world entry, and disconnection/reconnection.
- All gameplay systems that depend on the server: movement, maps, combat, skills, items, inventory, shops, quests, chat, social/guild systems, events, and resource delivery.
- Network transport, framing, opcodes, serialization, encryption/obfuscation, sequencing, request/response behavior, errors, retries, and state transitions.
- Data models, identifiers, configuration, resource formats, and persistence expectations.
- A server architecture and compatibility test plan derived from the findings.

## Explicit non-goals

- Optimizing or tuning the game.
- Improving FPS, graphics, startup time, download speed, or gameplay performance.
- Making client bug fixes or UI changes as the main deliverable.
- Rebuilding or repackaging the APK as the goal.
- Changing protocol behavior based on assumptions about what the server does.

Client patches and rebuilt APKs, if ever needed for a controlled experiment, must be isolated and clearly marked as experiments. They are not the project objective and must not replace or alter the preserved original APK.

## Working rules

1. **Original APK is the reference.** Preserve it unchanged; record hashes and package/version/signature metadata.
2. **Study the whole APK and whole repository.** Do not limit the investigation to a branch called communication or to previously touched classes.
3. **Document before implementing.** Trace callers, callees, state changes, data structures, and cross-subsystem dependencies.
4. **Distinguish evidence levels.**
   - Confirmed: directly shown by code, repeatable runtime behavior, or a protocol capture.
   - Probable: supported by multiple clues but not yet validated end-to-end.
   - Unknown: not established and still requires investigation.
5. **Do not invent server behavior.** Client-side code reveals what the client sends, expects, parses, and displays; it does not by itself prove how the server processes or stores it.
6. **Keep a traceable evidence trail.** Record APK version/hash, file/class/method, relevant offsets or code paths, packet IDs/fields, test conditions, observations, and confidence.
7. **Map complete flows.** For every feature, identify the UI entry point, state/model, packet(s), parser/handler, response effects, and failure paths.
8. **Validate where possible.** Use controlled runtime observations and packet captures to confirm static hypotheses before freezing protocol documentation.
9. **Only then design the private server.** Turn confirmed contracts into protocol specifications, data schemas, service modules, and compatibility tests.

## Research coverage checklist

- [ ] APK provenance and immutable baseline
- [ ] Manifest, components, permissions, and application startup
- [ ] Complete package/class inventory
- [ ] Native libraries and external dependencies
- [ ] Configuration, resources, maps, sprites, and asset formats
- [ ] Connection lifecycle and session/authentication flow
- [ ] Packet framing and transport
- [ ] Opcode catalog and message schemas
- [ ] Login and character lifecycle
- [ ] World/map loading and movement
- [ ] Combat, skills, status effects, and death/respawn
- [ ] Items, inventory, equipment, shops, currency
- [ ] Quests, NPCs, missions, and progression
- [ ] Chat, friends, guilds, parties, and social features
- [ ] Events, rankings, leaderboards, and timed systems
- [ ] Resource/version/update protocol
- [ ] Persistence and server-authoritative state expectations
- [ ] Error handling, reconnect, timeout, and recovery behavior
- [ ] Server architecture and compatibility test suite

## Immediate direction

Continue repository-wide analysis of the original Chú Bé Rồng Online APK. Explore every relevant branch and subsystem, not just communication. The primary output should be durable documentation that explains how the original client works and what a compatible private server must implement.
