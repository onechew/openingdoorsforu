#!/bin/bash
# Downloads the Wikimedia Commons photos for the neighbourhood and city cards.
# Saves under new names (<slug>-commons.jpg). Never overwrites an existing file.
# Run from anywhere:  bash scripts/fetch-commons-photos.sh
cd "$(dirname "$0")/.." || exit 1
UA="openingdoorsforu.com site build (contact via openingdoorsforu.com)"
get() {  # get <output path> <Commons file name, URL-encoded>
  if [ -s "$1" ]; then echo "keep  $1"; return; fi
  if curl -fsSL -A "$UA" -o "$1.part" "https://commons.wikimedia.org/wiki/Special:FilePath/$2?width=3840" \
     && file "$1.part" | grep -q "JPEG image"; then
    mv -n "$1.part" "$1"; echo "saved $1"
  else
    echo "FAILED $1"
  fi
  sleep 2
}
N=assets/neighbourhoods; C=assets/cities
get $N/mimico-commons.jpg              "Mimico_Waterfront_Park_rocks.jpg"
get $N/long-branch-commons.jpg         "Marie_Curtis_Park_wide_beach.JPG"
get $N/new-toronto-commons.jpg         "Lakeshore_Blvd_W_at_Tenth_Street%2C_May_16_2026_%2803%29.jpg"
get $N/alderwood-commons.jpg           "Alderwood_TPL.jpg"
get $N/stonegate-queensway-commons.jpg "Humber_River_from_The_Queensway%2C_Toronto_2026.jpg"
get $C/etobicoke-commons.jpg           "Etobicoke_ON_Humber-Bay-Park-East_2024-07-01_%2828%29.jpg"
get $C/toronto-commons.jpg             "Toronto_skyline_from_Humber_Bay_Park%2C_Apr_2013_%288615377130%29.jpg"
get $C/mississauga-commons.jpg         "Mississauga_skyline_from_Pearson.jpg"
get $C/markham-commons.jpg             "Main_Street-Unionville.jpg"
get $C/vaughan-commons.jpg             "Vaughan_Metro_Centre_skyline_2019.jpg"
get $C/richmond-hill-commons.jpg       "Downtown_Richmond_Hill.jpg"
get $C/north-york-commons.jpg          "Yonge_St_in_North_York_2022_%28cropped%29.jpg"
