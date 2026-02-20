# UR-001 — Voice Input

**Requested:** 2026-02-19
**Stage filed:** Gate 2
**Status:** Someday Maybe (v.2+)

## Request
User should have the option to speak instead of type in the Chat Panel.

## Why not MVP
Requires browser speech-to-text API (Web Speech API) or integration with a
transcription service (Whisper). Adds a dependency and UX surface not critical
to the core approval loop. Good v.2 feature once the text-based flow is validated.

## Implementation notes (when picked up)
- Web Speech API: zero dependencies, browser-native, free — but accuracy varies
- OpenAI Whisper API: higher accuracy, costs tokens, requires API key (already have one)
- Recommend: Web Speech API for v.2 (free, no new dependency); Whisper as upgrade path
- UI: microphone button next to send in Chat Panel (Screen 1 wireframe bottom bar)
