# iOS Assets Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Public Actions-only extraction with model/version dropdowns and verified release bundles.

**Architecture:** Python standard-library script resolves ipsw.me catalog entries, invokes pinned ipsw tooling and packages requested assets on GitHub-hosted macOS. Native workflow inputs select model/version; validation runs separately from firmware processing. Release upload uses runner GITHUB_TOKEN.

**Tech Stack:** Python 3, GitHub Actions macOS, blacktop/ipsw, gh CLI on runner.

**Spec:** `docs/superpowers/specs/2026-12-28-ios-assets-design.md`

## Global Constraints
- No local firmware processing, source files, dependency installation or tests.
- Public repository; PAT setup-only, never uploaded or logged.
- Include original UI resources, exported icons and allowlisted non-musical effects only.
- No key discovery, decryption-key lookup or cryptographic circumvention.
- Firmware run needs explicit selected model/version; validate-only can run now.

## Review Focus
- Incompatible dropdown pair fails before firmware request.
- Unsupported encrypted or image format fails without key lookup.
- Missing component or zero exported icons blocks publication.
- Filesystem traversal/symlinks and generated names cannot escape output roots.
- Failed conversion or release upload cannot masquerade as complete delivery.

### Task 1: Resolver and runner-only regression checks
**Files:** `scripts/extract.py`, `tests/check.py`, `.github/workflows/extract.yml`.
**Interfaces:** `resolve(device, version, catalog)` returns matching metadata or ValueError; CLI validation mode executes no firmware download.
- [ ] Write assert-based regression checks for supported/unsupported pair, deterministic build selection, unsafe URLs/names, symlink exclusion and non-musical sound allowlist.
- [ ] Publish and run failing checks on Actions to establish RED.
- [ ] Implement resolver and narrowly scoped input validation; add generated dropdown snapshot for iPhone models and supported iOS versions.
- [ ] Run checks on Actions and require GREEN; verify exact run SHA.

### Task 2: Extraction, icon conversion and release delivery
**Files:** Extend `scripts/extract.py`, `.github/workflows/extract.yml`; update `README.md`.
**Interfaces:** CLI mode `extract` consumes workflow model/version. Writes release archives, file manifest, checksums, provenance and conversion report under runner output directory.
- [ ] Inspect pinned tool source/license/options and runner space; choose supported unencrypted read-only extraction path. Test missing targets, unsafe paths, unsupported catalogs and incomplete uploads with small runner fixtures first.
- [ ] Implement target discovery for UIKit, SpringBoard and Preferences resources; copy only resource types, export catalog images, record failures, allowlist non-musical UI sound names.
- [ ] Verify source/output hashes, archive CRCs, required groups and nonempty exported images; include workflow SHA, source URL, model, version, build and tool revision in provenance.
- [ ] Create uniquely tagged draft release tied to workflow SHA; upload every asset, verify names/sizes/digests, then publish. Keep failed upload draft unpublished.
- [ ] Run validation workflow; obtain fresh independent code review and resolve findings; reverify changed snapshot on Actions.
- [ ] Verify repository ref, workflow input choices and validation run. Report setup done separately from firmware extraction and release, pending explicit model/version selection.
