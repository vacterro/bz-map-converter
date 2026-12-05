agent: saipen-03
role: core
model_or_runtime: unknown
project: vacterro-bz-map-converter
saipen_version: 8.1.3
protocol_fingerprint: sha256:68cea31c50d0cc242b47f4f2efd7102a5e870d0d623525de13e845fb7570bc36
source_head: 0b24d8bb880a000734ab244610f5783d347f3516
source_tree_fingerprint: git-delta-v1:c66baf69a8306f3b95dfc7badb5f72b088f8de8408e933efadc4d149721a1195
discovery_model: git-delta-v1
context_scope: SAIPEN audit, phase DONE
context_available: partial
report_status: complete

Current-tree audit (canonical seat) for the T-2/T-3 release session. The
project deliverables are all green - 34/34 suite, regression pair FAIL to
PASS recorded by the protocol oracle, packaged --self-test PASS, real-corpus
byte-exact restore, release v0.0.2 published and digest-verified. Both
findings are SAIPEN runtime remediation-hint friction, not project defects.

## RUN 1

IMP-001 [P3] [OTHER] [observed] [note] source-disp remediation hint names a runner that cannot succeed in this project shape
expected: the refusal's next step ("python tools/core_unit.py focused T-### --pattern <test file>") produces an authentic execution receipt for the named test file
actual: focused discovery is hardwired to tools/ ("-s", "tools"), so a project whose canonical test tree is tests/ gets EMPTY_TEST_SELECTION and no receipt; the working route was the declared suite ("saipen test suite declare" + "saipen test suite run")
evidence: re-verified on the current tree 2026-12-05 with the same EMPTY_TEST_SELECTION for --pattern test_gui.py; the T-2 session recorded three EVIDENCE_UNAUTHENTICATED refusals before SUITE_DECLARED/SUITE_RECORDED succeeded

IMP-002 [P3] [OTHER] [observed] [note] regression-contract context needs the full import closure of the oracle; an import-failure pair is reported as a pair failure without naming the cause
expected: the contract schema documents that the sandbox copies only context files (so context must include every import the oracle needs), and a startup or import failure is refused as a startup failure rather than counted as the FAIL half of a pair
actual: the first execution with a partial context produced two identical ModuleNotFoundError runs and refused as "REGRESSION_PAIR_FAILED: measured runs do not prove FAIL then PASS"; the cause was only visible with --json
evidence: committed receipt .saipen/evidence/regression/regression-execution-1cc5e7390df04286b6c8dda2b4a7213c.json (T-3); adding app/ and tests/__init__.py to context made the pair execute and CHECKPOINT
