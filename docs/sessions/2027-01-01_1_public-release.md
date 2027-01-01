# Public release preparation

## Completed

- Compared the public branches and evaluated three paths for consolidation. Keeping duplicate releases would split maintenance. Merging whole deployment trees would import unrelated operations. Selected individual fixes with offline tests and one public distribution.
- Added Streamable HTTP, explicit public discovery policy, safer errors, OAuth handling, attribution rules and dashboard output controls.
- Regenerated bilingual guidance and verified discovery against the SDK. Added release and contribution guidance, dependency checks and protocol smoke tests.

## To Do

- Recheck transitive TAPI dependencies when upstream releases fixes.
- Expand client interoperability coverage and sanitized provider fixtures as described in the roadmap.

## Verification

- Python 3.11 and 3.13 each passed 309 offline tests. Installer checks passed on 3.10, 3.11 and 3.13. Node.js 22 passed 9 gateway and 26 core tests.
- A local public image served 151 tools over both HTTP transports with read-only filesystem and conflicting edition variables. The stdio check returned the same catalog. Both backends answered local profile queries.
- Hosted CI could not start because of an account restriction. Keep the release unpublished until hosted verification succeeds.
