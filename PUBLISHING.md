# Publishing and updating PropCut (owner notes)

Realtors install from a GitHub repository, so every change you push reaches them without sending files.

## First time
1. Create a GitHub repository (private or public). Private means every realtor needs access.
2. In this folder (`propcut-marketplace`):

       git init
       git add .
       git commit -m "PropCut 0.2.0"
       git branch -M main
       git remote add origin https://github.com/propcut-app/propcut.git
       git push -u origin main

3. Give realtors the two install commands from `README.md`, with your `propcut-app/propcut`.

## Every update
1. Change the files in `plugins/propcut/` (skill, scripts, ui).
2. **Raise the version** in three places and keep them equal: `plugins/propcut/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` and `plugins/propcut/skills/realtor-video-maker/VERSION`. Without a new version number, installed copies (plugin and zip) do not update. A test fails when `VERSION` and `plugin.json` differ.
3. Add a line to `CHANGELOG.md`.
4. **Sign the release:** `python tools/release.py` (needs your private key, `~/.propcut-signing/release.key`; never put it on GitHub, and keep a backup copy: without it you cannot ship another update to existing customers). Every copy checks the signature, so an unsigned or hand-edited release is refused. A test fails if you forget this step.
5. Publish:

       git add .
       git commit -m "PropCut 0.2.1: what changed"
       git push

6. Realtors with auto-update get it the next time Claude Code starts. Others run `/plugin marketplace update propcut-market`.

## Test before everyone gets it
Work on a branch (`git checkout -b next`). Install from it yourself with `/plugin marketplace add propcut-app/propcut@next` and check that it works. Merge into `main` only when it is ready.

## People who got a zip
Zip installs (the folder holds `zip-install.flag`) update themselves from `main` of this repository: when the interface starts, at most every 6 hours, `scripts/self_update.py` reads `plugins/propcut/skills/realtor-video-maker/VERSION` and, if it is newer than their local `VERSION`, replaces their program files. So the same push that updates plugin installs also updates zip installs. Notes:
- The repository must stay public (or the downloads need a login the zip does not have).
- Whatever is on `main` reaches them, so test on a branch first. Protect your GitHub account with two-factor sign-in: anyone who can push to `main` can change the code that runs on their computers.
- Launcher files (`.bat`, `.command`) are never replaced by an update; a change to a launcher needs a new zip.
- Zips built before 0.5.2 do not contain the updater and need one new zip.
- To build a zip: copy the skill folder, add an empty-ish `zip-install.flag`, and leave out `smtp.json`.

## Protecting the product from changes
Each customer copy verifies itself against the signed list when the interface starts and restores anything that was changed, deleted or added (it needs an internet connection for that; offline, a changed copy does not start). This stops accidental and casual changes. It cannot stop a developer who rewrites the check itself, because the code runs on their computer: the licence (`LICENSE`) is what forbids modification, and only a hosted or compiled product can enforce it technically.
If you ever lose the private key or suspect it leaked: create a new key pair, put the new public key into `scripts/integrity.py`, sign and publish. Copies that still trust the old key must then get a fresh zip, because they will refuse a release signed with the new key.
