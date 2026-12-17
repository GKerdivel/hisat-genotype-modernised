# HISAT-genotype modernisation

This repository is a modernised fork of HISAT-genotype, developed by the
Daehwan Kim Lab. HISAT-genotype uses HISAT2 graph alignment and statistical
estimation to type human genes. The [upstream HISAT-genotype website](https://daehwankimlab.github.io/hisat-genotype/)
and the [HISAT2 website](https://daehwankimlab.github.io/hisat2/) describe the
original tools.

- [Genotyping user guide](docs/genotyping-guide.md)
- [Updating an HLA database](docs/hla-database-update.md)

## Install the qualified wheel

Download `hisat_genotype-1.3.3-py3-none-any.whl` from the [R7-SIMPLE release](https://github.com/GKerdivel/hisat-genotype-modernised/releases/tag/modernisation-r7-simple-v1.3.3).
The qualified Linux environment used **Python 3.10.12**, **HISAT2 2.2.1**
and **Samtools 1.13**. The wheel declares Python >=3.8 and no mandatory
Python dependencies. R7-SIMPLE covers the exact versions above. Install
HISAT2 and Samtools separately and place their executables on PATH. The
wheel carries the Python packages and their settings. Scientific references,
indexes and reads are separate inputs. Venv creation requires venv/ensurepip
and the example uses Bash and `sha256sum`.

```bash
wheel=hisat_genotype-1.3.3-py3-none-any.whl
printf '%s  %s\n' e39307b611fcf3a987d303a2e8046988417642dc81965ffb5d133f04097b2b89 "$wheel" | sha256sum --strict -c -
python3.10 -m venv .venv
.venv/bin/python -m pip --no-cache-dir install --no-index --no-deps --no-compile "./$wheel"
.venv/bin/python -m pip check
.venv/bin/hisatgenotype --help
.venv/bin/hisatgenotype-toolkit --help
```

The executable names above are the installed entry points. The main help
can display `usage: _legacy_cli.py` because the entry point delegates to the
packaged legacy parser. Use `hisatgenotype --advanced-help` for advanced
options. Toolkit subcommands and their spelling are shown in toolkit help.
Use package metadata to read the distribution version
(`.venv/bin/python -m pip show hisat-genotype`). The legacy parser's
version banner can be empty in a wheel installation.

## Qualified HLA-C quick start

The R7-SIMPLE C02 invocation uses the archived paired FASTQ from the
synthetic C02 witness and a prebuilt **IMGTHLA 3.66.0** HLA-C graph.
Set `INDEX` to the verified composite directory and `READS` to the
directory containing the two archived FASTQ named below. The composite
includes the graph, HLA database files, GRCh38 FASTA/FAI and reference-index
resources, and the compatible database layout used by the typing command.
Use the identities in the qualification evidence to obtain or verify matching
resources from their authorised sources. The public wheel alone cannot
reproduce C02. Use a fresh writable output directory as the working
directory with the reference inputs in read-only locations.

```bash
# From the directory containing .venv, with INDEX and READS set.
HISATGENOTYPE="$PWD/.venv/bin/hisatgenotype"
CASE_DIR=$(mktemp -d)
(
    cd "$CASE_DIR"
    "$HISATGENOTYPE" --base hla --locus-list C --threads 1 --threads-aprocess 1 \
        -z "$INDEX" --pass-extract --keep-extract --keep-alignment --verbose-level 1 \
        --in-dir "$READS" -1 hla_input_1.fq -2 hla_input_2.fq \
        --out-dir "$CASE_DIR/output"
)
```

Use absolute paths for `INDEX` and `READS`. `--pass-extract` expects
locus-ready reads. The example uses explicit mates, the supplied graph
and one thread, with assembly disabled. Missing resources can trigger
database retrieval or index construction in other invocations. Verify
the composite before running this example.

## Qualification and scope

The six synthetic witnesses used IMGTHLA 3.66.0. Observed two-field
abundances on the qualified path are shown below.

| Witness | Expected groups and observed abundance |
| --- | --- |
| A01 | `A*02:01` 100.00% |
| A02 | `A*02:01` 49.93%, `A*03:01` 50.07% |
| B01 | `B*07:02` 100.00% |
| B02 | `B*07:02` 49.60%, `B*08:01` 50.40% |
| C01 | `C*07:01` 100.00% |
| C02 | `C*07:01` 47.11%, `C*07:02` 52.89% |

The historical C02 failure remains recorded. BUG-003 admits supported
singleton alleles to the existing genomic re-estimation when an expanded
exonic candidate pool exists. The corrected C02 passed through both the
archived BAM and FASTQ paths. A01, A02, B01, B02 and C01 retained their
scientific results.

R5.6.6 covered 11 runs across six witnesses. It directly repeated C02
at one thread, compared C02 at two and four threads, and compared the
other witnesses at one and four threads. Scientific outputs agreed in
that scope. B02 at four threads changed SAM record order within two
coordinate groups; canonical records, multiplicities and the scientific
report block agreed.

R7-SIMPLE passed 43/43 controls, including 539/539 tests, an audit of 27
files with zero errors or findings, five targeted import origins and one
C02 FASTQ run. Its C02 met the strict decoded SAM and index contract
against D6a after three approved header path substitutions. The BAM and
BAI files differ at the byte level. The audit and import checks cover
their recorded scope, including two approved SOURCE exceptions and six
AST-fragment cases. The installation provenance decision used external
wheel hashes and installed record checks because pip 22.0.2 left the hash
absent from `direct_url.json`.

This research qualification covers six synthetic witnesses for HLA-A,
HLA-B and HLA-C. It provides neither clinical validation nor exhaustive
multi-locus validation. Other reference releases, loci and workflows are
outside its demonstrated scope. The historical standard ACKR1 realignment remains
excluded. The [RBG reference](docs/rbg-reference.md) records the synthetic
results and the conditional ACKR1 replay. OBS-R56-001 remains open for
count differences between historical simulation and direct replay, even
where the reported alleles agreed. Reproduction requires the matching
archived FASTQ, per-locus graphs, composite reference and comparison
inputs. Resource availability and redistribution depend on the source.

### Known legacy CLI limitations

- **BUG-004 — `hisatgenotype-toolkit build-genome`.** Static review found
  three incompatible calls: genome/index retrieval omits the required
  `destination`; database discovery omits the required `destination`
  when no locus list is supplied; and variant extraction passes the
  historical positional arguments, so `inter_gap` binds to `ix_dir`
  and shifts the later arguments. This entry point is outside the
  qualified workflows.
- **BUG-005 — `hisatgenotype-toolkit convert-codis`.** The call to
  `download_genome_and_index()` omits the required `destination`.
  Static inspection also finds that the command-line setup reads
  `base_fname` before assigning it. This entry point is outside the
  qualified workflows.

A zero exit status from a historical interface does not by itself establish
functional success. Check diagnostics, the expected output files and the
scientific acceptance criteria for the workflow.

## Version and changes

The distribution is **1.3.3**. The embedded historical reporting version
is **1.3.2**. The [qualified source commit](https://github.com/GKerdivel/hisat-genotype-modernised/tree/f8c547803c46ab6626870dddcef7abbd45b8327b)
and archived wheel have fixed identities. Later documentation edits have
their own commit and leave the release artifact associated with this source.

- Installable Python wheel with explicit console entry points and packaged
  resources.
- Hardened external-command handling and import-safety checks.
- IMGTHLA 3.66.0 HLA construction updates and focused RBG regression evidence.
- Explicit R1/R2 order preserved on the paired FASTQ path (BUG-002).
- Genomic re-estimation correction qualified for C02 (BUG-003).

Upstream release history: 1.3.2 fixed a critical read extraction error;
1.3.1 changed database locations and stability and was marked broken;
1.3.0 introduced Python 3 support.

## License and citation

The software license is GPL-3.0-or-later. See [LICENSE](LICENSE). Upstream
credit remains with the Daehwan Kim Lab and the original contributors.
Cite Kim, Paggi, Park, Bennett and Salzberg, *Graph-based genome alignment
and genotyping with HISAT2 and HISAT-genotype*, Nature Biotechnology 37,
907–915 (2019). [DOI](https://doi.org/10.1038/s41587-019-0201-4)
