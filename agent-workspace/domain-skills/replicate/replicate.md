# Replicate — AI Model Hosting

Field-tested patterns for replicate.com dashboard, model pages, and REST API using a logged-in Chrome session.

## Auth

### Browser cookies (dashboard access)

```python
import json
cookies = cdp("Network.getCookies", urls=["https://replicate.com"])
parts = [c["name"] + "=" + c["value"] for c in cookies.get("cookies", [])]
headers = {"Cookie": "; ".join(parts), "Accept": "application/json"}
```

### API token

```python
# Token format: 40-char string starting with "r8_"
# Managed at: https://replicate.com/account/api-tokens
# Pass as Bearer token:
api_headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json",
}
```

## URL patterns

```
/                                           → homepage / marketing
/explore                                    → model explorer / gallery
/{owner}/{model}                            → model page (e.g. /black-forest-labs/flux-schnell)
/{owner}/{model}/api                        → model API tab (input schema, code examples)
/account/api-tokens                         → API token management
/account/billing                            → billing settings
/predictions                                → user's prediction history (logged in)
/organizations/{org-slug}                   → organization dashboard
```

Model page tabs: Run (playground form) | API (schema + code) | Versions | Discussion

## Navigation

### Explore / model gallery

```python
new_tab("https://replicate.com/explore")
wait_for_load()
wait(2)
```

### Specific model page

```python
new_tab("https://replicate.com/black-forest-labs/flux-schnell")
wait_for_load()
wait(3)  # SPA hydration
```

### Model API tab

```python
new_tab("https://replicate.com/black-forest-labs/flux-schnell/api")
wait_for_load()
wait(2)
```

### API tokens page

```python
new_tab("https://replicate.com/account/api-tokens")
wait_for_load()
wait(2)
```

### Prediction history

```python
new_tab("https://replicate.com/predictions")
wait_for_load()
wait(2)
# Lists all predictions created by the logged-in user with status, runtime, etc.
```

## REST API

Base URL: `https://api.replicate.com/v1`

### Create a prediction

```python
import json

resp = http_post(
    "https://api.replicate.com/v1/predictions",
    headers=api_headers,
    body=json.dumps({
        "version": "abc123...",  # 64-char version ID
        "input": {"prompt": "a cat wearing a hat"}
    })
)
pred = json.loads(resp)
# pred["id"], pred["status"], pred["output"], pred["urls"]["get"]
```

### Create prediction (official model shorthand)

```python
resp = http_post(
    "https://api.replicate.com/v1/models/black-forest-labs/flux-schnell/predictions",
    headers=api_headers,
    body=json.dumps({
        "input": {"prompt": "a cat wearing a hat"}
    })
)
```

### Get a prediction

```python
resp = http_get(
    f"https://api.replicate.com/v1/predictions/{prediction_id}",
    headers=api_headers
)
pred = json.loads(resp)
```

### List predictions

```python
resp = http_get(
    "https://api.replicate.com/v1/predictions",
    headers=api_headers
)
data = json.loads(resp)
# data["results"] — list of prediction objects
# data["next"] — cursor for next page (pass as ?cursor=...)
```

### Get a model

```python
resp = http_get(
    "https://api.replicate.com/v1/models/black-forest-labs/flux-schnell",
    headers=api_headers
)
model_info = json.loads(resp)
```

### Prediction statuses

- `starting` — spinning up a worker (cold boot possible)
- `processing` — model is running
- `succeeded` — completed successfully
- `failed` — error during processing
- `canceled` — user-canceled
- `aborted` — failed before it could start

Prediction object keys: `id`, `version`, `status`, `input`, `output`, `error`, `logs`, `metrics`, `created_at`, `started_at`, `completed_at`, `urls`

## Model page scraping

### Extract model info from gallery

```python
new_tab("https://replicate.com/explore")
wait_for_load()
wait(3)

models = js("""
  Array.from(document.querySelectorAll('a[href^="/"]')).filter(a => {
    var href = a.getAttribute('href');
    var parts = href.split('/').filter(p => p);
    return parts.length === 2 && !['explore','account','predictions','organizations'].includes(parts[0]);
  }).map(a => ({
    name: a.innerText.trim().slice(0, 100),
    href: a.getAttribute('href')
  }));
  return JSON.stringify(models);
""")
```

### Extract input schema from API tab

```python
new_tab("https://replicate.com/{owner}/{model}/api")
wait_for_load()
wait(2)

# The API tab shows the input schema as formatted JSON
schema = js("""
  var pre = document.querySelector('pre, code');
  return pre ? pre.innerText : null;
""")
```

## Prediction history scraping

```python
new_tab("https://replicate.com/predictions")
wait_for_load()
wait(2)

predictions = js("""
  Array.from(document.querySelectorAll('[data-prediction], .prediction-row, tr')).map(el => ({
    text: el.innerText.trim().slice(0, 300)
  }))
""")
```

## Auth detection

```python
url = page_info()["url"]
is_authed = "replicate.com" in url and "sign-in" not in url.lower() and "/login" not in url.lower()
```

## Gotchas

- **Token format**: API tokens are 40 characters, always start with `r8_`. Find them at `replicate.com/account/api-tokens`.
- **Version vs model shorthand**: You can create predictions by `version` (64-char hash) or by model name (`owner/model`). Official models support the model-name shorthand directly.
- **Cold boots**: Predictions in `starting` state may take time if a new worker needs to spin up. Poll with GET requests.
- **60-second sync wait**: POST `/predictions` waits up to 60 seconds for the model to run. If exceeded, returns in `starting` state — you must poll.
- **Webhook support**: Pass `webhook` URL and `webhook_events_filter` (`start`, `output`, `logs`, `completed`) for async notifications.
- **File inputs**: Pass file inputs as HTTP URLs or data URLs (base64). HTTP URLs for files > 256kb, data URLs for smaller files.
- **SPA rendering**: Replicate is a client-rendered SPA. Wait 2-3 seconds after navigation for hydration.
- **Prediction sharing**: Predictions are private by default. Users can click "Share" to make them public. "Delete" removes prediction + output data completely.
- **Organizations**: Billing, tokens, and predictions can be scoped to organizations. Check the active org context.
- **Token auto-scanning**: Replicate automatically scans public GitHub repos for accidentally exposed tokens and disables them. Use env vars, never hardcode.
