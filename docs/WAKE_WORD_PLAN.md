# Wake word: plan (2026-12-23)

Goal: say a phrase ("Hey IRIS" or "Hey Jarvis") instead of double-clapping or pressing Space, with
everything running on the laptop, free, visible and switchable off.

## Engine

**openWakeWord** (Apache-2.0): small ONNX models (~1 MB each) that run on `onnxruntime`, which IRIS
already has (it runs the local speech check). It listens to 16 kHz microphone frames, uses about
1-3% of one CPU core, and has a ready-made "hey jarvis" model; a custom "hey iris" model can be
trained for free with its synthetic-speech recipe (done once, on the OMEN's GPU, or by Colab).

Alternatives considered: Picovoice Porcupine (needs an account key, free tier limited), Vosk keyword
spotting (larger model, weaker precision), the cloud transcriber (never: it would stream the room).

## How it fits

- Runs inside the existing native listener (`iris/desktop/native_listen.py`), which already owns the
  microphone, the speech check and the "standby" lifecycle; the double clap stays as an option.
- Only a wake score leaves the detector. Audio is never saved or uploaded until the wake word fires;
  then the normal one-request capture runs, exactly as after a double clap.
- While IRIS speaks, the detector is muted (its own voice must not wake it) unless echo
  cancellation is confirmed working (below).

## Visible and switchable

- The orb shows a small microphone mark whenever the wake word is listening; the tray menu gets
  "Listen for wake word" (on/off); `IRIS_WAKE_WORD=off` disables it entirely.
- Off by default until the owner turns it on.

## Talking over IRIS (barge-in)

Needs acoustic echo cancellation so IRIS does not hear itself. WebView2's microphone stream has
`echoCancellation`; the native listener does not. Plan: measure false wakes with IRIS speaking on the
laptop speakers; allow barge-in only if false wakes stay below about 1 per hour, otherwise keep
Space/Escape as the interrupt.

## Needs the owner

1. Approve downloading `openwakeword` (pip, ~0.5 MB, Apache-2.0) and its "hey jarvis" model (~1 MB),
   or approve training a custom "hey iris" model.
2. Choose the phrase.

## Tests planned

Synthetic audio clips (the phrase spoken by Windows' offline voice, background noise, IRIS's own
voice) for: wake fires, no false wake on noise or on IRIS speaking, off switch, CPU while listening.

## Status (2026-12-24)

Built: the owner approved the download and the phrase "Hey Jarvis". See the tracker entry "Wake word 'Hey Jarvis'". A custom "Hey IRIS" model is still possible later.

