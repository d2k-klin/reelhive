#!/usr/bin/env bash
# scripts/extract-changelog.sh <version> — print the CHANGELOG.md section for a
# version (without the leading "## [x.y.z]" header line), for use as release notes.
# The release job runs this script immediately before publishing.
set -euo pipefail

VERSION="${1:?usage: extract-changelog.sh <version>}"
VERSION="${VERSION#v}"   # tolerate a leading v (tags are vX.Y.Z)
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CHANGELOG="$ROOT/CHANGELOG.md"

# Tag jobs use a shallow checkout. Verify ancestry on GitHub before emitting
# release notes, including when main has moved forward since the tag was cut.
if [[ "${GITHUB_ACTIONS:-}" == true && "${GITHUB_REF_TYPE:-}" == tag ]]; then
  status=$(gh api "repos/$GITHUB_REPOSITORY/compare/main...$GITHUB_SHA" --jq '.status')
  case "$status" in
    identical|behind) ;;
    *)
      echo "::error::Release commit $GITHUB_SHA must be on main before publishing." >&2
      exit 1
      ;;
  esac
fi

awk -v ver="$VERSION" '
  $0 ~ "^## \\[" ver "\\]" { grab=1; next }
  grab && /^## \[/ { exit }
  grab { print }
' "$CHANGELOG" | sed '/./,$!d'
