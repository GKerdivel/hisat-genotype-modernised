# Phase 6.7S — HISAT2 inspect output redirection migration

## Scope

This phase migrates one shell-dependent HISAT2 command in
`etc/hisatgenotype_hla_cyp.py`.

The historical command was equivalent to:

    hisat2-inspect grch38/genome > genome.fa

The adjacent compound command that downloads, extracts and removes the
GRCh38 archive remains outside this phase.

## Historical behavior

The command was executed through `os.system()`.

Its behavior was:

- blocking execution;
- shell interpretation;
- stdout redirected to `genome.fa`;
- stderr inherited from the parent process;
- ignored command return status.

The generated `genome.fa` is subsequently used by the existing HLA
genotyping setup.

## Migrated behavior

The shell redirection is replaced with an explicitly opened binary output
file and the shared command runner:

    with open("genome.fa", "wb") as genome_out:
        run_command(
            [
                hisat2_inspect,
                "grch38/genome",
            ],
            stdout=genome_out,
            check=False,
        )

The command now uses an explicit argv list and no shell.

## Preserved contract

The migration preserves:

- the dynamically selected `hisat2-inspect` executable;
- the `grch38/genome` index prefix;
- blocking execution;
- output written to `genome.fa`;
- inherited stderr;
- ignored return status through `check=False`.

No stdin, stderr, text-mode or shell option is explicitly added.

## Output mode

`genome.fa` is opened in binary write mode.

This matches subprocess stdout redirection directly and avoids implicit text
encoding or newline transformations.

## Out-of-scope compound download

The preceding historical operation:

    wget ...grch38.tar.gz; tar xvzf grch38.tar.gz; rm grch38.tar.gz

remains unchanged.

It contains three sequential external operations whose historical failure
semantics and filesystem effects require a separate migration.

## Controlled audit methodology

External-command inventories are compared using controlled detached Git
snapshots.

This avoids pollution from generated and untracked trees such as:

- `build/`;
- `dist/`;
- `*.egg-info`;
- external HISAT2 checkout contents.

For this phase:

- BEFORE direct Python command calls: 44;
- AFTER direct Python command calls: 43;
- exact reduction: 1;
- syntax errors: 0 on both snapshots.

The post-migration controlled source inventory contains exactly five
remaining `os.system()` calls.

## Remaining os.system inventory

After this phase the remaining shell calls are:

1. compound HISAT2 download/extract/remove in
   `etc/hisatgenotype_hla_cyp.py`;
2. one dynamic command loop in
   `hisatgenotype_modules/hisatgenotype_typing_common.py`;
3. a second dynamic command loop in
   `hisatgenotype_modules/hisatgenotype_typing_common.py`;
4. the `gzip | awk > file` transformation in
   `hisatgenotype_tools/hisatgenotype_build_genome.py`;
5. the dynamically constructed alignment pipeline in
   `hisatgenotype_tools/hisatgenotype_call_variants.py`.

## Validation

Validation includes:

- dedicated AST contract tests;
- verification that the historical shell redirection is absent;
- verification of explicit HISAT2 argv;
- verification of `stdout=genome_out`;
- verification of binary output mode;
- verification of `check=False`;
- verification that stderr remains inherited;
- verification that the compound download remains untouched;
- Python compilation;
- command-runner tests;
- controlled BEFORE/AFTER external-command audits;
- exact one-call inventory reduction;
- exact five-call remaining `os.system()` inventory;
- complete unit-test suite;
- `git diff --check`;
- wheel build;
- standard 1, 2 and 4-thread scientific matrix.
