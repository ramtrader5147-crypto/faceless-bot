"""Auto director: turns plain narration lines into a full script.json (voice text, captions, visual plan).
Pure rules, no AI and no tokens. Input: list of sentences/cut-lines. Output: dict ready for script.json."""
import re, random

STOP = set("""a an the and or but if then than so to of in on at by for with from as is are was were be been being it its it's this that these those
you your yours we our they their them he she his her i me my do does did done have has had having will would can could should may might must not no
just very really also too up down out over into about after before more most much many some any all each every one two three there here what when where
which who whom how why because while until again once only own same such s t don't doesn't didn't isn't aren't can't won't here's that's there's what's you're they're we're it's let's i'm you've they've we've who's he's she's how's""".split())

ICONS = [
 ('clock', r'time|hours?|minutes?|seconds?|clock|wait|late|soon|fast|quickly|speed|slow|ancient|ages?|forever|moment'),
 ('calendar', r'days?|weeks?|months?|years?|decades?|centur(?:y|ies)|date|calendar|daily|annual|season|schedule'),
 ('heart', r'heart|love|health|healthy|blood|pulse|alive|life|cardio|beat|romance|kind|care'),
 ('brain', r'brain|mind|think|thought|memory|smart|intelligen\w*|learn\w*|genius|psycholog\w*|focus|mental|conscious\w*'),
 ('moon', r'sleep\w*|night|dream\w*|dark|moon|tired|bed|insomnia|nap'),
 ('sun', r'sun|sunlight|bright|summer|warm|daylight|solar|sunny|morning'),
 ('fire', r'fire|burn\w*|flame|calories|hot|explo\w*|heat|lava|blaze'),
 ('drop', r'water|rain|drink\w*|liquid|sweat|ocean|sea|river|tears?|wet|flood|swim\w*|hydrat\w*'),
 ('bolt', r'electric\w*|power\w*|energy|lightning|battery|shock\w*|volt\w*|charge\w*|current'),
 ('globe', r'world|earth|global\w*|countr\w*|planet|nations?|international|continent\w*|everywhere|geograph\w*'),
 ('money', r'money|cost\w*|price\w*|dollars?|cash|rich|pay|paid|billion\w*|million\w*|wealth\w*|buy|sell\w*|trade|profit\w*|market|econom\w*|tax\w*|bank\w*|invest\w*|salary|expensive|cheap'),
 ('lock', r'secret\w*|secur\w*|password\w*|hidden|private|privacy|hack\w*|crypto\w*|encrypt\w*|locked|safe'),
 ('star', r'famous|best|star|greatest|legend\w*|top|celebrit\w*|icon\w*|popular|favorite|amazing'),
 ('rocket', r'space|launch\w*|rocket\w*|mars|nasa|orbit|astronaut\w*|startup\w*|galaxy|universe|satellite\w*'),
 ('leaf', r'plants?|trees?|nature|green|forest\w*|environment\w*|climate|garden\w*|grow\w*|animals?|wildlife|organic'),
 ('bulb', r'idea\w*|invent\w*|discover\w*|clever|trick\w*|innovat\w*|creative|tips?|solution\w*|curious|realize\w*'),
 ('eye', r'see|seen|look\w*|watch\w*|vision|eyes?|camera\w*|spy|spies|visible|notice\w*|stare\w*'),
 ('house', r'home|house|room|building\w*|city|cities|street|village|neighborhood|apartment'),
 ('car', r'cars?|drive\w*|driving|road\w*|traffic|vehicle\w*|engine\w*|highway|truck|transport\w*'),
 ('phone', r'phone\w*|app|apps|screen\w*|social|internet|online|digital|website\w*|computer\w*|tech\w*|software|video\w*|robot\w*|ai'),
 ('trophy', r'win|won|winner\w*|champion\w*|record\w*|gold|medal\w*|prize\w*|victory|sports?|olympic\w*|compet\w*'),
 ('book', r'books?|read\w*|history|histor\w*|study|school|story|stories|written|law|laws|education|teach\w*|language\w*|knowledge|library'),
 ('shield', r'protect\w*|defen[cs]e\w*|war|army|guard\w*|soldier\w*|battle\w*|police|military|armor|security'),
 ('magnifier', r'search\w*|find|found|investigat\w*|clue\w*|mystery|mysteries|detective\w*|research\w*|evidence|unsolved|missing|solve\w*|case'),
 ('chart', r'grow\w*|increase\w*|rise|rising|rose|percent|stock\w*|sales|rate|rates|trend\w*|doubl\w*|average|statistic\w*|data|numbers'),
 ('people', r'people|humans?|crowd\w*|population|everyone|friends?|team\w*|family|families|society|community|public|children|kids|workers'),
 ('apple', r'eat\w*|food\w*|fruit\w*|diet\w*|hungry|meal\w*|sugar|cook\w*|taste\w*|coffee|vitamin\w*|snack\w*|nutrition'),
 ('cloud', r'cloud\w*|weather|storm\w*|sky|wind|snow|temperature|tornado|hurricane|fog|atmosphere'),
]
FALLBACK_ICONS = ['bulb', 'star', 'globe', 'magnifier', 'rocket', 'question']
BODY = re.compile(r"\b(body|bodies|blood|stomach|organs?|muscles?|bones?|cells?|lungs?|skin|gut|digest\w*|intestine\w*|veins?|immune|bacteria|hormones?|spine|skeleton|liver|kidneys?)\b", re.I)
MYTH = re.compile(r"\b(myth|myths|false|wrong|not true|isn't true|never|nobody|no one|nope|lie|lies|fake|misconception|debunk\w*|untrue|doesn't|don't|can't|cannot|won't)\b", re.I)
FACT = re.compile(r"\b(fact|truth|true|proven|proved|confirm\w*|science says|scientists|studies show|research shows|actually|really)\b", re.I)
WARN = re.compile(r"\b(danger\w*|deadly|risk\w*|warning|careful|toxic|trouble|harm\w*|kill\w*|poison\w*|threat\w*|disaster|fatal|but if|however|beware|worst|scary|terrifying)\b", re.I)
COMPARE = re.compile(r"\b(more than|less than|than|versus|vs|compared|times|bigger|higher|lower|faster|slower|larger|smaller|outnumber\w*|double|triple)\b", re.I)
NUM = re.compile(r"(?<![\w.])(\$?)(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?:\s*(%|percent\b|million\b|billion\b|trillion\b|thousand\b|k\b|x\b))?", re.I)

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
ORD = {1: 'first', 2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth', 6: 'sixth', 7: 'seventh', 8: 'eighth', 9: 'ninth', 10: 'tenth', 11: 'eleventh', 12: 'twelfth', 20: 'twentieth', 21: 'twenty-first', 30: 'thirtieth'}

def _below1000(n):
    out = []
    if n >= 100: out.append(ONES[n // 100] + ' hundred'); n %= 100
    if n >= 20: out.append(TENS[n // 10] + ('-' + ONES[n % 10] if n % 10 else '')); n = 0
    if n or not out: out.append(ONES[n]) if n else None
    return ' '.join(out)

def num_words(n):
    n = int(n)
    if n == 0: return 'zero'
    parts = []
    for div, name in ((10**9, 'billion'), (10**6, 'million'), (1000, 'thousand')):
        if n >= div: parts.append(_below1000(n // div) + ' ' + name); n %= div
    if n: parts.append(_below1000(n))
    return ' '.join(parts)

def year_words(n):
    if 2000 <= n <= 2009: return 'two thousand' + (' ' + ONES[n - 2000] if n > 2000 else '')
    a, b = divmod(n, 100)
    return num_words(a) + (' ' + ('oh ' + ONES[b] if b < 10 else num_words(b)) if b else ' hundred')

def speak(text):
    """digits -> words, symbols -> words, so the voice reads it right (and captions match what is said)"""
    t = re.sub(r"\([^)]*\)", "", text)
    t = re.sub(r"\[[^\]]*\]", "", t).replace('&', ' and ').replace('—', ', ').replace(' - ', ', ').replace('…', '...')
    t = re.sub(r"\b(\d{1,2})(st|nd|rd|th)\b", lambda m: ORD.get(int(m.group(1)), num_words(m.group(1)) + 'th'), t)
    def rep(m):
        cur, raw, unit = m.group(1), m.group(2).replace(',', ''), (m.group(3) or '').lower()
        try: val = float(raw)
        except ValueError: return m.group(0)
        if not unit and not cur and '.' not in raw and 1100 <= val <= 2099: return year_words(int(val))
        words = (num_words(val) if val == int(val) else num_words(int(val)) + ' point ' + ' '.join(ONES[int(c)] for c in raw.split('.')[1]))
        if unit in ('%', 'percent'): return words + ' percent'
        if unit in ('million', 'billion', 'trillion', 'thousand'): words += ' ' + unit
        if unit == 'k': words += ' thousand'
        if unit == 'x': words += ' times'
        if cur and unit not in ('million','billion','trillion','thousand','k'): words += ' dollars'
        elif cur: words += ' dollars'
        return words
    t = NUM.sub(rep, t)
    return re.sub(r"\s+", " ", t).replace(' ,', ',').strip()

def words_of(s): return re.findall(r"[A-Za-z][A-Za-z'’-]*", s)
def content_words(s): return [w for w in words_of(s) if w.lower() not in STOP and len(w) > 2]

def key_phrase(s, n=3):
    cw = content_words(s)
    if not cw: return ' '.join(words_of(s)[:n]).upper()
    best = sorted(range(len(cw)), key=lambda i: -len(cw[i]))[:n]
    return ' '.join(cw[i] for i in sorted(best)).upper()

def pick_icon(s, avoid=()):
    low = s.lower()
    found = []
    for name, rx in ICONS:
        m = re.search(r"\b(?:%s)\b" % rx, low)
        if m: found.append((m.start(), name))
    for _, name in sorted(found):
        if name not in avoid: return name
    return None

def parse_number(s):
    m = NUM.search(s)
    if not m: return None
    cur, raw, unit = m.group(1), m.group(2).replace(',', ''), (m.group(3) or '').lower()
    try: val = float(raw)
    except ValueError: return None
    after = s[m.end():].strip().split()
    label = re.sub(r"[^A-Za-z]", "", after[0]).upper() if after else ''
    if label.lower() in STOP: label = ''
    is_year = not unit and not cur and '.' not in raw and 1100 <= val <= 2099
    d = dict(value=val, dec=1 if '.' in raw else 0, hit=m.group(2).replace(',', ''))
    if is_year: d.update(text=str(int(val)), value=None, label=label if label in ('', ) else '')
    if cur: d['pre'] = '$'
    if unit in ('%', 'percent'): d.update(suf='%', ring=val)
    elif unit in ('million', 'billion', 'trillion'): d['suf'] = {'million': 'M', 'billion': 'B', 'trillion': 'T'}[unit]
    elif unit == 'thousand': d['suf'] = 'K'
    elif unit == 'k': d['suf'] = 'K'
    elif unit == 'x': d['suf'] = 'X'
    if 'label' not in d or not d['label']: d['label'] = label if unit not in ('%', 'percent') or label else ''
    if d['label'] in ('PERCENT', 'OF'): d['label'] = ''
    return d

def hit_word(spoken_line, phrase):
    ws = [w for w in words_of(spoken_line) if w.lower() not in STOP]
    for w in phrase.split():
        for s in ws:
            if s.lower().startswith(w.lower()[:5]): return s
    return ws[0] if ws else (words_of(spoken_line) or [''])[0]

def numbers_in(s):
    out = []
    for m in NUM.finditer(s):
        try: out.append((float(m.group(2).replace(',', '')), m))
        except ValueError: pass
    return out

def plan_line(i, n, raw, spoken, prev, state):
    """choose the visual for one line"""
    first, last = i == 0, i == n - 1
    avoid = {prev} if prev else set()
    low = raw.lower()
    cands = []
    if first: return dict(t='hero', mood='shock', hit=hit_word(spoken, key_phrase(spoken)), label=''), 'hero'
    if last: return dict(t='hero', mood='point' if '!' in raw or len(raw) < 60 else 'wave', hit=(words_of(spoken) or [''])[-1], label=''), 'hero'
    nums = numbers_in(raw)
    pn = parse_number(raw)
    if len(nums) >= 2 and COMPARE.search(raw) and 'bars' not in avoid:
        its = []
        for k, (val, m) in enumerate(nums[:4]):
            ctx_words = [w for w in words_of(raw[max(0, m.start() - 40):m.start()]) if w.lower() not in STOP][-1:]
            aft = [w for w in words_of(raw[m.end():m.end() + 30]) if w.lower() not in STOP][:1]
            its.append(dict(label=(aft or ctx_words or ['#%d' % (k + 1)])[0], value=val))
        if len({round(x['value'], 6) for x in its}) > 1:
            suf = '%' if '%' in raw else ''
            return dict(t='bars', items=its, suf=suf, pre='$' if '$' in raw else '', hit=str(int(nums[0][0])) if nums[0][0] == int(nums[0][0]) else ''), 'bars'
    if pn and 'big' not in avoid and (pn.get('value') is not None or pn.get('text')): 
        pn['t'] = 'big'; pn['icon'] = pick_icon(raw) or None
        return pn, 'big'
    if MYTH.search(raw) and 'myth' not in avoid and state['myth'] < 3:
        state['myth'] += 1
        kp = key_phrase(re.sub(r"\b(myth|myths|fact|false|true|truth)\b", '', spoken, flags=re.I), 3)
        return dict(t='myth', kind='myth', text=kp, hit=hit_word(spoken, kp)), 'myth'
    if WARN.search(raw) and 'warn' not in avoid and state['warn'] < 2:
        state['warn'] += 1
        return dict(t='warn', label=key_phrase(spoken, 2), hit=hit_word(spoken, key_phrase(spoken))), 'warn'
    if FACT.search(raw) and 'myth' not in avoid and state['fact'] < 2:
        state['fact'] += 1
        return dict(t='myth', kind='fact', text=key_phrase(spoken, 3), hit=hit_word(spoken, key_phrase(spoken))), 'myth'
    if BODY.search(raw) and re.search(r"\b(your|you|human|humans|our|we|people|person)\b", raw, re.I) and 'xray' not in avoid and state['xray'] < 1:
        state['xray'] += 1
        return dict(t='xray', label=key_phrase(spoken, 2), hit=hit_word(spoken, key_phrase(spoken))), 'xray'
    if raw.strip().endswith('?') and 'hero' not in avoid and state['think'] < 1:
        state['think'] += 1
        return dict(t='hero', mood='think', label=key_phrase(spoken, 2), hit=hit_word(spoken, key_phrase(spoken))), 'hero'
    ic = pick_icon(raw, avoid=state['recent'])
    if ic and 'icon' not in avoid:
        return dict(t='icon', icon=ic, label=key_phrase(spoken, 2), hit=hit_word(spoken, key_phrase(spoken))), 'icon'
    ic2 = pick_icon(raw)
    return dict(t='quote', text=key_phrase(spoken, 3), icon=ic2, hit=hit_word(spoken, key_phrase(spoken))), 'quote'

def make_caps(spoken):
    ws = spoken.replace(',', '').replace(';', '').split()
    if not ws: return ''
    chunks, i = [], 0
    while i < len(ws):
        rem = len(ws) - i
        k = 2 if rem == 4 else min(3, rem)
        # break early at sentence-ish punctuation
        for j in range(1, k):
            if ws[i + j - 1][-1:] in '.?!': k = j; break
        chunks.append(ws[i:i + k]); i += k
    def score(w):
        c = re.sub(r"[^A-Za-z]", "", w)
        return len(c) + (3 if w.lower() in ONES or w.lower() in TENS else 0) - (5 if c.lower() in STOP else 0)
    out = []
    for c in chunks:
        up = [w.upper() for w in c]; k = max(range(len(c)), key=lambda j: score(c[j]))
        out.append(' '.join(('*' + w if j == k else w) for j, w in enumerate(up)))
    return ' | '.join(out)

WEAK_END = set("a an the its his her their our your my of to in on at by for with from and or but so as is are was were be it that this which who".split())
CONJ = set('and but so because which where when while that or'.split())
BREAKERS = set("and but so because which where when while that as with for from into of to in on at by".split())

def best_split(pw):
    """index k to split pw into pw[:k] / pw[k:] near the middle, at a natural break, never leaving a weak word dangling"""
    n, mid = len(pw), len(pw) // 2
    ok = lambda k: pw[k - 1].lower().strip(',;.') not in WEAK_END
    conj = [k for k in range(3, n - 2) if pw[k].lower().strip(',;') in CONJ and ok(k)]
    if conj and min(abs(k - mid) for k in conj) <= 4: return min(conj, key=lambda k: abs(k - mid))
    cand = [k for k in range(3, n - 2) if pw[k].lower().strip(',;') in BREAKERS and ok(k)]
    if cand: return min(cand, key=lambda k: abs(k - mid))
    k = mid
    while k < n - 3 and pw[k - 1].lower().strip(',;.') in WEAK_END: k += 1
    return k

def split_cutlines(sentence, max_words=9):
    """a sentence -> 1-3 cut-lines at commas / conjunctions (the voice still reads the sentence in one pass)"""
    ws = sentence.strip().split()
    if len(ws) <= max_words + 3: return [' '.join(ws)]
    parts, cur = [], []
    for k, w in enumerate(ws):
        cur.append(w)
        if len(cur) >= 4 and w.endswith((',', ';')) and len(ws) - k - 1 >= 3:
            parts.append(' '.join(cur)); cur = []
    if cur: parts.append(' '.join(cur))
    out = []
    for p in parts:
        pw = p.split()
        if len(pw) > max_words + 3:
            k = best_split(pw); out += [' '.join(pw[:k]), ' '.join(pw[k:])]
        else: out.append(p)
    return [o if k == len(out) - 1 or o.endswith((',', ';')) else o + ',' for k, o in enumerate(out)]

def direct(title, sentences, voice='am_michael', theme=None, speed=1.0, sources=None, music='bed'):
    cut = []
    for s in sentences:
        cut += split_cutlines(s)
    n = len(cut)
    lines, prev, state = [], None, dict(myth=0, warn=0, fact=0, xray=0, think=0, recent=[])
    for i, raw in enumerate(cut):
        spoken = speak(raw)
        vis, kind = plan_line(i, n, raw, spoken, prev, state)
        if kind == 'icon': state['recent'] = (state['recent'] + [vis['icon']])[-3:]
        prev = kind
        ln = dict(text=spoken, caps=make_caps(spoken), vis=vis)
        wc = len(spoken.split())
        if wc >= 15 and 0 < i < n - 1:  # long line: a second visual halfway
            half = ' '.join(raw.split()[len(raw.split()) * 55 // 100:])
            ic = pick_icon(half, avoid={vis.get('icon')})
            sp = speak(half)
            ln['vis2'] = dict(t='quote', text=key_phrase(sp, 3), icon=ic, hit=hit_word(sp, key_phrase(sp)))
        lines.append(ln)
    return dict(title=title, voice=voice, speed=speed, lead=0.4, outro=0.9, gap=0.28, music=music, theme=theme or random.choice(['pop', 'noir', 'sunset']),
                sources=sources or [], lines=lines)
