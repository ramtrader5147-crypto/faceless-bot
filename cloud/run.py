#!/usr/bin/env python3
"""One video on GitHub Actions, split into stages so each shows up as its own step:
   python cloud/run.py script|voice|timing|visuals|render|part|compose|package
Inputs come from environment variables (never from the command line)."""
import glob, json, math, os, re, shutil, subprocess, sys, datetime, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'bot'))
import bot, scriptgen, telugu
import clone

OUT = os.path.join(ROOT, 'cloud_out')
STATE = os.path.join(OUT, 'job.json')
env = lambda k, d='': (os.environ.get(k) or d).strip()

PROVIDERS = {   # name: (secret, OpenAI-compatible base url, default model or None = ask the provider)
    'gemini':     ('GEMINI_API_KEY',     'https://generativelanguage.googleapis.com/v1beta/openai', 'gemini-flash-latest'),
    'openrouter': ('OPENROUTER_API_KEY', 'https://openrouter.ai/api/v1', 'openrouter/free'),
    'groq':       ('GROQ_API_KEY',       'https://api.groq.com/openai/v1', None),
    'xai':        ('XAI_API_KEY',        'https://api.x.ai/v1', None),
}

def warn(msg): print('::warning::' + msg.replace('\n', ' '), flush=True)

def pick_model(base, key):
    req = urllib.request.Request(base + '/models', headers={**scriptgen.UA, 'Authorization': 'Bearer ' + key})
    with urllib.request.urlopen(req, timeout=30) as r: ids = [m['id'] for m in json.load(r)['data']]
    ids = [i for i in ids if not re.search(r'whisper|guard|tts|speech|embed|image|imagine|video|vision|safeguard|orpheus|compound|code', i, re.I)]
    for want in ('grok', 'gpt-oss-120b', 'llama', 'qwen', 'gpt-oss'):
        hit = sorted((i for i in ids if want in i.lower()), reverse=True)
        if hit: return hit[0]
    if not ids: raise RuntimeError('provider returned no usable model')
    return ids[0]

def write_with_ai(topic, seconds, prompt=None):
    """try the chosen provider (or every provider that has a key); returns info or None"""
    choice = env('AI_PROVIDER', 'auto')
    names = list(PROVIDERS) if choice == 'auto' else [choice] + [n for n in PROVIDERS if n != choice]     # the others are backups
    for name in names:
        secret, base, model = PROVIDERS[name]
        key = env(secret)
        if not key:
            if name == choice: warn('%s has no key: add the repository secret %s' % (name, secret))
            continue
        try:
            model = env('AI_MODEL') if name == choice and env('AI_MODEL') else model or pick_model(base, key)
            print('Writing the script with %s (%s)' % (name, model), flush=True)
            r = scriptgen.llm_script(topic, seconds, dict(base_url=base, api_key=key, model=model), prompt=prompt)
            r.update(how=name + ':' + model, sources=['AI: %s %s' % (name, model)])
            return r
        except Exception as ex:
            warn('%s failed: %s' % (name, str(ex)[:200]))
    return None

def parse_pasted(text):
    """script pasted from Grok web / anywhere: the JSON answer, or plain sentences"""
    m = re.search(r'\{.*\}', text, re.S)
    if m:
        try:
            j = json.loads(m.group(0))
            s = [x.strip() for x in j['sentences'] if isinstance(x, str) and x.strip()]
            if s: return s, str(j.get('title') or ''), [str(h).lstrip('#') for h in j.get('hashtags', [])][:6]
        except (ValueError, KeyError, TypeError): pass
    return [s.strip() for s in re.split(r'(?<=[.!?।॥])\s+|\n+', text) if s.strip()], '', []

def load(): return json.load(open(STATE, encoding='utf-8'))
def save(st):
    os.makedirs(OUT, exist_ok=True)
    json.dump(st, open(STATE, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

def step(st, *cmd, timeout=3600):
    """run one pipeline command inside the project folder, streaming its output to the Actions log"""
    subprocess.run(list(cmd), cwd=st['proj'], check=True, timeout=timeout)

def skill(name): return os.path.join(bot.SKILL, 'scripts', name)

def stage_script():
    cfg = bot.load_cfg()
    topic, pasted = env('PROMPT'), env('SCRIPT_TEXT')
    if not topic and not pasted: sys.exit('Type a prompt or paste a script.')
    seconds = max(15, min(300, int(float(env('LENGTH', '100')))))
    opts = {'len': str(seconds)}
    if env('VOICE'): opts['voice'] = env('VOICE')
    if env('THEME', 'auto') != 'auto': opts['theme'] = env('THEME')
    look = env('LOOK3D', 'studio'); cloned = opts.get('voice') == 'clone'
    if cloned: del opts['voice']
    if env('STYLE') == '3d' and look in ('neon', 'chalkboard') and opts.get('theme') not in ('noir', 'sunset'): opts['theme'] = 'noir'
    job = dict(id='cloud', prompt=topic or 'My script', opts=opts)
    lang = env('LANGUAGE_CHOICE') if env('LANGUAGE_CHOICE') in telugu.LANGS else ''     # '' = English
    te = bool(lang)
    info = None
    if pasted:
        sents, title, tags = parse_pasted(pasted)
        if not sents: sys.exit('The pasted script has no sentences.')
        info = dict(title=title or topic or sents[0][:60], sentences=sents, hashtags=tags, sources=[], how='your script')
    else:
        info = write_with_ai(topic, seconds, telugu.prompt(lang) if te else None)
    if info is None and te:
        sys.exit('No AI could write the %s script. Check the API key secrets, or paste your own script.' % telugu.LANGS[lang][1])
    if info is None:
        warn('No AI script available, using Wikipedia facts instead.')
        info = scriptgen.wiki_script(topic, seconds); info['how'] = 'wikipedia'
    voice = opts.get('voice') or cfg.get('voice', 'am_michael')
    if te:
        code, voices = telugu.LANGS[lang][0], telugu.LANGS[lang][4]
        voice = voice if voice in voices else voices[0]
        script = telugu.plan(info['title'], info['sentences'], info.get('icons') or [], voice, opts.get('theme'), code)
    else:
        voice = 'am_michael' if voice.endswith('Neural') else voice
        script = bot.director.direct(info['title'], info['sentences'], voice=voice, theme=opts.get('theme'), sources=info['sources'])
    script['look3d'] = look
    if env('STYLE', '2d') == '2d':
        for k, name in (('look2d', 'LOOK2D'), ('transition', 'TRANSITION'), ('particles', 'PARTICLES'), ('capanim', 'CAPANIM')):
            script[k] = env(name, 'auto')
    os.makedirs(bot.WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'build.log'), 'a', encoding='utf-8') as log:
        proj = bot.build_project(job, script, log)
    save(dict(job=job, info=info, script=script, proj=proj, style=env('STYLE', '2d'), quality=env('QUALITY', 'standard'),
              clone=dict(emotion=env('EMOTION', 'neutral'), speed=float(env('SPEED', '1'))) if cloned else None))
    print('\nTITLE: %s  (script by %s)' % (info['title'], info['how']))
    for s in info['sentences']: print('  ' + s)

def is_te(st): return bool(st['script'].get('language'))     # any non-English language
def stage_voice():
    st = load()
    if st.get('clone'): clone.voice(st['proj'], st['script'].get('language') or 'en', **st['clone'])
    elif is_te(st): telugu.voice(st['proj'])
    else: step(st, sys.executable, skill('voice.py'), '.')
def stage_timing():
    st = load()
    if is_te(st): print('Word times were made together with the voice.')
    else: step(st, sys.executable, skill('words.py'), '.')

def stage_visuals():
    st = load()
    def check():
        p = subprocess.run(['node', 'tools/capture.mjs', 'check'], cwd=st['proj'], capture_output=True, text=True, timeout=1800)
        print(p.stdout[-6000:], p.stderr[-3000:]); return 'CHECK OK' in p.stdout
    if not check():
        warn('Layout check failed, retrying with the simple safe layout.')
        with open(os.path.join(OUT, 'build.log'), 'a', encoding='utf-8') as log:
            if is_te(st):
                for ln in st['script']['lines']: ln['vis'] = dict(t='icon', icon='star', label='', hit='')
            st['proj'] = bot.build_project(st['job'], st['script'], log, safe=not is_te(st))
        save(st); stage_voice(); stage_timing()
        if not check(): sys.exit('timing check failed')
    step(st, 'node', 'tools/capture.mjs', 'cues')
    step(st, sys.executable, 'tools/mix.py', '.')

def stage_render():
    st = load(); step(st, 'node', 'tools/capture.mjs', 'video', 'renders/video.mp4', timeout=3 * 3600)

# ───────────── 3D ─────────────
EVERY = 2   # render every 2nd frame, compose.py blends the rest
CPU_PRESET = {'draft': ['--quality', 'draft'], 'fast': ['--quality', 'fast'], 'standard': ['--quality', 'standard', '--size', '720x1280']}
PART = os.path.join(OUT, 'part')

def stage_part():
    """one slice of the 3D frames on a CPU runner (SHARD=i/n)"""
    st = load(); shard = env('SHARD', '0/1'); i = shard.split('/')[0]
    step(st, sys.executable, os.path.join(ROOT, 'studio', 'render3d.py'), '.', *CPU_PRESET[st['quality']],
         '--every', str(EVERY), '--shard', shard, timeout=350 * 60)
    shutil.copytree(os.path.join(st['proj'], 'frames3d'), os.path.join(PART, 'frames3d'))
    os.makedirs(os.path.join(PART, 'data'))
    for src, dst in (('shots3d.json', 'shots3d.json'), ('credits.json', 'credits-%s.json' % i)):
        shutil.copy(os.path.join(st['proj'], 'data', src), os.path.join(PART, 'data', dst))

def stage_compose():
    st = load(); proj = st['proj']
    shutil.copytree(PART, proj, dirs_exist_ok=True)
    dur = json.load(open(os.path.join(proj, 'data', 'lines.json')))['duration']
    want = set(range(0, math.ceil(dur * 30), EVERY))
    have = {int(f[:-4]) for f in os.listdir(os.path.join(proj, 'frames3d')) if f.endswith('.png')}
    if want - have: sys.exit('%d of %d frames are missing' % (len(want - have), len(want)))
    step(st, sys.executable, os.path.join(ROOT, 'studio', 'compose.py'), '.', '--src-every', str(EVERY),
         '--size', '1080x1920', '--out', 'renders/video.mp4', timeout=4 * 3600)

def credits(proj):
    found = {}
    for f in glob.glob(os.path.join(proj, 'data', 'credits*.json')):
        for c in json.load(open(f)): found[c['title']] = '- %s (%s) %s' % (c['title'], c['licence'][:70], c['source'])
    return '\n\nCREDITS:\n' + '\n'.join(found[k] for k in sorted(found)) if found else ''

MAX_MB = 80   # GitHub refuses files over 100 MB

def fit_size(path, seconds):
    """re-encode a long video so it can be stored on GitHub"""
    if os.path.getsize(path) <= MAX_MB * 1024 * 1024: return
    rate = int((MAX_MB - 6) * 8 * 1024 / seconds) - 192        # kbit/s left for the picture
    small = path + '.small.mp4'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', path, '-c:v', 'libx264', '-preset', 'medium', '-b:v', '%dk' % rate, '-maxrate', '%dk' % rate,
                    '-bufsize', '%dk' % (rate * 2), '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', small], check=True)
    os.replace(small, path)

def stage_package():
    st = load(); info = st['info']
    vid = os.path.join(st['proj'], 'renders', 'video.mp4')
    dur = bot.verify(vid)
    now = datetime.datetime.now(datetime.timezone.utc)
    vid_id = '%s-%s' % (now.strftime('%Y%m%d-%H%M%S'), env('GITHUB_RUN_ID', 'local'))
    dest = os.path.join(OUT, 'video', vid_id); os.makedirs(dest, exist_ok=True)
    full = os.path.join(OUT, 'release', vid_id + '.mp4'); os.makedirs(os.path.dirname(full), exist_ok=True)
    shutil.copy(vid, full)                  # full quality, stored in GitHub Releases
    fit_size(vid, dur)                      # smaller copy that the watch page can play
    shutil.copy(vid, os.path.join(dest, 'video.mp4'))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '1.2', '-i', vid, '-frames:v', '1', '-q:v', '3', os.path.join(dest, 'cover.jpg')], check=True)
    desc = ' '.join(l['text'] for l in st['script']['lines'])
    tags = ' '.join('#' + t for t in dict.fromkeys([t.lower() for t in info.get('hashtags') or ['facts']] + ['shorts']))
    meta = dict(id=vid_id, title=info['title'], seconds=round(dur, 1), by=info['how'], created=now.isoformat(timespec='seconds'),
                post='%s\n\n%s\n\n%s' % (info['title'], desc[:300], tags) + credits(st['proj']), sentences=info['sentences'])
    if env('GITHUB_REPOSITORY'):
        meta['full'] = 'https://github.com/%s/releases/download/video-%s/%s.mp4' % (env('GITHUB_REPOSITORY'), vid_id, vid_id)
    json.dump(meta, open(os.path.join(dest, 'meta.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('Packaged', vid_id, '(%ss)' % meta['seconds'])

if __name__ == '__main__':
    {'script': stage_script, 'voice': stage_voice, 'timing': stage_timing, 'visuals': stage_visuals,
     'render': stage_render, 'part': stage_part, 'compose': stage_compose, 'package': stage_package}[sys.argv[1]]()
