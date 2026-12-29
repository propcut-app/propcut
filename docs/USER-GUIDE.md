# PropCut user guide

PropCut turns your raw footage and a plain-language prompt into finished short-form videos for short-form platforms. The interface is called **PropCut**. You never open a timeline editor.

Footage in. Reel out.

## 1. Open it

In Claude Code, type `/propcut` or ask for a video. The first time after installing, the page opens by itself in your browser (address `http://127.0.0.1:<port>`, shown in Claude).

- `/` is the **home page**: write what you want, add media, or pick a quick-start card. Whatever you type is carried into the studio.
- `/studio` is the **studio**, where the video is made.
- `/terms` is the terms of use.
- `/v2` is the previous single-column layout, kept in case you prefer it.

The sun/moon button switches between light and dark mode. Your choice is remembered.

## 2. Make a video (the studio)

The studio has three areas: a rail on the left, a stage in the middle, and an inspector on the right. Nothing scrolls the whole page.

**Brief tab (four steps)**

1. **Footage.** Drop your video (up to 90 seconds of raw footage is used).
2. **Prompt.** Describe the video in your own words. Examples: "A 45 second reel on why first-time buyers should get pre-approved" or "Just listed: a 30 second tour".
3. **Reference links** (optional). Paste a link to a video whose editing you love. PropCut clones the style: pace, motion, typography and layout. It never copies that video's footage, words or music.
4. **Brand and editing** (optional). Colors, fonts, sound, camera intensity, captions.

Press **Create my video**. A thin progress line shows the current step while Claude works: it cuts dead air and mistakes, finds B-roll, builds the scenes, mixes sound and renders a draft.

**Scenes tab**

Every scene appears as a tile. Pick one and you get:

- a phone preview with real frames and live play with sound;
- a **prompt box for that scene** ("make this headline shorter", "use the kitchen photo here");
- **Cuts and B-roll** switches, so you can turn individual cuts on or off;
- **Change the whole video** for notes that apply everywhere.

You can attach photos, PNG, GIF, SVG, video, MP3/WAV, articles and links to any prompt.

**Render**

The final MP4 is only rendered when you press **Render final video**. Until then you work with the fast draft, so changes are quick.

## 3. Get help

On the home page, the **Need help?** section sends a message straight to the owner. See [HELP-FORM.md](HELP-FORM.md) for how the owner sets this up.

## 4. Where your files are

- Videos and projects: your `PropCut` folder, one folder per project.
- Brand settings: `~/.propcut/profile.json`. Updates never erase it.
- Help messages: `~/PropCut-Video/help/help_messages.jsonl`.

## 5. Tips

- Footage with a person talking to the camera gives the best result: PropCut removes pauses, fillers and false starts and keeps the last take.
- If a scene is wrong, write the fix in that scene's prompt box instead of redoing the whole video.
- Check every claim (price, facts, disclosures) before you post. Rules for fair housing, MLS and brokerage disclosures are yours to follow. See the Terms page.
