#!/usr/bin/env python3
"""topic storyboard -> Telugu (or other) voice -> timed storyboard -> 3D render -> cloud_out/video/<id>/.   build.py <topic> [--fake-voice]"""
import datetime, json, os, shutil, subprocess, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, 'cloud'), os.path.join(ROOT, 'bot')]
import telugu

def main():
    topic = sys.argv[1]; work = os.path.join(ROOT, 'work', 'explainer-' + topic); os.makedirs(work, exist_ok=True)
    S = json.load(open(os.path.join(HERE, 'topics', topic + '.json'), encoding='utf-8'))
    speak = (lambda t, v, m: (b'\0\0' * int((len(t) / 13 + .5) * 24000), [])) if '--fake-voice' in sys.argv else telugu.say
    audio, t = bytearray(b'\0\0' * 7200), 0.0
    for i, sc in enumerate(S['scenes']):
        pcm, marks = speak(sc['say'], S['voice'], os.path.join(work, 'line.mp3'))
        if marks: pcm = pcm[:int((marks[-1][1] + 0.15) * 24000) * 2]
        start = len(audio) / 48000; audio += pcm; end = len(audio) / 48000; audio += b'\0\0' * int(0.55 * 24000)
        sc['at'] = 0 if i == 0 else round(start - 0.45, 3); sc['line'] = dict(cap=sc['cap'], start=start, end=end)
    audio += b'\0\0' * 36000; S['duration'] = len(audio) / 48000
    for i, sc in enumerate(S['scenes']): sc['until'] = S['scenes'][i + 1]['at'] if i + 1 < len(S['scenes']) else S['duration']
    with wave.open(os.path.join(work, 'narration.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(bytes(audio))
    json.dump(S, open(os.path.join(work, 'storyboard.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('narration %.1fs' % S['duration'], flush=True)
    if '--fake-voice' in sys.argv: return
    now = datetime.datetime.now(datetime.timezone.utc); vid_id = '%s-%s' % (now.strftime('%Y%m%d-%H%M%S'), os.environ.get('GITHUB_RUN_ID', 'local'))
    dest = os.path.join(ROOT, 'cloud_out', 'video', vid_id); os.makedirs(dest); mp4 = os.path.join(dest, 'video.mp4')
    subprocess.run(['node', os.path.join(HERE, 'render.js'), work, mp4], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '2', '-i', mp4, '-frames:v', '1', '-q:v', '3', os.path.join(dest, 'cover.jpg')], check=True)
    full = os.path.join(ROOT, 'cloud_out', 'release'); os.makedirs(full, exist_ok=True); shutil.copy(mp4, os.path.join(full, vid_id + '.mp4'))
    meta = dict(id=vid_id, title=S['title'], seconds=round(S['duration'], 1), by='Promptioo explainer', created=now.isoformat(timespec='seconds'),
                post=S['title'] + '\n\nMoney basics in Telugu. Education only, not financial advice.\n#money #finance #telugu #promptioo #shorts',
                sentences=[s['say'] for s in S['scenes']])
    if os.environ.get('GITHUB_REPOSITORY'): meta['full'] = 'https://github.com/%s/releases/download/video-%s/%s.mp4' % (os.environ['GITHUB_REPOSITORY'], vid_id, vid_id)
    json.dump(meta, open(os.path.join(dest, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__': main()
