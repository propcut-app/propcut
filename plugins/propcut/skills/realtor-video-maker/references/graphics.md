# Graphics Claude makes (and animates)

The realtor can ask for a picture that does not exist yet ("a house with a price tag", "a map pin on the neighborhood", "a chart of the rate drop"). There are three sources, from free and instant to paid. Pick the first that serves the request.

| need | source | cost | how |
| --- | --- | --- | --- |
| number, list, comparison, quote, end card | `media.source: "card"` + `media.spec` | free, local | built by `build_reel.py` in the brand colors, animated |
| illustration, icon, diagram, map-style drawing | `media.source: "image"` + an **SVG you write** | free, local | save to `<project>/generated/<name>.svg` |
| photo-real or painterly picture | `media.source: "image"` + a raster file from an image-generation tool | **credits, prompt leaves the computer** | only after the realtor says yes (see below) |

Every source is animated by the builder; you only choose `media.motion`.

## Designed cards (`media.spec`)

```json
{"template":"stat","label":"Varo","value":"5% APY","sub":"on your first $5,000"}
{"template":"list","title":"Check before you move","items":["Direct deposits","Balance above $5K","Rate after the promo"]}
{"template":"compare","left":{"title":"Varo","value":"5%","sub":"first $5,000"},"right":{"title":"Above $5K","value":"lower","sub":"rate drops"}}
{"template":"quote","text":"Best move I made this year","by":"Client name"}
{"template":"cta","headline":"Book a tour","sub":"Link in bio"}
```
No `spec`: a `stat` card is derived from the scene's first keyword. Numbers, names and prices on a card come from the speech, the prompt or the listing, never invented. Max 5 list items; keep each under about 28 characters. Layouts: `card_split` (top half) or `card_full`.

## Drawing an SVG

- Use the brand colors from `brief.json` (`brand.accent`, `brand.accent2`), not fixed ones, so the picture matches the card and the type.
- viewBox about 4:3 for `broll_split` (top half is 1080x960), 3:4 or square for `broll_full`. Flat shapes and a few gradients; no text inside the SVG (the builder adds text as pills so the fonts match).
- Leave margin around the drawing: `media.fit: "contain"` (default for images) draws it on the branded animated background with padding.
- Name it for what it shows, one file per picture. Show the realtor the scene thumbnail (`make_storyboard.py` with `thumb_from` set to the file) before building.

## Motion presets (`media.motion`)

`kenburns` slow push with a drift (default for photos), `push` starts zoomed and settles, `pan` slow sideways move, `float` gentle bob and tilt (default for contained drawings). Stock video uses a slow push. Everything enters with a 0.3 s scale-in and the layer's sound effect.

## Paid image generation (only with a yes)

If the Higgsfield connector (or another image generator) is available and the realtor wants a raster picture:
1. Say what will happen in plain words: the prompt text is sent to that service and it uses credits. Give the estimate from the connector's cost tool.
2. Wait for a clear yes in chat. Never generate "to see what it looks like".
3. Save the result to `<project>/generated/<name>.png`, set `media.file`, and show the thumbnail in the interface for approval like any other scene.
Never put a real person's likeness, a competitor's logo or a copyrighted character in a prompt, and never present a generated image as a photo of the actual listing: label it as an illustration if it shows a property, because listing ads must not misrepresent the home.
