# Broad iOS icon extraction design and plan

Approved scope: broad native IPSW resource scan, four category ZIPs for Settings menu icons, default system app icons, status bar and Control Center, shared symbols, coverage report; rerun iPhone18 Pro Max iPhone19,7 iOS27.3.1. All firmware processing/tests on GitHub Actions; PAT control-only.

Approaches: named bundle list cheaper but misses shared images; user chose broader resource discovery. Keep resource extensions and explicit non-musical audio allowlist; never fetch all app audio or binaries. Scan all filesystem-resident system app catalogs/images and icon-related framework/bundle families. Preserve original paths/catalogs. Include shared UIKit/SpringBoard/symbol resources as explicitly overlapping candidates, not proof of exact runtime use. Store icons per source category with originals and exports; no invented/reconstructed icons. Runtime-drawn symbols, absent App Store payloads and unsupported renditions listed as limits.

Plan:
1. Add runner-only failing checks for broad paths, rejected audio/executables, overlapping categories and original/export packaging with honest coverage.
2. Extend current ranged regex and categorization, reuse decoder/export/archive checks. Add category ZIPs and coverage.json; report bundles, resource/image counts, failed catalogs, and never claim all runtime icons captured.
3. Run regression suite on Actions; independent review; dispatch requested model/build, verify terminal run, uploaded names/sizes/digests and coverage before delivery. Fix scoped blockers if real run reveals them. Retain diagnostics and prior releases.
