#!/usr/bin/env python3
"""Send the 3D frame rendering to Kaggle's free GPU, wait, and unpack the frames into cloud_out/part.
Needs KAGGLE_USERNAME and KAGGLE_API_TOKEN. Any failure exits non-zero, and the workflow then renders on CPU."""
import base64, json, os, re, shutil, subprocess, sys, tarfile, time
import run

# this text is what runs ON KAGGLE
KERNEL = r'''
import base64, json, os, shutil, subprocess, sys, tarfile
C = json.loads(base64.b64decode("__CONFIG__"))
sh = lambda *a, **k: subprocess.run(a, check=True, **k)
gpus = subprocess.run(['nvidia-smi', '-L'], capture_output=True, text=True).stdout.strip().splitlines()
if not gpus: sys.exit('Kaggle gave no GPU (quota used up, or phone not verified)')
print(gpus)
sh('git', 'init', '-q', '/tmp/repo'); sh('git', '-C', '/tmp/repo', 'fetch', '-q', '--depth', '1', C['repo'], C['sha']); sh('git', '-C', '/tmp/repo', 'checkout', '-q', 'FETCH_HEAD')
sh(sys.executable, '-m', 'pip', 'install', '-q', 'uv')
sh('uv', 'venv', '-q', '--python', '3.11', '/tmp/bv')
sh('uv', 'pip', 'install', '-q', '--python', '/tmp/bv/bin/python', 'bpy==5.0.1', 'numpy', 'pillow')
proj = '/tmp/proj'
shutil.copytree('/tmp/repo/faceless-shorts/styles/auto-cards/example', proj)
for name, text in C['files'].items(): open(os.path.join(proj, name), 'w', encoding='utf-8').write(text)
procs = [subprocess.Popen(['/tmp/bv/bin/python', '/tmp/repo/studio/render3d.py', proj, '--quality', C['quality'], '--every', str(C['every']),
                           '--shard', '%d/%d' % (i, len(gpus)), '--require-gpu'] + C['size'], env={**os.environ, 'CUDA_VISIBLE_DEVICES': str(i)}) for i in range(len(gpus))]
if any([p.wait() for p in procs]): sys.exit('render failed')
with tarfile.open('/kaggle/working/frames.tar', 'w') as t:
    for name in ('frames3d', 'data/shots3d.json', 'data/credits.json'): t.add(os.path.join(proj, name), name)
'''

def kaggle(*a, check=True):
    p = subprocess.run(['kaggle', *a], capture_output=True, text=True)
    print(p.stdout[-2000:], p.stderr[-2000:], flush=True)
    if check and p.returncode: sys.exit('kaggle %s failed' % ' '.join(a[:2]))
    return p.stdout + p.stderr

def main():
    user = os.environ.get('KAGGLE_USERNAME', '').strip()
    if not user or not os.environ.get('KAGGLE_API_TOKEN'): sys.exit('Kaggle secrets are not set')
    st = run.load()
    files = {n: open(os.path.join(st['proj'], n), encoding='utf-8').read() for n in ('script.json', 'data/lines.json', 'data/words.json')}
    cfg = dict(repo='https://github.com/%s.git' % os.environ['GITHUB_REPOSITORY'], sha=os.environ['GITHUB_SHA'], files=files, quality=st['quality'], every=run.EVERY,
               size=['--size', '720x1280'] if st['quality'] == 'standard' and json.loads(files['data/lines.json'])['duration'] > 150 else [])   # keeps long videos within the runner's disk
    slug = 'faceless-render-' + os.environ['GITHUB_RUN_ID']; ref = user + '/' + slug
    job = os.path.join(run.OUT, 'kaggle'); os.makedirs(job, exist_ok=True)
    open(os.path.join(job, 'kernel.py'), 'w').write(KERNEL.replace('__CONFIG__', base64.b64encode(json.dumps(cfg).encode()).decode()))
    json.dump(dict(id=ref, title=slug.replace('-', ' '), code_file='kernel.py', language='python', kernel_type='script',
                   is_private=True, enable_gpu=True, enable_internet=True, machine_shape='NvidiaTeslaT4'),
              open(os.path.join(job, 'kernel-metadata.json'), 'w'))
    out = kaggle('kernels', 'push', '-p', job, '--accelerator', 'NvidiaTeslaT4')
    if re.search(r'error|maximum weekly', out, re.I): sys.exit('Kaggle refused the job')
    start = time.time(); errors = 0
    try:
        while True:
            time.sleep(45)
            s = kaggle('kernels', 'status', ref, check=False).lower(); mins = (time.time() - start) / 60
            if 'complete' in s: break
            if re.search(r'error|cancel', s.split('has status')[-1]) and 'has status' in s:
                kaggle('kernels', 'output', ref, '-p', job, check=False); sys.exit('Kaggle run failed')
            errors = 0 if 'has status' in s else errors + 1
            if errors >= 10: sys.exit('cannot read the Kaggle status')
            if 'queued' in s and mins > 45: sys.exit('Kaggle queue is too long')
            if mins > 300: sys.exit('Kaggle run took too long')
        kaggle('kernels', 'output', ref, '-p', job)
        os.makedirs(run.PART, exist_ok=True)
        with tarfile.open(os.path.join(job, 'frames.tar')) as t: t.extractall(run.PART, filter='data')
    finally:
        kaggle('kernels', 'delete', ref, '-y', check=False)

if __name__ == '__main__': main()
