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
