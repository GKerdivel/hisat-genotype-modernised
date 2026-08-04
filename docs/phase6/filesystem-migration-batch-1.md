# Phase 6.3B — Filesystem migration batch 1

## Scope

Three literal directory-creation shell commands were migrated in:

`hisatgenotype_tools/hisatgenotype_extract_cyp_data.py`

Directories:

- `cyp_var_files`
- `cyp_msf`
- `gen_fasta`

## Previous behavior

Each directory was created with an ignored call to:

`os.system("mkdir ...")`

The subprocess return code was not inspected. The program continued when
directory creation failed, including when the directory already existed.

## New behavior

Directory creation uses `pathlib.Path.mkdir()` through
`_mkdir_compat()`.

The compatibility helper catches `OSError` and returns a status that is
ignored by the existing callers. This preserves the previous control flow
while removing shell execution.

The former shell error message is no longer emitted. Scientific algorithms,
CYP parsing and generated file contents were not modified.

## Validation

- Targeted tests: exit code `0`
- Full unit suite: exit code `0`
- External-command audit: exit code `0`
- Removed Python external calls: `3`
- Package build: exit code `0`
- HLA-A execution: exit code `0`
- HLA-A report count: `5`
- Typing summary difference: `0`

## Thread validation

Not required for this batch because no multiprocessing, scientific command,
HISAT2 invocation or result-processing algorithm was modified.
