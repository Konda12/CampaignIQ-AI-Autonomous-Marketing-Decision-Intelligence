#!/usr/bin/env bash
# Fetch the MIT-licensed upstream Orchestrate Kit into a local tools directory.
# The upstream source remains in its own Git checkout with its original history.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${ROOT}/tools/orchestrate-kit"
REPO="https://github.com/NITISH-R-G/hackerrank-orchestrate-skills.git"
REF="${ORCHESTRATE_KIT_REF:-master}"

mkdir -p "${ROOT}/tools"
if [ -d "${DEST}/.git" ]; then
  git -C "${DEST}" fetch origin "${REF}"
  git -C "${DEST}" checkout FETCH_HEAD
else
  git clone --depth 1 --branch "${REF}" "${REPO}" "${DEST}"
fi

printf '\nFetched Orchestrate Kit at: '
git -C "${DEST}" rev-parse --short HEAD
printf '\nInstall its CLI and development checks with:\n'
printf 'python -m pip install -e "%s[dev]"\n' "${DEST}"
