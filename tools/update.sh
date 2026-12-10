#!/bin/sh
# Rebuild the site after editing src/, check the links, and say what to do next.  Usage (from the repository folder):  sh tools/update.sh
set -e
cd "$(dirname "$0")/.."
python3 tools/build.py
python3 tools/check_links.py
echo
git status --short | head -20
echo
echo "To look at it first:   cd docs && python3 -m http.server 8000    then open http://localhost:8000   (Ctrl-C stops it)"
echo "To publish:            git add -A && git commit -m \"Describe the change\" && git push"
