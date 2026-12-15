#!/bin/bash
# Second batch: Wikimedia Commons photos for well-known Downtown Toronto condo buildings.
# Saves under new names and never overwrites an existing file.
# Run from anywhere:  bash scripts/fetch-building-photos-2.sh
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
get $B/ten-york.jpg          "Ten_York_2025-04-17.jpg"
get $B/shangri-la.jpg        "Shangri-La_Toronto_August_2017_01.jpg"
get $B/four-seasons.jpg      "New_Four_Seasons_Yorkville.jpg"
get $B/ritz-carlton.jpg      "Ritz-Carlton_Toronto_August_2017_01.jpg"
get $B/l-tower.jpg           "L_Tower_Toronto.jpg"
get $B/l-tower-b.jpg         "L-Tower-2025-04-13.jpg"
get $B/festival-tower.jpg    "Lightbox_2010-09-11_I.JPG"
get $B/massey-tower.jpg      "Massey_Tower_Toronto_2018.jpg"
get $B/massey-tower-b.jpg    "2020-09-10_Massey_Tower_001.jpg"
get $B/st-regis.jpg          "Trump_International_Hotel_and_Tower%2C_Toronto%2C_Ontario_%28Now_St._Regis_Toronto%29_%2829889223732%29.jpg"
get $B/one-bloor-c.jpg       "One_Bloor_East_-_Panorama_-_2018.jpg"
get $B/one-bloor-d.jpg       "OneBloorEastToronto2018.jpg"
get $B/harbour-plaza-c.jpg   "180930_Harbour_Plaza_Residence.jpg"
echo "done"
