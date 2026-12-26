<img src="docs/images/logo.svg" width="96" align="right" alt="">

# Glowy Lights

Stick lights and startup movies for gaming handhelds with SteamOS, in plain English. A [Decky Loader](https://decky.xyz/) plugin that knows which handheld it is on and shows only what that one can do.

Made for the Lenovo Legion Go. Its partner [Steamy Power](https://github.com/BryanPuckettGH/steamy-power) looks after the fan and the power, and each app can install and open the other one.

*Until December 2026 it was called Glowy Legion. An installed copy gets the new name with its next update and keeps all settings: [what happens](#the-new-name).*

![Fire, Ocean, Spin and Heartbeat, then the lights following the sound of the game, the buttons and the battery](docs/images/glowy.webp)

<a href="https://www.buymeacoffee.com/builtbyaveteran"><img src="docs/images/coffee-button.png" width="217" height="50" alt="Buy me a coffee"></a>

## Does it work on mine?

![The app draws your own handheld: Legion Go, Legion Go 2, Legion Go S, ROG Ally family, MSI Claw and Steam Deck](docs/images/handhelds.webp)

| Handheld | Stick lights | Vibration, touchpad, buttons | Startup movies, microphone | Tried on a real one |
|---|---|---|---|---|
| **Legion Go** | 12 looks, 9 reactions | Vibration, touchpad, back buttons, battery of each controller | Yes | **Yes**, lights and microphone |
| **Legion Go 2** | 12 looks, 9 reactions | Vibration, touchpad, back buttons, battery of each controller | Yes | Not yet |
| **Legion Go S** | 12 looks, 9 reactions | Touchpad, back buttons | Yes | Not yet |
| **ROG Ally, Ally X, Xbox Ally, Xbox Ally X** | 12 looks, 9 reactions, two colors at once | Vibration strength, back buttons | Yes | Not yet |
| **MSI Claw** (all models) | 4 calm looks, 3 reactions | Vibration strength, back buttons | Yes | Not yet |
| **Steam Deck** LCD and OLED | It has none | | Yes | Not yet |
| **OneXPlayer** with lights that SteamOS knows | 11 looks, 9 reactions | Vibration strength, back buttons on some | Yes | Not yet |
| **Zotac Zone, GPD, AYANEO, AYN Loki** | Not yet | | Yes | Not yet |
| Anything else | Left alone. You can send a report | | Yes | |

"Not yet" means: built from the source code of SteamOS and from what other makers measured, and tested on a simulated one. The app says so too. **You can change that:** press **Tell us** in the app, or open [a report](https://github.com/BryanPuckettGH/glowy-lights/issues/new?template=handheld-report.yml). What each model can and cannot do, and why, is in [docs/HANDHELDS.md](docs/HANDHELDS.md).

It is made for SteamOS. **Bazzite** should work too: on simulated handhelds everything did, on a real one nobody has tried it.

## Install

You need Decky Loader. Turn off other apps for lights in Decky first, for example LegionGoRemapper, HueSync or Ally Center, or they will fight over the lights. There is no need to unzip anything.

**From Steamy Power:** open it and press **Get it** next to Glowy Lights.

**From the zip**

1. On the handheld, download [GlowyLights.zip](https://github.com/BryanPuckettGH/glowy-lights/releases/latest/download/GlowyLights.zip). Do not unzip it.
2. In Game Mode open Decky, go to its settings, General, and turn on Developer mode.
3. In the new Developer tab choose **Install Plugin from ZIP File** and pick the file.

**With one command** (Desktop Mode, Konsole)

```bash
curl -fL https://raw.githubusercontent.com/BryanPuckettGH/glowy-lights/main/install.sh | bash
```

**Updates:** when there is a new version, a window tells you as soon as you open the app, with your version, the new one and what changed. Update, choose **Later** to be asked again tomorrow, or skip that version. **Check for updates** opens it at any time. Your settings are kept.

**The first time you open it,** a window says which handheld it found, and where to find what. Is it the wrong one, or none? Pick yours from the list, also later under **Advanced**. The app still uses only what it really finds on the device, so a wrong pick breaks nothing, and **Automatic** takes you back. If Steamy Power already asked, this app does not ask again.

**A short check** comes next, if you like. The sticks light up, you press a button on the back, and the handheld shakes once. The app asks what you saw and felt. If something did not work, it tries a second way where one is known, and remembers what works on yours. If nothing helps, it offers you a report. Afterwards everything is as it was.

**Is the Decky button gone?** Steam changed in December 2026. Update Steam and Decky; Decky has to be 4.0.0 or newer.

## The new name

Glowy Legion is Glowy Lights now, because it works on more than one handheld. If you have it already, press **Update** as always. The app then shows the new name, and Decky's own list follows after the next restart of the handheld. Your settings, favorites, movies and backups stay.

The back buttons, the vibration and the touchpad have an app of their own now, [Remappy Buttons](https://github.com/BryanPuckettGH/remappy-buttons). This app offers it: press **Get it**. It takes over what you chose here, by itself, and this app no longer touches the buttons. Until you install it, your choices keep working here.

## What it does

![Picking a look, letting the lights react, and startup movies](docs/images/panel.webp)

*All pictures here come from the app on simulated handhelds, not from real ones.*

**Pick a look.** Solid, Breathe, Two colors, Rainbow, Spin, Heartbeat, Fire, Ocean, Aurora, Stars, Storm and Party, with any color, speed and brightness. Press **Keep as favorite** on the ones you like, and they are one press away.

**Or let the lights react** to the sound of the game, the microphone, vibration, button presses, the direction of the sticks, the colors of the game's cover, the battery, the heat, or the time of day. Every look and reaction has its own settings, for example which color at which temperature.

**A nearly empty battery you cannot miss:** at 5% the controller lights flash red, until the charger is in or half a minute has passed, and again with every percent less. With [Steamy Power](https://github.com/BryanPuckettGH/steamy-power) they flash together with its big warning on the screen. You can turn it off under Light messages.

**Light messages** go on top: a glow with the vibration, the charge level while charging, a nearly empty battery, a nearly empty controller of the Legion Go or Legion Go 2, a plugged in charger, or a very hot device.

**Startup movie.** Three come with it, or add your own from a GIF, a picture or a short video.

**Back buttons** can take over another button, open Steam's menu, take a screenshot, or do nothing at all when you keep pressing them by accident. On the original Legion Go that is Y1, Y2, Y3, M2 and M3; M1 cannot be changed. The jobs go through SteamOS itself, so nothing is stored in the controllers.

**Battery of each controller** on the Legion Go and Legion Go 2: under the picture at the top. Steam itself does not show it, and a controller that runs empty just stops. Under **Advanced** you choose after how many minutes a detached one turns itself off.

**Vibration and touchpad:** strength, feel, and turning the touchpad off, where the handheld offers it.

**Microphone in games:** pick the headset's microphone as soon as one is plugged in, or always the built-in one. People report both faults on the Steam Deck: [the headset is not heard](https://github.com/ValveSoftware/SteamOS/issues/2031), and [plain headphones switch the microphone off](https://github.com/ValveSoftware/SteamOS/issues/1346). A test shows whether you are heard. Bluetooth headsets are left alone.

**Buttons do nothing?** After sleep SteamOS can lose the controllers: the lights work, but no button does. **Advanced**, **Help** can connect them again, by touch. On the Legion Go and Legion Go 2 the app also does it by itself when SteamOS has clearly lost them, and tells you. That can be turned off in the same window. It starts one part of SteamOS again, [InputPlumber](https://github.com/ShadowBlip/InputPlumber/issues/736).

Lights and back buttons can be different for each game. **Advanced** lists the games that have their own, and one press takes a game back to the settings for all games. No setting changes until you pick something, and **Put everything back** undoes all of it.

## Languages

English, Español, Deutsch, Français, Português (Brasil) and 简体中文. The app follows the language of Steam, and the pages on the phone follow the phone. Everything but English was translated by a computer, so some words may sound odd. Corrections are very welcome: [how to](CONTRIBUTING.md#words-and-languages).

## Your own startup movie

Open **Startup movie**, then **Add your own**.

- **From a phone:** scan the code, pick a GIF, a picture or a short video, and wait a moment. The phone has to be on the same Wi-Fi.
- **From this device:** pick a file, for example from Downloads.

GIF, JPG, PNG, WebP, MP4, MOV and WebM work. The app turns them into the WebM file that Steam wants. Up to 5, 10 or 15 seconds are used, short GIFs repeat, and pictures zoom in slowly. The sound of a video is kept. iPhone videos in HEVC may not work; the app says so if a file cannot be read.

The movie plays by itself at the next start. If you once picked another one in Steam's own settings, the app says so and opens them. There Steam can also play it after sleep: **Use as Wake Movie**.

## Privacy and safety

- **Everything goes back.** Turning the plugin off gives the lights and buttons back. Uninstalling also puts the controller settings and the startup movie back.
- **The microphone is off** until you pick it or open its test. The sound is turned into four numbers on the device and dropped at once. Nothing is recorded or sent.
- **No fast flashing.** The lights never flash more than three times a second, the limit considered safe for people with photosensitive epilepsy (WCAG 2.3.1). Rainbow, Spin and Breathe can run inside the controllers and are slower than that by design, but this was not measured.
- **The phone page** exists only while its window is open, for ten minutes at most, on your own network, at an address with a random key.
- **One thing is sent, once per installation:** the model of your handheld, for example "Legion Go". That shows which handhelds to work on first. The app fetches a tiny file from GitHub that is named after the model, and GitHub counts how often. Updates are not counted. No name, no account and no serial number is sent. The code is in [counter.py](py_modules/glowy/counter.py).
- **Reports** hold no names, games, serial numbers or addresses. You see the text before you send it, and nothing is sent by itself.
- **Kid Mode** in Steamy Power locks this app too, with the same PIN.

It runs as root, because Linux lets nobody else change lights, vibration and buttons. It talks to the controllers partly through commands that are not official. Use it at your own risk.

## Something does not work?

Do the short check first: **Advanced**, then **Check what works**. It finds out what works on yours, and the report then says so.

For a report open **Advanced**, then **Help and feedback**. Scan the code with a phone, copy the report, and paste it into [the form](https://github.com/BryanPuckettGH/glowy-lights/issues/new?template=handheld-report.yml). Without a phone, the same report is a file on the desktop.

## Say thanks

The app is free. If it helped you, you can buy me a coffee: press the button, or scan the code with a phone.

<a href="https://www.buymeacoffee.com/builtbyaveteran"><img src="docs/images/coffee-button.png" width="217" height="50" alt="Buy me a coffee"></a>

<a href="https://www.buymeacoffee.com/builtbyaveteran"><img src="docs/images/coffee-qr.png" width="200" alt="QR code for buymeacoffee.com/builtbyaveteran"></a>

## More

- [docs/HANDHELDS.md](docs/HANDHELDS.md): every model in detail, and what is not proven yet
- [CONTRIBUTING.md](CONTRIBUTING.md): how to build and test it, and where to find what
- [changes.json](changes.json): what changed in each version

## Credits

The commands for the back buttons and the sides of the Legion Go come from [LegionGoRemapper](https://github.com/aarron-lee/LegionGoRemapper) by Aarron Lee, BSD-3-Clause. Parts of the panel come from [Legion of Fans](https://github.com/marcodifatta/legion-of-fans) by marcodifatta, BSD-3-Clause, by way of Steamy Power. The QR code is drawn with [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) by Kazuhiko Arase, MIT. Their notices are in [LICENSE](LICENSE).

What the other handhelds understand was learned from [HueSync](https://github.com/honjow/HueSync), [Ally LEDs](https://github.com/Arardeth/ally-leds), [Armoury Tweaks](https://github.com/decky-slopware/decky-armoury-tweaks), [Ally Companion](https://github.com/bassobr/Decky-Ally-Companion), [decky-controller-battery](https://github.com/tobipjuk/decky-controller-battery), [Legion Go 2 Companion](https://github.com/Rayekkk/LegionGo2Companion), [x20-control-center](https://github.com/kdryja/x20-control-center), [Legate](https://github.com/Maikuh/legate), [Handheld Daemon](https://github.com/hhd-dev/hhd), [InputPlumber](https://github.com/ShadowBlip/InputPlumber) and the Linux drivers. No code was copied from them. Thank you for measuring and sharing.

None of these projects endorse this one. Not made by Lenovo, ASUS, MSI or Valve.
