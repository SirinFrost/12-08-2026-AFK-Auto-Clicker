# AFK Auto Clicker

A small Windows app that clicks a spot you choose, at a speed you choose, so a session stays active. It keeps going until you stop it.

The pointer jumps to that spot for every click. You can also send one optional key with each click.

## What you need

The built app is `dist\AFK Auto Clicker.exe`. Double-click that file. It does not need Python or anything else installed.

While it is clicking, three things have to stay true:

- You are signed in to Windows.
- The computer is awake, not asleep.
- The desktop is unlocked. A monitor that has only gone dark is fine. The lock screen, sign-out, and sleep all stop the clicks from landing.

Only one copy can be open at a time.

## How to start

- Double-click `dist\AFK Auto Clicker.exe`, or
- Double-click `Start Auto Clicker.bat` in this folder. That starts the `.exe` when it is there.

Your last spot, speed, mouse button, wait time, and key are saved next to the program in `settings.json` and loaded the next time you open it.

## How to use it

1. Click **Pick location**. The screen dims. Click the spot that should stay active. Press **Esc** to cancel.
2. Set **Clicks per second**, from 0.1 to 20. The window shows the gap between clicks.
3. Set **Wait after Start**, from 0 to 15 seconds. Use this to switch to the other app before the first click.
4. Choose the **Mouse button**: Left, Right, or Middle.
5. Optionally click **Choose key** and press one key to send with every click. **Esc** cancels. **Clear** removes it. **F6** cannot be that key.
6. Click **Start**.
7. Click **Stop**, or press **F6**, when you want it to stop.

**F6** is the emergency stop. It works even when this window is in the background, and it stops immediately. If another program already owns F6, use the **Stop** button instead.

## If a click does not land

- The desktop is locked, you are signed out, or the PC went to sleep.
- The saved spot is no longer on a screen. Pick a new one.
- The other app is running as administrator. Start this app as administrator too, or the click and keystroke are blocked.
- F6 is already taken by another app. Stop with the **Stop** button.

## Run from source

You only need this if you are not using the `.exe`.

- Windows
- Python 3, with the standard library. Tkinter comes with the normal Windows installer.

```bat
pyw -3 autoclicker.py
```

Rebuild the `.exe` from this folder with [PyInstaller](https://pyinstaller.org/):

```bat
pyinstaller --noconfirm "AFK Auto Clicker.spec"
```

The new file is written to `dist\AFK Auto Clicker.exe`. Close the app first if that file is already open.
