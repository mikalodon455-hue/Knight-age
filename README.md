# Knight Age — Android orientation inspection

This repository is being used to inspect the original Knight Age 4.0.4 XAPK before making any changes.

## Goal

- Keep the game in landscape while allowing rotation between normal and reverse landscape.
- Enable immersive sticky mode so Android navigation/status bars stay hidden during gameplay.

## First step: inspect the original package

1. Open **Actions**.
2. Select **Inspect Knight Age XAPK**.
3. Choose **Run workflow**.
4. Paste a direct HTTPS download URL for the original `.xapk`.
5. Run the workflow and download the `knight-age-inspection-report` artifact.

The workflow only extracts and inspects the package. It does **not** modify, rebuild, or sign an APK.

Keep the original XAPK backed up. A rebuilt APK will need to be signed, and Android may require uninstalling the store-installed version first if the signing certificate differs. Split APKs must be installed together.
