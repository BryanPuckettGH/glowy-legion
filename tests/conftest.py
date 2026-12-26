import logging
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "py_modules"), os.path.join(HERE, "..")]

# Decky provides this module on the device. Paths are set per test.
decky = types.ModuleType("decky")
decky.logger = logging.getLogger("decky")
decky.DECKY_PLUGIN_SETTINGS_DIR = decky.DECKY_PLUGIN_RUNTIME_DIR = decky.DECKY_PLUGIN_DIR = "/nonexistent"
decky.DECKY_HOME = decky.DECKY_USER_HOME = "/nonexistent"
decky.DECKY_PLUGIN_NAME, decky.DECKY_PLUGIN_VERSION = "Glowy Lights", "1.0.0"


async def emit(event, *args):
    decky.emitted.append((event, *args))
decky.emit, decky.emitted = emit, []
sys.modules["decky"] = decky

from glowy import hw, rings  # noqa: E402

hw.SETTLE_S = rings.FADE_S = 0          # nothing has to start up here; some tests set them

from glowy import counter  # noqa: E402


def no_internet(*args, **kw):
    raise OSError("no test asks the internet")
counter.count.__defaults__ = (no_internet,)
