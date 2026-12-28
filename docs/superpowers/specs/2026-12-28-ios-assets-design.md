# iOS asset extraction design

## Intent and scope
Public repository Anemonastrum/ios-assets. GitHub Actions supplies native iPhone-model and iOS-version dropdowns. Firmware metadata comes from api.ipsw.me, with compatibility checked before downloading. All firmware probes, downloads, extraction, tests and packaging run on GitHub-hosted runners, never on the requesting machine.

Collect UIKit resource bundles, SpringBoard and Preferences/Settings resources; preserve original PNG/PDF/Assets.car files and export supported catalog renditions, including icons. Collect only allowlisted non-musical UI sound effects, including keyboard, lock/unlock and camera shutter sounds. Do not fetch music or musical ringtones. Do not extract dyld framework binaries or reconstruct missing resources.

## Approaches
Chosen by user: native Actions model/version dropdowns. They are static, not dependent dropdowns; incompatible combinations fail with available versions. Text inputs rejected because user requested chooser. Catalog choices are a documented snapshot, with a newest-available option and deterministic build choice.

## Execution and publication
Use Python standard library orchestration and pinned blacktop/ipsw tooling on GitHub-hosted macOS. Prefer direct file extraction when supported to limit disk pressure; otherwise use read-only filesystem image mounting within measured runner capacity. Do not bypass cryptographic protections: unsupported encrypted inputs fail explicitly. No keys, decryption-key lookup or cryptanalysis.

Use a validation-only Actions run first. Firmware extraction requires a user-selected model/version; no unsolicited multi-gigabyte example run. Publish a uniquely tagged draft release, upload verified archives plus file hashes and provenance, and publish only after every upload succeeds. Title contains model, identifier, iOS version and build. Native icons remain intact; exports unsupported by decoder are listed, not silently called successful.

## Constraints and exclusions
PAT remains in setup control process; Actions uploads use scoped GITHUB_TOKEN. No local checkout, firmware data, extraction tools or tests. No Apple rights transfer or relicensing. Public redistributions remain subject to applicable rights. No promise all device generations, encrypted firmware or catalog codecs work before tested. No shared-cache executable extraction, UI preview, app rebuild or device flashing.

## Builder decisions
Repository public (user). iPhone models only, matching proposed scope. Include non-musical sounds only. Exact first firmware model/version remains user's choice. Keep original filesystem paths, fail on missing required components or empty icon results, preserve diagnostics for partial catalog conversion. Do not claim release delivery from workflow setup alone.
