# Phase 6.7U — HLA GRCh38 compound download migration

## Scope

This phase removes the remaining `os.system()` call from
`etc/hisatgenotype_hla_cyp.py`.

The historical command executed three shell commands separated by
semicolons:

    wget ...grch38.tar.gz; tar xvzf grch38.tar.gz; rm grch38.tar.gz

## Historical semantics

Shell semicolon sequencing means that:

- wget is attempted first;
- tar is attempted second;
- rm is attempted third;
- the next command is not conditional on the previous command returning
  success;
- individual return codes were not inspected by the Python code;
- standard streams were inherited.

## Migrated execution

The shell command is replaced by three explicit sequential calls to the
shared command runner:

1. wget;
2. tar;
3. rm.

Each call uses:

    check=False

No shell option or stream redirection is introduced.

The commands therefore remain blocking and preserve the historical unchecked
return-code behavior while removing shell interpretation.

## Relationship to phase 6.7S

Phase 6.7S migrated the adjacent:

    hisat2-inspect grch38/genome > genome.fa

operation while deliberately leaving the compound download untouched.

Phase 6.7U now migrates that deferred operation.

The historical 6.7S contract was updated accordingly: instead of requiring
the compound `os.system()` call to remain, it now verifies that the GRCh38
preparation operations still precede the HISAT2 inspection step.

## Controlled audit

Controlled detached Git snapshots were used to avoid generated or untracked
source-tree pollution.

Results:

- BEFORE `python_call_count`: 41;
- AFTER `python_call_count`: 40;
- reduction: 1;
- syntax errors: 0 before and after.

## Remaining os.system inventory

After this phase exactly two tracked Python `os.system()` calls remain:

1. `hisatgenotype_tools/hisatgenotype_build_genome.py`
   - gzip decompression;
   - awk transformation;
   - output redirection.

2. `hisatgenotype_tools/hisatgenotype_call_variants.py`
   - dynamically constructed alignment pipeline.

Both remaining cases contain genuine pipeline/redirection semantics and are
therefore intentionally deferred to dedicated migrations.

## Validation

Validation includes:

- dedicated 6.7U AST contract tests;
- explicit wget, tar and rm argv verification;
- execution-order verification;
- explicit `check=False` verification;
- inherited-stream verification;
- verification that shell execution is absent;
- verification that `etc/hisatgenotype_hla_cyp.py` contains no
  `os.system()` calls;
- maintenance and revalidation of the 6.7S contract;
- Python compilation;
- command-runner tests;
- import audit;
- controlled BEFORE/AFTER external-command audit;
- exact two-call remaining `os.system()` inventory;
- complete unit-test suite;
- `git diff --check`;
- wheel build;
- standard 1, 2 and 4-thread scientific matrix.
