# External command classification

## Scope

This classification is advisory and does not modify runtime behavior.

## Inventory

- Python command calls: 161
- Shell command lines: 1286
- Manual review queue: 782

## Priorities

- `P0`: 57
- `P1`: 725
- `P2`: 394
- `P3`: 271

## Functional families

- `alignment_and_indexing`: 228
- `alignment_processing`: 19
- `archive_or_compression`: 86
- `filesystem_operation`: 103
- `hisatgenotype_runtime`: 7
- `network_or_source_acquisition`: 180
- `shell_pipeline_or_redirection`: 143
- `software_build`: 3
- `text_processing`: 375
- `unknown`: 303

## Scientific validation gates

- `unit`: 921
- `unit+database_fixture+hla_reference`: 266
- `unit+hla_reference`: 6
- `unit+hla_reference+thread_matrix`: 254

## Files with the largest review queue

| File | Records |
|---|---:|
| `hisat2/evaluation/real/calculate_read_cost.py` | 33 |
| `setup.sh` | 24 |
| `hisat2/scripts/make_grch37_snp_tran.sh` | 22 |
| `hisat2/scripts/make_grch37_snp_tran_ercc.sh` | 22 |
| `hisat2/scripts/make_grch38_snp_tran.sh` | 22 |
| `hisat2/scripts/make_grch38_snp_tran_ercc.sh` | 22 |
| `hisat2/scripts/make_grcm38_snp_tran.sh` | 22 |
| `hisat2/scripts/make_zm3_snp_tran_ercc.sh` | 22 |
| `etc/hisatgenotype_hla_cyp.py` | 21 |
| `etc/debug_hisatgenotype.sh` | 20 |
| `hisat2/scripts/make_bdgp6_tran.sh` | 18 |
| `hisat2/scripts/make_grch37_tran.sh` | 18 |
| `hisat2/scripts/make_grch38_snp_rep.sh` | 18 |
| `hisat2/scripts/make_grch38_tran.sh` | 18 |
| `hisat2/scripts/make_grcm38_tran.sh` | 18 |
| `hisat2/scripts/make_r64_tran.sh` | 18 |
| `hisat2/scripts/make_rnor6_tran.sh` | 18 |
| `hisat2/scripts/make_wbcel235_tran.sh` | 18 |
| `hisatgenotype_modules/hisatgenotype_typing_common.py` | 15 |
| `hisat2/scripts/make_grch37_snp.sh` | 14 |

## P0 review queue

| ID | File | Line | Family | Strategy |
|---|---|---:|---|---|
| `shell-0008` | `etc/debug_hisatgenotype.sh` | 7 | `shell_pipeline_or_redirection` | `explicit_subprocess_pipeline` |
| `shell-0010` | `etc/debug_hisatgenotype.sh` | 9 | `shell_pipeline_or_redirection` | `explicit_subprocess_pipeline` |
| `python-0003` | `etc/hisatgenotype_hla_cyp.py` | 111 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0004` | `etc/hisatgenotype_hla_cyp.py` | 119 | `alignment_processing` | `checked_scientific_argv_runner` |
| `python-0005` | `etc/hisatgenotype_hla_cyp.py` | 129 | `alignment_processing` | `checked_scientific_argv_runner` |
| `python-0006` | `etc/hisatgenotype_hla_cyp.py` | 136 | `alignment_processing` | `checked_scientific_argv_runner` |
| `python-0009` | `etc/hisatgenotype_hla_cyp.py` | 386 | `alignment_processing` | `explicit_scientific_pipeline` |
| `python-0010` | `etc/hisatgenotype_hla_cyp.py` | 398 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0012` | `etc/hisatgenotype_hla_cyp.py` | 408 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0013` | `etc/hisatgenotype_hla_cyp.py` | 1058 | `network_or_source_acquisition` | `download_service_or_checked_git` |
| `python-0014` | `etc/hisatgenotype_hla_cyp.py` | 1079 | `network_or_source_acquisition` | `download_service_or_checked_git` |
| `python-0015` | `etc/hisatgenotype_hla_cyp.py` | 1081 | `alignment_and_indexing` | `explicit_scientific_pipeline` |
| `python-0016` | `etc/hisatgenotype_hla_cyp.py` | 1082 | `alignment_processing` | `explicit_scientific_pipeline` |
| `python-0029` | `hisat2/evaluation/get_data.py` | 25 | `network_or_source_acquisition` | `download_service_or_checked_git` |
| `python-0052` | `hisat2/evaluation/real/calculate_read_cost.py` | 1475 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0053` | `hisat2/evaluation/real/calculate_read_cost.py` | 1477 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0056` | `hisat2/evaluation/real/calculate_read_cost.py` | 1503 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0060` | `hisat2/evaluation/real/calculate_read_cost.py` | 1532 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0062` | `hisat2/evaluation/real/calculate_read_cost.py` | 1543 | `alignment_processing` | `explicit_scientific_pipeline` |
| `python-0079` | `hisat2/evaluation/tests/one_snp_test/evaluate_one_snp_reads.py` | 175 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0080` | `hisat2/evaluation/tests/one_snp_test/evaluate_one_snp_reads.py` | 177 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0083` | `hisat2/hisat2_extract_snps_haplotypes_VCF.py` | 581 | `alignment_processing` | `explicit_scientific_pipeline` |
| `python-0084` | `hisat2/hisat2_extract_snps_haplotypes_VCF.py` | 584 | `alignment_processing` | `explicit_scientific_pipeline` |
| `python-0088` | `hisatgenotype_modules/_legacy_cli.py` | 148 | `alignment_processing` | `checked_scientific_argv_runner` |
| `python-0094` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 506 | `unknown` | `inspect_builder_then_checked_runner` |
| `python-0095` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 517 | `unknown` | `inspect_builder_then_checked_runner` |
| `python-0096` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 523 | `network_or_source_acquisition` | `download_service_or_checked_git` |
| `python-0097` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 524 | `filesystem_operation` | `pathlib_or_shutil` |
| `python-0101` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 1028 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0102` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 1034 | `alignment_processing` | `checked_scientific_argv_runner` |
| `python-0103` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 1042 | `alignment_processing` | `checked_scientific_argv_runner` |
| `python-0104` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 1047 | `alignment_processing` | `checked_scientific_argv_runner` |
| `python-0105` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 1051 | `filesystem_operation` | `pathlib_or_shutil` |
| `python-0106` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 1064 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0107` | `hisatgenotype_modules/hisatgenotype_typing_common.py` | 1185 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0109` | `hisatgenotype_modules/hisatgenotype_typing_core.py` | 432 | `alignment_processing` | `explicit_scientific_pipeline` |
| `python-0110` | `hisatgenotype_modules/hisatgenotype_typing_core.py` | 456 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0112` | `hisatgenotype_modules/hisatgenotype_typing_core.py` | 468 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0113` | `hisatgenotype_modules/hisatgenotype_typing_core.py` | 2143 | `filesystem_operation` | `pathlib_or_shutil` |
| `python-0115` | `hisatgenotype_modules/hisatgenotype_typing_process.py` | 367 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0118` | `hisatgenotype_modules/hisatgenotype_typing_process.py` | 949 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0119` | `hisatgenotype_modules/hisatgenotype_typing_process.py` | 1481 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0127` | `hisatgenotype_tools/hisatgenotype_build_genome.py` | 74 | `network_or_source_acquisition` | `download_service_or_checked_git` |
| `python-0129` | `hisatgenotype_tools/hisatgenotype_build_genome.py` | 113 | `network_or_source_acquisition` | `download_service_or_checked_git` |
| `python-0130` | `hisatgenotype_tools/hisatgenotype_build_genome.py` | 116 | `archive_or_compression` | `stdlib_archive_or_checked_argv` |
| `python-0138` | `hisatgenotype_tools/hisatgenotype_call_variants.py` | 261 | `unknown` | `inspect_builder_then_checked_runner` |
| `python-0139` | `hisatgenotype_tools/hisatgenotype_convert_codis.py` | 214 | `alignment_and_indexing` | `checked_scientific_argv_runner` |
| `python-0142` | `hisatgenotype_tools/hisatgenotype_extract_RBG.py` | 256 | `unknown` | `inspect_builder_then_checked_runner` |
| `python-0143` | `hisatgenotype_tools/hisatgenotype_extract_RBG.py` | 264 | `unknown` | `inspect_builder_then_checked_runner` |
| `python-0144` | `hisatgenotype_tools/hisatgenotype_extract_RBG.py` | 786 | `alignment_and_indexing` | `checked_scientific_argv_runner` |

## Interpretation

P0 records should be reviewed before the common command runner is introduced. P1 records should be grouped by executable and scientific impact. P2 and P3 records can be migrated after the command runner contract is stable.
