# Grok — Chat, Model Switching, Conversation Management

Grok (`grok.com`) is xAI's chat interface. It's a React SPA with a simple, stable DOM — no heavy framework like Next.js. You must be signed in before the harness can drive it. The auth wall redirects to an X/Twitter OAuth flow; stop and ask the user to sign in rather than typing credentials.

## URL patterns

- Home / new chat: `https://grok.com`
- Conversation: `https://grok.com/thread/<threadId>` — `<threadId>` is an opaque hex string. The same id persists in the URL for the life of the conversation.
- History / past conversations: `https://grok.com/history` (sidebar also lists recent threads)

Page title includes the unicorn emoji (🦄) — useful as a quick landmark to confirm you're on Grok and logged in. An unauthenticated page will not show it.

## DOM map — key selectors

These selectors are field-tested against the current Grok SPA build. Grok uses standard HTML elements with ARIA labels rather than heavy Tailwind class clusters, making the selectors more durable than most SPAs.

| Target | Selector | Notes |
| --- | --- | --- |
| Chat input | `textarea[placeholder="What do you want to know?"]` | A real `<textarea>`, not a contenteditable. Focus and type via CDP `Input.insertText` (`type_text()`). Do **not** set `.value` directly — React won't pick up the change. |
| Model select button | `button[aria-label="Model select"]` | Displays the current model name (e.g. "Fast", "Think"). Click to open the model picker dropdown. |
| Settings button | `button[aria-label="Settings"]` | Opens the settings panel (model defaults, account info). |
| Attach button | `button[aria-label="Attach"]` | File attachment trigger (image/document upload). |
| Send button | the submit `<button>` adjacent to the textarea | Appears when the textarea has content. Disabled while empty. |
| Model picker dropdown | floating menu after clicking model select | Contains model option buttons as direct children. Each option is a `<button>` with visible model name text. |
| Assistant response | rendered markdown in the chat thread | The response body is inside the thread area. Each turn is a distinct block. |
| Sidebar conversation list | left sidebar, thread items | Each item shows the conversation title/subtitle. Click to navigate to that thread. |

## Navigation

```bash
browser-harness <<'PY'
new_tab("https://grok.com")
wait_for_load()
wait(1.5)  # SPA hydration
info = page_info()
print(info)
# Confirm we're on Grok and logged in by checking the textarea exists
textarea = js("""!!document.querySelector('textarea[placeholder="What do you want to know?"]')""")
print("Textarea found:", textarea)
PY
```

## Sending a message

The input is a real `<textarea>`, which is simpler than the TipTap/Lexical editors on other chat platforms. Focus it, type, and submit.

```bash
browser-harness <<'PY'
new_tab("https://grok.com")
wait_for_load()
wait(1.5)

# Focus the textarea
rect = js("""(()=>{
  const ta = document.querySelector('textarea[placeholder="What do you want to know?"]');
  if(!ta) return null;
  const r = ta.getBoundingClientRect();
  return {x: r.x + r.width/2|0, y: r.y + r.height/2|0};
})()""")
assert rect, "Textarea not found — not logged in or page didn't hydrate"
click(rect["x"], rect["y"])
wait(0.3)
type_text("What is the capital of France?")
wait(0.4)

# Submit — press Enter (the textarea submits on Enter by default)
press_key("Enter")
wait(3)

# Read the response
response = js("""(()=>{
  // Grab the last assistant response block in the thread
  const messages = document.querySelectorAll('div[data-message]');
  if(messages.length === 0) return null;
  const last = messages[messages.length - 1];
  return (last.innerText || '').trim();
})()""")
print("Response:", response)
PY
```

Alternative: click the send button instead of pressing Enter if Enter is being intercepted or behaves unexpectedly.

```python
# Find the send button — it's the submit button near the textarea, visible when there's text
send_rect = js("""(()=>{
  const btns = [...document.querySelectorAll('button')];
  const send = btns.find(b => {
    const svg = b.querySelector('svg');
    return svg && b.closest('form') && !b.disabled;
  });
  if(!send) return null;
  const r = send.getBoundingClientRect();
  return {x: r.x + r.width/2|0, y: r.y + r.height/2|0};
})()""")
if send_rect:
    click(send_rect["x"], send_rect["y"])
```

## Model switching

Grok exposes multiple models (e.g. "Fast" for quick answers, "Think" for reasoning). Switch models before submitting a prompt.

```bash
browser-harness <<'PY'
# Click the model select button to open the picker
model_rect = js("""(()=>{
  const btn = document.querySelector('button[aria-label="Model select"]');
  if(!btn) return null;
  const r = btn.getBoundingClientRect();
  return {x: r.x + r.width/2|0, y: r.y + r.height/2|0, label: btn.innerText.trim()};
})()""")
print("Current model:", model_rect.get("label", "unknown"))

click(model_rect["x"], model_rect["y"])
wait(0.8)

# Now select a model from the dropdown — find by name
target_model = "Think"
option_rect = js(f"""(()=>{{
  const btns = [...document.querySelectorAll('button')];
  const opt = btns.find(b => b.innerText?.trim() === {target_model!r});
  if(!opt) return null;
  const r = opt.getBoundingClientRect();
  return {{x: r.x + r.width/2|0, y: r.y + r.height/2|0}};
}})()""")
assert option_rect, f"Model option '{target_model}' not found in picker"
click(option_rect["x"], option_rect["y"])
wait(0.5)

# Verify the model select button now shows the new model
current = js("""(()=>{
  const btn = document.querySelector('button[aria-label="Model select"]');
  return btn ? btn.innerText.trim() : null;
})()""")
print("Switched to:", current)
PY
```

## Reading the current model

```python
current_model = js("""(()=>{
  const btn = document.querySelector('button[aria-label="Model select"]');
  return btn ? btn.innerText.trim() : null;
})()""")
```

## Settings

The settings button opens a panel for account info, model defaults, and preferences.

```python
settings_rect = js("""(()=>{
  const btn = document.querySelector('button[aria-label="Settings"]');
  if(!btn) return null;
  const r = btn.getBoundingClientRect();
  return {x: r.x + r.width/2|0, y: r.y + r.height/2|0};
})()""")
click(settings_rect["x"], settings_rect["y"])
wait(0.8)
```

## Conversation patterns

### Starting a new conversation

Navigate to `https://grok.com` (the root). This opens a fresh chat. The textarea is immediately available.

### Continuing an existing conversation

Navigate to `https://grok.com/thread/<threadId>` or click a thread in the sidebar. The textarea is at the bottom, same selector.

### Listing past conversations

```python
threads = js("""(()=>{
  // Sidebar thread items — extract title and thread link
  const items = [...document.querySelectorAll('a[href*="/thread/"]')];
  return items.slice(0, 20).map(a => ({
    title: (a.innerText || '').trim().split('\\n')[0],
    url: a.href
  }));
})()""")
print(threads)
```

### Waiting for a response to complete

Grok streams responses. Poll for the response to finish streaming:

```python
def wait_for_response(timeout=120):
    deadline = time.time() + timeout
    last_len = 0
    stable_count = 0
    while time.time() < deadline:
        current = js("""(()=>{
          const msg = document.querySelector('div[data-message]:last-of-type');
          return msg ? (msg.innerText || '').length : 0;
        })()""")
        if current == last_len and current > 0:
            stable_count += 1
            if stable_count >= 3:
                return True  # response length stable for 3 polls = done
        else:
            stable_count = 0
            last_len = current
        wait(2)
    return False
```

## Attachments

The attach button (`button[aria-label="Attach"]`) triggers a file picker dialog. For programmatic file uploads, use CDP file chooser interception instead of clicking the button:

```python
# Set up file chooser interception, then click attach
# (requires browser-harness file chooser support)
```

File attachments are not deeply covered in this skill — the attach button exists and is clickable, but the full upload flow depends on the browser-harness file dialog handling.

## Gotchas

- **Textarea, not contenteditable.** Unlike Claude.ai (Lexical), Perplexity (Lexical), and Manus (TipTap/ProseMirror), Grok uses a plain `<textarea>`. Don't look for `contenteditable` or ProseMirror nodes — they don't exist. Focus the textarea and use `type_text()`.
- **React state won't see `.value` assignments.** Even though it's a real textarea, setting `.value` directly won't trigger React's onChange. Always use CDP `Input.insertText` (`type_text()`) or dispatch `input` events after setting `.value`.
- **Model select label is the current model name.** The `button[aria-label="Model select"]` element's innerText shows the active model (e.g. "Fast"). This is the fastest way to check which model is selected without opening the picker.
- **Unicorn emoji in page title.** The page title includes 🦄 when logged in. This is a cheap auth check: if the title is missing the unicorn, you're likely on the login/landing page instead of the chat.
- **No `__NEXT_DATA__` or similar hydration data.** Grok is not a Next.js app — don't waste time looking for inline JSON state. All conversation data hydrates through API calls, not SSR payloads.
- **Streaming responses.** Grok streams tokens like most chat UIs. If you read `innerText` too early, you'll get a partial response. Wait for the streaming to finish (see the polling pattern above) before extracting text.
- **Auth wall redirects to X/Twitter OAuth.** Grok uses X (Twitter) as its identity provider. If you're redirected to `x.com` or see an OAuth consent screen, stop — the user needs to complete sign-in manually. Never automate OAuth credential entry.
- **Model picker is a floating menu, not a modal.** After clicking the model select button, the picker appears as a positioned dropdown. It doesn't use `role="dialog"` or a portal — it's a sibling element. Clicking outside closes it.
- **Sidebar thread items may be lazy-loaded.** The history sidebar loads threads progressively. If you need the full list, scroll the sidebar or use the `/history` page instead.
