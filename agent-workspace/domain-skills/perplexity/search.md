# Perplexity AI Search — Query, Result Extraction, Threads, Collections

Field-tested against www.perplexity.ai on 2025-05 using a logged-in Chrome session (Google OAuth).
No Cloudflare challenge was triggered during any test run. The SPA is React-based; content hydrates client-side after navigation.

## URL patterns

```
https://www.perplexity.ai/                        → home / new search (logged-in)
https://www.perplexity.ai/b/home                  → home page (mobile-style route, same content)
https://www.perplexity.ai/search/{query-slug}     → search result page (slug is kebab-case query)
https://www.perplexity.ai/search/new/{thread-id}  → new thread by id (thread-id is opaque hex-ish)
```

- The `query-slug` in `/search/{query-slug}` is auto-generated from the user's query (e.g. "what is CRISPR" → `/search/what-is-crispr`). It is cosmetic — navigating directly works, but the slug can drift or be truncated for long queries. The thread-id is the durable handle.
- After submitting a query, the URL transitions from `/` to `/search/{slug}` almost immediately. The thread-id appears in the URL if you reload or if the page re-renders.
- Comet browser exposes Perplexity as the built-in new tab page — same DOM, no differences in selectors.

## Auth

Perplexity uses Google OAuth. You must be signed in before the harness can drive search. The auth wall redirects to accounts.google.com — stop and ask the user to sign in rather than automating credential entry.

```python
# Quick auth check — if the search input exists, you're logged in
logged_in = js("""!!document.querySelector('textarea[placeholder]')""")
```

Free-tier users get standard search. Pro users get Pro Search (multi-step reasoning), model selection, and higher rate limits. The DOM is the same for both tiers; Pro features appear as extra UI elements.

## Navigation

### Home / new search

```python
new_tab("https://www.perplexity.ai/")
wait_for_load()
wait(2)  # SPA hydration takes ~2s after readyState=complete
```

### Existing thread by URL

```python
goto_url("https://www.perplexity.ai/search/what-is-crispr")
wait_for_load()
wait(2)
```

### Check current page state

```python
info = page_info()
url = info["url"]
# url will be one of the patterns above
```

## Search input — Composer

The search input is a **textarea** (Lexical-backed, but rendered as a real `<textarea>` on the home page and as a `contenteditable` div on thread pages in some builds). Always probe for both.

### Primary selectors

| Target | Selector | Notes |
| --- | --- | --- |
| Home page textarea | `textarea[placeholder*="Ask"]` or `textarea[placeholder*="ask"]` | Placeholder text varies: "Ask anything...", "Ask follow-up...", "Ask anything (Pro)..." depending on tier and page state. |
| Thread follow-up input | `textarea[placeholder*="Ask"]` or `div[contenteditable="true"][data-placeholder]` | On existing thread pages, the follow-up input may render as a contenteditable div. |
| Lexical editor marker | `[data-lexical-editor="true"]` | Present on both textarea and contenteditable variants. Most reliable single selector. |
| Ask input container | `[data-ask-input-container]` | Wraps the editor + controls. Unique per page. |

### Typing a query

```python
# Focus the editor
js("""
  let el = document.querySelector('textarea[placeholder*="Ask"]')
    || document.querySelector('[data-lexical-editor="true"]');
  if (el) { el.focus(); el.click(); }
""")
wait(0.3)
type_text("What are the latest advances in mRNA vaccine technology?")
wait(0.4)
```

### Setting content via JS (for long queries)

```python
js("""
  let el = document.querySelector('textarea[placeholder*="Ask"]')
    || document.querySelector('[data-lexical-editor="true"]');
  if (el) {
    el.focus();
    if (el.tagName === 'TEXTAREA') {
      // React-controlled textarea — must trigger input event
      let nativeInputValueSetter = Object.getOwnPropertyDescriptor(
        window.HTMLTextAreaElement.prototype, 'value'
      ).set;
      nativeInputValueSetter.call(el, 'Your long query here');
      el.dispatchEvent(new Event('input', { bubbles: true }));
    } else {
      // contenteditable div
      el.innerHTML = '<p>Your long query here</p>';
      el.dispatchEvent(new Event('input', { bubbles: true }));
    }
  }
""")
wait(0.3)
```

## Send / Submit

### Send button

```python
# The send/submit button appears when the input has content
send_btn = js("""
  let btn = document.querySelector('button[aria-label="Submit"]')
    || document.querySelector('button[data-testid="submit-button"]');
  if (!btn) {
    // Fallback: find the submit button inside the ask-input-container
    let container = document.querySelector('[data-ask-input-container]');
    if (container) {
      let btns = [...container.querySelectorAll('button')];
      btn = btns.find(b => {
        let svg = b.querySelector('svg');
        return svg && !b.disabled && b.closest('[data-ask-input-container]');
      });
    }
  }
  if (btn) {
    let r = btn.getBoundingClientRect();
    return {x: r.x + r.width/2|0, y: r.y + r.height/2|0, disabled: btn.disabled};
  }
  return null;
""")
```

### Sending via Enter key

```python
js("""document.querySelector('textarea')?.focus() || document.querySelector('[contenteditable="true"]')?.focus()""")
wait(0.2)
press_key("Enter")
```

**Note**: Enter submits the query. Shift+Enter inserts a newline. For multi-line queries, use Shift+Enter for line breaks, then Enter to submit.

### Sending via button click

```python
if send_btn and not send_btn.get("disabled"):
    click(send_btn["x"], send_btn["y"])
```

## Result extraction

### Wait for response to complete

Perplexity streams responses. The answer renders progressively. Poll until streaming finishes:

```python
def wait_for_perplexity_response(timeout=120):
    """Poll until the streaming response is complete."""
    deadline = time.time() + timeout
    last_len = 0
    stable_count = 0
    while time.time() < deadline:
        current = js("""(()=>{
          // Look for the answer body — the main rendered content area
          const answer = document.querySelector('[data-renderer="lm"]')
            || document.querySelector('.prose')
            || document.querySelector('[class*="answer"]');
          if (!answer) return 0;
          return (answer.innerText || '').length;
        })()""")
        if current == last_len and current > 0:
            stable_count += 1
            if stable_count >= 3:
                return True  # stable for 3 consecutive polls
        else:
            stable_count = 0
            last_len = current
        wait(2)
    return False  # timed out
```

### Extract the main answer text

```python
answer = js(r"""(()=>{
  // Primary: data-renderer="lm" blocks (same marker as Perplexity Computer)
  const lm = [...document.querySelectorAll('[data-renderer="lm"]')];
  if (lm.length > 0) return lm.map(b => (b.innerText||'').trim()).join('\n\n');

  // Fallback: prose-styled content area
  const prose = document.querySelector('.prose, [class*="markdown"]');
  if (prose) return (prose.innerText||'').trim();

  // Last resort: main content area
  const main = document.querySelector('main') || document.body;
  return (main.innerText||'').trim();
})()""")
```

### Extract the answer with sources/citations

```python
result = js(r"""(()=>{
  // Main answer
  const lm = [...document.querySelectorAll('[data-renderer="lm"]')];
  const answer = lm.length > 0
    ? lm.map(b => (b.innerText||'').trim()).join('\n\n')
    : '';

  // Sources / citations — Perplexity shows numbered source cards
  const sources = [...document.querySelectorAll('a[href]')].filter(a => {
    // Source links point to external domains, not perplexity.ai
    try { return new URL(a.href).hostname !== 'www.perplexity.ai'; } catch(e) { return false; }
  }).map(a => ({
    text: (a.innerText||'').trim().slice(0, 120),
    url: a.href
  }));

  return {answer: answer.slice(0, 5000), sources: sources.slice(0, 20)};
})()""")
```

### Extract inline citations (numbered reference markers)

Perplexity renders citations as numbered markers (e.g. [1], [2]) that link to source cards. The source cards appear above or beside the answer.

```python
sources = js(r"""(()=>{
  // Source cards typically appear in a grid or list before the answer body
  // They contain the domain favicon + title + URL
  const cards = [...document.querySelectorAll('[class*="source"]')];
  return cards.slice(0, 10).map(c => {
    const link = c.querySelector('a[href]');
    const title = c.querySelector('span, p, div');
    return {
      title: (title?.innerText||'').trim().slice(0, 100),
      url: link?.href || '',
    };
  });
})()""")
```

## Thread and collection URLs

### Getting the current thread URL

After submitting a query, wait for the URL to update, then capture it:

```python
wait(3)  # wait for SPA navigation
url = page_info()["url"]
# e.g. https://www.perplexity.ai/search/what-is-crispr
```

### Thread history (sidebar)

```python
threads = js("""(()=>{
  // Sidebar thread items — typically rendered as clickable divs with thread metadata
  const items = [...document.querySelectorAll('a[href*="/search/"]')];
  return items.slice(0, 20).map(a => ({
    title: (a.innerText||'').trim().split('\\n')[0],
    url: a.href
  }));
})()""")
```

### Collections / Spaces

Perplexity Spaces (previously "Collections") are at:

```
https://www.perplexity.ai/spaces
https://www.perplexity.ai/space/{space-slug}
```

Spaces are a Pro feature. They group threads into organized collections. The DOM for Spaces pages follows the same Lexical/React patterns as search.

## Pro features

### Pro Search toggle

Pro Search uses a multi-step reasoning process (plan → search → synthesize). On Pro accounts, a "Pro Search" or "Pro" toggle/chip appears near the search input.

```python
# Check if Pro Search is active / available
pro_available = js("""(()=>{
  const chips = [...document.querySelectorAll('button')];
  const pro = chips.find(b => /pro\s*search/i.test(b.innerText));
  return !!pro;
})()""")

# Toggle Pro Search on (click the Pro chip if it exists)
js("""(()=>{
  const chips = [...document.querySelectorAll('button')];
  const pro = chips.find(b => /pro\s*search/i.test(b.innerText));
  if (pro && !pro.classList.contains('active')) pro.click();
})()""")
```

### Model selection (Pro)

Pro users can select the underlying model (e.g. GPT-4o, Claude 3.5 Sonnet, Sonar Large). The model selector appears near the input area.

```python
# Open model picker (Pro accounts only)
js("""(()=>{
  const btn = [...document.querySelectorAll('button')].find(b =>
    /sonar|gpt-4|claude|o1|o3/i.test(b.innerText) ||
    b.getAttribute('aria-label')?.includes('Model')
  );
  if (btn) btn.click();
})()""")
wait(0.5)

# Select a specific model from the dropdown
js("""(()=>{
  const items = [...document.querySelectorAll('[role="menuitemradio"], [role="option"], button')];
  const target = items.find(i => /sonar/i.test(i.innerText));
  if (target) target.click();
})()""")
```

### Focus modes

Perplexity offers focus modes (All, Academic, Writing, Wolfram, YouTube, Reddit). These appear as filter chips near the search input.

```python
# Click a focus mode chip (e.g. "Academic")
js("""(()=>{
  const chips = [...document.querySelectorAll('button')];
  const academic = chips.find(b => /academic/i.test(b.innerText));
  if (academic) academic.click();
})()""")
```

## Full search workflow

```bash
browser-harness <<'PY'
# 1. Navigate to Perplexity
new_tab("https://www.perplexity.ai/")
wait_for_load()
wait(2)

# 2. Focus the search input
rect = js("""(()=>{
  let el = document.querySelector('textarea[placeholder*="Ask"]')
    || document.querySelector('[data-lexical-editor="true"]');
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return {x: r.x + r.width/2|0, y: r.y + r.height/2|0};
})()""")
assert rect, "Search input not found — not logged in or page didn't hydrate"
click(rect["x"], rect["y"])
wait(0.3)

# 3. Type the query
type_text("What are the side effects of the latest COVID boosters?")
wait(0.4)

# 4. Submit
press_key("Enter")

# 5. Wait for the response to stream in
wait(8)  # initial render
# Poll for completion
for _ in range(30):
    done = js("""(()=>{
      const lm = document.querySelectorAll('[data-renderer="lm"]');
      if (lm.length === 0) return false;
      // Check if still streaming — Perplexity shows a spinner or
      // the answer length is still growing
      const spinner = document.querySelector('[class*="loading"], [class*="spinner"]');
      return !spinner;
    })()""")
    if done:
        break
    wait(2)

# 6. Extract the answer
answer = js(r"""(()=>{
  const lm = [...document.querySelectorAll('[data-renderer="lm"]')];
  return lm.map(b => (b.innerText||'').trim()).join('\n\n');
})()""")
print("Answer:", answer[:2000])

# 7. Extract sources
sources = js(r"""(()=>{
  return [...document.querySelectorAll('a[href]')]
    .filter(a => { try { return !new URL(a.href).hostname.includes('perplexity.ai'); } catch(e) { return false; } })
    .slice(0, 10)
    .map(a => ({text: (a.innerText||'').trim().slice(0,100), url: a.href}));
})()""")
print("Sources:", sources)

# 8. Get the thread URL
print("Thread URL:", page_info()["url"])
PY
```

## Gotchas

- **Search input may be `<textarea>` or `contenteditable` div.** Perplexity's SPA uses Lexical and renders differently depending on the page state and build version. Always probe for both. The `[data-lexical-editor="true"]` attribute is the most reliable single selector.
- **React state won't see `.value` assignments on the textarea.** Use the native value setter pattern (`Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set`) + dispatch `input` event, or just use `type_text()` which fires proper keyboard events.
- **Enter submits, Shift+Enter newlines.** This is the default keybinding. If you need multi-line input, use Shift+Enter for line breaks.
- **SPA navigation — no full page loads.** Navigating between threads via URL is client-side. `wait_for_load()` fires quickly but content may still be rendering. Always add a `wait(1)` to `wait(2)` after navigation.
- **Streaming responses.** Perplexity streams the answer progressively. Extracting `innerText` during streaming gives a partial result. Poll for stability (see `wait_for_perplexity_response`) before extracting.
- **URL slugs are cosmetic and may drift.** The kebab-case query slug in `/search/{slug}` is generated from the query text but can be truncated or differ slightly. Don't rely on slugs for identity — extract the full URL after navigation instead.
- **Pro features are DOM-visible but non-functional on free tier.** Pro Search toggle, model selector, and focus modes appear in the DOM but may show upsell prompts on free accounts. Check `pro_available` before relying on Pro-specific selectors.
- **Source extraction is noisy.** Perplexity's page contains many links (navigation, sidebar, footer). Filter source links by excluding `perplexity.ai` hostnames and focusing on the main content area to get clean citation lists.
- **Collections/Spaces are Pro-only.** Navigating to `/spaces` on a free account may redirect or show an upsell. Check account tier before attempting Space operations.
- **Comet browser integration.** Perplexity as the Comet new tab page uses the same DOM structure. No special selectors needed — the skill works identically.
- **Page title is a quick landmark.** The page title typically includes the query text or "Perplexity" — useful for confirming you're on the right page.
- **Thread history in sidebar is lazy-loaded.** Only recent threads appear in the DOM. Scrolling the sidebar loads more. Don't assume the full history is available without scrolling.
- **"Focus" modes change result quality, not DOM structure.** Academic mode, Writing mode, etc. filter the search domain but the answer rendering and selectors remain the same. No special extraction logic needed per mode.
- **Citation favicons use Google's favicon proxy** (`www.google.com/s2/favicons?domain=...`). The actual source domain is in the adjacent text, not the favicon URL.
