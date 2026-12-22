# Handhelds

The app looks up which handheld it is on, and shows only what that one can do. On one it does not know it changes nothing at all.

**Only the original Legion Go was ever tried for real.** Everything else comes from the source code of SteamOS and its Linux drivers, and from makers of other apps who measured their own handheld (see the credits in the [README](../README.md#credits)). It was then tested on simulated devices that refuse the same things as the real drivers do. Reports from owners are what moves a line from "expected" to "works".

## What each one can do

| | Looks | Reactions | Left and right in different colors | Vibration | Touchpad | Back buttons |
|---|---|---|---|---|---|---|
| Legion Go | 12 | 9 | After a test | 3 strengths or off, 5 styles | Yes | Y1 Y2 Y3 M2 M3 |
| Legion Go 2 | 12 | 9 | | 3 strengths or off, 5 styles | Yes | |
| Legion Go S | 12 | 9 | | | On or off | |
| ROG Ally, Ally X, Xbox Ally | 12 | 9 | Yes | 4 strengths | | |
| ROG Xbox Ally X | 12, the newest 11 | 9 | Yes, not on the newest | 4 strengths | | |
| MSI Claw | 4 | 3 | | 4 strengths | | |
| OneXPlayer | 11 | 9 | | | | |
| Steam Deck, Zotac Zone, GPD, AYANEO, AYN Loki | | | | | | |

Startup movies, the choice of microphone, backups and the report are there on every handheld in this list.

## Good to know

**Legion Go.** Lenovo's newer controller software keeps both rings the same. When you choose **Different** for the first time, the app shows red on the left and blue on the right and asks what you see. Only then does it offer two colors. Single lights inside a ring cannot be set; there is no known command for that. So a ring cannot fill up like a gauge; the battery can blink its level instead.

**Legion Go 2.** It uses the same Linux driver as the first one. The direct commands for the back buttons and for two different sides were only ever seen working on the first one, so they are left out until somebody reports that they work.

**Legion Go S.** Steam can already use its two back buttons, in the controller settings of each game.

**ROG Ally family.** Each stick has two lights, and the app sends the colors straight to the controllers. That is on purpose: several versions of SteamOS cut the colors, and then only blue is left. Spin is drawn by the app, so nothing is stored in the controllers. On the newest Xbox Ally X (RC74XA) both sticks always have the same color, because its right stick goes dark otherwise. **Lights off while it sleeps** is under Advanced, if the driver offers it.

**MSI Claw.** Its controllers write every change of the lights into their permanent memory. That memory wears out, so the app never draws moving pictures there. It offers only what the controllers do by themselves or what rarely changes: Solid, Breathe, Rainbow and Spin, and as reactions the battery, the game's cover and the time of day.

**OneXPlayer.** Only the models whose lights SteamOS has a driver for. On the others the app says that it cannot find them.

**Steam Deck.** It has no stick lights. The app shows its startup movies first.

**GPD, AYANEO, Zotac Zone, AYN Loki.** SteamOS has no driver for their lights. Other apps write to the chip that also steers the fan and the charging. That is not something to try without the device on the table.

## What is not proven yet

- Everything on any handheld other than the original Legion Go
- Two different sides on the Legion Go, which depends on the controllers' software
- Hearing the game, and feeling the vibration, on SteamOS
- The choice of microphone. The faults are reported on the Steam Deck; whether others have them too is not known
- Spin with sound on the Legion family: whether the rainbow keeps turning smoothly while its brightness changes
- Startup movies outside the Steam Deck
- Turning files into movies inside Steam. It works in Chrome, which Steam's browser is based on
- Whether the controllers of the Legion family write every color change to their memory. That is why looks they can do by themselves are left to them

## Help with yours

Open **Advanced**, then **Help and feedback**, and send [a report](https://github.com/BryanPuckettGH/glowy-legion/issues/new?template=handheld-report.yml). It says which light, button and sound files your handheld has. That is what it takes to add one.
