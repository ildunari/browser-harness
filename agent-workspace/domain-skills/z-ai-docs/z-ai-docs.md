# Z.AI Docs — Developer Documentation

Field-tested patterns for docs.z.ai, the Z.AI developer documentation site. Z.AI is a Chinese AI provider offering GLM-series models (GLM-5.1, GLM-5, GLM-5-Turbo, etc.). The docs site is a static/documentation SPA.

No login required for the docs site. API calls require a Z.AI API key.

## Navigation

### Docs home / quick start

```python
new_tab("https://docs.z.ai")
wait_for_load()
wait(2)
```

### API reference introduction

```python
new_tab("https://docs.z.ai/api-reference/introduction")
wait_for_load()
wait(2)
```

### Full documentation index

```python
# Z.AI provides a machine-readable docs index at:
# https://docs.z.ai/llms.txt
new_tab("https://docs.z.ai/llms.txt")
wait_for_load()
```

## Documentation structure

```
docs.z.ai/guides
├── Quick Start
├── Language Models
│   ├── GLM-5.1       (flagship, agentic engineering)
│   ├── GLM-5
│   ├── GLM-5-Turbo
│   ├── GLM-4.7
│   ├── GLM-4.6
│   ├── GLM-4.5
│   └── GLM-4-32B-0414-128K
├── Vision Language Models
│   ├── GLM-5V-Turbo  (multimodal coding, visual programming)
│   ├── GLM-4.6V
│   ├── GLM-4.5V
│   └── GLM-OCR
├── Image Generation Models
│   ├── GLM-Image     (text-to-image)
│   └── CogView-4
├── Video Generation Models
│   ├── CogVideoX-3
│   ├── Vidu Q1
│   └── Vidu 2
├── Audio Models
│   └── GLM-ASR-2512
├── Capabilities
│   ├── Streaming
│   ├── Function Calling
│   ├── Context Caching
│   ├── Structured Output
│   ├── Deep Thinking / Thinking Mode
│   └── Tool Streaming Output
├── Tools
│   ├── Web Search
│   ├── Web Reader
│   ├── Layout Parsing (OCR)
│   └── Tokenizer
├── Agents
│   ├── Translation Agent
│   ├── Slide/Poster Agent
│   └── Video Effect Template Agent
└── Develop
    ├── HTTP API
    ├── Python SDK (official)
    ├── OpenAI Python SDK (compatible)
    ├── Java SDK
    └── LangChain Integration
```

## API endpoint patterns

### Base URL

```
General API:     https://api.z.ai/api/paas/v4
Coding API:      https://api.z.ai/api/coding/paas/v4  (GLM Coding Plan only)
```

### Authentication

```
Authorization: Bearer YOUR_API_KEY
Content-Type: application/json
Accept-Language: en-US,en   (optional, for English responses)
```

### Chat Completions

```
POST /chat/completions
```

```python
import json

resp = http_post(
    "https://api.z.ai/api/paas/v4/chat/completions",
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept-Language": "en-US,en",
    },
    body=json.dumps({
        "model": "glm-5.1",
        "messages": [
            {"role": "system", "content": "You are a helpful AI assistant."},
            {"role": "user", "content": "Hello, please introduce yourself."}
        ],
        "temperature": 1.0,
        "stream": False
    })
)
result = json.loads(resp)
# result["choices"][0]["message"]["content"]
```

Streaming: set `"stream": True`. Response uses SSE format with `data: {...}` lines ending in `data: [DONE]`.

Delta keys: `choices[0].delta.content` (incremental text), `choices[0].delta.reasoning_content` (thinking content), `choices[0].finish_reason`.

### Image Generation

```
POST /images/generations          — synchronous
POST /images/generations-async    — async (returns task ID)
GET  /images/status               — poll async result
```

### Video Generation

```
POST /video/generations-async     — async only (returns task ID)
GET  /video/status                — poll async result
```

### Audio Transcription

```
POST /audio/transcriptions        — speech-to-text
```

### Tools

```
POST /web/search                  — web search for LLMs
POST /web/reader                  — URL content extraction
POST /layout/parsing              — OCR / document layout
POST /tokenizer                   — token counting
```

### OpenAI-compatible usage

```python
from openai import OpenAI

client = OpenAI(
    api_key="your-z-ai-api-key",
    base_url="https://api.z.ai/api/paas/v4/"
)

response = client.chat.completions.create(
    model="glm-5.1",
    messages=[{"role": "user", "content": "Hello"}]
)
print(response.choices[0].message.content)
```

## Available models

| Model            | Type       | Max output | Notes                          |
|------------------|------------|------------|--------------------------------|
| glm-5.1          | Text       | 96K        | Flagship, agentic engineering  |
| glm-5            | Text       | 96K        |                                |
| glm-5-turbo      | Text       | 32K        | Faster, lighter                |
| glm-4.7          | Text       | 32K        |                                |
| glm-4.6          | Text       | 16K        |                                |
| glm-4.5          | Text       | 16K        |                                |
| glm-4-32b-0414-128k | Text   | 16K        |                                |
| glm-5v-turbo     | Vision     | —          | Multimodal coding              |
| glm-4.6v         | Vision     | —          |                                |
| glm-4.5v         | Vision     | —          |                                |
| glm-ocr          | Vision     | —          | OCR / layout parsing           |

## Docs page extraction

```python
# Most docs pages are rendered markdown. Extract with:
content = js("document.body.innerText")
```

### API reference page extraction

```python
new_tab("https://docs.z.ai/api-reference/llm/chat-completion")
wait_for_load()
wait(2)
# Page contains OpenAPI-style endpoint docs with curl/Python/JS examples
```

## Gotchas

- **Two API endpoints**: General (`/api/paas/v4`) and Coding (`/api/coding/paas/v4`). Coding is for supported coding tools only; use general for everything else.
- **Accept-Language header**: Include `Accept-Language: en-US,en` to get English responses. Without it, some responses may default to Chinese.
- **OpenAI SDK compatible**: The API follows OpenAI conventions. Drop in the `openai` Python/JS SDK with a custom `base_url`.
- **No dedicated embeddings endpoint**: Z.AI does not expose a standalone embeddings API as of 2026-05. Text vectorization is mentioned in SDK docs but not as a REST endpoint.
- **Thinking mode**: GLM-5.x supports `"thinking": {"type": "enabled"}` for chain-of-thought. Returns `reasoning_content` in streaming deltas.
- **Async image/video**: Image and video generation are asynchronous. Submit, get a task ID, poll for status.
- **Static docs site**: docs.z.ai is primarily a documentation site, not an interactive playground. There's no browser-based model testing UI — use the API directly.
- **Docs index**: Use `https://docs.z.ai/llms.txt` for a machine-readable list of all doc pages. Useful for discovering available endpoints and guides.
- **Chinese provider**: Some docs and model names may reference Chinese-language content. The English docs are at `docs.z.ai` (not a separate domain).
