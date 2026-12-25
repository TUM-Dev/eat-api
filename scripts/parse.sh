#!/bin/bash

set -e

CANTEEN_LIST=$(uv run src/main.py --canteen-ids)
DESTINATION="${OUT_DIR:-dist}"
# Only combine fresh menus. Leave previous files intact when a fetch fails.
OUT_DIR=$(mktemp -d)
export OUT_DIR
trap 'rm -rf -- "$OUT_DIR"' EXIT

# keep translations cache
if [ -f cache/en/translations.json ]; then
    mkdir -p "$OUT_DIR/en"
    cp cache/en/translations.json "$OUT_DIR/en/"
fi

parse(){
    echo "Parsing menus for $1..."
    local extra_args=()
    if [ -d "cache/$1" ]; then
        extra_args+=(--existing-dir "cache/$1")
    fi
    if uv run src/main.py -p "$1" -j "$OUT_DIR/$1" -c "${extra_args[@]}"; then
        echo "Parsing menus for $1 done."
    else
        echo "Skipping unavailable menu for $1" >&2
    fi
}

# single failing canteen should not impact others
for canteen in ${CANTEEN_LIST};
do
    parse "$canteen" &
done
wait # Wait for all processes to finish

# Combine all combined.json files to one all.json file:
uv run scripts/combine.py

# do not translate outdated all_refs.json
uv run src/translate.py "$OUT_DIR" "$OUT_DIR/en" EN-US
# Remove all dishes which are older than one day
# and reorganize them in a more efficient format:
uv run scripts/reformat.py

openmensa_list=()

for CANTEEN in "${openmensa_list[@]}"; do
    echo "Parsing openmensa menus for: " "$CANTEEN"
    if ! uv run src/main.py -p "$CANTEEN" --openmensa "$OUT_DIR/$CANTEEN"; then
        echo "Skipping unavailable OpenMensa feed for $CANTEEN" >&2
    fi
done

ENUM_JSON_PATH="$OUT_DIR/enums"
mkdir -p "$ENUM_JSON_PATH"
echo "Creating Canteen-, Language- and Label-Enum"
uv run ./src/enum_json_creator.py "$ENUM_JSON_PATH"

# Copy canteens.json in the output directory (for backwards compatibility):
echo "Copying canteens..."
cp "$ENUM_JSON_PATH/canteens.json" "$OUT_DIR"
mkdir -p "$DESTINATION"
cp -R "$OUT_DIR/." "$DESTINATION/"
echo "Done"

tree "$DESTINATION"
