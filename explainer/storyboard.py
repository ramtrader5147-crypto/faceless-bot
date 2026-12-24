"""Topic (or ready script) -> explainer storyboard, planned by any AI key.  Every field is checked, so a weak answer still renders."""
import json, re, urllib.request
import run, scriptgen, telugu

SETS = ('presenter', 'objects', 'compare', 'process', 'columns')
PROPS = 'money house tree factory earth sun planet blackhole rocket water heart brain bulb phone laptop book car food farm shop trophy lock clock'.split()

def ask(prompt):
    """first provider with a key that returns JSON"""
    choice = run.env('AI_PROVIDER', 'auto'); names = list(run.PROVIDERS)
    if choice in names: names = [choice] + [n for n in names if n != choice]
    for name in names:
        secret, base, model = run.PROVIDERS[name]; key = run.env(secret)
        if not key: continue
        for attempt in range(2):
            try:
                model = model or run.pick_model(base, key)
                body = dict(model=model, temperature=0.7, messages=[{'role': 'user', 'content': prompt}])
                head = {**scriptgen.UA, 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key}
                with urllib.request.urlopen(urllib.request.Request(base + '/chat/completions', json.dumps(body).encode(), head), timeout=300) as r:
                    txt = json.load(r)['choices'][0]['message']['content']
                j = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
                if len(j['scenes']) >= (1 if attempt else 3): return j, name
            except Exception as ex:
                run.warn('%s failed: %s' % (name, str(ex)[:160]))
    return None, ''

def prompt_for(topic, seconds, language, script):
    lang = language.capitalize()
    cap = ('the same words written in English letters (for Telugu this is "Tenglish")' if language != 'english' else 'the same as "say"')
    task = ('Use exactly these sentences, in order, as the "say" lines (do not rewrite them):\n%s\n' % script) if script else \
           'Write about %d scenes, about %d seconds of speech in total. Scene 1 is a hook, the last scene is a short recap. Only TRUE, checkable facts; no get-rich or health promises.\n' % (max(5, min(34, round(seconds / 8))), seconds)
    return ('You plan an animated 3D explainer video (vertical short) about: "%s".\n%s'
            'Spoken language: %s, in its own script. One or two short sentences per scene.\n'
            'For each scene choose what is SHOWN so a viewer understands it without sound:\n'
            '- set: "objects" (1-3 things side by side), "presenter" (a person explaining one thing), "compare" (two things), "process" (3-4 steps), "columns" (3 amounts).\n'
            '- props: names only from this list: %s\n'
            '- labels: short English labels (max 16 characters) matching the props or steps\n'
            '- values: 3 numbers, only for "columns"\n'
            '- card: the on-screen summary. One of {"type":"title","head":"..","value":"..","sub":".."}, {"type":"stat","head":"..","value":"number or 2 words","sub":".."}, '
            '{"type":"list","head":"..","rows":[["name","value"],..3]}, {"type":"flow","head":"..","steps":[["1","word"],..3]}. Card text in simple English.\n'
            'Return ONLY JSON: {"title":"short title","scenes":[{"say":"..","cap":"%s","set":"..","props":[".."],"labels":[".."],"values":[1,2,3],"card":{..}}]}'
            % (topic, task, lang, ', '.join(PROPS), cap))

def text(v, n=60): return re.sub(r'\s+', ' ', str(v if v is not None else '')).strip()[:n]

def card(c, i, title):
    c = c if isinstance(c, dict) else {}
    head = text(c.get('head'), 46) or title[:46]
    if c.get('type') == 'list':
        rows = [[text(r[0], 22), text(r[1], 14) if len(r) > 1 else ''] for r in c.get('rows', []) if isinstance(r, list) and r][:3]
        if rows: return dict(type='list', head=head, rows=rows)
    if c.get('type') == 'flow':
        steps = [[text(s[0], 3), text(s[-1], 14)] for s in c.get('steps', []) if isinstance(s, list) and s][:4]
        if len(steps) > 1: return dict(type='flow', head=head, steps=steps)
    value = text(c.get('value'), 24)
    if value: return dict(type='title' if i == 0 else 'stat', head=head, value=value, sub=text(c.get('sub'), 48))
    return None

def scene(s, i, title):
    say = text(s.get('say'), 320)
    props = [p for p in (s.get('props') or []) if p in PROPS][:3]
    kind = s.get('set') if s.get('set') in SETS else ('presenter' if i % 3 == 0 else 'objects')
    labels = [text(l, 16) for l in (s.get('labels') or []) if text(l)][:4]
    if kind == 'process' and len(labels) < 3: kind = 'presenter'
    values = []
    for v in (s.get('values') or [])[:3]:
        try: values.append(abs(float(v)))
        except (TypeError, ValueError): values.append(1.0)
    return dict(set=kind, say=say, cap=text(s.get('cap'), 320) or say, props=props or [PROPS[i % len(PROPS)] if kind != 'presenter' else 'bulb'],
                labels=labels, values=values, card=card(s.get('card'), i, title))

def make(topic, seconds, language, script=''):
    lines = [x.strip() for x in re.split(r'(?<=[.!?।॥])\s+|\n+', script) if x.strip()]
    j, by = ask(prompt_for(topic or lines[0][:80], seconds, language, '\n'.join(lines)))
    if j is None:
        if not lines: raise SystemExit('No AI could plan the video. Check the AI key secrets, or paste your own script.')
        j, by = dict(title=topic or lines[0][:60], scenes=[dict(say=l) for l in lines]), 'your script'
    title = text(j.get('title'), 70) or topic[:70]
    raw = j['scenes']
    if lines:       # the pasted words always win over whatever the AI returned
        raw = [dict(raw[i] if i < len(raw) and isinstance(raw[i], dict) else {}, say=l) for i, l in enumerate(lines)]
        for s, l in zip(raw, lines):
            if language == 'english': s['cap'] = l
    scenes = [scene(s, i, title) for i, s in enumerate(raw) if isinstance(s, dict) and text(s.get('say'))][:40]
    if not scenes: raise SystemExit('The script is empty.')
    return dict(title=title, scenes=scenes), by
