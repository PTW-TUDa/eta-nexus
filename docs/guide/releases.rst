.. _releases:

Creating a New Release
======================

This guide describes how to release a new version of *eta_nexus* using either the GitLab UI
or the GitLab CLI (``glab``). If you are already familiar with the workflow and just need the
commands, jump directly to :ref:`releases_full_cli`.

Prerequisites
-------------

- ``PYPI_UPLOAD_TOKEN`` is configured in the GitLab project under
  *Settings → CI/CD → Variables*.
- Optional: an authenticated ``glab`` CLI installation if you prefer running the GitLab steps
  from the terminal.

.. note::
    The CLI examples below use Bash syntax. On Windows, run them in **Git Bash** (included
    with Git for Windows) so the commands work without modification.

1. Prepare on ``development``
-----------------------------

First, make sure your local ``development`` branch is up to date:

.. code-block:: bash

    git switch development
    git pull

Next, bump the package version in ``pyproject.toml`` using Poetry (``patch``, ``minor``, or
``major``) or edit ``pyproject.toml`` manually:

.. code-block:: bash

    # Example: 0.2.1 -> 0.3.0
    poetry version minor

Generate the changelog draft and add a new ``# Release X.Y.Z (YYYY-MM-DD)`` section at the top
of ``CHANGELOG.md`` (grouping entries into *Breaking Changes*, *New Features*, *Bug Fixes*, and
*Internal Changes* as appropriate). You can compile the entries manually from the merged MRs
since the last release,

OR using the GitLab CLI:

.. code-block:: bash

    LAST_TAG=$(git describe --tags --abbrev=0 --match 'v[0-9]*' origin/main)
    glab changelog generate \
      --version X.Y.Z \
      --from "$(git rev-parse "${LAST_TAG}^{commit}")" \
      --to origin/development > ./release-notes.md

.. note::
    ``glab changelog generate`` reads commits already pushed to ``origin/development`` and
    accepts ``--version`` directly, so it works before pushing the version bump.

Review and adjust the generated changelog (reclassify entries if needed, polish descriptions,
and optionally add a short release summary), prepend the finalized section to ``CHANGELOG.md``,
and keep ``./release-notes.md`` (temporary, untracked) to reuse in the release MR and GitLab
Release.

Finally, commit and push ``pyproject.toml`` and ``CHANGELOG.md`` together to ``development``:

.. code-block:: bash

    git add pyproject.toml CHANGELOG.md
    git commit -m "Prepare release vX.Y.Z"
    git push

2. Merge ``development`` into ``main``
--------------------------------------

In the GitLab UI:

- Create a Merge Request from ``development`` into ``main``.
- Set the title to ``Release vX.Y.Z`` and paste the new changelog section into the description.
- **Important:** Make sure **Squash commits** is **OFF** and **Delete source branch** is **OFF**.
- Set the merge commit message to ``Release vX.Y.Z`` (without a ``Changelog:`` trailer, so the
  release merge commit does not show up in the next changelog).
- Wait for CI/approvals and merge the MR.

OR using the GitLab CLI:

.. code-block:: bash

    glab mr create \
      --source-branch development \
      --target-branch main \
      --title "Release vX.Y.Z" \
      --description-file ./release-notes.md \
      --squash-before-merge=false \
      --remove-source-branch=false \
      --yes

    # Merge once checks/approvals pass (or queue auto-merge while CI runs)
    glab mr merge development \
      --auto-merge \
      --squash=false \
      --remove-source-branch=false \
      --message "Release vX.Y.Z" \
      --yes

3. Tag the Release on ``main``
------------------------------

Wait until the ``development`` → ``main`` MR has been merged.

In the GitLab UI:

- Create a new tag on ``main`` via ``+`` → *New tag*:
  - **Tag name:** ``vX.Y.Z``
  - **Message:** ``Release version X.Y.Z`` *(important: omitting the message creates a
    lightweight tag without author information)*

OR using the Git CLI:

.. code-block:: bash

    git switch main
    git pull  # Important: fetch the new merge commit on main
    git tag -a vX.Y.Z -m "Release version X.Y.Z"
    git push origin vX.Y.Z

Pushing ``vX.Y.Z`` automatically triggers the GitLab CI release pipeline, which builds and
publishes the package to the GitLab Package Registry and PyPI. You can optionally follow the
pipeline in the terminal with ``glab ci view``.

4. Create GitLab Release Notes
------------------------------

In the GitLab UI:

- Open *Deploy → Releases* and create a new release.
- Select the tag ``vX.Y.Z``, set the title to ``Release vX.Y.Z``, and paste the changelog
  section into the release notes.

OR using the GitLab CLI:

.. code-block:: bash

    glab release create vX.Y.Z \
      --name "Release vX.Y.Z" \
      --notes-file ./release-notes.md
    rm ./release-notes.md

.. _releases_full_cli:

Full CLI Command Sequence
-------------------------

If you run the entire release from the terminal using ``git``, ``poetry``, and ``glab``, follow
these blocks in order.

.. note::
    These snippets use Bash syntax. On Windows, run them in **Git Bash** (included with Git
    for Windows).

**1. Prepare version and generate changelog draft:**

.. code-block:: bash

    git switch development
    git pull

    # Bump version (choose patch, minor, or major)
    poetry version minor
    VERSION=$(poetry version -s)

    # Generate changelog draft from commits since the last tag on main
    LAST_TAG=$(git describe --tags --abbrev=0 --match 'v[0-9]*' origin/main)
    glab changelog generate \
      --version "$VERSION" \
      --from "$(git rev-parse "${LAST_TAG}^{commit}")" \
      --to origin/development > ./release-notes.md

.. important::
    Before continuing, review and adjust ``./release-notes.md`` (check categories, refine
    descriptions, add an optional summary) and prepend the finalized
    ``# Release <VERSION> (YYYY-MM-DD)`` section to ``CHANGELOG.md``.

**2. Commit and open / merge the release MR:**

.. code-block:: bash

    # Commit and push version bump + CHANGELOG.md to development
    # (triggers the development branch pipeline)
    git add pyproject.toml CHANGELOG.md
    git commit -m "Prepare release v$VERSION"
    git push

    # Open release MR from development to main (squash OFF, keep development)
    glab mr create \
      --source-branch development \
      --target-branch main \
      --title "Release v$VERSION" \
      --description-file ./release-notes.md \
      --squash-before-merge=false \
      --remove-source-branch=false \
      --yes

    # Queue auto-merge for the open MR from development
    glab mr merge development \
      --auto-merge \
      --squash=false \
      --remove-source-branch=false \
      --message "Release v$VERSION" \
      --yes

Wait until CI passes and the merge request is actually merged into ``main`` before continuing
(you can check the status with ``glab mr view development``).

**3. Tag ``main`` and create the GitLab Release:**

.. code-block:: bash

    # Fetch the merge commit on main and push an annotated tag
    # (triggers the tag release pipeline: GitLab Package Registry + PyPI)
    git switch main
    git pull
    git tag -a "v$VERSION" -m "Release version $VERSION"
    git push origin "v$VERSION"

    # Optional: monitor the tag pipeline with 'glab ci view' until publishing succeeds

    # Create the GitLab Release using the same notes file, then remove the temp file
    glab release create "v$VERSION" \
      --name "Release v$VERSION" \
      --notes-file ./release-notes.md
    rm ./release-notes.md
