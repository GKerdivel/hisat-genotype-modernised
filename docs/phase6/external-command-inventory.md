# External command execution inventory

## Scope

This inventory is generated without changing runtime behavior.

## Summary

- Python files scanned: 63
- Shell files scanned: 53
- Python process calls: 161
- Shell command lines: 1286
- Python syntax errors: 8

### Python APIs

- `os.system`: 61
- `subprocess.Popen`: 90
- `subprocess.call`: 8
- `subprocess.check_output`: 2

### Preliminary Python risk levels

- `high`: 71
- `medium`: 90

## High-risk Python calls

| File | Line | API | Command |
|---|---:|---|---|
| `etc/hisatgenotype_hla_cyp.py` | 140 | `os.system` | `"rm hla_input_unsorted.bam"` |
| `etc/hisatgenotype_hla_cyp.py` | 142 | `os.system` | `"mv hla_input_unsorted.bam hla_input.bam"` |
| `etc/hisatgenotype_hla_cyp.py` | 1058 | `os.system` | `"git clone https://github.com/jrob119/IMGTHLA.git"` |
| `etc/hisatgenotype_hla_cyp.py` | 1079 | `os.system` | `"wget ftp://ftp.ccb.jhu.edu/pub/infphilo/hisat2/data/grch38.tar.gz; tar xvzf grch38.tar.gz; rm grch38.tar.gz"` |
| `etc/hisatgenotype_hla_cyp.py` | 1081 | `os.system` | `"%s grch38/genome > genome.fa" % hisat2_inspect` |
| `etc/hisatgenotype_hla_cyp.py` | 1082 | `os.system` | `"samtools faidx genome.fa"` |
| `etc/hisatgenotype_hla_cyp.py` | 1108 | `os.system` | `"rm %s*" % base_fname` |
| `etc/hisatgenotype_hla_cyp.py` | 386 | `os.system` | `"samtools index %s" % alignment_fname` |
| `hisat2/evaluation/build_indexes.py` | 51 | `os.system` | `cmd` |
| `hisat2/evaluation/generate_reads.py` | 77 | `os.system` | `cmd` |
| `hisat2/evaluation/generate_reads.py` | 84 | `os.system` | `shuffle_reads_cmd` |
| `hisat2/evaluation/get_data.py` | 25 | `os.system` | `wget_cmd` |
| `hisat2/evaluation/get_data.py` | 46 | `os.system` | `cmd` |
| `hisat2/evaluation/get_data.py` | 87 | `os.system` | `cmd` |
| `hisat2/evaluation/get_programs.py` | 116 | `os.system` | `cmd` |
| `hisat2/evaluation/get_programs.py` | 123 | `os.system` | `"ln -s ../../../%s %s" % (file, file)` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 640 | `os.system` | `command` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 643 | `os.system` | `command` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 646 | `os.system` | `command` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1418 | `os.system` | `"rm -rf %s" % aligner_dir` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1463 | `os.system` | `sweep_read_cmd` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1549 | `os.system` | `"echo %s %s %f >> runtime" % (str(datetime.now()), aligner, duration)` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1571 | `subprocess.check_output` | `"gzip -cd ../%s \| wc -l" % type_read1_fname` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1573 | `subprocess.check_output` | `"wc -l ../%s" % type_read1_fname` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1497 | `os.system` | `"mv Aligned.out.sam %s" % out_fname` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1552 | `os.system` | `"tar cvzf %s.tar.gz %s &> /dev/null" % (out_fname, out_fname)` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1431 | `os.system` | `"gzip -cd ../1.fq.gz \| head -400 > ../one.fq"` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1432 | `os.system` | `"gzip -cd ../2.fq.gz \| head -400 > ../two.fq"` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1434 | `os.system` | `"head -400 ../1.fq > ../one.fq"` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1435 | `os.system` | `"head -400 ../2.fq > ../two.fq"` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1492 | `os.system` | `"cat metrics.out"` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1514 | `os.system` | `"awk 'BEGIN {OFS=\"\t\"; strChar[0]=\".\"; strChar[1]=\"+\"; strChar[2]=\"-\";} {if($5>0){print $1,$2,$3,strChar[$4]}}' SJ.out.tab > SJ.out.tab.Pass1.sjdb"` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1521 | `os.system` | `star_index_cmd` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1541 | `os.system` | `"mv Aligned.out.sam %s" % out_fname` |
| `hisat2/evaluation/real/calculate_read_cost.py` | 1543 | `os.system` | `"samtools sort -n tophat_out/accepted_hits.bam accepted_hits; samtools view -h accepted_hits.bam > %s" % out_fname` |
| `hisat2/evaluation/real/init.py` | 91 | `os.system` | `"ln -s ../../calculate_read_cost.py ."` |
| `hisat2/evaluation/real/init.py` | 78 | `os.system` | `ln_cmd` |
| `hisat2/evaluation/real/init.py` | 81 | `os.system` | `ln_cmd` |
| `hisat2/evaluation/real/init.py` | 85 | `os.system` | `cmd` |
| `hisat2/evaluation/real/init.py` | 89 | `os.system` | `cmd` |
| `hisat2/evaluation/simulation/init.py` | 330 | `os.system` | `"ln -s ../%s%s/* ." % (read_dir_base, read_dir)` |
| `hisat2/evaluation/simulation/init.py` | 331 | `os.system` | `"ln -s sim_1.fa 1.fa"` |
| `hisat2/evaluation/simulation/init.py` | 332 | `os.system` | `"ln -s sim_2.fa 2.fa"` |
| `hisat2/evaluation/simulation/init.py` | 337 | `os.system` | `"ln -s ../calculate_read_cost.py ."` |
| `hisat2/hisat2_extract_snps_haplotypes_VCF.py` | 587 | `os.system` | `"cp genome.fa %s_backbone.fa" % base_fname` |
| `hisat2/hisat2_extract_snps_haplotypes_VCF.py` | 581 | `os.system` | `"samtools faidx genome.fa %s > %s_backbone.fa" % (chr, base_fname)` |
| `hisat2/hisat2_extract_snps_haplotypes_VCF.py` | 584 | `os.system` | `"samtools faidx genome.fa %s >> %s_backbone.fa" % (chr, base_fname)` |
| `hisatgenotype_modules/_legacy_cli.py` | 148 | `subprocess.call` | `bamindex_cmd` |
| `hisatgenotype_modules/hisatgenotype_typing_common.py` | 1051 | `os.system` | `"rm %s" % (out_fname + ".unsorted")` |
| `hisatgenotype_modules/hisatgenotype_typing_common.py` | 517 | `os.system` | `cmd` |
| `hisatgenotype_modules/hisatgenotype_typing_common.py` | 523 | `os.system` | `"git clone https://github.com/DaehwanKimLab/hisatgenotype_db.git"` |
| `hisatgenotype_modules/hisatgenotype_typing_common.py` | 524 | `os.system` | `"mv hisatgenotype_db %s" % destination` |
| `hisatgenotype_modules/hisatgenotype_typing_common.py` | 506 | `os.system` | `cmd` |
| `hisatgenotype_modules/hisatgenotype_typing_core.py` | 2143 | `os.system` | `"rm %s*" % (alignment_fname)` |
| `hisatgenotype_modules/hisatgenotype_typing_core.py` | 432 | `os.system` | `"samtools index %s" % alignment_fname` |
| `hisatgenotype_modules/toolkit_cli.py` | 167 | `subprocess.call` | `command` |
| `hisatgenotype_tools/hisatgenotype_build_genome.py` | 481 | `subprocess.call` | `index_cmd` |
| `hisatgenotype_tools/hisatgenotype_build_genome.py` | 502 | `subprocess.call` | `build_cmd` |
| `hisatgenotype_tools/hisatgenotype_build_genome.py` | 116 | `os.system` | `"gzip -cd %s.txt.gz "\ "\| awk 'BEGIN{OFS=\"\t\"} "\ "{if($2 ~ /^chr/) {$2 = substr($2, 4)}; "\ "if($2 == \"M\") {$2 = \"MT\"} print}' > %s.txt" \ % (commonvar_fbase, commonvar_fbase)` |
| `hisatgenotype_tools/hisatgenotype_build_genome.py` | 74 | `os.system` | `"wget ftp://ftp.ncbi.nlm.nih.gov/pub/clinvar/"\ "vcf_GRCh38/archive/2017/clinvar_20170404.vcf.gz"` |
| `hisatgenotype_tools/hisatgenotype_build_genome.py` | 113 | `os.system` | `"wget http://hgdownload.cse.ucsc.edu/goldenPath/hg38/"\ "database/%s.txt.gz" % commonvar_fbase` |
| `hisatgenotype_tools/hisatgenotype_call_variants.py` | 223 | `subprocess.call` | `sort_cmd` |
| `hisatgenotype_tools/hisatgenotype_call_variants.py` | 225 | `subprocess.call` | `genome_index_cmd` |
| `hisatgenotype_tools/hisatgenotype_call_variants.py` | 261 | `os.system` | `" ".join(cmd)` |
| `hisatgenotype_tools/hisatgenotype_extract_RBG.py` | 256 | `os.system` | `cmd` |
| `hisatgenotype_tools/hisatgenotype_extract_RBG.py` | 264 | `os.system` | `cmd` |
| `hisatgenotype_tools/hisatgenotype_extract_cyp_data.py` | 83 | `os.system` | `'mkdir cyp_var_files'` |
| `hisatgenotype_tools/hisatgenotype_extract_cyp_data.py` | 694 | `os.system` | `'mkdir cyp_msf'` |
| `hisatgenotype_tools/hisatgenotype_extract_cyp_data.py` | 1040 | `os.system` | `'mkdir gen_fasta'` |
| `hisatgenotype_tools/hisatgenotype_legacy.py` | 100 | `subprocess.call` | `bamsort_cmd` |
| `hisatgenotype_tools/hisatgenotype_legacy.py` | 117 | `subprocess.call` | `bamindex_cmd` |

## High-risk shell lines

| File | Line | Command |
|---|---:|---|
| `hisat2/scripts/make_a_thaliana_tair.sh` | 16 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_b_taurus_UMD3.sh` | 51 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_bdgp6.sh` | 28 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_bdgp6_tran.sh` | 30 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_canFam2.sh` | 26 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_ce10.sh` | 13 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_ce10.sh` | 16 | `wget -O `basename $1` $1` |
| `hisat2/scripts/make_dm6.sh` | 20 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_dm6.sh` | 23 | `wget -O `basename $1` $1` |
| `hisat2/scripts/make_grch37.sh` | 28 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch37_snp.sh` | 32 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch37_snp_tran.sh` | 34 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch37_snp_tran_ercc.sh` | 36 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch37_tran.sh` | 30 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch38.sh` | 28 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch38_rep.sh` | 28 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch38_snp.sh` | 32 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch38_snp_rep.sh` | 32 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch38_snp_tran.sh` | 34 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch38_snp_tran_ercc.sh` | 36 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grch38_tran.sh` | 30 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grcm38.sh` | 23 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grcm38_snp.sh` | 27 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grcm38_snp_tran.sh` | 29 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_grcm38_tran.sh` | 26 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_hg19.sh` | 25 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_hg38.sh` | 25 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_hg38_allsnp.sh` | 29 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_hg38_snp.sh` | 29 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_hg38_snp_tran.sh` | 25 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_mm10.sh` | 25 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_mm9.sh` | 68 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_r64.sh` | 28 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_r64_tran.sh` | 30 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_rn4.sh` | 61 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_rn6.sh` | 28 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_rnor6.sh` | 28 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_rnor6_tran.sh` | 30 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_sc3.sh` | 13 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_wbcel235.sh` | 28 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_wbcel235_tran.sh` | 30 | `curl -o `basename $1` $1` |
| `hisat2/scripts/make_zm3_snp_tran_ercc.sh` | 32 | `curl -o `basename $1` $1` |
| `hisat2/scripts/sim/unit.sh` | 23 | `for i in `ls $d/*.pm` ; do echo $i ; perl $i --test ; done` |

## Interpretation

Risk levels and migration buckets are preliminary heuristics. Each call must be reviewed before refactoring.
