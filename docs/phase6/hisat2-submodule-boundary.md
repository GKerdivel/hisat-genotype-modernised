# Phase 6.3D — HISAT2 submodule boundary

## Finding

The following filesystem command candidates are located inside the
`hisat2` Git submodule:

- `hisat2/evaluation/simulation/init.py`
  - `ln -s sim_1.fa 1.fa`
  - `ln -s sim_2.fa 2.fa`

They cannot be committed as ordinary files by the HISAT-genotype parent
repository.

## Decision

No modification is currently applied inside the HISAT2 submodule.

Creating a local commit inside the submodule and updating the parent
gitlink would make the parent repository depend on that commit. Such a
commit must first be published through an accessible HISAT2 fork or other
maintained submodule remote.

Until a submodule contribution policy and remote are available, commands
inside `hisat2/` remain inventoried but are excluded from the
HISAT-genotype runtime migration batches.

## Impact

- HISAT2 submodule commit unchanged.
- Parent gitlink unchanged.
- Scientific behavior unchanged.
- No external command removed in this batch.
- No scientific validation required.
