#!/usr/bin/env bash
set -eu
lab=$(pwd)
state=$1
case_name=$2
trial=$3
out="$lab/$trial-$case_name-$state"
mkdir "$out"
ln -s "$lab/$case_name/hisatgenotype_db" "$out/"
for entry in genome.fa genome.fa.fai grch38; do ln -s "$lab/ref/$entry" "$out/"; done
cd "$lab/$state"
set +e
LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 /home/gkerdivel/.venvs/hisat-phase4-tests/bin/python - "$out" >"$out/stdout.log" 2>"$out/stderr.log" <<'PY'
from pathlib import Path
import sys
from hisatgenotype_modules import hisatgenotype_typing_process as tp
assert Path(tp.__file__).resolve().is_relative_to(Path.cwd())
tp.SANITY_CHECK = True
print(f"python={sys.executable} version={sys.version} module={tp.__file__} sanity={tp.SANITY_CHECK}", flush=True)

source_path = Path(tp.__file__).resolve()
source_lines = source_path.read_text().splitlines()
before = next(i for i, line in enumerate(source_lines, 1) if "exon_counts      = {}" in line)
reading = next(i for i, line in enumerate(source_lines, 1) if "primary = gene_exon_counts[gene][exon_i]" in line)
def trace(frame, event, arg):
    if event == "call":
        if frame.f_code is tp.extract_vars.__code__:
            return trace
        return None
    if event == "line" and frame.f_lineno in (before, reading):
        loc = frame.f_locals
        counts = dict(sorted(loc["gene_exon_counts"][loc["gene"]].items()))
        label = "before_reverse" if frame.f_lineno == before else "at_primary"
        print(f"trace {label}: strand={loc['strand']} exon_i={loc.get('exon_i') if label == 'at_primary' else None} counts={counts}", flush=True)
    return trace
sys.settrace(trace)


import os
capture = Path(os.environ["CAPTURE"])
before = (capture / "before.fa").read_text().splitlines()[1]
after = (capture / "after.fa").read_text().splitlines()[1]
assert (len(before), len(after)) == (1627, 2583) and after.startswith(before)
original_spawn = tp.spawn_command
remaps = 0
def remap_with_observed_sequence(args, *positional, **kwargs):
    global remaps
    if args[0] == "hisat2" and "-c" in args:
        assert remaps == 0 and args[-2:] == ["-c", after]
        assert args[1:3] == ["--score-min", "L,-12,-0.0012"]
        args = [*args[:-1], before]
        remaps += 1
        print("SECOND_ALIGNMENT: 2583 -> 1627 bases", flush=True)
    return original_spawn(args, *positional, **kwargs)
tp.spawn_command = remap_with_observed_sequence

tp.extract_vars(base_fname="rbg", ix_dir=sys.argv[1], locus_list=["ACKR1"],
                inter_gap=30, intra_gap=50, whole_haplotype=True, min_var_freq=0.1,
                ext_seq_len=0, leftshift=False, partial=True, verbose=True)
assert remaps == 1
PY
code=$?
printf '%s\n' "$code" > "$out/status"
printf '%s %s\n' "$out" "$code"
cat "$out/stderr.log"
