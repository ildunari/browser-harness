# Google Gemini — Chat Interface Automation

Field-tested selectors and patterns for gemini.google.com using a logged-in Chrome session.

## Navigation

### New chat (home)
```python
new_tab("https://gemini.google.com/app")
wait_for_load()
wait(3)  # SPA hydration
```

### Specific conversation
```python
# URL pattern: /app/{conversation_id}
goto_url("https://gemini.google.com/app/{conversation_id}")
wait_for_load()
wait(3)
```

### Recent conversations
```python
# The sidebar shows recent conversations
# Click the sidebar toggle first if collapsed
sidebar_btn = js("""document.querySelector('button[aria-label="Sidebar"], button[aria-label="Menu"]')?.click()""")
wait(1)
```

## Auth Detection

```python
url = page_info()["url"]
title = page_info()["title"]
is_authed = "gemini.google.com" in url and "Sign in" not in title
# If not authed, redirect goes to accounts.google.com
```

## Input Selectors

Gemini uses a standard rich-text editor (contenteditable div) inside a form:

```python
# Main input area
editor = js("""document.querySelector('div.ql-editor, div[contenteditable="true"][aria-label*="prompt"], div.input-area-container div[contenteditable="true"]')""")
# Fallback: the Gemini prompt area is typically a contenteditable div inside
# a container with class containing "input-area" or "ql-editor"

# Focus and type
js("""document.querySelector('div[contenteditable="true"][aria-label]')?.focus()""")
wait(0.3)
type_text("Your prompt here")
wait(0.3)
```

## Send/Submit

```python
# Send button (appears when text is in the editor)
# Primary: button with "Send" or arrow icon near the input
send_btn = js("""
  var btns = document.querySelectorAll('button');
  for (var i = 0; i < btns.length; i++) {
    var b = btns[i];
    var label = b.getAttribute('aria-label') || '';
    if (label.indexOf('Send') >= 0 || label.indexOf('submit') >= 0) {
      return b.outerHTML.slice(0, 200);
    }
  }
  return null;
""")
# Or press Enter in the editor
press_key("Enter")
```

## Model Selection

```python
# Model selector is typically a button/dropdown at the top of the chat area
# Gemini may show "Gemini 2.5 Pro" / "Gemini 2.5 Flash" etc.
model_btn = js("""
  var btns = document.querySelectorAll('button');
  for (var i = 0; i < btns.length; i++) {
    var b = btns[i];
    var text = (b.innerText || '').trim();
    if (text.indexOf('Gemini') >= 0 || text.indexOf('Pro') >= 0 || text.indexOf('Flash') >= 0) {
      return {text: text, ariaLabel: b.getAttribute('aria-label')};
    }
  }
  return null;
""")
```

## Conversation Extraction

```python
messages = js("""
(() => {
  // Gemini renders messages in a conversation thread
  // Each turn is typically a model-response or user-query container
  var turns = document.querySelectorAll('model-response, user-query, .conversation-turn');
  return Array.from(turns).map(t => ({
    tag: t.tagName?.toLowerCase(),
    role: t.tagName === 'USER-QUERY' ? 'user' : 'assistant',
    text: t.innerText?.trim()?.slice(0, 500),
    isUser: t.tagName === 'USER-QUERY'
  })).filter(m => m.text && m.text.length > 0);
})()
""")
```

## Response Streaming Detection

```python
# Check if Gemini is still generating
is_streaming = js("""
  var stopBtn = document.querySelector('button[aria-label="Stop"], button[aria-label="stop"]');
  return !!stopBtn;
""")

# Poll for completion
import time
for _ in range(60):
    if not js("""!!document.querySelector('button[aria-label="Stop"], button[aria-label="stop"]')"""):
        break
    time.sleep(2)
```

## Get Last Response

```python
last_response = js("""
(() => {
  var responses = document.querySelectorAll('model-response');
  if (responses.length === 0) return null;
  var last = responses[responses.length - 1];
  return last.innerText?.trim();
})()
""")
```

## File/Image Upload

```python
# Upload button
js("""document.querySelector('button[aria-label="Upload"], button[aria-label="Add image"], input[type="file"]')?.click()""")
# File chooser dialog will open — use browser-harness file upload mechanism
```

## New Chat

```python
# Clear current conversation and start fresh
goto_url("https://gemini.google.com/app")
wait_for_load()
wait(2)
```

## Gotchas

- **Custom elements**: Gemini uses `<model-response>` and `<user-query>` custom elements for message rendering — these are stable and queryable.
- **SPA hydration delay**: Wait at least 3 seconds after `wait_for_load()` — the editor and sidebar hydrate asynchronously.
- **Google account required**: If the session isn't logged into a Google account, redirects to accounts.google.com. Use the authenticated Chrome session.
- **Enter sends by default**: Unlike ChatGPT, pressing Enter in Gemini sends the message immediately. Use Shift+Enter for newlines.
- **Model selector text varies**: The button text changes based on selected model. Look for "Gemini" or "Pro" or "Flash" in the text.
- **Conversation IDs in URL**: The `/app/{id}` URL format is stable. Bookmark/reuse these for direct navigation.
- **Sidebar may be collapsed**: Check for sidebar visibility before trying to extract conversation history.
- **Rate limits**: Gemini has usage limits that show a modal when hit. Detect with `"limit" in document.body.innerText.toLowerCase()`.
- **Dark mode**: Selectors work in both light and dark themes — use tag names and roles, not color-based selectors.
- **Extensions/plug-ins**: Gemini Extensions (Google Workspace, YouTube, etc.) show as chips below the input. They don't affect DOM structure.
