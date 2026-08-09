# Phase 6.8E — Popen pipeline runner migration

## Scope

This phase migrates seven explicit two-process pipelines from direct
`subprocess.Popen()` calls to the shared `spawn_command()` abstraction.

The seven pipelines contain fourteen direct Popen call sites.

Affected runtime files:

- `etc/hisatgenotype_hla_cyp.py`
- `hisatgenotype_modules/_legacy_cli.py`
- `hisatgenotype_modules/hisatgenotype_typing_common.py`
- `hisatgenotype_modules/hisatgenotype_typing_core.py`
- `hisatgenotype_tools/hisatgenotype_legacy.py`

## Pipeline semantics

Each historical producer/consumer relationship is preserved.

Typical structure:

    producer = spawn_command(
        producer_cmd,
        stdout=subprocess.PIPE,
        ...
    )

    consumer = spawn_command(
        consumer_cmd,
        stdin=producer.stdout,
        ...
    )

The existing stream wiring is preserved exactly.

This phase intentionally does not add:

- producer stdout close calls;
- producer wait calls;
- additional communicate calls;
- return-code checks.

Existing lifecycle operations remain where they historically occurred.

## Text mode

Historical:

    universal_newlines=True

is represented through the shared runner as:

    text=True

Binary pipelines remain binary.

Mixed historical pipelines, where the producer and consumer use different
stream modes, retain those differences.

## Scope boundary

Only the seven producer/consumer pipelines classified during phase 6.8C
are migrated.

Other direct Popen calls consuming stdout remain deferred to phase 6.8F.

The direct subprocess primitives inside `_command_runner.py` remain
intentional implementation details of the shared runner.

## Tests

A dedicated AST contract verifies:

- exactly fourteen migrated process sites;
- absence of the targeted direct Popen calls;
- preservation of pipeline stdin wiring;
- preservation of text/binary mode;
- preservation of producer stdout pipes;
- absence of shell execution;
- absence of newly introduced lifecycle primitives;
- unchecked return-code behavior.

The historical alignment-processing contract was updated to expect
`spawn_command()` rather than `subprocess.Popen()` for the migrated legacy
pipeline while retaining its ordering assertions.

## Audit

Controlled external-command audit:

    before: 33
    after : 19
    delta : -14

Expected residual direct runtime calls:

    subprocess.Popen : 18
    subprocess.run   : 1
    os.system        : 0

Of the eighteen Popen calls, one is the intentional internal implementation
of `spawn_command()`. The remaining seventeen are stdout-consuming legacy
call sites deferred to phase 6.8F.

## Validation

Validation includes:

- targeted pipeline runner contract;
- historical alignment-processing contract;
- command-runner tests;
- full unit-test suite;
- controlled external-command audit;
- git diff validation.
