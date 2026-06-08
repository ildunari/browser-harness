# Discord — Browser Automation & Extraction

Discord's web app (`discord.com`) is a React SPA using CSS modules with hashed suffixes (e.g. `sidebar_abc123`). Class names change between deploys — never target the full class name. Use `[class*="sidebar_"]` partial matches or `data-*` attributes and ARIA roles.

Nearly all Discord operations require an authenticated session. Login is at `https://discord.com/login`.

---

## URL Patterns

| Section | URL pattern | Notes |
|---|---|---|
| Home / DMs | `https://discord.com/channels/@me` | Direct messages list |
| DM thread | `https://discord.com/channels/@me/{channel_id}` | Specific DM conversation |
| Server | `https://discord.com/channels/{server_id}` | Server landing channel |
| Channel | `https://discord.com/channels/{server_id}/{channel_id}` | Specific channel |
| Thread | `https://discord.com/channels/{server_id}/{channel_id}/{thread_id}` | Thread within channel |
| Login | `https://discord.com/login` | Email/password or QR code |

---

## Auth Detection

```javascript
(() => {
  // Login form present = not authenticated
  const loginForm = !!document.querySelector('input[name="email"]');
  if (loginForm) return { authenticated: false, onLoginPage: true };

  // App chrome present = authenticated
  const sidebar = document.querySelector('[class*="sidebar_"]');
  const guilds = document.querySelector('[class*="guilds_"], nav[class*="wrapper_"]');
  const chatArea = document.querySelector('[class*="chatContent_"]');

  return {
    authenticated: !!(sidebar || guilds || chatArea),
    onLoginPage: false
  };
})()
```

---

## Login Flow

Discord login at `/login`:

```javascript
// Email field
const emailInput = document.querySelector('input[name="email"]');
emailInput?.focus();
// type_text("email@example.com")

// Password field
const passwordInput = document.querySelector('input[name="password"]');
passwordInput?.focus();
// type_text("password_here")

// Submit
const loginBtn = document.querySelector('button[type="submit"]');
loginBtn?.click();
```

Post-login checks:
- May prompt for 2FA: detect with `document.querySelector('input[autocomplete="one-time-code"]')` or `input[label*="code"]`. Do not automate past this.
- "Help us verify" captcha: stop and notify user.
- After successful login, wait for redirect to `/channels/@me`.

---

## DOM Extraction

### Key selector strategy

Discord uses CSS modules with hashed suffixes. Target the stable prefix:

| Target | Selector | Notes |
|---|---|---|
| Server list (guilds) | `nav[class*="guilds_"]` or `[class*="scroller_"][class*="guilds_"]` | Left sidebar server icons |
| Channel sidebar | `[class*="sidebar_"]` | Channel list within a server |
| Channel item | `[class*="channelName_"]` or `[id*="channel"]` | Individual channel in sidebar |
| Chat area | `[class*="chatContent_"]` | Main message area |
| Message list | `[class*="messagesWrapper_"]` | Scrollable message container |
| Single message | `[class*="message_"][id]` or `[id^="chat-messages-"]` | Each message has a unique ID |
| Message content | `[class*="messageContent_"]` or `[class*="markup_"]` | Text content of a message |
| Message author | `[class*="username_"]` | Username above message |
| Message timestamp | `time` | `<time>` element with `datetime` attribute |
| Embed | `[class*="embedWrapper_"]` | Rich embeds (links, images) |
| Attachment | `[class*="attachment_"]` | File/image attachments |
| Reaction | `[class*="reaction_"]` | Emoji reactions |
| Input box | `[class*="textArea_"]` or `div[class*="slateTextArea_"]` | Message compose area (Slate editor) |
| Member list | `[class*="membersWrap_"]` | Right sidebar member list |

### Extract messages from current channel

```javascript
(() => {
  const messages = [];
  const els = document.querySelectorAll('[id^="chat-messages-"]');
  for (const el of els) {
    const content = el.querySelector('[class*="messageContent_"], [class*="markup_"]');
    const author = el.querySelector('[class*="username_"]');
    const time = el.querySelector('time');
    const reactions = Array.from(el.querySelectorAll('[class*="reaction_"]')).map(r => r.textContent.trim());
    const attachments = Array.from(el.querySelectorAll('[class*="attachment_"] a, [class*="attachment_"] img')).map(a => a.href || a.src);
    
    messages.push({
      id: el.id,
      author: author?.textContent?.trim() || '',
      content: content?.innerText?.trim() || '',
      timestamp: time?.getAttribute('datetime') || '',
      reactions,
      attachments
    });
  }
  return messages;
})()
```

### Extract DM list

```javascript
(() => {
  // DM sidebar is under the "Direct Messages" header
  const dmItems = document.querySelectorAll('[class*="channel_"][class*="privateChannels_"] a, [class*="privateChannels_"] [class*="channel_"]');
  return Array.from(dmItems).map(item => {
    const name = item.querySelector('[class*="name_"], [class*="channelName_"]');
    const avatar = item.querySelector('img');
    const href = item.getAttribute('href') || '';
    const channelId = href.split('/').pop();
    return {
      name: name?.textContent?.trim() || '',
      avatar: avatar?.src || '',
      channelId,
      url: `https://discord.com${href}`
    };
  }).filter(d => d.channelId);
})()
```

### Extract server list

```javascript
(() => {
  const guilds = document.querySelectorAll('[class*="guilds_"] [class*="listItem_"], [class*="guilds_"] [data-dnd-name]');
  return Array.from(guilds).map(g => {
    const link = g.querySelector('a[href*="/channels/"]');
    const img = g.querySelector('img');
    const name = g.getAttribute('data-dnd-name') || img?.getAttribute('alt') || '';
    return {
      name,
      icon: img?.src || '',
      url: link?.href || ''
    };
  }).filter(g => g.url);
})()
```

---

## Common Operations

### Navigate to a channel and read messages

```python
# Direct URL navigation is fastest
new_tab("https://discord.com/channels/SERVER_ID/CHANNEL_ID")
wait_for_load()
wait(3.0)

# Scroll up to load more messages
scroll(500, 300, dy=-2000)
wait(1.5)

# Extract
messages = js(r"""
(() => {
  const els = document.querySelectorAll('[id^="chat-messages-"]');
  return Array.from(els).map(el => ({
    id: el.id,
    author: el.querySelector('[class*="username_"]')?.textContent?.trim() || '',
    content: el.querySelector('[class*="messageContent_"]')?.innerText?.trim() || '',
    time: el.querySelector('time')?.getAttribute('datetime') || ''
  }));
})()
""")
```

### Send a message (CAUTION: user-visible)

```javascript
// Focus the text input
const textArea = document.querySelector('[class*="textArea_"], [class*="slateTextArea_"]');
if (textArea) {
  textArea.focus();
  // type_text("Hello from agent");
  // press_key("Enter");
}
```

### Search messages

```python
# Click the search bar
js(r"""document.querySelector('[class*="searchBar_"] input, [class*="search_"] input')?.focus()""")
wait(1.0)
type_text("search terms")
press_key("Enter")
wait(3.0)
# Search results appear in a sidebar panel
```

---

## Gotchas

- **CSS module class names are hashed.** `sidebar_a1b2c3` changes to `sidebar_x9y8z7` on deploy. Always use `[class*="sidebar_"]` (partial match) or data attributes.
- **Message IDs are in the DOM.** Each message has `id="chat-messages-{messageId}"`. Use this for deduplication and referencing.
- **The compose box is a Slate editor, not a textarea.** It's a `contenteditable` div. Use `type_text()` after focusing it, then `press_key("Enter")` to send.
- **Infinite scroll upward.** Discord loads older messages when you scroll to the top. Use `scroll(x, y, dy=-2000)` and `wait(1.5)` repeatedly.
- **`wait_for_load()` is not enough.** Discord's React tree renders after `readyState=complete`. Add `wait(3.0)` after `wait_for_load()`.
- **DM channels use a different URL pattern.** They're under `/channels/@me/{channel_id}`, not `/channels/{server_id}/...`.
- **Server icons in the guild sidebar may be SVGs, not images.** Some servers use abbreviations instead of icons. Check for both `<img>` and SVG text.
- **Nitro/boost badges and status indicators** may interfere with selector matches. Scope selectors tightly.
- **Rate limiting.** Discord will show a "Slow down!" rate limit dialog if you send messages too fast or scroll aggressively. Detect with body text containing "rate limit" or "slow down".
- **File uploads.** The upload button is near the compose box. Use `[class*="upload_"]` to find it. Files go through a preview dialog before sending.
