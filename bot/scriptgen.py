"""Script writer for the bot. Order: your own script -> free LLM (Ollama / Groq / Gemini free tier, OpenAI-compatible) -> Wikipedia facts.
Nothing here touches Claude or any paid token."""
import json, re, urllib.request, urllib.parse, urllib.error

UA = {'User-Agent': 'faceless-bot/1.0 (personal video bot)'}

def _http(url, data=None, headers=None, timeout=60):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')

# ───────────── LLM (any OpenAI-compatible endpoint) ─────────────
def detect_llm(cfg):
    """config.json "llm" > env LLM_BASE_URL/LLM_API_KEY/LLM_MODEL > local Ollama > None"""
    c = dict(cfg.get('llm') or {})
    import os
    c.setdefault('base_url', os.environ.get('LLM_BASE_URL', '')); c.setdefault('api_key', os.environ.get('LLM_API_KEY', '')); c.setdefault('model', os.environ.get('LLM_MODEL', ''))
    for k in ('base_url', 'api_key', 'model'):
        if not c.get(k): c[k] = os.environ.get('LLM_' + k.upper(), '')
    if c['base_url'] and c['model']: return c
    try:  # Ollama on this PC
        tags = json.loads(_http('http://127.0.0.1:11434/api/tags', timeout=3))
        names = [m['name'] for m in tags.get('models', [])]
        pref = [n for n in names if any(x in n for x in ('llama3', 'qwen', 'gemma', 'mistral', 'phi'))] or names
        if pref: return dict(base_url='http://127.0.0.1:11434/v1', api_key='ollama', model=c['model'] or pref[0])
    except Exception: pass
    return None

PROMPT = """You write narration for a faceless YouTube Short / TikTok / Reel. Topic: "{topic}".
Write {n} short spoken sentences (about {words} words in total, {secs} seconds when read aloud).
Rules:
- Sentence 1 is a hook: a surprising question or claim that makes people stay.
- Then escalating, concrete, TRUE facts (numbers, years, names, comparisons). One idea per sentence, conversational like telling a friend.
- Include one myth-bust or surprising twist ("but", "actually"), and a punchy last sentence that loops back to the hook.
- No emojis, no hashtags, no stage directions, no lists. Write numbers as digits (e.g. 24 hours, 30%, 1969).
Return ONLY JSON: {{"title": "short catchy title", "hashtags": ["tag1","tag2","tag3","tag4"], "sentences": ["...", "..."]}}"""

def llm_script(topic, seconds, llm, log=print, prompt=None):
    words = int(seconds * 2.6); n = max(6, min(70, round(words / 12)))
    body = json.dumps(dict(model=llm['model'], temperature=0.8, messages=[{'role': 'user', 'content': (prompt or PROMPT).format(topic=topic, n=n, words=words, secs=seconds)}],
                           response_format={'type': 'json_object'} if 'ollama' not in llm['base_url'] and '11434' not in llm['base_url'] else None)).encode()
    body = json.dumps({k: v for k, v in json.loads(body).items() if v is not None}).encode()
    url, head = llm['base_url'].rstrip('/') + '/chat/completions', {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + (llm.get('api_key') or 'x')}
    txt = None
    for attempt in range(3):                        # free models sometimes answer with nothing
        try: out = _http(url, body, head, timeout=300)
        except urllib.error.HTTPError as ex:        # some free models reject response_format: retry without it
            if ex.code != 400: raise
            body = json.dumps({k: v for k, v in json.loads(body).items() if k != 'response_format'}).encode()
            out = _http(url, body, head, timeout=300)
        try: txt = json.loads(out)['choices'][0]['message']['content']
        except (ValueError, KeyError, IndexError, TypeError): txt = None
        if txt: break
        log('The AI returned an empty answer, trying again (%d of 3)' % (attempt + 1))
    if not txt: raise ValueError('the AI returned an empty answer 3 times')
    m = re.search(r"\{.*\}", txt, re.S)
    j = json.loads(m.group(0) if m else txt)
    sents = [s.strip() for s in j['sentences'] if isinstance(s, str) and len(s.split()) >= 3]
    if len(sents) < 4: raise ValueError('LLM returned too few sentences')
    return dict(title=str(j.get('title') or topic)[:90], sentences=sents, icons=j.get('icons') or [], hashtags=[str(h).lstrip('#') for h in j.get('hashtags', [])][:6], sources=['LLM: ' + llm['model']])

# ───────────── Wikipedia facts (no key, no LLM) ─────────────
LEAD = re.compile(r"^(what happens (if|when) (you |we |i )?|what is |what are |what was |who was |who is |why (do|does|did|is|are) |how (do|does|did) |the (history|story|truth) (of|about) |history of |facts about |tell me about |explain |all about )", re.I)

def wiki_script(topic, seconds, log=print, text=None, title=None):
    q = LEAD.sub('', topic).strip(' ?.!') or topic
    if text is None:
        s = json.loads(_http('https://en.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=1&srsearch=' + urllib.parse.quote(q)))
        hits = s['query']['search']
        if not hits: raise ValueError('no Wikipedia page for "%s"' % q)
        title = hits[0]['title']
        e = json.loads(_http('https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&format=json&redirects=1&titles=' + urllib.parse.quote(title)))
        page = next(iter(e['query']['pages'].values())); text = page.get('extract', '')
    text = re.sub(r"==+[^=]+==+", " ", text); text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\((?:[^()]|\([^()]*\))*\)", "", text)               # drop (pronunciations, dates in brackets)
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text) if 5 <= len(x.split()) <= 28]
    sents = [x for x in sents if not re.search(r"\b(see also|references|retrieved|ISBN|http)\b", x, re.I)]
    budget = int(seconds * 2.6) - 24
    def score(i, x):
        sc = 3 if re.search(r"\d", x) else 0
        sc += 2 if re.search(r"\b(first|largest|smallest|oldest|most|only|never|million|billion|fastest|record)\b", x, re.I) else 0
        sc += 2 if i < 3 else 0
        return sc - len(x.split()) / 20
    ranked = sorted(range(len(sents)), key=lambda i: -score(i, sents[i]))
    pick, used = [], 0
    for i in ranked:
        w = len(sents[i].split())
        if used + w > budget: continue
        pick.append(i); used += w
        if used > budget - 8: break
    pick.sort()
    if len(pick) < 3: raise ValueError('not enough facts found for "%s"' % q)
    name = title or q.title()
    out = ['Here is something you probably did not know about %s.' % name] + [sents[i] for i in pick] + ['Follow for more facts like this.']
    return dict(title=name, sentences=out, hashtags=[re.sub(r"\W", "", w.lower()) for w in name.split()][:3] + ['facts', 'shorts'], sources=['Wikipedia: ' + name])

def generate(topic, seconds, cfg, log=print):
    """returns dict(title, sentences, hashtags, sources, how)"""
    errs = []
    llm = detect_llm(cfg)
    if llm:
        for attempt in range(2):
            try:
                r = llm_script(topic, seconds, llm, log); r['how'] = 'llm:' + llm['model']; return r
            except Exception as ex: errs.append('llm: %s' % ex); log('  llm failed (%s)' % ex)
    else: log('  no LLM found (install Ollama or set llm in config.json for better scripts) - using Wikipedia')
    try:
        r = wiki_script(topic, seconds, log); r['how'] = 'wikipedia'; return r
    except Exception as ex: errs.append('wiki: %s' % ex)
    raise RuntimeError('could not write a script: ' + '; '.join(errs))
