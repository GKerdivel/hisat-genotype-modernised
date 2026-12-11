#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 || ( $1 != r51 && $1 != r54 ) ]]; then
    echo "Usage: $0 {r51|r54} ABSENT_OUTPUT_DIRECTORY" >&2
    exit 2
fi
phase=$1
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
reference="$repo/tests/reference/rbg"
base=1e9121ffcdc783afe21f965e1812d6e73083b555
export RBG_PYTHON="${RBG_PYTHON:-$HOME/.venvs/hisat-phase4-tests/bin/python}"
"$RBG_PYTHON" --version
hisat2 --version
(
    cd "$reference"
    sha256sum --quiet -c SHA256SUMS
)
mkdir -- "$2"
out=$(cd "$2" && pwd)
export GIT_OPTIONAL_LOCKS=0
git -C "$repo" archive "$base" hisatgenotype_modules | tar -xf - -C "$out"
modules=hisatgenotype_modules
for snapshot in "$reference"/sources/*.snapshot; do
    name=${snapshot##*/}
    cp "$snapshot" "$out/$modules/${name%.snapshot}"
done

case $phase in
    r51)
        mkdir "$out/pre"
        cp -R "$out/$modules" "$out/pre/"
        patch -s -d "$out/pre" -p1 < "$reference/sources/pre-normalization.patch"
        states=(pre post)
        ;;
    r54)
        patch -s -d "$out" -p1 < "$reference/sources/r54-cleanup.patch"
        states=(post)
        ;;
esac
mkdir "$out/post"
mv "$out/$modules" "$out/post/"
(
    cd "$out"
    sha256sum post/"$modules"/hisatgenotype_{hla_msa,typing_process,validation_check}.py > modules.sha256
    if [[ $phase == r51 ]]; then
        sha256sum pre/"$modules"/hisatgenotype_typing_process.py >> modules.sha256
    fi
    sha256sum --quiet -c "$reference/evidence/$phase/modules.sha256"
)

for sign in plus minus; do
    dir="$out/$sign"
    mkdir -p "$dir/ref/grch38"
    cp "$reference/inputs/$sign.fa" "$dir/ref/genome.fa"
    samtools faidx "$dir/ref/genome.fa"
    hisat2-build "$dir/ref/genome.fa" "$dir/ref/grch38/genome" > "$dir/build-index.log" 2>&1
    for case_name in contiguous gapped; do
        ln -s "$reference/inputs/$case_name" "$dir/$case_name"
    done
    for state in "${states[@]}"; do
        ln -s "$out/$state" "$dir/$state"
    done
    (
        cd "$dir"
        for trial in 1 2; do
            for case_name in contiguous gapped; do
                for state in "${states[@]}"; do
                    bash "$reference/launchers/$sign.sh" "$state" "$case_name" "$trial"
                    run="$trial-$case_name-$state"
                    if [[ $case_name == gapped && $state == pre ]]; then
                        test "$(cat "$run/status")" = 1
                        test -f "$run/rbg.locus" && test ! -s "$run/rbg.locus"
                        grep -Fq 'primary = gene_exon_counts[gene][exon_i]' "$run/stderr.log"
                        key=0
                        if [[ $sign == minus ]]; then key=1; fi
                        test "$(tail -n1 "$run/stderr.log")" = "KeyError: $key"
                    else
                        test "$(cat "$run/status")" = 0
                        (cd "$run"; sha256sum --quiet -c "$reference/evidence/r51/$sign.functional.sha256")
                        cmp "$run/stderr.log" "$reference/evidence/$phase/$sign.stderr.log"
                        if [[ $sign == minus ]]; then
                            awk '/^trace /' "$run/stdout.log" | cmp - "$reference/evidence/$phase/$sign.trace.log"
                        fi
                    fi
                done
            done
        done
    )
    printf '%s %s PASS\n' "$phase" "$sign"
done
