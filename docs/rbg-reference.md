# RBG validation reference

R5.1 qualified PRE/POST on the synthetic locus SYN on both strands. R5.4
passed on both strands after the R6.1 cleanup. The Git source base for all
states is `1e9121ffcdc783afe21f965e1812d6e73083b555`. The historical evidence
was collected on 2026-12-11.

| Path under [tests/reference/rbg](../tests/reference/rbg) | Role |
| --- | --- |
| `inputs/{contiguous,gapped}` | Exact FASTA, MSF, DAT and VERSION files used in R5.1 and R5.4, with exon numbers 1 and 2 or 2 and 3. Both orientations share them. |
| `inputs/{plus,minus}.fa` | Synthetic genome FASTAs. The locus interval in the second FASTA is the reverse complement of the first. |
| `sources/*.snapshot` | Three HLA integration modules from the uncommitted R5.1 POST state. All other package files come from the Git source base. |
| `sources/pre-normalization.patch` | Reconstructs R5.1 PRE by removing positional normalization of exon counts and restoring the original log. |
| `sources/r54-cleanup.patch` | Reconstructs the R5.4 candidate by removing an unreachable exception and updating two comments. |
| `launchers/{plus,minus}.sh` | Original per-case launchers with a configurable Python path. |
| `evidence/{r51,r54}` | Module hashes, historical run summaries, selected stderr and trace logs, and R5.1 checksums of the ten functional files per strand. |
| `evidence/ackr1`, `launchers/ackr1.sh`, `inputs/{before,after}.fa` | Biological witness with captured remapping queries, output checksums and selected logs. |
| `SHA256SUMS` | SHA-256 manifest covering the archived files, with paths relative to this reference directory. |

The archive omits binary indexes, complete generated outputs, caches and
duplicate package trees. The driver regenerates the synthetic indexes and
outputs. The human GRCh38 resources and legacy biological database are local
project dependencies.

## Synthetic reference

Use Bash on Linux or WSL2. The recorded environment was Python 3.10.12
from the project test venv, HISAT2 2.2.1, and local `hisat2-build` and
`samtools faidx`. The exact historical samtools version and Python dependency
lock were not captured. The driver also requires Git, patch, tar and
sha256sum. The launchers use locale C, `PYTHONHASHSEED=0`,
`PYTHONDONTWRITEBYTECODE=1` and enabled sanity checks.

From the source repository root:

```bash
export RBG_PYTHON="$HOME/.venvs/hisat-phase4-tests/bin/python"
runs=$(mktemp -d)
tests/scripts/run_rbg_reference.sh r51 "$runs/r51"
tests/scripts/run_rbg_reference.sh r54 "$runs/r54"
```

The two output paths must be new. The driver verifies the archive, rebuilds
the indexes, checks reconstructed module hashes and runs both repetitions.
Each successful run must return 0 and reproduce the ten nonempty functional
files by SHA-256. It also checks stderr and the negative-strand trace at the
primary-exon calculation. The path-dependent `rbg.version` is outside the
functional comparison.

Expected counts are 2 alleles (1 partial), 1 variant and 1 haplotype per
successful run. On the positive strand the locus contains `0-59p,180-239`.
On the negative strand it contains `0-59,180-239p`, with reversed counts
`{0: 1, 1: 2}` at marker calculation. Shifted numbering in PRE must return 1
with `KeyError: 0` on the positive strand and `KeyError: 1` on the negative
strand at the primary-exon lookup, leaving an empty locus file. R5.4 compares
the cleaned POST state with the same R5.1 functional hashes.

## ACKR1 witness

Use the local legacy database Git repository at
`data/legacy_db/hisatgenotype_db-git` (relative to the project root) and
its commit `c9a47490ab1d41e9fcec87b861a69e195803a149`. The historical RBG
database derives from NCBI dbRBC and RefSeqGene. Exact versions of those
upstream inputs were not recorded. Use GRCh38 from the project's
`data/legacy_db/frozen-reference`.

After the synthetic commands above, set `legacy` and `grch38` to the
absolute paths of those two directories. Reuse the reconstructed modules:

```bash
set -e
reference="$(git rev-parse --show-toplevel)/tests/reference/rbg"
export CAPTURE="$reference/inputs"
rev=c9a47490ab1d41e9fcec87b861a69e195803a149
bio="$runs/ackr1"
db="$bio/ackr1/hisatgenotype_db"
mkdir -p "$db/RBG/fasta" "$db/RBG/msf" "$bio/ref"
for f in RBG/{fasta/ACKR1_gen.fasta,fasta/ACKR1_nuc.fasta,msf/ACKR1_gen.msf,msf/ACKR1_nuc.msf,rbg.dat}; do
    git -C "$legacy" show "$rev:$f" > "$db/$f"
    test -s "$db/$f"
done
printf '%s\n' "$rev" > "$db/VERSION"
for f in genome.fa genome.fa.fai grch38; do
    test -e "$grch38/$f"
    ln -s "$grch38/$f" "$bio/ref/$f"
done
for i in {1..8}; do test -s "$grch38/grch38/genome.$i.ht2"; done
ln -s "$runs/r51/pre" "$bio/pre"
ln -s "$runs/r51/post" "$bio/post"
ln -s "$runs/r54/post" "$bio/cleaned"
cd "$bio"
for state in pre post cleaned; do
    bash "$reference/launchers/ackr1.sh" "$state" ackr1 1
    (
        cd "1-ackr1-$state"
        test "$(cat status)" = 0
        sha256sum -c "$reference/evidence/ackr1/functional.sha256"
    )
done
```

The qualified launcher substitutes the 1,627-base pre-fill sequence only for
the second alignment. It verifies the original query against the captured
2,583-base filled sequence. Variant calling and sanity checks still use the
usual inputs. The expected locus contains `85-105p,586-1575` on the positive
strand. The ten functional outputs are bit-for-bit identical across PRE, POST
and the cleaned state, with 21 alleles (5 partial), 62 variants and 21
haplotypes. In the standard R5.1 path, the second alignment of the filled
sequence failed and the locus was removed before marker calculation despite
process status 0. The archive uses the qualified substitution protocol for
the ACKR1 functional comparison.
