# UR-002 — OAuth Sign-in via Existing Claude/OpenAI Subscriptions

**Requested:** 2026-02-19
**Stage filed:** Gate 2
**Status:** Partially blocked — Codex path viable v.1; Claude path blocked pending Anthropic policy change

## Request
Allow users to sign in with their existing Claude.ai or ChatGPT subscription via
OAuth instead of managing individual API keys. Smoother onboarding.

## Current state of the ecosystem (as of 2026-02-19)

### OpenAI / Codex CLI — partially viable today
Codex CLI has an official OAuth login flow (`codex login`) that authenticates with a
ChatGPT Plus/Pro account and caches the credential locally at `~/.codex/auth.json`.
If the cached token is a standard OpenAI bearer token (unconfirmed), primer could read
it from disk and use it for API calls without the user ever entering a key.

This would mean: user runs `codex login` once in terminal → primer reads `~/.codex/auth.json`
→ ChatGPT Plus subscription used for all LLM calls, no API key entry needed.

ToS status: grey area — token is on the user's own machine for their own use, but
OpenAI has not explicitly authorized third-party apps to read Codex CLI credentials.
Track as a v.1 option; validate ToS before shipping.

### Anthropic / Claude Code — currently blocked
Claude Code CLI had an equivalent flow (`claude setup-token`, generating `sk-ant-oat01-...`
tokens). OpenClaw and similar tools used these tokens to call the Anthropic Messages API
with Claude Pro subscription credentials.

Anthropic explicitly restricted these tokens in late 2024/early 2025:
> "OAuth authentication is currently not supported" — Anthropic Messages API

GitHub issue #16365 on openclaw/openclaw is an active, well-reasoned petition to
Anthropic to officially extend subscription-based auth to personal AI agents. The
infrastructure exists; it's a policy decision. No public timeline.

### Note on OpenClaw
Previous version of this document incorrectly stated that `github.com/pjasicek/OpenClaw`
is a video game clone and not an AI tool. That is a different repository.

**OpenClaw (`github.com/openclaw/openclaw`) is a real, active personal AI assistant**
that runs locally and connects via WhatsApp, Telegram, Discord, and other messaging
platforms. It is directly relevant context for this UR. It successfully used Claude Code
OAuth tokens until Anthropic revoked third-party access, and is a working example of
the UX pattern this UR is targeting.

## Why not v.0

For v.0 (solo builder, no other users), API key in `.env` is sufficient and zero-risk.
Onboarding friction for one user is not worth the ToS and compatibility risk of the
Codex token approach.

## Near-term UX improvement (v.1-eligible)

Make API key onboarding as smooth as possible, and add a Codex shortcut:

**API key path (all users):**
- Masked key input in Settings; auto-detect format and show which provider it is
- "Test connection" button on Settings screen — fires a real API call, shows pass/fail
- Deep link to `console.anthropic.com` or `platform.openai.com` with instructions
- Store key in OS keychain via backend (not in `.env`) for better security UX

**Codex subscription path (v.1 optional, ChatGPT Plus users):**
- "Connect via Codex" option in Settings
- Checks if `~/.codex/auth.json` exists on the host machine
- If found: reads token, tests connection, presents as "Connected via ChatGPT Plus"
- If not found: shows instructions to run `codex login` in terminal first
- Validate this does not violate OpenAI ToS before enabling

## What to watch
- Anthropic #16365 feature request — if accepted, re-enable Claude Code token path
- OpenAI developer docs for any public `~/.codex/auth.json` token scope documentation
- AWS Bedrock and Azure OpenAI have OAuth through cloud IAM — enterprise tier option (v.2)

## Related
- User story 6 (share specs externally) — clipboard copy for v.0/v.1; no auth dependency
