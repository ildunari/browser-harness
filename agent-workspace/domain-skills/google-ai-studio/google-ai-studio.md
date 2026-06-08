# Google AI Studio — Gemini API Platform

Field-tested patterns for Google AI Studio (aistudio.google.com) and the Gemini API docs (ai.google.dev). Requires a Google account. API keys are managed in AI Studio.

## Auth

Google AI Studio uses Google account authentication. Use an authenticated Chrome session.

```python
url = page_info()["url"]
is_authed = "aistudio.google.com" in url and "accounts.google.com" not in url
# If not authed, redirects to accounts.google.com sign-in
```

## URL patterns

### AI Studio (app / playground)

```
aistudio.google.com/                         → home / dashboard
aistudio.google.com/prompts/new_chat         → new chat prompt
aistudio.google.com/prompts/new_video        → video generation prompt
aistudio.google.com/prompts/{id}             → specific saved prompt
aistudio.google.com/live                     → realtime streaming
aistudio.google.com/api-keys                 → API key management
aistudio.google.com/apps                     → app gallery
aistudio.google.com/vibe-code                → vibe coding interface
```

### Gemini API docs

```
ai.google.dev/                              → landing page
ai.google.dev/gemini-api/docs               → docs home
ai.google.dev/gemini-api/docs/api-key       → API key setup guide
ai.google.dev/gemini-api/docs/models        → model comparison
ai.google.dev/gemini-api/docs/quickstart    → quickstart guide
ai.google.dev/gemini-api/docs/text-generation  → text generation docs
ai.google.dev/gemini-api/docs/system-instructions  → system instructions
ai.google.dev/gemini-api/docs/function-calling     → function calling
ai.google.dev/gemini-api/docs/embeddings           → embeddings
```

## Navigation

### Dashboard / home

```python
new_tab("https://aistudio.google.com/")
wait_for_load()
wait(3)  # SPA hydration
```

### API keys page

```python
new_tab("https://aistudio.google.com/api-keys")
wait_for_load()
wait(3)
```

### New chat prompt (playground)

```python
new_tab("https://aistudio.google.com/prompts/new_chat")
wait_for_load()
wait(3)
```

### Model docs

```python
new_tab("https://ai.google.dev/gemini-api/docs/models")
wait_for_load()
wait(2)
```

## API keys

### Listing keys

```python
new_tab("https://aistudio.google.com/api-keys")
wait_for_load()
wait(3)

keys = js("""
  Array.from(document.querySelectorAll('[data-key], .api-key-row, tr, [role="row"]')).map(el => ({
    text: el.innerText.trim().slice(0, 300)
  }))
""")
```

### Creating a key

Each API key is associated with a Google Cloud project. If no projects are imported:

1. Navigate to `aistudio.google.com/api-keys`
2. Click "Create API key"
3. Select a Google Cloud project (or create one)
4. The key is generated and displayed

```python
# Click create API key button
js("""
  var btns = document.querySelectorAll('button');
  for (var b of btns) {
    if (b.textContent.includes('Create API key') || b.textContent.includes('Create')) {
      b.click(); break;
    }
  }
""")
wait(2)
```

### Key security

- Unrestricted keys show a banner at `aistudio.google.com/api-keys`
- Click "Restrict to Gemini API" to limit key scope
- Keys follow Google Cloud IAM: need `apikeys.keys.create`, `serviceusage.services.enable`, `resourcemanager.projects.get`

### Environment variable usage

```python
# GEMINI_API_KEY or GOOGLE_API_KEY (latter takes precedence)
import os
api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
```

## Chat prompt (playground) interaction

### Model selector

```python
# Model selector is a dropdown/button at the top
model_selector = js("""
  var els = document.querySelectorAll('button, [role="button"]');
  for (var el of els) {
    var text = (el.innerText || '').trim();
    if (text.includes('Gemini') || text.includes('Flash') || text.includes('Pro')) {
      return {text: text, tag: el.tagName};
    }
  }
  return null;
""")
```

### Input area

```python
# The prompt input is typically a contenteditable div or textarea
js("""
  var input = document.querySelector(
    'textarea[aria-label*="prompt"], ' +
    'div[contenteditable="true"][aria-label], ' +
    '.prompt-input textarea, ' +
    '[data-testid="prompt-input"]'
  );
  if (input) { input.focus(); return 'found'; }
  return 'not found';
""")
wait(0.5)
type_text("Your prompt here")
```

### Run settings panel

```python
# The Run settings panel allows adjusting:
# - Model parameters (temperature, topP, topK, maxTokens)
# - Safety settings
# - Tools (structured output, function calling, code execution, grounding)
```

### Send / run

```python
# Run button to submit the prompt
js("""
  var btns = document.querySelectorAll('button');
  for (var b of btns) {
    if (b.textContent.includes('Run') || b.getAttribute('aria-label')?.includes('Run')) {
      b.click(); return 'clicked';
    }
  }
  return 'not found';
""")
```

### Get code

```python
# "Get code" button generates code in Python, JS, etc.
js("""
  var btns = document.querySelectorAll('button');
  for (var b of btns) {
    if (b.textContent.includes('Get code')) {
      b.click(); return 'clicked';
    }
  }
  return 'not found';
""")
```

## Gemini API docs scraping

### Model comparison page

```python
new_tab("https://ai.google.dev/gemini-api/docs/models")
wait_for_load()
wait(2)

# The models page has a comparison table
models_text = js("document.body.innerText")
```

### Docs search

The docs site (ai.google.dev) supports standard Google-style search. For programmatic access:

```python
new_tab("https://ai.google.dev/gemini-api/docs?q=embeddings")
wait_for_load()
wait(2)
```

## REST API quick reference

### Generate content

```python
import json

resp = http_post(
    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}",
    headers={"Content-Type": "application/json"},
    body=json.dumps({
        "contents": [{"parts": [{"text": "Hello, how are you?"}]}]
    })
)
result = json.loads(resp)
```

### Streaming

```python
resp = http_post(
    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:streamGenerateContent?alt=sse&key={api_key}",
    headers={"Content-Type": "application/json"},
    body=json.dumps({
        "contents": [{"parts": [{"text": "Write a poem"}]}],
        "generationConfig": {"temperature": 0.7}
    })
)
```

### Embeddings

```python
resp = http_post(
    f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key={api_key}",
    headers={"Content-Type": "application/json"},
    body=json.dumps({
        "model": "models/text-embedding-004",
        "content": {"parts": [{"text": "Hello world"}]}
    })
)
```

### List models

```python
resp = http_get(
    f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
)
models = json.loads(resp)
# models["models"] — list of available models with capabilities
```

## Gotchas

- **Google account required**: AI Studio requires a Google account. The docs site (ai.google.dev) is public, but the playground and API key management need auth.
- **Project scoping**: Each API key is tied to a Google Cloud project. Default project is auto-created for new users. Existing GCP users need to import projects.
- **Key restrictions**: Unrestricted keys show a security warning. Use "Restrict to Gemini API" for production keys.
- **Two env vars**: `GEMINI_API_KEY` and `GOOGLE_API_KEY` both work. If both are set, `GOOGLE_API_KEY` takes precedence.
- **SPA hydration**: AI Studio is a heavy SPA. Wait 3+ seconds after navigation, especially for the playground and API keys pages.
- **Model naming**: Models use names like `gemini-2.5-flash`, `gemini-2.5-pro`. The API URL uses these as path segments: `/models/gemini-2.5-flash:generateContent`.
- **API versioning**: REST API uses `v1beta` prefix. Stable endpoints may use `v1`.
- **Run settings**: The playground's Run settings panel controls temperature, safety, and tool toggles. Changes apply to the next Run, not retroactively.
- **Sidebar navigation**: AI Studio has a left sidebar with Dashboard, Prompts, Apps, API Keys. May be collapsed — click the hamburger to expand.
- **Get code**: After running a prompt, "Get code" generates ready-to-use snippets in Python, JavaScript, and other languages.
