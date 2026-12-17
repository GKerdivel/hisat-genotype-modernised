# Genotyping with HISAT-genotype 1.3.3

This guide is for bioinformatics research users on Linux. For graph and database maintenance, see [Updating an HLA database](hla-database-update.md). The [public release](https://github.com/GKerdivel/hisat-genotype-modernised/releases/tag/modernisation-r7-simple-v1.3.3) was qualified from source commit f8c547803c46ab6626870dddcef7abbd45b8327b with Python 3.10.12, HISAT2 2.2.1 and Samtools 1.13. The checks cover selected synthetic HLA witnesses. They establish neither clinical suitability nor exhaustive multi-locus performance.

Examples are labelled **Qualified**, **Historical**, **Code inspection** or **Proposed, untested**. A qualified command shown with portable paths still needs the exact qualified inputs and environment. “Historical” identifies what was run and its actual qualification scope.

## 1. Install and identify the software

Download the wheel and its checksum from the public release. The wheel is 171383 bytes. Verify it from the download directory and install into a new environment. The following is the **qualified installation procedure**, with local directory names substituted.

~~~bash
set -euo pipefail
wheel=hisat_genotype-1.3.3-py3-none-any.whl
printf '%s  %s\n' \
  e39307b611fcf3a987d303a2e8046988417642dc81965ffb5d133f04097b2b89 \
  "$wheel" | sha256sum --strict -c -
test ! -e .venv
python3.10 --version
python3.10 -m venv .venv
.venv/bin/python -m pip --no-cache-dir install --no-index --no-deps --no-compile "./$wheel"
.venv/bin/python -m pip check
.venv/bin/python -m pip show hisat-genotype
command -v hisat2 samtools
hisat2 --version
samtools --version
.venv/bin/hisatgenotype --help
.venv/bin/hisatgenotype-toolkit --help
~~~

Compare versions with those above. A new venv needs Python's venv and ensurepip support. The distribution declares Python ≥3.8 and no mandatory Python dependencies. That declaration is broader than the effective R7 qualification. The distribution is **1.3.3**; the historical packaged reporting version is **1.3.2**. The principal help may begin with “usage: _legacy_cli.py” and its legacy version banner may lack numbers. Use distribution metadata to identify the installed version.

**Code inspection.** HISAT2 and Samtools are installed separately. Make their exact binaries visible on PATH. The HISAT2 wrapper and the extraction workflow use external tools, including gzip for compressed reads. Bowtie2 is a separate aligner option requiring its own binary and index; the qualified workflow uses HISAT2. The CODIS spreadsheet path loads openpyxl only when needed; installing it does not resolve BUG-005. Reference-acquisition branches may invoke utilities such as Git, wget and tar. Pre-stage resources for offline runs. Help output demonstrates that an interface is present, while suitability for a scientific workflow requires its own evidence.

## 2. Organize a run

Use separate directories for the installed venv, immutable inputs and new run outputs. For the qualified pre-extracted path, stage:

- A verified HLA composite index directory containing hla.graph files and matching functional files, GRCh38 FASTA/FAI and index, and the compatible hisatgenotype_db directory. See the [database guide](hla-database-update.md) for the layout.
- A reads directory with both mates from the same sample and the corresponding input hashes. For C02 the files are hla_input_1.fq and hla_input_2.fq. Keep R1 and R2 synchronized and retain original QNAMEs for comparison.
- A new working directory and a separate output directory inside it. The CLI writes some artifacts in the working directory. Reusing it can cause report, BAM or date-named worker-log collisions.

Use absolute paths for the index, reads directory and output directory. With explicit reads, pass basenames to -U, -1 and -2 when using --in-dir: the CLI prepends the directory even if a filename argument already contains a path. Avoid whitespace and shell metacharacters in paths to compressed reads because the historical HISAT2 wrapper opens gzip inputs through a shell pipeline.

## 3. Pick an input route

| Route | Selection and practical limits | Evidence |
| --- | --- | --- |
| Pre-extracted paired FASTQ | Supply --pass-extract, --in-dir, -1 and -2. Provide both mate files once, in true R1/R2 order. The explicit pair bypasses prefix matching; the CLI preserves inputs when extraction is bypassed. | **Qualified** with uncompressed C02 FASTQ and R7 wheel. A/B witness qualification used the source entry point. |
| Single-end FASTQ | -U selects one file and disables pairing. --single-end also selects single-end mode in the relevant discovery path. Mixing --single-end with explicit -1/-2 is ignored with a warning. The pre-extracted single-file branch does not use the fixed explicit paired-end path and still calls the historical filename matcher. A lone file can fail there because the matcher unpacks adjacent pairs. Keep single-end pre-extracted runs outside the qualified path. | **Code inspection**; no R7 single-end witness. |
| Raw FASTQ | Omit --pass-extract to run the extraction route. The default extraction reference basename is genotype_genome. It needs its own consistent index and locus file, separate from a locus-specific HLA graph. A missing default can trigger a download attempt. Inspect the reference contract before choosing -x/--ref-genome, since that selection is also passed to typing. | **Code inspection**; not the R7 C02 route. |
| Compressed FASTQ | HISAT2 2.2.1's wrapper recognizes .gz and .bz2, using the corresponding decompressor. The extraction code produces .fq.gz files. Directory discovery defaults to --suffix fq.gz; use a suffix without a leading dot. Explicit file arguments bypass suffix discovery. Prefer the qualified plain FASTQ when reproducing C02. | **Code inspection** of the installed wrapper and application; R7 C02 compression variants were not run. |
| Existing BAM | --bamfile selects a BAM route, but the branches are not interchangeable. Without --pass-extract, the CLI attempts extraction against a compatible genome and locus definition. In the archived D6a C02 BAM replay, --bamfile was combined with --pass-extract and the same explicit FASTQ pair. The supplied BAM was already appropriate for typing against the HLA graph and kept with its BAI. | **Historical qualified D6a replay** for the exact archived BAM workflow, including its replay harness. A generic BAM-only command is not qualified. |

A genome-aligned BAM is not a substitute for a locus-graph BAM in pre-aligned typing. Check reference dictionary names, lengths and coordinate conventions before using any BAM. Indexing or alignment may create files next to a BAM. Before exploring an unqualified BAM route, stage the BAM and BAI in an independent run location and consult the verified replay evidence rather than trying against an original reference.

For HISAT2 raw extraction, the inspected check_base contract expects the
genotype-genome prefix with .fa, .locus, .snp, .haplotype, .link, .coord,
.clnsig and all eight .ht2 shards. This is separate from the hla.graph
files used for locus typing. Provide a matched, authorised set first;
this guide does not qualify rebuilding or downloading it.

### Sample discovery

**Code inspection.** In raw-read directory discovery, files with the chosen suffix are sorted; the historical matcher consumes adjacent pairs and looks for the first differing character. Extra samples, missing mates, uneven counts and confusing prefixes can cause mispairing, prompts or errors. The CLI also scans for BAMs on its no-explicit-input path. Keep a discovery directory dedicated to the intended input type. --max-sample bounds the input enumeration; --job-range is a pair of integers such as 0,1. When its second value is greater than one the extractor selects file indices by modulo. These are extraction controls, not options for selecting sample names in the explicit paired route. For reproducible batch typing, build an explicit sample-to-R1/R2 table and give every sample its own output/work directory.

## 4. Run the genotyper

General form: hisatgenotype with reference, locus and an input route. The main help lists primary options; --advanced-help exposes additional controls.

| Option | Role and scope |
| --- | --- |
| -z, --index_dir | Composite directory, not the hla.graph prefix. Specify it explicitly instead of relying on the historical default directory. |
| --base, --base-fname | Database family, such as hla. A family list is comma-separated. The existence of a family name is not evidence that its resources or workflow are qualified. |
| --locus-list | Within a family, comma-separated locus names such as C or A,B,C. Separate groups with semicolons for multiple families and quote the whole argument. The requested loci must exist in the composite. |
| --threads, -p | Worker concurrency for the CLI. |
| --threads-aprocess, --pp | Threads passed to an individual process. In the qualified case both values are 1; the actual HISAT2 argv contains -p 1. Check both settings when measuring reproducibility. |
| --in-dir, --out-dir | Input directory and report/output directory. Keep a separate working directory for intermediate files, BAM and logs. |
| --pass-extract, --keep-extract | Bypass extraction for already prepared reads; retain extraction files. The explicit pre-extracted paired branch automatically preserves the inputs. |
| --aligner, --linear-index | Select an aligner and index type. Default on the qualified path is HISAT2 graph. A linear index is a separate resource and changes the alignment contract. |
| --num-editdist, --discordant, --type-primary-exons | Typing controls for edit distance, allowing discordant pairs or singletons, and prioritizing primary exons. Changes can affect the scientific output. |
| --keep-low-abundance-alleles, --output-allele-counts | Retain low-abundance candidates during typing, or print more allele counts. Printed abundance and count summaries reflect different stages of the analysis. |
| --keep-alignment, --verbose-level | Retain alignment output, expose the alignment command and progress at verbosity 1. Preserve stdout, stderr and the per-sample worker log. |
| --assembly | Enable a different workflow. Leave it unset for the qualified C02 command. The default report prefix assembly_graph does not imply assembly was enabled. |
| --force-build-base, --no-partial | Database/variant generation controls. Do not use them to repair a qualified composite in place. --no-partial leaves the qualified hybrid build/typing settings. |

**Code inspection.** The qualified HISAT2 DNA graph path uses --mm, --no-unal, --no-spliced-alignment, -X 1000, --max-altstried 64 and --haplotype. The CLI builds that native command; those flags are not all direct options to hisatgenotype. The sorted BAM pipeline uses Samtools. Options for simulation, read length or fragment length do not turn an arbitrary real sample into a qualified synthetic fixture.

### C02 — HLA-C, qualified R7-SIMPLE FASTQ path

Obtain the archived C02 mates and the exact composite first. Their reference SHA-256 values are:

~~~text
554e413bdf2fa0e6531f7c8415e87f220035c4fe321605294ff5519a1c9de49e  hla_input_1.fq
3d75c3208976be74484b46594301f0c55b5a017190bf8f72321630cdc13f49ea  hla_input_2.fq
~~~

Set INDEX and READS to absolute paths. The following adapts **only paths** from the executed R7 invocation. Start from the directory containing .venv; keep all reference inputs read-only.

~~~bash
set -euo pipefail
: "${INDEX:?Set the absolute path to the verified C02 composite}"
: "${READS:?Set the absolute path to the archived C02 FASTQ directory}"
HISATGENOTYPE="$PWD/.venv/bin/hisatgenotype"
CASE_DIR=$(mktemp -d)
(
    cd "$CASE_DIR"
    "$HISATGENOTYPE" \
        --base hla --locus-list C --threads 1 --threads-aprocess 1 \
        -z "$INDEX" --pass-extract --keep-extract --keep-alignment \
        --verbose-level 1 --in-dir "$READS" \
        -1 hla_input_1.fq -2 hla_input_2.fq \
        --out-dir "$CASE_DIR/output" > stdout.log 2> stderr.log
)
printf 'Case directory: %s\n' "$CASE_DIR"
~~~

Verify the log contains one HISAT2 graph invocation with -p 1 and -1 hla_input_1.fq before -2 hla_input_2.fq, each resolved to the archived file. Verify the nonempty report and BAM/BAI. C02 has 2576 reads and 1288 pairs in the report, and 2577 records in the decoded SAM. The scientific thresholds are 35–65% for each of C*07:01 and C*07:02 and at least 95% cumulative, applying the historical conservative rounding bounds. R7 yielded 47.11% and 52.89%, cumulative lower bound 99.980%. This witness establishes these checks only for the matching specimen and reference, not a threshold for unrelated samples.

### HLA-A and HLA-B

**Historical qualified source runs.** A01/A02 used the HLA-A graph and B01/B02 the HLA-B graph. The D6a launchers invoked the packaged CLI module from the source snapshot, with the same flags as the C02 block, using the corresponding locus, composite and paired FASTQ. A01 gave A*02:01 100.00%, A02 gave A*02:01 49.93% and A*03:01 50.07%, B01 gave B*07:02 100.00%, and B02 gave B*07:02 49.60% and B*08:01 50.40%. C01 gave C*07:01 100.00%. Exact higher-field injected alleles and file hashes are in the witness register.

**Proposed, untested on the R7 wheel.** Use the C02 command with --locus-list A and the A composite and one archived A pair; or --locus-list B and the B composite and one archived B pair. Keep the matching reference set and a fresh run directory each time. The flags reproduce the historical A/B invocations, but these paths were not rerun with the release wheel in R7.

### Witness identities

The archived witness register records the following exact alleles and SHA-256
values. In these witness folders the mates are named hla_input_1.fq and
hla_input_2.fq. For publication/access, ask the resource custodian for the
authorised reference copies. The release wheel does not contain them.

| Case | Injected alleles | R1 SHA-256 | R2 SHA-256 |
| --- | --- | --- | --- |
| A01 | A*02:01:01:01 / A*02:01:01:01 | e1e02187cdf143180a35d7a8cfaede3ae0e9cf00a19cd8e3c0dc1902c6df684f | 3934800f73f4d0bdcc3fdc780a545cc1b41ac77cfbe92c6f50fadd1586953a31 |
| A02 | A*02:01:01:01 / A*03:01:01:01 | 12c0297a12dedaff837e1913cbadb14e35824e3267a70c220392c877f5adcde4 | 662e331de5256df3c3f3e8bb6172f71b5043524e663fe00f3ce535ed5ef52bee |
| B01 | B*07:02:01:01 / B*07:02:01:01 | c8bf644211357fe0ee95ddad83b34eb65d4e3c81a754ecb751c6ace42ca7b64e | 56418e0ca4f70e038f977cf7c99e18c1972ad662df17f11e59dea420145924c8 |
| B02 | B*07:02:01:01 / B*08:01:01:01 | 6e55b33af105899ec10f5b6c933e4eb1bda45950b6462e252fe1061c261aada7 | 7bbdf4b0d93fcb5e00b7a1351c32aebc115d9c7495ee46a5af0825d6ec784af0 |
| C01 | C*07:01:01:01 / C*07:01:01:01 | 262371965870655bc41f38dcc199ef0324588eb3b7cca485dc5371fe6ef7561f | 7ca291486e16a4d29ac5857dac3f247ff7cec907bf5d3275ef990b9b73c01aba |
| C02 | C*07:01:01:01 / C*07:02:01:01 | 554e413bdf2fa0e6531f7c8415e87f220035c4fe321605294ff5519a1c9de49e | 3d75c3208976be74484b46594301f0c55b5a017190bf8f72321630cdc13f49ea |

### Multi-locus and multiple samples

**Code inspection / proposed, untested.** The syntax --base hla --locus-list A,B,C requests three loci. It requires a jointly constructed composite including all three loci and read input appropriate to all requested loci. A collection of single-locus graphs each named hla.graph cannot be concatenated or substituted for that database. A single-locus C02 FASTQ pair is not an all-HLA input. If running three distinct, locus-ready pairs, use the three independent locus-specific workflows above and keep the reports separate. No claim of multi-locus equivalence follows from those runs.

**Proposed, untested as a batch.** Use a reviewed TSV of sample ID, absolute composite path, locus, absolute reads directory, R1 basename and R2 basename. For each row, invoke the explicit paired command in a fresh writable case directory. Make sample IDs unique; use only A, B or C in this example. The example fails on the first nonzero CLI status; the output checks in the next section remain required on every row.

~~~bash
set -euo pipefail
HISATGENOTYPE="$PWD/.venv/bin/hisatgenotype"
RUN_ROOT=$(mktemp -d)
while IFS=$'\t' read -r sample index locus reads r1 r2; do
    [[ "$sample" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]
    [[ "$locus" =~ ^[ABC]$ && "$index" = /* && "$reads" = /* ]]
    [[ -n "$r1" && -n "$r2" && "$r1" != */* && "$r2" != */* && "$r1" != "$r2" ]]
    test -f "$reads/$r1" && test -f "$reads/$r2" || exit 1
    case_dir="$RUN_ROOT/$sample"
    mkdir "$case_dir"
    (
        cd "$case_dir"
        "$HISATGENOTYPE" --base hla --locus-list "$locus" \
            --threads 1 --threads-aprocess 1 -z "$index" \
            --pass-extract --keep-extract --keep-alignment --verbose-level 1 \
            --in-dir "$reads" -1 "$r1" -2 "$r2" \
            --out-dir "$case_dir/output" > stdout.log 2> stderr.log
    )
    stem=${r1%.*}
    stem=${stem//./_}
    test -s "$case_dir/output/assembly_graph-hla.$stem.report" ||
        { printf '%s: report missing or empty; inspect the worker log\n' "$sample" >&2; exit 1; }
done < samples-no-header.tsv
~~~

The report name check mirrors the code convention of joining pre-extension filename segments with underscores. A nonempty report is a preliminary check. Inspect every report and worker log before accepting the batch.

## 5. Inspect and interpret outputs

- **Report.** In C02 the output is output/assembly_graph-hla.hla_input_1.report. Check input/reference provenance and locus, completed alignment/typing blocks and allele rankings. C02 has ten displayed allele counts and four displayed abundance rows. An empty/truncated report or a missing locus is a failed functional check even if the command returned zero.
- **Counts and abundances.** Counts reflect read compatibility/evidence and do not directly convert to final abundance. Read count, pair count and SAM row count are distinct. Estimated abundances reflect the scored candidate set. Alleles with shared evidence may compete across full-field names. The historical thresholds aggregate the exact first two colon-delimited fields of reported allele names. Interpret the reporting threshold and rounded values before treating an unprinted allele as absent.
- **BAM/BAI.** With --keep-alignment, the qualified run leaves hla_input_1.bam and hla_input_1.bam.bai in the working directory. Basic checks with the same Samtools include quickcheck and idxstats. Qualification additionally decoded the BAM to SAM, checked the dictionary, order, mates, tags, flags and multiplicities, and queried with the explicit BAI using samtools view -X. File-level SHA-256 alone neither establishes nor disproves the scientific contract. For C02 the BAM/BAI bytes differ from D6a, while decoded records and BAI behavior meet the contract. The only approved header changes are the three declared HISAT2 command paths.
- **Worker log and status.** Inspect the date-prefixed *_hisat-genotype.log alongside stdout, stderr and the recorded exit code. The wrapper captures some worker exceptions in the log. Some historical interfaces can return zero with missing outputs or errors. Require all expected files, valid alignment/index structure and the predeclared scientific checks before calling PASS.

## 6. Troubleshooting and known limits

| Symptom | Check or action |
| --- | --- |
| Missing reference or attempted network retrieval | Inspect -z and the four required resource locations. Verify the chosen graph prefix and hashes. For raw extraction check the extraction reference basename separately. Restore the intended links or copies in a new directory; avoid replacing a validated index in place. |
| HISAT2 cannot load index, or empty alignments | Check HISAT2 version, one consistent set of index shards, graph vs linear mode, and matching functional locus tables. Verify actual stderr/worker log and BAM dictionary. |
| Missing tool or unable to decompress | Compare PATH inside the run environment, check HISAT2/Samtools versions and gzip or bzip2 availability as needed. Ensure filenames, suffix settings and actual compression agree. |
| Wrong mate, interactive prompt or samples skipped | Use explicit -1/-2 on the qualified path. Review naming, sample pairing and QNAME convention. A common prefix alone is insufficient. Verify the native HISAT2 argv. |
| Report empty or BAM/BAI missing despite success status | Look in both output and working directories. Inspect the worker log for captured exceptions. Verify output creation/permissions, input reference and locus coverage, and pipeline errors before accepting anything. |
| Comparing between versions gives different counts or SAM bytes | Compare the matched evidence level. OBS-R56-001 remains open for historical simulation versus direct-read count differences. R5.6.6 tested 11 runs across six witnesses; B02 at four threads changed record order within two coordinate groups with canonical records and scientific blocks preserved. Do not assume order or byte stability beyond the tested configurations. |
| Legacy subtool errors | BUG-004 remains open for build-genome (two missing destination arguments and positional misbinding in variant extraction). BUG-005 affects convert-codis (missing destination for reference retrieval). These are not qualified fallback routes. |

C02's historical FAIL remains recorded separately from the corrected BUG-003 PASS. Standard ACKR1 realignment is outside scope; the [RBG reference](rbg-reference.md) records the conditional comparison using a substitution. Refer to the public release for qualification scope and to the resource custodians for access and redistribution terms. Credit the Daehwan Kim Lab and original contributors under the repository [license](../LICENSE). [HISAT2 and HISAT-genotype paper](https://doi.org/10.1038/s41587-019-0201-4)
