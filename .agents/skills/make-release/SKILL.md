---
name: make-release
description: Prepare or execute an eta-nexus release by following docs/guide/releases.rst with git, poetry, and glab. Assembles, extracts, and sanity-checks the changelog from merged MRs, pauses for maintainer approval, and then executes the documented release steps.
---

# ETA Nexus Release

Follow [docs/guide/releases.rst](../../../docs/guide/releases.rst) directly using `git`, `poetry`,
and `glab`. Do not introduce wrapper orchestration scripts, and do not mention this internal skill
in public documentation.

## 1. Prepare and build the changelog draft

1. Inspect the working tree, `origin/development`, the latest release tag on `origin/main`
   (`LAST_TAG`), and `pyproject.toml`. Confirm the target version (`patch`/`minor`/`major` or an
   explicit `X.Y.Z`) with the maintainer if it is not already specified.
2. Generate the GitLab changelog scaffold for `<LAST_TAG>..origin/development` via
   `glab changelog generate` (or use a maintainer-supplied proxy scaffold if one is provided).
3. Run the bundled helper script (resolved relative to this skill directory):

   ```bash
   python3 scripts/extract_mr_changelogs.py <LAST_TAG>..origin/development --version X.Y.Z
   ```

   This script:
   - lists all merged MRs in the commit range (so none are silently missed if trailers were absent),
   - extracts bullet items from each MR's `Changelog` section into `Breaking Changes`,
     `New Features`, `Bug Fixes`, and `Internal Changes` with GitLab MR links and `@author`
     trailers matching [CHANGELOG.md](../../../CHANGELOG.md), and
   - separates MRs whose changelog section was empty or unparsed for follow-up.

4. **Final sanity-check pass:**
   - Check any MRs flagged as empty/unparsed by reading their `Summary` / `Description` and
     folding meaningful user-facing changes into the draft.
   - Review the MR descriptions and overall diff (`git diff --stat <LAST_TAG>..origin/development`)
     and contrast them against the changelog draft to spot meaningful gaps or misrepresented
     changes.
   - Add a brief summary (1–3 sentences) at the top of the release entry highlighting the main
     themes of the release.
   - **Do not be pedantic:** Small or minor details were likely omitted intentionally. Limit
     suggestions to **meaningful or major gaps** or clear inaccuracies that look like genuine
     oversights.
   - If unsure about phrasing or structure, use existing entries in
     [CHANGELOG.md](../../../CHANGELOG.md) as a rough style orientation.
   - Keep any sanity-check suggestions clearly separated from the draft so the maintainer can
     accept or skip each item cleanly.

## 2. Maintainer review pause (mandatory)

Present the target version, the proposed changelog draft (and a clickable link to
`./release-notes.md` if written), and a concise summary of any sanity-check proposals.
Explicitly invite corrections or approval, then **end the turn and wait**.

Do not commit, push, create/merge MRs, tag, or create GitLab Releases during this pause. If the
maintainer requests edits without approving publication, apply the edits and keep waiting.

## 3. Execute release (only after explicit approval)

Follow [docs/guide/releases.rst](../../../docs/guide/releases.rst) step by step:

1. **Prepare `development`:**
   - Ensure `development` is clean and up to date (`git switch development && git pull`).
   - Bump `pyproject.toml` with `poetry version <part>` if not already bumped to `X.Y.Z`.
   - Prepend the approved `# Release X.Y.Z (YYYY-MM-DD)` section to `CHANGELOG.md` and write the
     same release-notes body to `./release-notes.md`.
   - Commit and push `pyproject.toml` and `CHANGELOG.md` (`Prepare release vX.Y.Z`).
2. **Release MR (`development -> main`):**
   - Create the MR with `glab mr create --source-branch development --target-branch main --title "Release vX.Y.Z" --description-file ./release-notes.md --squash-before-merge=false --remove-source-branch=false --yes`.
   - Merge with `glab mr merge development --auto-merge --squash=false --remove-source-branch=false --message "Release vX.Y.Z" --yes`.
   - Keep **squash OFF**, keep `development`, and omit any `Changelog:` trailer from the release
     merge commit message.
   - Wait until the MR is actually merged (`glab mr view development`).
3. **Tag `main`:**
   - `git switch main && git pull`
   - `git tag -a vX.Y.Z -m "Release version X.Y.Z" && git push origin vX.Y.Z`
4. **Track CI and create GitLab Release:**
   - Monitor the tag pipeline for `vX.Y.Z` (`glab ci status` / `glab ci view`).
   - Create the GitLab Release (`glab release create vX.Y.Z --name "Release vX.Y.Z" --notes-file ./release-notes.md`) and remove `./release-notes.md`.
   - Report the MR link, tag + commit SHA, pipeline status/link, and GitLab Release link.

On permission errors, failed checks, or unexpected branch movement, stop, report the exact
blocker, and propose a concrete solution—if you are technically able to resolve it yourself, ask
the maintainer for a go-ahead first. Never force-push, rewrite tags, or bypass approvals.
