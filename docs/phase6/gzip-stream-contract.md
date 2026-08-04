# Phase 6.5D — Historical gzip stream contract

## Scope

Twelve `subprocess.Popen(["gzip"])` calls were characterized in three
functions:

- `hisatgenotype_modules._legacy_cli.reads_from_bam`: 3 call sites;
- `hisatgenotype_modules.hisatgenotype_typing_process.work`: 6 call sites;
- `hisatgenotype_tools.hisatgenotype_legacy.extract_reads`: 3 call sites.

The number of call sites includes mutually exclusive paired and unpaired
branches.

## Shared behavior

All twelve call sites:

- execute the literal `gzip` executable without a shell;
- use `subprocess.PIPE` as standard input;
- stream compressed output to a `.gz` file;
- open the output file with mode `w`;
- redirect standard error to `/dev/null`;
- close the process standard input after writing;
- do not call `wait()`, `communicate()` or `poll()`;
- do not inspect the process return code;
- do not explicitly close the output or error file handles.

Closing standard input signals end-of-file to gzip, but the historical code
does not explicitly wait for compression to finish before continuing.

## Text-mode split

The six call sites in `hisatgenotype_typing_process.py` explicitly use
`universal_newlines=True`.

The three call sites in `_legacy_cli.py` and the three call sites in
`hisatgenotype_legacy.py` do not enable text mode, although their helper
functions write Python strings to the process standard input.

This historical distinction is recorded rather than corrected in this
phase. It may represent an inherited Python 2 assumption and requires a
separate migration decision.

## Lifecycle counts

| Function | gzip sites | stdin close sites |
|---|---:|---:|
| `_legacy_cli.reads_from_bam` | 3 | 2 |
| `hisatgenotype_typing_process.work` | 6 | 4 |
| `hisatgenotype_legacy.extract_reads` | 3 | 2 |

The close counts reflect mutually exclusive paired and unpaired branches.

## Validation strategy

Characterization tests inspect the source AST and freeze:

- call-site counts;
- stdin, stdout and stderr wiring;
- output suffix and open mode;
- text-mode configuration;
- stdin-close structure;
- absence of explicit process completion and return-code checks.

No runtime code, subprocess invocation or scientific behavior is changed in
this phase.

## Next migration boundary

The first migration batch will target the six
`hisatgenotype_typing_process.py` call sites because they already declare
their Python 3 text-stream behavior explicitly.

The historical CLI and legacy-tool variants remain separate because changing
them to text mode would combine command-runner migration with a Python 3
compatibility correction.
