#!/bin/sh
# Re-encrypt the pack after editing its files, optionally adding new ones:  sh pack/repack.sh [new files...]
# Needs PACK_KEY. Only the files already in the pack (plus the ones given) go back in.
set -e; cd "$(dirname "$0")/.."
LIST=$(mktemp)
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -in pack/pack.tgz.enc -pass env:PACK_KEY | tar tz | grep -v '/$' > "$LIST"
for f in "$@"; do grep -qxF "$f" "$LIST" || echo "$f" >> "$LIST"; done
tar cz -T "$LIST" | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -out pack/pack.tgz.enc -pass env:PACK_KEY
echo "repacked $(wc -l < "$LIST") files"; rm -f "$LIST"
