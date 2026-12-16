#!/bin/sh
# Unit tests of the repository tooling: the backlog importer and the CI scripts.
# Standard library only, no network. Exit status is non-zero when a test fails.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$root/scripts/github"
echo "== scripts/github"
python3 -m unittest discover -s tests
cd "$root/scripts/ci"
echo "== scripts/ci"
python3 -m unittest discover -s tests
