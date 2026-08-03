# Phase 5 — Import safety modernization

## Status

Phase 5 was completed and scientifically validated on:

- Date: `2026-08-03T19:59:43+02:00`
- Branch: `modern/runtime-safety`
- Commit: `74ac1b894e109aeac1dbb62311112e78a025e11f`
- HISAT-genotype distribution version: `1.3.3`

## Scope

The phase removed or characterized module-level behavior that could:

- execute a tool during import;
- terminate Python during import;
- create multiprocessing resources during import;
- load packaged resources eagerly;
- import optional dependencies eagerly;
- retain obsolete Python 2 compatibility constructs.

No scientific algorithm was intentionally modified.

## Completed work

### Import execution safety

- Prevented CYP data extraction from running during import.
- Preserved command execution through explicit program entry points.
- Replaced the obsolete Python 2 `urllib2` import.
- Prevented optional dependency failures from terminating imports.

### Python 3 compatibility

- Replaced the historical `basestring` compatibility shims.
- Preserved acceptance of both `str` and `bytes`.

### Multiprocessing

- Replaced eager module-level process locks with lazy lock creation.
- Preserved the shared worker lock passed through pool initializers.
- Validated behavior with 1, 2 and 4 threads.

### Packaged resources

- Made settings and version resources lazy.
- Preserved the historical `sanity_check` representation.
- Preserved the public settings and version imports.
- Corrected packaged resource paths.

### Optional dependencies

- Made `openpyxl` fully lazy.
- Preserved the historical user-facing error when spreadsheet
  functionality is invoked without the dependency.

## Final validation

```text
phase=5.8-import-safety-closure
branch=modern/runtime-safety
commit=74ac1b894e109aeac1dbb62311112e78a025e11f
audit_exit_code=0
remaining_import_findings=0
classification_exit_code=0
unit_tests_exit_code=0
build_exit_code=0
scientific_run_exit_code=0
wheel_report_count=5
reference_prepare_exit_code=0
wheel_prepare_exit_code=0
normalization_exit_code=0
typing_summary_diff=0
normalized_reports_blank_insensitive_diff=0
thread_matrix_run_exit_code=0
thread_matrix_comparison_exit_code=0
algorithms_modified_during_phase5=no
overall_exit_code=0
```

## Scientific regression contract

The final modernized package was compared with the frozen historical
reference using the HLA-A test configuration.

Validation criteria:

- five reports produced;
- typing summary identical independently of ordering;
- report contents identical after removing characterized blank-line
  differences;
- 1, 2 and 4 thread executions scientifically equivalent.

## Remaining risks

This phase addressed import-time behavior only. The principal remaining
technical risks are:

1. external command execution;
2. network and download handling;
3. broad or silent exception handling;
4. internal `sys.exit` calls;
5. limited scientific fixture coverage outside the HLA-A reference.

These risks are scheduled for phases 6 and later.

## Next phase

Phase 6 begins with a read-only inventory and classification of all
external command executions before any command runner is modified.
