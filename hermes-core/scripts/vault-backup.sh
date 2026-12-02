#!/usr/bin/env bash
# Commit and push vault changes. Silent when nothing changed; prints only on failure.
set -eu
cd /srv/hermes/workspace/vault
git add -A
git diff --cached --quiet || git commit -q -m "vault: $(date -u +%Y-%m-%dT%H:%MZ)"
git push -q origin main 2>&1 || echo "vault backup push failed"
