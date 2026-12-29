#!/bin/sh
# Publish the packages in dist/ as a GitHub release of Endrx2008/sk_notes (sign-in through the website).
# Build them first: tools/build_deb.sh, tools/build_tarball.sh and android/build.sh.
#
#   sh tools/release_to_github.sh [NOTES.md]
#
# NOTES.md: the text of the release. The points under "**What changed (PC and Android)**" and
# "**What changed (Android)**" are also what the F-Droid client shows as news.
# Then the F-Droid repository of Skorpion OS (https://github.com/Endrx2008/skorpion_os-repo) takes the APK
# of the new release: its folder is expected beside this one, or in SKORPION_FDROID_REPO.
set -eu
OWNER=Endrx2008
REPO=sk_notes
NOTES=${1:-}
[ -z "$NOTES" ] || NOTES=$(realpath -e "$NOTES")
cd "$(cd "$(dirname "$0")/.." && pwd)"
VERSION=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' sk_notes/app/config.py)
FDROID=${SKORPION_FDROID_REPO:-../skorpion_os-repo}
APK="android/dist/sk_notes-${VERSION}.apk"
FILES="$APK dist/sk-notes_${VERSION}_all.deb dist/sk_notes-${VERSION}.tar.gz dist/PKGBUILD dist/sk-notes.install"
for f in $FILES; do [ -f "$f" ] || { echo "missing $f: build the packages first" >&2; exit 1; }; done
# a wrong APK (old version, another key) is better found before the release than after
if [ -x "$FDROID/sincronizza.py" ]; then "$FDROID/sincronizza.py" "v$VERSION" --controlla "$APK"; fi
command -v gh >/dev/null || { echo "install the GitHub CLI first: sudo apt install gh" >&2; exit 1; }

LOGGED_IN_BEFORE=0
gh auth status -h github.com >/dev/null 2>&1 && LOGGED_IN_BEFORE=1
[ "$LOGGED_IN_BEFORE" = 1 ] || gh auth login -h github.com -p https -w
[ "$(gh api user -q .login)" = "$OWNER" ] || { echo "logged in as the wrong account: run 'gh auth logout'" >&2; exit 1; }

if [ -z "$NOTES" ]; then
    NOTES=$(mktemp)
    trap 'rm -f "$NOTES"' EXIT
    cat > "$NOTES" <<EOF
sk_notes for the PC and for Android.

| File | For |
|---|---|
| \`sk_notes-$VERSION.apk\` | Android 8.0 or newer (also from the [F-Droid repository](https://endrx2008.github.io/skorpion_os-repo/)) |
| \`sk-notes_${VERSION}_all.deb\` | Skorpion OS / Debian: \`sudo apt install ./sk-notes_${VERSION}_all.deb\` |
| \`sk_notes-$VERSION.tar.gz\` + \`PKGBUILD\` + \`sk-notes.install\` | Arch: put the three files in one folder, then \`makepkg -si\` |
EOF
fi

# shellcheck disable=SC2086
gh release create "v$VERSION" $FILES --repo "$OWNER/$REPO" --target main \
    --title "sk_notes $VERSION" --notes-file "$NOTES"
echo "done: https://github.com/$OWNER/$REPO/releases/tag/v$VERSION" >&2

# the release is out: a problem here does not undo it, the F-Droid repository can follow later
if [ -x "$FDROID/sincronizza.py" ]; then
    "$FDROID/sincronizza.py" "v$VERSION" || echo "the release is published, the F-Droid repository is not updated: run $FDROID/sincronizza.py" >&2
else
    echo "F-Droid repository not found in $FDROID: run its sincronizza.py to update it" >&2
fi

if [ "$LOGGED_IN_BEFORE" = 0 ]; then
    printf 'Forget this login on the computer now? [Y/n] ' >&2
    read -r a
    case "$a" in n|N) ;; *) gh auth logout -h github.com >/dev/null 2>&1 && echo "logged out" >&2 ;; esac
fi
