import sys
"""
Utilities for combining modern IPD-IMGT/HLA genomic and CDS MSAs.

Modern IMGTHLA *_gen.msf and *_nuc.msf files do not necessarily
use identical alignment columns for exonic sequence.

The functions in this module infer exon-column blocks independently
for the genomic and CDS MSAs using allele-specific exon annotations
from hla.dat, then construct a hybrid alignment:

    GEN introns + NUC exon alignment blocks

This preserves:
  * genomic intronic variation;
  * the modern CDS alignment geometry;
  * exon-length variation between alleles;
  * NUC-only alleles.
"""

from collections import defaultdict
from pathlib import Path
import re


def _normalize_allele(value):
    value = value.rstrip(".,;")

    if value.startswith("HLA-"):
        value = value[4:]

    return value


def _is_nt(char):
    return char not in ".~"


def _ungap(seq):
    return (
        seq
        .replace(".", "")
        .replace("~", "")
    )


def parse_hla_dat_exons(dat_path):
    """
    Return allele-specific exon annotations from hla.dat.

    Result:
        {
            "A*01:01:01:01": [
                {
                    "number": 1,
                    "left": 300,   # 0-based inclusive
                    "right": 372,  # 0-based inclusive
                    "length": 73,
                },
                ...
            ]
        }
    """

    dat_path = Path(dat_path)
    allele_re = re.compile(
        r"^(?:HLA-)?[A-Z0-9]+\*[0-9:]+[A-Z]?$"
    )

    annotations = {}

    record = []


    def process_record(lines):

        allele = None


        for line in lines:

            if not line.startswith("DE"):
                continue

            fields = line.split()

            if len(fields) < 2:
                continue

            candidate = _normalize_allele(
                fields[1]
            )

            if allele_re.fullmatch(
                candidate
            ):

                allele = candidate
                break


        if allele is None:
            return


        exons = []


        for i, line in enumerate(lines):

            if not (
                line.startswith("FT")
                and "exon" in line
            ):
                continue


            fields = line.split()

            if len(fields) < 3:
                continue


            coord = fields[2]


            if (
                "<" in coord
                or ">" in coord
            ):
                continue


            match = re.fullmatch(
                r"(\d+)\.\.(\d+)",
                coord,
            )

            if match is None:
                continue


            left = int(
                match.group(1)
            ) - 1

            right = int(
                match.group(2)
            ) - 1


            number = None


            for j in range(
                i + 1,
                min(
                    i + 6,
                    len(lines),
                ),
            ):

                if not lines[j].startswith(
                    "FT"
                ):
                    break


                match_number = re.search(
                    r'/number="(\d+)"',
                    lines[j],
                )

                if match_number:

                    number = int(
                        match_number.group(1)
                    )

                    break


            if number is None:
                number = len(exons) + 1


            exons.append(
                {
                    "number":
                        number,

                    "left":
                        left,

                    "right":
                        right,

                    "length":
                        right - left + 1,
                }
            )


        exons.sort(
            key=lambda exon:
                exon["number"]
        )


        if exons:

            annotations[
                allele
            ] = exons


    with dat_path.open(
        encoding="utf-8",
        errors="replace",
    ) as handle:

        for line in handle:

            line = line.rstrip(
                "\n"
            )

            record.append(
                line
            )

            if line == "//":

                process_record(
                    record
                )

                record = []


    return annotations


def _nuc_position_labels(exons):
    """
    Exons in NUC/CDS sequence are concatenated.
    """

    labels = []


    for exon in exons:

        labels.extend(
            [exon["number"]]
            * exon["length"]
        )


    return labels


def _gen_position_labels(
    exons,
    biological_length,
):
    """
    Label genomic biological positions that belong to exons.
    """

    labels = [
        None
    ] * biological_length


    for exon in exons:

        left = exon["left"]
        right = exon["right"]


        if (
            left < 0
            or right >= biological_length
        ):

            raise ValueError(
                "Exon coordinates outside genomic "
                "sequence: "
                f"{left}..{right} / "
                f"{biological_length}"
            )


        for pos in range(
            left,
            right + 1,
        ):

            labels[pos] = exon[
                "number"
            ]


    return labels


def infer_exon_column_ranges(
    names,
    seqs,
    exon_annotations,
    mode,
):
    """
    Infer global exon blocks in an aligned MSA.

    mode:
        "gen" -- genomic MSA
        "nuc" -- concatenated CDS MSA

    Returns:
        {
            exon_number: (start_col, end_col)
        }

    Raises if one alignment column maps to two different exon
    numbers across alleles.
    """

    if mode not in {
        "gen",
        "nuc",
    }:

        raise ValueError(
            "mode must be 'gen' or 'nuc'"
        )


    column_labels = defaultdict(
        set
    )


    usable = 0


    for allele, seq_id in \
            names.items():

        exons = exon_annotations.get(
            allele
        )


        if not exons:
            continue


        aligned_seq = seqs[
            seq_id
        ]


        biological_length = sum(
            1
            for char in aligned_seq
            if _is_nt(char)
        )


        if mode == "nuc":

            labels = (
                _nuc_position_labels(
                    exons
                )
            )


            if (
                len(labels)
                != biological_length
            ):

                # Skip NUC rows whose biological length differs from
                # the total annotated exon length.
                continue


        else:

            labels = (
                _gen_position_labels(
                    exons,
                    biological_length,
                )
            )


        biological_pos = 0


        for column, char in \
                enumerate(aligned_seq):

            if not _is_nt(char):
                continue


            label = labels[
                biological_pos
            ]


            if label is not None:

                column_labels[
                    column
                ].add(
                    label
                )


            biological_pos += 1


        usable += 1


    if usable == 0:

        raise ValueError(
            f"No usable {mode.upper()} "
            "alleles with exon annotations"
        )


    mixed = {
        column: labels
        for column, labels
        in column_labels.items()
        if len(labels) > 1
    }


    if mixed:

        examples = list(
            sorted(
                mixed.items()
            )
        )[:10]

        raise ValueError(
            f"{mode.upper()} MSA contains "
            "mixed-exon columns: "
            f"{examples}"
        )


    exon_columns = defaultdict(
        list
    )


    for column, labels in \
            column_labels.items():

        if not labels:
            continue

        exon = next(
            iter(labels)
        )

        exon_columns[
            exon
        ].append(
            column
        )


    ranges = {}


    previous_end = -1


    for exon in sorted(
        exon_columns
    ):

        columns = exon_columns[
            exon
        ]

        start = min(
            columns
        )

        end = max(
            columns
        )


        if start <= previous_end:

            raise ValueError(
                "Overlapping exon blocks: "
                f"exon {exon}, "
                f"{start}..{end}"
            )


        # A block may contain columns that are gaps
        # in every annotated allele, but it must not
        # contain columns assigned to another exon.
        for column in range(
            start,
            end + 1,
        ):

            labels = column_labels.get(
                column,
                set(),
            )

            if (
                labels
                and labels != {exon}
            ):

                raise ValueError(
                    f"Column {column} inside "
                    f"exon {exon} block has "
                    f"labels {labels}"
                )


        ranges[
            exon
        ] = (
            start,
            end,
        )

        previous_end = end


    return ranges


def _extract_block(
    sequence,
    block,
):
    start, end = block

    return sequence[
        start:
        end + 1
    ]


def _block_has_sequence(block):
    return any(
        _is_nt(char)
        for char in block
    )


def build_hybrid_alignment(
    gen_names,
    gen_seqs,
    nuc_names,
    nuc_seqs,
    exon_annotations,
    ref_gene,
    gen_backbone,
    nuc_backbone,
):
    """
    Construct a common GEN+NUC alignment.

    DB-5H projection geometry
    -------------------------

    The genomic MSA is the authoritative geometry.

    Existing GEN alleles are never reconstructed from NUC.
    They are copied unchanged, apart from newly inserted gap
    columns required by NUC-only alleles.

    NUC columns are mapped onto GEN columns using biological
    exon positions observed in alleles shared by both MSAs.

    NUC columns that have no equivalent GEN column are inserted
    into the GEN geometry.

    NUC-only alleles inherit the GEN backbone outside exonic
    positions, matching the historical HISAT-genotype strategy.

    Entire missing exon blocks are imputed from nuc_backbone,
    also matching the historical behavior.

    Returns:
        new_names,
        new_seqs,
        metadata
    """

    gen_set = set(
        gen_names
    )

    nuc_set = set(
        nuc_names
    )

    shared = sorted(
        gen_set
        & nuc_set
    )

    nuc_only = sorted(
        nuc_set
        - gen_set
    )


    if not shared:

        raise ValueError(
            "GEN and NUC MSAs have "
            "no shared alleles"
        )


    gen_lengths = {
        len(sequence)
        for sequence in gen_seqs
    }

    nuc_lengths = {
        len(sequence)
        for sequence in nuc_seqs
    }


    if len(gen_lengths) != 1:

        raise ValueError(
            "GEN MSA contains "
            "different sequence lengths: "
            f"{sorted(gen_lengths)}"
        )


    if len(nuc_lengths) != 1:

        raise ValueError(
            "NUC MSA contains "
            "different sequence lengths: "
            f"{sorted(nuc_lengths)}"
        )


    gen_length = next(
        iter(gen_lengths)
    )

    nuc_length = next(
        iter(nuc_lengths)
    )


    if len(gen_backbone) != gen_length:

        raise ValueError(
            "GEN backbone length "
            f"{len(gen_backbone)} "
            f"!= GEN alignment length "
            f"{gen_length}"
        )


    if len(nuc_backbone) != nuc_length:

        raise ValueError(
            "NUC backbone length "
            f"{len(nuc_backbone)} "
            f"!= NUC alignment length "
            f"{nuc_length}"
        )


    def biological_columns(
        sequence,
    ):

        return [
            column
            for column, char
            in enumerate(sequence)
            if _is_nt(char)
        ]


    # ------------------------------------------------------
    # Build NUC-column -> GEN-column evidence using alleles
    # present in both alignments.
    # ------------------------------------------------------

    mapping_counts = defaultdict(
        lambda: defaultdict(int)
    )

    nuc_column_labels = defaultdict(
        set
    )


    usable_shared = 0


    for allele in shared:

        exons = exon_annotations.get(
            allele
        )


        if not exons:
            continue


        exons = sorted(
            exons,
            key=lambda exon:
                exon["number"],
        )


        gen_sequence = gen_seqs[
            gen_names[
                allele
            ]
        ]

        nuc_sequence = nuc_seqs[
            nuc_names[
                allele
            ]
        ]


        gen_columns = (
            biological_columns(
                gen_sequence
            )
        )

        nuc_columns = (
            biological_columns(
                nuc_sequence
            )
        )


        expected_nuc_length = sum(
            exon["length"]
            for exon in exons
        )


        if (
            expected_nuc_length
            != len(nuc_columns)
        ):

            # Shared alleles with incomplete NUC sequence cannot
            # provide a reliable GEN<->NUC exon mapping anchor.
            # GEN remains authoritative for these alleles, so skip
            # them only for anchor construction.
            continue


        nuc_position = 0


        for exon in exons:

            exon_number = (
                exon["number"]
            )

            left = exon["left"]

            right = exon["right"]

            length = exon["length"]


            if (
                right
                - left
                + 1
                != length
            ):

                raise ValueError(
                    f"{allele}: exon "
                    f"{exon_number} "
                    "annotation length "
                    "is inconsistent"
                )


            if (
                left < 0
                or right
                >= len(gen_columns)
            ):

                raise ValueError(
                    f"{allele}: exon "
                    f"{exon_number} "
                    "GEN biological "
                    "coordinates are outside "
                    "the sequence"
                )


            for offset in range(
                length
            ):

                gen_column = gen_columns[
                    left
                    + offset
                ]

                nuc_column = nuc_columns[
                    nuc_position
                    + offset
                ]


                gen_base = gen_sequence[
                    gen_column
                ].upper()

                nuc_base = nuc_sequence[
                    nuc_column
                ].upper()


                if gen_base != nuc_base:

                    raise ValueError(
                        f"{allele}: GEN/NUC "
                        "biological mismatch "
                        f"in exon {exon_number}, "
                        f"GEN column "
                        f"{gen_column}, "
                        f"NUC column "
                        f"{nuc_column}: "
                        f"{gen_base} != "
                        f"{nuc_base}"
                    )


                mapping_counts[
                    nuc_column
                ][
                    gen_column
                ] += 1


                nuc_column_labels[
                    nuc_column
                ].add(
                    exon_number
                )


            nuc_position += length


        usable_shared += 1


    if usable_shared == 0:

        raise ValueError(
            "No shared GEN/NUC alleles "
            "with usable exon annotations"
        )


    mixed_labels = {
        column: labels
        for column, labels
        in nuc_column_labels.items()
        if len(labels) > 1
    }


    if mixed_labels:

        examples = list(
            sorted(
                mixed_labels.items()
            )
        )[:10]

        print(
            "Warning: NUC columns map to "
            "multiple exon numbers at exon boundaries: "
            f"{examples}",
            file=sys.stderr,
        )


    # ------------------------------------------------------
    # Unique, ambiguous and unmapped NUC columns.
    # ------------------------------------------------------

    unique_map = {}

    ambiguous_map = {}


    for nuc_column, counts in \
            mapping_counts.items():

        if len(counts) == 1:

            unique_map[
                nuc_column
            ] = next(
                iter(counts)
            )

        else:

            ambiguous_map[
                nuc_column
            ] = set(
                counts
            )


    all_nuc_columns = set(
        range(
            nuc_length
        )
    )

    mapped_nuc_columns = set(
        mapping_counts
    )

    unmapped_nuc_columns = sorted(
        all_nuc_columns
        - mapped_nuc_columns
    )


    # Resolve ambiguous columns carrying NUC-only bases by selecting
    # the GEN target with the most votes. A tie for first place is an error.
    ambiguous_active = []


    for nuc_column in sorted(
        ambiguous_map
    ):

        carriers = [
            allele
            for allele in nuc_only
            if _is_nt(
                nuc_seqs[
                    nuc_names[
                        allele
                    ]
                ][
                    nuc_column
                ]
            )
        ]


        if carriers:

            ambiguous_active.append(
                (
                    nuc_column,
                    carriers[:20],
                    len(carriers),
                )
            )


    if ambiguous_active:
        for c, _, _ in ambiguous_active:
            ranked = sorted(
                mapping_counts[c].items(),
                key=lambda x: (-x[1], x[0]),
            )
            if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
                raise ValueError(
                    f"Ambiguous NUC column {c} "
                    f"has no strict majority: {ranked}"
                )
            unique_map[c] = ranked[0][0]
            del ambiguous_map[c]


    # ------------------------------------------------------
    # Group contiguous unmapped NUC columns.
    # ------------------------------------------------------

    def contiguous_ranges(
        values,
    ):

        values = sorted(
            values
        )


        if not values:

            return []


        result = []

        start = values[0]

        previous = values[0]


        for value in values[1:]:

            if value == previous + 1:

                previous = value
                continue


            result.append(
                (
                    start,
                    previous,
                )
            )

            start = value

            previous = value


        result.append(
            (
                start,
                previous,
            )
        )


        return result


    # insertion_before[k] contains NUC columns inserted
    # immediately before GEN column k.
    #
    # k == gen_length means insertion after the final
    # GEN column.

    insertion_before = defaultdict(
        list
    )

    insertion_runs = []


    for start, end in \
            contiguous_ranges(
                unmapped_nuc_columns
            ):

        left_nuc = (
            start
            - 1
        )

        right_nuc = (
            end
            + 1
        )


        if start == 0:

            if right_nuc not in unique_map:

                raise ValueError(
                    "Cannot anchor leading "
                    f"NUC insertion "
                    f"{start}..{end}"
                )


            right_gen = unique_map[
                right_nuc
            ]

            insertion_index = (
                right_gen
            )

            left_gen = None


        elif end == nuc_length - 1:

            if left_nuc not in unique_map:

                raise ValueError(
                    "Cannot anchor trailing "
                    f"NUC insertion "
                    f"{start}..{end}"
                )


            left_gen = unique_map[
                left_nuc
            ]

            right_gen = None

            insertion_index = (
                left_gen
                + 1
            )


        else:

            if (
                left_nuc
                not in unique_map
                or right_nuc
                not in unique_map
            ):

                raise ValueError(
                    "Cannot uniquely anchor "
                    f"NUC insertion "
                    f"{start}..{end}"
                )


            left_gen = unique_map[
                left_nuc
            ]

            right_gen = unique_map[
                right_nuc
            ]


            if (
                right_gen
                != left_gen
                + 1
            ):

                run_columns = list(
                    range(start, end + 1)
                )

                candidate_gen_columns = list(
                    range(left_gen + 1, right_gen)
                )

                compatible = (
                    len(run_columns)
                    == len(candidate_gen_columns)
                )

                if compatible:

                    for allele in shared:

                        gen_sequence = gen_seqs[
                            gen_names[allele]
                        ]

                        nuc_sequence = nuc_seqs[
                            nuc_names[allele]
                        ]

                        gen_local = (
                            gen_sequence[
                                left_gen:right_gen + 1
                            ]
                            .replace(".", "")
                            .replace("~", "")
                        )

                        nuc_local = (
                            nuc_sequence[
                                left_nuc:right_nuc + 1
                            ]
                            .replace(".", "")
                            .replace("~", "")
                        )

                        if gen_local != nuc_local:

                            compatible = False
                            break

                if compatible:

                    for nuc_column, gen_column in zip(
                        run_columns,
                        candidate_gen_columns,
                    ):

                        unique_map[nuc_column] = gen_column

                        mapping_counts[
                            nuc_column
                        ][
                            gen_column
                        ] += 1

                    continue

                raise ValueError(
                    f"NUC insertion "
                    f"{start}..{end} "
                    "does not fall between "
                    "adjacent GEN columns: "
                    f"{left_gen}, "
                    f"{right_gen}"
                )


            insertion_index = (
                right_gen
            )


        run_columns = list(
            range(
                start,
                end + 1,
            )
        )


        insertion_before[
            insertion_index
        ].extend(
            run_columns
        )


        insertion_runs.append(
            (
                start,
                end,
                left_gen,
                right_gen,
            )
        )


    # ------------------------------------------------------
    # Construct hybrid geometry.
    # ------------------------------------------------------

    hybrid_origin = []

    gen_to_hybrid = {}

    inserted_nuc_to_hybrid = {}


    for gen_column in range(
        gen_length + 1
    ):

        for nuc_column in \
                insertion_before.get(
                    gen_column,
                    []
                ):

            inserted_nuc_to_hybrid[
                nuc_column
            ] = len(
                hybrid_origin
            )

            hybrid_origin.append(
                (
                    "NUC_INSERT",
                    nuc_column,
                )
            )


        if gen_column < gen_length:

            gen_to_hybrid[
                gen_column
            ] = len(
                hybrid_origin
            )

            hybrid_origin.append(
                (
                    "GEN",
                    gen_column,
                )
            )


    hybrid_length = len(
        hybrid_origin
    )


    nuc_to_hybrid = dict(
        inserted_nuc_to_hybrid
    )


    for nuc_column, gen_column in \
            unique_map.items():

        nuc_to_hybrid[
            nuc_column
        ] = gen_to_hybrid[
            gen_column
        ]


    # ------------------------------------------------------
    # GEN columns observed as biological exon positions.
    #
    # These are cleared in NUC-only templates before NUC
    # sequence is projected onto them.
    # ------------------------------------------------------

    exonic_gen_columns = set()


    for targets in \
            mapping_counts.values():

        exonic_gen_columns.update(
            targets
        )


    exonic_hybrid_columns = {
        gen_to_hybrid[
            gen_column
        ]
        for gen_column
        in exonic_gen_columns
    }


    exonic_hybrid_columns.update(
        inserted_nuc_to_hybrid.values()
    )


    # ------------------------------------------------------
    # Expand an existing GEN row without changing its
    # biological content.
    # ------------------------------------------------------

    def expand_gen_sequence(
        sequence,
    ):

        parts = []


        for gen_column in range(
            gen_length + 1
        ):

            inserted = (
                insertion_before.get(
                    gen_column,
                    []
                )
            )


            if inserted:

                parts.append(
                    "."
                    * len(inserted)
                )


            if gen_column < gen_length:

                parts.append(
                    sequence[
                        gen_column
                    ]
                )


        return "".join(
            parts
        )


    # ------------------------------------------------------
    # NUC exon ranges are still useful for historical
    # whole-exon imputation.
    #
    # They are NOT used to cut the genomic alignment.
    # ------------------------------------------------------


    nuc_range_gene = None

    candidates = [ref_gene] + [
        allele
        for allele in sorted(shared)
        if allele != ref_gene
    ]

    for allele in candidates:

        if allele not in nuc_names:
            continue

        exons = exon_annotations.get(
            allele
        )

        if not exons:
            continue

        expected_length = sum(
            exon["length"]
            for exon in exons
        )

        biological_length = sum(
            1
            for char in nuc_seqs[
                nuc_names[allele]
            ]
            if _is_nt(char)
        )

        if (
            biological_length
            == expected_length
        ):

            nuc_range_gene = allele
            break


    if nuc_range_gene is None:

        raise ValueError(
            "No complete NUC allele "
            "available to infer exon ranges"
        )


    if nuc_range_gene != ref_gene:

        print(
            f"Warning: {ref_gene} has incomplete "
            "NUC exon coverage; using "
            f"{nuc_range_gene} to infer NUC "
            "exon ranges",
            file=sys.stderr,
        )


    nuc_ranges = (
        infer_exon_column_ranges(
            {
                nuc_range_gene:
                nuc_names[nuc_range_gene]
            },
            nuc_seqs,
            exon_annotations,
            mode="nuc",
        )
    )


    # ------------------------------------------------------
    # Build final rows.
    #
    # Existing GEN alleles are preserved.
    # ------------------------------------------------------

    new_names = {}

    new_seqs = []


    for allele in sorted(
        gen_set
    ):

        sequence = gen_seqs[
            gen_names[
                allele
            ]
        ]


        expanded = (
            expand_gen_sequence(
                sequence
            )
        )


        if len(expanded) != hybrid_length:

            raise ValueError(
                f"{allele}: expanded GEN "
                f"length {len(expanded)} "
                f"!= hybrid length "
                f"{hybrid_length}"
            )


        new_names[
            allele
        ] = len(
            new_seqs
        )

        new_seqs.append(
            expanded
        )


    # ------------------------------------------------------
    # NUC-only alleles.
    # ------------------------------------------------------

    expanded_backbone = (
        expand_gen_sequence(
            gen_backbone
        )
    )


    for allele in nuc_only:

        nuc_sequence = nuc_seqs[
            nuc_names[
                allele
            ]
        ]


        source = list(
            nuc_sequence
        )


        # Historical behavior:
        # if an entire exon has no biological sequence,
        # impute that exon from the NUC backbone.

        for exon in sorted(
            nuc_ranges
        ):

            start, end = nuc_ranges[
                exon
            ]


            has_sequence = any(
                _is_nt(
                    source[column]
                )
                for column in range(
                    start,
                    end + 1,
                )
            )


            if not has_sequence:

                for column in range(
                    start,
                    end + 1,
                ):

                    source[
                        column
                    ] = nuc_backbone[
                        column
                    ]


        hybrid = list(
            expanded_backbone
        )


        # Remove GEN-backbone exon content.
        # Intronic content remains untouched.

        for hybrid_column in \
                exonic_hybrid_columns:

            hybrid[
                hybrid_column
            ] = "."


        occupied = {}


        for nuc_column, char in \
                enumerate(source):

            if not _is_nt(char):
                continue


            if nuc_column not in \
                    nuc_to_hybrid:

                if nuc_column in \
                        ambiguous_map:

                    raise ValueError(
                        f"{allele}: biological "
                        "sequence occurs in "
                        "ambiguous NUC column "
                        f"{nuc_column}"
                    )


                raise ValueError(
                    f"{allele}: biological "
                    "sequence occurs in "
                    "unmapped NUC column "
                    f"{nuc_column}"
                )


            hybrid_column = (
                nuc_to_hybrid[
                    nuc_column
                ]
            )


            if hybrid_column in occupied:

                raise ValueError(
                    f"{allele}: NUC columns "
                    f"{occupied[hybrid_column]} "
                    f"and {nuc_column} "
                    "map to the same hybrid "
                    f"column {hybrid_column}"
                )


            occupied[
                hybrid_column
            ] = nuc_column


            hybrid[
                hybrid_column
            ] = char


        hybrid = "".join(
            hybrid
        )


        if len(hybrid) != hybrid_length:

            raise ValueError(
                f"{allele}: hybrid "
                f"length {len(hybrid)} "
                f"!= expected "
                f"{hybrid_length}"
            )


        new_names[
            allele
        ] = len(
            new_seqs
        )

        new_seqs.append(
            hybrid
        )


    lengths = {
        len(sequence)
        for sequence in new_seqs
    }


    if lengths != {
        hybrid_length
    }:

        raise ValueError(
            "Hybrid alignment contains "
            "different sequence lengths: "
            f"{sorted(lengths)}"
        )


    # ------------------------------------------------------
    # Metadata.
    # ------------------------------------------------------

    gen_ranges = (
        infer_exon_column_ranges(
            {ref_gene: gen_names[ref_gene]},
            gen_seqs,
            exon_annotations,
            mode="gen",
        )
    )


    hybrid_exon_ranges = {}


    for exon, (
        nuc_start,
        nuc_end,
    ) in nuc_ranges.items():

        positions = []


        for nuc_column in range(
            nuc_start,
            nuc_end + 1,
        ):

            if nuc_column in \
                    nuc_to_hybrid:

                positions.append(
                    nuc_to_hybrid[
                        nuc_column
                    ]
                )


            elif nuc_column in \
                    ambiguous_map:

                for gen_column in \
                        ambiguous_map[
                            nuc_column
                        ]:

                    positions.append(
                        gen_to_hybrid[
                            gen_column
                        ]
                    )


        if positions:

            hybrid_exon_ranges[
                exon
            ] = (
                min(positions),
                max(positions),
            )


    metadata = {
        "gen_exon_ranges":
            gen_ranges,

        "nuc_exon_ranges":
            nuc_ranges,

        "hybrid_exon_ranges":
            hybrid_exon_ranges,

        "shared_alleles":
            len(shared),

        "gen_only_alleles":
            len(
                gen_set
                - nuc_set
            ),

        "nuc_only_alleles":
            len(nuc_only),

        "hybrid_length":
            hybrid_length,

        "inserted_columns":
            len(
                inserted_nuc_to_hybrid
            ),

        "unmapped_nuc_columns":
            len(
                unmapped_nuc_columns
            ),

        "ambiguous_nuc_columns":
            len(
                ambiguous_map
            ),

        "usable_shared_anchors":
            usable_shared,

        "insertion_runs":
            insertion_runs,
    }


    return (
        new_names,
        new_seqs,
        metadata,
    )
