# SDD ledger — plan: docs/superpowers/plans/2026-12-28-ios-assets.md

Pre-flight: Task 1 resolver supplies firmware selection for Task 2; signatures aligned.
Ruling: Remote Git Data API publication on main replaces local worktrees/ledger scripts — user explicitly prohibits local execution; all source/tests live remotely.
Task 1: complete — RED 52255033264 missing implementation; GREEN 52255199960 six regression checks on f79fb52.
Task 2: in progress — RED 52255262796 four missing packaging/image/release functions, six existing checks pass.
Ruling: Direct ranged member extraction plus native read-only hdiutil replaces ipsw mount — upstream mount automatically decrypts AEA inputs; explicit encryption rejection required. Modern encrypted firmware unsupported.
Ruling: No real firmware extraction until user selects model/version — plan explicitly requires choice; validate-only smoke run now.
