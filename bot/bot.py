#!/usr/bin/env python3
"""Faceless Bot: a background video factory. Drop prompts in inbox/, go offline, come back to finished videos in outbox/.
No Claude, no tokens: script writer = your own text / free LLM / Wikipedia; director, voice, render are all local code.

  python bot.py            watch the inbox forever (default)
  python bot.py --once     process everything waiting, then exit (good for Task Scheduler / cron)
  python bot.py add "topic" [more topics...]     put jobs in the queue from the command line
  python bot.py status     show the queue
"""
import os, sys, re, json, time, shutil, subprocess, threading, traceback, datetime, html, glob, platform, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import director, scriptgen

SKILL = os.environ.get('FACELESS_SKILL') or os.path.join(ROOT, 'faceless-shorts')
INBOX, OUTBOX, WORK, LOGS = (os.path.join(ROOT, d) for d in ('inbox', 'outbox', 'work', 'logs'))
STATE = os.path.join(ROOT, 'state.json')
LOCK = threading.Lock()
for d in (INBOX, OUTBOX, WORK, LOGS, os.path.join(INBOX, 'done')): os.makedirs(d, exist_ok=True)

def now(): return datetime.datetime.now()
def stamp(): return now().strftime('%H:%M:%S')
def say(*a): print('[%s]' % stamp(), *a, flush=True)

def load_cfg():
    p = os.path.join(HERE, 'config.json')
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return {}

# ───────────── state ─────────────
def load_state():
    try: return json.load(open(STATE, encoding='utf-8'))
    except Exception: return {'jobs': [], 'seq': 0}
def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(st, f, indent=1, ensure_ascii=False)
    os.replace(tmp, STATE)

def slug(s): return (re.sub(r"[^a-z0-9]+", '-', s.lower()).strip('-') or 'video')[:48]

def add_job(st, prompt=None, sentences=None, title=None, opts=None):
    st['seq'] += 1
    j = dict(id='%03d' % st['seq'], prompt=prompt or title or 'script', sentences=sentences, title=title, opts=opts or {}, status='pending', tries=0, created=now().isoformat(timespec='seconds'))
    st['jobs'].append(j); return j

# ───────────── inbox ─────────────
def parse_opts(s):
    o = {}
    for part in s.split('|')[1:]:
        if '=' in part:
            k, v = part.split('=', 1); o[k.strip().lower()] = v.strip()
    return s.split('|')[0].strip(), o

def parse_inbox_text(text):
    jobs, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        ln = lines[i].strip(); i += 1
        if not ln or ln.startswith('#'): continue
        if ln.startswith('==='):                      # script block:  === title | theme=noir  ...lines...  ===
            title, o = parse_opts(ln.lstrip('= ').strip() or 'script'); body = []
            while i < len(lines) and not lines[i].strip().startswith('==='): body.append(lines[i]); i += 1
            i += 1
            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", ' '.join(b.strip() for b in body if b.strip()).replace('\n', ' ')) if s.strip()]
            if sents: jobs.append(dict(title=title or 'script', sentences=sents, opts=o))
            continue
        p, o = parse_opts(ln); jobs.append(dict(prompt=p, opts=o))
    return jobs

def scan_inbox(st):
    n = 0
    for f in sorted(glob.glob(os.path.join(INBOX, '*'))):
        if os.path.isdir(f) or f.endswith('.tmp'): continue
        ext = f.lower().rsplit('.', 1)[-1]
        if ext not in ('txt', 'json', 'md'): continue
        try:
            raw = open(f, encoding='utf-8-sig').read()
            if ext == 'json':
                j = json.loads(raw); items = j if isinstance(j, list) else [j]
                jobs = [dict(prompt=x.get('prompt') or x.get('topic'), sentences=x.get('sentences') or x.get('lines'), title=x.get('title'), opts={k: str(v) for k, v in x.items() if k in ('len', 'voice', 'theme', 'speed', 'style', 'quality', 'engine')}) for x in items]
            else: jobs = parse_inbox_text(raw)
        except Exception as ex:
            say('could not read', os.path.basename(f), ex); shutil.move(f, os.path.join(INBOX, 'done', os.path.basename(f) + '.bad')); continue
        for jb in jobs:
            j = add_job(st, **jb); n += 1; say('queued #%s: %s' % (j['id'], j['prompt'][:70]))
        shutil.move(f, os.path.join(INBOX, 'done', now().strftime('%Y%m%d-%H%M%S-') + os.path.basename(f)))
    if n: save_state(st)
    return n

# ───────────── pipeline ─────────────
def venv_python():
    for p in (os.path.expanduser('~/.faceless-shorts/venv/bin/python'), os.path.expanduser('~/.faceless-shorts/venv/Scripts/python.exe')):
        if os.path.exists(p): return p
    return sys.executable

def studio_python():
    for p in (os.path.expanduser('~/.faceless-shorts/studio-venv/bin/python'), os.path.expanduser('~/.faceless-shorts/studio-venv/Scripts/python.exe')):
        if os.path.exists(p): return p
    return None

def run(cmd, cwd, log, timeout=3600, env=None):
    log.write('\n$ %s\n' % ' '.join(cmd)); log.flush()
    p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', timeout=timeout, env={**os.environ, **(env or {})})
    log.write(p.stdout[-6000:]); log.flush()
    if p.returncode: raise RuntimeError('%s failed (exit %d): %s' % (os.path.basename(cmd[1] if len(cmd) > 1 else cmd[0]), p.returncode, p.stdout.strip().splitlines()[-1][:200] if p.stdout.strip() else ''))
    return p.stdout

def build_project(job, script, log, safe=False):
    proj = os.path.join(WORK, job['id'] + '-' + slug(job['prompt']))
    shutil.rmtree(proj, ignore_errors=True)
    shutil.copytree(os.path.join(SKILL, 'styles', 'auto-cards', 'example'), proj)
    for f in ('data/narration.wav', 'data/mix.wav', 'data/cues.json'):
        try: os.remove(os.path.join(proj, f))
        except OSError: pass
    for d in ('renders', 'review'): os.makedirs(os.path.join(proj, d), exist_ok=True)
    if safe:
        for ln in script['lines']: ln['vis'] = dict(t='quote', text=director.key_phrase(ln['text'], 3), icon='star', hit=''); ln.pop('vis2', None)
    json.dump(script, open(os.path.join(proj, 'script.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    return proj

def render(proj, log, cfg, opts=None):
    py, node = venv_python(), 'node'
    opts = opts or {}
    env = {'CHROME': cfg['chrome']} if cfg.get('chrome') else {}
    run([py, os.path.join(SKILL, 'scripts', 'voice.py'), '.'], proj, log, env=env)
    run([py, os.path.join(SKILL, 'scripts', 'words.py'), '.'], proj, log, env=env)
    out = run([node, 'tools/capture.mjs', 'check'], proj, log, env=env)
    if 'CHECK OK' not in out: raise RuntimeError('timing check failed: ' + out.strip().splitlines()[-1][:160])
    run([node, 'tools/capture.mjs', 'cues'], proj, log, env=env)
    run([py, 'tools/mix.py', '.'], proj, log, env=env)
    if (opts.get('style') or cfg.get('style', '2d')) == '3d' and not opts.get('_force2d'):
        if studio_python(): return render3d(proj, log, cfg, opts)
        say('   3D studio not installed (run setup_studio) - making this one in 2D')
    run([node, 'tools/capture.mjs', 'video', 'renders/video.mp4'], proj, log, env=env, timeout=4 * 3600)
    return os.path.join(proj, 'renders', 'video.mp4')

def render3d(proj, log, cfg, opts):
    """Blender frames (resumable) -> motion-graphics composite -> mp4. Needs setup_studio (bpy venv)."""
    sp = studio_python(); st = os.path.join(ROOT, 'studio')
    quality, engine = opts.get('quality') or cfg.get('quality', 'standard'), opts.get('engine') or cfg.get('engine', 'cycles')
    fps, every = int(cfg.get('fps', 30)), int(cfg.get('src_every', 1))
    cmd = [sp, os.path.join(st, 'render3d.py'), '.', '--quality', quality, '--engine', engine, '--fps', str(fps), '--every', str(every)]
    if not cfg.get('props', True): cmd.append('--no-props')
    for _ in range(40):          # a crash or time-out resumes from the frames already on disk
        try: run(cmd, proj, log, timeout=6 * 3600); break
        except RuntimeError as ex:
            log.write('render3d retry: %s\n' % ex); log.flush()
    else: raise RuntimeError('3D render did not finish')
    run([sp, os.path.join(st, 'compose.py'), '.', '--fps', str(fps), '--src-every', str(every), '--out', 'renders/video.mp4'], proj, log, timeout=4 * 3600)
    return os.path.join(proj, 'renders', 'video.mp4')

def verify(path):
    """a finished video must exist, be 9:16, have sound and a sane length"""
    pr = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=width,height,codec_type', '-of', 'json', path], capture_output=True, text=True)
    j = json.loads(pr.stdout or '{}'); dur = float(j.get('format', {}).get('duration', 0))
    st = [s for s in j.get('streams', []) if s.get('codec_type') == 'video']; au = [s for s in j.get('streams', []) if s.get('codec_type') == 'audio']
    if not st or (st[0]['width'], st[0]['height']) != (1080, 1920): raise RuntimeError('bad video size')
    if not au: raise RuntimeError('no audio track')
    vd = subprocess.run(['ffmpeg', '-i', path, '-af', 'volumedetect', '-vn', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", vd)
    if m and float(m.group(1)) < -45: raise RuntimeError('audio is silent')
    if dur < 8: raise RuntimeError('video too short (%.1fs)' % dur)
    return dur

def make_script(job, cfg, log):
    o = job.get('opts') or {}
    secs = int(float(o.get('len', cfg.get('seconds', 38))))
    theme = o.get('theme') or cfg.get('theme') or 'auto'
    theme = None if theme == 'auto' else theme
    voice = o.get('voice') or cfg.get('voice', 'am_michael')
    if job.get('sentences'):
        info = dict(title=job.get('title') or job['prompt'], sentences=job['sentences'], hashtags=[], sources=[], how='your script')
    else:
        info = scriptgen.generate(job['prompt'], secs, cfg, log=lambda *a: say('  ', *a))
    sc = director.direct(info['title'], info['sentences'], voice=voice, theme=theme, speed=float(o.get('speed', cfg.get('speed', 1.0))), sources=info['sources'])
    return sc, info

def process(job, cfg):
    log = open(os.path.join(LOGS, '%s.log' % job['id']), 'a', encoding='utf-8')
    t0 = time.time(); last = None
    try:
        sc, info = make_script(job, cfg, log)
        for attempt, safe in enumerate((False, True)):
            try:
                proj = build_project(job, sc, log, safe=safe)
                vid = render(proj, log, cfg, dict(job.get('opts') or {}, _force2d=safe)); dur = verify(vid); break
            except subprocess.TimeoutExpired: raise RuntimeError('timed out')
            except Exception as ex:
                last = ex; say('   job #%s attempt %d failed: %s' % (job['id'], attempt + 1, ex))
                if attempt == 1: raise
        folder = os.path.join(OUTBOX, '%s_%s' % (now().strftime('%Y-%m-%d_%H%M'), slug(info['title'])))
        os.makedirs(folder, exist_ok=True)
        shutil.copy(vid, os.path.join(folder, 'video.mp4'))
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '1.2', '-i', vid, '-frames:v', '1', '-q:v', '3', os.path.join(folder, 'cover.jpg')])
        tl = []
        for t in (info.get('hashtags') or ['facts']) + ['shorts']:
            if t.lower() not in tl: tl.append(t.lower())
        tags = ' '.join('#' + t for t in tl)
        cap = ' '.join(l['text'] for l in sc['lines'])
        open(os.path.join(folder, 'post.txt'), 'w', encoding='utf-8').write('TITLE:\n%s\n\nDESCRIPTION:\n%s\n\n%s\n\nSOURCE: %s (script by %s)\n' % (info['title'], cap[:300], tags, '; '.join(info['sources']) or '-', info['how']))
        json.dump(sc, open(os.path.join(folder, 'script.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        try:    # asset credits (CC0 / CC-BY models fetched from GitHub) go into post.txt
            cr = json.load(open(os.path.join(proj, 'data', 'credits.json')))
            if cr: open(os.path.join(folder, 'post.txt'), 'a', encoding='utf-8').write('\nCREDITS:\n' + '\n'.join('- %s (%s) %s' % (c['title'], c['licence'][:70], c['source']) for c in cr) + '\n')
        except Exception: pass
        return dict(out=folder, title=info['title'], seconds=round(dur, 1), took=round(time.time() - t0))
    finally: log.close()

# ───────────── report / hello ─────────────
def write_report(st, session_start):
    done = [j for j in st['jobs'] if j['status'] == 'done']; bad = [j for j in st['jobs'] if j['status'] == 'failed']
    pend = [j for j in st['jobs'] if j['status'] in ('pending', 'running')]
    mine = [j for j in done if j.get('finished', '') >= session_start]
    lines = ['Hi! Welcome back.', '', 'Finished videos: %d   (this run: %d)   Failed: %d   Still waiting: %d' % (len(done), len(mine), len(bad), len(pend)), '']
    for j in done[-30:]: lines.append('  OK   %s  (%ss, rendered in %ss)  ->  %s' % (j['title'], j['seconds'], j['took'], j['out']))
    for j in bad[-10:]: lines.append('  FAIL #%s "%s": %s   (log: logs/%s.log)' % (j['id'], j['prompt'][:50], j.get('error', '?'), j['id']))
    lines += ['', 'Everything is in the outbox folder. Open outbox/REPORT.html to see covers.']
    open(os.path.join(ROOT, 'HELLO.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    cards = ''.join('<div class=c><img src="%s/cover.jpg"><b>%s</b><small>%ss</small><a href="%s/video.mp4">play</a></div>' % (html.escape(os.path.basename(j['out'])), html.escape(j['title']), j['seconds'], html.escape(os.path.basename(j['out']))) for j in reversed(done) if os.path.isdir(j.get('out', '')))
    open(os.path.join(OUTBOX, 'REPORT.html'), 'w', encoding='utf-8').write('<meta charset=utf-8><title>Faceless Bot</title><style>body{font:16px system-ui;background:#111;color:#eee;padding:20px}.c{display:inline-block;width:220px;margin:10px;vertical-align:top}img{width:100%%;border-radius:12px}b,small,a{display:block;margin-top:6px}a{color:#FFD43B}</style><h1>Hi! %d videos ready</h1>%s' % (len(done), cards))
    return '\n'.join(lines)

def notify(msg, cfg):
    t = cfg.get('ntfy_topic') or os.environ.get('NTFY_TOPIC')
    if t:
        try: urllib.request.urlopen(urllib.request.Request('https://ntfy.sh/' + t, data=msg.encode(), headers={'Title': 'Faceless Bot'}), timeout=10)
        except Exception: pass

def keep_awake():
    try:
        if platform.system() == 'Windows':
            import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        elif platform.system() == 'Darwin': subprocess.Popen(['caffeinate', '-i', '-w', str(os.getpid())])
    except Exception: pass

# ───────────── main loop ─────────────
def work_one(job, cfg):
    with LOCK:
        job['status'] = 'running'; job['tries'] += 1; save_state(ST)
    say('▶ #%s start: %s' % (job['id'], job['prompt'][:70]))
    try:
        r = process(job, cfg)
        with LOCK: job.update(r, status='done', finished=now().isoformat(timespec='seconds')); job.pop('error', None)
        say('✔ #%s done in %ss -> %s' % (job['id'], r['took'], os.path.basename(r['out'])))
    except Exception as ex:
        with LOCK:
            job['error'] = str(ex)[:300]
            job['status'] = 'pending' if job['tries'] < 2 else 'failed'
            if job['status'] == 'failed': job['finished'] = now().isoformat(timespec='seconds')
        say('✘ #%s %s: %s' % (job['id'], 'will retry' if job['status'] == 'pending' else 'FAILED', ex))
        open(os.path.join(LOGS, 'errors.log'), 'a', encoding='utf-8').write('%s #%s %s\n%s\n' % (now(), job['id'], job['prompt'], traceback.format_exc()))
    with LOCK: save_state(ST)

def main():
    global ST
    args = sys.argv[1:]; cfg = load_cfg(); once = '--once' in args
    ST = load_state()
    if args[:1] == ['add']:
        for t in args[1:]: add_job(ST, prompt=t); print('queued:', t)
        save_state(ST); return
    if args[:1] == ['status']:
        for j in ST['jobs']: print('#%s %-8s %s' % (j['id'], j['status'], j['prompt'][:60]), j.get('out', j.get('error', '')))
        return
    for j in ST['jobs']:
        if j['status'] == 'running': j['status'] = 'pending'            # crashed or rebooted mid-render: redo it
    save_state(ST); keep_awake()
    session_start = now().isoformat(timespec='seconds'); announced = False
    workers = int(cfg.get('workers', 1))
    say('Faceless Bot running. Drop prompts into: %s' % INBOX)
    if not os.path.isdir(os.path.join(SKILL, 'styles', 'auto-cards')): say('ERROR: skill not found at', SKILL); sys.exit(1)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = []
        while True:
            scan_inbox(ST)
            pend = [j for j in ST['jobs'] if j['status'] == 'pending']
            futs = [f for f in futs if not f.done()]
            while pend and len(futs) < workers:
                job = pend.pop(0); job['status'] = 'running'
                futs.append(pool.submit(work_one, job, cfg)); announced = False
            if not futs and not pend:
                if not announced and any(j.get('finished', '') >= session_start for j in ST['jobs']):
                    msg = write_report(ST, session_start); print('\n' + msg + '\n', flush=True); notify('Hi! Your videos are ready.\n' + msg[:300], cfg); announced = True
                if once: return
            time.sleep(4)

if __name__ == '__main__':
    try: main()
    except KeyboardInterrupt: say('stopped')
