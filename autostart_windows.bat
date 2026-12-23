@echo off
set S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\faceless-bot.bat
(echo @echo off& echo cd /d "%~dp0"& echo start /min "" python bot\bot.py) > "%S%"
echo Autostart added: the bot now starts when you log in.
pause
