#!/usr/bin/env bash
# Publish compiled pages to the organization site, keeping source on main.
set -euo pipefail
cd "$(dirname "$0")/.."
npm run build --prefix website
python3 scripts/check_site.py
site=$(mktemp -d)
trap 'rm -rf -- "$site"' EXIT
git clone --depth 1 https://github.com/arvadio/arvadio.github.io.git "$site"
if git -C "$site" rev-parse --verify HEAD >/dev/null 2>&1; then
    if [[ ! -f "$site/.arvadio-site" ]]; then
        echo "The target already contains a different site. Review it before publishing." >&2
        exit 1
    fi
    git -C "$site" rm -qr --ignore-unmatch -- .
fi
cp -R website/dist/. "$site/"
touch "$site/.nojekyll" "$site/.arvadio-site"
git -C "$site" add -A
if ! git -C "$site" diff --cached --quiet; then
    git -C "$site" commit -qm "Publish Arvadio guides from $(git rev-parse --short HEAD)"
    git -C "$site" push origin HEAD:main
fi
