"""IRIS calls the owner, free.

1. Ring: an urgent push through ntfy (free app, no account) rings the owner's phone. The alert says
   only "IRIS is calling" plus a one-time link; never the reason or any personal data, because the
   ntfy server can read alerts.
2. Answer: the link opens a call page on this laptop through Tailscale Serve (a free private network
   between the owner's own devices). The call server listens on 127.0.0.1 only; nothing is exposed
   to the public internet.
3. Talk: hold to speak; local Whisper transcribes, IRIS's isolated phone assistant answers (no files,
   mail, tools or computer control on a call), and the reply is spoken in the Fish voice or, without
   Fish, the phone's own voice.

Who can answer: the one-time link (unguessable, expires after 2 minutes unanswered, single call) AND
Tailscale's signed-in user header, which must be the owner's login. Calls end after 15 minutes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
import threading
import time
from urllib.parse import urlsplit
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PORT = 8768
RING_SECONDS = 120
CALL_SECONDS = 15 * 60
MAX_TURNS = 30
MAX_AUDIO = 1100000
SETTINGS = ("IRIS_CALL_NTFY_TOPIC", "IRIS_CALL_NTFY_SERVER", "IRIS_CALL_PUBLIC_URL", "IRIS_CALL_OWNER_LOGIN",
            "IRIS_CALL_PORT")


class CallError(RuntimeError):
    """A call could not be placed; the message never contains the ntfy topic."""


@dataclass(frozen=True)
class CallConfig:
    topic: str
    public_url: str
    owner_login: str
    server: str = "https://ntfy.sh"
    port: int = DEFAULT_PORT

    @property
    def host(self) -> str:
        return urlsplit(self.public_url).netloc.lower()

    @classmethod
    def from_settings(cls, settings) -> "CallConfig":
        get = lambda name: str(settings.get(name, "") or "").strip()
        topic, url, login = get("IRIS_CALL_NTFY_TOPIC"), get("IRIS_CALL_PUBLIC_URL").rstrip("/"), get("IRIS_CALL_OWNER_LOGIN")
        server = (get("IRIS_CALL_NTFY_SERVER") or "https://ntfy.sh").rstrip("/")
        if not (topic and url and login):
            raise CallError("Calling is not set up. Run: python -m iris.call setup")
        if not re.fullmatch(r"[A-Za-z0-9_-]{24,64}", topic):
            raise CallError("The ntfy topic must be 24-64 letters, digits, - or _. Run setup again.")
        for value in (url, server):
            if urlsplit(value).scheme != "https" or not urlsplit(value).netloc:
                raise CallError("Call addresses must start with https://. Run setup again.")
        port = int(get("IRIS_CALL_PORT") or DEFAULT_PORT)
        if not 1024 < port < 65536:
            raise CallError("IRIS_CALL_PORT must be 1025-65535.")
        return cls(topic, url, login.lower(), server, port)


# --- ringing -----------------------------------------------------------------------------

ALERTS = {"call": "IRIS is calling. Tap to answer.",
          "missed": "Missed call from IRIS. Open IRIS on your laptop.",
          "notice": "IRIS has an update for you. Ask IRIS \"what's new?\" on your laptop."}


def ring(config: CallConfig, call_url: str, *, opener=None, missed: bool = False, kind: str | None = None) -> None:
    """Ring the phone (urgent ntfy push), or send a quiet notice. Alerts carry no personal data."""
    from iris.security.guard import LockdownActive, ensure_not_locked, guard_outgoing
    kind = kind or ("missed" if missed else "call")
    missed = kind != "call"
    body = ALERTS[kind]
    try:
        ensure_not_locked("ntfy (phone alerts)")
        guard_outgoing(body + call_url, "ntfy (phone alerts)")
    except LockdownActive as locked:
        raise CallError(str(locked)) from None
    headers = {"Title": "IRIS", "Priority": "3" if missed else "5",
               "Tags": {"call": "telephone_receiver", "missed": "telephone", "notice": "bell"}[kind],
               "User-Agent": "IRIS"}
    if not missed:
        headers["Click"] = call_url
        headers["Actions"] = f"view, Answer, {call_url}, clear=true"
    request = urllib.request.Request(f"{config.server}/{config.topic}", data=body.encode("utf-8"),
                                     headers=headers, method="POST")
    try:
        with (opener or urllib.request.build_opener()).open(request, timeout=15) as response:
            if not 200 <= response.status < 300:
                raise CallError(f"The phone alert service answered {response.status}.")
    except urllib.error.HTTPError as error:
        raise CallError(f"The phone alert service answered {error.code}.") from None
    except (urllib.error.URLError, OSError):
        raise CallError("The phone alert service could not be reached.") from None


# --- one call ----------------------------------------------------------------------------

@dataclass
class Call:
    reason: str
    token: str = field(default_factory=lambda: secrets.token_urlsafe(24))
    state: str = "ringing"                      # ringing -> answered -> ended
    created: float = field(default_factory=time.monotonic)
    answered_at: float | None = None
    history: list = field(default_factory=list)  # (role, text) for the phone assistant
    replies: dict = field(default_factory=dict)  # id -> text to speak
    turns: int = 0

    def expired(self, now=None) -> bool:
        now = time.monotonic() if now is None else now
        if self.state == "ringing":
            return now - self.created > RING_SECONDS
        return self.state == "ended" or (self.answered_at is not None and now - self.answered_at > CALL_SECONDS)

    def remember(self, text: str) -> str:
        identifier = str(len(self.replies) + 1)
        self.replies[identifier] = text
        return identifier


class CallServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, config: CallConfig, call: Call, settings, *, assistant=None, transcribe=None, speak=None):
        super().__init__(("127.0.0.1", config.port), CallHandler)
        self.config, self.call, self.settings = config, call, dict(settings)
        self.assistant, self._transcribe, self._speak = assistant, transcribe, speak
        self.lock = threading.Lock()

    # Pluggable for tests; the defaults use IRIS's local Whisper, phone assistant and Fish voice.
    def transcribe(self, audio: bytes) -> str:
        if self._transcribe:
            return self._transcribe(audio)
        from iris.desktop.recognition import transcribe
        return transcribe(dict(self.settings, IRIS_STT_PROVIDER="local"), audio, "audio/wav")

    def answer(self, text: str) -> str:
        if self.assistant is None:
            from iris.phone.assistant import PhoneAssistant
            self.assistant = PhoneAssistant(self.settings)
        return self.assistant.reply(text, self.call.history, "voice", allow_search=False)

    def speech(self, text: str) -> bytes | None:
        """Fish voice audio (mp3), or None to let the phone speak it with its own voice."""
        if self._speak:
            return self._speak(text)
        if not self.settings.get("IRIS_FISH_API_KEY") or str(self.settings.get("IRIS_TTS_PROVIDER", "")).lower() == "device":
            return None
        from iris.desktop.server import voice_cost, voice_request
        from iris.usage import default_usage
        try:  # a ledger or free-only refusal is a ValueError: the phone then uses its own voice
            with default_usage().reserve("fish_tts", voice_cost(self.settings)), urllib.request.urlopen(voice_request(self.settings, text), timeout=30) as response:
                data = response.read(4 * 1024 * 1024)
            return data if data[:1] not in (b"{", b"[") else None
        except (urllib.error.URLError, OSError, ValueError):
            return None


class CallHandler(BaseHTTPRequestHandler):
    server: CallServer
    # Headers and body leave in one write: a separately sent body was sometimes lost on localhost
    # and the reader hung until its timeout (reproduced with a bare stdlib server, 2026-12-30).
    wbufsize = 65536

    def log_message(self, *args):  # no request logging: paths contain the one-time token
        pass

    # --- checks shared by every request --------------------------------------------------
    def _allowed(self) -> bool:
        config, call = self.server.config, self.server.call
        match = re.fullmatch(r"/call/([A-Za-z0-9_-]{20,64})(/.*)?", self.path.split("?", 1)[0])
        host = str(self.headers.get("Host", "")).lower()
        login = str(self.headers.get("Tailscale-User-Login", "")).strip().lower()
        if (not match or not secrets.compare_digest(match.group(1), call.token) or host != config.host
                or not login or not secrets.compare_digest(login, config.owner_login)):
            self._send(404, b"Not found.", "text/plain")
            return False
        if call.expired():
            self._send(410, b"This call has ended.", "text/plain")
            return False
        self.route = match.group(2) or "/"
        return True

    def _send(self, status, body: bytes, kind="application/json", extra=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, value):
        self._send(status, json.dumps(value).encode("utf-8"))

    # --- routes ----------------------------------------------------------------------------
    def do_GET(self):
        if not self._allowed():
            return
        call = self.server.call
        if self.route == "/":
            nonce = secrets.token_urlsafe(16)
            page = CALL_PAGE.replace("{{nonce}}", nonce).replace("{{base}}", f"/call/{call.token}")
            self._send(200, page.encode("utf-8"), "text/html; charset=utf-8", {
                "Content-Security-Policy": (f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; "
                                            "connect-src 'self'; media-src 'self' blob:; base-uri 'none'; form-action 'none'"),
                "Permissions-Policy": "microphone=(self)"})
            return
        said = re.fullmatch(r"/say/(\d{1,3})", self.route)
        if said and said.group(1) in call.replies:
            audio = self.server.speech(call.replies[said.group(1)])
            if audio:
                self._send(200, audio, "audio/mpeg")
            else:
                self._send(204, b"", "text/plain")
            return
        self._send(404, b"Not found.", "text/plain")

    def do_POST(self):
        if not self._allowed():
            return
        if self.headers.get("X-IRIS-Call") != "1":  # blocks simple cross-site form posts
            self._send(403, b"Forbidden.", "text/plain")
            return
        call, server = self.server.call, self.server
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_AUDIO:
            self._send(413, b"Too long.", "text/plain")
            return
        body = self.rfile.read(length) if length else b""
        with server.lock:
            if self.route == "/answer":
                if call.state == "ringing":
                    call.state, call.answered_at = "answered", time.monotonic()
                greeting = call.reason or "IRIS here, sir. What can I do for you?"
                call.history.append(("assistant", greeting))
                self._json(200, {"iris": greeting, "say": call.remember(greeting)})
                return
            if call.state != "answered":
                self._send(409, b"Answer the call first.", "text/plain")
                return
            if self.route == "/hangup":
                call.state = "ended"
                self._json(200, {"ended": True})
                return
            if self.route == "/turn":
                if call.turns >= MAX_TURNS:
                    call.state = "ended"
                    self._json(200, {"iris": "That's the limit for one call, sir. Ring off and call again if needed.",
                                     "ended": True})
                    return
                try:
                    heard = server.transcribe(body).strip()
                except ValueError as error:
                    self._json(200, {"you": "", "iris": f"I couldn't hear that. {error}"})
                    return
                if not heard:
                    self._json(200, {"you": "", "iris": "I didn't catch that, sir.", "say": call.remember("I didn't catch that, sir.")})
                    return
                if re.fullmatch(r"(?:ok(?:ay)?,? )?(?:bye|goodbye|that's all|hang up|end (?:the )?call)[.!]?", heard, re.I):
                    call.state = "ended"
                    self._json(200, {"you": heard, "iris": "Very well, sir. Goodbye.", "say": call.remember("Very well, sir. Goodbye."),
                                     "ended": True})
                    return
                try:
                    reply = server.answer(heard)
                except Exception as error:  # model unavailable, guard blocked, etc.
                    reply = f"I can't answer that right now: {str(error)[:160]}"
                call.turns += 1
                call.history += [("user", heard), ("assistant", reply)]
                self._json(200, {"you": heard, "iris": reply, "say": call.remember(reply)})
                return
        self._send(404, b"Not found.", "text/plain")


# --- placing a call ----------------------------------------------------------------------

def place_call(reason: str, settings=None, *, opener=None, server_factory=CallServer, wait=True) -> dict:
    """Ring the owner and hold the call until it ends. Returns what happened (no transcript)."""
    if settings is None:
        from iris.local_config import effective_environment
        settings = effective_environment()
    from iris.security.guard import register_settings
    register_settings(settings)
    config = CallConfig.from_settings(settings)
    call = Call(reason=str(reason or "").strip()[:400])
    server = server_factory(config, call, settings)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        ring(config, f"{config.public_url}/call/{call.token}", opener=opener)
        while wait and not call.expired():
            time.sleep(0.5)
        if call.state == "ringing":
            ring(config, "", opener=opener, missed=True)
    finally:
        server.shutdown()
        server.server_close()
    outcome = {"answered": call.answered_at is not None, "turns": call.turns,
               "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    _log(outcome)
    return outcome


def _log(entry: dict) -> None:
    try:
        path = ROOT / ".local" / "calls.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n") as log:
            log.write(json.dumps(entry) + "\n")
    except OSError:
        pass


def start_call_in_background(reason: str) -> None:
    """Used by the desktop: place the call in its own process so IRIS stays responsive."""
    import subprocess
    import sys
    from iris.security.guard import child_environment
    python = Path(sys.executable)
    pythonw = python.with_name("pythonw.exe")
    subprocess.Popen([str(pythonw if pythonw.exists() else python), "-m", "iris.call", "ring", "--reason", reason],
                     cwd=str(ROOT), env=child_environment(), close_fds=True,
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


CALL_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>IRIS calling</title>
<style nonce="{{nonce}}">
:root{color-scheme:dark}body{margin:0;min-height:100vh;display:flex;flex-direction:column;align-items:center;
justify-content:center;gap:20px;background:#05070d;color:#d9f6ff;font:16px system-ui,sans-serif;padding:16px;box-sizing:border-box}
.core{width:120px;height:120px;border-radius:50%;background:radial-gradient(circle,#7df3ff 0,#1aa8c8 35%,#05070d 70%);
box-shadow:0 0 60px #1aa8c8}.ringing .core{animation:p 1.2s infinite}.speaking .core{animation:p .5s infinite}
@keyframes p{50%{transform:scale(1.08);box-shadow:0 0 90px #7df3ff}}
button{font:600 18px system-ui;border:0;border-radius:40px;padding:18px 32px;color:#05070d;background:#7df3ff;min-width:220px}
#end{background:#ff6b6b}#talk.on{background:#ffd166}#log{max-width:560px;width:100%;font-size:15px;line-height:1.4}
#log p{margin:6px 0}#log b{color:#7df3ff}[hidden]{display:none!important}
</style></head><body class="ringing"><div class="core"></div><div id="status">IRIS is calling</div>
<button id="answer">Answer</button><button id="talk" hidden>Hold to talk</button><button id="end" hidden>Hang up</button>
<div id="log"></div>
<script nonce="{{nonce}}">
'use strict';
const base='{{base}}',$=id=>document.getElementById(id);let stream,recorder,chunks=[],ended=false;
function line(who,text){const p=document.createElement('p'),b=document.createElement('b');b.textContent=who+': ';
p.append(b,document.createTextNode(text));$('log').append(p);p.scrollIntoView();}
async function post(path,body){const r=await fetch(base+path,{method:'POST',headers:{'X-IRIS-Call':'1'},body});
if(!r.ok)throw new Error(await r.text());return r.json();}
async function say(reply){if(!reply.iris)return;line('IRIS',reply.iris);document.body.className='speaking';
try{if(reply.say){const r=await fetch(base+'/say/'+reply.say);if(r.status===200){const url=URL.createObjectURL(await r.blob());
const a=new Audio(url);await a.play();await new Promise(ok=>{a.onended=ok;a.onerror=ok;});return;}}
await new Promise(ok=>{const u=new SpeechSynthesisUtterance(reply.iris);u.onend=ok;u.onerror=ok;speechSynthesis.speak(u);});}
finally{document.body.className='';if(reply.ended)hangup(false);}}
// 16 kHz mono WAV, as IRIS's local Whisper expects (same encoder as web/voice-input.js).
function encodeWav(s){const b=new ArrayBuffer(44+s.length*2),v=new DataView(b),t=(o,x)=>{for(let i=0;i<x.length;i++)v.setUint8(o+i,x.charCodeAt(i));};
t(0,'RIFF');v.setUint32(4,36+s.length*2,true);t(8,'WAVE');t(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);
v.setUint16(22,1,true);v.setUint32(24,16000,true);v.setUint32(28,32000,true);v.setUint16(32,2,true);v.setUint16(34,16,true);
t(36,'data');v.setUint32(40,s.length*2,true);for(let i=0;i<s.length;i++){const x=Math.max(-1,Math.min(1,s[i]));v.setInt16(44+i*2,x<0?x*32768:x*32767,true);}
return new Blob([b],{type:'audio/wav'});}
async function toWav(blob){const c=new OfflineAudioContext(1,1,16000),d=await c.decodeAudioData(await blob.arrayBuffer());
const s=new Float32Array(d.length);for(let ch=0;ch<d.numberOfChannels;ch++){const x=d.getChannelData(ch);for(let i=0;i<x.length;i++)s[i]+=x[i]/d.numberOfChannels;}
return encodeWav(s);}
function start(e){e.preventDefault();if(ended||!stream||recorder&&recorder.state==='recording')return;chunks=[];
recorder=new MediaRecorder(stream);recorder.ondataavailable=x=>chunks.push(x.data);recorder.start();$('talk').classList.add('on');$('talk').textContent='Listening… release to send';}
async function stop(e){e.preventDefault();if(!recorder||recorder.state!=='recording')return;$('talk').classList.remove('on');
$('talk').textContent='Thinking…';await new Promise(ok=>{recorder.onstop=ok;recorder.stop();});
try{const reply=await post('/turn',await toWav(new Blob(chunks,{type:recorder.mimeType})));if(reply.you)line('You',reply.you);await say(reply);}
catch(err){line('IRIS','Something went wrong: '+err.message);}finally{if(!ended)$('talk').textContent='Hold to talk';}}
async function hangup(tell=true){if(ended)return;ended=true;if(tell){try{await post('/hangup');}catch(e){}}
if(stream)stream.getTracks().forEach(t=>t.stop());$('talk').hidden=$('end').hidden=true;$('status').textContent='Call ended';}
$('answer').onclick=async()=>{$('answer').hidden=true;document.body.className='';$('status').textContent='Connected';
try{stream=await navigator.mediaDevices.getUserMedia({audio:true});}catch(e){line('IRIS','I need the microphone to hear you.');}
$('talk').hidden=$('end').hidden=false;try{await say(await post('/answer'));}catch(err){line('IRIS',err.message);}};
for(const [k,f] of [['pointerdown',start],['pointerup',stop],['pointerleave',stop],['pointercancel',stop]])$('talk').addEventListener(k,f);
$('end').onclick=()=>hangup(true);
</script></body></html>"""
