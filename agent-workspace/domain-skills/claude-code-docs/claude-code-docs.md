# Claude Code Docs

Field-tested patterns for code.claude.com, the Claude Code CLI documentation site. Covers installation, configuration, CLI commands, memory/CLAUDE.md, MCP, skills, hooks, permissions, and the Agent SDK. Built on Mintlify (VitePress-style docs SPA with sidebar navigation and search).

No login required for the docs site. CLI/Desktop usage requires a Claude subscription or Anthropic Console account.

## Documentation index

```
https://code.claude.com/docs/llms.txt
```

Machine-readable list of all doc pages. Fetch this first to discover available pages before navigating.

## URL patterns

```
code.claude.com/docs/en/overview                                    → landing / overview
code.claude.com/docs/en/quickstart                                  → quickstart guide
code.claude.com/docs/en/setup                                       → advanced setup / install
code.claude.com/docs/en/cli-reference                               → CLI reference
code.claude.com/docs/en/settings                                    → configuration
code.claude.com/docs/en/memory                                      → CLAUDE.md / memory files
code.claude.com/docs/en/skills                                      → skills system
code.claude.com/docs/en/hooks                                       → hooks system
code.claude.com/docs/en/sub-agents                                  → sub-agents / multi-agent
code.claude.com/docs/en/admin-setup                                 → org admin deployment
code.claude.com/docs/en/permissions                                 → permission system
code.claude.com/docs/en/whats-new                                   → changelog
code.claude.com/docs/en/agent-sdk/overview                          → Agent SDK overview
code.claude.com/docs/en/agent-sdk/quickstart                        → Agent SDK quickstart
code.claude.com/docs/en/agent-sdk/python                            → Python SDK reference
code.claude.com/docs/en/agent-sdk/typescript                        → TypeScript SDK reference
code.claude.com/docs/en/agent-sdk/mcp                               → MCP in the SDK
code.claude.com/docs/en/agent-sdk/hooks                             → SDK hooks
code.claude.com/docs/en/agent-sdk/skills                            → SDK skills
code.claude.com/docs/en/agent-sdk/subagents                         → SDK subagents
code.claude.com/docs/en/agent-sdk/custom-tools                      → custom tools / MCP server
code.claude.com/docs/en/agent-sdk/permissions                       → SDK permissions
code.claude.com/docs/en/agent-sdk/hosting                           → hosting / deployment
code.claude.com/docs/en/agent-sdk/structured-outputs                → structured output
code.claude.com/docs/en/agent-sdk/streaming-output                  → streaming
code.claude.com/docs/en/agent-sdk/sessions                          → session management
code.claude.com/docs/en/agent-sdk/cost-tracking                     → cost / token tracking
code.claude.com/docs/en/agent-sdk/observability                     → OpenTelemetry
code.claude.com/docs/en/third-party-integrations                    → third-party providers
code.claude.com/docs/en/common-workflows                            → common workflow examples
code.claude.com/docs/en/troubleshoot-install                        → install troubleshooting
```

All paths use `/en/` locale prefix. The docs also support other locales.

## Navigation

### Docs home

```python
new_tab("https://code.claude.com/docs/en/overview")
wait_for_load()
wait(2)
```

### Using the docs index

```python
new_tab("https://code.claude.com/docs/llms.txt")
wait_for_load()
# Returns a plaintext list of all doc pages with titles and URLs
index_text = js("document.body.innerText")
```

### Search

The docs site has a built-in search (Ctrl+K / Cmd+K) powered by Mintlify. For programmatic discovery, prefer the `llms.txt` index.

```python
# Navigate to search by clicking the search bar
js("""document.querySelector('button[aria-label="Search"], .search-button, [data-testid="search"]').click()""")
wait(1)
type_text("hooks configuration")
```

## Page structure

The docs use Mintlify with a left sidebar for navigation, a main content area, and a right-side table of contents ("On this page").

### Content extraction

```python
# Main content area — clean markdown-rendered docs
content = js("document.querySelector('article, main, [role=\"main\"]').innerText")

# Table of contents (right sidebar)
toc = js("Array.from(document.querySelectorAll('nav.toc a, [class*=\"toc\"] a')).map(a => a.innerText + ' | ' + a.href).join('\\n')")

# Sidebar navigation links
sidebar = js("Array.from(document.querySelectorAll('nav.sidebar a, [class*=\"sidebar\"] a')).map(a => a.innerText.trim() + ' | ' + a.href).join('\\n')")
```

### Code block extraction

Code blocks in Mintlify docs are rendered in standard `<pre><code>` elements with language class tags.

```python
# Extract all code blocks with their language
code_blocks = js("""
  Array.from(document.querySelectorAll('pre code')).map(el => ({
    language: (el.className.match(/language-(\\w+)/) || [,''])[1],
    code: el.innerText
  }))
""")
```

## Key doc sections

### CLI reference

```python
new_tab("https://code.claude.com/docs/en/cli-reference")
wait_for_load()
wait(2)
# Contains all CLI commands, flags, and usage patterns
```

### Memory / CLAUDE.md

```python
new_tab("https://code.claude.com/docs/en/memory")
wait_for_load()
wait(2)
# Covers CLAUDE.md hierarchy, memory files, instruction precedence
```

### Skills

```python
new_tab("https://code.claude.com/docs/en/skills")
wait_for_load()
wait(2)
# Skill format, placement, invocation patterns
```

### Hooks

```python
new_tab("https://code.claude.com/docs/en/hooks")
wait_for_load()
wait(2)
# Hook lifecycle, event types, configuration
```

### MCP configuration

```python
new_tab("https://code.claude.com/docs/en/agent-sdk/mcp")
wait_for_load()
wait(2)
# MCP server config, transport types, tool search
```

## Gotchas

- **Locale prefix**: All URLs include `/en/` (or another locale). Omitting it may redirect or 404.
- **Mintlify SPA**: Pages are client-rendered. Wait 1-2s after navigation for full hydration, especially the sidebar and code blocks.
- **Search is modal**: The search overlay (Ctrl+K) intercepts keyboard events. Close it with Escape before interacting with the page.
- **`llms.txt` is the best index**: Prefer fetching `llms.txt` over scraping the sidebar for a complete page list.
- **Code blocks may have copy buttons**: The rendered HTML includes a copy button inside `<pre>` elements; strip it when extracting code by targeting `pre code` rather than `pre`.
- **Agent SDK docs are nested**: SDK reference pages live under `/agent-sdk/`. The SDK has separate Python and TypeScript reference pages.
- **Third-party providers**: The third-party integrations page documents using Claude Code with non-Anthropic API providers (OpenRouter, OpenAI, etc.).
- **Page anchor links**: "On this page" TOC links use `#heading-slug` anchors. These work reliably for direct navigation.
- **No public API**: The docs site itself has no API — use browser extraction or `llms.txt` for programmatic access.
