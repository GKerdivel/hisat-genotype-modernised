# Phase 6.7L — Legacy HLA/CYP module-level extractor runner migration

## Scope

This phase migrated the remaining standalone `P1_POPEN` process launch in
`etc/hisatgenotype_hla_cyp.py`.

The targeted process is the module-level HLA extraction command using
`extract_cmd`.

## Historical execution contract

The process was launched using:

    proc = subprocess.Popen(
        extract_cmd,
        stdout=open("/dev/null", "w"),
        stderr=open("/dev/null", "w"),
    )
    proc.communicate()

It was followed by a check for:

    ./Default-HLA/hla_backbone.fa

The process return code was not inspected directly.

The historical command therefore used:

- an explicit argv list;
- default stdin;
- stdout redirected to `/dev/null`;
- stderr redirected to `/dev/null`;
- default binary stream mode;
- shell-free execution;
- an immediate `proc.communicate()`;
- generated-file validation after process completion.

## Inventory correction

The earlier static external-command inventory classified this process with
`lifecycle=<none>`.

Inspection of the surrounding source demonstrated that this classification
was incomplete: a `proc.communicate()` occurs immediately after the process
launch.

The migration contract and dedicated tests therefore follow the actual source
behavior rather than the incomplete lifecycle classification.

## Migrated execution contract

The process now uses `spawn_command()` instead of `subprocess.Popen()`.

The migration preserves:

- the explicit `extract_cmd` argv list;
- default stdin;
- stdout redirection to `/dev/null`;
- stderr redirection to `/dev/null`;
- default binary stream mode;
- shell-free execution;
- immediate `proc.communicate()`;
- the subsequent `hla_backbone.fa` existence check;
- absence of explicit return-code inspection.

## Deferred hardening

This phase does not add:

- `check=True`;
- explicit `returncode` validation;
- additional waiting;
- new exception propagation.

Return-code hardening remains separate from command-runner migration.

## Validation

Direct validation includes:

- a dedicated AST contract test;
- command-runner tests;
- Python compilation;
- import-safety audit;
- external-command audit;
- verification of an exact one-call audit reduction;
- verification that the module-level direct `Popen(extract_cmd)` is gone;
- complete unit-test suite.

The standard 1, 2 and 4-thread scientific matrix was also executed as a
global non-regression check.

Because this migration affects historical code under `etc/`, the scientific
matrix is not claimed to directly exercise this specific process launch.

## Result

This phase completes the previously identified `P1_POPEN` migration batches.

A fresh HEAD-based external-command inventory should be generated before
selecting the next migration category.
