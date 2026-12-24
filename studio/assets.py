"""GitHub asset fetcher (runs inside Blender's python and on its own). Pulls CC0 / CC-BY glTF models from public repos,
caches them in ~/.faceless-shorts/assets, checks each model's licence file before using it, and records credits.
Always optional: if a download or licence check fails the caller falls back to the built-in procedural models."""
import os, re, json, urllib.request, urllib.error

CACHE = os.path.expanduser('~/.faceless-shorts/assets'); os.makedirs(CACHE, exist_ok=True)
RAW = 'https://raw.githubusercontent.com/'
KHR = 'KhronosGroup/glTF-Sample-Assets/main/Models/%s/'
CREDITS = []        # (title, licence, source)

ROBOT = dict(path='mrdoob/three.js/dev/examples/models/gltf/RobotExpressive/RobotExpressive.glb', lic='CC0-1.0',
             credit='RobotExpressive by Tomas Laulhe (CC0), modified by Don McCurdy - three.js examples (github.com/mrdoob/three.js)')
# keyword -> Khronos glTF-Sample-Assets model (licence is read from each model's README before it is used)
PROPS = [
    ('Avocado', r'avocado|guacamole|healthy food|fruit'), ('WaterBottle', r'water bottle|bottle|hydrat\w*'), ('AntiqueCamera', r'camera|photograph\w*|photo\b|film\b'),
    ('BoomBox', r'music|radio|boombox|songs?|audio'), ('DamagedHelmet', r'helmet|astronaut|sci-fi|armor'), ('Lantern', r'lantern|candle|oil lamp'),
    ('ToyCar', r'\btoy\b|toy car|racing'), ('Duck', r'duck|rubber duck'), ('SheenChair', r'chair|furniture|office|sitting'), ('SunglassesKhronos', r'sunglasses|glasses'),
    ('ChronographWatch', r'watch|stopwatch|wrist'), ('GlassVaseFlowers', r'flowers?|vase|bouquet'), ('DiffuseTransmissionPlant', r'plants?\b|gardening|houseplant'),
    ('CesiumMilkTruck', r'truck|delivery|lorry'), ('CommercialRefrigerator', r'fridge|refrigerator|frozen'), ('IridescenceLamp', r'lamp|lighting'), ('Corset', r'fashion|clothing|corset'),
    ('MaterialsVariantsShoe', r'sneakers?|shoes?|running shoes'), ('Fox', r'\bfox\b'), ('BarramundiFish', r'\bfish\b|fishing|barramundi'), ('GlamVelvetSofa', r'sofa|couch|living room'),
]
OK_LIC = re.compile(r'CC0|Creative Commons Zero|Creative Commons Attribution 4|Creative Commons Attribution 3|Creative Commons Attribution 2|CC[- ]BY[- ]\d|public domain|apache|MIT licen|unlicense', re.I)
BAD_LIC = re.compile(r'non-?commercial|no ?derivati\w*|NoDerivs|ShareAlike|\bSA\b|\bNC\b|\bND\b|Shared Source|proprietary', re.I)

def _get(url, timeout=60):
    req = urllib.request.Request(url, headers={'User-Agent': 'faceless-bot/1.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r: return r.read()

def download(rel, name=None):
    """download RAW+rel into the cache (once). returns local path or None"""
    dst = os.path.join(CACHE, name or rel.replace('/', '_'))
    if os.path.exists(dst) and os.path.getsize(dst) > 1000: return dst
    try:
        data = _get(RAW + rel); open(dst, 'wb').write(data); return dst
    except Exception as e:
        print('  asset download failed:', rel, e); return None

def robot():
    p = download(ROBOT['path'], 'RobotExpressive.glb')
    if p: CREDITS.append(('RobotExpressive', ROBOT['lic'], ROBOT['credit']))
    return p

def _licence(model):
    f = os.path.join(CACHE, 'lic_%s.json' % model)
    if os.path.exists(f): return json.load(open(f))
    try:
        txt = _get(RAW + (KHR % model) + 'README.md', 20).decode('utf-8', 'replace')
        m = re.search(r'#+\s*(?:Legal|Licen[cs]e\w*)[^\n]*\n(.*?)(?:\n## |<!--|\Z)', txt, re.S | re.I)
        lic = (m.group(1) if m else '').strip()[:400]
        ok = bool(m) and bool(OK_LIC.search(lic)) and not BAD_LIC.search(lic)
    except Exception as e:
        lic, ok = 'unknown (%s)' % e, False
    d = dict(ok=ok, text=lic); json.dump(d, open(f, 'w')); return d

def match_prop(text):
    """returns (model_name, path) for the first prop whose keyword is in the text and whose licence + download are OK"""
    low = (text or '').lower()
    for model, rx in PROPS:
        if re.search(rx, low):
            lic = _licence(model)
            if not lic['ok']: continue
            p = download((KHR % model) + 'glTF-Binary/%s.glb' % model, '%s.glb' % model)
            if p:
                CREDITS.append((model, lic['text'].replace('\n', ' ')[:90], 'KhronosGroup/glTF-Sample-Assets'))
                return model, p
    return None

if __name__ == '__main__':      # python assets.py  -> pre-download everything (run once on a machine with internet)
    print('robot:', robot())
    for m, rx in PROPS:
        l = _licence(m); print(m, 'licence ok' if l['ok'] else 'SKIPPED (%s)' % l['text'][:50])
        if l['ok']: print('   ', download((KHR % m) + 'glTF-Binary/%s.glb' % m, '%s.glb' % m))
