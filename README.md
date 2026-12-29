# PropCut

Turn raw realtor footage and a plain-language prompt into finished short videos for Instagram, TikTok and YouTube Shorts. No CapCut needed.

## What you get

- **PropCut**, a browser interface: a home page, and a studio with scene-by-scene preview, a prompt box for every scene, and attachments (photos, GIF, SVG, video, audio, articles, links).
- Talking-head engine: dead air, fillers and false starts removed, last take kept, voice cleaned, B-roll suggested.
- Clone the editing style of a reference video from a link (pace, motion, typography; never its content).
- Light and dark mode. A Terms page. A Help form that reaches the owner by email.

## Documentation

- [User guide](docs/USER-GUIDE.md): how to make a video.
- [Technical notes](docs/TECHNICAL.md): layout, pages, server routes, pipeline, data on disk.
- [Help form setup](docs/HELP-FORM.md): saving and emailing Help messages (owner only).
- [Publishing](PUBLISHING.md) and [Changelog](CHANGELOG.md).

## Install (once)

In Claude Code, run these two commands:

    /plugin marketplace add propcut-app/propcut
    /plugin install propcut@propcut-market

The first time Claude starts after installing, the PropCut page opens in your default web browser. After that, type `/propcut` (or just ask for a video) to open it again.

## Get updates

Nothing to do. PropCut checks for a new version in the background, at most once a day, when Claude Code starts. A new version is used the next time you restart Claude Code. The check is logged in `~/.propcut/update.log`. To switch it off, set the environment variable `PROPCUT_NO_UPDATE=1`.

To update right away: run `/plugin marketplace update propcut-market`, then restart Claude Code.

Your brand colors, fonts and sound settings are stored on your own computer in `~/.propcut/profile.json`, outside the plugin, so an update does not erase them. Your videos stay in your `PropCut` project folder.

## What the plugin runs

A small local server (Python 3, `127.0.0.1` only) bundled in `plugins/propcut/skills/realtor-video-maker/scripts/intake_server.py`. To stop it, close the terminal it runs in or end the Python process listening on port 8765.

## Troubleshooting

- `/plugin marketplace add` says it cannot reach the repository: if the repository is private, ask the owner to give your GitHub account access, and make sure `git` can sign in to GitHub on your computer.
- You still see the old version after an update: run `/plugin marketplace update propcut-market`, then restart Claude Code.

## License

Proprietary. All rights reserved. See [LICENSE](LICENSE). Use is limited to people the owner has approved; copying, reselling or sharing it is not allowed.
