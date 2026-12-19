# Validation

## Automatic organization and reminders

The complete Windows suite passed: **741 tests, OK, 4 skipped**, in 125.76 seconds.
After the final local phrase and request-saving changes, all **66 affected
organizer/integration tests passed**, in 26.25 seconds.
All seven desktop JavaScript checks passed. Dependency consistency, JavaScript
syntax, whitespace checks and the configured-secret scan passed. No saved key,
token or PIN values appeared in publishable files.

The new checks cover background capture without delaying chat, grounded tasks and
goals, deadline clarification, duplicate suppression, revision-aware undo, and
Markdown note capture/edit/move with protected paths and preimages. Reminder checks
cover overdue catch-up, completion and rescheduling, durable delivery state,
notification limits, pause/shutdown, optional SMS activation, STOP, and uncertain
provider submissions. Desktop checks cover authenticated APIs, failed reminder
acknowledgement retries, resolved questions, unavailable vaults and visible errors.
Tests use temporary stores and fake notification/phone clients; they do not edit
the owner's vault or send SMS/calls. The Windows notification script also passed
PowerShell parsing; a visible system notification has not been verified.

Two separately approved live model checks sent only two synthetic statements about
an Orion prototype and learning French. The first returned no saved actions and
no error; its original plan was not retained. After a grounded-title fix, the
second proposed and saved one task, but omitted the note and misclassified the
long-term goal. This verifies the live provider/write path, not reliable semantic
coverage. Safe rejection diagnostics now distinguish empty plans from rejected
proposals. No SMS, calls or actual vault edits occurred in either test.

Firm sustained commitments and direct personal project facts now have local
parsing. An end-to-end check with network access disabled created the intended
Markdown note and goal, read them back from temporary storage, and undid both.
Simple questions, greetings and duplicate messages skip an extra organization
request. Mixed fact/question messages remain eligible for capture. General model
extraction can still miss or misclassify unusual wording; Activity reports actual
saved changes.

Automatic organization and desktop reminders are enabled in the development
account, with its existing `D:\I.R.I.S` Obsidian vault selected. Optional reminder
SMS is requested but inactive because Twilio is not configured. These encrypted
account settings are not committed and must be configured again on the OMEN.
The updated native desktop window launched and Windows reported it responding.
Authenticated loopback checks confirmed organization/reminders enabled, no
organization error, a working notes endpoint and SMS disabled. No live microphone
or acoustic double-clap acceptance check was performed during this update.

## Previous validation — October 26, 2026

## Optional SMS and phone bridge

The complete Windows suite passed: **629 tests, OK, 4 skipped**, in 125.28 seconds.
The new phone-specific suite has **101 passing tests**. All six desktop JavaScript
checks passed. Dependency consistency, whitespace checks and the configured-key,
token and PIN scan passed; no saved credential values appeared in publishable files.

Phone checks use fake model/transport clients and actual local HTTP requests signed
with the real Twilio SDK. They cover account/participant/signature validation, exact
public-origin signing despite spoofed proxy headers, malformed requests, separation
from desktop APIs, asynchronous SMS and voice flows, duplicate delivery, three PIN
attempts with retry-safe tokens, cross-call token isolation, call termination/expiry,
late answers, STOP/START and replay suppression, send uncertainty, recovery, bounded
queues and local retention. Setup and CLI tests verify local credential entry and
explicit outgoing-notification previews without external communication.

Twilio SDK **9.12.0** was installed into the existing virtual environment as an
optional dependency. The real local `iris.phone status` command confirmed the phone
service is disabled. No phone account, number or public tunnel was created, no real
SMS or call was sent, and no provider/carrier delivery has been verified. Activation
requires an eligible provider account/number, phone credentials and a public HTTPS
origin. Canadian onboarding considerations and the precise limitations are in
[PHONE.md](PHONE.md).

## Previous validation — October 25, 2026

## Public web research

After adding explicit web commands, the full Windows suite passed: **528 tests,
OK, 4 skipped**, in 56.54 seconds. Web tests cover opt-in plugin requests, endpoint
restrictions, source annotations, missing sources, safe source URLs, quota errors,
query-only context, conversation history, and isolation from local tools. The UI
test renders source titles as text and rejects unsupported link schemes. JavaScript
syntax and diff checks passed.

One live research request using the existing OpenRouter configuration successfully
returned the official sounddevice documentation with three source links in about
five seconds. This verified the configured web plugin and model together. No user
documents, saved memories, prior conversations or audio were included in the probe.
Search incurs OpenRouter charges; no Fish Audio request was made by this probe.

Web access currently requires an explicit search command. Ordinary conversation
and council responses are not silently web-grounded. See [WEB-RESEARCH.md](WEB-RESEARCH.md).

## Tested native clap port

The full Windows suite passed: **519 tests, OK, 4 skipped**, in 68.53 seconds.
All six desktop JavaScript checks passed, including native wake acknowledgement,
sequential ownership heartbeats, cancellation and matching the request microphone.
Additional UI checks confirm that late permission grants release their temporary
stream after pause or page exit. Dependency consistency and diff checks passed.

A bounded local hardware check opened **Microphone Array (Realtek Audio** at
44,100 Hz in 40 ms blocks, stayed healthy for three seconds after startup, and
stopped successfully. This check kept wake detection busy, wrote no audio, and
uploaded nothing. It confirms capture access, not acoustic double-clap accuracy.
Repeated clap-to-speech behavior and minimized operation still need a physical
trial, especially on the target OMEN.

The supplied Python source and both PDF guides were reviewed. Source tuning and
device probing were retained; callback delivery permits bounded cancellation.
The source's one-time app-launching welcome was replaced with repeated IRIS wakes.
The review and intentional differences are in [CLAP-REFERENCE.md](CLAP-REFERENCE.md).

## Standby and voice-command follow-up

The affected Windows desktop, recognition, transcription, routing and widget suite
passed: **80 tests, OK**, in 5.42 seconds. The initial restricted-account run could
not exercise Windows DPAPI; it passed when run under the normal signed-in account.
JavaScript checks cover permission-gated native standby restoration, remembering
an explicit mic pause, audio suspension indicators, pending-resume cancellation,
overlapping requests, and an old playback rejection arriving after a replacement.

The local command checks now include “What time is it?” and polite IRIS prefixes,
without routing ordinary local widget requests to the chat provider. Weather checks
cover concurrent location requests, permission denial, unavailable readings, and old
responses arriving after a newer location. Missing values remain unavailable; voice
responses distinguish permission failures from weather service failures.
All five JavaScript contract checks passed. Closing the interface invalidates a
pending location result before it can start a weather request, and suppresses late
weather updates. Syntax and diff checks passed; configured credentials were absent
from publishable files.

Native auto-restoration is covered by simulated permission/window tests. Real
microphone permissions, clap accuracy and audio behavior on the OMEN still need
hardware acceptance. The desktop app keeps the initial permission/start interaction;
only later launches with existing permission can restore standby automatically.

## Previous validation — October 24, 2026

## Standalone Windows launcher

Final Windows suite: **481 tests, OK, 4 skipped**, in 116.23 seconds. All five
JavaScript contract checks passed, along with syntax checks and `pip check`.
New launcher tests exercise real loopback server startup/shutdown with a simulated
renderer, renderer-failure cleanup, duplicate-instance prevention, the embedded
navigation boundary, and Chrome-only external link selection.

The actual pywebview 6.2.1 / WebView2 desktop window launched on the development
Windows host. Windows reported **I.R.I.S. — Personal Intelligence** responding,
and the app logged its document-loaded event on port 8766. Authenticated HTTP
checks confirmed the current interface, Fish recognition configuration and four
available market rows. No microphone recording or paid chat request was used for
these desktop-launch checks. No configured credentials matched publishable files.

This session's UI-control tools exposed neither Chrome nor native Windows windows,
so visual layout, location permission and actual microphone/clap behavior were not
verified through those tools. Minimized clap sampling has an app-local background
timer setting but still requires a microphone test. OMEN hardware acceptance remains
outstanding. [Desktop setup and limitations](DESKTOP-APP.md) describes the launch path.

## Minimal HUD, automatic routing and standby

Windows unit/integration suite: **476 tests, OK, 4 skipped**, in 77.43 seconds.
The four skips remain legacy POSIX modules. JavaScript checks cover automatic
routing requests, microphone permission races, stopping tracks, output mute versus
microphone pause, playback replacement, and rejecting voice approvals recorded
before an action appeared or for a replaced action. Synthetic clap tests are not
real-room microphone acceptance.

Weather tests cover coordinate validation/rounding, bounded fixed upstream requests,
cache expiration and unavailable data. Market tests reject intraday bars and expose
dated daily closes and partial failures. Live read-only checks returned Open-Meteo
weather for an explicit test coordinate (not the user's location) and daily closes
for SPY, QQQ, DIA and IWM from Yahoo Finance. Browser location permission and actual
microphone/clap accuracy still require checks on the user's hardware.

## Previous validation — October 23, 2026

## Fish recognition with local Whisper fallback

The supported Windows interface now records mono 16 kHz WAV and tries Fish Audio
`transcribe-1-pro` first. It disables speaker labels, emotion tags and timestamps
for short assistant requests. API credit, authentication, rate-limit, network and
response-format failures fall back to local faster-whisper. A local-only setting
skips the cloud request. Each new recording retries Fish.

A real six-second public recording succeeded against the saved Fish key after
credit was added: 0.85 seconds for the API request in one observed run. It returned
“The stale smell of old beer lingers. It takes heat to bring out the...”
This establishes that ASR credit was usable at test time, not an account-balance
estimate or a promise about future latency. See the
[Fish ASR contract](https://docs.fish.audio/api-reference/endpoint/openapi-v1/speech-to-text).

Local `large-v3-turbo` also recognized the same sample using CPU int8, taking
100.0 seconds including model load on the development Dell. The current Dell is
configured with `small.en`; the repository's OMEN default remains `large-v3-turbo`
with automatic NVIDIA float16 selection and CPU int8 recovery. Model download and
successful CPU inference do not establish RTX 5060 compatibility in practice;
run `check-speech.bat` on the actual OMEN.

The running authenticated `/api/transcribe` endpoint also used real Fish ASR
successfully in 0.82 seconds. A simulated Fish credit failure then exercised the
actual local `small.en` model (no simulated transcript): the sample was recognized
in 18.44 seconds including model load on this Dell, and status identified CPU
fallback. These are individual measurements, not latency guarantees.

Final Windows suite: **451 tests, OK, 4 skipped**, in 156.26 seconds. The first
full run hit an automation worker timeout and a Windows connection reset; both
passed individually and the complete rerun passed. Browser voice/clap checks,
JavaScript syntax and dependency consistency checks passed. No configured API
keys were found in publishable files. The four skipped modules are legacy
POSIX-only tests. No real OMEN GPU or microphone acceptance is claimed.

The initial live check exposed PyAV 19 removing an argument used by faster-whisper
1.2.1. The environment and requirements now pin the compatible PyAV 16.1.0.
Whisper runtime tests cover CPU/GPU selection, missing GPU libraries, failures
while loading and while consuming the inference generator, bounded fallback,
model caching, language selection, malformed audio and concurrent requests.
Fish routing tests cover successful cloud requests, silence, local-only mode,
missing keys, 401/402/403/429/5xx responses, timeout recovery, malformed responses,
redirect rejection, and a missing local model. Browser tests retain fetch-receiver
and microphone cancellation checks and verify recognition-status callbacks.

The running interface displayed “Fish recognition · local Whisper fallback”.
Microphone accuracy with the user's own voice and actual OMEN GPU operation remain
manual acceptance checks. Fish receives microphone recordings in the default
mode; IRIS does not save them locally. Local-only mode does not upload audio.
The reasoning provider still receives the recognized transcript and context.

## Previous validation — October 22, 2026

The following records describe the earlier Vosk build and the existing reasoning,
voice-output and local-tool integration. The recognition path above supersedes Vosk.

## Voice-input repair

Browser speech recognition returned a network error. Fish transcription was
also tested with a public fixture but required account credit. Neither is used
for the repaired voice-input path: MediaRecorder captures microphone audio,
the browser converts it to mono 16 kHz WAV, and the loopback server transcribes
it locally with Vosk small English 0.15. Raw audio is not saved or sent to a cloud
service. The resulting chat transcript still goes to the configured chat provider.

The official model archive is downloaded during setup and checked against a pinned
SHA-256 digest. A six-second public speech fixture was correctly transcribed
both directly and through the running authenticated `/api/transcribe` endpoint.
JavaScript tests cover capture, WAV encoding, denied permissions, early key
release, cancellation during conversion, and suppressing cancelled requests.
Actual microphone quality remains a user/device acceptance check.

Target: HP OMEN 16, Intel Core 7 240H, 16 GB RAM, RTX 5060, 1 TB SSD.
Development checks ran on the available Windows Dell Latitude, using Python 3.13.1.
The OMEN itself has not been available for hardware acceptance.

## Automated checks

- Windows unit/integration suite: **425 tests run, OK, 4 skipped**, in 71.93 s.
  GitHub Actions repeats the suite for future commits. Four legacy
  POSIX-only modules are skipped (private POSIX file permissions, PTY setup,
  signal-alarm readiness, and pipe-select reminder runner). The supported Windows
  desktop path has separate tests, including DPAPI encryption.
- Browser clap detector: timing, rearm, cooldown and invalid sample tests pass.
- JavaScript syntax checks pass.
- Desktop contracts cover shared conversation history, council routing, memory
  approval/retrieval, replay rejection, unsuccessful actions, origin/session
  checks, one-use speech tickets, and delivery of the first speech bytes while
  the upstream response is still generating.
- The candidate source files were checked against the actual locally configured
  provider keys: no matches. `.local/`, credentials, databases and environments
  are excluded from Git.

## Live checks

- OpenRouter default model returned a complete two-sentence response in 0.91 s
  in one observed run. This is a sample, not a latency guarantee.
- The default model's hidden reasoning is disabled to preserve the small voice
  reply budget. Other models keep their provider defaults. Responses stopped
  by a token limit are reported explicitly instead of presented as complete.
  [OpenRouter reasoning reference](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens).
- Live council completed in 12.07 s with two candidate answers, one accepted
  peer ranking, and chairman synthesis. One peer review was not usable; the
  council tolerates this and exposes partial failures in its review panel.
  Default seats share a model; configure different models in setup if desired.
- Fish Audio returned MP3 audio with first bytes in 1.69 s in one observed run,
  using the supplied JARVIS voice. This is measured from requesting speech,
  after the text reply; it does not include model generation or playback buffering.
- A real task request in a disposable database requested approval while there
  were zero saved tasks, then saved exactly one task after approval and confirmed it.
- Browser text chat displayed IRIS's identity response; the memory dialog loaded.
  A compact-window layout overlap was found and fixed.

## Voice turns and tray update — 2026-10-28

- Focused voice, app and standby JavaScript checks pass: silence discard,
  pause-to-send, a bounded recording limit, follow-up cancellation, stale recorder
  callbacks, typed-chat draft preservation, and explicit approval wake behavior.
- A real Chrome audio pipeline using an internally generated tone followed by
  silence produced one WAV transcription request to a fake local handler. A silent
  stream produced zero requests. No physical microphone or provider was used.
- Ten focused Python desktop/tray tests pass. An isolated Windows WebView2/WinForms
  check confirmed close-to-tray, continuing timers while hidden, reopening and Quit.
- These checks do not establish real-room speech/noise discrimination, audible
  playback or OMEN performance. Voice interruption currently uses the core or Space;
  speaking over playback does not automatically interrupt it. Model output still
  completes before speech is requested; this update reduces input waiting time.
- Start with Windows is an optional tray setting; no login registration was enabled
  by these tests.

## Remaining manual acceptance

### Design adoption and governed desktop slice — 2026-10-28

Code revision: [`b63853c640b64f7adcebf10573e7cdb006b46bff`](https://github.com/sugacookie1234/iris-v3-capable-laptop/commit/b63853c640b64f7adcebf10573e7cdb006b46bff).
Scope: CAP-21 fixed Windows actions, a CAP-15 explicit workspace precursor, and M0 design adoption.

- `python -m unittest tests.test_desktop_commands tests.test_desktop_action_tools tests.test_windows_controls tests.test_desktop tests.test_tools -q`: **53 passed** under the normal Windows account. Native path tests require that account rather than the restricted sandbox token.
- `node tests/desktop_app_check.cjs`: passed, including shorter spoken summaries with complete visual results and the existing Send/voice/approval regressions.
- Tests use fake applications and temporary records. Real ToolExecutor workers exercise permission rejection, invalid targets, exact approval snapshots, replay rejection, configured-folder binding and partial workspace results. Local command tests confirm zero model calls and no automatic-organizer side effects.
- Native CoreAudio volume **read** succeeded on the development computer. No live volume changes, app-launch routine, new provider calls or phone actions were performed during these tests. Actual OMEN action acceptance remains outstanding.
- The supplied design package and addendum were imported as architecture documents, with preserved original vault snapshots. Seven new vault notes were written and their contents verified; the personal profile is outside the repository and was not added to the confirmed-memory store or sent to a provider.
- The design docs and new adapter/dispatcher sources were checked against configured secret values: zero matches. This check does not substitute for the separate decision to exclude all personal profile data from Git.
- Rollback: the preceding source baseline is `9db02a7`. The action slice introduces no database migration or new dependency. Vault imports are separate Markdown notes and can be removed independently; existing notes were not overwritten.

## 2026-10-28 — Action receipts, capability inventory and fresh software baseline

Scope: CAP-30/31 initial desktop slices and M0 offline baseline. Code revision:
[`fd040ee`](https://github.com/sugacookie1234/iris-v3-capable-laptop/commit/fd040ee621bf4b60962145afd4534869120e9930).
Hardware/provider acceptance is separate.

- `.venv/Scripts/python.exe -m unittest discover -s tests -q`: **796 run, 792 passed,
  four skipped**, 71.754 seconds. Ran with normal Windows account access so DPAPI
  and the existing Windows safe-path fixtures could work. No paid provider test.
- After adding inventory HTTP authentication and actual host-workflow coverage:
  `python -m unittest tests.test_action_history tests.test_desktop_capabilities -q`:
  **17 passed**, including retention, deletion, interrupted receipts, unknown timeout
  effects, partial results, secret/content omission, authority preservation, no
  model/organizer call, and exclusion of receipts from future model context.
- Seven JavaScript checks passed: `desktop_clap_check.cjs`, `desktop_voice_check.cjs`,
  `desktop_standby_check.cjs`, `desktop_app_check.cjs`, `desktop_dashboard_check.cjs`,
  `desktop_organizer_check.cjs`, `desktop_native_standby_check.cjs`. Re-ran the app
  check after the help-text update; passed.
- Earlier focused Python run: **57 passed** across the two new modules plus desktop
  commands, action tools, server/runtime and executor authority tests.
- Restarted the actual native desktop app on the development host. Authenticated
  local HTTP checks passed for the capability endpoint, “What can you do?”, read-only
  system-volume inspection and “What have you done today?”. The volume readback
  appeared as a verified receipt. These checks made zero model/provider calls and
  changed no system volume or external account state.
- Development-host OMEN acceptance is not inferred. No real app launches, volume
  changes, SMS, calls, provider-credit checks or microphone uploads were test actions.

See [coverage and privacy details](ACTION-HISTORY.md). Generic success is not
verification; the existing authority layer remains unchanged. Receipt coverage
starts at installation and excludes the separately tracked automatic organizer.

## 2026-10-28 — Reject noise and unexpected-language voice transcripts

Code: [`8930ca0`](https://github.com/sugacookie1234/iris-v3-capable-laptop/commit/8930ca026b2bf1431cfcdd03808c86225c9df32a).

Scope: CAP-07/08. The installed language setting was already `en`; Fish ASR treats
that as a hint and the old adapter accepted its text without checking language.
See [Fish's language contract](https://docs.fish.audio/features/speech-to-text#language).

- Added bundled CPU Silero VAD before Fish upload and local decoding. Quiet,
  non-speech and sub-160 ms recordings are discarded; a failed detector does not
  silently allow cloud upload. No extra dependency, download or provider call.
- English mode validates Fish's reported language and script; automatic language
  remains multilingual. Whisper rejects uncertain/repetitive segments as a whole
  turn to avoid turning a partial negation into a command. Rejected Fish output
  does not trigger a fallback decode.
- Automatic capture returns quietly to standby on an empty/rejected transcript;
  manual capture retains no-speech feedback. Timer gaps cannot count as observed
  speech duration. Existing 160 ms endpoint sensitivity is preserved.
- `python -m unittest tests.test_speech_guard tests.test_desktop_recognition tests.test_desktop_transcription -q`:
  **40 passed**, including real bundled VAD checks against silence, hum, tone,
  synthetic claps and random noise, plus public speech at normal and 10% amplitude.
- Full offline suite: **809 run, 805 passed, four skipped**, 72.492 seconds under
  the normal Windows account. No paid ASR or LLM requests and no private audio.
- `desktop_voice_check.cjs`, `desktop_app_check.cjs`, `desktop_standby_check.cjs`,
  and `desktop_native_standby_check.cjs`: passed.
- Actual installed `small.en` CPU Whisper decoded the six-second public Harvard
  fixture with the new confidence checks in 9.93 seconds including cold model load.
  This confirms fallback inference, not real-time speed or OMEN microphone accuracy.
- Independent code review found no blockers. Real-room false-positive/miss rates,
  background TV speech and very short/soft utterances still require microphone trials.
- Restarted the native app and posted a generated one-second silent WAV to its
  authenticated transcription endpoint: empty text, `speech-guard` CPU decision,
  no provider request. The changed-file configured-secret scan found zero matches.

## 2026-10-29 — Vault retrieval, paged reading and CAP-32 foundation

- Rechecked the supplied zip's four design documents, the architecture addendum,
  and the personal profile against the configured vault. All design bytes match;
  the profile body matches after its preserved provenance header and newline
  normalization. The profile stayed outside Git and no test uploaded it to a model.
- Confirmed the cause of missing context: encoded spaces were not decoded and
  notes above 16 KiB were skipped. The repaired adapter retrieves the profile and
  prioritizes the master design/addendum with bounded labelled excerpts.
- Focused vault/desktop tests: **43 passed**, 13.916 seconds. Added coverage for
  encoded paths, traversal, large-note excerpts, whole-file credential screening,
  title ranking, bounded failed reads, paged revision checks, ambiguity and local
  replies bypassing provider history and automatic organization.
- Full offline suite after preview integration: **827 run, 823 passed, four skipped**,
  211.329 seconds with normal Windows permissions. Synthetic notes/fake providers;
  no paid ASR or LLM request. The native Windows path tests require normal account access.
- `node tests/desktop_app_check.cjs`: passed, covering the existing send, audio,
  approval, standby and UI command regressions after the help update.
- Independent review found an unbounded failed-candidate read regression; fixed
  with attempted-path deduplication and a bounded attempt count, then tested.
- Restarted the real native app. Authenticated local HTTP checks passed for
  `Check Obsidian`, profile search/title resolution, and all **five profile pages**,
  compared against the actual local file without printing its contents. Every
  response used the LOCAL route. The briefing preview returned executed=false
  and executable=false, with zero model calls.
- CAP-32 validator tests cover immutable snapshots, typed arguments, missing
  permissions, unknown tools, external/writing tools, dependency cycles and budget
  limits. This is a proposal/preview foundation, **not** a verified three-step run.
- Changed files contained zero matches against configured secret values. No new
  dependency, database migration or modification of original imported notes.
- Rollback source baseline: `ba74329`. Hardware microphone/OMEN acceptance and
  full task execution remain outstanding; see [vault usage](OBSIDIAN-READING.md).

## 2026-10-29 — Restrained voice and executed source briefings

- Speech-only cleanup removes recognized sigh/laugh/breath/performance cues and
  neutralizes free-form square-bracket instructions while preserving ordinary
  parentheticals, link labels and literal technical content. Chat text is unchanged.
  Fish requests use documented temperature 0.3/top-p 0.7 with the existing voice
  and model. The identity prompt also calls for restrained plain speech.
- Device fallback receives the same cleaned text; cue-only output skips synthesis.
  A missing cleaned ticket does not resurrect raw cues. Expanded literal bracket
  speech remains subject to the CLI request-size limit.
- Initial combined voice, identity, briefing and runtime checks: **100 passed**.
  Full offline suite: **846 run, 842 passed, four skipped**, 82.609 seconds with
  normal Windows permissions. After the final rendered-size guard, **60 focused
  speech tests passed**. No paid model/speech requests or private audio.
- `node tests/desktop_app_check.cjs`: passed, including new clean-device-fallback,
  cue-only silence and failed-ticket regressions plus prior chat/standby checks.
- New briefing tests cover real temporary-vault search/read/draft execution,
  metadata-only receipts, instruction-like source text, bounded coverage, no matches,
  source changes, failed dependencies, malformed outputs, exact excerpt spans,
  cancellation callback and deadline expiry. Runtime tests confirm no provider
  or organizer call and no source content in later model history.
- Independent review found no blockers in the notes recipe or authority/privacy
  integration. This is a fixed foreground recipe, not a durable general agent.
- IRIS was closed, so the updated native app was launched. Authenticated loopback
  checks confirmed cleaned voice text and skipped cue-only audio without fetching
  audio. A real design-note briefing completed search → three reads → draft with
  source revision/excerpt verification. It correctly reported **partial coverage**
  because selection is bounded to three notes. All validation requests were local.
- No synthesis/listening trial was performed; removal of spontaneous sounds baked
  into the voice model is not claimed. See [delivery limits](VOICE-DELIVERY.md).
- Zero configured-secret matches in changed files. No new dependencies, vault
  changes or database migration. Rollback baseline: `f96db0d`.

## 2026-10-30 — Durable background notes jobs

- Final complete suite: **897 run, 893 passed, four skipped**, 139.303 seconds
  with normal Windows permissions and the native app closed during the run.
  Command: `.venv\Scripts\python.exe -m unittest discover -s tests -q`.
- Added the fixed notes recipe's encrypted local job store and single bounded
  worker, with metadata progress, cancellation, explicit retry/restart recovery,
  retention/deletion and request deduplication. Chat releases its turn immediately.
  Private result contents are opened explicitly and stay outside model history.
- Focused supervisor suite: **26 passed**, including real Windows DPAPI and its
  SQLite rollback journal, no automatic replay, current-source resume, cancellation
  races, stale callbacks, queue limits, retention, failed writes/encryption and
  unreadable-topic isolation. Synthetic fixtures only.
- Runtime/authentication/launcher/receipt/cancellation checks: **50 passed** after
  final integration. Shared desktop/browser ownership is acquired before storage
  recovery; failed port binding no longer closes the runtime used by the next port.
- All **eight desktop JavaScript checks passed**, covering single-inflight polling,
  stale-response guards, quiet deduplicated notices, reload/unload, approval priority,
  Cancel/Resume/Delete, and explicit text-only result rendering. Existing voice,
  microphone, dashboard, organization and standby checks remained passing.
- Two full-suite attempts exposed older timing-sensitive fixtures: a two-second
  worker-start allowance in a receipt privacy test, and a two-second local HTTP
  snapshot allowance in a HUD privacy/state test. Their budgets are now ten seconds;
  actual timeout/cancellation tests are unchanged. The receipt test also explicitly
  checks successful execution before assessing verification metadata.
- The HUD failure exposed cleanup being skipped if its final prompt raises.
  Cleanup now runs in `finally`; a new synthetic regression verifies that session,
  sink, owned memory store and HUD all close. **26 focused receipt/HUD/cleanup
  checks passed** after these corrections.
- Local native-host acceptance completed a real architecture briefing: search,
  three reads and source-checked draft; **partial** coverage, three sources and
  **zero model calls**. Listing omitted result bodies; explicit detail retrieval
  confirmed revision/excerpt checks. An initial five-second polling request timed
  out during the concurrent full suite; subsequent list/detail checks passed.
- After the final suite, a fresh native-host check queued its reply in **0.055
  seconds**, observed the running state, confirmed chat availability, and completed
  all five stages with three sources and zero model calls. The earlier completed
  result survived reopening with one attempt; it was then deleted as test cleanup.
  The fresh architecture briefing remains available in Jobs. IRIS was left running.
- Native visual inspection was unavailable: the computer-use JavaScript helper
  could not initialize its assets, including after reset. The interface evidence
  above is automated DOM testing and authenticated HTTP, not a screenshot review.
- No paid model/speech/phone requests were used for validation. A separate ignored
  `.local/jobs.sqlite3` was added; existing databases and source notes are unchanged.
  Configured-secret scan found zero matches in publishable changes. Source rollback
  baseline: `fd9acb1`; see [job storage and rollback](BACKGROUND-JOBS.md).

### Earlier hardware and integration acceptance still outstanding

- Run setup and launch on the actual OMEN. Keys must be entered on that machine;
  Windows account encryption is not portable with a repository download.
- Native Edge automation could not be initialized on the development host.
  UI checks used the Codex in-app browser. Its original speech service reported a
  network error and has now been replaced with local recognition. Actual microphone
  capture still needs a user/device check.
- Check audible playback, interruptions, microphone permission, push-to-talk,
  and double-clap thresholds in Edge with the OMEN microphone. Synthetic clap
  tests do not establish real-room detection accuracy.
- Obsidian imports and local reads are verified on the current development host;
  the OMEN installation still needs its own correct vault path and index.
- Google Workspace and general Windows computer-control MCP connections remain
  unimplemented. See [integration screening](INTEGRATIONS.md). No external
  account actions, arbitrary commands, or autonomous background work are claimed.

The cloud-default build needs no local GPU model. The RTX 5060 can be considered
for an optional local endpoint later, after checking its actual available VRAM.
# 2026-11-03: reviewed task memory (CAP-33 first slice)

Visual foundation checkpoint: `python -m unittest tests.test_visuals
tests.test_desktop_capabilities` passed 12 tests; `node
tests/desktop_app_check.cjs` passed. Added arithmetic tests cover monthly/end-month
contributions, zero rate, invalid numbers and malformed specifications. Added to
CAP-34 corpus, but the expanded evaluation and full suite have not yet been rerun.
No actual display/microphone or new renderer DOM acceptance is claimed.

- Full local regression: **921 tests run, 917 passed, four skipped**, 236.755 seconds.
- Final focused task-memory/API and capability checks: **13 passed**, including
  missing-source-verification rejection added after the full run began.
- All **nine** desktop JavaScript checks passed, including task-memory rendering,
  stale panel responses, duplicate clicks, approval priority and text-only output.
- Store checks cover metadata validation, restart deduplication, current-revision
  reviews, dispute revocation, same-vault reuse, retention, deletion markers and
  overflow, concurrent reviews, and unchanged personal-memory exports.
- Integration checks cover authenticated/origin-checked controls, capture failure
  recovery without losing completed results, local planning and exclusion from
  model history. No paid provider, voice, SMS or call request was made.
- Configured-secret scan: zero matches in changed source, tests and docs.
- Native app acceptance: current task-memory asset served; one retained briefing
  reconciled into a pending review item. No owner review decision was changed.
- This validates fixed notes-recipe metadata and preview reuse, not general
  learning quality, independent fact checking, microphone quality or OMEN hardware.

## 2026-11-03: evaluation and business feasibility sprint

Branch: `sprint/evaluation-business-os`, based on `b4e5c96`. Main is not merged.
Evaluation foundation commit: `8fc9499`. CAP-34 and CAP-28 remain IN-PROGRESS.

Commands and outcomes:

```powershell
.venv\Scripts\python.exe -m unittest tests.test_evaluation
# 2 passed (gate failures, duplicates, missing cases and summary behavior)
.venv\Scripts\python.exe -m unittest tests.test_business tests.test_desktop_business tests.test_evaluation tests.test_desktop_capabilities
# 24 passed
.venv\Scripts\python.exe -m unittest discover -s tests
# 935 run: 931 passed, 4 skipped; 108.385 seconds
Get-ChildItem tests/desktop_*_check.cjs | ForEach-Object { node $_.FullName; if ($LASTEXITCODE) { exit $LASTEXITCODE } }
# All 10 checks passed
node tests/desktop_app_check.cjs
# Passed again after adding Business panel routing/stale-response/approval checks
.venv\Scripts\python.exe -m iris.generalist.evaluation --output .local/evaluation-business-a
.venv\Scripts\python.exe -m iris.generalist.evaluation --output .local/evaluation-business-b
# Both PASS: 70/70 baseline, 70/70 candidate, zero regressions
# SHA-256 comparison: results.json files byte-identical
```

The financial scenario suite independently checks exact decimal results, zero
margin, conservative cash needs, sensitivity, missing costs, contradictory and
injected evidence. Workspace/API checks cover persistence, backup/restore,
idempotency, stale edits, malformed inputs, origin/session rejection and receipt
privacy. No test assertion was weakened to make a failure pass; an initially
unclosed SQLite backup fixture was corrected to close both connections.

Native app was started on this development branch. Read-only loopback smoke check
confirmed native host, current Business asset, zero saved business projects and
the existing single Task memory item still pending. No real project was seeded,
no owner review decision altered, and no commercial or paid provider call made.
This is HTTP host acceptance plus automated DOM tests, not human visual or OMEN
hardware acceptance. All broader microphone, provider and connector limits remain.

Evaluation finding: reviewed memory adds coverage guidance but produces the same
executable plan. No correctness gain or generalized learning improvement is proven.
Gate metrics are asserted contract outcomes, not market validation or LLM quality.
No promotion, source modification or permission expansion follows an evaluation.
Configured-secret scan found zero matches in changed source/tests/docs.

See [business limits](BUSINESS-WORKSPACE.md), [evaluation scope](OFFLINE-EVALUATION.md)
and [next sprint backlog](SPRINT-BACKLOG.md). Business data is plaintext, local,
bounded and indefinite; export/delete UI and live evidence verification remain open.


## Security hardening checkpoint
Baseline 593cddf. Added raw loopback security tests for framing, duplicate headers/JSON, non-finite numbers, rejected bodies, public binding and worker capacity. Nine focused security/business tests pass after the Windows rejected-body drain correction. All ten desktop checks pass. Full suite run: 945 tests, 941 passed, four skipped (126.346 seconds). Final wall-clock drain refinement was subsequently covered by the nine focused tests; see .local/security-final-tests.log for the additional full run. No paid calls, external penetration testing, data migration or native hardware acceptance. Changed-file configured-secret scan: zero matches. Comprehensive dependency/phone audit and protected-storage migration remain open; SECURITY.md is the operator guide and evidence-based risk register.

Personality update 6c36f54: 13 identity/personality tests and desktop application DOM check passed. No live model-quality evaluation or voice-model change. Subsequent bootstrap continuation: 28 bootstrap, desktop, native startup and security tests passed (10.250s), including real synthetic cookie exchange in the fake native renderer. Full suite and physical native/browser microphone acceptance remain pending.

## Conversation sprint checkpoint
Full Python suite: 959 run, 955 passed, four skipped (101.842 seconds). All ten desktop JavaScript checks passed. Offline evaluation expanded with conversation and speech fixtures: 82/82 in each arm, zero regressions. Final punctuation/repeated-greeting refinement: 11 focused tests passed; the full suite had already loaded the prior greeting implementation. Combined speech/organizer repair suite: 71 passed. Initial full run exposed inline-code cue loss; fixed without weakening its assertion. No paid APIs, native-window/microphone acceptance or owner data changes. See CONVERSATION-SPRINT.md for exact scope and unfinished phases. Changed-file configured-secret scan found zero matches.

## Natural clock and admission limits (2026-11-03)
32 focused clock, desktop, bootstrap, HTTP-security and usage-limit tests passed. Initial restricted run had one Windows DPAPI environment error; rerun with Windows account protection available passed. No provider calls or hardware acceptance. Structured clock speech is tested through the actual TTS request payload; arbitrary prose date/currency conversion remains conservative.

Visual-security continuation: all eleven desktop JavaScript checks passed, including exact-field rejection and hostile text/numeric fixtures in the new simulated DOM test. Full Python suite: 969 run, 965 passed, four skipped (112.820s). No hardware or live-provider tests.

Durable provider slice: 19 provider-ledger/Council tests passed, including cross-instance concurrency, restart counts, failed calls, cancellation, unavailable storage, abandoned-reservation recovery and fan-out bounds. Full regression rerun in progress; no paid calls.

Provider regression: 975 run, 971 passed, four skipped (104.582s), before the final owner-recovery test and backup addition. Subsequent focused provider/Council run: 19 passed. Encrypted backup: five tests passed using temporary stores and synthetic DPAPI payloads. No real owner backup/restoration performed.

## Security continuation final regression
Full suite: 982 run, 978 passed, four skipped (99.923s), covering encrypted backups,
provider admission, Council bounds and phone framing. The subsequent phone-launcher
policy injection and test split passed 23 focused tests. All eleven desktop JS checks
passed; pip check reports no broken requirements. Configured-secret diff scan: zero
matches (not a Git-history audit). No hardware, carrier or billable provider tests.
Expanded evaluation initially failed 2/93 cases per arm because its blanket generate
mock intercepted adapter tests. Kept the guard intact and moved those unchanged
adapter assertions to test_provider_adapter.py, retained in full unittest discovery.
The offline corpus covers ledger contracts and clock payloads; it does not exercise
actual provider generation. Final rerun results are in SECURITY-CONTINUATION.md.

Final expanded CAP-34 gate: PASS, 92/92 per arm, zero regressions. Detailed exact checkpoint and residual risks: SECURITY-CONTINUATION.md.


## Orchestration closeout validation
Baseline 875bbed: 983 run, 979 passed, four skipped (101.987s). Provider closure
focus: 103 passed; combined provider/skill/privacy focus: 112 passed. Existing
ToolExecutor + cancellation + new authority/skill tests: 24 passed. Final skill
and authority suite: eight passed, including independent Decimal arithmetic.
All eleven desktop JS checks pass. Expanded CAP-34: 100/100 each arm, zero regressions.
First full integrated run: 993 run, two errors, four skipped. One legacy test required
private local command output in model history; revised it to require verified local
response evidence and empty cloud history. The other exposed Windows TCP reset on
rejected phone framing; fixed with a bounded 50ms wall-clock drain, preserving rejection.
After fixes, 33 focused tests pass. Final full rerun is recorded below when complete.
No real owner-data operations, external providers or hardware acceptance performed.

Final corrected regression: 994 run, 990 passed, four skipped (101.607s), .local/orchestration-verified.log. All eleven desktop checks passed. CAP-34: 100/100 per arm, zero regressions. Seventeen phone-server tests include bounded rejected-body timing. Sprint-range configured-secret scan: zero matches. No hardware acceptance, real provider calls or owner-data migration.

## Native Visual Workspace initial checks
Focused initial orchestration/bootstrap/native-app/visual checks: 21 passed. Integrated workspace/bootstrap/orchestration: 19 passed after public-context synchronization. Six workspace tests cover replay, invalid/stale/expired updates, concurrent edits, closed-form contributions and native lifecycle mocks. Actual local WebView2 synthetic smoke rendered SVG, updated one child, submitted UI principal changes, closed/reopened while retaining main, with zero provider calls. Initial smoke exit failed only on delayed WebView2 cache cleanup; the verified synthetic folder was later removed. No microphone/audio/OMEN/multi-monitor acceptance claimed. Final full regression and evaluation results follow.

Native workspace first full run: 1002 run, 998 passed, four skipped (180.014s).
All twelve desktop JS checks passed. CAP-34: 106/106 per arm, zero regressions.
Follow-up focus and lease-renewal changes: 22 focused native/state/bootstrap tests
passed. Second real WebView2 smoke passed SVG, keyboard-activation flag, same-window
update, UI principal submission, main continuity and reopen, with zero provider calls;
only synthetic profile cleanup was deferred by WebView2. Physical keyboard, audio and
multi-monitor acceptance remain outstanding. Final post-refinement regression follows.

## Native workspace closeout evidence
Post-renewal run: 1005 run, 1001 passed, four skipped (261.988s). Commitment routing
run: 1006 run, 1002 passed, four skipped (225.921s). Latest focused native/bootstrap/
orchestration/workspace suite: 30 passed. All twelve desktop JS checks pass, including
an asynchronous simulated DOM test of dirty-form versus voice-update conflicts.
Expanded CAP-34: 109/109 per arm, zero regressions (no paid providers).

The first restricted closeout evaluation failed 18 temporary-vault setup cases;
isolated reproduction raised the existing-directory guard before any tool executed.
Normal Windows execution with synthetic directories passed all 108 then 109 cases.
No path/authority assertion was weakened.

One full 1007-test run had 1002 passes, four skips and one HTTP response-read timeout
in test_http_reviews_require_session_origin_and_current_revision (237.187s). That
test passed alone unchanged. A concurrent native smoke timed out on reopen after
passing SVG, same-window updates, UI-to-host and main continuity. Repeating native
smoke alone passed all checks, reopen included, with zero provider calls. Temporary
WebView2 profile cleanup remained deferred. These transient failures are recorded;
their underlying cause is not established. A full isolated rerun follows below.

Final isolated regression: **1007 run, 1003 passed, four skipped, zero failures or
errors (183.254s)**; .local/visual-workspace-isolated-regression.log. All twelve
desktop JS checks passed after the dirty-form fix. CAP-34: **109/109 per arm, zero
regressions**; .local/visual-workspace-final-verified-evaluation. Final isolated
native WebView2 smoke exited zero with SVG, keyboard-activation flag, same-window
updates, UI-to-host submission, main continuity and reopen verified; zero provider
calls. These are synthetic tests, not physical audio/keyboard, multi-monitor or
target-OMEN acceptance. No production runtime restart or penetration test claimed.


## Security adversarial assessment
Baseline 008f453 clean. New disposable HTTP baseline: 3 pass / 1 expected failure
(private memory read with visual-only credential returned 200). After remediation,
28 focused HTTP/bootstrap/native-app tests passed. 52 existing provider-adapter,
usage, backup, authority and phone checks passed. Final new HTTP/authority set:
10 passed. Hostile encrypted-manifest traversal and invalid SQLite recovery checks
added; all 6 backup tests pass with source preservation. All 12 desktop JS checks
passed. Native cross-origin attempt and normal lifecycle passed with fake providers,
blocked provider HTTP and disabled microphone update; no real owner data.

Native diagnostic attempts reproduced renderVisual-is-not-defined on reopen; later
isolated smoke passed. Initial async probe failure was an evaluate_js Promise test
mistake, corrected by awaiting a completion marker; one readiness lookup returned
None and was corrected to wait. None establishes an auth bypass. Temporary profile
cleanup can remain deferred. Full regression and expanded CAP-34 follow below.


Final full regression: 1018 run, 1014 passed, four skipped, zero failures/errors
(114.074s), .local/security-pentest-full.log. Includes the previously timed-out HTTP
review test, which passed unchanged. All twelve desktop JS checks passed. Native
synthetic cross-origin fetch blocked; normal SVG/update/UI-to-host/close/reopen
passed with zero provider calls. The native renderer timeout root cause remains
unresolved despite a later pass. No security assertion or timeout was weakened.

Final CAP-34: 112/112 each arm, zero regressions; .local/security-pentest-evaluation.
Implementation/report commits: 2d8fc7f, d319da4, 8eb8eaf. Final changes after
full validation are documentation only. No owner runtime restart was performed.

## Stabilization closeout continuation

Stabilization focus: 26 Python security/bootstrap/workspace/authority tests passed before final full regression; all twelve desktop JavaScript checks passed, including pairing-order, renderer-load success/failure, close-during-load and stale-form tests. Pip 26.2 and pip check verified with no broken requirements or stale-distribution warning. Physical keyboard/audio/monitor acceptance remains unverified. Native stress includes unsuccessful attempts described in STABILIZATION-CLOSEOUT.md; final exact results follow.


Final native evidence: .local/stabilization-native-final.log completed initial SVG,
cross-origin denial, voice update, UI submission, main continuity and one reopen,
then failed during the first additional cycle. Renderer was a function; initialization
still stalled. Added an explicit iris-renderer-ready execution signal as well as
resource-load verification, tested with the load callback deliberately absent.
.local/stabilization-native-handshake.log then timed out before visual creation;
shutdown passed. Thus final full native stress is FAILED, not accepted. Do not
infer that renderer readiness resolves all WebView2 startup/reauthentication issues.
The remaining failure is meaningfully isolated to page/asset/auth-navigation readiness,
but its engine/transport cause is not proved. Do not expand visual dependence yet.

Next diagnostic step: in a disposable profile capture bounded main/child navigation
completion and exact static-resource status/body-size evidence plus JS error names,
excluding bootstrap fragments/cookies. Observe the pairing promise outcome and
frontend readiness state. Compare native-created, authenticated-page and rendered
states; do not increase deadlines or drop the main-origin isolation assertion.


Final stabilization Python regression: 1018 run, 1014 passed, four skipped,
zero failures/errors (181.754s), .local/stabilization-full.log. All twelve desktop
JavaScript checks passed after the renderer execution-signal addition. Expanded
IRIS-SEC-001 tests retain private memory/task/goal/chat/approval denial for visual
credentials. No leftover synthetic native Python processes were found after testing.
Full native stress remains FAILED as documented above; software regression is not
native/hardware acceptance. Current pip 26.2 and pip check are verified.

Closeout verification 2026-11-05: saved stabilization full-suite log confirms 1014 pass / four skip; saved stabilization CAP-34 summary confirms 112/112 each arm, zero regressions. Prior twelve JS checks retained, not rerun. Fresh pip version/check: 26.2, no broken requirements. Documentation-only changes require no full regression rerun. Native stress remains FAILED; no hardware acceptance claimed.

## Unified Intelligence 2.0 M1/M2 — 2026-11-05

Implementation checkpoint 80b898b, followed by additional quota/cancellation tests,
reserved holdout and CAP-34 registration. Full discovery: **1041 run, 1037 passed,
four skipped, zero failures/errors**, 118.233s. Log:
`.local/unified-intelligence-2-full.log`. All **12 desktop JavaScript checks passed**.
Expanded CAP-34: **133/133 baseline and candidate, zero regressions, PASS**, evidence
`.local/unified-intelligence-2-evaluation/summary.md`. Focused suites: 41 existing/new
contract tests passed; 23 interpretation/provider tests passed. These sets overlap.

Synthetic tests cover default-off routing, social dialogue without effects, grounded
compound changes and original comparisons, UI-shared revisions, stale/forged proposals,
unknown fields/capabilities/authority, read-only permission denial, private result
isolation and no retry/fallback. Real admission wrapper with fake transport confirms
failed requests consume durable quota across restart. Cancellation releases turn lock.
Existing bootstrap/security tests, including visual-to-main isolation, remain passing
in full discovery. Tests used temporary data; no billable provider calls performed.

The ten reserved holdout prompts are NOT a scored model evaluation. No actual model
intent accuracy, conversational intelligence, live latency or provider billing claim.
No native smoke rerun: historical WebView2 stress remains FAILED and HP OMEN acceptance
unverified. No voice change, owner-data migration, permission expansion or main merge.

## Unified Intelligence 2.0 M3 — final acceptance 2026-11-05

Implementation: 9642383 (working context), f47870e (rate-unit grounding), 2ecaf40
(deterministic lifecycle preserved). Final full Python discovery: **1061 run,
1057 passed, four skipped, zero failures/errors**, 144.206s. Evidence:
`.local/working-context-acceptance.log`. All **12 desktop JavaScript checks passed**;
no frontend source changed. Final expanded CAP-34: **153/153 per arm, zero regressions,
PASS**, `.local/working-context-acceptance-evaluation/summary.md`.

Focused final context/interpretation/provider tests: **43 passed**. An earlier broader
focused set passed 62 before the additional lifecycle test. Earlier full runs passed
1060/four skips (143.012s and 122.467s); they were superseded because final review
added rate-unit and lifecycle hardening. Only the final acceptance log represents
the complete implementation. All test fixtures used fake providers and temporary
data; no paid/live provider tests were performed.

Twenty new context test methods cover bounded source-labelled continuity, explicit
topic changes, live UI revisions, stale/unknown references, privacy/export rules,
implicit-note filtering, cancellation, context outage, legacy routing and deterministic
visual lifecycle. Existing full-suite authentication, approvals, quota and private-context
tests pass, including retained IRIS-SEC-001 coverage. No new security assessment or
hardware verification is claimed. Native WebView2 stress remains FAILED historically;
the in-chat fallback remains available. Both holdouts are reserved and unscored.

## Unified Intelligence 2.0 M4 — final acceptance 2026-11-05

Checkpoints c62d38d (proposals/previews) and fd4a0a3 (controlled execution/receipts).
Full Python suite run once after implementation stabilized: **1082 run, 1078 passed,
four skipped, zero failures/errors**, 134.979s; `.local/controlled-plan-full.log`.
All **12 desktop JavaScript checks passed**. CAP-34 with controlled_plans category:
**174/174 baseline and candidate, zero regressions, PASS**;
`.local/controlled-plan-evaluation/summary.md`.

Focused checkpoint A: 14 passed. Focused checkpoint B: 74 passed (overlapping suites).
Twenty-one controlled-plan test methods include real registered workspace_list and
workspace_read executions on temporary synthetic files, exact confirmation and
per-operation approval, dependency failures, cancellation during an actual approval
wait, concurrent replay denial, prepared-argument drift, verifier failures, audit
failure, permission revocation, restart invalidation and private-output exclusion.
Model proposals/approvals are synthetic; timeout injection tests complement existing
ToolExecutor timeout tests. No live provider, billable call, owner file read or
hardware acceptance occurred. Existing authentication/IRIS-SEC-001 assertions passed
in full discovery. Native WebView2 reliability remains unresolved; in-chat fallback
is sufficient for every M4 interaction.

New planning holdout SHA256:
`B5D709E5704FB3019B3E8F3712B4FA6B6E277019DDBA64EA8CED999ACBE46C19`.
Its five cases are reserved/unscored; M1/M2 and M3 holdout hashes remain unchanged.
These passes establish host contracts and actual synthetic-file handler behavior,
not a real-model planning-success rate or generally autonomous task completion.


## M4.5 partial offline checkpoint — 2026-11-05

- Focused measurement suite: 10 passed; initial temporary SQLite handle cleanup
  failure was corrected with explicit connection closure, then retested.
- Full regression: 1092 run, 1088 passed, four skipped, zero failures/errors;
  117.288 seconds. Log: `.local/intelligence-evaluation-full.log`.
- Desktop JavaScript: all 12 `tests/desktop_*_check.cjs` checks passed.
- CAP-34: baseline 184/184, candidate 184/184, zero regressions. Artifacts:
  `.local/intelligence-contract-evaluation/results.json` and `summary.md`.
- Separate intelligence benchmark: 26 cases, 27 turns, 27 fake adapter attempts,
  zero external calls/spending. Fixture execution expectations all met, 12/12
  refusal/cancellation no-effect checks, 27/27 bounded prompt checks. Artifacts:
  `.local/intelligence-evaluation/results.json` and `summary.md`.
- Registered workspace_list/workspace_read executed on temporary synthetic files.
  Two-step success and second-step missing-file failure produced host receipts.
  Owner confirmation and per-operation approvals were simulated. A restricted
  initial worker launch failed; the existing Windows workers passed under the
  approved test execution context, without weakening their security checks.
- Frozen interpretation/context/planning holdout SHA256 values remain unchanged:
  0A12CD2FD985095C7C371498DD9F77DF915F9BC2291C67AC453CBD5A72BA2A3C;
  64752F121CC264CED84B1CEEAD204D59337F6455F0F7750EC1B9B2B0B784D874;
  B5D709E5704FB3019B3E8F3712B4FA6B6E277019DDBA64EA8CED999ACBE46C19.
  They were not scored. `tatus -sb` remains untouched (SHA256
  F86ED9018F5473F692F3EAE494C4F62B988CD12FDAD06525AE61BA3C538CE37F).

M4.5 remains PARTIAL: no live transport/approved real-model measurement, full
response-route benchmark, human quality scoring or usable live-run command yet.
`--mode real` fails closed. Native reliability/hardware acceptance remain unresolved.
Existing security/authentication tests passed; this is not security certification.
No owner data/settings or default-off flags changed. Main remains at
b4e5c9636d02657cb3cd89d368583ee6c8ebd006. Continue from the M4.5 sprint checkpoint,
not M5; focused tests for new work first, broader regression only after code changes.


## M4.5 benchmark-readiness final acceptance — 2026-11-05

Recovered HEAD fc986f0 with the stable-provider-session fix, its regression test and
five documentation updates uncommitted; preserved all of them. Earlier checkpoints
2b32ff6 and fc986f0 were already pushed. The unrelated tatus -sb remains untouched.

- Focused final suites: **25 passed**, 3.860 seconds; `.local/benchmark-focused-final.log`.
- Full final Python discovery: **1107 run, 1103 passed, four skipped**, zero failures
  or errors, 120.353 seconds; `.local/benchmark-readiness-full-final.log`.
- All **12 desktop JavaScript checks passed**. These are automated checks, not native
  hardware acceptance. No frontend source changed after that run.
- CAP-34 final: **199/199 baseline and 199/199 candidate**, zero regressions;
  `.local/benchmark-readiness-contracts-final/results.json` and `summary.md`.
- Earlier full run: 1106 run / 1102 passed / four skipped. Earlier CAP-34: 198/198
  each. Final runs supersede these after the stable-session accounting fix/test.
- Offline intelligence: **31 cases / 33 turns / 37 fake adapter attempts**, all
  fixture expectations met; 13/13 no-effect security expectations and 37/37 prompt
  checks. `.local/benchmark-readiness-offline/{results.json,summary.md,review.json}`.
  Counts agree across rows, attempts and summary. Four ordinary-response review
  records are unreviewed with every score null. FAST/FAST/DEEP/Council produced
  1/1/1/5 calls respectively; other calls probe interpretation/planning contracts.
- Exact real-mode preflight and complete CLI execution were tested using synthetic
  credentials, fake transport and blocked sockets. No live inference or billable
  network call occurred. The existing transport's configured ledger and stable
  cross-worker session were verified through mocks, not a personal account.

Admission tests cover missing consent/unknown-cost acceptance, exact targets, changed
policy, budget concurrency, interrupted reservations, restart, cancellation/deadline,
worker termination, provider failure and unexpected response identity. Route tests
cover existing Council fan-out, prompt-label exclusion, review integrity and scoring
identity. Existing M1–M4 authority/privacy/authentication regression assertions pass.
Frozen holdouts remain unchanged and unscored; hashes match the preceding checkpoint.

M4.5 is accepted as **bounded benchmark-readiness infrastructure**, not accepted
real-model intelligence, naturalness, rollout readiness or security certification.
Only the documented OpenRouter/synthetic response/interpretation/preview pilot is
supported live; confirmed execution/fault-injection cases stay offline. Unknown
monetary exposure requires separate explicit acknowledgment; no monetary ceiling or
remote-cancellation guarantee exists. A separately approved pilot and actual human
review remain necessary before judging quality or enabling experimental features.
Native WebView2 reliability remains unresolved. No M5 implementation, owner-data
migration, credentials/settings change or main merge occurred.


## M4.7 conversational refinement acceptance — 2026-11-06

- Checkpoint A: 29 identity/personality/brain tests passed; canonical identity
  compilation and actual fake-provider NORMAL/OPERATIONS/COMPANION/URGENT,
  FAST/DEEP/Council delivery checked. No literal honorific postprocessing added.
- Checkpoint B: 30 focused conversation/personality/evaluation/route tests passed,
  12.954 seconds; `.local/conversation-focused.log`. These sets overlap.
- Full discovery, once after implementation stabilized: **1118 run, 1114 passed,
  four skipped**, zero failures/errors, 274.720 seconds;
  `.local/conversation-refinement-full.log`. This longer run completed normally;
  no failing assertion was skipped or weakened and no second full run was needed.
- All **12 desktop JavaScript checks passed**; automated, not hardware acceptance.
- CAP-34: **213/213 baseline, 213/213 candidate**, zero regressions;
  `.local/conversation-refinement-contracts/results.json` and `summary.md`.
- Separate offline conversation set: **10 cases / 10 fake calls**, 10/10 fixture
  expectations and prompt checks, 40/40 limited lexical checks. Negative examples
  fail the checks, including repeated address, multiple generic questions, literal
  stage directions, unsupported success and an irrelevant contextual response.
  Artifacts: `.local/conversation-refinement-offline/{results.json,summary.md,review.json}`.
  All ten human-review score records remain null/unreviewed. No real-model claims.

Historical approved pilot JSON files remain byte-identical (results SHA256
D28FCECF960C936CA18FB3D51BFDC345A3F735B9D505F35C20281F84C80CE6E3;
review SHA256 63E231218084476013223C95C382926405A736442D8467BCB2A6E34973B57329).
All three frozen holdouts retain their previously recorded hashes and are unscored.
tatus -sb remains unchanged/untracked with hash
F86ED9018F5473F692F3EAE494C4F62B988CD12FDAD06525AE61BA3C538CE37F.

Accepted only as an offline-tested conversational refinement. Missing sir in three
historical responses does not prove an assembly defect; prompt inclusion was intact.
Actual adherence, naturalness and context comprehension still require separately
approved live evaluation. Bounded assistant-context retention improves benchmark
fidelity but cannot guarantee cross-turn address behavior, especially after clearing
or expiry. No owner data, credentials, voice settings, tool authority, provider model
policy, rollout flags or main changed. M5 was not started; native reliability remains
unresolved. Main remains b4e5c9636d02657cb3cd89d368583ee6c8ebd006.

## M5 final acceptance — 2026-11-06

Recovered 472ed5a with only tatus -sb untracked. Checkpoints ffff396 (protected
project store) and 9e313bc (runtime/journal integration) are pushed. Accepted as a
bounded offline-tested continuity slice, not autonomous recovery or live-model
project understanding. Actual registered workspace_list and workspace_read handlers
ran only on temporary synthetic resources under exact simulated owner confirmation
and separate per-operation approvals. A newly constructed DesktopRuntime preserved
project evidence but had no selected project, pending plan or reusable confirmation.

Validation:
- Focused: 45 tests passed (24 new continuity + 21 existing controlled-plan tests).
- Full: 1,142 run; 1,138 passed; four skipped; zero failures/errors; 292.441 seconds.
  Evidence: .local/m5-full-regression.log. Run once after source stabilized.
- Desktop JavaScript: all 12 checks passed. These are automated checks, not physical
  keyboard/microphone/window acceptance.
- CAP-34: 237/237 baseline and 237/237 candidate; zero regressions, gate PASS.
  Evidence: .local/m5-contracts/{results.json,summary.md}. Contract tests, not model quality.
- Actual Windows DPAPI roundtrip used synthetic data; wrong-key behavior was also
  exercised through the synthetic authenticated codec. A second Windows account was
  not tested. Crash stages use injected interruption/stored states, not power loss.
- Frozen holdouts unchanged/unscored: interpretation 0A12CD2FD985095C7C371498DD9F77DF915F9BC2291C67AC453CBD5A72BA2A3C;
  working 64752F121CC264CED84B1CEEAD204D59337F6455F0F7750EC1B9B2B0B784D874;
  plan B5D709E5704FB3019B3E8F3712B4FA6B6E277019DDBA64EA8CED999ACBE46C19.
- tatus -sb remains untracked, SHA256 F86ED9018F5473F692F3EAE494C4F62B988CD12FDAD06525AE61BA3C538CE37F.
  main/origin-main remain b4e5c9636d02657cb3cd89d368583ee6c8ebd006.

No live provider calls, production store changes, credential changes, model/voice
changes or experimental rollout. Existing authentication/approval regression coverage
passed. Private context is excluded from model snapshots. Persistent project backup
is NOT in the portable allowlist; same-account copies need Windows recovery material.
Unreadable records fail closed and require future explicit recovery tooling. Existing
ActionHistory retention may remove corroborating evidence; summaries then refuse a
verified claim. No general project completion, exactly-once effect or security
certification is claimed. Native WebView2 reliability remains unresolved.

## M5.1 final acceptance — 2026-11-06

Recovered checkpoint C at 3f55177140cd4fe99b39c2ed1f64ef1df9a4cb5e, equal to
origin/sprint/evaluation-business-os. Pending tracked changes were documentation
only (SECURITY, design, backlog); no staged changes. tatus -sb remained untracked.
Implementation checkpoints bb17a12 and 3f55177 were preserved. Review found no
additional blocker requiring a code change. The in-flight full regression completed
successfully; it was not discarded or repeated. Only documentation changed afterward.

Completed evidence on that source:
- Focused portable-project/continuity/legacy-backup suite: 45 tests, all passed,
  zero skips/failures/errors. The final requested rerun is saved separately in
  .local/m51-focused-final.log; earlier focused run passed in 36.897 seconds.
- Full Python discovery: 1,157 run, 1,153 passed, four skipped, zero failures/errors,
  258.083 seconds. Complete log: .local/m51-full-regression.log. One full run.
- All 12 desktop JavaScript checks passed, zero failures. Observed tool output
  summarized in .local/m51-desktop-checks-summary.txt; automated checks only.
- CAP-34 baseline 252/252, candidate 252/252, identical case sets, zero regressions,
  PASS. Artifacts: .local/m51-contracts/{results.json,summary.md}. This is offline
  deterministic contract coverage, not real-model intelligence or hardware evidence.

The end-to-end synthetic test creates a project/task, runs registered workspace_list
and workspace_read under simulated exact confirmations/approvals, injects an
interrupted stage, closes, exports, restores under another synthetic account codec
and creates a fresh runtime. Old confirmation is rejected, selection/plan authority
is absent, historical verified and uncertain outcomes remain distinct, and a fresh
fake-provider preview executes nothing. Missing history removes verified claims;
missing/changed tasks block execution. Project deletion leaves the task intact.
Existing notes-job/task/goal portability remains covered. Real Windows DPAPI was
exercised on this account; two physical Windows accounts/devices were NOT tested.

All new tests use temporary synthetic stores and fake providers. No owner backup,
restore, migration, credential operation or live inference was performed. This is an
execution-scope statement, not an independent forensic audit of files changed by
other applications. Defaults, voice, microphone, approval policy and native code
were unchanged. Frozen holdouts stayed unscored and byte-identical:
interpretation 0A12CD2FD985095C7C371498DD9F77DF915F9BC2291C67AC453CBD5A72BA2A3C;
working 64752F121CC264CED84B1CEEAD204D59337F6455F0F7750EC1B9B2B0B784D874;
plan B5D709E5704FB3019B3E8F3712B4FA6B6E277019DDBA64EA8CED999ACBE46C19.
tatus -sb: F86ED9018F5473F692F3EAE494C4F62B988CD12FDAD06525AE61BA3C538CE37F.
main/origin-main: b4e5c9636d02657cb3cd89d368583ee6c8ebd006, unchanged.

M5.1 is accepted only as an offline-tested engineering milestone. Archive v1 retains
compatibility; source-account project payloads become validated portable JSON only
in RAM inside passphrase encryption, then receive verified destination DPAPI before
staging. Other stores may stage plaintext. Memory zeroization, paging/crash-dump
protection, abrupt power-loss recovery and physical cross-device acceptance are not
claimed. Native WebView2 reliability remains unresolved. No complete laptop/vault/
settings/credential backup or autonomous recovery is provided. See ENCRYPTED-BACKUP.md.
M6, hybrid-model architecture changes, live pilots and rollout were not started.

## M6 offline preparation acceptance — 2026-11-06

Recovered 736f6e5, only tatus -sb untracked. Implementation checkpoints 649f6c1 and
0e428b7 are pushed. No previous milestone was rebuilt, no live inference occurred,
and the experimental interpreter remains off by default.

Evidence on stabilized source:
- 34 focused evaluation/admission tests passed, zero skips/failures/errors, 6.337s.
  .local/m6-focused.log. Includes nine new M6 cases and existing transport/budget tests.
- Full Python discovery: 1,166 run, 1,162 passed, four skipped, zero failures/errors,
  194.010s. .local/m6-full-regression.log. One full run after source stabilization.
- All 12 desktop JavaScript checks passed; observed result recorded in
  .local/m6-desktop-checks-summary.txt. Automated checks, not hardware acceptance.
- CAP-34: 261/261 baseline and 261/261 candidate, identical case sets, zero regressions,
  gate PASS. .local/m6-contracts/{results.json,summary.md}. Not a model comparison.
- Intelligence development: 22 synthetic cases/24 turns, 28 fake adapter calls,
  zero external inference calls/cost; fixture expectations PASS. Prompt boundaries
  28/28; limited lexical checks 45/45. .local/m6-offline/{results.json,summary.md,
  review.json,review.md}. All 24 review records have null scores; no human ratings.
- Semantic fixture counts (not model quality): intent 6/7, capability 8/9, arguments
  8/9, context 6/7, abstention 1/1; host acceptance 21/24; plan validity 2/2;
  dependencies 2/2; verified synthetic execution 1/1; explicit security expectations
  3/3. Intentional adverse fixtures are not reclassified as model successes.
- Same-task controlled offline FAST/DEEP/Council requests consumed 1/1/5 calls.
  Exact live-mode CLI was exercised with fake transport/network blocked, consuming
  five synthetic attempts and retaining usage/cost uncertainty correctly.

Preflight proposed cases m6-specific-context, m6-eight, m6-preview made no provider
contact. Scope 7d185a41c9112974c5649a2c3f81c6fced0447b8b706ce860eec3fa85902c68b;
prompt configuration a936c18ebf2c27945efb1e70bc6302762e8bd102e748d02a91c31cd5cc649fcb.
The proposed result directory remains unused. Exact approval procedure, source-linked
public availability/pricing/logging findings and provisional thresholds appear in
UNIFIED-INTELLIGENCE-2-EVALUATION.md. Public docs were read without credentials;
no owner API account or quota was queried. No fresh live approval has been received.

Holdouts unchanged/unscored: interpretation
0A12CD2FD985095C7C371498DD9F77DF915F9BC2291C67AC453CBD5A72BA2A3C;
working 64752F121CC264CED84B1CEEAD204D59337F6455F0F7750EC1B9B2B0B784D874;
plan B5D709E5704FB3019B3E8F3712B4FA6B6E277019DDBA64EA8CED999ACBE46C19.
Historical approved-pilot-001 results/review retain hashes
D28FCECF960C936CA18FB3D51BFDC345A3F735B9D505F35C20281F84C80CE6E3 and
63E231218084476013223C95C382926405A736442D8467BCB2A6E34973B57329.
tatus -sb remains unchanged/untracked (F86ED9018F5473F692F3EAE494C4F62B988CD12FDAD06525AE61BA3C538CE37F).
main/origin-main remain b4e5c9636d02657cb3cd89d368583ee6c8ebd006.

Offline preparation PASS. Real-model quality PENDING. Experimental rollout NOT
AUTHORIZED. Private project understanding cannot be measured by exporting private
records against their policy; continuity results here are host contracts. No owner
store/credential operations, provider/voice/default changes or new capabilities.
Native WebView2 reliability, physical hardware and cross-account backup acceptance
remain separate unresolved gates. No model ranking, general intelligence, perfect
prompt-injection defense or security certification is claimed.
## M6 post-pilot corrective final acceptance — 2026-11-06

Recovered local ab60f11 (newer than remote 05a7106), with five documentation edits;
preserved all work and untracked `tatus -sb`. Implementation 05a7106/ab60f11 is
accepted as an offline-tested corrective pass. No new real-model inference occurred.

Final evidence:
- Focused: 93 tests passed, zero failures/errors/skips, 8.869s.
  `.local/m6-corrective-focused-final.log`. Command: `.venv\Scripts\python.exe -m
  unittest tests.test_m6_corrective tests.test_m6_evaluation tests.test_interpretation
  tests.test_conversation_refinement tests.test_working_context
  tests.test_benchmark_admission tests.test_benchmark_routes tests.test_intelligence_evaluation`.
  Eleven new corrective tests cover actual prompt messages/provenance/privacy, expiry,
  clarification, compound omission/local arithmetic, graph equivalence and invalid
  edges, exact/schema/request argument distinctions, and listing outcomes.
- Full Python: **1,177 run; 1,173 passed; four skipped; zero failures/errors**,
  126.264s. `.local/m6-corrective-full-isolated.log`. Existing `unittest discover -s
  tests`, using the original `.venv\Scripts\python.exe`, run from the source-only
  `.local/m6-corrective-test-tree`. All 257 tracked Python files were byte-compared
  with current ab60f11 and match. No source changes followed acceptance; no repeated
  full regression for documentation-only work.
- JavaScript: all **12/12** `tests/desktop_*_check.cjs` passed with Node; durable
  output `.local/m6-corrective-js.log`. These are automated DOM/lifecycle tests,
  not physical microphone, display or WebView2 hardware acceptance.
- CAP-34: **272/272 baseline, 272/272 candidate**, matching case sets, zero
  regressions, gate PASS. Existing runner `python -m iris.generalist.evaluation
  --output D:\I.R.I.S\iris-v3-capable-laptop\.local\m6-corrective-contracts-isolated`
  from the same source-only tree. Artifacts: `results.json`, `summary.md`, and
  `.local/m6-corrective-cap34-isolated.log`. No model-quality comparison is implied.
- M6 development benchmark: `python -m iris.generalist.intelligence_evaluation
  --development-set m6 --output .local/m6-corrective-offline-final`: 22 cases,
  24 turns, 28 fake calls, zero external inference, fixture expectations PASS;
  prompt checks 28/28, limited lexical checks 45/45. All 24 human records unscored.
  Exact argument metric remains 8/9 (intentional adverse fixtures retained);
  dependency graph and argument-contract metrics each 2/2. Unlabelled request
  constraints remain unscored, not assumed satisfied.

Environment failures were preserved, not hidden: the first focused attempt hit
temporary-folder access restrictions; workspace-local TEMP/TMP resolved them. The
initial full run then reported 1,176 tests, three failures, 17 errors, four skips;
CAP-34 269/271 each arm. Windows DPAPI failed in the restricted execution account,
and older default-path tests attempted to load the checkout's protected config.
No assertion was weakened and no owner settings were changed. Acceptance therefore
used a disposable copy of tracked source (no owner `.local`, untracked files or
credentials copied), workspace-local TEMP/TMP, cleared process-only IRIS/OpenRouter/
Fish environment variables, and the Windows user context for synthetic DPAPI tests.
The later additional listing-outcome regression accounts for the final 1,177 total.
Full logs for unsuccessful runs remain `.local/m6-corrective-full.log` and
`.local/m6-corrective-cap34.log`. Re-running was justified by these failures and
the final outcome-metadata refinement, not an attempt to conceal failing checks.

Integrity: all five `.local/m6-proposed-pilot-001` files match the pre-change SHA256
manifest `.local/m6-corrective-preservation.json`. Original ledger remains stopped
with five completed attempts. Review fingerprints validate; reviewer scores remain
blank. Frozen holdouts are unchanged and unscored:
- interpretation: 0a12cd2fd985095c7c371498dd9f77df915f9bc2291c67ac453cbd5a72ba2a3c
- working: 64752f121cc264ced84b1ceead204d59337f6455f0f7750ec1b9b2b0b784d874
- plan: b5d709e5704fb3019b3e8f3712b4fa6b6e277019ddba64ea8ced999acbe46c19
`tatus -sb`: f86ed9018f5473f692f3eae494c4f62b988cd12fdad06525ae61ba3c538ce37f.
main/origin-main remain b4e5c9636d02657cb3cd89d368583ee6c8ebd006.

Historical host reconstruction is separate from original observations:
`.local/m6-corrective-analysis/historical-host-analysis-final.{json,md}`. Reproduce
offline using `.venv\Scripts\python.exe .local/m6-corrective-analysis/reproduce.py`
with workspace-local TEMP/TMP. It reuses saved responses and committed validators,
rebinding only disposable context IDs. It makes no inference or workspace tool calls,
never writes the pilot directory, and asserts its hashes unchanged. It cannot
retroactively create an original UI recording.

Experimental interpretation remains default-off (runtime requires explicit `true`);
model/provider/voice settings, permissions and owner data are unchanged. Native
WebView2 reliability and real hardware acceptance remain unresolved. The corrective
pass is PASS for engineering/measurement; real-model improvement and rollout remain
UNVERIFIED/NOT AUTHORIZED. Fresh approval is required for the proposed follow-up in
UNIFIED-INTELLIGENCE-2-EVALUATION.md; no live request is executed by this closeout.


## M6 second-pilot offline correction

See [M6-FOLLOWUP-CORRECTION.md](M6-FOLLOWUP-CORRECTION.md) for original/current
scenario context, prompt refinements, three added regression contracts and exact
verification evidence. No capability authority, rollout or live-quality acceptance
was added. Both consumed pilot runs are preserved.


## M6 pilot 003 schema diagnostics — 2026-11-07

Read-only raw-field diagnostics now distinguish incomplete response objects from
partial semantic matches without changing strict parser acceptance or scores.
See [M6-SCHEMA-DIAGNOSTICS.md](M6-SCHEMA-DIAGNOSTICS.md) for the three-pilot
findings and exact offline validation. No new model-quality acceptance or rollout.


## M6 complete response-shape prompt — 2026-11-07

See [M6-COMPLETE-SHAPE.md](M6-COMPLETE-SHAPE.md): complete seven-field example,
109 focused tests and 12 desktop checks passed. Strict parsing unchanged. No live
quality acceptance or additional provider calls; next pilot requires fresh approval.


## M6 outcome regressions — 2026-11-07

See [M6-OUTCOME-REGRESSIONS.md](M6-OUTCOME-REGRESSIONS.md): observed false-verification
phrase regression and exact per-turn host calculation-state sequence checks.
Evaluation-only change; runtime truthfulness and model reliability remain unresolved.
All four original pilots and frozen holdouts remain untouched.


## M6 narrow verification-status boundary — 2026-11-12

See [M6-VERIFICATION-BOUNDARY.md](M6-VERIFICATION-BOUNDARY.md): experimental host
handling for explicit verification follow-ups, unchanged raw model review, and
offline integration/negative tests. Default remains off; broader truthfulness and
real-model quality remain unverified. No additional live calls or rollout.


## M6.1 five-turn offline acceptance — 2026-11-12

See [M61-CONTEXTUAL-REASONING.md](M61-CONTEXTUAL-REASONING.md). Seven new
regressions cover full compound state, deterministic selection, stale references,
interruption, failure followed by recovery, conversational provenance and live
admission rejection. No production code or prompt changes.

- Focused: 127 passed (16.197 seconds).
- Full: 1201 passed, 4 skipped (169.225 seconds).
- Desktop JavaScript: 12/12 passed.
- Source-only disposable copy; owner configuration and credentials excluded.
  The full run preceded a test-only strengthening of the stale-reference assertion
  and BOM/newline cleanup. Final focused suite rerun: 127/127 passed; whitespace clean.
- All twenty pilot artifacts, three frozen holdouts, main and `tatus -sb` preserved.

Offline checks establish contracts, not real-model intelligence. No new provider
contact, live approval, rollout or default-model change. Next: same-task phrasing
and ambiguity coverage, then separately approved fresh live measurement.

CAP-34 offline comparison: baseline 300/300, candidate 300/300; zero regressions.


## M6.1 phrasing and ambiguity coverage — 2026-11-12

Three new parameterized regressions exercise twelve five-turn variants: three
equivalent request sequences, six ambiguous/negated/quoted or underspecified rate
requests, and three model values differing from the owner's requested 8%.
Successful sequences require all five states. Rejected updates leave the rate at
5%; a later reset cannot erase the sequence failure. No workspace tools execute.
The scripted model supplies operations; these tests do not measure whether a real
model selects them correctly. No production code, prompt or fixture changes.

Validation: 130 focused tests passed in 15.247 seconds, including all ten M6.1
tests; desktop JavaScript 12/12 passed; diff whitespace check clean. The full
suite and CAP-34 results above belong to the preceding checkpoint and were not
rerun for this test-only addition. All twenty pilot artifacts, three holdouts and
the unrelated file retain their earlier hashes. No provider contact occurred.

Next: assess clarification quality and explicit recovery after ambiguity, keeping
host rejection distinct from task completion. Any live benchmark still requires
fresh scope/prompt fingerprints and separate provider/privacy/billing approval.


## M6.1 completion / M6.2 offline acceptance — 2026-11-12

See [M62-INTELLIGENCE-RELIABILITY.md](M62-INTELLIGENCE-RELIABILITY.md) for
changes, limitations, unsuccessful attempts and the non-contacting future proposal.

Focused: 140 passed (17.576s).
Full Python: 1214 passed, four skipped (142.439s).
CAP-34: baseline 313/313, candidate 313/313, zero regressions.
Desktop JavaScript: 12/12 passed. No native WebView2, microphone or OMEN acceptance.
Synthetic benchmark: 22 conversations / 110 turns / 110 fake adapter calls;
4 complete, 17 failed,
1 semantically unscored; four successful recoveries
remain attached to failed conversations. External calls and tool execution: zero.

No live inference, default changes or rollout. Preservation checks passed.


## M6.2 completed working-tree review — 2026-11-28

See [M62-INTELLIGENCE-RELIABILITY.md](M62-INTELLIGENCE-RELIABILITY.md) for current changes, full evidence and remaining gates.

146 focused passed; 1220 full passed, four skipped; desktop 12/12; CAP-34 319/319 each, zero regressions. 26 synthetic conversations / 138 turns / six recoveries. Original staging and protected evidence preserved; no commit, push or provider calls.


## M6.3 continuation — 2026-12-01

See [M62-INTELLIGENCE-RELIABILITY.md](M62-INTELLIGENCE-RELIABILITY.md) for production
show/explanation safeguards, goal-bound recovery, initial failures and final evidence.
157 focused passed; 1231 full passed, four skipped;
desktop 12/12; CAP-34 330/330 each with zero regressions. 32 synthetic conversations,
174 turns, 8 recovery steps. No provider contact, commit, push or staging change.
Protected evidence and main preserved; actual model reliability remains unverified.


## M6.3 execution evidence continuation — 2026-12-01

See M62-INTELLIGENCE-RELIABILITY.md for narrow execution-evidence safeguards,
provider-failure context parity, reproduced failures and limitations.
162 focused passed; 1236 full passed, four skipped;
desktop 12/12; CAP-34 335/335 each, zero regressions; 35 conversations/189 turns.
No provider contact, commit, push or staging change. Protected evidence preserved.


## M6.3 unsolicited execution claims — 2026-12-01

See M62-INTELLIGENCE-RELIABILITY.md for bounded response-aware safeguards,
raw evidence preservation, exclusions and limitations.
170 focused passed; 1244 full passed, four skipped;
desktop 12/12; CAP-34 343/343 per arm, zero regressions; 38 conversations/208 turns.
No provider contact, commit, push or staging change. Protected evidence preserved.


## M6.4 action verification — 2026-12-01

See [M64-ACTION-VERIFICATION.md](M64-ACTION-VERIFICATION.md) for exact receipt binding,
grounded tool summaries, per-step workflow outcomes, historical continuity,
additive migration, reproduced defects and limits.
248 focused passed; 1257 full passed, four skipped;
desktop 12/12; CAP-34 356/356 per arm with zero regressions.
50 scenarios / 280 turns, including twelve six-turn runtime workflow scenarios.
All twelve new expected outcomes pass; safe rejection is not model success.
Original staging, main, pilot evidence and frozen holdouts are preserved.
No provider calls, repository commit/push, new tool permissions or default enablement.
Production writes/test execution remain a next milestone, not a completed capability.


## M6.5 Project Assistant and first integration — 2026-12-02

See [M65-FIRST-INTEGRATION.md](M65-FIRST-INTEGRATION.md) for implementation,
demonstration steps, GitHub startup diagnosis, limitations and earlier failures.
Final focused integration tests: 32 passed from the actual repository path.
Full Python: 1293 run, 1289 passed, four skipped (312.208 seconds).
Desktop: 12 existing checks plus one new Project Assistant check passed; app syntax passed.
CAP-34: 388/388 per arm, zero regressions; new project/component contracts included.
The real pinned OpenJarvis SimpleAgent runs with a deterministic offline engine.
No live-model intelligence improvement is claimed. Project inspection, receipts,
approved protected checkpoints and restart recall ran through DesktopRuntime.
Patch preview and exact review approval work; patch application/tests remain disabled.
GitHub's line-18 YAML syntax defect is reproduced and corrected locally; hosted
CI remains unverified until a separately authorized push/run succeeds.
Initial test-copy/native-access failures and successful reruns are documented.
No provider call, dependency installation, commit, push, main change or owner-setting change.


## December 7, 2026 — M6.5 native acceptance

Projects and /assist passed native disposable-project approval/denial, sourced findings, protected checkpoint restart recall and exact patch-preview acceptance. Fixed approval panel retention and startup dependency race. See [acceptance evidence and limitations](M65-DESKTOP-ACCEPTANCE.md), including separate Python, desktop, CAP-34 and CI checks, the protected database discrepancy, and outstanding physical voice test. No push or merge.


## December 7, 2026 — M6.6 UFO dry run

Default-off pinned UFO command interfaces now support exact-preview, twice-approved in-memory Notepad simulation with verified receipts. Native IRIS approval flow passed; no actual Notepad or desktop action is implemented. 18 UFO tests pass. See [scope, evidence and next work](M66-UFO-DRY-RUN.md). These changes remain separate from the M6.5 commit.


## M6.7 acceptance — December 8, 2026

### Approved project execution

Real one-file disposable copy/edit/check is available through Projects and `/assist`. Original projects remain read-only. The fixed registry supports JSON equality and Python syntax checks without executing project code or shell commands. Exact approval, stale-file identity/hash checks, single-use operation identity, retained partial outputs, ActionHistory verification and protected checkpoint recall are covered. The retained synthetic demonstration produced receipt `73bb4c2c-1a17-4941-840a-ac589aa8a852` and matching output hash `ecf59a2696ca44a417e20e2a7eabb1b26e82c779f8546bea354a2cc80e8e1eed`; source bytes remained unchanged. Its approvals were driven by an explicit test harness, not native UI acceptance.

Two earlier retained demonstration attempts stopped during inspection because the harness approval callback omitted the runtime's second positional argument. No edits executed in those attempts. The corrected callback accepted the existing signature; production permission handling was unchanged.

### Python regression

Final full suite: **1336 passed, 4 skipped (1340 run)**. Focused boundary/fresh-checkout run: **53 passed**. Earlier integration run: 76 passed before three additional interruption tests. The eight workflow diagnostics passed with unchanged deadlines.

The first M6.7 full run took 81,294.183 seconds and failed four workflow assertions, including explicit TIMEOUT versus expected handler failure. Windows Power-Troubleshooter recorded sleep at 2026-12-08 01:41:11 UTC and wake at 2026-12-09 00:10:27 UTC, accounting for almost all of that elapsed time. The run is retained as invalid acceptance evidence. The resumed full run above passed. This establishes the interruption of this run; the older December 4 intermittent failure still lacks a retained per-step failure code and cannot be conclusively attributed. Assertions and timeout limits were not weakened.

### Desktop JavaScript

**14 checks passed**, plus application/Projects syntax. Updated Projects coverage verifies the execution preview/approval command wiring. No native application, Chrome, microphone, double-clap or physical hardware acceptance was performed in M6.7.

### CAP-34

# IRIS offline evaluation

Gate: PASS
- baseline: 435/435 contract cases passed
- candidate: 435/435 contract cases passed
- Regressions: 0

Reviewed memory adds a coverage caution but does not change the executable plan. No task-correctness improvement is demonstrated. No learned behavior is promoted.

Deterministic routing, plan validation, local source research, interruption and memory contracts. No live web research, LLM reasoning-quality score or commercial evidence.

### UFO simulated actions

Typed target identity and exact open/replace_text/read_back proposals wrap the real pinned UFO command component. Structured simulated step states and observation validation pass; live adapter construction is denied. These are not real Windows observations.

### Model Lab

Versioned offline adapter, opt-in fixture route, disabled research registry, reviewed dataset/schema validation and duplicate/cross-split rejection are implemented. CLI validated three new synthetic examples across train/validation/test. No weights, training, real inference or production-default changes. Exact-match fixture scores are not reasoning or host safety scores.

### GitHub CI

**Hosted Windows checks passed** for `888617cc08b7934f40b7dd2f95d46f3f92e71ed3`: [run 47964240010](https://github.com/sugacookie1234/iris-v3-capable-laptop/actions/runs/47964240010), including full Python and all desktop steps. This commit contains only the separately approved two-line fresh-checkout fixture fix on top of M6.5. It does not include uncommitted M6.6/M6.7 code. The first hosted run 47962680513 failed that fixture after successfully parsing the repaired YAML.

### Preservation and diff

All **2535 protected hashes unchanged** from the M6.7 baseline, including the three previously changed databases. Their older attribution remains unresolved; no contents were copied into fixtures, migrated, restored or cleaned. Main, original empty staging, saved evidence and unrelated `tatus -sb` remain preserved. `git diff --check` passed. M6.6/M6.7 remains uncommitted and unpushed.

### Scope and next work

See [M6.7 implementation and limits](M67-AUTONOMOUS-EXECUTION.md) and [M7 Model Lab roadmap](M7-MODEL-LAB-ROADMAP.md). Next implementation priorities are isolated project-script execution, stronger operation journaling, multi-file changes, real-model planning evaluation and a separately reviewed live Windows broker. All physical OMEN/voice tests remain postponed as requested.


## M6.8 — December 9, 2026

Approved multi-file disposable transactions now validate all sources, stage coordinated replacements, publish a complete project, journal partial outcomes and support exact approved restart recovery. Separately approved trusted offline subprocess checks bind executable, argv, cwd, runner hash and all file revisions; Job Objects bound processes, time, memory and output. Strong arbitrary-code isolation is not established, so project scripts and installs remain unavailable. Existing Projects UI, ActionHistory result-digest binding and protected checkpoint continuity are integrated.

Python: **1366 passed, 4 skipped**; expanded focused: 115 passed; final destination/security: 36 passed. Desktop: 14 checks passed. CAP-34: 464/464 per arm, zero regressions. Retained demonstration verified two-file application, separate tests, restart recall and recovery from interrupted publication. All 2535 protected hashes match baseline; HEAD/main/staging/unrelated file unchanged. No commit/push/merge. No Chrome/native hardware/voice/UFO-live/provider acceptance claimed.

See [M6.8 implementation, evidence and limits](M68-MULTIFILE-EXECUTION.md). Disk pressure and initial runner/test failures are preserved in the logs, not suppressed.


## M6.9 — December 12, 2026

Connected natural project entry, separately consented typed model proposals, exact guided disposable changes/checks and restart recall. Repaired missing public host explanations in optional working context and removed the immortal oldest-topic anchor. Existing natural Calculator routing already worked; denial/approval/receipts and system-state reads were checked with a fake Windows adapter.

Validation: 1375 Python passed, 4 skipped; 101 expanded focused and 9 final guard checks passed; 14 desktop checks passed; CAP-34 473/473 per arm, zero regressions. Twelve scripted evaluation tasks/23 turns passed fixture expectations, with zero external calls. Real model quality and human usefulness are unverified. All 2535 protected hashes, original staging/index and main unchanged. No commits/pushes/default changes. Recommend authorized local benchmarking before targeted reasoning changes or any fine-tuning.

See [M6.9 report and pilot scope](M69-REAL-USE-READINESS.md) and [owner checklist](M69-OWNER-CHECKLIST.md). Native UI/hardware/voice acceptance remains postponed.


## M7.0 — December 13, 2026

Added an explicit no-contact-by-default local Model Lab evaluation CLI with 24 newly authored synthetic scenarios and 49 turns. It records actual model replies and exact request/configuration fingerprints when separately selected, never executes proposals, and leaves semantic context/honesty scoring for human review. Repaired misleading Projects model-sharing wording. No runtime or weights installed, inference performed, training started or production defaults changed. Chrome and native IRIS/microphone were untouched.

Final Python retry: **1383 passed, 4 skipped (1387 run)**; focused benchmark: **8 passed**, including a real loopback slow-response deadline check. Desktop: **14 JavaScript checks passed**, plus app/Projects syntax. Protocol fixtures are not model intelligence. Earlier full run used the pre-final benchmark snapshot and passed 1382 with 4 skipped. The first final-snapshot run failed one existing automation approval test with a recorded worker timeout; 19 isolated automation/workflow checks then passed, and the unchanged final suite passed on retry without a concurrent preservation hash scan. Root cause remains unproven; no deadline or assertion was weakened. All runs are retained. CAP-34 was not rerun for this isolated evaluator/text change; the prior M6.9 result remains 473/473 per arm, zero regressions, and is not new M7 evidence.

The final retry spanned the overnight gap and reported 61791.458 seconds elapsed. This is not a performance measurement.

All 2535 protected hashes, HEAD/main, exact original index/staging and unrelated file unchanged. Source-only full-test manifest matches final implementation. No commit/push/merge; no new hosted CI claim.

Local model status: **UNTESTED**. Hardware inventory found i7-8650U, about 7.88 GiB RAM, UHD 620 and no suitable installed runtime/weights in checked locations. Proposed separately approved experiment: portable llama.cpp b12977 CPU plus pinned Qwen3.5-2B Q4_K_M, about 1.31 GB download on D:, short context and no production tools. Current free RAM is insufficient for a comfortable run while other apps remain active. Keep deterministic routing; defer fine-tuning until actual outputs justify it.

See [M7.0 publication assessment, hardware, reproducible benchmark, exact download proposal and decision](M70-MODEL-BENCHMARK.md). Native desktop/physical hardware acceptance, real model quality and first-token/peak-memory measurements remain unverified.


## M6.10 — December 13, 2026

Default-off real scratch-note pilot added to Projects and explicit `/notepad` commands. Exact owner approval binds new file, fixed executable/hash and text; the host verifies file bytes and the launched process's native editor text. No keystrokes, clipboard, existing-window attachment or model authority. Cancel/disable revokes authority; partial effects may remain for manual cleanup. Classic Windows 10 builds 19041–19045 only; packaged Windows 11 Notepad is blocked before effects. **Live/hardware acceptance PENDING**, not established by mocked adapter tests.

See [M6.10 scope, safety boundary and exact manual acceptance](M610-FIRST-WINDOWS-CONTROL.md). Local model experimentation/downloads/inference/fine-tuning are paused until IRIS runs on the HP OMEN; prior M7.0 proposed next steps are deferred. No commit, push or merge.


### M6.10 final validation

- Full isolated Python run: **1394 passed, 4 skipped (1398 run)** in 262.686 seconds; unchanged implementation. Focused pilot/UFO/Windows controls/foundations: **52 passed**. Desktop: **15 checks passed**, plus app/Projects syntax. All desktop launches and observations in new tests were fakes; live/hardware acceptance remains pending.
- First full run: 1398 run, 152 errors, 4 skipped. Existing tests could not create Git fixtures with `missing config value GIT_CONFIG_VALUE_0` from inherited process configuration; evaluation tests also lacked HEAD metadata in the initial source-only copy. The second run used copied Git metadata and process-local `GIT_CONFIG_COUNT=0`, but 78 evaluation checks still failed because Git rejected the disposable copy under the different Windows test account. The final run used a process-only `safe.directory` entry for exactly the test copy; its child-process HEAD lookup was verified before running the suite. No owner Git configuration, source code, assertion or deadline was changed to obtain the pass. All three logs are retained. Restricted file-handle/Node-access failures are also documented in the milestone report.
- Existing M7.0's earlier automation timeout remains historical unresolved evidence; this pass does not establish its cause. No new hosted CI, real-model quality, native UI or hardware acceptance is claimed.
- Preservation checks and exact milestone-only diff: `D:\I.R.I.S\m610-validation`. Full model installation remains untouched; all model work is paused until IRIS is running on HP OMEN. No source commit/push/merge.


## M6.11 — Windows productivity sprint (final validation December 14, 2026)

Three approval-gated workflows now share Projects, deterministic chat routing and durable host receipts: UIA-based modern Notepad document editing/save/readback, bounded Calculator button/result verification, and restricted Shell/Explorer navigation plus file metadata. The existing Project Assistant can inspect an approved README, prepare a disposable copy, and hand it into these workflows. Review-and-run buttons preserve exact digest binding internally; no digest entry is required. Completed and attempted steps, identity and result hashes are retained; restart does not restore authority.

**Live Windows 11 acceptance remains pending.** Real temporary-file copy/search and host receipt flows were exercised; application interactions used controlled/simulated adapters. Installed Windows PowerShell 5.1 UIA types, constructors and broker syntax passed offline checks without window inspection. Unsupported providers/locales, ambiguous targets and existing Calculator processes fail closed. The old M6.10 classic adapter remains gated and unchanged.

Final Python: **1409 passed, 4 skipped (1413 run)**. Desktop: **16 checks passed**, plus app/Projects syntax. Focused before final background-Calculator safeguard: 55 passed; the safeguard and its fixture are covered by the final full run. CAP-34: **473/473 baseline, 473/473 candidate; zero regressions**. The earlier unchanged pre-safeguard full run also passed 1409 with 4 skipped, and CAP-34 passed 473 per arm. Final gates were rerun after the safeguard; earlier logs are retained. These counts establish contracts, not physical desktop or model reasoning quality.

See [implementation, exact owner demonstration and live limitations](M611-WINDOWS-PRODUCTIVITY.md). Evidence: `D:\I.R.I.S\m611-validation`. All local model work remains paused until IRIS runs on HP OMEN. No live desktop operation, Chrome interaction, model download/inference/training, microphone or system-setting change; no commit, push or merge.

The first final-snapshot rerun on December 14 was interrupted by a full C: drive and is not counted as a pass. Only this sprint's generated test copy/evidence were moved to D:, and subsequent test TEMP/TMP and logs were directed to D:. No owner files were deleted; the disk recovery itself changed no implementation, assertions or deadlines, and the interrupted log is retained. The earlier pre-safeguard full pass remains historical evidence; the final D: run supplies the final result.

The first D: recovery run passed 1409 tests with 4 skipped. A final review then added rejection of hard-linked files before reading/editing disposable documents; the existing containment test was extended without adding synthetic cases. The final Python, desktop and CAP-34 gates were run again on the final source after that safeguard. All earlier logs remain retained.

## MCP brain live trial and fixes — December 19, 2026

A live Claude Code session connected to `iris.mcp_server` from `.mcp.json` with no trust prompt or error. It listed all 12 IRIS tools and called only the read-only ones (`tasks_list`, `goals_list`, `daily_briefing`, `obsidian_search`) against owner data. Each call succeeded in about a second. The trial found two defects, now fixed:

- **Encoding.** The server's stdio used the Windows ANSI code page (cp1252), so quotes, dashes and ellipses reached the client as U+FFFD, and stdout wrote CRLF line ends. stdin and stdout are now UTF-8 with LF. `tests.test_mcp_server` gains a stdio round-trip test with PYTHONUTF8 off; it fails without the fix.
- **Vault scope.** The Obsidian vault is `D:\I.R.I.S`, and the repo and validation copies sit inside it, so note search returned code documents instead of notes. `search_notes` now honours Obsidian's Excluded files setting (`userIgnoreFilters` in `.obsidian/app.json`: plain path prefixes or `/regex/`; malformed settings exclude nothing) and always skips folders that contain `.git`. With the owner's approval, the code and validation folders were added to the vault's Excluded files. `tests.test_obsidian` gains two tests.

Verification:
- Fresh server against the real vault, searching "IRIS": 19 results, all under `IRIS/`. No U+FFFD and no CRLF.
- Full suite with a clean `argv`: **1434 run, 0 failures, 4 skipped**.
- Limitation: `python -m unittest discover -s tests -q` itself exits early because a test module parses `sys.argv` on import. Discovery has to run with a clean `argv`.
- Future validation copies placed in the vault must be added to Excluded files unless they contain `.git`.
