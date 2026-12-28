# iOS assets

Extract iOS UI resources, icons and **non-musical UI sound effects** with GitHub Actions. No local firmware processing required.

## Run
1. Open [Extract iOS assets](../../actions/workflows/extract.yml), then **Run workflow**.
2. Choose iPhone **model** and iOS **version**. Dropdowns are independent snapshots (2026-12-28); incompatible pairs fail before firmware download. `latest` resolves newest firmware available for selected model, not necessarily newest signed firmware. Versions come from representative device generations, not every beta/device-specific build.
3. Start with **mode: validate**. It runs regression tests, resolves ipsw.me metadata, installs checksum-pinned `blacktop/ipsw` and checks CLI availability; it does not fetch firmware.
4. Choose **mode: extract** to read selected filesystem resources from Apple's firmware host using documented ranged extraction, extract on a GitHub-hosted macOS runner and publish release.
5. Find outputs under [Releases](../../releases). Title contains model, identifier, iOS version and build. Repeated runs get distinct tags.

## Outputs
- `UIKit.zip`: UIKit/UIKitCore resource files, not binaries embedded in dyld shared cache.
- `SpringBoard.zip`: SpringBoard resources.
- `Preferences.zip`: Settings/Preferences and preference-pane bundle resources.
- `Icons.zip`: supported asset catalog renditions, including icons, export manifests and logs. All catalog images exported, not only icon-named assets.
- `Sounds.zip`: narrow filename allowlist for keyboard, lock/unlock, shutter and recording-click effects. No music or musical ringtones.
- `manifest.json`: archive member paths, sizes and SHA-256.
- `provenance.json`: source, model/version/build, selected image hashes, tool version, workflow SHA, resource counts and catalog conversion status.
- `SHA256SUMS`: release file hashes.

Original `.car`, PNG, PDF and other supported UI resource files remain unchanged in component ZIPs. For decoder compatibility, unused BOM pointer slots (`0xffffffff,0xffffffff`) are normalized only in a disposable catalog copy; original hashes and files remain intact. Partial/unsupported catalog conversions are explicitly reported; original catalogs retained. Empty exported images or missing resource groups block release. No promise every SF Symbol/vector rendition converts. No audio conversion or app rebuild.

## Limits and safety
Extraction follows [blacktop/ipsw guide](https://blacktop.github.io/ipsw/docs/guides/extract/) using `--remote --files --ranged`. Supported AEA symmetric restore images use tool's built-in normal decryption with published keys. No key cracking, cryptanalysis or bypass. Unsupported layouts fail explicitly; no full-image fallback. Raw APFS/UDIF/GPT support depends on pinned tool.

Only UI resource extensions and explicit non-musical sound-effect filenames requested, not whole filesystem. File paths preserved, symlinks excluded, copies hashed, archives CRC-checked. Source model/build checked against BuildManifest and extracted SystemVersion.plist. Capacity checked during copying, catalog export and packaging; ranged tool output may still hit runner disk/time limits. Full IPSW/image checksum not computed. AEA accessed segments authenticated by tool; unread segments and external APFS seal not verified.


Assets upload to a draft tied to workflow commit; names, sizes and GitHub-provided SHA-256 digests checked before publishing. Failed upload leaves unpublished draft. No user PAT is stored in repository, workflow secrets or runner. Release step uses ephemeral `GITHUB_TOKEN` only.

Apple assets retain Apple's rights; repository does not grant redistribution rights. Review applicable rights before publishing extracted content publicly. No copyrighted music fetched or included.

## Tooling and checks
Python standard library; macOS `hdiutil`; [blacktop/ipsw](https://github.com/blacktop/ipsw) v3.1.764 (MIT, used as external tool); runner-provided `gh`. Tool archives pinned by SHA-256 in script. No external source code copied.

Checks run on Actions: `python3 -m unittest discover -s tests -v`.

## Broad icon coverage

Extraction also scans filesystem-resident system apps, all System/Library asset catalogs and symbol stores, and Settings/status-bar/Control-Center UI resource families. Non-musical audio remains narrowly allowlisted; app audio and executables excluded.

New category archives: `SettingsIcons.zip`, `SystemAppIcons.zip`, `StatusBarIcons.zip`, `ControlCenterIcons.zip`, `SharedIcons.zip`. Each contains `originals/` and `exports/`, preserving source paths. Categories are source-based candidates, not semantically verified runtime icon sets; shared glyph resources in SharedIcons may be needed by multiple areas. Full source-group resource archives and combined Icons.zip remain available.

`coverage.json` lists source bundles, original/export image counts and partial catalog failures per category. `complete: false` is intentional: dynamically rendered icons, some SF Symbols, App Store-delivered default apps and unsupported renditions cannot be guaranteed present/exportable from IPSW. App catalogs can contain more than default launcher icons; variants preserve decoder-generated names and paths.
