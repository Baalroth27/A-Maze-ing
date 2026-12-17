#!/usr/bin/env bash
# Run a_maze_ing.py against broken configs.
# Every case should print ONE clean "Error: ..." line and exit with status 1.
# Run from the repo root:  bash test_bad_configs.sh

DIR=bad_configs
mkdir -p "$DIR"

# A valid base config; each case below changes exactly one thing.
base() {
    printf '%s\n' \
        "WIDTH=20" "HEIGHT=15" "ENTRY=0,0" "EXIT=19,14" \
        "OUTPUT_FILE=maze.txt" "PERFECT=False" "SEED=42"
}

make_case() {  # make_case <name> <sed expression>
    base | sed "$2" > "$DIR/$1.txt"
}

make_case missing_key      '/^EXIT=/d'
make_case typo_key         's/^WIDTH=/WIDHT=/'
make_case no_equals        's/^WIDTH=20/WIDTH 20/'
make_case empty_key        's/^SEED=42/=42/'
make_case duplicate_key    '$a WIDTH=30'
make_case not_an_int       's/^WIDTH=20/WIDTH=abc/'
make_case float_size       's/^WIDTH=20/WIDTH=2.5/'
make_case zero_size        's/^HEIGHT=15/HEIGHT=0/'
make_case bad_coord_format 's/^ENTRY=0,0/ENTRY=0;0/'
make_case three_coords     's/^ENTRY=0,0/ENTRY=0,0,0/'
make_case exit_outside     's/^EXIT=19,14/EXIT=20,15/'
make_case negative_entry   's/^ENTRY=0,0/ENTRY=-1,0/'
make_case entry_eq_exit    's/^ENTRY=0,0/ENTRY=19,14/'
make_case entry_in_42      's/^ENTRY=0,0/ENTRY=7,5/'
make_case bad_bool         's/^PERFECT=False/PERFECT=maybe/'
make_case empty_output     's/^OUTPUT_FILE=maze.txt/OUTPUT_FILE=/'
make_case bad_output_dir   's|^OUTPUT_FILE=maze.txt|OUTPUT_FILE=no/such/dir/maze.txt|'
make_case bad_seed         's/^SEED=42/SEED=abc/'

run() {  # run <label> <args...>
    echo "=== $1"
    shift
    python3 a_maze_ing.py "$@" < /dev/null
    echo "    (exit status: $?)"
}

for f in "$DIR"/*.txt; do
    run "$(basename "$f" .txt)" "$f"
done
run "nonexistent_file" "$DIR/does_not_exist.txt"
run "no_arguments"
run "two_arguments" "$DIR/missing_key.txt" extra
