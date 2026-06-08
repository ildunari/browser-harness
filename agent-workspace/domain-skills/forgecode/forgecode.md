# ForgeCode Docs

Field-tested patterns for forgecode.dev, the ForgeCode documentation site. ForgeCode is a CLI-based coding harness (similar to Claude Code) with multi-provider support, a ZSH integration, multi-agent architecture (forge/muse/sage), skills system, and ForgeCode Services for codebase understanding. Kosta uses ForgeCode regularly.

The docs site is built on Docusaurus. No login required for docs.

## URL patterns

```
forgecode.dev/                                   → marketing landing
forgecode.dev/docs/                              → installation & setup (quickstart)
forgecode.dev/docs/forge-services                → ForgeCode Services (context engine, guardrails)
forgecode.dev/docs/model-selection-guide         → model selection
forgecode.dev/docs/operating-agents              → agents (forge, muse, sage)
forgecode.dev/docs/zsh-support                   → ZSH integration details
forgecode.dev/docs/forge-term                    → $FORGE_TERM context capture
forgecode.dev/docs/skills/                       → SKILL.md format
forgecode.dev/docs/custom-rules-guide/           → custom rules
forgecode.dev/docs/plan-and-act-guide/           → plan and act workflow
forgecode.dev/docs/ignoring-files/               → file ignore patterns
forgecode.dev/docs/tools-reference               → tools reference
forgecode.dev/blog/                              → blog posts
forgecode.dev/blog/gpt-5-4-agent-improvements    → benchmark / agent improvements
forgecode.dev/privacy/                           → privacy policy
```

## Navigation

### Docs home / installation

```python
new_tab("https://forgecode.dev/docs/")
wait_for_load()
wait(2)
```

### ForgeCode Services

```python
new_tab("https://forgecode.dev/docs/forge-services")
wait_for_load()
wait(2)
```

### Agent architecture

```python
new_tab("https://forgecode.dev/docs/operating-agents")
wait_for_load()
wait(2)
```

### Skills

```python
new_tab("https://forgecode.dev/docs/skills/")
wait_for_load()
wait(2)
```

### ZSH support

```python
new_tab("https://forgecode.dev/docs/zsh-support")
wait_for_load()
wait(2)
```

## Documentation structure

```
forgecode.dev/docs/
├── Installation & Setup (/docs/ — the root page IS the quickstart)
├── ForgeCode Services (/forge-services)
├── Model Selection Guide (/model-selection-guide)
├── Operating Agents (/operating-agents)
├── ZSH Support (/zsh-support)
├── $FORGE_TERM (/forge-term)
├── Skills (/skills/)
├── Custom Rules Guide (/custom-rules-guide/)
├── Plan and Act Guide (/plan-and-act-guide/)
├── Ignoring Files (/ignoring-files/)
└── Tools Reference (/tools-reference)
```

## Content extraction

### General page content

```python
content = js("document.querySelector('article, main, [role=\"main\"]').innerText")
```

### Docusaurus TOC (right sidebar)

```python
toc = js("""
  Array.from(document.querySelectorAll('.toc a, [class*="toc"] a, nav.toc a')).map(a =>
    a.innerText.trim() + ' | ' + a.href
  ).join('\\n')
""")
```

### Code blocks

```python
code_blocks = js("""
  Array.from(document.querySelectorAll('pre code')).map(el => ({
    language: (el.className.match(/language-(\\w+)/) || [,''])[1],
    code: el.innerText
  }))
""")
```

## Key concepts

### Agent architecture

| Agent | Access | Purpose | Best For |
|-------|--------|---------|----------|
| `muse` | read + write | Planning & analysis | Reviewing impact, planning changes |
| `forge` | read + write | Implementation | Making changes, fixing bugs |
| `sage` | read only | Research & investigation | Understanding codebases, tracing bugs |

Typical workflow: `muse` to plan, then `forge` to implement. Both agents use `sage` internally for research.

### CLI commands

```bash
:login              → configure AI provider
:model              → switch models
:agent              → switch agents
:forge              → switch to forge agent
:muse               → switch to muse agent
:tools              → list active tools
:sync               → index project for ForgeCode Services
:sync-status        → check indexing progress
:skill              → list available skills
:new                → start new conversation
:conversation       → switch conversation
:provider-login     → add new provider
:logout             → sign out of provider
```

### Skills (SKILL.md)

Skills are plain markdown files placed in three locations (precedence high to low):

1. `.forge/skills/<name>/SKILL.md` — project skills
2. `~/.agents/skills/<name>/SKILL.md` — shared agent skills
3. `~/forge/skills/<name>/SKILL.md` — global skills

Compatible with Claude Code skills format. Import with:
```bash
cp -r .claude/skills .forge/skills
```

### ForgeCode Services

- **Context engine**: Semantic code search, relevant file/function retrieval
- **Tool-call guardrails**: Auto-corrects invalid tool arguments
- **Skill engine**: Matches tasks to appropriate skills

Enable: `:login` → select ForgeServices → browser auth (Google/GitHub, no API key needed)

Then: `:sync` to index project, `:sync-status` to check progress.

### FORGE_TERM

Automatic context capture from ZSH. Tracks recent commands and passes them to ForgeCode on each `:` invocation.

```bash
# Verify it's active
echo $FORGE_TERM

# Disable for session
export FORGE_TERM=false

# Adjust buffer size (default: 5)
export FORGE_TERM_MAX_COMMANDS=20
```

## Gotchas

- **Cookie consent banner**: forgecode.dev shows a cookie consent dialog on first visit. Accept/dismiss it before extracting content, or it blocks the page.
- **Docusaurus SPA**: Client-rendered. Wait 1-2s after navigation.
- **No `llms.txt`**: Unlike Mintlify docs, there is no `llms.txt` index. Use the docs sidebar or known URLs.
- **Docs root IS the quickstart**: `forgecode.dev/docs/` is both the docs index and the installation guide — there's no separate landing page.
- **Docusaurus skip-to-content**: The `#__docusaurus_skipToContent_fallback` anchor is present. Target `article` or `main` for content extraction rather than `body`.
- **Videos on pages**: Some doc pages embed videos (`.mp4` or YouTube). These don't appear in text extraction; use vision/screenshot if video content matters.
- **Blog has useful technical content**: The blog posts (e.g., agent improvements, TermBench results) contain implementation details not in the docs.
- **Docs sidebar is small**: ForgeCode has relatively few doc pages compared to Claude Code or OpenAI. Most information is concentrated on a handful of pages.
- **Model names in docs may lag**: The docs reference specific model names (Sonnet, Opus, GPT, etc.) that may not reflect the latest available models.
- **Nerd Font prerequisite**: ForgeCode requires a Nerd Font for proper display. This is documented but easy to miss.
