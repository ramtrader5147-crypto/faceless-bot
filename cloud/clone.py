"""Narrate with a clone of the owner's voice.  Reference clips live in a PRIVATE Kaggle dataset (never in this repo):
    neutral.m4a + neutral.txt, and optionally happy / excited / serious pairs (any of wav, mp3, m4a, ogg, aac, opus).
English uses Chatterbox, Telugu uses IndicF5 (gated: needs HF_TOKEN). Both run on the Actions CPU."""
import glob, hashlib, json, os, shutil, subprocess, sys, tempfile
import telugu

EMOTIONS = dict(neutral=0.5, happy=0.65, excited=0.85, serious=0.35)     # value = Chatterbox "exaggeration"
AUDIO = ('wav', 'mp3', 'm4a', 'ogg', 'aac', 'opus', 'flac')
TMP = os.path.join(os.environ.get('RUNNER_TEMP') or tempfile.gettempdir(), 'voice-clone')   # outside the uploaded folders

WORKER = r'''
import json, sys
job = json.load(open(sys.argv[1], encoding='utf-8'))
if job['lang'] == 'te':
    import numpy as np, soundfile as sf
    from transformers import AutoModel
    model = AutoModel.from_pretrained('ai4bharat/IndicF5', trust_remote_code=True)
    for i, (text, out) in enumerate(job['lines']):
        a = np.asarray(model(text, ref_audio_path=job['ref'], ref_text=job['ref_text']))
        if a.dtype == np.int16: a = a.astype(np.float32) / 32768.0
        sf.write(out, a.astype(np.float32), 24000); print('line %d of %d' % (i + 1, len(job['lines'])), flush=True)
else:
    import torchaudio
    from chatterbox.tts import ChatterboxTTS
    model = ChatterboxTTS.from_pretrained(device='cpu')
    for i, (text, out) in enumerate(job['lines']):
        torchaudio.save(out, model.generate(text, audio_prompt_path=job['ref'], exaggeration=job['exaggeration']), model.sr)
        print('line %d of %d' % (i + 1, len(job['lines'])), flush=True)
'''

def run(*cmd, **kw): subprocess.run(list(cmd), check=True, **kw)

def samples(emotion):
    """-> (reference wav, its transcript). VOICE_DIR (a local folder) overrides Kaggle, for tests."""
    src = os.environ.get('VOICE_DIR')
    if not src:
        user = os.environ.get('KAGGLE_USERNAME', '').strip()
        if not user or not os.environ.get('KAGGLE_API_TOKEN'): sys.exit('My voice needs the Kaggle secrets, to read your private voice dataset.')
        src = os.path.join(TMP, 'dataset'); name = os.environ.get('VOICE_DATASET') or user + '/my-voice'
        run(sys.executable, '-m', 'pip', 'install', '-q', 'kaggle>=1.8')
        if subprocess.run(['kaggle', 'datasets', 'download', name, '-p', src, '--unzip', '-q']).returncode:
            sys.exit('Could not read the Kaggle dataset "%s". Create it as a PRIVATE dataset with that name.' % name)
    files = {os.path.basename(f).lower(): f for f in glob.glob(os.path.join(src, '**', '*'), recursive=True) if os.path.isfile(f)}
    for emo in dict.fromkeys((emotion, 'neutral')):
        clip = next((files[emo + '.' + x] for x in AUDIO if emo + '.' + x in files), None)
        if clip and emo + '.txt' in files:
            if emo != emotion: print('::warning::No "%s" sample found, using the neutral one.' % emotion)
            os.makedirs(TMP, exist_ok=True); wav = os.path.join(TMP, 'ref.wav')
            run('ffmpeg', '-y', '-v', 'error', '-i', clip, '-ac', '1', '-ar', '24000', '-t', '15', wav)
            return wav, open(files[emo + '.txt'], encoding='utf-8-sig').read().strip()
    sys.exit('The voice dataset needs neutral.(wav/mp3/m4a) and neutral.txt with the exact words spoken.')

def environment(lang):
    """a separate Python for the cloning model, so its pinned packages do not disturb the rest"""
    venv = os.path.join(TMP, 'venv-' + lang); py = os.path.join(venv, 'bin', 'python')
    if os.path.exists(py): return py
    run(sys.executable, '-m', 'pip', 'install', '-q', 'uv')
    run('uv', 'venv', '-q', '--python', '3.10' if lang == 'te' else '3.11', venv)
    pip = ('uv', 'pip', 'install', '-q', '--python', py)
    run(*pip, 'torch==2.6.0', 'torchaudio==2.6.0', '--index-url', 'https://download.pytorch.org/whl/cpu')
    if lang == 'te': run(*pip, 'git+https://github.com/ai4bharat/IndicF5.git', 'transformers==4.49.0', 'numpy<2', 'soundfile', 'torch==2.6.0', 'torchaudio==2.6.0')
    else: run(*pip, 'chatterbox-tts', 'setuptools<81')
    return py

def generate(lang, texts, emotion):
    """-> {text: wav path}; already generated lines are reused"""
    if lang in ('es', 'fr'): sys.exit('"My voice" works for English and the Indian languages only.')
    lang = 'en' if lang == 'en' else 'te'          # 'te' = IndicF5, which covers all the Indian languages here
    out = {t: os.path.join(TMP, 'line-%s.wav' % hashlib.sha1((lang + emotion + t).encode()).hexdigest()[:16]) for t in texts}
    todo = [(t, p) for t, p in out.items() if not os.path.exists(p)]
    if todo:
        if lang == 'te' and not os.environ.get('HF_TOKEN'): sys.exit('Telugu voice cloning needs the HF_TOKEN secret (accept the terms at huggingface.co/ai4bharat/IndicF5 first).')
        ref, ref_text = samples(emotion); py = environment(lang)
        worker = os.path.join(TMP, 'worker.py'); job = os.path.join(TMP, 'job.json')
        open(worker, 'w').write(WORKER)
        json.dump(dict(lang=lang, lines=todo, ref=ref, ref_text=ref_text, exaggeration=EMOTIONS[emotion]), open(job, 'w', encoding='utf-8'))
        try: run(py, worker, job, timeout=300 * 60)
        finally:
            shutil.rmtree(os.path.join(TMP, 'dataset'), ignore_errors=True)
            for f in (ref, job):
                if os.path.exists(f): os.remove(f)
    return out

def voice(proj, lang, emotion='neutral', speed=1.0):
    """script.json -> narration.wav, lines.json, words.json, spoken by the cloned voice"""
    emotion = emotion if emotion in EMOTIONS else 'neutral'; speed = max(0.7, min(1.4, speed))
    S = json.load(open(os.path.join(proj, 'script.json'), encoding='utf-8'))
    wavs = generate(lang, [ln['text'] for ln in S['lines']], emotion)
    def speak(text, _voice, _tmp):
        trim = 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
        pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', wavs[text], '-af', '%s,atempo=%.2f' % (trim, speed), '-ac', '1', '-ar', '24000', '-f', 's16le', '-'],
                             capture_output=True, check=True).stdout
        return pcm, []                       # no word marks: telugu.voice shares the time by word length
    telugu.voice(proj, speak)
