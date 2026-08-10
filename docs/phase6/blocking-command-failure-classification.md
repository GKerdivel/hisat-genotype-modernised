# Phase 6.9B1 — blocking command failure classification

## Purpose

Phase 6.9B1 classifies the 31 blocking runtime `run_command()` calls whose
non-zero exit status is currently effectively ignored.

The `toolkit_cli.main()` invocation is excluded because its return code is
already inspected, reported, and propagated.

This phase changes no runtime behavior.

## Final classification

The 31 calls are classified as:

- 28 `REQUIRED_FATAL`;
- 3 `BEST_EFFORT_CLEANUP`;
- 0 `OPTIONAL_OR_RECOVERABLE`;
- 0 unresolved.

## REQUIRED_FATAL

A command is `REQUIRED_FATAL` when successful completion is necessary for
the current operation to produce the state or output expected by subsequent
code.

This includes:

- BAM sorting and indexing;
- reference and database downloads;
- archive extraction;
- HISAT2 inspection;
- FASTA indexing;
- installation moves;
- HISAT-genotype index/database construction;
- variant-calling prerequisites;
- Clustal Omega output generation.

Allowing these commands to fail silently can cause subsequent code to run
with missing, incomplete, stale, or invalid artifacts.

## BEST_EFFORT_CLEANUP

Exactly three calls remain intentionally tolerant:

    etc/hisatgenotype_hla_cyp.py
        rm grch38.tar.gz

    hisatgenotype_modules/hisatgenotype_typing_common.py
        rm grch38.tar.gz

    hisatgenotype_modules/hisatgenotype_typing_common.py
        rm genotype_genome_20180128.tar.gz

These commands only remove archives after extraction.

Failure to remove the archive does not invalidate the extracted data or the
next required processing step, so these calls should retain `check=False`.

## Previously ambiguous moves

The following installation moves are `REQUIRED_FATAL`:

    mv grch38 destination
    mv genome.fa genome.fa.fai destination
    mv genotype_genome_matches... destination

Their purpose is to install generated/downloaded artifacts into the
destination expected by later code.

A failed move therefore represents an incomplete installation rather than a
recoverable cleanup failure.

## Clustal Omega

Both:

    run_clustalo()
    run_clustalo_pile()

invoke Clustal Omega specifically to produce their requested MSF output.

No alternate output-generation path or recovery behavior is present in the
characterized call context.

They are therefore classified `REQUIRED_FATAL`.

## Legacy return-code assignments

Three legacy functions assign `.returncode` to a local variable but never
use the variable:

- `_legacy_cli.index_bam`;
- `hisatgenotype_legacy.align_reads`;
- `hisatgenotype_legacy.index_bam`.

These assignments do not constitute error handling.

The associated sort/index operations are required for valid downstream BAM
processing and are classified `REQUIRED_FATAL`.

## Hardening strategy

Phase 6.9B2 will not globally change `run_command()` behavior.

Instead it will migrate coherent functional groups from:

    check=False

to:

    check=True

while preserving the three explicit best-effort cleanup calls.

Each behavioral batch must have:

- a scoped static contract;
- regression tests;
- full unit-suite validation;
- `git diff --check`;
- appropriate end-to-end/thread-matrix validation.

The first batch will harden the reference/database setup commands in
`hisatgenotype_typing_common.py`.
