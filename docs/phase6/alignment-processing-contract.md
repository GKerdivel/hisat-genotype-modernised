# Phase 6.6B — Alignment-processing command contract

## Scope

Seven direct subprocess calls involved in BAM processing are characterized.

### Standalone index helpers

Two `index_bam()` functions invoke:

`samtools index <bam>`

They use blocking `subprocess.call()` calls. The integer result is assigned
to `bamindex_proc` but is never read.

### Active alignment pipeline

`hisatgenotype_typing_common.align_reads()` performs:

1. aligner output piped into `samtools view -bS -`;
2. `samtools sort`;
3. `samtools index`;
4. removal of the unsorted BAM.

The three BAM-processing processes use `subprocess.Popen()` and
`communicate()`. Their return codes are not inspected.

### Historical alignment pipeline

`hisatgenotype_tools.hisatgenotype_legacy.align_reads()` performs:

1. aligner output piped into `samtools view -bS -`;
2. blocking `samtools sort`;
3. removal of the unsorted BAM;
4. a call to `index_bam()`.

The sort and index return values are assigned but ignored.

## Risk boundary

The two standalone index helpers are the first migration candidates because:

- they do not consume or produce Python pipe objects;
- `subprocess.call()` already waits for completion;
- their integer results are not used;
- command argument lists are already explicit;
- shell execution is not enabled.

The first migration must preserve unchecked behavior. It must therefore use
`run_command(..., check=False)` rather than the runner's checked default.

To preserve the historical local result type, the assigned value should be:

`run_command(command, check=False).returncode`

## Deferred pipeline work

The `samtools view` processes consume `align_proc.stdout` and must not be
migrated independently of their pipe lifecycle.

The active `view`, `sort`, and `index` calls will be migrated only after the
standalone blocking commands and the legacy sort call have been validated.

## Validation policy

This phase adds AST characterization tests only. Production code and
scientific behavior are unchanged.

The tests freeze:

- the total count of seven BAM-processing calls;
- command argument shapes;
- subprocess APIs;
- pipe wiring;
- completion ordering;
- ignored return-code behavior;
- unsorted-BAM removal ordering.
