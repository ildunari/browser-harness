# Instagram — Browser Automation & Extraction

Instagram (`instagram.com`) is a React SPA that relies heavily on role-based selectors (`role="button"`, `role="dialog"`, `role="tab"`) and `aria-*` attributes for accessibility. Hashed CSS class names change frequently across deploys and are **not** stable selectors. Prefer `[role]`, `aria-label`, `aria-labelledby`, and link `href` patterns instead.

Nearly all useful Instagram data requires an authenticated session. There is no public JSON API equivalent to Reddit's `.json` or YouTube's `ytInitialPlayerResponse`. Use the browser with an active login session.

---

## URL Patterns

| Section        | URL pattern                                            | Notes                                              |
| -------------- | ------------------------------------------------------ | -------------------------------------------------- |
| Feed           | `https://www.instagram.com/`                           | Home feed, requires login                          |
| Profile        | `https://www.instagram.com/{username}/`                | Public profiles may partially load without login   |
| Profile posts  | `https://www.instagram.com/{username}/` (grid)         | Posts tab on profile                               |
| Profile reels  | `https://www.instagram.com/{username}/reels/`          | Reels tab                                          |
| Profile tagged | `https://www.instagram.com/{username}/tagged/`         | Tagged photos                                      |
| Explore        | `https://www.instagram.com/explore/`                   | Explore grid, requires login for full content      |
| Reels          | `https://www.instagram.com/reels/`                     | Full-screen Reels feed, requires login             |
| Stories        | `https://www.instagram.com/stories/{username}/`        | Story viewer overlay, requires login               |
| Story highlight| `https://www.instagram.com/stories/highlights/{id}/`   | Highlight reel                                     |
| Post detail    | `https://www.instagram.com/p/{shortcode}/`             | Single post view                                   |
| Reel detail    | `https://www.instagram.com/reel/{shortcode}/`          | Single reel view                                   |
| DMs            | `https://www.instagram.com/direct/inbox/`              | Direct messages, requires login                    |
| DM thread      | `https://www.instagram.com/direct/t/{thread_id}/`      | Specific DM conversation                           |
| Notifications  | `https://www.instagram.com/accounts/activity/`         | Activity/notifications page                        |
| Settings       | `https://www.instagram.com/accounts/edit/`             | Account settings                                   |
| Login          | `https://www.instagram.com/accounts/login/`            | Login page                                         |

---

## Auth Detection

Instagram redirects unauthenticated users to the login page for most routes. Detect auth state from the DOM:

```javascript
(() => {
  // If on login page, not authenticated
  const loginForm = document.querySelector('form[id="loginForm"], input[name="username"]');
  if (loginForm) return { authenticated: false, onLoginPage: true };

  // Check for logged-in indicators
  const navProfile = document.querySelector('a[href^="/"][role="link"] img[alt]');
  const dmLink = document.querySelector('a[href="/direct/inbox/"]');
  const createPost = document.querySelector('div[role="dialog"] svg[aria-label="New post"], svg[aria-label="New post"]');

  // Alternative: check for the side nav / bottom nav that only logged-in users see
  const sideNav = document.querySelector('nav, [role="navigation"]');

  return {
    authenticated: !!(navProfile || dmLink || sideNav),
    onLoginPage: false
  };
})()
```

Login page URL detection is also reliable: if `location.pathname.startsWith('/accounts/login')`, the user is not authenticated (or was redirected).

---

## Navigation

### Section links in the side/bottom nav

The main navigation uses `<a>` links with `href` attributes. The nav is present on every authenticated page.

```javascript
// Navigate via direct URL (most reliable)
// goto_url("https://www.instagram.com/explore/")

// Or click nav links by href
document.querySelector('a[href="/explore/"]')?.click();
document.querySelector('a[href="/reels/"]')?.click();
document.querySelector('a[href="/direct/inbox/"]')?.click();

// Home feed
document.querySelector('a[href="/"]')?.click();

// Profile (self)
document.querySelector('a[href*="/"][role="link"]')?.click();
// Or navigate directly: goto_url("https://www.instagram.com/" + username + "/")
```

### Profile tabs

Profile pages use `[role="tab"]` elements for switching between Posts / Reels / Tagged:

```javascript
// Find and click profile tabs
const tabs = document.querySelectorAll('[role="tab"]');
// tabs[0] = Posts grid, tabs[1] = Reels, tabs[2] = Tagged (order may vary)
// Click by checking aria-label or link text
for (const tab of tabs) {
  if (tab.textContent.includes('Reels') || tab.getAttribute('aria-label')?.includes('Reels')) {
    tab.click();
    break;
  }
}
```

---

## DOM Extraction

### Key selector strategy

Instagram uses **role-based and aria selectors** almost exclusively for stable targeting. Hashed class names like `_aabd`, `_ac7v`, `_aagu` change between builds. Use these patterns instead:

| Target              | Selector                                                              | Notes                                                |
| ------------------- | --------------------------------------------------------------------- | ---------------------------------------------------- |
| Navigation          | `[role="navigation"]` or `nav`                                        | Side nav (desktop) or bottom bar (mobile)            |
| Feed posts          | `article`                                                             | Each feed post renders in an `<article>` element     |
| Post image          | `article img[style]` or `article img[decoding]`                       | First significant image in the article               |
| Post video          | `article video`                                                       | Video element for video posts/reels                  |
| Like button         | `svg[aria-label="Like"]` or `svg[aria-label="Unlike"]`                | Heart icon; aria-label distinguishes states          |
| Comment button      | `svg[aria-label="Comment"]`                                           | Speech bubble icon                                   |
| Share button        | `svg[aria-label="Share Post"]` or `svg[aria-label="Share"]`           | Paper plane / share icon                             |
| Save button         | `svg[aria-label="Save"]` or `svg[aria-label="Remove"]`                | Bookmark icon                                        |
| More menu           | `svg[aria-label="More options"]` or `svg[aria-label="Options"]`       | Three dots on posts                                  |
| Post dialog         | `[role="dialog"]`                                                     | Post detail overlay when opened from feed            |
| Profile header      | `header section` or `[role="banner"]`                                 | Profile info section                                 |
| Follow button       | `button` with text "Follow" / "Following" / "Requested"               | Text-based matching is most reliable                 |
| Username            | `a[role="link"]` containing `/` href, or `span a[href^="/"]`          | Profile page username link                           |
| Follower count      | `li a[href$="/followers/"]` or `a span span` in header stats          | Stats bar under profile name                         |
| Following count     | `li a[href$="/following/"]`                                            | Stats bar under profile name                         |
| Post count          | `li span span` in header stats (first stat)                           | "X posts" in profile header                          |
| Story ring          | `canvas` sibling of profile pic `img`                                 | Gradient ring around profile photo                   |
| DM list items       | `[role="listbox"] [role="option"]` or `[role="row"]`                  | DM inbox conversation list                           |
| DM messages         | `[role="gridcell"]` or `div[dir="auto"]`                              | Message bubbles in a thread                          |
| Tab panels          | `[role="tabpanel"]`                                                   | Content area after tab selection                     |

### Feed post extraction

```javascript
(() => {
  const posts = [];
  const articles = document.querySelectorAll('article');

  for (const article of articles) {
    // Username: link inside the article header
    const userLink = article.querySelector('header a[href^="/"]');
    const username = userLink?.textContent?.trim() || '';

    // Time: abbr or time element
    const timeEl = article.querySelector('time');
    const timestamp = timeEl?.getAttribute('datetime') || timeEl?.getAttribute('title') || '';

    // Image alt text (often contains "Photo by username on date")
    const img = article.querySelector('img[decoding="async"]');
    const imgAlt = img?.getAttribute('alt') || '';
    const imgSrc = img?.src || '';

    // Like state
    const liked = !!article.querySelector('svg[aria-label="Unlike"]');
    const likeBtn = article.querySelector(liked ? 'svg[aria-label="Unlike"]' : 'svg[aria-label="Like"]');

    // Caption / text content
    const captionEl = article.querySelector('h1, div[role="button"] span[dir="auto"]');
    const caption = captionEl?.textContent?.trim() || '';

    posts.push({ username, timestamp, imgAlt, imgSrc, liked, caption });
    if (posts.length >= 10) break;
  }
  return posts;
})()
```

### Profile extraction

```javascript
(() => {
  // Username from the URL or header
  const username = location.pathname.split('/').filter(Boolean)[0] || '';

  // Display name
  const displayName = document.querySelector('header h2, header section h2')?.textContent?.trim() || '';

  // Bio
  const bioEl = document.querySelector('header section div span[dir="auto"]');
  const bio = bioEl?.textContent?.trim() || '';

  // Stats
  const statsBar = document.querySelectorAll('header li');
  let posts = '', followers = '', following = '';
  for (const li of statsBar) {
    const text = li.textContent.toLowerCase();
    if (text.includes('post')) posts = li.textContent.trim();
    if (text.includes('follower')) followers = li.textContent.trim();
    if (text.includes('following')) following = li.textContent.trim();
  }

  // External link
  const externalLink = document.querySelector('header a[target="_blank"]')?.href || '';

  // Avatar
  const avatar = document.querySelector('header img')?.src || '';

  // Follow button state
  const followBtn = document.querySelector('header button');
  const followState = followBtn?.textContent?.trim() || '';

  return { username, displayName, bio, posts, followers, following, externalLink, avatar, followState };
})()
```

### Story extraction

Stories are rendered in a full-screen overlay with `[role="dialog"]`. Each story slide is a separate element.

```javascript
(() => {
  // Story dialog must be open
  const dialog = document.querySelector('[role="dialog"]');
  if (!dialog) return { hasStory: false };

  // Username in story header
  const username = dialog.querySelector('a[href^="/"]')?.textContent?.trim() || '';

  // Story image or video
  const img = dialog.querySelector('img[decoding="async"]');
  const video = dialog.querySelector('video');
  const source = img?.src || video?.src || '';

  // Timestamp
  const time = dialog.querySelector('time')?.getAttribute('datetime') || '';

  return { hasStory: true, username, source, isVideo: !!video, timestamp: time };
})()
```

### DM extraction

```javascript
(() => {
  // Must be on /direct/inbox/ or /direct/t/{thread_id}/

  // Inbox list (on /direct/inbox/)
  const threads = [];
  const items = document.querySelectorAll('[role="listbox"] [role="option"], [role="row"]');
  for (const item of items) {
    const name = item.querySelector('span[dir="auto"]')?.textContent?.trim() || '';
    const preview = item.querySelector('div[dir="auto"]')?.textContent?.trim() || '';
    const unread = item.querySelector('[aria-label*="unread"]') !== null ||
                   item.querySelector('.dot') !== null;
    threads.push({ name, preview, unread });
  }

  // Thread messages (on /direct/t/{id}/)
  const messages = [];
  const msgEls = document.querySelectorAll('[role="gridcell"], div[dir="auto"]');
  for (const el of msgEls) {
    const text = el.textContent?.trim();
    if (text) messages.push(text);
  }

  return { threads, messageCount: messages.length, messages: messages.slice(-20) };
})()
```

---

## Common Automation Patterns

### Browse the feed

```bash
browser-harness <<'PY'
new_tab("https://www.instagram.com/")
wait_for_load()
wait(3.0)

# Scroll and collect posts
for i in range(5):
    posts = js(r"""
    (() => {
        const articles = document.querySelectorAll('article');
        return Array.from(articles).slice(0, 5).map(a => {
            const user = a.querySelector('header a[href^="/"]')?.textContent?.trim() || '';
            const time = a.querySelector('time')?.getAttribute('datetime') || '';
            const img = a.querySelector('img[decoding="async"]')?.src || '';
            return { username: user, time, img };
        });
    })()
    """)
    print(f"Scroll {i+1}: {len(posts)} posts visible")
    for p in posts:
        print(f"  @{p['username']} — {p['time']}")
    scroll(500, 500, dy=1500)
    wait(2.0)
PY
```

### View stories

```bash
browser-harness <<'PY'
new_tab("https://www.instagram.com/")
wait_for_load()
wait(3.0)

# Click the first story ring at the top of the feed
# Story rings are profile photos in a horizontal scrollable row
clicked = js(r"""
(() => {
    // Story tray: first row of clickable profile photos above the feed
    const storyLinks = document.querySelectorAll('a[href^="/stories/"]');
    if (storyLinks.length === 0) return false;
    storyLinks[0].click();
    return true;
})()
""")
if clicked:
    wait(3.0)
    # Now inside story viewer
    story = js(r"""
    (() => {
        const dialog = document.querySelector('[role="dialog"]');
        if (!dialog) return null;
        const user = dialog.querySelector('a[href^="/"]')?.textContent?.trim() || '';
        const img = dialog.querySelector('img[decoding="async"]')?.src || '';
        const video = dialog.querySelector('video')?.src || '';
        return { user, img, video };
    })()
    """)
    print(story)

    # Advance to next story slide
    js(r"""
    // Click the right side of the story to advance, or press Right arrow
    document.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', code: 'ArrowRight'}));
    """ )
    wait(2.0)
PY
```

### Read DMs

```bash
browser-harness <<'PY'
new_tab("https://www.instagram.com/direct/inbox/")
wait_for_load()
wait(3.0)

inbox = js(r"""
(() => {
    const items = document.querySelectorAll('[role="listbox"] [role="option"], [role="row"]');
    return Array.from(items).slice(0, 10).map(item => {
        const name = item.querySelector('span[dir="auto"]')?.textContent?.trim() || '';
        const preview = item.querySelector('div[dir="auto"]')?.textContent?.trim() || '';
        return { name, preview };
    });
})()
""")
print(f"{len(inbox)} threads visible")
for t in inbox:
    print(f"  {t['name']}: {t['preview'][:60]}")

# Open first thread
js(r"""
(() => {
    const item = document.querySelector('[role="listbox"] [role="option"], [role="row"]');
    if (item) item.click();
    return !!item;
})()
""")
wait(3.0)

messages = js(r"""
(() => {
    const els = document.querySelectorAll('[role="gridcell"], div[dir="auto"]');
    return Array.from(els).map(e => e.textContent?.trim()).filter(Boolean).slice(-15);
})()
""")
for m in messages:
    print(f"  > {m[:80]}")
PY
```

### Like a post (CAUTION: user-visible action)

```javascript
// Only run when Kosta explicitly asked to like a post
const article = document.querySelector('article');
const likeBtn = article?.querySelector('svg[aria-label="Like"]');
if (likeBtn) {
  likeBtn.closest('div[role="button"]')?.click();
  // or likeBtn.parentElement.click() — the clickable container wraps the SVG
}
```

### Follow / unfollow (CAUTION: user-visible action)

```javascript
// Only run when Kosta explicitly asked
const followBtn = document.querySelector('header button');
// followBtn.textContent will be "Follow", "Following", or "Requested"
if (followBtn && followBtn.textContent.trim() === 'Follow') {
  followBtn.click();
}
```

---

## Login Flow

Instagram login at `/accounts/login/`:

```javascript
// Fill username
const usernameInput = document.querySelector('input[name="username"]');
usernameInput?.focus();
// type_text("username_here")

// Fill password
const passwordInput = document.querySelector('input[name="password"]');
passwordInput?.focus();
// type_text("password_here")

// Submit
const loginBtn = document.querySelector('button[type="submit"]');
loginBtn?.click();
```

Post-login checks:
- Wait for redirect to feed (`/`)
- Handle "Save Login Info" prompt: look for `[role="dialog"]` with "Save" / "Not Now" buttons and dismiss
- Handle "Turn on Notifications" prompt: similarly dismiss with "Not Now"

---

## Gotchas

- **No stable CSS class names.** Instagram's React build pipeline generates hashed class names (`_aabd`, `_ac7v`) that change with every deploy. Never target these. Use `[role]`, `[aria-label]`, `[aria-labelledby]`, `a[href]`, and semantic elements (`article`, `header`, `time`, `nav`) instead.
- **`<article>` elements are the fundamental feed unit.** Every post in the feed, explore grid, and profile grid renders as an `<article>`. Scope selectors inside `article` to avoid matching across posts.
- **`wait_for_load()` is not enough.** Instagram's SPA continues hydrating after the browser `load` event. Add `wait(3.0)` after `wait_for_load()` before querying the DOM. For stories and DMs, wait even longer (3-5s).
- **Feed is infinite scroll.** Posts load lazily. Use `scroll()` + `wait(2.0)` to trigger loading. Track seen `article` elements to detect when new posts stop appearing.
- **Post detail opens in a dialog.** Clicking a post in the feed or profile grid opens it in a `[role="dialog"]` overlay, not a new page. The URL changes (to `/p/{shortcode}/`) but the page doesn't fully reload. Close the dialog with Escape or the back button to return to the previous view.
- **Stories are also dialog overlays.** Navigating to `/stories/{username}/` opens the story viewer as a full-screen `[role="dialog"]`. Advance with ArrowRight / ArrowLeft keyboard events or by clicking the right/left edges of the dialog.
- **DM inbox uses a listbox pattern.** The thread list uses `[role="listbox"]` with `[role="option"]` children. Individual messages use `[role="gridcell"]`. Selectors may shift between desktop and mobile layouts.
- **Rate limiting and login gates.** Aggressive scrolling or repeated page loads can trigger temporary rate limits or forced re-login. Add `wait(2.0)` between scroll operations. If a login wall appears mid-session, the session cookie may have expired.
- **Profile data for private accounts is limited.** Private profiles show only username, display name, and profile picture when not followed. Stats and posts are hidden behind a "This account is private" message.
- **Image `src` attributes are CDN URLs that expire.** Instagram image URLs (`https://scontent-*.cdninstagram.com/...`) contain time-limited signatures. Save images immediately if you need them persistently; don't cache the URL for later.
- **`time` elements use `datetime` attribute.** The displayed relative time ("2 hours ago") is in `textContent`. The ISO timestamp is in the `datetime` attribute — always prefer `getAttribute('datetime')` for precise timestamps.
- **Mobile vs desktop layout.** Instagram serves different layouts based on viewport width. At widths below ~768px, the side nav becomes a bottom bar and some selectors change. For consistent automation, use a desktop-width viewport (>=1024px).
- **Race conditions on navigation.** When clicking profile tabs or nav links, the URL may update before the DOM finishes rendering. Re-snapshot or re-query after `wait(2.0)` to avoid stale selectors.
- **Reels use a separate full-screen player.** The `/reels/` feed uses a vertically scrolling full-screen video player similar to TikTok. Each reel is a separate `article` or video container. Scroll/swipe to advance.
- **Two-factor auth prompt.** After login, Instagram may prompt for a 2FA code. Detect this with `document.querySelector('input[name="verificationCode"]')` or `input[placeholder*="security code"]`. Do not automate past this point — hand back to Kosta for the code.
- **Pop-up dialogs after login.** Instagram frequently shows "Save your login info?", "Turn on notifications?", and "Get the app" dialogs. All use `[role="dialog"]`. Look for buttons with text "Not Now" or "Not Today" to dismiss them programmatically.
