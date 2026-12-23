# GitHub repos looked at, used and matched

## Used in this build (downloaded at setup, licence-checked)
- `mrdoob/three.js` (examples/models/gltf/RobotExpressive): CC0 animated robot used as the 3D hero.
- `KhronosGroup/glTF-Sample-Assets`: CC0 / CC-BY props, read per model README (see STUDIO3D.md).
- `thewh1teagle/kokoro-onnx`: the free local voice (already part of the skill).

## Surveyed (GitHub search, by stars) and what they do per their descriptions
- `IgorShadurin/app.yumcut.com` (YumCut): prompt to vertical video generator.
- `SamurAIGPT/AI-Faceless-Video-Generator` (MIT): script + voice + talking face with AI.
- `SaarD00/AI-Youtube-Shorts-Generator` (MIT): automated faceless Shorts factory.
- `Chamanrajragu/purffle-shorts` (MIT): Python Shorts generator, any LLM.
- `mzu-2410z/yt-automation` (MIT): free Shorts generator with Groq (Llama 3) + Kokoro.
- `jutsuhq/content-factory` (MIT): faceless generator for Apple silicon.
Matched / adopted ideas: free LLM script writing (Groq / Ollama / Gemini through one OpenAI-compatible call, in `scriptgen.py`), Kokoro voice, unattended queue. What this bot adds beyond them: true 3D scenes rendered in Blender, a licence-gated asset pipeline, resumable rendering, a motion-graphics layer and a hands-off inbox/outbox workflow. Their code was not copied; check each repo's licence before reusing anything from them.
