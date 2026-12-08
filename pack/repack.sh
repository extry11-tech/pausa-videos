#!/bin/sh
# Re-encrypt after editing pack files (pausa_shots.py, compose.py, ...). Needs PACK_KEY.
set -e; cd "$(dirname "$0")/.."
F=$(tar tzf /dev/stdin < /dev/null 2>/dev/null; openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -in pack/pack.tgz.enc -pass env:PACK_KEY | tar tz | grep -v '/$' | sed 's#/.*##' | sort -u)
tar cz $F | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -out pack/pack.tgz.enc -pass env:PACK_KEY
