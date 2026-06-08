# Claude Platform / Anthropic Docs

Field-tested patterns for docs.anthropic.com and platform.claude.com, the Anthropic developer documentation and API platform. Covers: Messages API, tool use, vision, streaming, prompt engineering, extended thinking, structured outputs, prompt caching, agent patterns, Managed Agents, and SDK docs. Also covers console.anthropic.com for API key management and usage monitoring.

No login required for docs. API keys and console access require an Anthropic Console account.

## URL patterns

### Documentation (docs.anthropic.com → redirects to platform.claude.com)

```
platform.claude.com/docs/en/get-started                         → quickstart
platform.claude.com/docs/en/about-claude/models/overview        → model overview
platform.claude.com/docs/en/about-claude/pricing                → pricing
platform.claude.com/docs/en/api/overview                        → API overview
platform.claude.com/docs/en/api/messages/create                 → Messages API (create)
platform.claude.com/docs/en/api/messages/streaming              → streaming
platform.claude.com/docs/en/api/client-sdks                     → SDK list
platform.claude.com/docs/en/api/rate-limits                     → rate limits
platform.claude.com/docs/en/api/beta/sessions                   → Sessions API (Managed Agents)
platform.claude.com/docs/en/build-with-claude/extended-thinking → extended thinking
platform.claude.com/docs/en/build-with-claude/vision            → vision
platform.claude.com/docs/en/build-with-claude/streaming         → streaming guide
platform.claude.com/docs/en/build-with-claude/structured-outputs → structured outputs
platform.claude.com/docs/en/build-with-claude/prompt-caching    → prompt caching
platform.claude.com/docs/en/build-with-claude/batch-processing  → batch API
platform.claude.com/docs/en/agents-and-tools/tool-use/overview  → tool use
platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool → web search tool
platform.claude.com/docs/en/agents-and-tools/tool-use/code-execution-tool → code execution
platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview → prompt engineering
platform.claude.com/docs/en/build-with-claude/workspaces        → workspaces & admin
platform.claude.com/docs/en/build-with-claude/usage-cost-api    → usage monitoring
platform.claude.com/docs/en/managed-agents/quickstart           → Managed Agents quickstart
platform.claude.com/docs/en/managed-agents/agent-setup          → agent definition
platform.claude.com/docs/en/build-with-claude/claude-in-amazon-bedrock → Bedrock
platform.claude.com/docs/en/build-with-claude/claude-on-vertex-ai    → Vertex AI
platform.claude.com/docs/en/release-notes/overview              → release notes
```

### Console (requires login)

```
console.anthropic.com/                   → dashboard
console.anthropic.com/settings/keys      → API key management
console.anthropic.com/settings/usage     → usage / billing
console.anthropic.com/settings/members   → team members
```

### Workbench (interactive playground)

```
platform.claude.com/workbench            → API workbench / playground
```

### Cookbooks

```
platform.claude.com/cookbooks            → code samples and patterns
```

## Navigation

### Docs landing

```python
new_tab("https://platform.claude.com/docs/en/get-started")
wait_for_load()
wait(2)
```

### API reference

```python
new_tab("https://platform.claude.com/docs/en/api/messages/create")
wait_for_load()
wait(2)
```

### Model overview

```python
new_tab("https://platform.claude.com/docs/en/about-claude/models/overview")
wait_for_load()
wait(2)
```

## Documentation structure

The site uses Mintlify with a left sidebar, main content, and right-side TOC. The sidebar is organized into sections: Get Started, API Reference, Build with Claude, Agents and Tools, Managed Agents, About Claude, Administration, Release Notes.

```
platform.claude.com/docs/en/
├── Get Started
│   ├── Quickstart
│   ├── API key
│   └── Choose a model
├── API Reference
│   ├── Overview
│   ├── Messages (create, batch, streaming)
│   ├── Client SDKs (Python, TypeScript, etc.)
│   ├── Rate Limits
│   └── Beta (Sessions, etc.)
├── Build with Claude
│   ├── Extended Thinking
│   ├── Vision
│   ├── Streaming
│   ├── Structured Outputs
│   ├── Prompt Caching
│   ├── Batch Processing
│   ├── Prompt Engineering
│   ├── Usage Cost API
│   └── Cloud Provider Integrations
├── Agents and Tools
│   ├── Tool Use (overview, web search, code execution)
│   └── MCP
├── Managed Agents
│   ├── Quickstart
│   ├── Agent Setup
│   └── Sessions API
└── About Claude
    ├── Models (overview, migration guide)
    └── Pricing
```

## Content extraction

### General page content

```python
content = js("document.querySelector('article, main, [role=\"main\"]').innerText")
```

### API reference extraction

API reference pages contain request/response schemas, parameter tables, and code examples in multiple languages.

```python
# Extract all code examples from an API reference page
code_blocks = js("""
  Array.from(document.querySelectorAll('pre code')).map(el => ({
    language: (el.className.match(/language-(\\w+)/) || [,''])[1],
    code: el.innerText
  }))
""")

# Extract parameter tables
params = js("""
  Array.from(document.querySelectorAll('table')).map(t => {
    return Array.from(t.querySelectorAll('tr')).map(tr =>
      Array.from(tr.querySelectorAll('th, td')).map(td => td.innerText.trim())
    );
  })
""")
```

### Model comparison

```python
new_tab("https://platform.claude.com/docs/en/about-claude/models/overview")
wait_for_load()
wait(2)
models_text = js("document.body.innerText")
# Contains model names, context windows, max output, pricing tiers
```

## API quick reference

### Messages API

```python
import json

resp = http_post(
    "https://api.anthropic.com/v1/messages",
    headers={
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    },
    body=json.dumps({
        "model": "claude-sonnet-4-6",
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": "Hello"}]
    })
)
```

### Streaming

```python
resp = http_post(
    "https://api.anthropic.com/v1/messages",
    headers={
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    },
    body=json.dumps({
        "model": "claude-sonnet-4-6",
        "max_tokens": 1024,
        "stream": True,
        "messages": [{"role": "user", "content": "Hello"}]
    })
)
```

### Authentication

```
Header: x-api-key: YOUR_API_KEY
Header: anthropic-version: 2023-06-01
```

For Bedrock/Vertex, use the respective cloud provider auth instead of `x-api-key`.

## Available models

```
claude-opus-4-7    — Most capable, deep reasoning
claude-sonnet-4-6  — Best balance of intelligence and speed
claude-haiku-4-5   — Fastest, latency-sensitive
```

## Console access

```python
# Requires authenticated Chrome session
new_tab("https://console.anthropic.com/settings/keys")
wait_for_load()
wait(3)  # SPA hydration

# Extract API key list (names only — never extract secret values)
keys = js("""
  Array.from(document.querySelectorAll('[class*="key"], [class*="api-key"], tr')).map(el => ({
    text: el.innerText.trim().slice(0, 200)
  }))
""")
```

## Gotchas

- **Dual domain**: docs.anthropic.com redirects to platform.claude.com/docs. Use the platform.claude.com URLs directly.
- **Locale prefix**: All doc URLs include `/en/`. Omitting it may still work via redirect.
- **Mintlify SPA**: Client-rendered. Wait 1-2s after navigation for full content hydration.
- **API versioning**: The `anthropic-version` header is required. Current stable: `2023-06-01`.
- **Beta features**: Some APIs (Managed Agents, Sessions) are under `/api/beta/`. Check the API reference for beta labels.
- **Console requires login**: console.anthropic.com needs an active Anthropic Console session. Use browser cookies or login flow.
- **Workbench**: The workbench at platform.claude.com/workbench is an interactive playground for testing prompts and API calls — useful for quick experiments.
- **Cookbooks**: platform.claude.com/cookbooks has code samples. These are useful to scrape for implementation patterns.
- **No `llms.txt`**: Unlike some Mintlify sites, there is no confirmed `llms.txt` index at the docs root. Use the sidebar navigation for page discovery.
- **Code example tabs**: API reference pages show code examples in multiple languages (Python, TypeScript, cURL). Use tab selectors to switch languages before extracting.
