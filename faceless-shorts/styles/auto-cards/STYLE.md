# Auto Cards: topic-agnostic shorts that need no per-video code (used by the Faceless Bot)

Flat, bold, fast cards with a friendly hero. One `script.json` is the whole video: each line carries a `vis` plan and
`src/shots.js` renders it. `bot/director.py` writes the plan from plain sentences with keyword rules (no AI, no tokens).

## Themes (`script.json` -> `"theme"`)
`pop` cream + yellow · `noir` navy + cyan · `sunset` purple + orange. Format 1080x1920, 30 fps, captions as in Inside Out.

## Scenes (`line.vis.t`)
| t | params | looks like | sound |
|---|---|---|---|
| `hero` | `mood` shock/smirk/point/wave/grin/think, `label`, `hit` | hero in a room, reacts on the hit word | pop |
| `xray` | `label` | hero as x-ray, beating stomach/heart | sparkle |
| `big` | `value` `dec` `pre` `suf` `ring` `text` `label` `icon` | count-up number (percent ring for %) | thud |
| `icon` | `icon`, `label` | big bouncing icon + orbiting dots | pop |
| `bars` | `items:[{label,value}]` `pre` `suf` | bars grow in, biggest in accent | slide |
| `myth` | `kind` myth/fact, `text` | card, red X or green check slams on `hit` | slam |
| `warn` | `label` | red alarm screen with warning triangle | alarm |
| `list` | `items`, `hits` | checklist rows pop in | pop |
| `quote` | `text`, `icon` | kinetic key words with underline | pop |
`line.vis2` = a second visual that takes over halfway through a long line. `hit` = a spoken word of that line.

## Icons (`auto.js` ICON)
clock calendar heart brain moon sun fire drop bolt globe money lock star rocket leaf bulb eye house car phone trophy book
shield magnifier chart people apple cloud question. Add one: a function in `ICON` (flat fill + ink outline, about +-200 units)
and a keyword row in `director.py` ICONS.

## Use
Fastest: the bot (`python bot/bot.py`). By hand: `new_video.sh auto-cards name`, replace script.json (or call
`director.direct(title, sentences)`), then the usual voice -> words -> check -> cues -> mix -> video.
