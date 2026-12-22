# Building and testing

```bash
pnpm install
pnpm test          # needs python3 and pytest
pnpm run typecheck
pnpm run package   # download/GlowyLegion.zip
```

No handheld is needed. The tests run the whole app on simulated ones: `tests/fakes.py` is a Legion Go, and `tests/handheld_sim.py` holds 23 more, which refuse things the way the real drivers do.

## A new version

1. Raise the version in `package.json`.
2. Say in `changes.json` what changed, in plain words. The app shows this text in its update window.
3. Run `pnpm run package` and commit the zip with the rest.

Once it is on `main`, every installed copy offers it as an update. GitHub runs the tests on every push, and one of them fails if the zip was not rebuilt.

## Rules

- Nothing changes until somebody picks something, and everything can be put back.
- The device decides, not its name: a control is shown only if its file is there.
- Never send a command to a handheld it was not seen working on. Say "not tried yet" instead.
- Lights never flash more than three times a second.
- Plain words. If a child would not understand it, it is not ready.

## Where to find what

| File | Holds |
|---|---|
| `main.py` | What the panel can ask for |
| **The handheld** | |
| `py_modules/glowy/devices.py` | Which handheld is this? The same file is in Steamy Legion |
| `py_modules/glowy/gear.py` | What this app can do on each one |
| `py_modules/glowy/hw.py`, `report.py` | Finding the hardware, and the report about it |
| **Lights** | |
| `py_modules/glowy/engine.py` | Decides what the sticks show |
| `py_modules/glowy/looks.py`, `options.py` | Every look and reaction with its settings, and the flash limit |
| `py_modules/glowy/rings.py` | The way to the lights of the Legion family, and giving them back |
| `py_modules/glowy/rings_ally.py`, `rings_plain.py` | The same for the ROG Ally family, and for the others |
| `py_modules/glowy/sound.py`, `rumble.py`, `pad.py`, `gamepad.py` | Hearing, vibration, buttons |
| **The rest** | |
| `py_modules/glowy/controls.py` | Vibration and touchpad settings |
| `py_modules/glowy/headset.py` | Which microphone games hear |
| `py_modules/glowy/movies.py`, `phone.py`, `pages.py` | Startup movies, and the pages a phone can open |
| `py_modules/glowy/goodbye.py` | Makes sure that everything is put back when Decky stops the app |
| **The panel** | |
| `src/index.tsx` | The panel from top to bottom |
| `src/favorites.tsx` | The lights somebody wants to come back to |
| `src/hero.tsx`, `shapes.tsx` | The drawing at the top, one for each kind of handheld |
| `src/convert.ts`, `webm.ts` | Turning files into startup movies |
| `src/strings.ts` | Every visible word, ready for translation |
| `scripts/movies/` | How the three movies were made |
