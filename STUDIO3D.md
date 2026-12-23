# Studio 3D: how the 3D style works (and how to extend it)

Pipeline per video (all local, no tokens):
`sentences -> director.py (visual plan) -> voice + word timing -> render3d.py (Blender, frames) -> compose.py (motion graphics + grade + captions + audio) -> video.mp4`
The same `script.json` drives the 2D and 3D looks, so a job can use either: `style=3d` or `style=2d`.

## Files
| file | job |
|---|---|
| `studio/kit3d.py` | materials, shape builders, 29 procedural models, text |
| `studio/scenes3d.py` | studio set, lights, camera rigs, 8 scene types, robot hero, GitHub props, mannequin fallback |
| `studio/render3d.py` | resumable Blender renderer (GPU auto-detect, denoise, time-budget, `--every N`) |
| `studio/compose.py` | motion graphics, grade, captions, audio mux |
| `studio/assets.py` | GitHub asset fetcher with licence gate + credits |

## 3D techniques used
- **Procedural modelling**: bevelled extrusions of 2D outlines (heart, star, bolt, shield, leaf, check...), lathe/revolve (trophy, apple, drop, rocket body), boolean difference (crescent moon), torus arcs (percent ring, lock shackle, clock rim), subdivision + bevel modifiers for the soft "toy" look, displace noise (brain), procedural noise texture + colour ramp (globe continents).
- **Materials** (Principled BSDF presets): clearcoat plastic, polished metal, clay with subsurface, glass with transmission, emissive, alpha-blended hologram (x-ray).
- **Studio set**: curved cyclorama (no horizon line), glossy floor that reflects the subject, 5-light rig (soft key, fill, top, two coloured rim lights), world fill. Three themes: pop / noir / sunset.
- **Camera**: 50 mm with depth of field, six moves (push, orbit L/R, crane, pull, dutch) picked per scene type, a punch-in on every cut, handheld breathing, lens shift so the subject sits above the caption area, shake on warning scenes.
- **Animation**: every scene is a pure function of time (no keyframes) so any frame can be re-rendered alone; overshoot easing for pops; the robot uses its own rig clips (Idle, Jump, Wave, ThumbsUp, Dance, Yes, No) and expression shape keys, triggered on the key word.
- **Rendering**: Cycles with automatic GPU detection (OptiX / CUDA / HIP / Metal / oneAPI), OpenImageDenoise, adaptive sampling, clamped indirect light; `quality = draft | standard | studio`; frames are PNGs on disk so a crash or reboot resumes where it stopped; `src_every: 2` renders half the frames and blends them (about 2x faster).

## Motion graphics (compose.py)
Cut transitions chosen by the incoming scene (band wipe in the theme accent, whip pan with RGB split, zoom punch, flash), pop-in captions with one yellow key word and a thick outline in a safe lower third, a thin progress bar in the top safe area, bloom on highlights, vignette, film grain, gentle S-curve and saturation. Easing: back-out overshoot for pops, cubic out for sweeps.

## Assets from GitHub
- Hero character: **RobotExpressive** (CC0, Tomas Laulhe, modified by Don McCurdy) from `mrdoob/three.js` examples. If it cannot be downloaded the built-in mannequin is used.
- Props: models from `KhronosGroup/glTF-Sample-Assets` (camera, water bottle, avocado, boombox, lantern, toy car, chair, sunglasses, shoe, fox, fish, sofa). Before using one, `assets.py` reads that model's README and only accepts CC0 / CC-BY style licences (it skips non-commercial, share-alike and custom ones such as Duck and DamagedHelmet). Credits are written into each video's `post.txt`.
- Assets are cached in `~/.faceless-shorts/assets`; `python studio/assets.py` pre-downloads them.
- Add a prop: put a row in `PROPS` in `assets.py` (model name + keyword regex). Add a procedural icon: a `m_xxx` function in `kit3d.py` + a keyword row in `bot/director.py` ICONS.

## Speed (honest numbers)
Measured here on one weak CPU core (no GPU): about 20 s per 540x960 frame at 6 samples, so a full video needs a GPU PC. With a mid-range NVIDIA/AMD GPU expect roughly 1-4 s per 1080x1920 frame at `standard` (about 20-80 min per 40 s video; half that with `src_every: 2`). `draft` is for previews. These GPU figures are estimates, not measurements.

## Not covered yet
Eevee (`engine: eevee`) is wired but untested; Windows launchers are untested; list/timeline scenes reuse the quote scene; lip-sync is not needed (faceless) so the robot only gestures.

## Test log (small clip)
A 4 s clip (360x640, draft, 20 frames blended up to 30 fps) rendered and composed with no errors in about 4 minutes on one CPU core. Findings: use `src_every` 1 or 2 only (6 ghosts fast motion); the big-number label sat too close to the captions (moved up); long or hyphenated words make captions small.
