#!/usr/bin/env bash
# Fetch third-party inputs that are NOT committed to this repository.
#   regs/source/section_c.pdf  FIA 2027 Technical Regulations (c) FIA
#   data/raw/tracks/*.csv      TUMFTM racetrack-database (LGPL-3.0)
#   data/raw/f1db/*.csv        F1DB results database (CC BY 4.0)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p regs/source data/raw/tracks data/raw/f1db
curl -fsSL -A "Mozilla/5.0" -o regs/source/section_c.pdf \
  "https://www.fia.com/system/files/documents/fia_2027_f1_regulations_-_section_c_technical_-_iss_05_-_2026-12-10.pdf"
echo "743229adff261fc96707f196f7900bc4fcded8327381d6146704261f26f4afb9  regs/source/section_c.pdf" | sha256sum -c -
for t in Melbourne Shanghai Suzuka Catalunya Spielberg Silverstone Budapest Spa Zandvoort Monza MexicoCity SaoPaulo YasMarina Austin Montreal; do
  curl -fsSL -o "data/raw/tracks/$t.csv" "https://raw.githubusercontent.com/TUMFTM/racetrack-database/master/tracks/$t.csv"
done
curl -fsSL -o data/raw/f1db/f1db-csv.zip https://github.com/f1db/f1db/releases/latest/download/f1db-csv.zip
(cd data/raw/f1db && unzip -oq f1db-csv.zip f1db-races.csv f1db-races-qualifying-results.csv && rm f1db-csv.zip)
python tools/regs_extract.py regs/source/section_c.pdf regs/source/section_c_clean.txt
