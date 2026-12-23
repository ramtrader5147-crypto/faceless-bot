#!/bin/bash
# one-time setup: voice + word timing + python env via the skill's own installer, then a test render
set -e
cd "$(dirname "$0")"
bash faceless-shorts/scripts/setup.sh
echo "Setup done. Start the bot with ./start_bot.sh (or start_bot.bat on Windows)."
