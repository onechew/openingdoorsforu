#!/bin/bash
# Third batch: completed-building photos from Wikimedia Commons.
# Saves under new names and never overwrites an existing file.
# Run from anywhere:  bash scripts/fetch-building-photos-3.sh
cd "$(dirname "$0")/.." || exit 1
UA="openingdoorsforu.com site build (contact via openingdoorsforu.com)"
B=assets/buildings
mkdir -p "$B"
get() {  # get <output path> <Commons file name, URL-encoded>
  if [ -s "$1" ]; then echo "keep  $1"; return; fi
  for q in "?width=2400" ""; do
    if curl -fsSL -A "$UA" -o "$1.part" "https://commons.wikimedia.org/wiki/Special:FilePath/$2$q" \
       && file "$1.part" | grep -q "JPEG image"; then
      mv -n "$1.part" "$1"; echo "saved $1"; sleep 2; return
    fi
    rm -f "$1.part"; sleep 2
  done
  echo "FAILED $1"
}
get $B/four-seasons-2025.jpg   "Four_Seasons_Toronto_2025-05-07.jpg"
get $B/st-regis-2025.jpg       "St_Regis_Toronto_2025-05-24.jpg"
get $B/massey-tower-2023.jpg   "Massey_Tower_2023.jpg"
get $B/festival-tower-2022.jpg "Festival_Tower_2022.jpg"
