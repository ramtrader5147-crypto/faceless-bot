"""Telugu support: script prompt, visual plan and narration (free Microsoft voices via edge-tts).
edge-tts gives the time of every word, so no Whisper is needed. 3D scenes carry no Telugu lettering
(Blender cannot shape it); Telugu appears only in the captions."""
import asyncio, json, os, random, re, subprocess, wave
import director

# code, language name, how to write it, font (for 3D captions), male voice, female voice
LANGS = {n.lower(): (c, n, how, font, (m, f)) for c, n, how, font, m, f in (
    ('te', 'Telugu', 'Telugu script', 'Noto Sans Telugu', 'te-IN-MohanNeural', 'te-IN-ShrutiNeural'),
    ('hi', 'Hindi', 'Devanagari script', 'Noto Sans Devanagari', 'hi-IN-MadhurNeural', 'hi-IN-SwaraNeural'),
    ('ta', 'Tamil', 'Tamil script', 'Noto Sans Tamil', 'ta-IN-ValluvarNeural', 'ta-IN-PallaviNeural'),
    ('kn', 'Kannada', 'Kannada script', 'Noto Sans Kannada', 'kn-IN-GaganNeural', 'kn-IN-SapnaNeural'),
    ('ml', 'Malayalam', 'Malayalam script', 'Noto Sans Malayalam', 'ml-IN-MidhunNeural', 'ml-IN-SobhanaNeural'),
    ('mr', 'Marathi', 'Devanagari script', 'Noto Sans Devanagari', 'mr-IN-ManoharNeural', 'mr-IN-AarohiNeural'),
    ('bn', 'Bengali', 'Bengali script', 'Noto Sans Bengali', 'bn-IN-BashkarNeural', 'bn-IN-TanishaaNeural'),
    ('es', 'Spanish', 'Spanish', 'Noto Sans', 'es-ES-AlvaroNeural', 'es-ES-ElviraNeural'),
    ('fr', 'French', 'French', 'Noto Sans', 'fr-FR-HenriNeural', 'fr-FR-DeniseNeural'))}
ICONS = [name for name, _ in director.ICONS]

def prompt(lang):
    name, how = LANGS[lang][1], LANGS[lang][2]
    return ('You write narration for a faceless YouTube Short in ' + name.upper() + '. Topic: "{topic}".\n'
            'Write {n} short spoken sentences in natural, everyday ' + name + ', in ' + how + ' (about {secs} seconds when read aloud).\n'
            'Sentence 1 is a hook. Then concrete TRUE facts, one idea per sentence, one surprising twist, and a last sentence that loops back to the hook.\n'
            'Write numbers as digits. No emojis or stage directions.\n'
            'For each sentence also pick one picture name from this list: ' + ', '.join(ICONS) + '\n'
            'Return ONLY JSON: {{"title": "short ' + name + ' title", "hashtags": ["tag1","tag2","tag3"], "sentences": ["..."], "icons": ["one name per sentence"]}}')


def plan(title, sentences, icons, voice, theme=None, code='te'):
    lines, last = [], None
    for i, s in enumerate(sentences):
        s = re.sub(r'\s+', ' ', s.replace('*', '').replace('|', ' ')).strip()
        ic = icons[i] if i < len(icons) and icons[i] in ICONS else director.FALLBACK_ICONS[i % len(director.FALLBACK_ICONS)]
        if ic == last: ic = director.FALLBACK_ICONS[(i + 1) % len(director.FALLBACK_ICONS)]
        last = ic
        num = director.parse_number(s)
        if i == 0: vis = dict(t='hero', mood='shock', hit='', label='')
        elif i == len(sentences) - 1: vis = dict(t='hero', mood='wave', hit='', label='')
        elif num and (num.get('value') is not None or num.get('text')): vis = dict(num, t='big', label='', icon=ic)
        else: vis = dict(t='icon', icon=ic, label='', hit='')
        w = s.split()
        caps = ' | '.join(' '.join(w[k:k + 2]) for k in range(0, len(w), 2))
        lines.append(dict(text=s, caps=caps, vis=vis))
    return dict(title=title, language=code, voice=voice, speed=1.0, lead=0.4, outro=0.9, gap=0.28, music='bed',
                theme=theme or random.choice(['pop', 'noir', 'sunset']), sources=[], lines=lines)


async def _say(text, voice, path):
    import edge_tts
    marks = []
    with open(path, 'wb') as f:
        async for c in edge_tts.Communicate(text, voice, boundary='WordBoundary').stream():
            if c['type'] == 'audio': f.write(c['data'])
            elif c['type'] == 'WordBoundary': marks.append((c['offset'] / 1e7, (c['offset'] + c['duration']) / 1e7))
    return marks


def say(text, voice, mp3):
    """-> (16-bit mono 24 kHz samples as bytes, [(start, end) per spoken word])"""
    for attempt in range(4):
        try:
            marks = asyncio.run(_say(text, voice, mp3)); break
        except Exception:
            if attempt == 3: raise
            import time; time.sleep(5 * (attempt + 1))
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp3, '-ac', '1', '-ar', '24000', '-f', 's16le', '-'], capture_output=True, check=True).stdout
    return pcm, marks


def word_times(tokens, marks, length):
    """one (start, end) per script word; share the spoken span by word length if the counts differ"""
    if len(marks) == len(tokens): return marks
    lo, hi = (marks[0][0], marks[-1][1]) if marks else (0.0, length)
    total = sum(len(t) for t in tokens); out, c = [], lo
    for t in tokens:
        d = (hi - lo) * len(t) / total; out.append((c, c + d * 0.95)); c += d
    return out


def voice(proj, speak=say):
    """script.json -> data/narration.wav, data/lines.json, data/words.json"""
    S = json.load(open(os.path.join(proj, 'script.json'), encoding='utf-8'))
    data = os.path.join(proj, 'data'); os.makedirs(data, exist_ok=True)
    silence = lambda sec: b'\0\0' * int(sec * 24000)
    audio = bytearray(silence(S.get('lead', 0.4))); lines, words = [], []
    for i, ln in enumerate(S['lines']):
        pcm, marks = speak(ln['text'], S['voice'], os.path.join(data, 'line.mp3'))
        if marks: pcm = pcm[:int((marks[-1][1] + 0.15) * 24000) * 2]      # drop the long tail of silence
        t0, length = len(audio) / 48000, len(pcm) / 48000
        tokens = ln['text'].split()
        for w, (s, e) in zip(tokens, word_times(tokens, marks, length)):
            words.append(dict(w=w, line=i, s=round(t0 + s, 3), e=round(t0 + e, 3)))
        lines.append(dict(i=i, text=ln['text'], start=round(t0, 3), end=round(t0 + length, 3)))
        audio += pcm + silence(S.get('gap', 0.28))
    audio += silence(S.get('outro', 0.9))
    with wave.open(os.path.join(data, 'narration.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(bytes(audio))
    json.dump(dict(duration=round(len(audio) / 48000, 3), voice=S['voice'], lines=lines), open(os.path.join(data, 'lines.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(words, open(os.path.join(data, 'words.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('Narration: %.1fs, %d words, voice %s' % (len(audio) / 48000, len(words), S['voice']))
