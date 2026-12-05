agent: saipen-01
role: core
model_or_runtime: unknown
project: vacterro-bz-map-converter
saipen_version: 8.1.3
protocol_fingerprint: sha256:68cea31c50d0cc242b47f4f2efd7102a5e870d0d623525de13e845fb7570bc36
source_head: 33c1fca344e86a705b16854432273f6c3d91c6c0
source_tree_fingerprint: git-delta-v1:c66baf69a8306f3b95dfc7badb5f72b088f8de8408e933efadc4d149721a1195
discovery_model: git-delta-v1
context_scope: SAIPEN audit, phase DONE
context_available: partial
report_status: complete

Self-audit of the T-2/T-3 session (map converter release + 1203 widening).
Project deliverables verified green (34/34 suite, regression pair FAIL->PASS,
packaged self-test, real-corpus byte-exact restore). Findings below are
friction points in the SAIPEN runtime's own remediation hints, not defects
in the delivered project.

## RUN 1

IMP-001 [P3] [OTHER] [observed] [note] source-disp remediation hint names a runner that cannot succeed in this project shape
expected: the refusal's next step ("python tools/core_unit.py focused T-### --pattern <test file>") produces an authentic execution receipt for the named test file
actual: focused discovery is hardwired to tools/ ("-s", "tools"), so a project whose canonical test tree is tests/ gets EMPTY_TEST_SELECTION and no receipt; the working route was `saipen test suite declare -- <command>` + `saipen test suite run`
evidence: this session, T-2 dispositions for SRC-002:R004 (three refusals, then SUITE_DECLARED/SUITE_RECORDED succeeded); focused_unit.py line 382 hardwires the tools/ discovery root

IMP-002 [P3] [OTHER] [observed] [note] regression-contract context needs the full import closure of the oracle; an import-failure pair is reported as a pair failure without naming the cause
expected: the contract schema documents that the sandbox copies only `context` files (so context must include every import the oracle needs), and a startup/import failure is refused as "startup" rather than counted as the FAIL half of a pair
actual: first execution with a partial context produced two identical ModuleNotFoundError runs and refused as "REGRESSION_PAIR_FAILED: measured runs do not prove FAIL then PASS"; the cause was only visible with --json
evidence: .saipen/evidence/regression/regression-execution-1cc5e7390df04286b6c8dda2b4a7213c.json (this session, T-3); fix was adding app/ and tests/__init__.py to context, second execution CHECKPOINTED
