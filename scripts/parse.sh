#!/bin/bash

set -e

CANTEEN_LIST=$(uv run eat-api --canteen-ids)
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
    if uv run eat-api -p "$1" -j "$OUT_DIR/$1" -c; then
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

uv run python -m eat_api.translate "$OUT_DIR" "$OUT_DIR/en" EN-US

openmensa_list=("fmi-bistro" )

for CANTEEN in "${openmensa_list[@]}"; do
    echo "Parsing openmensa menus for: " "$CANTEEN"
    if ! uv run eat-api -p "$CANTEEN" --openmensa "$OUT_DIR/$CANTEEN"; then
        echo "Skipping unavailable OpenMensa feed for $CANTEEN" >&2
    fi
done

ENUM_JSON_PATH="$OUT_DIR/enums"
mkdir -p "$ENUM_JSON_PATH"
echo "Creating Canteen-, Language- and Label-Enum"
uv run python -m eat_api.enum_json_creator "$ENUM_JSON_PATH"

# Copy canteens.json in the output directory (for backwards compatibility):
echo "Copying canteens..."
cp "$ENUM_JSON_PATH/canteens.json" "$OUT_DIR"
mkdir -p "$DESTINATION"
cp -R "$OUT_DIR/." "$DESTINATION/"
echo "Done"

tree "$DESTINATION"
