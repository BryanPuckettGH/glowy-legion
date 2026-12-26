# Building and testing

```bash
pnpm install
pnpm test          # needs python3 and pytest
pnpm run typecheck
pnpm run package   # download/GlowyLights.zip
```

No handheld is needed. The tests run the whole app on simulated ones: `tests/fakes.py` is a Legion Go, and `tests/handheld_sim.py` holds 23 more, which refuse things the way the real drivers do.

## A new version

1. Raise the version in `package.json`.
2. Say in `changes.json` what changed, in plain words. The app shows this text in its update window.
3. Run `pnpm run package` and commit the zip with the rest.

Once it is on `main`, every installed copy offers it as an update. GitHub runs the tests on every push, and one of them fails if the zip was not rebuilt. When they pass, GitHub also puts the zip out as a release. The install command and the download link take that one, because GitHub counts its downloads; the app itself only counts its model once (`counter.py`), with files in a release of its own, `handheld-count`. Never delete that release or replace its files: the count would start from 0 again.

## Rules

- Nothing changes until somebody picks something, and everything can be put back.
- The device decides, not its name: a control is shown only if its file is there.
- Never send a command to a handheld it was not seen working on. Say "not tried yet" instead.
- Lights never flash more than three times a second.
- Plain words. If a child would not understand it, it is not ready.

## Words and languages

Every word on the handheld is in `src/strings/`, one file for each language, and the few on the phone are in `py_modules/glowy/phrases.py`. All but English were translated by a computer. If something sounds odd in your language, change it there and open a pull request, or tell us in [an issue](https://github.com/BryanPuckettGH/glowy-lights/issues).

- Short and plain, as you would say it to a child. Everybody is spoken to as a friend.
- Names stay: Glowy Lights, Steamy Power, SteamOS, Decky, Kid Mode's PIN, the letters on the buttons.
- A new language needs a file like `es.ts`, a line in `src/strings/index.ts`, and its words in `phrases.py`.
- `pnpm run typecheck` tells whether anything is missing.

## Where to find what

| File | Holds |
|---|---|
| `main.py` | What the panel can ask for |
| **The handheld** | |
| `py_modules/glowy/devices.py` | Which handheld is this? The same file is in Steamy Power |
| `py_modules/glowy/gear.py` | What this app can do on each one |
| `py_modules/glowy/hw.py`, `report.py` | Finding the hardware, and the report about it |
| `src/pickwindow.tsx`, `handheld.tsx`, `welcomewindow.tsx` | Picking it by hand, and the first window. The list and the first window are the same in Steamy Power |
| `py_modules/glowy/check.py`, `src/check.tsx` | The short check: lights, back buttons, vibration |
| **Lights** | |
| `py_modules/glowy/engine.py` | Decides what the sticks show |
| `py_modules/glowy/looks.py`, `options.py` | Every look and reaction with its settings, and the flash limit |
| `py_modules/glowy/rings.py` | The way to the lights of the Legion family, and giving them back |
| `py_modules/glowy/rings_ally.py`, `rings_plain.py` | The same for the ROG Ally family, and for the others |
| `py_modules/glowy/sound.py`, `rumble.py`, `pad.py`, `gamepad.py` | Hearing, vibration, buttons |
| **The rest** | |
| `py_modules/glowy/controls.py` | Vibration and touchpad settings |
| `py_modules/glowy/headset.py` | Which microphone games hear |
| `py_modules/glowy/plumber.py`, `src/buttons.tsx` | Jobs for the back buttons, through InputPlumber |
| `py_modules/glowy/reconnect.py`, `src/reconnect.tsx` | Controllers that SteamOS has lost |
| `py_modules/glowy/movies.py`, `phone.py`, `pages.py`, `phrases.py` | Startup movies, and the pages a phone can open with their words |
| `py_modules/glowy/alarm.py` | Flashes red when the battery is about to run out, alone or together with Steamy Power |
| `py_modules/glowy/counter.py` | Counts the model of the handheld, once per installation |
| `py_modules/glowy/goodbye.py` | Makes sure that everything is put back when Decky stops the app |
| **The panel** | |
| `src/index.tsx` | The panel from top to bottom |
| `src/favorites.tsx`, `games.tsx` | The lights somebody wants to come back to, and the games with their own settings |
| `src/hero.tsx`, `shapes.tsx` | The drawing at the top, one for each kind of handheld |
| `src/convert.ts`, `webm.ts` | Turning files into startup movies |
| `src/strings/` | Every visible word, one file for each language |
| `scripts/movies/` | How the three movies were made |
