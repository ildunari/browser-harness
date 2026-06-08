# fal.ai — AI Inference Platform

Field-tested patterns for fal.ai dashboard, model gallery, and API playground using a logged-in Chrome session.

## Auth

### Browser cookies (dashboard access)

```python
import json
cookies = cdp("Network.getCookies", urls=["https://fal.ai"])
parts = [c["name"] + "=" + c["value"] for c in cookies.get("cookies", [])]
headers = {"Cookie": "; ".join(parts), "Accept": "application/json"}
```

### API key via environment variable

```python
# Kosta has FAL_KEY in env
import os
fal_key = os.environ["FAL_KEY"]
api_headers = {
    "Authorization": f"Key {fal_key}",
    "Content-Type": "application/json",
}
```

## URL patterns

```
/                                           → landing page
/models                                     → model gallery (browse/search all models)
/models/{category}                          → category filter (e.g. /models/image-generation)
/{owner}/{model}                            → model page (playground + API + pricing tabs)
/{owner}/{model}                            → playground tab (default)
/dashboard                                  → user/team dashboard
/dashboard/keys                             → API key management
/dashboard/usage                            → usage/billing
/dashboard/files                            → file storage
/dashboard/team                             → team settings (if team account)
/sandbox                                    → compare multiple models side-by-side
/workflows                                  → workflow builder
/demos                                      → demo gallery
/login                                      → login page (GitHub, Google, SSO)
```

Team context: the dashboard shows a team/account selector in the top-left corner. API keys are scoped to whichever account is active. Always verify the correct team is selected before creating keys or running operations.

## Navigation

### Dashboard

```python
new_tab("https://fal.ai/dashboard")
wait_for_load()
wait(2)  # SPA hydration
```

### Model gallery

```python
new_tab("https://fal.ai/models")
wait_for_load()
wait(2)
```

### Specific model page

```python
new_tab("https://fal.ai/fal-ai/flux/schnell")
wait_for_load()
wait(3)  # playground form hydration
```

### API keys page

```python
new_tab("https://fal.ai/dashboard/keys")
wait_for_load()
wait(2)
```

## Model page structure

Each model page (e.g. `fal.ai/fal-ai/flux/schnell`) is organized into tabs:

1. **Playground** — auto-generated form from the model's input schema. Fill in fields, click Run. Results appear below with generated code (Python, JS, cURL).
2. **API** — full input/output schemas with type information.
3. **Pricing** — per-call cost and average latency.

The Run button submits a real inference request using the logged-in account's credentials.

### Playground form interaction

```python
# The playground form is auto-generated from the model's input schema.
# Input fields are standard HTML inputs within the form.
# For text inputs:
js("""document.querySelector('input[name="prompt"], textarea[name="prompt"]')?.focus()""")
type_text("your prompt text")

# Click Run
js("""document.querySelector('button[type="submit"], button:has-text("Run")')?.click()""")
# Or find by text content:
js("""
  var btns = document.querySelectorAll('button');
  for (var b of btns) {
    if (b.textContent.trim() === 'Run') { b.click(); break; }
  }
""")
```

## REST API

fal exposes every model as an HTTP endpoint. Three calling patterns:

### Synchronous (run)

```python
import json
resp = http_post(
    "https://queue.fal.run/{owner}/{model}",
    headers=api_headers,
    body=json.dumps({"prompt": "a sunset", "image_size": "landscape_16_9"})
)
result = json.loads(resp)
```

### Async (submit + poll)

```python
# Submit
resp = http_post(
    f"https://queue.fal.run/{owner}/{model}/requests",
    headers=api_headers,
    body=json.dumps({"prompt": "a sunset"})
)
request_id = json.loads(resp)["request_id"]

# Poll status
status_resp = http_get(
    f"https://queue.fal.run/{owner}/{model}/requests/{request_id}/status",
    headers=api_headers
)
# status: "IN_QUEUE" | "IN_PROGRESS" | "COMPLETED"

# Get result when COMPLETED
result_resp = http_get(
    f"https://queue.fal.run/{owner}/{model}/requests/{request_id}",
    headers=api_headers
)
```

### Streaming (SSE)

```python
# For LLMs and progressive output models
resp = http_post(
    f"https://fal.run/{owner}/{model}",
    headers={**api_headers, "Accept": "text/event-stream"},
    body=json.dumps({"prompt": "write a poem", "stream": True})
)
```

### Client methods mapping

| Method   | Queue | Use case                          |
|----------|-------|-----------------------------------|
| `run()`  | No    | Direct synchronous call           |
| `subscribe()` | Yes | Blocks until result, auto-polls |
| `submit()` | Yes  | Returns immediately, poll/webhook |
| `stream()` | No   | Progressive output via SSE        |
| `realtime()` | No | WebSocket connection              |

## Model gallery scraping

```python
new_tab("https://fal.ai/models")
wait_for_load()
wait(3)

# Get all model cards
models = js("""
  Array.from(document.querySelectorAll('a[href*="/"]')).filter(a => {
    var href = a.getAttribute('href');
    return href && href.startsWith('/') && !href.startsWith('//') &&
           !href.startsWith('/models') && !href.startsWith('/dashboard') &&
           !href.startsWith('/login') && !href.startsWith('/sandbox') &&
           !href.startsWith('/workflows') && !href.startsWith('/demos') &&
           href.split('/').length === 3;
  }).map(a => ({
    name: a.innerText.trim().slice(0, 100),
    href: a.getAttribute('href')
  }));
  return JSON.stringify(models);
""")
```

## Dashboard — API keys page

```python
new_tab("https://fal.ai/dashboard/keys")
wait_for_load()
wait(2)

# Extract existing key names (keys are masked in the UI)
keys = js("""
  Array.from(document.querySelectorAll('[data-key-name], .key-row, tr')).map(el => ({
    text: el.innerText.trim().slice(0, 200)
  }))
""")
```

## Auth detection

```python
url = page_info()["url"]
is_authed = "fal.ai/dashboard" in url and "/login" not in url
# If not authed, redirects to /login with GitHub/Google/SSO options
```

## Gotchas

- **Team scoping**: API keys and operations happen under whichever account is active. Check the team selector in the top-left of the dashboard before creating keys or running models.
- **Playground uses real credits**: Running models in the playground charges the account. Be cautious with expensive models.
- **SPA hydration**: fal.ai is a client-rendered SPA. Always wait 2-3 seconds after `wait_for_load()` for hydration, especially on model pages with playground forms.
- **Model URL format**: Model pages follow `/{owner}/{model}` — no `/models/` prefix. Example: `fal.ai/fal-ai/flux/schnell`, not `fal.ai/models/fal-ai/flux/schnell`.
- **Queue vs direct endpoints**: `queue.fal.run` for async/queue operations, `fal.run` for synchronous. The playground uses the queue system internally.
- **Sandbox vs Playground**: The Playground tests a single model and generates code. The Sandbox (`/sandbox`) compares multiple models side-by-side. They are different interfaces.
- **File upload inputs**: Models accepting images/video/audio show file upload widgets in the playground. These use standard `<input type="file">` elements.
- **Code generation**: Every playground result includes copyable code in Python, JavaScript, and cURL. The code tab appears after running a model.
- **FAL_KEY env var**: The Python/JS clients auto-detect `FAL_KEY` from the environment. For direct HTTP calls, use `Authorization: Key <your-key>`.
