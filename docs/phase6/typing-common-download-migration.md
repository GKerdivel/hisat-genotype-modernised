# Phase 6.7T — typing-common download shell migration

## Scope

This phase migrates the two dynamic `os.system(cmd)` loops in
`hisatgenotype_modules/hisatgenotype_typing_common.py`.

The affected functions are:

- `download_genome_and_index`;
- `download_genotype_genome`.

Both historical loops stored shell command strings in a `script` list and
executed them sequentially through `os.system()`.

## Historical GRCh38 workflow

`download_genome_and_index()` executed, in order:

1. download the GRCh38 HISAT2 archive with wget;
2. extract it with tar;
3. remove the archive;
4. run `hisat2-inspect` with stdout redirected to `genome.fa`;
5. create `genome.fa.fai` with samtools;
6. move the GRCh38 directory to the destination;
7. move `genome.fa` and `genome.fa.fai` to the destination.

The `os.system()` return value was ignored for every operation.

## Historical genotype-genome workflow

`download_genotype_genome()` executed, in order:

1. download the genotype-genome archive;
2. extract it with tar;
3. remove the archive;
4. move every path matching `genotype_genome*` to the destination.

The final operation relied on shell wildcard expansion.

## Migrated execution

External commands are now passed as explicit argv to the shared
`run_command()` helper.

All migrated calls use:

    check=False

This preserves the historical unchecked return-code behavior.

No `shell=True` behavior is introduced.

## HISAT2 inspect redirection

The historical:

    hisat2-inspect grch38/genome > genome.fa

is represented by opening `genome.fa` in binary write mode and passing the
file handle through `stdout=`.

This removes shell redirection while preserving the generated file.

## Wildcard expansion

The historical:

    mv genotype_genome* DESTINATION

requires shell glob expansion.

The migration therefore uses:

    sorted(glob.glob("genotype_genome*"))

before invoking `mv`.

When no path matches, the literal historical pattern is retained as the mv
operand. This preserves the historical non-blocking failure behavior instead
of silently turning a failed move into a successful no-op.

## Historical contract maintenance

The earlier simple-shell migration contract contained a global assertion
that exactly three matching `run_command()` calls existed.

6.7T legitimately introduces additional runner calls in
`hisatgenotype_typing_common.py`, making that global cardinality assertion
obsolete.

The historical test was therefore narrowed to verify the identity of the
three commands originally migrated by that phase rather than counting all
future runner calls.

No production behavior is changed by this test maintenance.

## Controlled audit

The BEFORE and AFTER inventories were produced from controlled detached Git
snapshots.

Results:

- BEFORE `python_call_count`: 43;
- AFTER `python_call_count`: 41;
- exact reduction: 2;
- syntax errors: 0 before and after.

The audit counts external-call sites rather than the number of individual
commands represented by an argv sequence. Consequently, replacing two
`os.system(cmd)` call sites produces the expected reduction of two.

## Remaining os.system inventory

After 6.7T exactly three tracked-source `os.system()` calls remain:

1. the compound HISAT2 download/extract/remove command in
   `etc/hisatgenotype_hla_cyp.py`;
2. the gzip/awk/output-redirection transformation in
   `hisatgenotype_tools/hisatgenotype_build_genome.py`;
3. the dynamically constructed alignment pipeline in
   `hisatgenotype_tools/hisatgenotype_call_variants.py`.

These are deliberately deferred because each contains compound shell or
pipeline semantics.

## Validation

Validation includes:

- dedicated 6.7T AST contract tests;
- explicit command-count verification for both migrated functions;
- explicit `check=False` verification;
- verification that shell execution is absent;
- explicit HISAT2 stdout redirection verification;
- explicit genotype-genome glob verification;
- maintenance and revalidation of the historical simple-shell contract;
- command-runner tests;
- Python compilation;
- controlled BEFORE/AFTER external-command audits;
- exact three-call remaining `os.system()` inventory;
- complete unit-test suite;
- `git diff --check`;
- wheel build and wheel-content validation;
- standard 1, 2 and 4-thread scientific matrix.
