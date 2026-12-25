# Run Faceless Bot on GitHub

## Setup (once)
1. On github.com create a new **public** repository, for example `faceless-bot`. (Free Pages and free render minutes need it public.)
2. Upload everything in this folder to its `main` branch. The `.github` folder must be included.
   It is hidden on some computers, and the web upload allows at most 100 files at a time, so git or GitHub Desktop is easiest:

       git init -b main && git add . && git commit -m "Faceless bot"
       git remote add origin https://github.com/YOURNAME/faceless-bot.git
       git push -u origin main

3. **Settings > Pages > Source: GitHub Actions.**
4. **Settings > Secrets and variables > Actions > New repository secret.** Add one or more:

   | Secret | Get the key from |
   |---|---|
   | `GEMINI_API_KEY` | https://aistudio.google.com/apikey |
   | `OPENROUTER_API_KEY` | https://openrouter.ai/keys |
   | `GROQ_API_KEY` | https://console.groq.com/keys |
   | `XAI_API_KEY` | https://console.x.ai (Grok API, paid) |

5. **Actions > Make video > Run workflow** once with any topic. This also publishes the page.
6. Open `https://YOURNAME.github.io/faceless-bot/`, open *Connection settings*, and paste a fine-grained token
   limited to this repository with **Actions: Read and write**. Give it an expiry date.

## Grok web
grok.com has no official API, so the page does not log in to it. Use *Use Grok web instead*: copy the request,
paste it into Grok, paste the answer back.

## Good to know
- The repository, the page, the videos and the typed prompts are **public**. API keys in Secrets stay hidden.
- Never write an API key into `bot/config.json` or any other file here.
- The newest 10 videos are kept (change `KEEP` in `cloud/publish.sh`).
- English only (the free voice and caption timing are English models). 
- "Auto" tries Gemini, OpenRouter, Groq, then xAI. If all fail it uses Wikipedia facts and shows a warning in the run.
- To force a model, pick a provider and set the repository **variable** `AI_MODEL`.
- Check AI facts before you post a video.

## 3D videos
Choose **Look: 3D** on the page. It renders with Blender at half frame rate and blends the rest.

| renderer | what happens | finished size |
|---|---|---|
| Kaggle GPU | free GPU, needs the two secrets below | 1080x1920 |
| GitHub CPU | 12 free runners work in parallel | standard: 720x1280 rendering, upscaled. draft: 540x960, upscaled |

To switch on the Kaggle GPU:
1. Create a free account on kaggle.com and **verify your phone number** (needed for GPU and internet).
2. Kaggle > Settings > API > Generate New Token.
3. Add repository secrets `KAGGLE_USERNAME` (your Kaggle user name) and `KAGGLE_API_TOKEN`.

The free quota is limited (about 30 GPU hours a week is advertised, users report less at busy times).
With renderer **Auto**, any Kaggle problem falls back to CPU. Kaggle is meant for data science and machine
learning, so read its terms before using it for regular video rendering.

## My voice (cloning your own voice)
1. Record 8-12 second clips in a quiet room: `neutral` (needed), and optionally `happy`, `excited`, `serious`.
2. For each clip, write its exact words in a text file with the same name (`neutral.txt`).
3. On kaggle.com choose **Datasets > New Dataset**, name it `my-voice`, upload the files, keep it **Private**.
4. Telugu only: make a Hugging Face account, accept the terms at huggingface.co/ai4bharat/IndicF5, create a read token and save it as the `HF_TOKEN` secret.
5. On the page choose **Voice > My voice**.

Never upload voice samples to this repository (it is public). Only clone your own voice.

## 3D styles and speed
Styles: studio, clay, cartoon, neon, glass, low-poly, paper, chalkboard. **Fast GPU** quality renders 720p and upscales.

## Storage
Every new video is also saved to the repository's **Releases** in full quality and stays there. The watch page plays the newest 10.

## 2D styles and languages
10 styles (neon, comic, chalkboard, synthwave, minimal, paper, cyber, aurora, candy, cinema), 9 transitions, 9 motion effects, 7 caption animations. Languages: English, Telugu, Hindi, Tamil, Kannada, Malayalam, Marathi, Bengali, Spanish, French.

## 3D Explainer
On the page choose **Look > 3D Explainer**, then a scene style, a character and your channel name. The AI plans one scene per idea. For your own voice choose **Voice > My voice** (see *My voice* above).

The explainer has 10 styles. You can also run it from **Actions > Make explainer video > Run workflow**.
