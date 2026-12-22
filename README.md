<img src="docs/images/logo.svg" width="96" align="right" alt="">

# Glowy Legion

A [Decky Loader](https://decky.xyz/) plugin for the **original Lenovo Legion Go (83E1)** on SteamOS: stick lights, back buttons and startup movies, in plain English. It goes together with [Steamy Legion](https://github.com/BryanPuckettGH/steamy-legion), which looks after the fan and the power. Each app can install and open the other one.

![The looks, the lights that react, and the startup movies](docs/images/panel.png)

*Screenshots come from a simulated Legion Go, not a real one.*

> **Status:** version 1.4 passes its tests on a simulated Legion Go. On a real one the lights and the microphone work, the rest is not confirmed yet. See [What is not proven yet](#what-is-not-proven-yet).

<a href="https://www.buymeacoffee.com/builtbyaveteran"><img src="docs/images/coffee-button.png" width="217" height="50" alt="Buy me a coffee"></a>

## Install

You need Decky Loader. Turn off LegionGoRemapper and HueSync in Decky first, or the plugins will fight over the lights. There is no need to unzip anything.

**From Steamy Legion:** open it and press **Get it** next to Glowy Legion, if your version has that row.

**From the zip**

1. Download `GlowyLegion.zip` on the Legion Go: open [download/GlowyLegion.zip](download/GlowyLegion.zip) and press the download button.
2. In Game Mode open Decky, go to its settings, General, and turn on Developer mode.
3. In the new Developer tab choose **Install Plugin from ZIP File** and pick the file.

**With one command** (Desktop Mode, Konsole)

```bash
curl -fL https://raw.githubusercontent.com/BryanPuckettGH/glowy-legion/main/install.sh | bash
```

Updates show up at the top of the panel as an **Update** button. It opens a window with your version, the new one and what changed.

## What it does

**Pick a look.** Solid, Breathe, Two colors, Rainbow, Spin, Heartbeat, Fire, Ocean, Aurora, Stars, Storm and Party, with any color, speed and brightness.

**Or let the lights react** to the sound of the game, the microphone, vibration, button presses, the direction of the sticks, the colors of the game's cover, the battery, the heat, or the time of day.

**Every look and reaction has its own settings:** rainbow or surprise colors with the sound, which color at which temperature or hour, how the battery shows its level and charging, how long a beat glows, and more.

**Light messages** go on top: a glow with the vibration, the charge level while charging, a nearly empty battery, a plugged in charger, or a very hot device.

**Back buttons** Y1, Y2, Y3, M2 and M3 can take over another button. M1 cannot; the controllers do not allow it.

**Vibration and touchpad:** strength, feel, and turning the touchpad off.

**Startup movie:** three movies come with it, or add your own.

**Headset microphone** (under Advanced, off at first): switches to the microphone of a headset when you plug one in, and back when you unplug it. People report that SteamOS on the [Steam Deck](https://github.com/ValveSoftware/SteamOS/issues/2031) keeps using the built-in one. A test shows whether you are heard. Bluetooth headsets are left alone.

Lights and back buttons can be different for each game.

## Your own startup movie

Open **Startup movie**, then **Add your own**.

- **From a phone:** scan the code, pick a GIF, a picture or a short video, and wait a moment. The phone has to be on the same Wi-Fi.
- **From this device:** pick a file, for example from Downloads.

GIF, JPG, PNG, WebP, MP4, MOV and WebM work. The app turns them into the WebM file that Steam wants. Up to 5, 10 or 15 seconds are used, short GIFs repeat, and pictures zoom in slowly. The sound of a video is kept. iPhone videos in HEVC may not work; the app says so if a file cannot be read.

The page for the phone exists only while that window is open, for ten minutes at most, on your own network, at an address with a random key.

## Left and right

Lenovo's newer controller software is known to keep both rings the same. When you choose **Different** for the first time, the app shows red on the left and blue on the right and asks what you see. Only then does it offer two colors. Single lights inside a ring cannot be set; there is no known command for that. So a ring cannot fill up like a gauge; the battery can blink its level instead.

## Privacy and safety

- Nothing changes until you choose something. Turning the plugin off gives the lights and buttons back. Uninstalling also puts the controller settings and the startup movie back.
- The microphone is off until you pick it or open its test. The headset switch only chooses a microphone and does not listen. The sound is turned into four numbers on the device and dropped at once. Nothing is recorded or sent.
- The lights never flash more than three times a second, the limit considered safe for people with photosensitive epilepsy (WCAG 2.3.1). Rainbow, Spin and Breathe run inside the controllers and are slower than that by design, but this was not measured.
- Vibration is read from the USB messages to the controllers. Everything else on USB is skipped.
- Kid Mode in Steamy Legion locks this app too, with the same PIN.
- On any model other than 83E1 it does nothing.

It runs as root and talks to the controllers partly through commands that are not official. Use it at your own risk.

## What is not proven yet

- The lights and settings through Lenovo's Linux driver in SteamOS 3.9, on a real device
- Two different sides, which depends on the controllers' software
- Hearing the game, and feeling the vibration, on SteamOS
- The headset microphone switch. The fault is reported on the Steam Deck; whether the Legion Go has it too is not known
- Spin with sound: whether the turning rainbow keeps turning smoothly while its brightness changes
- Startup movies outside the Steam Deck. If another movie plays, pick this one in Steam under Settings, Customization, Startup Movie
- Turning files into movies inside Steam. It works in Chrome, which Steam's browser is based on
- Whether the controllers write every color change to their own memory. That is why looks they can do by themselves are left to them

If something does not work, **Advanced, Save a report** writes a text file to the desktop. It contains no names, games or serial numbers.

## Develop

```bash
pnpm install
pnpm test          # needs python3 and pytest
pnpm run typecheck
pnpm run package   # download/GlowyLegion.zip
```

The zip is built by hand and committed. Raise the version in `package.json` with each new one, and say in `changes.json` what changed, in plain words: once it is on `main`, every installed copy offers it as an update. GitHub runs the tests on every push, and one of them fails if the zip was not rebuilt.

| File | Holds |
|---|---|
| `py_modules/glowy/engine.py` | Decides what the rings show |
| `py_modules/glowy/looks.py` | Every look and reaction, and the flash limit |
| `py_modules/glowy/options.py` | The settings of each look and reaction |
| `py_modules/glowy/rings.py` | The two ways to the lights, and giving them back |
| `py_modules/glowy/sound.py`, `rumble.py`, `pad.py` | Hearing, vibration, buttons |
| `py_modules/glowy/movies.py`, `phone.py` | Startup movies and the page for the phone |
| `src/convert.ts`, `src/webm.ts` | Turning files into WebM |
| `src/strings.ts` | Every visible word, ready for translation |
| `scripts/movies/` | How the three movies were made |
| `tests/fakes.py` | The simulated Legion Go |

## Say thanks

The app is free. If it helped you, you can buy me a coffee: press the button, or scan the code with a phone.

<a href="https://www.buymeacoffee.com/builtbyaveteran"><img src="docs/images/coffee-button.png" width="217" height="50" alt="Buy me a coffee"></a>

<a href="https://www.buymeacoffee.com/builtbyaveteran"><img src="docs/images/coffee-qr.png" width="200" alt="QR code for buymeacoffee.com/builtbyaveteran"></a>

## Credits

The commands for the back buttons and the sides come from [LegionGoRemapper](https://github.com/aarron-lee/LegionGoRemapper) by Aarron Lee, BSD-3-Clause. Parts of the panel come from [Legion of Fans](https://github.com/marcodifatta/legion-of-fans) by marcodifatta, BSD-3-Clause, by way of Steamy Legion. The QR code is drawn with [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) by Kazuhiko Arase, MIT. Their notices are in [LICENSE](LICENSE).

Hardware facts were learned from [Handheld Daemon](https://github.com/hhd-dev/hhd), [InputPlumber](https://github.com/ShadowBlip/InputPlumber), [HueSync](https://github.com/honjow/HueSync) and Lenovo's Linux driver. No code was copied from them. None of these projects endorse this one. Not made by Lenovo or Valve.
