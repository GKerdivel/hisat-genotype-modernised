# Updating an HLA database for HISAT-genotype 1.3.3

This is a research maintenance procedure for a pinned IPD-IMGT/HLA input and a matching GRCh38 reference. It separates functional database extraction, HISAT2 graph building, and end-to-end typing. The [genotyping guide](genotyping-guide.md) covers installation and the qualified C02 command. A new database is a new candidate until its own evidence is reviewed.

Status labels distinguish **Historical, executed**, **Qualified**, **Code inspection** and **Proposed, untested**. Commands below document procedures for a future authorised run. No build was run to prepare this guide.

## 1. Identify the three layers

| Layer | Required inputs | Purpose |
| --- | --- | --- |
| Release inputs | Per-locus GEN FASTA and GEN/NUC MSF, unpacked hla.dat, and version/provenance record. Retain the accompanying per-locus NUC FASTA for source consistency checks. | GEN FASTA is used in genomic placement; GEN MSF provides full genomic alignment rows, including introns. NUC MSF provides coding sequence alignments for partial alleles. DAT supplies per-allele exon annotations and database features used by the extractor. |
| GRCh38 reference | The exact genome.fa, its matching genome.fa.fai, and HISAT2 reference shards for grch38/genome. | Anchors each selected HLA locus to a GRCh38 chromosome, interval and strand. This reference index is separate from the HLA allele graph. |
| HLA functional files and graph | The extractor's hla.* and FASTA outputs and the HISAT2 hla.graph prefix built from three of those outputs. | Supplies a cohesive representation for typing. A graph assembled with one release and variant/allele tables from another is an invalid composite. |

The wheel provides Python code and configuration, not the database, reads or binaries needed to build these layers. Acquisition and redistribution of IPD-IMGT/HLA data are governed by its source terms. Consult the [IPD-IMGT/HLA database](https://www.ebi.ac.uk/ipd/imgt/hla/) and [official flat-file repository](https://github.com/ANHIG/IMGTHLA). Preserve release attribution, the associated terms and the repository's [software license](../LICENSE) when distributing the relevant material.

## 2. Freeze the inputs before starting

1. **Identify the exact upstream release and immutable revision.** The archived compatibility VERSION records IPD-IMGT/HLA 3.66.0 and commit d972ae287948dc2e5468a40ff3b3d27227541189. The retained local Git checkout resolves that commit and shows the tag v3.66.0-alpha on it. The archived VERSION also contains “Ref: Latest”; do not resolve that moving label for reproduction. Compare the files and hashes from the actual pinned input. A release label alone cannot establish identity.
2. **Obtain the authorized files for that revision.** Use the official source or a verified preserved copy. Record release, commit, source location, observed filename/format, hashes and license or access conditions. The 3.66.0 checkout contains hla.dat.zip; the archived compatibility layout provides an unpacked HLA/hla.dat. Check archive members and the DAT header before extracting to a new location. Do not mix FASTA, MSF or DAT from different revisions. No universal acquisition command is supplied here; exact acquisition and staging shell history was not recovered as a complete recipe.
3. **Keep the older qualified database intact.** Make independent working, temporary and output directories. Give each release and locus or reviewed locus set a separate composite. Use read-only mounts or equivalent protection for reference inputs. A symbolic link by itself does not make its target read-only. Plan space for the genome and indexes; reusing verified read-only references can avoid multiple multi-gigabyte copies. Use a fresh prefix for each graph build.
4. **Select the execution environment.** The historical extraction command used the project Python test venv with the source checkout as working directory. Preserve that import provenance and identify the exact extractor snapshot. The final wheel is a typing artifact; its R7 qualification did not requalify database construction from the wheel. The archived A/B/C graph builds used HISAT2 2.2.1. Supply a compatible HISAT2 wrapper, hisat2-build, hisat2-inspect and Samtools. The extractor calls HISAT2 for genomic placement and uses GRCh38 FASTA indexing/access when that path is needed. Bash, coreutils and a SHA-256 tool support staging and verification. The R7 typing versions were Python 3.10.12 and Samtools 1.13, but do not assume every DB3/DB4 historical run recorded the same complete environment.
5. **Validate the source formats.** Inventory loci by per-locus *_gen.fasta names. Check each selected locus's GEN FASTA/MSF allele-name set; when NUC is present, check its FASTA/MSF allele-name set separately. The archived DB3 audit found no such mismatches on the inventory it examined. Use canonical allele identifiers from records, not the full FASTA description as a key. Confirm nonempty readable alignments, unique names within each set, consistent alignment lengths within each MSF, and usable DAT coding coordinates for anchors. A missing NUC is a known skip condition; a corrupt NUC file is an input problem.

### Compatibility layout

Provide the following hierarchy in a **fresh** index/composite directory. Names are case-sensitive. Bracketed extensions describe sets of files rather than literal names.

~~~text
BUILD_DIR/
  hisatgenotype_db/
    VERSION
    HLA/
      hla.dat
      fasta/<LOCUS>_gen.fasta
      fasta/<LOCUS>_nuc.fasta        source consistency, where available
      msf/<LOCUS>_gen.msf
      msf/<LOCUS>_nuc.msf
  genome.fa
  genome.fa.fai
  grch38/genome.[index shards]
~~~

**Historical layout.** The compatibility layer pointed HLA/fasta and HLA/msf at the archived IMGTHLA directories. HLA/hla.dat and VERSION were staged files. Each locus had a fresh index-dir with links to that compatibility root and three shared GRCh38 resources. Stage the same logical structure using independently verified paths; separate genome.fa, genome.fa.fai and grch38 are all checked. Inspect every resolved target, verify size and hash, and keep the original assets protected. A broken or missing GRCh38 entry can cause the helper to attempt a network fetch. A missing compatible database can cause the general typing path to attempt a git clone. For reproducible offline maintenance, stop at preflight instead.

**Proposed, untested staging wrapper.** The following assembles the observed layout from independently verified inputs. Point HLA_DAT at the validated unpacked DAT and DB_VERSION_FILE at the version record for those same bytes. This does not acquire or decompress upstream data. If staging DAT from the official ZIP, inspect its member list and verify the resulting unpacked DAT against the intended release before assigning HLA_DAT.

~~~bash
set -euo pipefail
: "${IMGTHLA_CHECKOUT:?Set the pinned checkout containing fasta and msf}"
: "${HLA_DAT:?Set the verified unpacked hla.dat path}"
: "${DB_VERSION_FILE:?Set the verified compatibility VERSION path}"
: "${GRCH38_ROOT:?Set the directory holding genome.fa, genome.fa.fai and grch38}"
: "${STAGING_PARENT:?Set an existing writable Linux staging parent}"
test -d "$IMGTHLA_CHECKOUT/fasta" && test -d "$IMGTHLA_CHECKOUT/msf"
test -s "$HLA_DAT" && test -s "$DB_VERSION_FILE"
test -s "$GRCH38_ROOT/genome.fa" && test -s "$GRCH38_ROOT/genome.fa.fai"
for i in {1..8}; do test -s "$GRCH38_ROOT/grch38/genome.$i.ht2"; done
STAGING=$(mktemp -d "$STAGING_PARENT/hla-build.XXXXXXXX")
COMPAT="$STAGING/hisatgenotype_db"
BUILD_DIR="$STAGING/index-dir"
mkdir -p "$COMPAT/HLA" "$BUILD_DIR"
ln -s "$(realpath -e "$IMGTHLA_CHECKOUT/fasta")" "$COMPAT/HLA/fasta"
ln -s "$(realpath -e "$IMGTHLA_CHECKOUT/msf")" "$COMPAT/HLA/msf"
cp -- "$HLA_DAT" "$COMPAT/HLA/hla.dat"
cp -- "$DB_VERSION_FILE" "$COMPAT/VERSION"
ln -s "$COMPAT" "$BUILD_DIR/hisatgenotype_db"
for n in genome.fa genome.fa.fai grch38; do
    ln -s "$(realpath -e "$GRCH38_ROOT/$n")" "$BUILD_DIR/$n"
done
printf 'Fresh composite: %s\n' "$BUILD_DIR"
~~~

The shard check reflects the archived GRCh38 .ht2 set only. Record hashes of all resolved target files before extraction. Keep the staging parent and these variables rooted at absolute paths. For a contained workflow, provide an isolated read-only view of the compatibility and GRCh38 targets and allow writes only in the fresh work and output areas.

## 3. Extract the functional database

### Historical command recovered for 3.66.0

The final sweep and A/B/C byte-for-byte regression launchers both call **hisatgenotype_typing_process.extract_vars** directly. This is the recovered entry point, not the general build-genome CLI. The Python invocation and flags below are those in the launchers; only the outer path variables have been renamed. The sweep used disposable per-locus directories and deleted them after collecting logs. For maintenance, preserve selected validated products and manifests rather than executing the historical destructive housekeeping verbatim.

Set SOURCE_ROOT to the checked-out, verified extraction source; BUILD_PYTHON to the corresponding existing Python executable; BUILD_DIR to the new composite laid out above; and LOCUS to an exact per-locus file stem such as C. Use absolute paths. The guards in this wrapper are **proposed preflight**, not part of the recorded extractor call.

~~~bash
set -euo pipefail
: "${SOURCE_ROOT:?Set the verified extractor checkout}"
: "${BUILD_PYTHON:?Set the extractor Python executable}"
: "${BUILD_DIR:?Set the fresh composite directory}"
: "${LOCUS:?Set the per-locus stem, for example C}"
[[ "$LOCUS" =~ ^[A-Z0-9]+$ ]]
[[ -d "$BUILD_DIR/grch38" && -s "$BUILD_DIR/genome.fa" && -s "$BUILD_DIR/genome.fa.fai" ]]
[[ -s "$BUILD_DIR/hisatgenotype_db/VERSION" ]]
for path in "fasta/${LOCUS}_gen.fasta" "msf/${LOCUS}_gen.msf" "msf/${LOCUS}_nuc.msf" hla.dat; do
    test -s "$BUILD_DIR/hisatgenotype_db/HLA/$path"
done
test ! -e "$BUILD_DIR/hla.locus"
cd "$SOURCE_ROOT"
"$BUILD_PYTHON" -c '
import sys
from hisatgenotype_modules import hisatgenotype_typing_process as tp

tp.extract_vars(
    base_fname="hla",
    ix_dir=sys.argv[1],
    locus_list=[sys.argv[2]],
    inter_gap=30,
    intra_gap=50,
    whole_haplotype=True,
    min_var_freq=0.1,
    ext_seq_len=0,
    leftshift=False,
    partial=True,
    verbose=True,
)
' "$BUILD_DIR" "$LOCUS"
~~~

The historical execution redirected stdout and stderr separately and recorded the exit code. The resulting build directory is writable, but its source/reference targets should be protected. Keep both logs even on failure. Confirm that the interpreter import resolves to the intended extraction snapshot; the recorded scripts deliberately ran from the source checkout.

| Setting | Meaning in this procedure |
| --- | --- |
| base_fname="hla", locus_list=[LOCUS] | Select the HLA hybrid path and one explicit locus per output prefix. The empty-list code path discovers loci; it was not the final sweep's build unit. |
| inter_gap=30, intra_gap=50, whole_haplotype=True | Recorded haplotype grouping and mode. Retain the historical values for reproduction. Their effects are on grouping candidate variants and haplotype output, not on selecting the database version. |
| min_var_freq=0.1 | Frequency threshold in the extractor's percentage units for the index subset. It is not a typing abundance threshold. |
| ext_seq_len=0, leftshift=False | No requested flanking extension or left-shift transformation. |
| partial=True | Enable the HLA GEN/NUC hybrid path. Disabling partial alleles is a different build. |
| verbose=True | Retain allele/variant counts and diagnostics used by the historical sweep. |

**Known limitation.** Do not substitute hisatgenotype-toolkit build-genome. BUG-004 covers missing destination arguments on reference retrieval and database discovery and positional misbinding on variant extraction. A help page or zero return code does not establish a successful build. Do not use --force-build-base on a frozen composite as a substitute for this recorded extraction procedure.

### What the hybrid path preserves

**Code inspection.** HISAT2 aligns per-locus GEN FASTA to grch38/genome. The extractor filters candidates and selects a genomic reference allele, placement and strand from admissible alignments. It reads the GEN MSF and builds a genomic backbone; NUC contributes exon-alignment evidence. Shared anchors relate NUC exon positions to the GEN geometry using biological coordinates derived from DAT. The hybrid may introduce insertion columns while preserving the ungapped sequence of existing GEN rows. It does not reconstruct shared GEN alleles from NUC. NUC-only alleles are placed on a genomic template using the mapped exonic content; inferred template content is not direct genomic observation. Exon geometry is anchored to the reference allele, not the union of all observed allele exons. Incomplete NUC rows can be unsuitable for anchoring. Ambiguous mappings or missing consistent anchors require diagnosis, not weaker checks.

For a new release, record the selected reference allele and strand, inspect annotations and alignments, and compare the preserved GEN rows against the actual input GEN rows in the same orientation. Account for intentional alignment columns and any separately authorised extensions. Confirm expected partial membership, consistent variant/link/haplotype IDs and valid coordinates. Keep the existing validation code and settings visible in the provenance record; a status line cannot replace these invariants.

## 4. Check the ten functional products

The final A/B/C regression compared the following ten files. hla.version is additional provenance and may contain run-dependent fields. Use actual format and content checks, even for files that can legitimately be empty in a candidate with no entries for a particular class.

| File | Role | Check |
| --- | --- | --- |
| hla_backbone.fa | Backbone reference sequence(s), named by locus such as C*BACKBONE. | Nonempty expected sequences; reference IDs and lengths agree with the graph and variant tables. |
| hla_sequences.fa | Allele sequences in the generated database. | Unique IDs; expected genomic and included partial entries; verify reference names and sequence content. |
| hla.locus | Locus placement and reference-allele geometry. | Expected locus, chromosome, interval, strand/orientation and exon geometry; check the bounds against matching GRCh38 FASTA/FAI. Treat its coordinates according to the reader, without assuming BED conventions. |
| hla.snp | Complete functional variant rows, including single substitutions and insertions/deletions. | Validate IDs, type, reference/offset and value; do not compare only line counts. |
| hla.index.snp | Frequency-filtered variant subset used as graph-builder input. | Every row maps back to the full variant table by ID and content; retain the threshold. |
| hla.snp.freq | Estimated database frequency per variant ID. | Match variant IDs and check numeric values; these are not sample typing abundances. |
| hla.haplotype | Backbone-coordinate haplotype intervals and associated variant IDs. | Check bounds and variant references for the chosen index input. |
| hla.link | Variant ID to allele memberships. | Every ID resolves and memberships agree with the allele set and representation. |
| hla.allele | Included allele names. | Check uniqueness and count, expected locus and agreement with sequence records. |
| hla.partial | Included partial allele names. | Validate the subset relation and distinguish NUC-only/template-derived entries when interpreting coverage. |

## 5. Build and verify the graph

The A, B and C graph archives record **the same executed HISAT2-build command** from a directory containing inputs/ and a fresh index/ output directory. Their restricted launchers are separate historical infrastructure. The command below omits the wrappers and retains the exact inner arguments and relative paths. Reusing the paths with a different validated locus changes the graph inputs, not the qualified A/B/C command shape. Use safe isolation suitable to the deployment.

Copy exactly hla_backbone.fa, hla.index.snp and hla.haplotype from that one validated locus into inputs/. Verify them before execution and keep the hashes alongside the build logs.

~~~bash
/usr/bin/hisat2-build -p 1 --snp inputs/hla.index.snp \
    --haplotype inputs/hla.haplotype inputs/hla_backbone.fa index/hla.graph
~~~

The graph archives identify these **three build inputs** by SHA-256:

| Locus | hla_backbone.fa | hla.index.snp | hla.haplotype |
| --- | --- | --- | --- |
| A | 53591053107dab7d20c026873a67f301609cd38e3c1ae75305d18e7444ac92eb | 2f7c7e5da01004c6693d34754d4ed8bf14dc17b0675554debb4a0636619d112e | 0cf77d6fd50bd672becb56719eb590b3ea805fb95dddcc0e9d07a6e86fe41ca2 |
| B | 8141b1090022524702f223a89dd5c6315626ced48aff988ff963d9fbb22a77cb | c4f49ce8e44e2a3a91fed6759ff349827604984e5bec77d3cf80d4e92b435ff3 | 05d8db4e3e0de3bf26b7964a7fcbee8f2b0eff3f72c9381416f73bc425a9d271 |
| C | 21263952719d98f3679800b8db997109983aa43059c04d094f0a08ecb44b4941 | c005c56f9c26b1dcf528902afc7ad671d3794da231e3001b79ffd09a261b4752 | 5cf7864d029ce84ad76226738956a68beb127106bdca84aad3ec36ae47853341 |

The archived small graph set for each locus contains hla.graph.1.ht2 through hla.graph.8.ht2 and hla.graph.rf. The complementary .rf file is part of the archived graph; retain it with all eight shards. Do not mix prefixes or rename individual shards. Large-index formats or new binary releases require their own checks. Preserve the HISAT2-build version, argv, exit code, stdout/stderr, sizes and hashes of the outputs.

The C archive records these **executed inspections**:

~~~bash
/usr/bin/hisat2-inspect --summary index/hla.graph
/usr/bin/hisat2-inspect index/hla.graph
/usr/bin/hisat2-inspect --snp index/hla.graph
~~~

Compare the recovered backbone with the input FASTA, verify expected locus/reference names and validate exported variant tuples against the index input. For C, the recovered backbone was C*BACKBONE, 4350 bp. The graph summary reported 723 variants; 571 exported variant records matched input rows, while the input had 767 index-variant rows and 4387 haplotype rows. These numbers represent different views. A successful graph inspection does not prove one-to-one encoding of every supplied variant or haplotype.

### Assemble the typing composite

Keep the ten functional files together with hla.version, all graph shards including .rf, and the same four external resource locations from the layout above. The archived C02 composite has 24 top-level logical entries: ten functional files, hla.version, nine graph files and the four resource locations. Keep the clinical or research setup separate from these archived witness resources. Pass the directory to -z, not the graph prefix. A, B and C share a graph basename, so store each single-locus composite in its own directory. Verify every resolved target and hash after copying or relocating a composite; mount it read-only for a run intended to reuse it. Newly built resources are candidates until qualified.

## 6. Qualify an update

1. **Inventory first.** Freeze eligible loci from the GEN FASTA names and record NUC availability. Validate GEN/NUC FASTA/MSF consistency, DAT format, exon coordinates and source hashes. Preserve the old and new input manifests and record annotation changes.
2. **Run an isolated per-locus sweep only after authorization.** Record the reference version, extractor state, commands, log files, expected outputs and per-locus code. The historical statuses were:
   - **PASS** for successful functional extraction.
   - **SKIP_NO_NUC** when the expected NUC MSF was missing.
   - **SKIP_NO_GRCH38_ALIGNMENT** when the GRCh38 filter retained no allele; in the historical driver this was inferred from zero exit plus the absence of both allele and variant count lines. For a new campaign inspect the placement log and outputs before accepting that inference.
   - **FAIL** for an execution error, missing preconditions or functional invariant failure. Treat any unexpected empty or incomplete output as unresolved until diagnosed, even with code 0.
3. **Use 3.66.0 as a scoped historical benchmark.** The final 41-locus sweep had **35 PASS, 6 SKIP and 0 FAIL**. DRB3, DRB4, DRB5 and P lacked NUC MSF; R and Y retained no GRCh38 alignment. These exclusions are properties of the tested inputs and filter, not permanent declarations about future releases.
4. **Separate biological evolution from regression.** For identical inputs and settings, reproduce the applicable file-level checks. A/B/C historically passed all 30 byte-for-byte comparisons across the ten functional files per locus. For changed IMGTHLA inputs, explain expected additions, deletions, naming, annotation, coordinates and frequency differences. Compare shared alleles and invariants; do not impose identity with the prior release on legitimately changed files. Unexplained loss of GEN rows, incorrect exon placement, broken ID links, unreadable indexes or unexplained placement changes block promotion.
5. **Qualify runtime compatibility.** Build and inspect compatible graphs, then replay A01, A02, B01, B02, C01 and C02 where exact inputs remain applicable. Use the archived FASTQ and matching graph/reference identities and record the real HISAT2 mates and thread count. Historically, homozygotes required ≥95% for the expected two-field group; heterozygotes required 35–65% per expected group and cumulative ≥95% using conservative rounding. Preserve the historical pre-BUG-003 C02 FAIL alongside the corrected result. Meaningfully changed inputs or naming can require an approved revised comparison, not acceptance thresholds tuned after observing output.
6. **Keep scientific and technical evidence separate.** A successful build, a readable index, a clean process return and a correct allele call are different checks. Order-only SAM changes may be expected in a declared comparison scope, as with B02 at four threads; that does not justify ignoring unexplained differences. For unchanged R7 C02 inputs the strict contract compares decoded ordered records, counts, flags, tags, mates, idxstats and BAI-mediated access, plus only the three approved header path substitutions. Software tests and the six synthetic cases do not establish clinical or exhaustive multi-locus validation.

## 7. Promote, stop or roll back

A future X.Y.Z release is a new candidate. First compare its source format and schema with the pinned inputs above. An unexpected archive member name, FASTA/MSF naming convention, DAT exon structure, inconsistent reference alignment, novel unsupported coordinate cases, or unexpected tool behavior warrants a stop and review. Preserve raw inputs and failed-run logs, choose a new output directory for any separately approved attempt, and leave the old qualified composite intact. There is no guarantee that a future IPD-IMGT/HLA version will work with this extractor unchanged.

Before promoting a candidate, record its immutable version and revision, acquisition provenance, source and binary hashes, resolved composite paths, clean extractor identity, dependency versions, command invocations, outputs, dispositions and residual limitations. Switch the deployment to the reviewed new composite through its configured index directory. Rollback is a switch back to the unchanged older composite and matching software/configuration; do not overwrite, synchronize or partly restore a graph under a live prefix. The standard ACKR1 realignment path and the historical simulation/direct count observation OBS-R56-001 are separate scope limitations and are not closed by replacing an HLA database.
