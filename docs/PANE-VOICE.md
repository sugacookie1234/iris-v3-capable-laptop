# IRIS in Claude Code's browser pane (experimental voice)

Author: Claude (see [AUTHORSHIP.md](AUTHORSHIP.md)). Status 2026-12-19: **text works; voice does not
yet work live.** Voice is on hold at the owner's request; use `start-iris.bat` (IRIS's own window)
for voice.

## Running IRIS in the pane

[.claude/launch.json](../.claude/launch.json) starts the desktop server for Claude Code's browser
pane with Fish Audio disabled (no paid speech) and local Whisper recognition. Instead of opening
Chrome, the one-time pairing link is printed to the server log; open it in the pane to pair.
Only one IRIS instance can run at a time.

## Why voice needs a server-side path

The pane blocks `getUserMedia`, so the page cannot record. Added:

- `iris/desktop/native_listen.py`: `NativeListener` records one request in the IRIS process,
  with `SpeechEndpoint` ported from `web/voice-input.js`, 16 kHz with fallback to the device's own
  rate, and fallback to the shared default microphone.
- `POST /api/listen`, `/api/listen/stop`, `/api/listen/cancel` in `iris/desktop/server.py`; silence
  is discarded without transcription; a numbers-only capture summary is printed per request.
- `NativeVoiceInput` in `web/voice-input.js`; `app.js` switches to it only when the browser
  microphone is refused, so the desktop window and Chrome are unchanged.
- `NativeClapListener.borrow_audio`: while standby holds the microphone (some Windows inputs are
  exclusive, giving "Invalid device" / "Device unavailable"), one spoken request borrows the open
  stream. Raw audio crosses the callback only while borrowed; clap detection still sees levels.
- Native capture has no browser auto gain, so it uses a lower speech floor (0.004), a room-noise
  estimate that starts low (2.5x noise), skips the first 350 ms after a clap (its echo), and
  normalises quiet captures (up to 20x) before recognition.
- `IRIS_VOICE_DIAGNOSTICS=1` prints Whisper segment confidence numbers (never words).

## What live testing on the Dell showed

| Finding | Evidence |
|---|---|
| Standby picks the loudest input when the default is quiet during its 0.5 s probe: here a raw Intel SST array channel (`Microphone Array 1 … with SST`, WDM-KS, exclusive) | capture log; random clap triggers |
| That channel is loud but noisy (room noise ~0.015 RMS); Silero rejected every capture | 4/4 captures `engine: speech-guard` |
| Pinning `IRIS_INPUT_DEVICE` to `Microphone Array (Realtek Audio` (MME, processed) removes the noise but the voice is very quiet (peak 0.03–0.09, RMS ~0.004); raising Windows input volume did not change it measurably | capture log |
| The pipeline itself works: Windows TTS speech at the owner's measured level (peak 0.08 + 0.003 noise), after a simulated clap, transcribes word for word | synthetic end-to-end checks |

## Next steps when voice resumes

1. Microphone survey (owner consent; records 3 s per input, prints levels only, discards audio)
   to find the input that carries the owner's voice clearly.
2. Fix standby device choice: prefer the processed shared input over raw array channels instead
   of "loudest during probe".
3. Then retry pane voice; on the OMEN the hardware differs, so re-survey there.

## Verification

`tests/test_native_listen.py` (18 tests, fake audio, plus the real HTTP endpoint) and
`tests/desktop_native_voice_check.cjs`. Full suite 1452 run, OK (4 skipped); 17 desktop checks pass.
