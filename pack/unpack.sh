#!/bin/sh
# Decrypt the pack into place (files are git-ignored). Needs PACK_KEY in the environment.
set -e; cd "$(dirname "$0")/.."
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -in pack/pack.tgz.enc -pass env:PACK_KEY | tar xz
