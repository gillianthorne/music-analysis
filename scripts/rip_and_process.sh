#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

# activate the virtual environment
source venv/bin/activate

OUTPUTDIR="$PROJECT_ROOT/data/temp_audio" 
PYTHON_SCRIPT="$PROJECT_ROOT/src/metadata/main_pipeline" 
CLASSIFY_SCRIPT="$PROJECT_ROOT/src/audio/classify_audio" 
SECONDS=0

echo "START TIME: $(date)"

# Step 1: snapshot existing FLAC files before ripping
before_snapshot=$(find "$OUTPUTDIR" -type f -name "*.flac" | LC_ALL=C sort)
# Step 2: run abcde unattended (unchanged)
abcde -N

# Step 3: snapshot again after ripping
after_snapshot=$(find "$OUTPUTDIR" -type f -name "*.flac" | LC_ALL=C sort)

# Step 4: diff to find new files
new_files=$(LC_ALL=C comm -13 <(echo "$before_snapshot") <(echo "$after_snapshot"))

num_new_files=$(echo "$new_files" | grep -c . || true)

if [ "$num_new_files" -eq 0 ]; then
    echo "Error: no new track files found after ripping. Aborting." >&2
    exit 1
fi

# Step 5: derive the containing album folder(s) from the new files
new_folders=$(echo "$new_files" | xargs -n1 dirname | LC_ALL=C sort -u)
num_new_folders=$(echo "$new_folders" | grep -c . || true)

if [ "$num_new_folders" -gt 1 ]; then
    echo "Error: new files span more than one album folder. Aborting." >&2
    echo "$new_folders" >&2
    exit 1
fi

new_folder="$new_folders"

# Step 5: handle zero / one / multiple new folders
num_new=$(echo "$new_folders" | grep -c . || true)

if [ "$num_new" -eq 0 ]; then
    echo "Error: no new album folder found after ripping. Aborting." >&2
    exit 1
elif [ "$num_new" -gt 1 ]; then
    echo "Error: more than one new album folder found. Aborting." >&2
    echo "$new_folders" >&2
    exit 1
fi

new_folder="$new_folders"

# Step 6: extract artist and album from the folder path
relative_path="${new_folder#"$OUTPUTDIR"/}"
artist="${relative_path%%/*}"
album="${relative_path#*/}"

echo "FINISHED RIPPING TIME $(date)"

# Step 7: call the python script
python3 -m "src.metadata.main_pipeline" --artist "$artist" --album "$album" --folder "$new_folder"

# step 8: call the classify script
python3 -m "src.audio.classify_audio" --folder "$new_folder"

echo "END TIME: $(date)"
duration=$SECONDS
echo "Total execution time: $(($duration / 60)) minutes and $(($duration % 60)) seconds."
