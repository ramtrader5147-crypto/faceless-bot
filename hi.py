import os, sys, subprocess, platform
root = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(root, 'HELLO.txt')
print(open(p, encoding='utf-8').read() if os.path.exists(p) else 'Hi! Nothing finished yet. Is the bot running (start_bot)? Put prompts in the inbox folder.')
out = os.path.join(root, 'outbox')
if os.path.isdir(out) and '--no-open' not in sys.argv:
    {'Windows': lambda: os.startfile(out), 'Darwin': lambda: subprocess.run(['open', out])}.get(platform.system(), lambda: subprocess.run(['xdg-open', out]))()
