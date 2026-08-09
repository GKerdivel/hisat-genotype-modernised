# Phase 6.8D — standalone communicate Popen migration

## Scope

This phase migrates five standalone direct `subprocess.Popen()` sites to
the shared `spawn_command()` abstraction.

Affected files:

- `etc/hisatgenotype_HLA_genotyping_PGs.py`
- `hisatgenotype_modules/hisatgenotype_typing_process.py`
- `hisatgenotype_tools/hisatgenotype_extract_RBG.py`

## Execution semantics

Each migrated process preserves its historical lifecycle:

1. start the external command;
2. consume `process.stdout` by iteration;
3. call `process.communicate()` afterward.

Return codes remain unchecked.

## Text and binary streams

The historical HLA genotyping test process did not request text mode and
therefore remains binary.

The other four processes historically used:

    universal_newlines=True

The shared runner exposes the equivalent spelling:

    text=True

No other stream behavior is intentionally changed.

All migrated processes preserve:

    stdout=subprocess.PIPE

and their existing stderr redirection to `/dev/null`.

## Runner migration

Direct:

    subprocess.Popen(...)

calls are replaced by:

    spawn_command(...)

No `shell=True` execution is introduced.

The existing stdout iteration and `communicate()` calls remain at their
historical locations.

## Scope boundary

Other direct `subprocess.Popen()` calls using similar command variables are
not part of this phase.

In particular, the `aligner_cmd` process in
`hisatgenotype_typing_process.work()` remains direct and is classified as a
stdout-streaming case for a later migration phase.

## Audit

The controlled external-command audit changes from:

    38 direct Python call sites

to:

    33 direct Python call sites

for a reduction of five.

The remaining direct runtime primitives include the intentional
`subprocess.Popen()` and `subprocess.run()` implementations inside the
shared command runner.

## Validation

Validation includes:

- five exact migrated command identities;
- preservation of stdout/stderr behavior;
- preservation of text versus binary mode;
- preservation of stdout iteration;
- preservation of `communicate()` lifecycle;
- preservation of unchecked return-code behavior;
- command-runner unit tests;
- full unit-test suite;
- controlled external-command audit;
- `git diff --check`.
