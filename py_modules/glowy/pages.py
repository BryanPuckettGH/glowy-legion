"""The two pages a phone can open, see phone.py. They load nothing from the internet."""

import html

MAX_BYTES = 200_000_000
FORM = "https://github.com/BryanPuckettGH/glowy-legion/issues/new?template=handheld-report.yml"

# The same drawing as GlowyLogo in src/logo.tsx.
LOGO = """<svg class="logo" viewBox="0 0 64 64" aria-hidden="true"><defs>
<linearGradient id="t" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#33244a"/><stop offset="1" stop-color="#110b18"/></linearGradient>
<linearGradient id="r" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#a78bfa"/><stop offset="1" stop-color="#f472b6"/></linearGradient>
<radialGradient id="g"><stop offset=".3" stop-color="#d28adf" stop-opacity=".6"/><stop offset="1" stop-color="#c084fc" stop-opacity="0"/></radialGradient></defs>
<rect x="1" y="1" width="62" height="62" rx="15" fill="url(#t)" stroke="#c58af0" stroke-opacity=".5" stroke-width="1.5"/>
<circle cx="32" cy="38" r="25" fill="url(#g)"/>
<path d="M32 19 V9 M20 20.5 L15.5 12.5 M44 20.5 L48.5 12.5" stroke="#f3d3fb" stroke-width="3.4" stroke-linecap="round"/>
<path d="M19 27 H45 C52 27 56 36 56 44 C56 51 49 53 45 47 L43 44.5 H21 L19 47 C15 53 8 51 8 44 C8 36 12 27 19 27 Z" fill="url(#r)"/>
<g fill="#1c1228"><path d="M19.4 31.5h3.6v3h3v3.6h-3v3h-3.6v-3h-3v-3.6h3z"/><circle cx="42.5" cy="33" r="2.4"/><circle cx="46.8" cy="37.6" r="2.4"/></g></svg>"""

FRAME = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Glowy Legion</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0d0a16;color:#fff;
font:17px/1.45 system-ui,sans-serif}main{width:min(420px,92vw);text-align:center;padding:28px 0}
h1{font-size:26px;margin:18px 0 6px}p{color:#b9b2cc;margin:0 0 22px}
.logo{width:92px;height:92px;border-radius:22px;box-shadow:0 0 44px #a78bfa66}
label,button{display:block;width:100%;padding:18px;border:0;border-radius:14px;background:linear-gradient(90deg,#a78bfa,#f472b6);color:#160d22;
font:700 19px/1.3 system-ui,sans-serif}input{position:absolute;opacity:0;width:1px;height:1px}
input:focus-visible+label,button:focus-visible{outline:3px solid #fff}
#bar{height:10px;border-radius:5px;background:#ffffff1f;overflow:hidden;margin:22px 0 10px;visibility:hidden}
#bar i{display:block;height:100%;width:0;background:#f472b6;transition:width .2s}#say{min-height:3em;color:#fff}
ol{text-align:left;color:#d9d3ea;padding-left:22px;margin:0 0 22px}li{margin:6px 0}
textarea{width:100%;height:38vh;margin-top:22px;padding:12px;border-radius:12px;border:1px solid #ffffff2a;background:#161022;color:#cfc7e2;
font:12px/1.45 ui-monospace,monospace;white-space:pre}
</style><main>LOGO BODY</html>"""

MOVIE = """<h1>Your own startup movie</h1>
<p>Pick a GIF, a picture or a short video. It goes straight to your DEVICE over Wi-Fi, not to the internet, and plays each time it starts.</p>
<input id="f" type="file" accept="image/gif,image/jpeg,image/png,image/webp,video/*"><label for="f" id="l">Choose from this phone</label>
<div id="bar"><i></i></div><div id="say" role="status"></div></main><script>
const $=i=>document.getElementById(i),bar=$("bar"),say=t=>$("say").textContent=t;
const words={working:"Got it. Your DEVICE is turning it into a startup movie.",done:"Done! Look at your DEVICE.",
failed:"That one did not work. Try another file.",big:"That file is too big. Try a shorter one.",
closed:"The window on your DEVICE was closed. Open it again and scan the new code."};
async function wait(){try{const s=await(await fetch("state")).text();if(s==="waiting")return;say(words[s]||"");
if(s==="working")setTimeout(wait,1000)}catch{say(words.closed)}}
$("f").onchange=()=>{const f=$("f").files[0];if(!f)return;$("f").value="";if(f.size>MAX){say(words.big);return}
const x=new XMLHttpRequest();x.open("PUT","file");x.upload.onprogress=e=>{bar.firstChild.style.width=100*e.loaded/e.total+"%"};
x.onload=()=>x.status===200?wait():say(words[x.responseText]||words.failed);x.onerror=()=>say(words.closed);
bar.style.visibility="visible";say("Sending ...");x.setRequestHeader("X-Name",encodeURIComponent(f.name.slice(0,80)));x.send(f)};
</script>"""

REPORT = """<h1>Thank you for helping!</h1>
<p>This is what the app sees on your DEVICE. There is no name, serial number or address in it. Have a look below.</p>
<ol><li>Press the button. It copies the report and opens a form on GitHub.</li><li>Paste the report there and say what worked.</li>
<li>Send it. You need a GitHub account, it is free.</li></ol>
<button id="b">Copy and open the form</button><div id="say" role="status"></div>
<textarea id="t" readonly aria-label="The report">TEXT</textarea></main><script>
const $=i=>document.getElementById(i);
$("b").onclick=()=>{const t=$("t");t.focus();t.select();t.setSelectionRange(0,t.value.length);let ok=false;
try{ok=document.execCommand("copy")}catch{}
$("say").textContent=ok?"Copied. Now paste it into the form.":"Copying did not work here. Select the text below and copy it by hand.";
if(ok)setTimeout(()=>window.open("FORM","_blank")||(location.href="FORM"),700)};
</script>"""


def movie(device):
    return FRAME.replace("LOGO", LOGO).replace("BODY", MOVIE).replace("DEVICE", html.escape(device)).replace("MAX", str(MAX_BYTES))


def report(device, text):
    # The report goes in last, so that nothing in it is taken for a place to fill in.
    return FRAME.replace("LOGO", LOGO).replace("BODY", REPORT).replace("DEVICE", html.escape(device)).replace("FORM", FORM).replace("TEXT", html.escape(text))
