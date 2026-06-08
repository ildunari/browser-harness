# ChatGPT — Conversation Automation & Extraction

Field-tested against chatgpt.com on 2025-05 using a logged-in Chrome session.
No bot detection or Cloudflare challenge was triggered during any test run.

## Navigation

### New conversation (clean tab)
```python
tid = new_tab("https://chatgpt.com")
wait_for_load()
wait(2)  # SPA shell needs ~2s after readyState=complete
```

### Existing conversation by ID
```python
# URL pattern: /c/{conversation-id}
goto_url("https://chatgpt.com/c/abcdef01-2345-6789-abcd-ef0123456789")
wait_for_load()
wait(2)
```

Conversation IDs are UUIDs visible in sidebar links and the browser URL bar.

### Sidebar conversation list
```python
conversations = js("""
  Array.from(document.querySelectorAll('nav a[href*="/c/"]')).map(a => ({
    title: a.querySelector('span')?.innerText?.trim(),
    url: a.href,
    id: a.href.split('/c/')[1]?.split('?')[0]?.split('#')[0]
  })).filter(c => c.id)
""")
```

The sidebar uses `nav a[href*='/c/']` for history items. Each row also has a
`data-testid` attribute like `history-item-0-options`, `history-item-1-options`,
etc. on the options button (not the link itself).

### Sidebar search
```python
# Focus the search/filter input in the sidebar
js("""
  let input = document.querySelector('input[placeholder*="Search"]')
    || document.querySelector('nav input[type="text"]');
  if (input) { input.focus(); input.click(); }
""")
wait(0.3)
type_text("search terms")
wait(0.5)
```

## Input — Prompt Textarea

The prompt input is a **ProseMirror contenteditable div**, not a standard `<textarea>`.

### Primary selector
```
#prompt-textarea
```

This is a `div[contenteditable="true"]` with:
- `id="prompt-textarea"`
- `role="textbox"`
- `aria-label="Chat with ChatGPT"`
- `data-placeholder="Message ChatGPT"` (placeholder shown when empty)

### Typing into the prompt
```python
# Focus and activate the editor
js("""
  let el = document.querySelector('#prompt-textarea');
  if (el) { el.focus(); el.click(); }
""")
wait(0.3)
type_text("Your prompt here")
wait(0.5)
```

ProseMirror captures keyboard events. `type_text()` works reliably because it
fires keydown/keypress/input events at the DOM level.

### Setting content directly via JS (for long prompts)
```python
js("""
  let el = document.querySelector('#prompt-textarea');
  if (el) {
    el.focus();
    el.innerHTML = '<p>Your prompt text here</p>';
    el.dispatchEvent(new Event('input', { bubbles: true }));
  }
""")
wait(0.3)
```

Using `innerHTML` with a `<p>` tag keeps ProseMirror's schema happy. Always
fire the `input` event afterward so React state syncs.

## Send / Submit

### Send button selector
```python
# The send button appears when the textarea has content
send_btn = """
  document.querySelector('button[data-testid="send-button"]')
  || document.querySelector('button[aria-label="Send prompt"]')
  || document.querySelector('button[aria-label="Stop generating"]')  // null if idle
"""
```

`data-testid="send-button"` is the most reliable. The button is disabled (present
but `disabled` attribute set) when the textarea is empty or ChatGPT is generating.

### Sending via button click
```python
js("""
  let btn = document.querySelector('button[data-testid="send-button"]');
  if (btn && !btn.disabled) { btn.click(); }
""")
```

### Sending via keyboard
```python
# Make sure prompt textarea is focused, then press Enter
js("document.querySelector('#prompt-textarea')?.focus()")
wait(0.2)
press_key("Enter")
```

**Caution**: Enter sends the message. Shift+Enter inserts a newline in the
ProseMirror editor. If you need a multi-line prompt, use Shift+Enter for line
breaks, then a plain Enter (or click the send button) to submit.

## Model Switching

ChatGPT's model selector is in the top-center area of the chat view.

### Opening the model picker
```python
# The model selector button shows the current model name (e.g., "GPT-4o", "o3")
js("""
  let btn = document.querySelector('button[aria-label*="Model"]')
    || document.querySelector('[data-testid="model-selector"]')
    || Array.from(document.querySelectorAll('button')).find(b =>
        b.innerText.match(/GPT-4|o[13]|mini|4o/i) && b.closest('div[class*="relative"]'));
  if (btn) btn.click();
""")
wait(0.5)
```

### Selecting a specific model
```python
# After opening the picker, look for radio-button-style items
js("""
  let items = Array.from(document.querySelectorAll('[role="menuitemradio"], [role="option"]'));
  let target = items.find(i => i.innerText.includes('GPT-4o'));
  if (target) target.click();
""")
wait(0.5)
```

Model names displayed in the picker: "GPT-4o", "GPT-4o mini", "o3", "o3 mini",
"o4-mini", etc. The exact labels depend on the user's subscription tier (Plus/Team
vs free).

### Checking current model
```python
current_model = js("""
  document.querySelector('[data-testid="model-selector"]')
    ?.innerText?.trim()
  || document.querySelector('button[aria-label*="Model"]')
    ?.querySelector('span')?.innerText?.trim()
""")
```

## Conversation Extraction

### Extract all assistant messages from current conversation
```python
messages = js("""
  Array.from(document.querySelectorAll('[data-message-author-role="assistant"]')).map(el => ({
    role: 'assistant',
    content: el.querySelector('.markdown')?.innerText?.trim()
      || el.innerText?.trim(),
    parts: el.querySelectorAll('.markdown').length
  }))
""")
```

### Extract the full conversation (user + assistant)
```python
conversation = js("""
  Array.from(document.querySelectorAll('[data-message-author-role]')).map(el => ({
    role: el.getAttribute('data-message-author-role'),
    content: el.querySelector('.markdown')?.innerText?.trim()
      || el.innerText?.trim()
  }))
""")
```

`data-message-author-role` is set to `"user"` or `"assistant"` on each message
turn container. The rendered markdown lives inside a `.markdown` child div.

### Extract the latest response (after generation completes)
```python
# Wait for generation to finish: the stop button disappears
wait_for_generation = """
  let check = () => {
    let stop = document.querySelector('button[aria-label="Stop generating"]');
    return !stop || stop.offsetParent === null;
  };
  check();
"""
# Poll until done
for _ in range(60):
    done = js(wait_for_generation)
    if done:
        break
    wait(1)

last_response = js("""
  let msgs = document.querySelectorAll('[data-message-author-role="assistant"]');
  let last = msgs[msgs.length - 1];
  last?.querySelector('.markdown')?.innerText?.trim() || last?.innerText?.trim()
""")
```

### Get conversation ID from URL
```python
url = page_info()["url"]
# /c/{uuid} or /c/{uuid}?...
conv_id = url.split("/c/")[1].split("?")[0].split("#")[0] if "/c/" in url else None
```

## New Tab / Reset Conversation

### "New chat" button
```python
js("""
  let btn = document.querySelector('a[href="/"]')
    || document.querySelector('nav a[href="/"]');
  if (btn) btn.click();
""")
wait_for_load()
wait(1)
```

Or simply navigate to the root:
```python
goto_url("https://chatgpt.com/")
wait_for_load()
wait(1)
```

Both reset to a fresh conversation.

## Sidebar Toggle

The sidebar can be collapsed/expanded. If the sidebar is hidden:

```python
js("""
  let btn = document.querySelector('button[id*="sidebar"]')
    || document.querySelector('button[aria-label*="sidebar"]')
    || document.querySelector('button[aria-label*="Sidebar"]');
  if (btn) btn.click();
""")
wait(0.5)
```

## Code Block Extraction

ChatGPT renders code blocks with a copy button and language label:

```python
code_blocks = js("""
  Array.from(document.querySelectorAll('pre code')).map(el => ({
    language: el.className?.replace('language-', '') || null,
    code: el.innerText?.trim()
  }))
""")
```

## File Upload

The file upload button is near the prompt textarea:

```python
# Upload trigger button
js("""
  let btn = document.querySelector('button[aria-label="Attach files"]')
    || document.querySelector('input[type="file"]');
""")
```

File uploads via the `<input type="file">` element use the standard file chooser
pattern. The input is hidden; click the attach button to trigger it.

## Gotchas

- **#prompt-textarea is not a `<textarea>`**: It is a ProseMirror `contenteditable`
  div. Do not use `.value` to read or set content — use `.innerText` or `.innerHTML`.
  Setting `.value` silently does nothing.
- **Enter sends, Shift+Enter newlines**: This is the default. If the user has
  remapped keyboard shortcuts (Settings > General), this may differ.
- **Send button is disabled during generation**: The `data-testid="send-button"`
  button is present but `disabled` while ChatGPT is generating. Wait for it to
  re-enable before sending the next message. Alternatively, watch for the
  `aria-label="Stop generating"` button to disappear.
- **SPA navigation — no full page loads**: Navigating between conversations via
  `goto_url("/c/{id}")` is a client-side navigation. `wait_for_load()` fires
  quickly but the conversation content may still be rendering. Always add a
  `wait(1)` to `wait(2)` after navigation.
- **Sidebar conversation list is lazy-loaded**: Only recent conversations appear
  in the DOM. Scrolling the sidebar or using the search input loads more. Do not
  assume the full history is available without scrolling.
- **Model picker DOM is transient**: The model dropdown is rendered on click and
  removed from the DOM when closed. You must open it, select, and it disappears.
  Do not try to cache references to picker items across interactions.
- **Conversation IDs are UUIDs**: They appear in sidebar `href` attributes as
  `/c/{uuid}`. The UUID is the canonical identifier — do not rely on sidebar
  position indices.
- **Rate limits and "Something went wrong"**: Rapid-fire message sending can hit
  rate limits. The error appears as a red banner or inline error in the chat.
  Check for error toasts after each send: `document.querySelector('[role="alert"]')`.
- **Plugins / GPTs change the DOM**: When using a custom GPT or plugin, the
  header area and sometimes the input area have additional elements. The core
  selectors (`#prompt-textarea`, `data-testid="send-button"`,
  `data-message-author-role`) remain stable, but surrounding layout may shift.
- **Streaming responses**: Assistant messages render progressively. If you
  extract `.innerText` during generation, you get a partial response. Always
  wait for the stop button to disappear before extracting.
- **Dark mode**: Selectors are class-agnostic. All selectors listed above work
  in both light and dark mode without modification.
- **Logged-in session required**: Most interactions require authentication. The
  harness should operate on a browser with an active ChatGPT session (cookies).
  Navigating to chatgpt.com without login redirects to auth0.openai.com.
