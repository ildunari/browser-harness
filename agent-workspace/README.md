# Browser Harness Agent Workspace

Reusable BrowserAgent helpers and domain notes live here. This README is the inventory for scripts/helpers under `agent-workspace/`.

## Update rule

When adding, changing, or removing reusable helpers/scripts here:

1. Update the helper/script.
2. Update this inventory or the relevant domain-skill README/reference.
3. Patch the owning Hermes skill when the workflow changes for future agents.
4. Run a cheap verification, usually:
   ```bash
   python3 -m py_compile /Users/Kosta/LocalDev/browser-harness/agent-workspace/agent_helpers.py
   ```
5. Never store secrets, cookies, tokens, passwords, or private page data in helpers or inventory notes.

## Helper inventory

### `agent_helpers.py`

- **Path:** `/Users/Kosta/LocalDev/browser-harness/agent-workspace/agent_helpers.py`
- **Purpose:** Shared Python helper module auto-used by BrowserAgent/browser-harness `-c` scripts for repeated browser and app workflows.
- **When to use:** Use before writing ad-hoc CDP/DOM code when the task touches one of the domains below or needs artifact naming.
- **Inputs/outputs:** Functions generally take task/domain parameters and return plain Python dict/list/string/boolean values suitable for printing or serializing.
- **Safety notes:** Do not persist secrets. BotFather token output is redacted by helper code. Telegram send helpers draft by default and require explicit confirmation for sending.
- **Cheapest verification:** `python3 -m py_compile /Users/Kosta/LocalDev/browser-harness/agent-workspace/agent_helpers.py`

Current helper groups:

- `artifact_name(...)` — create timestamped artifact paths under BrowserAgent artifacts.
- `web_task_*` — Webwright-style workspace helpers: create `artifacts/web-tasks/<task>/`, write `plan.md`, allocate `final_runs/run_N/`, initialize logs/screenshots, append evidence lines, and emit a compact manifest.
- `botfather_*` — Telegram BotFather CLI helpers: read messages, send commands, roundtrip, extract handles, redact tokens.
- `ai_chat_*` — operate AI chat sites with site-specific selectors and response extraction.
- `reddit_*` — read Reddit posts via browser/JSON fallbacks; be aware Reddit often blocks headless access.
- `amazon_*` — Amazon search and product detail extraction.
- `instagram_*` — Instagram auth check, profile extraction, and feed post scraping.
- `discord_*` — Discord auth check, server listing, and channel reading.
- `telegram_*` — Telegram Web open/state/search/open chat/read/draft/send/new-menu/command-center helpers.
- `docs_*` — navigate/search/extract code/list configured documentation sites.
- `google_maps_*` — Google Maps place-panel extraction for signed-in browser lookups, including explicit detection of visible Popular times/live busyness text and Google Maps limited-view withholding.
- `lpsg_*` — LPSG/XenForo auth, login, thread scrape, photo filtering, cookie retrieval, image download, and screenshot capture.

## Domain skills

- **Path:** `/Users/Kosta/LocalDev/browser-harness/agent-workspace/domain-skills/`
- **Purpose:** Hostname-matched browser playbooks surfaced by Browser Harness when `BH_DOMAIN_SKILLS=1`.
- **When to use:** Before operating a known site, check the matching domain folder for a concise playbook.
- **Update rule:** If a site workflow changes or a reusable site tactic is discovered, update the domain skill and any related Hermes skill/reference.
- **Verification:** Re-open the target page with Browser Harness and confirm `page_info()` reports the domain skill, or inspect the domain-skill markdown directly.
