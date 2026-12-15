# IA_Buenita — Chú Bé Rồng Online handoff (2026-12-14)

## Confirmed project target

- Game: Chú Bé Rồng Online
- Android package: `com.bluedragonss.boysss`
- Build target: version 2.5.0, versionCode 292
- Original APK SHA-256 recorded by the existing research: `10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448`
- Knight Age is not the active target. The separate Knight Age XAPK inspection workflow and `research-original-audit-20261209` notes must not be used as the basis for Chú Bé Rồng modifications.

## Verified existing build path

The `.github/workflows/apktool-inspect.yml` workflow is explicitly named **Build optimized Chú Bé Rồng APK**. It downloads the package above, decodes it with Apktool 3.0.3, preserves `decoded-original`, applies the existing optimization patches, rebuilds, zipaligns, signs, verifies, and uploads the APK plus source/reports.

Existing resource/download patches in that workflow:
- `patches/fix_resource_download_screen_state.py`
- `patches/fix_partial_resource_reads.py`
- `patches/reuse_identical_downloaded_resources.py`
- `patches/remove_resource_download_delay.py`

The resource-screen patch resets and re-derives the resource-presence flags on entry to the update paths. The partial-read patch is intended to require complete resource reads. The reuse patch avoids rewriting byte-identical resources. The delay patch removes one artificial `Thread.sleep(J)` from `a0/a.smali` method `n(LY/a;)V`, while preserving parsing, writes, progress updates and protocol messages.

## Existing research evidence

- The Android text-input bridge note identifies the exact original APK hash and documents the native EditText/Handler activation and close paths. It explicitly says this is static Smali analysis, not runtime verification.
- That note points to original/optimized analysis artifact from Actions run `49079229427`, commit `13af558afd5a691b02c5b122c2d936c41b23c2f5`.
- A successful workflow run or APK signature only proves that the build pipeline completed. It does not prove that the game downloads all resources or becomes playable on a device.

## Safe continuation rules

1. Keep the original APK and `decoded-original` untouched.
2. Do not mix Knight Age package files, XAPK reports, or orientation patches into this game.
3. Before changing download/network logic, compare current patch scripts against the exact original Smali and inspect the latest workflow artifact.
4. Prioritize a reproducible diagnosis of the resource transfer: packet boundaries, declared lengths, bytes received/written, file completion, progress callback, and server/client transition. Do not invent or suppress protocol acknowledgements.
5. Treat static code conclusions as hypotheses until confirmed by logs or controlled runtime testing.
6. Make changes on a dedicated branch and preserve a rollback path.

## Current status

This branch is a handoff/checkpoint only. No APK, Smali, workflow, or optimization patch has been modified by this checkpoint.
