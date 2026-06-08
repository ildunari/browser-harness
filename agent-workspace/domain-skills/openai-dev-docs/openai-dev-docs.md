# OpenAI Developer Docs

Field-tested patterns for platform.openai.com/docs and developers.openai.com, the OpenAI developer documentation and API platform. Covers: API reference (chat completions, images, audio, embeddings, responses), Agents SDK, Assistants, fine-tuning, model optimization, realtime/audio, evaluation, tools (web search, MCP, code interpreter, file search), and the Responses API.

No login required for docs. API keys and dashboard access require an OpenAI account.

## URL patterns

### Documentation (developers.openai.com)

```
developers.openai.com/api/docs                           → overview / landing
developers.openai.com/api/docs/quickstart                → quickstart
developers.openai.com/api/docs/models                    → model comparison
developers.openai.com/api/docs/pricing                   → pricing
developers.openai.com/api/docs/libraries                 → SDKs and CLI
developers.openai.com/api/docs/libraries/openai-cli      → OpenAI CLI
```

### Core concepts

```
developers.openai.com/api/docs/guides/text               → text generation
developers.openai.com/api/docs/guides/code-generation    → code generation
developers.openai.com/api/docs/guides/images-vision      → images and vision
developers.openai.com/api/docs/guides/audio              → audio and speech
developers.openai.com/api/docs/guides/structured-outputs → structured output
developers.openai.com/api/docs/guides/function-calling   → function calling
developers.openai.com/api/docs/guides/tools              → using tools
developers.openai.com/api/docs/guides/streaming-responses → streaming
developers.openai.com/api/docs/guides/migrate-to-responses → Responses API
```

### Agents SDK

```
developers.openai.com/api/docs/guides/agents                        → overview
developers.openai.com/api/docs/guides/agents/quickstart             → quickstart
developers.openai.com/api/docs/guides/agents/define-agents          → agent definitions
developers.openai.com/api/docs/guides/agents/models                 → models and providers
developers.openai.com/api/docs/guides/agents/running-agents         → running agents
developers.openai.com/api/docs/guides/agents/sandboxes              → sandbox agents
developers.openai.com/api/docs/guides/agents/orchestration          → orchestration
developers.openai.com/api/docs/guides/agents/guardrails-approvals   → guardrails
developers.openai.com/api/docs/guides/agents/results                → results and state
developers.openai.com/api/docs/guides/agents/integrations-observability → integrations
developers.openai.com/api/docs/guides/voice-agents                  → voice agents
```

### Tools

```
developers.openai.com/api/docs/guides/tools-web-search       → web search
developers.openai.com/api/docs/guides/tools-connectors-mcp   → MCP and connectors
developers.openai.com/api/docs/guides/tools-skills           → skills
developers.openai.com/api/docs/guides/tools-shell            → shell
developers.openai.com/api/docs/guides/tools-computer-use     → computer use
developers.openai.com/api/docs/guides/tools-file-search      → file search
developers.openai.com/api/docs/guides/tools-code-interpreter → code interpreter
developers.openai.com/api/docs/guides/tools-image-generation → image generation
developers.openai.com/api/docs/guides/tools-tool-search      → tool search
```

### Run and scale

```
developers.openai.com/api/docs/guides/conversation-state     → conversation state
developers.openai.com/api/docs/guides/background             → background mode
developers.openai.com/api/docs/guides/websocket-mode         → WebSocket mode
developers.openai.com/api/docs/guides/webhooks               → webhooks
developers.openai.com/api/docs/guides/prompt-caching         → prompt caching
developers.openai.com/api/docs/guides/compaction             → compaction
developers.openai.com/api/docs/guides/token-counting         → token counting
developers.openai.com/api/docs/guides/reasoning              → reasoning models
```

### Realtime and audio

```
developers.openai.com/api/docs/guides/realtime               → realtime overview
developers.openai.com/api/docs/guides/realtime-webrtc        → WebRTC
developers.openai.com/api/docs/guides/realtime-websocket     → WebSocket
developers.openai.com/api/docs/guides/realtime-sip           → SIP
developers.openai.com/api/docs/guides/speech-to-text         → speech to text
developers.openai.com/api/docs/guides/text-to-speech         → text to speech
```

### Model optimization

```
developers.openai.com/api/docs/guides/supervised-fine-tuning            → supervised fine-tuning
developers.openai.com/api/docs/guides/vision-fine-tuning                → vision fine-tuning
developers.openai.com/api/docs/guides/direct-preference-optimization    → DPO
developers.openai.com/api/docs/guides/reinforcement-fine-tuning         → RFT
```

### Evaluation

```
developers.openai.com/api/docs/guides/evaluation-getting-started → eval quickstart
developers.openai.com/api/docs/guides/evals                      → working with evals
developers.openai.com/api/docs/guides/prompt-optimizer            → prompt optimizer
```

### Platform dashboard (requires login)

```
platform.openai.com/                                       → dashboard
platform.openai.com/api-keys                               → API key management
platform.openai.com/usage                                  → usage / billing
platform.openai.com/playground                             → playground
```

## Navigation

### Docs overview

```python
new_tab("https://developers.openai.com/api/docs")
wait_for_load()
wait(3)  # Heavy SPA
```

### Model comparison

```python
new_tab("https://developers.openai.com/api/docs/models")
wait_for_load()
wait(2)
models_text = js("document.body.innerText")
```

### Agents SDK

```python
new_tab("https://developers.openai.com/api/docs/guides/agents")
wait_for_load()
wait(2)
```

### API reference (Responses API)

```python
new_tab("https://developers.openai.com/api/docs/guides/migrate-to-responses")
wait_for_load()
wait(2)
```

## Documentation structure

The docs use a modern documentation SPA (likely built on Mintlify/ReadMe) with a left sidebar organized into sections.

```
developers.openai.com/api/docs/
├── Get Started (overview, quickstart, models, pricing, SDKs)
├── Core Concepts (text, code, images/vision, audio, structured output, function calling, tools)
├── Agents SDK (overview through voice agents)
├── Tools (web search, MCP/connectors, skills, shell, computer use, file search, code interpreter)
├── Run and Scale (conversation state, background, streaming, WebSocket, webhooks, caching, compaction)
├── Evaluation (getting started, evals, prompt optimizer, best practices)
├── Realtime and Audio (realtime overview, voice agents, WebRTC, WebSocket, SIP, transcription, TTS)
├── Model Optimization (fine-tuning, DPO, RFT)
├── Prompting (prompt engineering, citation formatting, reasoning best practices)
└── Legal / Compliance
```

## Content extraction

### General page content

```python
content = js("document.querySelector('article, main, [role=\"main\"]').innerText")
```

### Sidebar navigation

```python
sidebar = js("""
  Array.from(document.querySelectorAll('nav a, [class*="sidebar"] a, [class*="nav"] a')).map(a =>
    a.innerText.trim() + ' | ' + a.href
  ).filter(s => s.includes('/api/docs/')).join('\\n')
""")
```

### Code block extraction

```python
code_blocks = js("""
  Array.from(document.querySelectorAll('pre code')).map(el => ({
    language: (el.className.match(/language-(\\w+)/) || [,''])[1],
    code: el.innerText
  }))
""")
```

### Search

The docs have a built-in search bar (Ctrl+K or search input at top).

```python
js("""document.querySelector('input[placeholder*="Search"], [class*="search"] input').focus()""")
type_text("function calling")
wait(2)
```

## API quick reference

### Chat Completions

```python
import json

resp = http_post(
    "https://api.openai.com/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    },
    body=json.dumps({
        "model": "gpt-4.1",
        "messages": [{"role": "user", "content": "Hello"}],
        "max_tokens": 1024
    })
)
```

### Responses API (newer)

```python
resp = http_post(
    "https://api.openai.com/v1/responses",
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    },
    body=json.dumps({
        "model": "gpt-4.1",
        "input": "Hello"
    })
)
```

### Authentication

```
Header: Authorization: Bearer YOUR_API_KEY
```

## Gotchas

- **Dual domain**: The old docs at `platform.openai.com/docs` may redirect to `developers.openai.com/api/docs`. Use the `developers.openai.com` URLs directly.
- **Heavy SPA**: The docs site is a heavy SPA. Wait 2-3s after navigation for full hydration.
- **No `llms.txt`**: Unlike some Mintlify docs, there is no confirmed `llms.txt` index. Use the sidebar for page discovery.
- **Responses vs Chat Completions**: OpenAI has two API paradigms — the newer Responses API (`/v1/responses`) and the legacy Chat Completions API (`/v1/chat/completions`). The docs cover migration from one to the other.
- **Agents SDK is separate**: The OpenAI Agents SDK is documented inline (not a separate site). It covers Python agents with tool use, guardrails, and orchestration.
- **Playground at different URL**: The interactive playground is at `platform.openai.com/playground`, separate from the docs.
- **Model names change**: OpenAI frequently releases new models (GPT-5.5, etc.). Always check the models page for current naming.
- **Sidebar is deeply nested**: The docs sidebar has many nested levels. Collapse/expand timing matters for extraction.
- **Code examples show multiple languages**: API reference pages show Python, TypeScript, and curl examples with tab selectors.
- **MCP support documented**: OpenAI now supports MCP connectors. See `/guides/tools-connectors-mcp`.
