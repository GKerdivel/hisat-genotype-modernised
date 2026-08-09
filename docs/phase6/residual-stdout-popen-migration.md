# Phase 6.8F — residual stdout Popen migration

## Scope

Phase 6.8F completes the migration of direct runtime
`subprocess.Popen()` calls outside the shared command runner.

The phase starts from seventeen residual Popen sites identified after the
pipeline migration.

They were classified by their stdout lifecycle before modification.

## Classification

The seventeen residual calls consisted of:

- 16 processes whose stdout was consumed by direct iteration;
- 1 remaining producer whose stdout was passed to an existing downstream
  process.

No residual process in this phase inspected its return code.

## Phase 6.8F1 — stdout iterators

Sixteen direct Popen calls were migrated to `spawn_command()` while
preserving their historical lifecycle:

    process = spawn_command(...)

    for line in process.stdout:
        ...

No new:

- `communicate()`;
- `wait()`;
- `stdout.close()`;
- return-code checks

were introduced.

Historical:

    universal_newlines=True

was translated to the equivalent runner option:

    text=True

where applicable.

Binary stdout streams remained binary.

## Phase 6.8F2 — final residual producer

The final direct Popen site was located in:

    hisatgenotype_modules/hisatgenotype_typing_common.py

inside:

    align_reads()

The process assigned to `align_proc` was already used as the upstream
producer of an existing runner-managed downstream process through:

    stdin=align_proc.stdout

The producer itself was migrated from `subprocess.Popen()` to
`spawn_command()`.

Its historical text mode, stdout pipe, downstream wiring and unchecked
return-code behavior were preserved.

No additional lifecycle operations were introduced.

## Historical contract updates

Earlier migration contracts that counted runner calls by command variable
alone were narrowed to their original phase scopes.

This avoids later migrations being incorrectly interpreted as regressions
when the same command variable name is reused in another function.

These changes modify test expectations only; runtime behavior is unchanged.

## External-command audit

At the beginning of phase 6.8F the controlled audit contained:

    19 direct Python external-command calls

After migrating all seventeen residual runtime Popen sites:

    2 direct Python external-command calls

remain.

The remaining calls are intentionally confined to:

    hisatgenotype_modules/_command_runner.py

and correspond to the implementation of:

- `spawn_command()` using `subprocess.Popen()`;
- `run_command()` using `subprocess.run()`.

There are no direct runtime `os.system()` calls.

There are no direct `subprocess.Popen()` calls outside the shared runner.

## Final architecture invariant

Runtime command execution is now centralized through the shared command
runner abstraction.

Direct subprocess primitives remain only inside the abstraction itself.

This phase deliberately preserves historical return-code handling.
Changing ignored return codes into checked failures remains a separate
hardening concern and is outside the scope of this migration.

## Validation

Validation includes:

- AST characterization of all seventeen residual Popen calls;
- dedicated stdout-iterator contract;
- dedicated final-residual-process contract;
- compatibility updates to earlier scoped contracts;
- command-runner tests;
- full unit-test suite;
- controlled external-command audit;
- explicit scan for direct subprocess APIs;
- `git diff --check`.
