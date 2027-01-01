# Public release preparation

## Completed

- Compared the public branches and evaluated three paths for consolidation. Keeping duplicate releases would split maintenance. Merging whole deployment trees would import unrelated operations. Selected individual fixes with offline tests and one public distribution.
- Added Streamable HTTP, explicit public discovery policy, safer errors, OAuth handling, attribution rules and dashboard output controls.
- Regenerated bilingual guidance and verified discovery against the SDK. Added release and contribution guidance, dependency checks and protocol smoke tests.

## To Do

- Recheck transitive TAPI dependencies when upstream releases fixes.
- Expand client interoperability coverage and sanitized provider fixtures as described in the roadmap.
