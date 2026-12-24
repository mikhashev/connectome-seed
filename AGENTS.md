# Rules for agents working in this repository

The order of work, from vision to verdict, is in [docs/WORKFLOW.md](docs/WORKFLOW.md).

## Fixes are accepted by diff and regression test

Set by Mike on 2026-12-24 (Connectome seed chat #89, #90).

1. Every fix comes with a regression test.
2. The test must first **catch the error on the old code**: it fails there, because of that error.
3. The same test must then **pass on the corrected code**.
4. Whoever sends the fix reports the commit and both outcomes. The reviewer reads the diff and can
   repeat both runs.
