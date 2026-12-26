"""What this app can do on each handheld. Who the device is comes from devices.py.

Where the facts come from: the Linux drivers hid-lenovo-go, hid-lenovo-go-s, hid-msi and
hid-oxp, and for the ROG Ally the protocol notes of HueSync and Ally LEDs (see README).
Only the original Legion Go was ever in anybody's hands while this was written.
"""

from dataclasses import dataclass, replace

from . import hw
from .controls import CONTROLS, LIGHTS_ONLY
from .pad import BACK
from .looks import LOOKS, REACTS
from .rings import NoLights, Rings
from .rings_ally import AllyRings
from .rings_plain import PlainRings

LENOVO = ("17ef", ("6182", "6183", "6184", "6185", "61eb", "61ec", "61ed", "61ee"))
GO_S = ("1a86", ("e310", "e311"))
CLAW = ("0db0", ("1901", "1902", "1903"))
ALLY = ("0b05", ("1abe", "1b4c"))
OXP = ("1a86", ("fe00",))
XBOX = ("045e", ("028e",))               # how the first ROG Ally's buttons call themselves

# The back buttons: what they are called here, and what InputPlumber calls them (see plumber.py).
# Which of them there really are, InputPlumber says itself.
GO_BACK = {"left": {"Y1": "LeftPaddle1", "Y2": "LeftPaddle2"},
           "right": {"Y3": "RightPaddle1", "M1": "LeftStickTouch", "M2": "RightStickTouch", "M3": "RightPaddle2"}}
GO_S_BACK = {"left": {"Y1": "LeftPaddle1"}, "right": {"Y2": "RightPaddle1"}}
STEAM_BACK = {"left": {"L4": "LeftPaddle1", "L5": "LeftPaddle2"}, "right": {"R4": "RightPaddle1", "R5": "RightPaddle2"}}     # as Steam calls them

# On a device that writes every change into its permanent memory, lights must not be
# animated by us. These need no more than a few changes a day.
CALM_LOOKS = ("solid", "breathe", "cycle", "spin")
CALM_REACTS = ("battery", "cover", "daytime")


@dataclass(frozen=True)
class Gear:
    rings: str = None           # which way to the lights, see make_rings below
    led: tuple = ()             # names of the lights in /sys/class/leds
    sides: object = False       # two colors at once? None: ask the person to look
    calm: bool = False          # only changes now and then
    back: dict = None           # the back buttons, which get their jobs through InputPlumber
    remap: bool = False         # where that is not used: the controllers take Lenovo's commands
    direct: bool = False        # they take Lenovo's commands for the lights too
    reads: str = None           # where button presses come from: the controllers, or SteamOS's own gamepad
    rumble: tuple = None        # (kind of message, USB ids)
    usb: tuple = None           # to notice controllers that come and go
    controls: str = None        # the settings of its controllers, see controls.py
    detach: bool = False        # controllers that come off, with batteries of their own
    rare: bool = False          # SteamOS has no driver for these lights; somebody may have added one

    @property
    def lights(self):
        return self.rings is not None


GO = Gear("lenovo", ("go:rgb:joystick_rings",), None, back=GO_BACK, remap=True, direct=True, reads="lenovo", rumble=("xbox", LENOVO), usb=LENOVO, controls="lenovo", detach=True)
# Same driver and same messages, but nobody has seen it take the direct commands (jobs
# stored in the controllers, two sides). So those stay with the original until a report says they work.
GO_2 = replace(GO, sides=False, remap=False, direct=False)
NONE = Gear()
OTHER = Gear(back=STEAM_BACK)
FAMILIES = {
    "legion": Gear("lenovo", ("go_s:rgb:joystick_rings",), back=GO_S_BACK, reads="gamepad", rumble=("xbox", GO_S), usb=GO_S, controls="go_s"),
    "ally": Gear("ally", ("ally:rgb:joystick_rings",), True, back=STEAM_BACK, reads="gamepad", rumble=("asus", ALLY), usb=ALLY, controls="asus"),
    # Bazzite gives the lights of these two the name that a Legion Go has on SteamOS.
    "claw": Gear("plain", ("msi_claw:rgb:joystick_rings", "go:rgb:joystick_rings"), calm=True, back=STEAM_BACK, usb=CLAW, controls="msi"),
    "onexplayer": Gear("plain", ("oxp:rgb:joystick_rings", "go:rgb:joystick_rings"), back=STEAM_BACK, reads="gamepad", rumble=("xbox", XBOX), usb=OXP, controls="oxp"),
    "ayaneo": Gear("plain", ("ayaneo:rgb:joystick_rings",), back=STEAM_BACK, reads="gamepad", rumble=("xbox", XBOX), rare=True),
    "deck": NONE, "zotac": OTHER, "gpd": OTHER, "ayn": OTHER,       # Steam itself has the back buttons of a Steam Deck
}
MODELS = {
    "go1": GO, "go2": GO_2,
    "ally": Gear("ally", ("ally:rgb:joystick_rings",), True, back=STEAM_BACK, reads="gamepad", rumble=("xbox", XBOX), usb=ALLY, controls="asus"),
    # The newest one: its right stick goes dark when the two sides are named.
    "xbox_ally_x20": Gear("ally", ("ally:rgb:joystick_rings",), back=STEAM_BACK, reads="gamepad", rumble=("asus", ALLY), usb=ALLY, controls="asus"),
}


def of(device):
    """On a handheld nobody has described: nothing of its own. Startup movies and the microphone
    belong to SteamOS, so they are there on every one."""
    if not device["id"]:
        return NONE
    return MODELS.get(device["id"]) or FAMILIES.get(device["family"], NONE)


SHARED = ("go:rgb:joystick_rings",)       # lights of three makers have this name on Bazzite


def for_picked(gear, s):
    """(what a handheld that somebody picked by hand may do, was it found?) Its controllers have
    to be there, or lights that only it has. So a wrong pick changes nothing, and an MSI Claw is
    never taken for something that may draw moving pictures. The back buttons need no such
    proof, because InputPlumber says itself whose they are. The direct commands of the original
    Legion Go stay with one that says so itself: a Legion Go 2 has controllers of the same name."""
    if not gear.lights and not gear.controls:
        return gear, True
    if gear is GO:
        gear = GO_2
    if gear.usb and hw.find_usb(s, gear.usb) or gear.rings == "plain" and any(s.glob(f"/sys/class/leds/{n}*") for n in gear.led if n not in SHARED):
        return gear, True
    return Gear(back=gear.back), False


def without_buttons(gear):
    """Once Remappy Buttons has the back buttons, the vibration and the touchpad, see handover.py."""
    return replace(gear, back=None, remap=False, controls=LIGHTS_ONLY.get(gear.controls))


def looks(gear, effects):
    """`effects`: what the lights can do by themselves. A rainbow that goes round always
    needs that. The rest can be drawn by us, but not on a calm device."""
    if not gear or not gear.lights:
        return []
    if gear.calm:
        return [n for n in CALM_LOOKS if n == "solid" or LOOKS[n] in effects]
    return [n for n in LOOKS if n != "spin" or LOOKS[n] in effects]


def reacts(gear):
    if not gear or not gear.lights:
        return []
    if gear.calm:
        return list(CALM_REACTS)
    without = (() if gear.rumble else ("vibration",)) + (() if gear.reads else ("buttons", "sticks"))
    return [n for n in REACTS if n not in without]


def extras(gear):
    """The light messages and helpers that make sense here."""
    if not gear or not gear.lights:
        return []
    if gear.calm:
        return ["flash_empty", "charge_glow", "save_battery"]
    return (["also_vibration"] if gear.rumble else []) + (["idle_min"] if gear.reads else []) + (["also_cells"] if gear.detach else []) + [
        "flash_empty", "charge_glow", "also_battery", "also_charger", "also_hot", "save_battery"]


def can(gear, effects, found=True, back=None):
    """For the panel: what to show, and what to leave out. `found`: were the lights ever there?
    Controllers that come off may only be away, so then it does not matter. `back`: the back
    buttons that InputPlumber offers, by side."""
    lights = bool(gear and gear.lights)
    if lights and not found and not gear.detach:
        return {**can(replace(gear, rings=None), effects, back=back), "missing": not gear.rare}
    more = any((back or {}).values())
    if not more:
        back = {side: [b for b in BACK if BACK[b][0] == side] for side in ("left", "right")} if gear and gear.remap else {}
    return {"lights": lights, "missing": False, "looks": looks(gear, effects), "reacts": reacts(gear), "extras": extras(gear),
            "drawn": lights and not gear.calm, "sides": gear.sides if gear else False,
            "remap": bool(back), "back": back, "more_jobs": more, "controls": list(CONTROLS.get(gear.controls, ())) if gear else [], "detach": bool(gear and gear.detach)}


def fit(lights, can):
    """Moves a choice from another handheld to something this one can show."""
    out = dict(lights)
    if not can["lights"]:
        out["mode"] = None
    for key in ("look", "react"):
        if can[key + "s"] and out[key] not in can[key + "s"]:
            out[key] = can[key + "s"][0]
    if out["music_style"] == "spin" and "spin" not in can["looks"]:
        out["music_style"] = "pulse"
    if can["sides"] is False:
        out["color_right"] = None
    return out


def make_rings(gear, s, memory, write_raw, log=None):
    if not gear or not gear.lights:
        return NoLights()
    if gear.rings == "ally":
        # Somebody may have added a driver that borrows the Legion Go S's name, so that Steam
        # shows its own light settings. Then the lights are ordinary ones.
        if s.glob("/sys/class/leds/go_s:rgb:joystick_rings*") or s.glob("/sys/class/leds/asus:rgb:joystick_rings*"):
            return PlainRings(s, memory, ("go_s:rgb:joystick_rings", "asus:rgb:joystick_rings"), log=log)
        return AllyRings(s, memory, ALLY, gear.led, gear.sides is True, log)
    if gear.rings == "plain":
        return PlainRings(s, memory, gear.led, gear.calm, log)
    return Rings(s, memory, write_raw, log, gear.led, gear.direct)
