# Agent Notification

English | [简体中文](README.zh-CN.md)

Agent Notification is a local session inbox for macOS: it aggregates Codex, Claude Code, and Zcode desktop sessions together with managed Pi and Kimi CLI sessions running in iTerm2, surfaces the ones that need attention in a single list, and locates the original session when you act on it.

> Note: the CLI, in-app UI, and all in-depth documentation are written in Chinese. This file covers the essentials in English.

## Interface preview

| Pending | In progress | All sessions | Daily report | Day detail |
|---|---|---|---|---|
| ![Pending list](docs/images/inbox-pending.png) | ![In-progress list](docs/images/inbox-active.png) | ![All sessions](docs/images/inbox-all.png) | ![Daily report](docs/images/daily-report.png) | ![Day detail](docs/images/daily-report-day.png) |

## Components

| Component | Description |
|---|---|
| `bin/session-manager` | Unified CLI: managed launch, binding queries, session focus, inbox maintenance |
| Agent Notification (`build/Agent Notification.app`; shown in the UI as 会话通知) | Native macOS app: pending list, system notifications, menu-bar count, one-click CLI launch |
| `build/zcode-focus` | Native helper for Zcode accessibility navigation (built from `native/ZcodeFocus.swift`) |

Key capabilities:

- Aggregates session state across seven sources (Claude, Codex, Zcode, Pi, Kimi, OpenCode, Antigravity; running, waiting for input, turn finished, failed, interrupted, exited), sorted by recent activity with lazy pagination.
- The "In Progress" segment lists sessions currently waiting on a model reply (running turns only; waiting-for-permission and idle sessions are excluded) and drops them automatically when the turn ends, polled every 3 seconds.
- Sessions spawned by other tools (multi-agent runs) are filtered by default: no notifications, excluded from the pending view and the daily report; a toolbar toggle exposes them for audit, and the report footnote discloses their token usage. Classification prefers declaration: spawning tools set `SESSION_MANAGER_ORIGIN=agent|user` (highest priority); undeclared spawns fall back to per-source heuristics; right-click any row to override manually or pin a per-directory rule.
- Pi/Kimi run through a managed launcher that registers a run_id/session_id binding; focusing re-verifies the run lock, session ID, and foreground process group, and stale bindings are rejected once the process exits.
- Zcode sessions are opened via the accessibility API by prefilled task search; the app stops at the results page and you pick the target.
- Opening a session from the app acknowledges it automatically (with a revision check so newly arrived events are never swallowed); failed opens keep the unread state. Pending items can be multi-selected (with a select-all toggle) and batch-marked read with the same per-item revision check.
- Only management metadata is stored (session identifiers, title summaries, project, status, timestamps, and location hints) — never conversation bodies, typed input, or credentials.

## Sources and how they are opened

| Source | State collection | Opened via |
|---|---|---|
| Claude Desktop | Local metadata + observer hooks | verified `claude://` links |
| Codex Desktop | Incremental rollout-file reads | `codex://` links |
| Zcode | Task index + run database | accessibility-driven task search |
| Pi / Kimi | Managed-launch extension events and lifecycle hooks | iTerm2 tab focus after binding verification |

## Requirements

- Apple Silicon Mac, macOS 14 or later.
- Python 3.11+ (validated on 3.12).
- Xcode Command Line Tools.
- iTerm2: the host terminal for managed Pi/Kimi sessions and focus jumps.
- System permissions: iTerm2 requests Automation access separately; ZCode requests single-app accessibility on macOS 27.3+ (older macOS uses the original Accessibility flow).

## Quick start

A prebuilt Agent-Notification.dmg is available on the [Releases](https://github.com/SnowsonZ/Agent-Notification/releases) page (double-click and drag into Applications). To build from source, from the repository root:

```sh
python3 -m venv scratch/iterm-probe-venv
scratch/iterm-probe-venv/bin/python -m pip install -r requirements.txt
mkdir -p build
xcrun swiftc native/ZcodeFocus.swift -o build/zcode-focus
python3 scripts/build_inbox_app.py
```

Notes:

- The virtualenv location `scratch/iterm-probe-venv` is fixed: `bin/session-manager` resolves its Python interpreter at that path, so do not relocate it.
- That is the developer bundle: the app runs the repository's scripts and venv in place. The Release dmg is built with `python3 scripts/build_inbox_app.py --standalone`, which copies the scripts, `bin/session-manager`, `zcode-focus` and the pure-Python deps (`requirements-standalone.txt`) into `Contents/Resources`, so it runs without a checkout; it needs a python3 3.11+ on the machine (Homebrew works; macOS's bundled 3.9 does not — the minimum was raised to 3.11 on 2026-09-21). Both bundles share one codebase and switch on whether `Resources/pylib` exists.
- `scratch/` and `build/` are not tracked by git; the steps above create them. The virtualenv is a runtime dependency of the developer-bundle app, not a disposable artifact: when cleaning `scratch/` (including `git clean`) keep `scratch/iterm-probe-venv`. If it gets deleted the inbox shows “The file ‘python’ doesn’t exist.” and the CLI reports “Missing runtime”; re-running the two venv commands above restores it (data lives in `~/.local/state/session-manager` and is unaffected).
- The build script refuses to overwrite a running app — quit "Agent Notification" before rebuilding.
- The bundle is locally ad-hoc signed and verified; this is not notarized distribution. Check authorization again after rebuilding; on macOS 27.3+, grant only the ZCode target.
- Two icon sources: `native/GenerateAppIcon.swift` renders the icns (all systems), and `native/AppIcon.icon` is the macOS 26+ Liquid Glass layered icon — the build script compiles it into `Assets.car` when Xcode 26's `actool` is available and silently falls back to the icns with Command Line Tools only. Releases are built by CI on macos-26, so they carry the layered icon.

Install the observer hooks and launch the app:

```sh
bin/session-manager inbox setup   # installs Claude/Kimi observer hooks (idempotent)
bin/session-manager app           # opens "Agent Notification"
bin/session-manager permissions   # shows scoped instructions on macOS 27.3+; opens Accessibility on older releases
```

On macOS 27.3+, clicking “Go to session” requests access to ZCode only. If macOS does not show a prompt, open System Settings → Privacy & Security → System & App Protection Override → Add → Recent Requests → Agent Notification → Choose Apps, and select ZCode only. For normal one-click navigation, choose Always for that target and keep activity indicators enabled. Do not grant whole-Mac control. On earlier macOS releases the existing Accessibility drag-to-authorize flow remains available. An ad-hoc rebuild may invalidate existing authorization; verify the installed app signature and target permission after replacement.

The app detects locally installed CLIs (claude, codex, pi, kimi, agy, opencode) at startup and shows them as flat icon buttons in the "New Session" row for one-click directory launch in a new iTerm2 tab; when the row runs out of width, a "+N" button on the right collapses the remaining agents into a menu. agy (Antigravity CLI, the official successor to Gemini CLI) and opencode are launch-only for now — their sessions do not appear in the inbox yet.

## CLI reference

| Command | Purpose |
|---|---|
| `bin/session-manager pi` \| `kimi` | Managed launch of a Pi/Kimi session with binding registration |
| `bin/session-manager list` | Show current session bindings |
| `bin/session-manager focus RUN_ID SESSION_ID` | Verify a binding and focus the original iTerm2 tab |
| `bin/session-manager zcode-focus TASK_ID` | Open a Zcode task; `--describe` only parses task metadata |
| `bin/session-manager inbox setup` | Install or update observer hooks (idempotent) |
| `bin/session-manager codex-history --id ID` or `--query KEYWORD` | Return JSON metadata from the local Codex thread index, including archived threads. Match an exact ID or search titles, paths and IDs without reading transcripts or updating the inbox. |
| `bin/session-manager inbox rows \| sync \| open \| ack \| ack-batch` | Inbox data queries and maintenance |
| `bin/session-manager app` | Open the "Agent Notification" app |

Run the test suite:

```sh
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```

## Known limitations

- Apple Silicon and macOS 14+ only; iTerm2 is the only supported host terminal for Pi/Kimi.
- "Turn finished" describes the turn state, not whether the task's goal succeeded.
- Zcode's "waiting for permission approval" state exists only in the desktop app's memory and is indistinguishable from "running" — both display as running. This is a data-source boundary.
- First import uses monitoring start time as its baseline; historical completions are not bulk-marked as pending.
- This is a cooperative session-management tool, not a security boundary against malicious local processes.

## Documentation

The complete documentation (specifications, design plans, dated research records, and reviews) is available in Chinese under [`docs/`](docs/). Start with [the unified inbox specification](docs/specs/unified-inbox.md); the latest cross-project health review is the [2026-09-21 project assessment](docs/review/2026-09-21-project-assessment.md). For the verifiable-delivery harness, start with [delivery-harness](https://github.com/SnowsonZ/delivery-harness/blob/main/README.zh-CN.md) (vision, sources, and how each design principle maps to a component). The underlying theory is the research report [Low-intervention, continuous, high-quality delivery with AI agents](docs/research/2026-09-23-agent-delivery-theory.md); the plan and decision log are in [docs/plans/verifiable-delivery.md](docs/plans/verifiable-delivery.md), the baseline in the [2026-09-25 harness baseline review](docs/review/2026-09-25-harness-baseline.md), and open items in the [backlog](docs/plans/backlog.md).

## License

[MIT](LICENSE)
