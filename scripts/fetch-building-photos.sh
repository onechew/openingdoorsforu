#!/bin/bash
# Downloads Wikimedia Commons photos for the Scarborough card and for condo buildings
# that have no photo yet. Saves under new names and never overwrites an existing file.
# Run from anywhere:  bash scripts/fetch-building-photos.sh
cd "$(dirname "$0")/.." || exit 1
UA="openingdoorsforu.com site build (contact via openingdoorsforu.com)"
mkdir -p assets/buildings
get() {  # get <output path> <Commons file name, URL-encoded>
  if [ -s "$1" ]; then echo "keep  $1"; return; fi
  if curl -fsSL -A "$UA" -o "$1.part" "https://commons.wikimedia.org/wiki/Special:FilePath/$2?width=2400" \
     && file "$1.part" | grep -q "JPEG image"; then
    mv -n "$1.part" "$1"; echo "saved $1"
  else
    rm -f "$1.part"; echo "FAILED $1"
  fi
  sleep 2
}
B=assets/buildings
get assets/cities/scarborough-commons.jpg "Scarborough_Bluffs_-_Laslovarga_%2827%29.jpg"
get assets/cities/scarborough-b-commons.jpg "Bluffers_Park-Scarborough_Bluffs-_Scarborough-Ontario_%282%29.jpg"
get $B/ice-condos.jpg        "ICE_Condominiums_-_Toronto%2C_Canada.jpg"
get $B/aura.jpg              "Aura_at_College_Park%2C_Toronto_-_2017.jpg"
get $B/absolute-world.jpg    "Absolute_World_Towers_in_Mississauga_from_Enfield_Place.jpg"
get $B/absolute-world-b.jpg  "Absolute_World_Towers%2C_Close_Up.JPG"
get $B/m-city.jpg            "ValG_M1M2.jpg"
get $B/transit-city.jpg      "Transit_City_Condo_Tower_1_in_VMC%2C_May_9_2026.jpg"
get $B/hullmark-centre.jpg   "The_Hullmark_Centre_%2825408360408%29.jpg"
get $B/hullmark-centre-b.jpg "Hullmark_Centre.jpg"
get $B/emerald-park.jpg      "Emerald_Park_Condos_in_North_York%2C_November_16_2025.jpg"
get $B/downtown-markham.jpg  "Downtown_Markham_new_condos_2023.jpg"
get $B/one-bloor.jpg         "Bloor_condos_-_20250311.jpg"
get $B/one-bloor-b.jpg       "Yonge_and_Bloor_Toronto_May_2012.jpg"
get $B/maple-leaf-square.jpg "MapleLeafSquare.jpg"
get $B/maple-leaf-square-b.jpg "Maple_Leaf_Square_2021.jpg"
get $B/harbour-plaza.jpg     "Harbour_Plaza_Toronto_2025-10-05.jpg"
get $B/harbour-plaza-b.jpg   "One_York%2C_Toronto%2C_South_view_20170417_1.jpg"
get $B/garrison-point.jpg    "Garrison_Point_Condos_foregrounded_by_Isaac_Brock_Bridge%2C_Toronto%2C_Ontario%2C_2025-08-25.jpg"
get $B/aura-b.jpg            "A_view_from_the_Back_Campus_of_the_University_of_Toronto.jpg"
get $B/m-city-b.jpg          "Jzrmcity12182020A.jpg"
get $B/emerald-park-b.jpg    "Emerald_Park_condos_%282025-02-08%29.jpg"
get $B/transit-city-b.jpg    "Transit_City_Condo_Tower_3_in_VMC%2C_May_9_2026.jpg"
