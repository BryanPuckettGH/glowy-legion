"""The light engine: one thread that decides about 20 times a second what the rings
show. It sends something only when the color really changes, and leaves looks that the
controllers can do by themselves to the controllers.

Lights that write every change into their permanent memory (`rings.calm`) get one change
now and then, and nothing is drawn for them."""

import threading
import time

from . import colors as C, hw, looks, options
from .alarm import Alarm

ALARM_S = 1                    # an empty battery is noticed at least this quickly
SLOW = 0.4                     # seconds between two looks at the world, when nothing moves
CHECK_S = 2                    # is somebody else changing the lights?
ASK_S, ASK_LATER_S = 8, 300     # do the controllers still know what they should show?
WOKE = (1, 4, 10, 20)          # seconds after waking up when everything is said again
CONTESTED = 5                  # so many times within a minute, then we say so
GIVE_IN = 2                    # and calm lights are not fought over at all
TRY_S = 12                     # a color being tried out goes away by itself
LOW_BATTERY, VERY_HOT = 15, 90
REMIND_S, SELDOM_S = 20, 60    # low battery and heat repeat their message this often, and the controllers'
SOUND = ("music", "mic")
KEEP = {"short": 0.0, "normal": 0.8, "long": 0.93}      # what is left of a beat after one round
STAY = {"short": 0.3, "normal": 0.7, "long": 1.6}       # seconds a button press can be seen
BEAT_S = 0.4                   # colors never jump more often than this


class Engine:
    def __init__(self, s, rings, listener, rumble, pad, log=None, clock=time.monotonic, wall=time.time, slept=hw.slept):
        self.s, self.rings, self.listener, self.rumble, self.pad = s, rings, listener, rumble, pad
        self.log, self.clock = log or (lambda msg: None), clock
        self.wall = wall             # the time of day
        self.slept, self.asleep = slept, slept()
        self.cfg, self.alarm = None, Alarm(s)
        self.trial, self.trial_until = None, 0.0
        self.wake = threading.Event()
        self.stopping = False
        self.thread = None
        self.shown = {"left": "#000000", "right": "#000000", "spin": False, "why": "off"}
        self.problem = None
        self.fixes = []            # when we had to repeat ourselves
        self.guards = (looks.FlashGuard(), looks.FlashGuard())
        self.began = self.clock()
        self.key = None
        self.sensors_at = -1e9
        self.checked_at = self.asked_at = 0.0
        self.temp = self.pct = None
        self.cells_low = lambda: False       # is a controller nearly empty? see cells.py
        self.plugged = self.plugged_at = None
        self.full = False
        self.held = {}             # beats that are still fading
        self.beats, self.beat_at, self.beat_on, self.beat_key = 0, -1e9, False, None
        self.reminded = {}
        self.redo_at = []
        self.ask_s = ASK_S

    # -------------------------------------------------------- from the plugin
    def start(self):
        self.thread = threading.Thread(target=self._loop, name="glowy-lights", daemon=True)
        self.thread.start()

    def stop(self):
        """Ends the thread and gives the lights back."""
        self.stopping = True
        self.wake.set()
        if self.thread:
            self.thread.join(2)
        self._rest()
        return self.rings.give_back()

    def configure(self, cfg):
        self.cfg = cfg
        self.trial = None
        self.wake.set()

    def try_out(self, change, seconds=TRY_S):
        """Shows something else for a moment, while somebody is choosing."""
        self.trial, self.trial_until = change, self.clock() + seconds
        self.wake.set()

    def end_trial(self):
        self.trial = None
        self.wake.set()

    def redo(self, *delays):
        """Say everything again: the controllers may have forgotten it."""
        now = self.clock()
        self.redo_at = [now + d for d in delays or (0,)]
        self.wake.set()

    def woke(self):
        """The controllers start again after the device, some of them seconds later."""
        if self.pad:
            self.pad.active_at = self.clock()
        self.redo(*WOKE)

    # -------------------------------------------------------- the loop
    def _loop(self):
        while not self.stopping:
            try:
                pause = self.tick(self.clock())
            except Exception as e:   # the lights are never worth a crash
                self.log(f"lights: {type(e).__name__}: {e}")
                self.problem, pause = "error", 2
            end = self.clock() + pause
            while (left := end - self.clock()) > 0 and not self.wake.wait(min(left, ALARM_S)):
                if self._alarm(self.clock()):
                    break
            self.wake.clear()

    def _rest(self):
        self.listener.listen(None)
        self.rumble.close()

    def _alarm(self, now):
        return bool(self.cfg and self.cfg["flash_empty"]) and self.alarm.on(now, self.rings.calm)

    def _show_alarm(self, now):
        """Red, on and off once a second: easy to notice, and far from what is dangerous (see
        looks.FlashGuard). Lights that remember every change just stay red."""
        self._rest()
        if not self.rings.find() or not self.rings.borrow():
            return hw.SETTLE_S if self.rings.early else 1
        lit = self.rings.calm or now % 1 < 0.5
        ok = self.rings.color((255, 0, 0) if lit else (0, 0, 0))
        color = "#ff0000" if lit else "#000000"
        self.shown = {"left": color, "right": color, "spin": False, "why": "on"}
        self.problem, self.key = None if ok else self.rings.trouble, None        # what was there before begins anew
        return self.rings.fast

    def tick(self, now):
        cfg = self.cfg
        asleep = self.slept()
        if asleep - self.asleep > 1:
            self.woke()
        self.asleep = asleep
        trying = bool(cfg and self.trial and now < self.trial_until)
        if trying:
            cfg = {**cfg, **self.trial}
        if not trying and self._alarm(now):
            return self._show_alarm(now)
        if not cfg or cfg["mode"] is None:
            self._rest()
            self.rings.find()                 # only looks, so the panel knows what is there
            self.shown = {**self.shown, "left": "#000000", "right": "#000000", "spin": False, "why": "off"}
            self.problem = None if self.rings.give_back() else self.rings.trouble
            self.key = None
            return hw.SETTLE_S if self.rings.early else 5
        if not self.rings.find() or not self.rings.borrow():
            self.problem = None if self.rings.early else self.rings.trouble
            return hw.SETTLE_S if self.rings.early else 2
        self._look_around(now, cfg)
        if self.redo_at and now >= self.redo_at[0]:
            self.redo_at.pop(0)
            self.rings.state = None
        if not cfg["right_allowed"]:
            self.rings.leave_sides()

        if cfg["charge_glow"] and self.plugged and self.pct is not None and not trying:
            cfg = {**cfg, "mode": "react", "react": "battery"}      # also when they are off otherwise
        key = (cfg["mode"], cfg["look"], cfg["react"])
        if key != self.key:
            self.key, self.began = key, now
            self.held, self.beat_key = {}, None
        if self.rings.calm:
            self.problem = "contested" if len(self.fixes) >= CONTESTED else None
            return self._show_dark(cfg, False) if cfg["mode"] == "dark" else self._show_still(now, cfg)
        sound = cfg["react"] if cfg["mode"] == "react" and cfg["react"] in SOUND else None
        vibration = cfg["mode"] == "react" and cfg["react"] == "vibration" or cfg["mode"] != "dark" and cfg["also_vibration"]
        buttons = cfg["mode"] == "react" and cfg["react"] in ("buttons", "sticks")
        idle = False
        charging = cfg["charge_glow"] and self.plugged     # meant to be seen while it lies there
        if self.pad and (buttons or cfg["idle_min"]) and not charging:
            self.pad.poll(now)
            # Buttons that cannot be heard say nothing about whether somebody plays.
            idle = bool(cfg["idle_min"]) and self.pad.error is None and self.pad.heard and now - self.pad.active_at > cfg["idle_min"] * 60
        if cfg["mode"] == "dark" or idle:
            self._rest()
            return self._show_dark(cfg, idle)
        self.listener.listen(sound, cfg["sense"])
        level = self.rumble.read(now) if vibration else (0.0, 0.0)
        if not vibration:
            self.rumble.close()
        self.problem = (self.listener.error if sound else None) or (self.rumble.error if vibration else None) or (
            self.pad.error if buttons else None) or ("contested" if len(self.fixes) >= CONTESTED else None)
        return self._show(now, cfg, level, vibration)

    def _show_dark(self, cfg, idle):
        ok = self.rings.dark()
        self.shown = {"left": "#000000", "right": "#000000", "spin": False, "why": "idle" if idle else "dark"}
        self.problem = None if ok else self.rings.trouble
        return 0.25 if idle else 2

    def _look_around(self, now, cfg):
        if now - self.sensors_at >= 2:
            self.sensors_at = now
            t = hw.temperature(self.s)
            # Temperature jumps around; the lights should not.
            self.temp = t if t is None or self.temp is None else self.temp + (t - self.temp) * 0.4
            self.pct, plugged = hw.battery(self.s)
            if plugged and self.plugged is False:
                self.plugged_at = now
            self.plugged = plugged
            self.full = bool(plugged) and hw.charged(self.s)
        if now - self.checked_at >= CHECK_S:
            self.checked_at = now
            self.rumble.moved()
            self.fixes = [t for t in self.fixes if now - t < 60]
            if now - self.asked_at >= self.ask_s:
                self.asked_at = now
                if self.rings.forgotten():
                    self.rings.state = None
                    self.ask_s = min(self.ask_s * 2, ASK_LATER_S)      # no use in saying it all day
                else:
                    self.ask_s = ASK_S
            elif self.rings.changed_by_someone():
                self.fixes.append(now)
                if not self.rings.calm or len(self.fixes) <= GIVE_IN:
                    self.rings.state = None

    def _message(self, now, cfg):
        """Seconds into a message that goes on top of the look, with its color."""
        def reminder(name, on, every=REMIND_S):
            if not on:
                self.reminded.pop(name, None)
                return None
            at = self.reminded.setdefault(name, now)
            if now - at >= every:
                at = self.reminded[name] = now
            return now - at
        for name, on, color in (
                ("battery", cfg["also_battery"] and self.pct is not None and self.pct <= LOW_BATTERY and not self.plugged, looks.RED),
                ("cells", cfg["also_cells"] and self.cells_low(), looks.RED),
                ("hot", cfg["also_hot"] and self.temp is not None and self.temp >= VERY_HOT, (1, 0.4, 0))):
            since = reminder(name, on, SELDOM_S if name == "cells" else REMIND_S)
            if since is not None and since < 1.8:
                return since, color
        if cfg["also_charger"] and self.plugged_at is not None and now - self.plugged_at < 1.8:
            return now - self.plugged_at, looks.GREEN
        return None

    def _hold(self, name, v, fade):
        """Lets a beat fade more slowly."""
        left = self.held.get(name, 0.0) * KEEP[fade]
        self.held[name] = v = max(v, left if left > 0.02 else 0.0)
        return v

    def _beat(self, now, level=None, key=None):
        """Counts beats: a level that rises, or something with a new `key`."""
        if key is not None:
            new = key != self.beat_key
            self.beat_key = key
        else:
            new = level > 0.55 and not self.beat_on
            self.beat_on = level > (0.3 if self.beat_on else 0.55)
        if new and now - self.beat_at >= BEAT_S:
            self.beats, self.beat_at = self.beats + 1, now

    def _paint(self, cfg, o, t, c1, c2):
        """The colors: the person's own, a slow rainbow, or a new one with every beat."""
        if o.get("paint", "own") == "own":
            return c1, c2
        hue = t / looks.period(o["pace"], 60, 4) if o["paint"] == "flow" else self.beats * 0.382
        return (C.hsv(hue),) * 2, (C.hsv(hue + 0.3),) * 2

    def _show(self, now, cfg, level, vibration):
        t = now - self.began
        apart = cfg["right_allowed"]
        c1 = (C.parse(cfg["color"]), C.parse(cfg["color_right"]) if apart and cfg["color_right"] else C.parse(cfg["color"]))
        c2 = (C.parse(cfg["color2"]),) * 2
        brightness = self._brightness(cfg)
        message = self._message(now, cfg)
        busy = max(level) > 0 and cfg["also_vibration"] or message is not None
        look, react = cfg["look"], cfg["react"]
        o = options.of(cfg["opts"], look if cfg["mode"] == "look" else react)
        low = o.get("low", 0) / 100
        moving = True
        if cfg["mode"] == "look":
            if look in ("breathe", "heartbeat"):
                # The color changes where the light is lowest.
                self._beat(now, key=int(looks.breath(look, t, cfg["speed"])))
            c1, c2 = self._paint(cfg, o, t, c1, c2)
            pair = looks.look(look, t, c1, c2, cfg["speed"], low if "low" in o else None, o.get("mine", False))
            effect = looks.LOOKS[look]
            if look == "breathe" and "breathe" in cfg["opts"] and (o["paint"] != "own" or o["low"] != 4):
                effect = None                # the controllers know only the plain one
            plain = c1[0] == c1[1] or look in ("cycle", "spin")          # a rainbow has no color of one's own
            if effect in self.rings.effects and not busy and plain and look != "solid":
                return self._show_effect(cfg, look, effect, c1[0], brightness, pair, vibration)
            moving = look != "solid"
            pick = "brighter" if look == "storm" else "left"
        else:
            pick = "brighter"
            if react in SOUND:
                heard = {k: self._hold(k, v, o["fade"]) for k, v in self.listener.now.items()}
                self._beat(now, self.listener.now["loud"])
                if cfg["music_style"] == "spin" and "rainbow" in self.rings.effects and not busy:
                    return self._show_spin(now, cfg, low + (1 - low) * heard["loud"], brightness)
                c1, c2 = self._paint(cfg, o, t, c1, c2)
                pair = looks.music(cfg["music_style"], heard, c1, c2, low, [C.parse(o[k]) for k in ("calm", "middle", "loud")])
            elif react == "vibration":
                self._beat(now, max(level))
                c1, c2 = self._paint(cfg, o, t, c1, c2)
                pair = looks.vibration([self._hold(i, v, o["fade"]) for i, v in enumerate(level)], c1, c2, low)
            elif react == "buttons":
                since = None if self.pad.press_at is None else now - self.pad.press_at
                self._beat(now, key=self.pad.press_at or 0)
                c1, c2 = self._paint(cfg, o, t, c1, c2)
                pair = looks.press(since, self.pad.press_name, c1, low, o["letters"], STAY[o["fade"]])
            elif react == "sticks":
                pair = looks.sticks(self.pad.sticks, c1, low, o["style"] == "wheel")
            elif react == "daytime":
                h = time.localtime(self.wall())
                pair, moving = looks.daytime(h.tm_hour + h.tm_min / 60, self._steps(o), o["blend"]), False
            elif react == "temperature":
                pair, moving = looks.temperature(self.temp, self._steps(o), o["blend"]), False
            elif react == "battery":
                charging = bool(self.plugged) and not self.full
                o = {**o, **{k: C.parse(o[k]) for k in ("full", "half", "empty")}}
                pair, moving = looks.battery(self.pct, charging, t, o), charging or o["show"] == "count"
            else:
                a, b = (C.parse(v) for v in cfg["cover"] or (cfg["color"], cfg["color2"]))
                pair, pick = looks.look("duo", t, (a, a), (b, b), o["pace"]), "left"
        if max(level) > 0 and cfg["also_vibration"] and not (cfg["mode"] == "react" and react == "vibration"):
            pair, pick = looks.boost(level, pair), "brighter"      # either motor counts
        if message:
            pair = looks.pulses(*message, pair)
        if not apart:
            one = pair[0] if pick == "left" else max(pair, key=lambda c: C.luminance(C.linear(c)))
            pair = (one, one)
        out = [self._safe(g, now, C.linear(c, brightness)) for g, c in zip(self.guards, pair)]
        bytes_ = [tuple(round(v * 255) for v in c) for c in out]
        ok = self.rings.color(bytes_[0], bytes_[1] if apart else None)
        self._remember(pair, False, ok)
        # A color that the guard held back has to be let go again.
        settling = any(abs(C.luminance(C.linear(c, brightness)) - g.last) > 0.01 for c, g in zip(pair, self.guards))
        return self.rings.fast if moving or vibration or busy or settling else SLOW

    def _brightness(self, cfg):
        return cfg["brightness"] / 100 * (0.4 if cfg["save_battery"] and self.plugged is False else 1)

    def _show_still(self, now, cfg):
        """For calm lights: a color that rarely changes, or an effect of their own."""
        t, look, react = now - self.began, cfg["look"], cfg["react"]
        color, effect, speed, seen = C.parse(cfg["color"]), None, cfg["speed"], None
        if cfg["mode"] == "look":
            effect = looks.LOOKS[look] if look != "solid" else None
            seen = looks.look(look, t, (color,) * 2, (color,) * 2, speed)
        else:
            o = options.of(cfg["opts"], react)
            if react == "battery":
                o = {**o, **{k: C.parse(o[k]) for k in ("full", "half", "empty")}, "show": "dim" if o["show"] == "dim" else "color"}
                pct = None if self.pct is None else round(self.pct / 10) * 10       # ten changes until it is empty
                color = looks.battery(pct, False, t, o)[0]
                if self.plugged and not self.full and o["charge"] != "steady":
                    effect, speed = "breathe", o["pace"]
                    seen = looks.battery(pct, True, t, {**o, "charge": "pulse"})
            elif react == "daytime":
                color = looks.daytime(time.localtime(self.wall()).tm_hour, self._steps(o), False)[0]
            else:
                color = C.parse((cfg["cover"] or (cfg["color"],))[0])
        brightness = self._brightness(cfg)
        if effect in self.rings.effects:
            ok = self.rings.effect(effect, tuple(round(v * 255) for v in C.linear(color)), speed, max(1, round(brightness * 100)))
        else:
            seen = None
            ok = self.rings.color(tuple(round(v * 255) for v in C.linear(color, brightness)))
        self._remember(seen or (color, color), effect == "rainbow", ok)
        return 0.2 if seen else 1

    def _show_effect(self, cfg, look, effect, color, brightness, pair, vibration):
        rgb = tuple(round(v * 255) for v in C.linear(color))
        ok = self.rings.effect(effect, rgb, cfg["speed"], max(1, round(brightness * 100)))
        self._remember(pair, look == "spin", ok)
        return self.rings.fast if vibration or self.rings.turned is not None else 0.1

    @staticmethod
    def _steps(o):
        return [(at, C.parse(c)) for at, c in o["steps"]]

    def _show_spin(self, now, cfg, k, brightness):
        """The controllers turn the rainbow, the sound only makes it brighter."""
        k = self.guards[0].limit(now, k * brightness)
        percent = round(k * 20) * 5            # in steps, so they are not asked for every bit of it
        ok = self.rings.effect("rainbow", (255, 255, 255), cfg["speed"], percent)
        level = C.dim((1, 1, 1), k)
        self._remember((level, level), True, ok)
        return self.rings.fast

    def _remember(self, pair, spin, ok):
        self.shown = {"left": C.text(pair[0]), "right": C.text(pair[1]), "spin": spin, "why": "on"}
        if not ok:
            self.problem = self.rings.trouble

    @staticmethod
    def _safe(guard, now, lin):
        want = C.luminance(lin)
        may = guard.limit(now, want)
        return lin if want <= may or want == 0 else tuple(v * may / want for v in lin)
