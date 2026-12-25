#!/usr/bin/env python3
"""storyboard (saved topic, or planned by AI from PROMPT / SCRIPT_TEXT) -> voice -> 3D render -> cloud_out/video/<id>/.
   build.py [topic] [--fake-voice]     settings come from the environment, as in the workflow"""
import datetime, json, os, re, shutil, subprocess, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, 'cloud'), os.path.join(ROOT, 'bot')]
import telugu, clone, storyboard

VOICES = dict(english=('am_michael', 'af_heart'), **{k: v[4] for k, v in telugu.LANGS.items()})

def env(name, default=''): return os.environ.get(name, '').strip() or default

def voice_for(S, work, fake):
    """-> speak(text) giving (16-bit 24 kHz mono bytes, word marks)"""
    if fake: return lambda t: (b'\0\0' * int((len(t) / 13 + .5) * 24000), [])
    if S['voice'] == 'clone':
        lang = telugu.LANGS[S['language']][0] if S['language'] in telugu.LANGS else 'en'
        emotion = env('EMOTION', 'neutral'); emotion = emotion if emotion in clone.EMOTIONS else 'neutral'
        speed = max(0.7, min(1.4, float(env('SPEED', '1'))))
        wavs = clone.generate(lang, [s['say'] for s in S['scenes']], emotion)
        return lambda t: (subprocess.run(['ffmpeg', '-v', 'error', '-i', wavs[t], '-af', 'atempo=%.2f' % speed, '-ac', '1', '-ar', '24000', '-f', 's16le', '-'], capture_output=True, check=True).stdout, [])
    if S['language'] == 'english':
        def kokoro(t):
            proj = os.path.join(work, 'en'); shutil.rmtree(proj, ignore_errors=True); os.makedirs(os.path.join(proj, 'data'))
            json.dump(dict(voice=S['voice'], speed=1.0, lead=0, outro=0, gap=0, lines=[dict(text=t)]), open(os.path.join(proj, 'script.json'), 'w'))
            subprocess.run([sys.executable, os.path.join(ROOT, 'faceless-shorts', 'scripts', 'voice.py'), '.'], cwd=proj, check=True)
            with wave.open(os.path.join(proj, 'data', 'narration.wav')) as w:
                if w.getframerate() == 24000 and w.getnchannels() == 1: return w.readframes(w.getnframes()), []
            return subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(proj, 'data', 'narration.wav'), '-ac', '1', '-ar', '24000', '-f', 's16le', '-'], capture_output=True, check=True).stdout, []
        return kokoro
    return lambda t: telugu.say(t, S['voice'], os.path.join(work, 'line.mp3'))

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]; fake = '--fake-voice' in sys.argv
    topic = args[0] if args else ''; language = env('LANGUAGE_CHOICE', 'telugu' if topic else 'english')
    if language != 'english' and language not in telugu.LANGS: language = 'english'
    by = 'Promptioo explainer'
    if topic:
        S = json.load(open(os.path.join(HERE, 'topics', re.sub(r'[^a-z0-9-]', '', topic) + '.json'), encoding='utf-8'))
    else:
        S, ai = storyboard.make(env('PROMPT'), max(15, min(300, int(float(env('LENGTH', '100'))))), language, env('SCRIPT_TEXT'))
        by = 'explainer, ' + ai; S['voice'] = env('VOICE')
    names = VOICES[language]
    if env('VOICE') in ('male', 'female', 'auto'): os.environ['VOICE'] = names[env('VOICE') == 'female']; S.pop('voice', None)
    S.update(language=language, style=env('EXPLAIN_STYLE', 'village'), character=env('CHARACTER', 'real_man'), render=env('RENDER_STYLE', 'standard'), brand=env('BRAND', S.get('brand') or 'Promptioo')[:14])
    if env('VOICE') == 'clone': S['voice'] = 'clone'
    elif S.get('voice') not in names: S['voice'] = env('VOICE') if env('VOICE') in names or (language == 'english' and re.fullmatch(r'[ab][fm]_[a-z]+', env('VOICE'))) else names[0]
    work = os.path.join(ROOT, 'work', 'explainer-' + (topic or 'new')); os.makedirs(work, exist_ok=True)
    speak = voice_for(S, work, fake)
    audio, t = bytearray(b'\0\0' * 7200), 0.0
    for i, sc in enumerate(S['scenes']):
        pcm, marks = speak(sc['say'])
        if marks: pcm = pcm[:int((marks[-1][1] + 0.15) * 24000) * 2]
        start = len(audio) / 48000; audio += pcm; end = len(audio) / 48000; audio += b'\0\0' * int(0.55 * 24000)
        sc['at'] = 0 if i == 0 else round(start - 0.45, 3); sc['line'] = dict(cap=sc['cap'], start=start, end=end)
    audio += b'\0\0' * 36000; S['duration'] = len(audio) / 48000
    for i, sc in enumerate(S['scenes']): sc['until'] = S['scenes'][i + 1]['at'] if i + 1 < len(S['scenes']) else S['duration']
    with wave.open(os.path.join(work, 'narration.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(bytes(audio))
    json.dump(S, open(os.path.join(work, 'storyboard.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('narration %.1fs' % S['duration'], flush=True)
    if fake: return
    now = datetime.datetime.now(datetime.timezone.utc); vid_id = '%s-%s' % (now.strftime('%Y%m%d-%H%M%S'), os.environ.get('GITHUB_RUN_ID', 'local'))
    dest = os.path.join(ROOT, 'cloud_out', 'video', vid_id); os.makedirs(dest); mp4 = os.path.join(dest, 'video.mp4')
    subprocess.run(['node', os.path.join(HERE, 'render.js'), work, mp4], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '2', '-i', mp4, '-frames:v', '1', '-q:v', '3', os.path.join(dest, 'cover.jpg')], check=True)
    full = os.path.join(ROOT, 'cloud_out', 'release'); os.makedirs(full, exist_ok=True); shutil.copy(mp4, os.path.join(full, vid_id + '.mp4'))
    meta = dict(id=vid_id, title=S['title'], seconds=round(S['duration'], 1), by=by, created=now.isoformat(timespec='seconds'),
                post='%s\n\n%s\n\n#shorts #%s #explained' % (S['title'], ' '.join(x['say'] for x in S['scenes'])[:300], re.sub(r'\W', '', S['brand'].lower())),
                sentences=[s['say'] for s in S['scenes']])
    if os.environ.get('GITHUB_REPOSITORY'): meta['full'] = 'https://github.com/%s/releases/download/video-%s/%s.mp4' % (os.environ['GITHUB_REPOSITORY'], vid_id, vid_id)
    json.dump(meta, open(os.path.join(dest, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__': main()
