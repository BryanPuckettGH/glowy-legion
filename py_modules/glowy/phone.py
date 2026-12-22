"""Sending a GIF, picture or video from a phone to the Legion Go.

A tiny web page on the home network, open only while the window with the QR code is.
The address holds a random key, takes one file at a time, and closes by itself.
"""

import asyncio
import os
import secrets
import socket
import time

from . import hw

MAX_BYTES = 200_000_000
OPEN_S = 600
PORTS = range(8480, 8490)
FIREWALL = "firewall-cmd"

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Glowy Legion</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0d0a16;color:#fff;
font:17px/1.45 system-ui,sans-serif}main{width:min(420px,92vw);text-align:center;padding:28px 0}
h1{font-size:26px;margin:18px 0 6px}p{color:#b9b2cc;margin:0 0 22px}
.ring{width:84px;height:84px;margin:auto;border-radius:50%;padding:9px;background:linear-gradient(135deg,#a78bfa,#f472b6);
box-shadow:0 0 40px #a78bfa88}.ring i{display:block;height:100%;border-radius:50%;background:#0d0a16}
label{display:block;padding:18px;border-radius:14px;background:linear-gradient(90deg,#a78bfa,#f472b6);color:#160d22;
font-weight:700;font-size:19px}input{position:absolute;opacity:0;width:1px;height:1px}
input:focus-visible+label{outline:3px solid #fff}
#bar{height:10px;border-radius:5px;background:#ffffff1f;overflow:hidden;margin:22px 0 10px;visibility:hidden}
#bar i{display:block;height:100%;width:0;background:#f472b6;transition:width .2s}#say{min-height:3em;color:#fff}
</style><main><div class="ring"><i></i></div><h1>Your own startup movie</h1>
<p>Pick a GIF, a picture or a short video. It goes straight to your Legion Go over Wi-Fi, not to the internet, and plays each time it starts.</p>
<input id="f" type="file" accept="image/gif,image/jpeg,image/png,image/webp,video/*"><label for="f" id="l">Choose from this phone</label>
<div id="bar"><i></i></div><div id="say" role="status"></div></main><script>
const $=i=>document.getElementById(i),bar=$("bar"),say=t=>$("say").textContent=t;
const words={working:"Got it. The Legion Go is turning it into a startup movie.",done:"Done! Look at your Legion Go.",
failed:"That one did not work. Try another file.",big:"That file is too big. Try a shorter one.",
closed:"The window on the Legion Go was closed. Open it again and scan the new code."};
async function wait(){try{const s=await(await fetch("state")).text();if(s==="waiting")return;say(words[s]||"");
if(s==="working")setTimeout(wait,1000)}catch{say(words.closed)}}
$("f").onchange=()=>{const f=$("f").files[0];if(!f)return;$("f").value="";if(f.size>MAX){say(words.big);return}
const x=new XMLHttpRequest();x.open("PUT","file");x.upload.onprogress=e=>{bar.firstChild.style.width=100*e.loaded/e.total+"%"};
x.onload=()=>x.status===200?wait():say(words[x.responseText]||words.failed);x.onerror=()=>say(words.closed);
bar.style.visibility="visible";say("Sending ...");x.setRequestHeader("X-Name",encodeURIComponent(f.name.slice(0,80)));x.send(f)};
</script></html>""".replace("MAX", str(MAX_BYTES))


def my_address():
    """The address other devices at home can reach. Nothing is sent by this."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))      # an address that exists nowhere
            address = s.getsockname()[0]
        except OSError:
            return None
    return None if address.startswith("127.") else address


class Phone:
    def __init__(self, target, got, log=None, address=my_address):
        """`got(name)` is called once a whole file is in `target`. It returns the next state."""
        self.target, self.got, self.address = target, got, address
        self.log = log or (lambda msg: None)
        self.server = self.timer = None
        self.key = self.url = None
        self.state = "closed"        # closed, waiting, receiving, working, done, failed
        self.percent = 0
        self.busy = False

    async def open(self):
        """Returns the address for the QR code, or None without a network."""
        await self.close()
        host = self.address()
        if not host:
            return None
        self.key = secrets.token_urlsafe(9)
        for port in PORTS:
            try:
                self.server = await asyncio.start_server(self._serve, host, port, limit=16384)
                break
            except OSError as e:
                self.log(f"phone page: {e}")
        if not self.server:
            return None
        await asyncio.to_thread(self._let_in, port)
        self.url, self.state = f"http://{host}:{port}/{self.key}/", "waiting"
        self.timer = asyncio.get_running_loop().call_later(OPEN_S, lambda: asyncio.ensure_future(self.close()))
        return self.url

    @staticmethod
    def _let_in(port):
        """A firewall that runs gets a gap for ten minutes. It closes by itself."""
        if hw.run(FIREWALL, "--state"):
            hw.run(FIREWALL, f"--add-port={port}/tcp", f"--timeout={OPEN_S}")

    async def close(self):
        if self.timer:
            self.timer.cancel()
        if self.server:
            self.server.close()
        self.server = self.timer = self.key = self.url = None
        self.state, self.percent = "closed", 0

    async def _serve(self, r, w):
        try:
            head = (await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 15)).decode("latin-1").split("\r\n")
            method, path = (head[0].split(" ") + ["", ""])[:2]
            headers = {k.strip().lower(): v.strip() for k, _, v in (h.partition(":") for h in head[1:])}
            start = f"/{self.key}/"
            if not self.key or not secrets.compare_digest(path[:len(start)].encode(), start.encode()):
                await self._answer(w, 404, "closed")
            elif method == "GET" and path == start:
                await self._answer(w, 200, PAGE, "text/html")
            elif method == "GET" and path == start + "state":
                await self._answer(w, 200, "working" if self.state == "receiving" else self.state)
            elif method == "PUT" and path == start + "file":
                await self._receive(r, w, headers)
            else:
                await self._answer(w, 404, "closed")
        except (OSError, ValueError, asyncio.IncompleteReadError, asyncio.LimitOverrunError, asyncio.TimeoutError):
            pass
        finally:
            w.close()

    @staticmethod
    async def _answer(w, code, text, kind="text/plain"):
        body = text.encode()
        w.write(f"HTTP/1.1 {code} OK\r\nContent-Type: {kind}; charset=utf-8\r\nContent-Length: {len(body)}\r\n"
                "Cache-Control: no-store\r\nReferrer-Policy: no-referrer\r\nX-Content-Type-Options: nosniff\r\n"
                "Connection: close\r\n\r\n".encode() + body)
        await w.drain()

    async def _receive(self, r, w, headers):
        size = int(headers.get("content-length", 0))
        if self.busy or self.state == "working":
            return await self._answer(w, 409, "failed")
        if not 0 < size <= MAX_BYTES:
            return await self._answer(w, 413, "big" if size else "failed")
        self.busy, self.state, self.percent, key, left = True, "receiving", 0, self.key, size
        part = self.target + ".part"
        try:
            os.makedirs(os.path.dirname(part), exist_ok=True)
            with open(part, "wb") as f:
                while left:
                    data = await asyncio.wait_for(r.read(min(left, 1 << 18)), 30)
                    if not data or self.key != key:
                        raise OSError("the phone stopped sending")
                    f.write(data)
                    left -= len(data)
                    self.percent = round(100 * (size - left) / size)
            os.replace(part, self.target)
            self.state = self.got(headers.get("x-name", ""))
            await self._answer(w, 200, self.state)
        except (OSError, asyncio.TimeoutError):
            if self.key == key:
                self.state = "waiting"
            raise
        finally:
            self.busy = False
            if os.path.exists(part):
                os.remove(part)
