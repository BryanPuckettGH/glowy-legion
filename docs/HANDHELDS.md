# Handhelds

The app looks up which handheld it is on, and shows only what that one can do. On one it does not know, the lights and buttons are left alone. Startup movies and the choice of microphone belong to SteamOS, so they are there everywhere.

**Only the original Legion Go was ever tried for real.** Everything else comes from the source code of SteamOS and its Linux drivers, and from makers of other apps who measured their own handheld (see the credits in the [README](../README.md#credits)). It was then tested on simulated devices that refuse the same things as the real drivers do. Reports from owners are what moves a line from "expected" to "works".

## Which one is it?

The name that the maker wrote into the device says it. If that name is missing or was changed, you can pick yours by hand, in the welcome window or under **Advanced**. **Automatic** goes back.

A wrong pick does no harm. The app opens only what it also finds: the controllers of that handheld, or lights that only it has. If they are not there, lights and vibration stay closed, and the app says so. An original Legion Go that was picked by hand is treated like a Legion Go 2: the direct commands stay with one that says itself what it is. The pick counts for Steamy Legion too, and stays when the app is updated.

## The short check

It asks what you see and feel, because "no error" is not proof that something works.

| | The usual way | The second way, tried only if you say no |
|---|---|---|
| Lights, original Legion Go | The Linux driver | Lenovo's direct commands |
| Lights, ROG Ally family | Colors straight to the controllers | The Linux driver |
| Lights, all others | The Linux driver | None known |
| Back buttons, original Legion Go | InputPlumber | Jobs stored in the controllers |
| Back buttons, all others | InputPlumber | None known |
| Vibration | InputPlumber | Steam's own test |

The newest Xbox Ally X has no second way for its lights. For the back buttons, each gets the job of pressing the left stick for a moment, and the app listens whether that arrives. What works is remembered for this handheld only, so it is not in a backup. Afterwards your own choices are back.

## What each one can do

| | Looks | Reactions | Left and right in different colors | Vibration | Touchpad | Back buttons |
|---|---|---|---|---|---|---|
| Legion Go | 12 | 9 | After a test | 3 strengths or off, 5 styles | Yes | Y1 Y2 Y3 M2 M3 |
| Legion Go 2 | 12 | 9 | | 3 strengths or off, 5 styles | Yes | Y1 Y2 Y3 M1 M2 M3 |
| Legion Go S | 12 | 9 | | | On or off | Y1 Y2 |
| ROG Ally, Ally X, Xbox Ally | 12 | 9 | Yes | 4 strengths | | Both |
| ROG Xbox Ally X | 12, the newest 11 | 9 | Yes, not on the newest | 4 strengths | | Both |
| MSI Claw | 4 | 3 | | 4 strengths | | Both |
| OneXPlayer | 11 | 9 | | 4 strengths | | Some models |
| Zotac Zone, GPD, AYANEO | | | | | | Some models |
| Steam Deck, AYN Loki | | | | | | |

Startup movies, the choice of microphone, backups and the report are there on every handheld, also on those that are not in this list.

## Good to know

**Legion Go.** Lenovo's newer controller software keeps both rings the same. When you choose **Different** for the first time, the app shows red on the left and blue on the right and asks what you see. Only then does it offer two colors. Single lights inside a ring cannot be set; there is no known command for that. So a ring cannot fill up like a gauge; the battery can blink its level instead.

**Back buttons.** The app gives them their jobs through [InputPlumber](https://github.com/ShadowBlip/InputPlumber), the part of SteamOS that turns the controllers into the gamepad a game sees. It keeps a list of what each button does. The app adds one line per button, leaves all other lines as they are, and takes its own out again when you switch it off. Nothing is written to a file or into the controllers. Which buttons there are, InputPlumber says itself, so the app offers no others. The jobs are stored in the controllers only on an original Legion Go without InputPlumber, or if the short check showed that nothing else works there, as [LegionGoRemapper](https://github.com/aarron-lee/LegionGoRemapper) does it. On a Steam Deck, Steam's own controller settings do all this. Outside of the Legion family the app calls the buttons L4, L5, R4 and R5, as Steam does.

**Controllers that come off** (Legion Go and Legion Go 2). Each one has a battery of its own, and tells its level in the same messages that carry the buttons. The app only listens. The minutes until a detached one turns itself off are a setting of the Linux driver, which needs the controller software of 2025 or newer. If the driver says "never" before your first change, **Put everything back** leaves the minutes you chose: it says the same when a controller did not answer, and one that never turns off runs empty.

**Legion Go 2.** It uses the same Linux driver as the first one. The direct command for two different sides was only ever seen working on the first one, so it is left out until somebody reports that it works.

**Legion Go S.** If its lights followed Lenovo's Windows app before, that one setting is not put back: the Linux driver never answers when it is told so.

**ROG Ally family.** Each stick has two lights, and the app sends the colors straight to the controllers. That is on purpose: several versions of SteamOS cut the colors, and then only blue is left. Spin is drawn by the app, so nothing is stored in the controllers. On the newest Xbox Ally X (RC74XA) both sticks always have the same color, because its right stick goes dark otherwise. **Lights off while it sleeps** is under Advanced, if the driver offers it. SteamOS before 3.9.8 refuses a vibration of more than 64 of 100; there the app tells the controllers directly.

**MSI Claw.** Its controllers write every change of the lights into their permanent memory. That memory wears out, so the app never draws moving pictures there. It offers only what the controllers do by themselves or what rarely changes: Solid, Breathe, Rainbow and Spin, and as reactions the battery, the game's cover and the time of day. The app also finds them on CachyOS, where they have another name.

**OneXPlayer.** Only the models whose lights SteamOS has a driver for. On the others the app says that it cannot find them.

**Steam Deck.** It has no stick lights. The app shows its startup movies first.

**Zotac Zone.** SteamOS has a driver for its lights, but each color goes into their permanent memory, and most colors come out blue. So they are left alone for now.

**GPD, AYANEO, AYN Loki.** SteamOS has no driver for their lights. Other apps write to the chip that also steers the fan and the charging. That is not something to try without the device on the table.

## What is not proven yet

- Everything on any handheld other than the original Legion Go
- The battery of each controller and their turning off, in this app. Other makers read both on real devices
- The back buttons, on every handheld. The lines the app writes were read by InputPlumber itself, but no real button was pressed yet. The short check can settle that on yours. Holding a stick in one direction is the least certain job, because the real stick can interfere
- Two different sides on the Legion Go, which depends on the controllers' software
- Hearing the game, and feeling the vibration, on SteamOS
- The choice of microphone. The faults are reported on the Steam Deck; whether others have them too is not known
- Spin with sound on the Legion family: whether the rainbow keeps turning smoothly while its brightness changes
- Startup movies on a real device. Which file Steam looks for was read in Steam's own code
- Connecting lost controllers again. On a Legion Go 2 it helped its owners; whether the original needs it is not sure
- The vibration strength of a ROG Ally after sleep. Its controllers forget it, so the app sends it again
- Anything on Bazzite
- The second ways of the short check, and shaking the handheld through InputPlumber
- Turning files into movies inside Steam. It works in Chrome, which Steam's browser is based on
- Whether the controllers of the Legion family write every color change to their memory. That is why looks they can do by themselves are left to them

## Help with yours

Open **Advanced**, do the short check, then open **Help and feedback** and send [a report](https://github.com/BryanPuckettGH/glowy-legion/issues/new?template=handheld-report.yml). It says which light, button and sound files your handheld has. That is what it takes to add one.
