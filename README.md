---INFO---

This is a macro software mainly made for me but published publically so others can use it. The goal is to be completely open source and trustworthy as other macro softwares don't do that.

This macro program doesn't have many fancy features or a ui that people will drool over. let me tell you about the features it has:

Togglable Program Targetting: So that it works only on the program you want it to meaning that once you tab off, it stops. If for some reason you don't care about your macro running based on being focussed in an application, you can turn it off.

Keys and Keybinds: The intention is key presses, not writing out paragraphs. It can press and hold keys for a specific amount of time and if you need a keybind you can put multiple keys into the box with a comma seperating them.

MouseClick and MouseMove: These functions control the mouse (yes this can operate as an alternative for an autoclicker) where mouse click can use the right, middle, or left mouse buttons and be held for a duration. MouseMove has a couple unique features, it can get the mouse from point A to point B using coordinates (not human like movements, it isn't built to fool anticheats), you can tell the program how much time it should take to get to a place from where it currently is and you can even use the drag feature which holds down a button while it gets to point B.

Sequences: Dont want to open up 2 of these programs at the same time? Seqences start and operate at the same time, you can put different macro actions into them and there's a timer to show you when an action will happen, it's not the most reliable because you are the one that dictates how things need to be timed, but if you're in a pinch, it works.

Import/Export: You can save your macros with and without targetted programs, you're welcome


like i said, nothing fancy, but it works

---FILES---
I have the precompiled exe and the .py file for people to look through, feel free to compile it yourself if you don't trust my exe
here's the commands i used to compile it, make sure that you download upx from the github upx repo, or you can just take the --upx-dir="." out of it

python -m venv macro_env
pip install PyQt6 pyautogui pydirectinput pygetwindow keyboard pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "NSmcro" --exclude-module tkinter --upx-dir="." macrogui.py