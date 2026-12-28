# SDD ledger — plan: docs/superpowers/plans/2026-12-28-ios-assets.md

Pre-flight: Task 1 resolver supplies firmware selection for Task 2; signatures aligned.
Ruling: Remote Git Data API publication on main replaces local worktrees/ledger scripts — user explicitly prohibits local execution; all source/tests live remotely.
Task 1: complete — RED 52255033264 missing implementation; GREEN 52255199960 six regression checks on f79fb52.
Task 2: in progress — RED 52255262796 four missing packaging/image/release functions, six existing checks pass.
Ruling: Direct ranged member extraction plus native read-only hdiutil replaces ipsw mount — upstream mount automatically decrypts AEA inputs; explicit encryption rejection required. Modern encrypted firmware unsupported.
Ruling: No real firmware extraction until user selects model/version — plan explicitly requires choice; validate-only smoke run now.

Task 2: complete for setup/validation — GREEN 52256399319 13/13 checks; metadata/tool smoke 52256401315 succeeded at 18358a6cd9938726589a3d8ca2c342d58044c268. Real firmware extraction and release remain unverified, pending model/version selection.
Final: fixed disk gate uses selected uncompressed remote ZIP member sizes and capacity rechecks — remote inventory/capacity regressions RED 52256294146 → GREEN 52256399319.
Final: fixed unreadable filesystem scans now raise and lstat classifications exclude symlinks — unreadable tree regression RED 52256294146 → GREEN 52256399319.
Final: minor (deferred): classify catalog export manifest states beyond current per-catalog exit codes/logs.
Final: minor (deferred): orchestration fixtures for catalog command failure and draft upload ordering; helper and review-boundary regressions pass.
Final verification: main ref and scripts/tests/workflow readback match exact verified snapshot 18358a6cd9938726589a3d8ca2c342d58044c268. No local checkout or firmware processing. No releases published.

Guide-based extraction follow-up: documented ipsw ranged extraction supersedes earlier unencrypted-only design ruling. Ordinary decryption using published keys is supported; no cryptanalysis added.
Verified extraction/release: run 52264146818 at f721e1d4f26c70bdfd985c95bf0df3889642afb6 succeeded. iPhone12,5 iOS 27.3 build 24C69; 1,911 exported images, 11 sounds; 4 partial catalogs disclosed. Eight release assets verified against SHA-256 before publication. Release: https://github.com/Anemonastrum/ios-assets/releases/tag/iPhone12-5-iOS-27.3-24C69-52264146818-1
Fresh reviewer: guide/ranged delta 0d2ac65..289fbb6 has no Important findings. Decoder-copy compatibility review completed at c6aa932: no Important findings. Original catalogs remain unchanged; only disposable copies normalize exact unused sentinels. Draft ID 500609083 from failed upload-validation run retained unpublished; not delivery.

Broad icon scan verified: commit 9505ea454f672e3c88e82353e6daf6b81fbbf31a; run 52278913571 success, iPhone19,7 iOS27.3.1 build24C101. 19 runner checks passed. 150323 exported image files, 11 sounds; 107 catalog exports nonzero disclosed. Five source-based icon category archives and coverage.json; no runtime completeness claim. 17 release assets, 16 payload digests match SHA256SUMS and GitHub uploaded digests. Static review no Important findings. Release: https://github.com/Anemonastrum/ios-assets/releases/tag/iPhone19-7-iOS-27.3.1-24C101-52278913571-1
