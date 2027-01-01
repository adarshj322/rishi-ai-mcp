# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.7.0] - 2027-01-01

### Added
- Chart-image evidence ingestion: with a multimodal host, attach a Vedic chart image (full report page or crop) instead of birth details. The host extracts a Chart Evidence Packet; the new stateless `validate_chart_evidence` tool validates, normalizes, and reports capabilities. Complete birth inputs in the image use the existing deterministic cast pipeline; otherwise the reading stays within validated image-evidence capabilities with image-derived provenance (not engine-cast). No image bytes are sent to or stored by the MCP server.
- Cross-host installer and trust/safety patch prepared as 1.6.3 (no separate 1.6.3 release): `rishi-ai-mcp install --host codex|opencode|all`, sensitive-questions safe-completion reference, and `time_sensitivity` in full-detail chart output.

### Honest limitations
- Requires a multimodal host model that can read the image; validation is host-ordered (extract, then validate) because MCP tools cannot see chat attachments directly.
- Image-evidence readings are only as complete as the visible fields: missing degrees/dashas/vargas/strengths are unavailable, never inferred. No user chart images or PII are committed.

## [1.6.3] — prepared 2026-12-19, rolled into 1.7.0 (not separately released)

The changes below were prepared as 1.6.3 but never published under that version; they shipped as part of 1.7.0. Do not install `rishi-ai-mcp==1.6.3`.

### Added
- Cross-host installer: `rishi-ai-mcp install --host codex|opencode|all [--dry-run]` copies the bundled `rishi-reading` skill into the host skill directory and configures a version-pinned `uvx rishi-ai-mcp==1.6.3` local MCP entry with `codex mcp add` / `opencode mcp add`. Codex and OpenCode manual fallbacks remain documented.
- `skills/rishi-reading/references/sensitive-questions.md`: safe-completion protocol for death, longevity, health, fear-laden dosha/Sade Sati, and crisis questions — R4 hard bans, one plain-sentence limit, chart-grounded thematic answers, professional deferral, and India-first crisis routing; **no opt-in death/longevity prediction mode**.
- Birth-time sensitivity and ayanamsha gate in `chart-walk-order.md` and `dashas.md`, and `time_sensitivity` now included in `detail="full"` chart output (previously compact only).

### Changed
- README installer docs updated for current Codex CLI (two-command plugin path still limited to `marketplace` on v0.128.0) and OpenCode v2.6.4 nested MCP config; installer is the preferred Codex/OpenCode path.
- No workflow claim is made: existing per-domain walk orders in `chart-walk-order.md` remain the single workflow surface.

### Honest limitations
- Verification remains cut (v1.6.1 verdict unchanged); no eval changes. The installer requires the target host CLI on PATH and has not been live-run against released 1.6.3 yet; default package pin is 1.6.3.
- Crisis phone resources are date-sensitive; verify locally before relying on them.

## [1.6.2] - 2026-11-11

### Added
- `provenance` block in `cast_vedic_chart` and `cast_transit_chart`: server name, version, build commit, engine and engine version, swisseph version, ayanamsha.
- Build-time commit stamping (`tools/stamp_commit.py`) in the publish workflow.

### Fixed
- The plugin `.mcp.json` now pins `rishi-ai-mcp==<release>`, so a stale `uv tool` environment cannot silently serve an old server.
- Provenance instructions now source the build commit from the chart tool's `provenance` block and forbid substituting the host project's git HEAD.

### Honest limitations
- Local/dev builds report `commit: unknown`; release builds are stamped. No evaluation changes: the v1 equal-cost verdict and the verification cut are unchanged.

## [1.6.1] - 2026-11-10

### Changed
- Equal-cost bar verdict recorded on the GLM floor: the pre-committed bar (rule 1, n = 26) did not clear; the recorded intervals and locked gate live in `evals/README.md` §6. **Tripwire 1 (equal-cost failure) fired**; the pre-registered response — removal, not tuning — was applied. Per `evals/README.md` §4.2(c), the verification path is cut: `chart-verifier`, `doctrine-critic`, the hesitation gate, and the per-claim approval machinery do not ship.
- The two agent definitions move to `evals/agents/` as eval fixtures only; the plugin bundle no longer ships an `agents/` directory.
- README, `skills/rishi-reading/SKILL.md`, `skills/rishi-reading/contract.md`, `AGENTS.md`, and `system_prompt.md` updated: the deterministic ground check is the shipped check; sample-and-vote is the documented selection path.

### Removed
- Verification subagents from the plugin bundle — no verification binding ships in any host.

### Honest limitations
- The verdict is one 26-item measurement on one model floor; "not cleared" is the pre-committed decision, not a claim that verification can never help. v2 calibration remains unmeasured.

## [1.6.0] - 2026-11-08

### Added
- Ground-truth plugin: Claude Code (`.claude-plugin/` + marketplace) and Codex (`.codex-plugin/` + root `hooks.json` + `.agents/plugins/marketplace.json`) install paths; doctrine skills vendored into the wheel; ground-truth persona for Claude Code/Codex plugin consumers.
- `skills/rishi-reading/` — entry skill, 6-rule contract (falsifiability, uncertainty in words, discriminating agreement, forbidden behaviors, remedy restraint, accountability), references (chart walk, dashas, dignity, remedies, refusal triggers, audit checklist).
- Two verification agents: `agents/chart-verifier.md` (binary per-claim ephemeris/dignity verdicts) and `agents/doctrine-critic.md` (BPHS-conformity review) — ship with plugin bundle; read-only.
- One reminder hook (`hooks/` + Codex `hooks.json`): "No chart, no reading." — no executable side effects.
- `evals/`: 300-moment Tier-1 conformance corpus (1900–2030) + dual-invocation determinism gate; JyotishQA seed cases (12/8/6); pre-committed equal-cost bar doctrine in `evals/README.md` (written before any measurement).
- `tools/build_plugin.py` — emits/CI-checks all seven per-host manifests from one source; CI matrix gates ruff + determinism + footprint (<3k token idle budget).

### Changed
- Persona rewritten everywhere (`AGENTS.md`, `system_prompt.md`, `.github/copilot-instructions.md`, `.cursor/rules/`, `.kilo/agent/`) from yes-man to ground-truth posture.
- Package metadata keywords; Wheel ships `skills/` doctrine files.

### Removed
- 16 legacy per-domain skills in `.agents/skills/` (doctrine mined, then deleted).

### Honest limitations
- No Swiss Ephemeris `.se1` data — Moshier fallback (~1″); interpretive accuracy NOT claimed; product ships with verification-gate-off (sample-and-vote + tool-check) until the pre-committed equal-cost bar clears in `evals/README.md`; no predictions; no published JyotishQA benchmark claims.
- MCP Registry submission not done; OpenCode npm package not shipped (documented git-clone path only).

## [1.5.0] - 2026-11-07

### Added
- `ayanamsha` parameter on all 12 tools: `lahiri` (default), `lahiri_icrc`, `true_citra`, `raman`, `krishnamurti`, `krishnamurti_vp291`, `yukteshwar`, `fagan_bradley`.
- Compact `cast_vedic_chart` output names the active variant.
- `system_prompt.md` routing rule: Lahiri unless the user names a system; state the variant; KP only with sub-lord analysis.

### Changed
- Requires `dashaflow>=1.5.0`.

## [1.4.0] - 2026-11-06

### Added
- `get_transit_ingresses_tool`: exact sign-change dates and UTC instants over a range (15-year cap), including retrograde re-entries, with houses from Lagna and Moon.
- `get_sade_sati_timeline_tool`: Sade Sati rising/peak/setting spans with off-gap merge, clipped-range flags, and every Saturn crossing.
- `get_gochara_tool`: transit quality from the natal Moon, weighted by natal SAV; Rahu/Ketu notes carry the "Raman convention (nodes)" label.
- Timing guidance in `system_prompt.md` and tool docs in `README.md`.

### Changed
- Requires `dashaflow>=1.4.0`.

## [1.3.0] - 2026-11-01

### Added
- `get_time_sensitivity_tool`: birth-time sensitivity verdict (robust/borderline/fragile) with notes; also injected into every compact chart.
- `HH:MM:SS` birth times accepted (seconds optional, backward-compatible).
- `is_vargottama` / `is_yogakaraka` flags on planets (full, strength table, compact).

### Changed
- Requires `dashaflow>=1.3.0` (unreleased; Slice 2 engine APIs).

## [1.2.0] - 2026-11-01

### Added
- Compact chart payloads: `cast_vedic_chart` defaults to a <4KB summary (`detail="full"` restores the complete chart).
- Three drill-down tools: `get_dasha_periods_tool`, `get_strength_table_tool`, `get_yoga_list_tool`.
- Optional `gender` parameter on `cast_vedic_chart` for interpretation framing (no calculation changes).

### Changed
- Deep-reading skills, workflows, and instruction files now request `detail="full"` so they read keys the compact default omits (panchang, vargas, Shadbala, Jaimini, Arudha).
- Errors now raise MCP `ToolError` instead of returning `{"error"}` data payloads.
- Tool descriptions rewritten with true output keys, full dignity enum, and drill-down pointers; README and `system_prompt.md` synced.
- Requires `dashaflow>=1.2.0`.

## [1.1.0] - 2026-04-08

### Changed
- Updated all MCP tools to return Python dictionaries directly instead of JSON strings.
- Simplified `cast_transit_chart` signature to accept raw birth details instead of requiring a serialized natal chart JSON.
- Updated agent skills, workflows, and tools documentation to reflect new parameter structures and clarify birth parameter usage.
- Removed redundant `json.loads` calls in the test suite to accommodate dictionary-based tool outputs.

## [1.0.0] - 2026-04-07

### Added
- Initial release of the RishiAI MCP Server.
- Five core MCP tools exposed via FastMCP:
  - `cast_vedic_chart`
  - `cast_transit_chart`
  - `calculate_compatibility_tool`
  - `check_muhurtha_tool`
  - `analyze_career_chart`
- Dynamic version extraction from `rishi_ai_mcp.py` via `hatchling`.
- Automated testing and PyPI publishing via GitHub Actions.
- IDE configurations for VS Code Copilot, Cursor, and Antigravity.
- Persona and skills instructions for agents.

[1.1.0]: https://github.com/adarshj322/rishi-ai-mcp/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/adarshj322/rishi-ai-mcp/releases/tag/v1.0.0
