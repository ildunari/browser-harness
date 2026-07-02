"""Reusable BrowserAgent helper stubs.

Keep helpers small, domain-scoped, and free of credentials.
"""

from __future__ import annotations
import time
import json
import re
import shlex
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Any


def artifact_name(domain: str, label: str, ext: str) -> str:
    """Return a simple normalized artifact filename component."""
    safe = lambda s: re.sub(r"[^A-Za-z0-9_.-]+", "-", s.strip()).strip("-").lower() or "artifact"
    return f"{safe(domain)}-{safe(label)}.{safe(ext).lstrip('.')}"


# ---------------------------------------------------------------------------
# Web task workspace helpers — Webwright-style artifact contract
# ---------------------------------------------------------------------------

_WEB_TASK_ROOT = Path("/Users/Kosta/.hermes/profiles/browser-agent/artifacts/web-tasks")


def _safe_slug(text: str, fallback: str = "task", max_len: int = 64) -> str:
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", (text or "").strip()).strip("-").lower()
    return (slug or fallback)[:max_len].strip("-") or fallback


def web_task_workspace(task_id: str | None = None, task: str | None = None, root: str | None = None) -> str:
    """Create and return a BrowserAgent artifact workspace for a web task.

    Use this before medium/complex browser work so the run leaves a durable,
    inspectable trail instead of only transient tab state.
    """
    base = Path(root).expanduser() if root else _WEB_TASK_ROOT
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = _safe_slug(task_id or task or "task")
    path = base / f"{stamp}-{slug}"
    (path / "exploration").mkdir(parents=True, exist_ok=True)
    (path / "final_runs").mkdir(parents=True, exist_ok=True)
    return str(path)


def web_task_write_plan(workspace_dir: str, critical_points: list[str], task: str = "") -> str:
    """Write a Webwright-style plan.md with independently verifiable critical points."""
    path = Path(workspace_dir).expanduser()
    path.mkdir(parents=True, exist_ok=True)
    lines = ["# Browser task plan", ""]
    if task:
        lines += ["## Task", task.strip(), ""]
    lines += ["## Critical points", ""]
    for index, point in enumerate(critical_points, start=1):
        lines.append(f"- [ ] CP{index}: {point}")
    lines += ["", "## Evidence", "", "Record screenshot paths, DOM/log evidence, and final result here before claiming completion.", ""]
    plan_path = path / "plan.md"
    plan_path.write_text("\n".join(lines), encoding="utf-8")
    return str(plan_path)


def web_task_next_run_dir(workspace_dir: str) -> str:
    """Return the next final_runs/run_N directory path without creating browser state."""
    final_runs = Path(workspace_dir).expanduser() / "final_runs"
    final_runs.mkdir(parents=True, exist_ok=True)
    existing: list[int] = []
    for entry in final_runs.glob("run_*"):
        if entry.is_dir():
            try:
                existing.append(int(entry.name.split("_", 1)[1]))
            except Exception:
                pass
    return str(final_runs / f"run_{(max(existing) + 1) if existing else 1}")


def web_task_init_run(workspace_dir: str, script_text: str | None = None) -> dict:
    """Create a clean final_runs/run_N folder with log and screenshots directory."""
    run_dir = Path(web_task_next_run_dir(workspace_dir))
    screenshots = run_dir / "screenshots"
    screenshots.mkdir(parents=True, exist_ok=True)
    log_path = run_dir / "final_script_log.txt"
    log_path.write_text("", encoding="utf-8")
    script_path = run_dir / "final_script.py"
    if script_text is not None:
        script_path.write_text(script_text, encoding="utf-8")
    return {
        "run_dir": str(run_dir),
        "screenshots_dir": str(screenshots),
        "log_path": str(log_path),
        "script_path": str(script_path),
    }


def web_task_log_step(log_path: str, step: int | str, action: str, evidence: str | None = None) -> None:
    """Append one constraint-relevant action/evidence line to a final run log."""
    suffix = f" | evidence: {evidence}" if evidence else ""
    with Path(log_path).expanduser().open("a", encoding="utf-8") as handle:
        handle.write(f"step {step} action: {action}{suffix}\n")


def web_task_manifest(workspace_dir: str) -> dict:
    """Return a compact manifest of plan/final-run artifacts for reporting or verification."""
    root = Path(workspace_dir).expanduser()
    runs = sorted(
        [p for p in (root / "final_runs").glob("run_*") if p.is_dir()],
        key=lambda p: int(p.name.split("_", 1)[1]) if p.name.split("_", 1)[1].isdigit() else -1,
    ) if (root / "final_runs").is_dir() else []
    latest = runs[-1] if runs else None
    return {
        "workspace_dir": str(root),
        "plan": str(root / "plan.md") if (root / "plan.md").exists() else None,
        "runs": [str(p) for p in runs],
        "latest_run": str(latest) if latest else None,
        "latest_log": str(latest / "final_script_log.txt") if latest and (latest / "final_script_log.txt").exists() else None,
        "latest_screenshots": [str(p) for p in sorted((latest / "screenshots").glob("*.png"))] if latest and (latest / "screenshots").is_dir() else [],
    }


# ---------------------------------------------------------------------------
# BotFather / Telegram CLI Helpers
# ---------------------------------------------------------------------------

_TELEGRAM_CLI = "/opt/homebrew/bin/telegram"
_BOT_TOKEN_RE = re.compile(r"\b\d{6,12}:[A-Za-z0-9_-]{25,}\b")
_BOT_HANDLE_RE = re.compile(r"@?[A-Za-z][A-Za-z0-9_]{4,31}_bot\b", re.I)


def botfather_redact_tokens(text: str) -> str:
    """Redact Telegram bot tokens from text before logging or returning it."""
    return _BOT_TOKEN_RE.sub("[REDACTED_BOT_TOKEN]", text or "")


def botfather_extract_handles(text: str) -> list[str]:
    """Extract unique bot handles from BotFather text/screenshot OCR output."""
    seen: set[str] = set()
    handles: list[str] = []
    for match in _BOT_HANDLE_RE.findall(text or ""):
        handle = match if match.startswith("@") else f"@{match}"
        key = handle.lower()
        if key not in seen:
            seen.add(key)
            handles.append(handle)
    return handles


def _botfather_cli_command(args: list[str], remote: str = "auto") -> list[str]:
    """Build a Telegram CLI command, optionally routed through the MBP."""
    local = [_TELEGRAM_CLI, *args, "--no-input"]
    if remote == "never":
        return local
    remote_cmd = " ".join(shlex.quote(part) for part in local)
    return [
        "ssh", "-n", "-T", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR",
        "mbp", remote_cmd,
    ]


def botfather_cli_messages(limit: int = 8, remote: str = "auto") -> list[dict] | str:
    """Read recent @BotFather messages via Telegram CLI.

    Args:
        limit: Number of recent messages to fetch.
        remote: "auto"/"mbp" routes through SSH host `mbp`; "never" uses local CLI.

    Returns parsed JSON when available, otherwise redacted stdout text.
    """
    args = ["messages", "@BotFather", "--limit", str(limit), "--json"]
    cmd = _botfather_cli_command(args, remote="never" if remote == "never" else "auto")
    proc = subprocess.run(cmd, text=True, capture_output=True, timeout=30)
    out = botfather_redact_tokens(proc.stdout.strip())
    if proc.returncode != 0 and remote == "auto":
        proc = subprocess.run(_botfather_cli_command(args, remote="auto"), text=True, capture_output=True, timeout=30)
        out = botfather_redact_tokens(proc.stdout.strip())
    if proc.returncode != 0:
        raise RuntimeError(botfather_redact_tokens(proc.stderr.strip() or out))
    try:
        return json.loads(out)
    except Exception:
        return out


def botfather_cli_send(text: str, remote: str = "auto") -> str:
    """Send one explicit message to @BotFather via Telegram CLI.

    Only call this after Kosta has asked for the current BotFather action.
    """
    args = ["send", "@BotFather", text]
    cmd = _botfather_cli_command(args, remote="never" if remote == "never" else "auto")
    proc = subprocess.run(cmd, text=True, capture_output=True, timeout=30)
    out = botfather_redact_tokens(proc.stdout.strip())
    if proc.returncode != 0 and remote == "auto":
        proc = subprocess.run(_botfather_cli_command(args, remote="auto"), text=True, capture_output=True, timeout=30)
        out = botfather_redact_tokens(proc.stdout.strip())
    if proc.returncode != 0:
        raise RuntimeError(botfather_redact_tokens(proc.stderr.strip() or out))
    return out


def botfather_roundtrip(text: str, limit: int = 8, delay: float = 2.0, remote: str = "auto") -> list[dict] | str:
    """Send a BotFather command, wait briefly, then return recent redacted messages."""
    botfather_cli_send(text, remote=remote)
    time.sleep(delay)
    return botfather_cli_messages(limit=limit, remote=remote)


# ---------------------------------------------------------------------------
# AI Chat Browser Helpers — automate ChatGPT, Claude, Grok, Gemini
# ---------------------------------------------------------------------------

# Site configuration: URLs, selectors, timing
_AI_CHAT_SITES = {
    "chatgpt": {
        "home": "https://chatgpt.com",
        "new_chat": "https://chatgpt.com/",
        "input_focus_js": 'document.querySelector("#prompt-textarea")?.focus()',
        "send_key": "Enter",
        "streaming_check_js": '!!document.querySelector(\'button[data-testid="stop-button"]\')',
        "last_response_js": """
            (() => {
                var msgs = document.querySelectorAll('[data-message-author-role="assistant"]');
                if (!msgs.length) return null;
                var last = msgs[msgs.length - 1];
                return last.querySelector('.markdown')?.innerText?.trim() || last.innerText?.trim();
            })()
        """,
        "conversations_js": """
            Array.from(document.querySelectorAll('nav a')).filter(
                a => a.href && a.href.includes('/c/')
            ).map(a => ({
                title: (a.innerText || '').trim().slice(0, 100),
                url: a.href
            }))
        """,
        "hydration_wait": 3,
    },
    "grok": {
        "home": "https://grok.com",
        "new_chat": "https://grok.com/",
        "input_focus_js": 'document.querySelector(\'textarea[placeholder="What do you want to know?"]\')?.focus()',
        "send_key": "Enter",
        "streaming_check_js": '!!document.querySelector(\'button[aria-label="Stop"]\')',
        "last_response_js": """
            (() => {
                var els = document.querySelectorAll('.markdown, .message-content, .response-text');
                if (!els.length) return null;
                return els[els.length - 1]?.innerText?.trim();
            })()
        """,
        "conversations_js": None,  # Grok uses /history page
        "hydration_wait": 3,
    },
    "gemini": {
        "home": "https://gemini.google.com/app",
        "new_chat": "https://gemini.google.com/app",
        "input_focus_js": 'document.querySelector(\'div[contenteditable="true"]\')?.focus()',
        "send_key": "Enter",
        "streaming_check_js": '!!document.querySelector(\'button[aria-label="Stop"]\')',
        "last_response_js": """
            (() => {
                var r = document.querySelectorAll('model-response');
                if (!r.length) return null;
                return r[r.length - 1]?.innerText?.trim();
            })()
        """,
        "conversations_js": None,
        "hydration_wait": 3,
    },
    "claude": {
        "home": "https://claude.ai",
        "new_chat": "https://claude.ai/new",
        "input_focus_js": 'document.querySelector(\'div.ProseMirror[contenteditable="true"]\')?.focus()',
        "send_key": "Enter",
        "streaming_check_js": '!!document.querySelector(\'button[aria-label="Stop"]\')',
        "last_response_js": """
            (() => {
                var turns = document.querySelectorAll('[data-is-streaming], .font-claude-message');
                if (!turns.length) return null;
                return turns[turns.length - 1]?.innerText?.trim();
            })()
        """,
        "conversations_js": None,
        "hydration_wait": 3,
    },
}


def _get_helpers():
    """Import browser-harness helpers (available when running via browser-harness -c).
    
    browser-harness injects helper functions (goto_url, js, page_info, etc.)
    into the global scope of exec'd code. When this module is imported from
    within that context, we reach back through the call stack to find them.
    """
    import sys
    import inspect

    # Check if helpers module was already loaded
    if "helpers" in sys.modules:
        return sys.modules["helpers"]

    # Walk the call stack to find the browser-harness globals
    for frame_info in inspect.stack():
        frame_globals = frame_info.frame.f_globals
        if "goto_url" in frame_globals and "js" in frame_globals:
            # Build a namespace-like wrapper from the caller's globals
            class _HelperWrapper:
                pass
            wrapper = _HelperWrapper()
            helper_names = (
                "goto_url", "new_tab", "switch_tab", "page_info", "js",
                "scroll", "click_at_xy", "type_text", "wait", "wait_for_load",
                "capture_screenshot", "press_key", "close_tab", "cdp",
                "ensure_real_tab", "list_tabs", "current_tab",
            )
            for name in helper_names:
                if name in frame_globals:
                    setattr(wrapper, name, frame_globals[name])
            return wrapper

    raise RuntimeError(
        "browser-harness helpers not found. This function must run via "
        "'browser-harness -c' or with helpers pre-loaded in the global scope."
    )


def ai_chat_send(site: str, prompt: str, model: str | None = None, timeout: int = 120) -> str | None:
    """Send a prompt to an AI chat site and return the response text.

    Args:
        site: One of 'chatgpt', 'grok', 'gemini', 'claude'.
        prompt: The text prompt to send.
        model: Optional model name to select before sending.
        timeout: Max seconds to wait for response completion.

    Returns:
        The assistant's response text, or None if extraction fails.
    """
    h = _get_helpers()
    cfg = _AI_CHAT_SITES.get(site)
    if not cfg:
        raise ValueError(f"Unknown site: {site}. Choose from: {list(_AI_CHAT_SITES.keys())}")

    # Navigate
    h.new_tab(cfg["new_chat"])
    h.wait_for_load()
    h.wait(cfg["hydration_wait"])

    # Focus input and type
    h.js(cfg["input_focus_js"])
    h.wait(0.3)
    h.type_text(prompt)
    h.wait(0.3)

    # Send
    h.press_key(cfg["send_key"])

    # Wait for streaming to complete
    return ai_chat_wait_for_response(site, timeout=timeout)


def ai_chat_wait_for_response(site: str, timeout: int = 120) -> str | None:
    """Poll until the AI chat site finishes streaming, then extract the last response.

    Args:
        site: One of 'chatgpt', 'grok', 'gemini', 'claude'.
        timeout: Max seconds to wait.

    Returns:
        The last assistant response text, or None.
    """
    h = _get_helpers()
    cfg = _AI_CHAT_SITES.get(site)
    if not cfg:
        raise ValueError(f"Unknown site: {site}")

    # Wait for initial streaming to appear (up to 10s)
    started = False
    for _ in range(10):
        if h.js(cfg["streaming_check_js"]):
            started = True
            break
        h.wait(1)

    # If streaming never started, the response may have been instant or failed
    if not started:
        h.wait(3)  # Grace period for instant responses

    # Wait for streaming to finish
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not h.js(cfg["streaming_check_js"]):
            break
        h.wait(2)

    # Extract the response
    h.wait(1)  # Small settle after streaming ends
    return h.js(cfg["last_response_js"])


def ai_chat_list_conversations(site: str) -> list[dict]:
    """List recent conversations from the AI chat site sidebar.

    Args:
        site: One of 'chatgpt', 'grok', 'gemini', 'claude'.

    Returns:
        List of dicts with 'title' and 'url' keys.
    """
    h = _get_helpers()
    cfg = _AI_CHAT_SITES.get(site)
    if not cfg:
        raise ValueError(f"Unknown site: {site}")

    if not cfg["conversations_js"]:
        return []  # Site doesn't support sidebar extraction yet

    return h.js(cfg["conversations_js"]) or []


def ai_chat_extract_response(site: str) -> str | None:
    """Extract the last assistant response from the current page without waiting.

    Args:
        site: One of 'chatgpt', 'grok', 'gemini', 'claude'.

    Returns:
        The last assistant response text, or None.
    """
    h = _get_helpers()
    cfg = _AI_CHAT_SITES.get(site)
    if not cfg:
        raise ValueError(f"Unknown site: {site}")
    return h.js(cfg["last_response_js"])


# ---------------------------------------------------------------------------
# Reddit Helpers — scraping posts and comments
# ---------------------------------------------------------------------------

_REDDIT_EXTRACT_POST_JS = r"""
(() => {
  const postEl = document.querySelector('shreddit-post');
  if (!postEl) return null;
  const title = (postEl.querySelector('h1, [slot="title"]') || {}).innerText?.trim() || '';
  const bodyEl = postEl.querySelector('[slot="text-body"] .md, [slot="text-body"]');
  const body = bodyEl ? bodyEl.innerText.trim() : '';
  const author = (postEl.querySelector('[slot="authorName"] a, a[data-testid="post_author_link"]') || {}).innerText?.trim() || '';
  const scoreEl = postEl.querySelector('faceplate-number');
  const score = scoreEl ? scoreEl.getAttribute('number') || scoreEl.innerText : '';
  const comments = [];
  for (const c of document.querySelectorAll('shreddit-comment[depth="0"]')) {
    const cBody = c.querySelector('[slot="comment"] .md, [slot="comment"]');
    const text = cBody ? cBody.innerText.trim() : '';
    if (!text) continue;
    comments.push({ author: c.getAttribute('author') || '', score: c.getAttribute('score') || '', body: text });
    if (comments.length >= 10) break;
  }
  const subM = location.pathname.match(/^\/r\/([^/]+)/);
  return { subreddit: subM ? subM[1] : '', title, author, score, body, comments, url: location.href };
})()
"""


def reddit_read_post(url: str, max_comments: int = 10, scroll_count: int = 2) -> dict | None:
    """Open a Reddit post and extract title, body, score, and top comments.

    Uses browser-harness on real Chrome (logged-in session). Falls back to
    JSON API for public posts if the browser is blocked.

    Args:
        url: Full Reddit post URL (any format including /s/ short links).
        max_comments: Max top-level comments to extract (default 10).
        scroll_count: Number of scroll-down passes to trigger lazy-loading.

    Returns:
        Dict with subreddit, title, author, score, body, comments, url.
        None if extraction fails.
    """
    h = _get_helpers()
    h.new_tab(url)
    h.wait_for_load()
    h.wait(3.0)

    # Resolve short links and scroll for lazy-loaded comments
    for _ in range(scroll_count):
        h.scroll(500, 500, dy=2000)
        h.wait(1.0)

    return h.js(_REDDIT_EXTRACT_POST_JS)


def reddit_read_post_json(url: str) -> dict | None:
    """Fetch a public Reddit post via the JSON API (no browser needed).

    Args:
        url: Full Reddit post URL (not short links).

    Returns:
        Dict with title, selftext, author, score, num_comments, comments list.
    """
    import json as _json
    clean = url.rstrip("/")
    json_url = clean + ".json"

    h = _get_helpers()
    raw = h.http_get(json_url, headers={"User-Agent": "Mozilla/5.0"})
    if not raw:
        return None
    data = _json.loads(raw)
    post = data[0]["data"]["children"][0]["data"]
    comments_data = data[1]["data"]["children"]

    comments = []
    for c in comments_data:
        if c["kind"] != "t1":
            continue
        d = c["data"]
        comments.append({
            "author": d.get("author", ""),
            "score": d.get("score", 0),
            "body": d.get("body", ""),
        })
        if len(comments) >= 10:
            break

    return {
        "subreddit": post.get("subreddit", ""),
        "title": post.get("title", ""),
        "author": post.get("author", ""),
        "score": post.get("score", 0),
        "body": post.get("selftext", ""),
        "num_comments": post.get("num_comments", 0),
        "comments": comments,
        "url": "https://reddit.com" + post.get("permalink", ""),
    }


# ---------------------------------------------------------------------------
# Amazon Helpers — product search and detail extraction
# ---------------------------------------------------------------------------

_AMAZON_SEARCH_EXTRACT_JS = r"""
Array.from(document.querySelectorAll('[data-component-type="s-search-result"]')).map(el => ({
  asin: el.getAttribute('data-asin'),
  title: el.querySelector('h2 span')?.innerText?.trim(),
  price: el.querySelector('.a-price .a-offscreen')?.innerText,
  rating: el.querySelector('[aria-label*="out of 5 stars"]')?.getAttribute('aria-label')?.split(' ')[0],
  reviews: el.querySelector('[aria-label*="ratings"]')?.getAttribute('aria-label'),
  is_sponsored: !!el.querySelector('.puis-sponsored-label-text'),
  url: el.querySelector('h2 a')?.href
})).filter(r => r.asin)
"""

_AMAZON_DETAIL_EXTRACT_JS = r"""
({
  title: document.querySelector('#productTitle')?.innerText?.trim(),
  price: (function() {
    var whole = document.querySelector('.a-price-whole')?.innerText?.replace(/[\n.]/g,'');
    var frac  = document.querySelector('.a-price-fraction')?.innerText;
    return (whole && frac) ? '$' + whole + '.' + frac
         : document.querySelector('.a-price .a-offscreen')?.innerText || null;
  })(),
  rating: document.querySelector('#acrPopover')?.getAttribute('title'),
  review_count: document.querySelector('#acrCustomerReviewText')?.innerText,
  availability: document.querySelector('#availability span')?.innerText?.trim(),
  brand: document.querySelector('#bylineInfo')?.innerText?.trim(),
  asin: document.querySelector('input[name="ASIN"]')?.value,
  bullet_points: Array.from(document.querySelectorAll('#feature-bullets li span.a-list-item'))
                     .map(e => e.innerText?.trim()).filter(t => t)
})
"""

_AMAZON_CAPTCHA_CHECK_JS = r"""
(() => {
  var text = document.body.innerText.slice(0,500).toLowerCase();
  return text.includes('captcha') || text.includes('enter the characters')
      || text.includes('sorry, we just need to make sure');
})()
"""


def amazon_search(query: str, page: int = 1) -> list[dict]:
    """Search Amazon and return product results.

    Args:
        query: Search query string.
        page: Page number (default 1).

    Returns:
        List of dicts with asin, title, price, rating, reviews, url.
    """
    h = _get_helpers()
    url = f"https://www.amazon.com/s?k={query.replace(' ', '+')}&page={page}"
    h.new_tab(url)
    h.wait_for_load()
    h.wait(2.0)

    if h.js(_AMAZON_CAPTCHA_CHECK_JS):
        raise RuntimeError("Amazon CAPTCHA detected — stop and notify user")

    return h.js(_AMAZON_SEARCH_EXTRACT_JS) or []


def amazon_product_detail(asin_or_url: str) -> dict | None:
    """Extract product detail from an ASIN or product URL.

    Args:
        asin_or_url: Either a 10-char ASIN or full Amazon product URL.

    Returns:
        Dict with title, price, rating, review_count, availability, brand, asin, bullet_points.
    """
    h = _get_helpers()
    if len(asin_or_url) == 10 and asin_or_url.isalnum():
        url = f"https://www.amazon.com/dp/{asin_or_url}"
    else:
        url = asin_or_url

    h.new_tab(url)
    h.wait_for_load()
    h.wait(2.0)
    return h.js(_AMAZON_DETAIL_EXTRACT_JS)


# ---------------------------------------------------------------------------
# Instagram Helpers — profile, feed, and DM extraction
# ---------------------------------------------------------------------------

_INSTAGRAM_PROFILE_EXTRACT_JS = r"""
(() => {
  const username = location.pathname.split('/').filter(Boolean)[0] || '';
  const displayName = document.querySelector('header h2, header section h2')?.textContent?.trim() || '';
  const bioEl = document.querySelector('header section div span[dir="auto"]');
  const bio = bioEl?.textContent?.trim() || '';
  const statsBar = document.querySelectorAll('header li');
  let posts = '', followers = '', following = '';
  for (const li of statsBar) {
    const text = li.textContent.toLowerCase();
    if (text.includes('post')) posts = li.textContent.trim();
    if (text.includes('follower')) followers = li.textContent.trim();
    if (text.includes('following')) following = li.textContent.trim();
  }
  const avatar = document.querySelector('header img')?.src || '';
  const followBtn = document.querySelector('header button');
  return { username, displayName, bio, posts, followers, following, avatar, followState: followBtn?.textContent?.trim() || '' };
})()
"""

_INSTAGRAM_FEED_EXTRACT_JS = r"""
(() => {
  const posts = [];
  const articles = document.querySelectorAll('article');
  for (const article of articles) {
    const userLink = article.querySelector('header a[href^="/"]');
    const username = userLink?.textContent?.trim() || '';
    const timeEl = article.querySelector('time');
    const timestamp = timeEl?.getAttribute('datetime') || '';
    const caption = article.querySelector('h1, div[role="button"] span[dir="auto"]')?.textContent?.trim() || '';
    const liked = !!article.querySelector('svg[aria-label="Unlike"]');
    posts.push({ username, timestamp, caption, liked });
    if (posts.length >= 10) break;
  }
  return posts;
})()
"""

_INSTAGRAM_AUTH_CHECK_JS = r"""
(() => {
  const loginForm = !!document.querySelector('form[id="loginForm"], input[name="username"]');
  if (loginForm) return { authenticated: false };
  const nav = !!document.querySelector('[role="navigation"], nav');
  return { authenticated: nav };
})()
"""


def instagram_check_auth() -> bool:
    """Check if Instagram has an active logged-in session."""
    h = _get_helpers()
    h.new_tab("https://www.instagram.com/")
    h.wait_for_load()
    h.wait(3.0)
    state = h.js(_INSTAGRAM_AUTH_CHECK_JS)
    return state.get("authenticated", False) if state else False


def instagram_profile(username: str) -> dict | None:
    """Extract public profile data for an Instagram user.

    Args:
        username: Instagram username (no @).

    Returns:
        Dict with username, displayName, bio, posts, followers, following, avatar, followState.
    """
    h = _get_helpers()
    h.new_tab(f"https://www.instagram.com/{username}/")
    h.wait_for_load()
    h.wait(3.0)
    return h.js(_INSTAGRAM_PROFILE_EXTRACT_JS)


def instagram_feed_posts(scroll_count: int = 3) -> list[dict]:
    """Extract posts from the Instagram home feed.

    Args:
        scroll_count: Number of scroll passes to load more posts.

    Returns:
        List of dicts with username, timestamp, caption, liked.
    """
    h = _get_helpers()
    h.new_tab("https://www.instagram.com/")
    h.wait_for_load()
    h.wait(3.0)

    all_posts = []
    for _ in range(scroll_count):
        batch = h.js(_INSTAGRAM_FEED_EXTRACT_JS) or []
        all_posts.extend(batch)
        h.scroll(500, 500, dy=1500)
        h.wait(2.0)
    return all_posts


# ---------------------------------------------------------------------------
# Discord Helpers — channels, messages, servers
# ---------------------------------------------------------------------------

_DISCORD_MESSAGES_EXTRACT_JS = r"""
(() => {
  const messages = [];
  const els = document.querySelectorAll('[id^="chat-messages-"]');
  for (const el of els) {
    const content = el.querySelector('[class*="messageContent_"], [class*="markup_"]');
    const author = el.querySelector('[class*="username_"]');
    const time = el.querySelector('time');
    messages.push({
      id: el.id,
      author: author?.textContent?.trim() || '',
      content: content?.innerText?.trim() || '',
      timestamp: time?.getAttribute('datetime') || ''
    });
  }
  return messages;
})()
"""

_DISCORD_SERVER_LIST_JS = r"""
(() => {
  const items = document.querySelectorAll('[class*="guilds_"] [data-dnd-name], [class*="guilds_"] [class*="listItem_"] a');
  return Array.from(items).map(el => {
    const name = el.closest('[data-dnd-name]')?.getAttribute('data-dnd-name')
              || el.querySelector('img')?.getAttribute('alt') || '';
    return { name, url: el.href || '' };
  }).filter(g => g.url);
})()
"""

_DISCORD_AUTH_CHECK_JS = r"""
(() => {
  const loginForm = !!document.querySelector('input[name="email"]');
  if (loginForm) return { authenticated: false };
  const chat = !!document.querySelector('[class*="chatContent_"], [class*="sidebar_"]');
  return { authenticated: chat };
})()
"""


def discord_check_auth() -> bool:
    """Check if Discord has an active logged-in session."""
    h = _get_helpers()
    h.new_tab("https://discord.com/channels/@me")
    h.wait_for_load()
    h.wait(3.0)
    state = h.js(_DISCORD_AUTH_CHECK_JS)
    return state.get("authenticated", False) if state else False


def discord_read_channel(server_id: str, channel_id: str, scroll_count: int = 2) -> list[dict]:
    """Read messages from a Discord channel.

    Args:
        server_id: Discord server/guild ID (use @me for DMs).
        channel_id: Channel ID.
        scroll_count: Number of upward scroll passes to load older messages.

    Returns:
        List of dicts with id, author, content, timestamp.
    """
    h = _get_helpers()
    url = f"https://discord.com/channels/{server_id}/{channel_id}"
    h.new_tab(url)
    h.wait_for_load()
    h.wait(3.0)

    for _ in range(scroll_count):
        h.scroll(500, 300, dy=-2000)
        h.wait(1.5)

    return h.js(_DISCORD_MESSAGES_EXTRACT_JS) or []


def discord_list_servers() -> list[dict]:
    """List servers/guilds in the sidebar.

    Returns:
        List of dicts with name and url.
    """
    h = _get_helpers()
    return h.js(_DISCORD_SERVER_LIST_JS) or []


# ---------------------------------------------------------------------------
# Telegram Web Helpers — safe first-party-style Telegram Web automation
# ---------------------------------------------------------------------------

_TELEGRAM_URL = "https://web.telegram.org/a/"

_TELEGRAM_STATE_JS = r"""
(() => {
  const text = (el) => (el?.innerText || el?.textContent || el?.value || '').trim();
  const qs = (sel, root=document) => Array.from(root.querySelectorAll(sel));
  const visible = (el) => !!el && !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
  const first = (sels) => {
    for (const sel of sels) {
      const el = document.querySelector(sel);
      if (visible(el)) return sel;
    }
    return null;
  };
  const buttons = qs('button, [role="button"]').slice(0, 80).map((b, i) => ({
    i, text: text(b).slice(0, 80), aria: b.getAttribute('aria-label') || '', title: b.title || '',
    classes: (b.className || '').toString().slice(0, 80)
  }));
  const chats = qs('[class*="chat-item"], .chat-list-item').slice(0, 40).map((item, i) => ({
    i,
    title: text(item.querySelector('[class*="title"], .fullName, h3, h4')).slice(0, 120),
    subtitle: text(item.querySelector('[class*="subtitle"], [class*="lastMessage"], .last-message')).slice(0, 160),
    unread: text(item.querySelector('[class*="badge"], .unread-count')) || '0',
    active: item.className?.toString().includes('selected') || item.className?.toString().includes('active')
  }));
  const messages = qs('[class*="message-content"], .message, [data-message-id]').slice(-60).map((el, i) => ({
    i,
    text: text(el.querySelector('[class*="text-content"], .text-content') || el).slice(0, 2000),
    sender: text(el.querySelector('[class*="sender-name"], .sender-title')).slice(0, 120),
    outgoing: !!el.closest('[class*="message-out"], [class*="is-out"], .own')
  })).filter(m => m.text || m.sender);
  return {
    url: location.href,
    title: document.title,
    authenticated: !!document.querySelector('#LeftColumn, [class*="chat-list"], #telegram-search-input'),
    login_page: !!document.querySelector('.qr-login, [class*="qrLogin"], #auth-qr-form, .auth-form.qr, #sign-in-phone-number, input[type="tel"]') || /Log in to Telegram by QR Code/i.test(document.body.innerText || ''),
    selectors: {
      search: first(['#telegram-search-input', 'input[placeholder*="Search"]', '[contenteditable="true"][aria-label*="Search"]']),
      compose: first(['#editable-message-text', '[contenteditable="true"][class*="input-message"]', '.input-message-input', '#RightColumn div[contenteditable="true"]']),
      left: first(['#LeftColumn', '[class*="left-column"]']),
      right: first(['#RightColumn', '[class*="right-column"]'])
    },
    current_chat: text(document.querySelector('#RightColumn header [class*="title"], #RightColumn .ChatInfo .title, header h3, header h4')).slice(0, 160),
    chats, messages, buttons
  };
})()
"""

_TELEGRAM_CLICK_TEXT_JS = r"""
((needle) => {
  const norm = s => (s || '').replace(/\s+/g, ' ').trim().toLowerCase();
  const n = norm(needle);
  const candidates = Array.from(document.querySelectorAll('button, [role="button"], [class*="chat-item"], .MenuItem, a'));
  const el = candidates.find(e => norm(e.innerText || e.textContent || e.getAttribute('aria-label') || e.title).includes(n));
  if (!el) return false;
  el.click();
  return true;
})
"""

_TELEGRAM_SET_COMPOSE_JS = r"""
((text) => {
  const sels = ['#editable-message-text', '[contenteditable="true"][class*="input-message"]', '.input-message-input', '#RightColumn div[contenteditable="true"]'];
  let el = null;
  for (const sel of sels) { el = document.querySelector(sel); if (el) break; }
  if (!el) return {ok:false, reason:'compose_not_found'};
  el.focus();
  document.execCommand('selectAll', false, null);
  document.execCommand('insertText', false, text);
  el.dispatchEvent(new InputEvent('input', {bubbles:true, inputType:'insertText', data:text}));
  return {ok:true, text:(el.innerText || el.textContent || '').trim()};
})
"""


def telegram_open(reuse: bool = True, wait_seconds: float = 5.0) -> dict:
    """Open Telegram Web and return a compact state snapshot. Login/QR/2FA is never automated."""
    h = _get_helpers()
    if reuse:
        try:
            h.ensure_real_tab()
            h.goto_url(_TELEGRAM_URL)
        except Exception:
            h.new_tab(_TELEGRAM_URL)
    else:
        h.new_tab(_TELEGRAM_URL)
    h.wait_for_load()
    h.wait(wait_seconds)
    return h.js(_TELEGRAM_STATE_JS) or {}


def telegram_state() -> dict:
    """Return current Telegram Web state without navigating."""
    return _get_helpers().js(_TELEGRAM_STATE_JS) or {}


def telegram_require_auth() -> dict:
    """Open Telegram Web and raise if the current profile is not logged in."""
    state = telegram_open()
    if not state.get('authenticated'):
        raise RuntimeError('Telegram Web is not authenticated; ask Kosta to scan QR / approve login first.')
    return state


def telegram_click_text(label: str, wait_seconds: float = 1.0) -> bool:
    """Click the first visible Telegram control containing label text."""
    h = _get_helpers()
    ok = bool(h.js(_TELEGRAM_CLICK_TEXT_JS + f"({json.dumps(label)})"))
    if ok:
        h.wait(wait_seconds)
    return ok


def telegram_search(query: str, wait_seconds: float = 2.0) -> dict:
    """Focus global search, type a query, and return compact result state."""
    h = _get_helpers()
    telegram_require_auth()
    found = h.js(r"""
(() => {
  const sels = ['#telegram-search-input', 'input[placeholder*="Search"]', '[contenteditable="true"][aria-label*="Search"]'];
  const el = sels.map(s => document.querySelector(s)).find(Boolean);
  if (!el) return false;
  el.focus();
  if ('value' in el) { el.value = ''; el.dispatchEvent(new Event('input', {bubbles:true})); }
  else { document.execCommand('selectAll', false, null); document.execCommand('delete', false, null); }
  return true;
})()
""")
    if not found:
        raise RuntimeError('Telegram search input not found')
    h.type_text(query)
    h.wait(wait_seconds)
    return telegram_state()


def telegram_open_chat(query: str, result_index: int = 0, wait_seconds: float = 2.5) -> dict:
    """Search for a chat/channel/group and open one result by zero-based index."""
    h = _get_helpers()
    telegram_search(query)
    ok = h.js(r"""
((idx) => {
  const items = Array.from(document.querySelectorAll('[class*="chat-item"], .chat-list-item'));
  const el = items[idx];
  if (!el) return false;
  el.click();
  return true;
})
""" + f"({int(result_index)})")
    if not ok:
        raise RuntimeError(f'No Telegram search result at index {result_index}')
    h.wait(wait_seconds)
    return telegram_state()


def telegram_messages(query: str | None = None, count: int = 30) -> list[dict]:
    """Read recent messages from current chat, or open query first."""
    if query:
        telegram_open_chat(query)
    msgs = telegram_state().get('messages') or []
    return msgs[-count:]


def telegram_draft_message(chat_query: str, text: str, result_index: int = 0) -> dict:
    """Open a chat and place text in compose WITHOUT sending."""
    h = _get_helpers()
    state = telegram_open_chat(chat_query, result_index=result_index)
    result = h.js(_TELEGRAM_SET_COMPOSE_JS + f"({json.dumps(text)})")
    h.wait(0.5)
    after = telegram_state()
    return {'chat': after.get('current_chat') or state.get('current_chat'), 'draft': result, 'authenticated': after.get('authenticated')}


def telegram_send_current_draft(confirm: bool = False) -> dict:
    """Send the currently drafted message only when confirm=True and Kosta asked for that send."""
    if not confirm:
        raise RuntimeError('Refusing to send Telegram message without confirm=True and explicit user authorization.')
    h = _get_helpers()
    before = telegram_state()
    h.press_key('Enter')
    h.wait(1.5)
    after = telegram_state()
    return {'before_count': len(before.get('messages') or []), 'after_count': len(after.get('messages') or []), 'current_chat': after.get('current_chat')}


def telegram_unread_chats() -> list[dict]:
    """Return chats with visible unread badges from the current chat list."""
    state = telegram_require_auth()
    return [c for c in state.get('chats', []) if str(c.get('unread') or '0') not in ('', '0')]


def telegram_new_menu_action(action_label: str, title: str | None = None, dry_run: bool = True) -> dict:
    """Start a New Group/Channel/etc. flow from Telegram's main menu.

    dry_run=True stops after opening/identifying the menu path. Use only with an explicit
    current user request before dry_run=False because creating groups/channels/forums is
    account-visible.
    """
    h = _get_helpers()
    telegram_require_auth()
    menu_opened = telegram_click_text('Menu') or telegram_click_text('Open menu') or h.js("document.querySelector('#LeftColumn button, button[aria-label*=Menu], .Button[aria-label*=Menu]')?.click() || false")
    h.wait(0.8)
    available = telegram_state().get('buttons', [])
    if dry_run:
        return {'dry_run': True, 'menu_opened': bool(menu_opened), 'available_buttons': available[:30], 'requested': action_label, 'title': title}
    if not telegram_click_text(action_label, wait_seconds=1.5):
        raise RuntimeError(f'Could not find Telegram menu action: {action_label}')
    if title:
        h.type_text(title)
    return telegram_state()


def telegram_command_center_setup_plan(
    group_title: str | None = None,
    bot_handles: list[str] | None = None,
    smoke_thread: str = 'Smoke',
    command_bot: str | None = None,
) -> dict:
    """Return a no-send/no-permission-change plan for Telegram command-center setup.

    This is the safe dry-run planner: it verifies Telegram Web auth/readiness and returns
    the shortest account-visible sequence with proof/failure expectations. It does not
    create groups, add members, promote admins, enable topics, or send messages.
    """
    state = telegram_require_auth()
    bots = [b if b.startswith('@') else f'@{b}' for b in (bot_handles or [])]
    target_bot = command_bot or (bots[0] if bots else '@Bot')
    plan = [
        {
            'step': 'verify_auth',
            'best_tool': 'telegram_open(wait_seconds=0.5)',
            'expected_proof': 'authenticated true with #LeftColumn/search selectors',
            'common_failure': 'QR/login page or stale CDP listener',
            'account_visible': False,
        },
        {
            'step': 'create_group',
            'best_tool': "telegram_new_menu_action('New Group', dry_run=False) after explicit authorization",
            'expected_proof': 'new group header/title visible',
            'common_failure': 'menu/contact selectors drift or Telegram confirmation dialog',
            'account_visible': True,
        },
        {
            'step': 'enable_topics',
            'best_tool': 'Telegram Web group info/settings DOM script with coordinate fallback',
            'expected_proof': 'Topics/Forum toggle enabled and topic controls visible',
            'common_failure': 'not owner/admin, toggle below fold, or UI label drift',
            'account_visible': True,
        },
        {
            'step': 'add_bots',
            'best_tool': 'Telegram Web add-members/search flow',
            'expected_proof': 'each bot appears in member list',
            'common_failure': 'wrong similarly named bot or privacy/confirmation dialog',
            'account_visible': True,
        },
        {
            'step': 'promote_bots_manage_topics',
            'best_tool': 'Telegram Web administrators UI; verify Manage Topics checked',
            'expected_proof': 'bot listed as admin with Manage Topics permission',
            'common_failure': 'checkbox hidden below fold, label drift, or insufficient rights',
            'account_visible': True,
        },
        {
            'step': 'send_profile_command',
            'best_tool': f"telegram_draft_message(group, '/profile{target_bot}') then telegram_send_current_draft(confirm=True)",
            'expected_proof': 'message count increases and bot response appears',
            'common_failure': 'send correctly refuses without confirm=True',
            'account_visible': True,
        },
        {
            'step': 'send_smoke_thread_command',
            'best_tool': f"telegram_draft_message(group, '/newthread{target_bot} {smoke_thread}') then telegram_send_current_draft(confirm=True)",
            'expected_proof': f"new topic/thread named {smoke_thread!r} or bot confirmation",
            'common_failure': 'topics disabled or bot lacks Manage Topics/admin',
            'account_visible': True,
        },
    ]
    return {
        'dry_run': True,
        'authenticated': bool(state.get('authenticated')),
        'current_chat': state.get('current_chat'),
        'group_title': group_title,
        'bot_handles': bots,
        'smoke_thread': smoke_thread,
        'requires_explicit_authorization_before_execution': True,
        'safe_next_helper': 'telegram_new_menu_action(..., dry_run=True)',
        'plan': plan,
    }

# ---------------------------------------------------------------------------
# Docs Site Helpers — search, navigate, extract from developer documentation
# ---------------------------------------------------------------------------

_DOCS_SITES = {
    "claude-code": {
        "base": "https://code.claude.com",
        "search_url": "https://code.claude.com/search?q={query}",
        "content_selector": "article, main, .markdown, [class*=prose]",
    },
    "claude-api": {
        "base": "https://docs.anthropic.com",
        "search_url": "https://docs.anthropic.com/search?q={query}",
        "content_selector": "article, main, .markdown, [class*=prose]",
    },
    "openai": {
        "base": "https://developers.openai.com",
        "search_url": "https://developers.openai.com/search?q={query}",
        "content_selector": "article, main, .markdown, [class*=prose]",
    },
    "mcp": {
        "base": "https://modelcontextprotocol.io",
        "search_url": "https://modelcontextprotocol.io/search?q={query}",
        "content_selector": "article, main, .markdown, [class*=prose]",
    },
    "z-ai": {
        "base": "https://docs.z.ai",
        "search_url": "https://docs.z.ai/search?q={query}",
        "content_selector": "article, main, .markdown, [class*=prose]",
    },
    "google-ai": {
        "base": "https://ai.google.dev",
        "search_url": "https://ai.google.dev/search?q={query}",
        "content_selector": "article, main, .markdown, [class*=prose]",
    },
    "forgecode": {
        "base": "https://forgecode.dev",
        "search_url": "https://forgecode.dev/search?q={query}",
        "content_selector": "article, main, .markdown, [class*=prose]",
    },
    "craft-agents": {
        "base": "https://agents.craft.do",
        "search_url": "https://agents.craft.do/search?q={query}",
        "content_selector": "article, main, .markdown, [class*=prose]",
    },
    "hermes": {
        "base": "https://hermes-agent.nousresearch.com/docs",
        "search_url": "https://hermes-agent.nousresearch.com/docs/search?q={query}",
        "content_selector": "article, main, .markdown, [class*=prose]",
    },
}


def docs_navigate(site: str, path: str = "") -> str | None:
    """Navigate to a docs site and extract the page content.

    Args:
        site: One of the keys in _DOCS_SITES.
        path: Optional path to append to the base URL.

    Returns:
        The page text content, or None.
    """
    h = _get_helpers()
    cfg = _DOCS_SITES.get(site)
    if not cfg:
        raise ValueError(f"Unknown docs site: {site}. Choose from: {list(_DOCS_SITES.keys())}")

    url = cfg["base"] + path
    h.new_tab(url)
    h.wait_for_load()
    h.wait(3)

    sel = cfg["content_selector"]
    return h.js(f"""
        (() => {{
            var el = document.querySelector('{sel}');
            return el ? el.innerText?.trim() : document.body.innerText?.trim()?.slice(0, 10000);
        }})()
    """)


def docs_search(site: str, query: str) -> list[dict]:
    """Search a docs site using its built-in search.

    Args:
        site: One of the keys in _DOCS_SITES.
        query: The search query.

    Returns:
        List of dicts with 'title', 'url', and 'snippet' keys.
    """
    h = _get_helpers()
    cfg = _DOCS_SITES.get(site)
    if not cfg:
        raise ValueError(f"Unknown docs site: {site}")

    url = cfg["search_url"].format(query=query.replace(" ", "+"))
    h.new_tab(url)
    h.wait_for_load()
    h.wait(3)

    return h.js("""
        (() => {
            // Common docs search result patterns
            var results = [];
            // Algolia DocSearch
            var algolia = document.querySelectorAll('.DocSearch-Hit, [class*=algolia] a, .search-result');
            for (var i = 0; i < algolia.length && i < 10; i++) {
                var a = algolia[i].closest('a') || algolia[i].querySelector('a') || algolia[i];
                results.push({
                    title: (a.innerText || '').trim().slice(0, 100),
                    url: a.href || a.getAttribute('href') || '',
                    snippet: ''
                });
            }
            // Generic search results
            if (results.length === 0) {
                var links = document.querySelectorAll('a[href]');
                for (var i = 0; i < links.length && results.length < 10; i++) {
                    var a = links[i];
                    var text = (a.innerText || '').trim();
                    if (text.length > 5 && text.length < 200) {
                        results.push({title: text.slice(0, 100), url: a.href, snippet: ''});
                    }
                }
            }
            return results;
        })()
    """) or []


def docs_extract_code(site: str) -> list[dict]:
    """Extract all code blocks from the current docs page.

    Returns:
        List of dicts with 'language' and 'code' keys.
    """
    h = _get_helpers()
    return h.js("""
        (() => {
            var blocks = [];
            // <pre><code> pattern
            var preBlocks = document.querySelectorAll('pre code');
            for (var i = 0; i < preBlocks.length; i++) {
                var el = preBlocks[i];
                var lang = (el.className || '').replace(/language-/, '').replace(/hljs /, '').trim();
                blocks.push({language: lang, code: el.innerText?.trim()});
            }
            // div[data-code] or .code-block pattern
            if (blocks.length === 0) {
                var divBlocks = document.querySelectorAll('[class*=code-block], [class*=CodeBlock], [data-code]');
                for (var i = 0; i < divBlocks.length; i++) {
                    blocks.push({language: '', code: divBlocks[i].innerText?.trim()});
                }
            }
            return blocks;
        })()
    """) or []


def docs_list_sites() -> dict:
    """Return the full docs site registry."""
    return {k: v["base"] for k, v in _DOCS_SITES.items()}


# ---------------------------------------------------------------------------
# LPSG Helpers — thread scraping, image extraction, full-res downloads
# ---------------------------------------------------------------------------

# LPSG XenForo post structure (for reference):
#
# article.message--post
#   data-author="Username"           # poster's username
#   data-content="post-ID"           # XF post ID (e.g. post-136978131)
#   id="js-post-ID"                  # DOM anchor ID
#   ├── .message-cell--user
#   │   ├── a[data-user-id="UID"]    # numeric user ID
#   │   ├── .message-name            # display name
#   │   ├── .userTitle               # rank/title ("Admired Member" etc)
#   │   └── .pairs--justified        # Joined, Posts, Media, Likes, Points, Location, Sexuality, Gender
#   ├── .message-userContent.lbContainer
#   │   ├── data-lb-id="post-ID"     # lightbox group per post
#   │   ├── data-lb-caption-desc=".."# lightbox caption (user + timestamp)
#   │   └── .bbWrapper               # post body
#   │       ├── img.bbImage          # CDN thumbnails (hash = size tier, no srcset)
#   │       │   └── parent a[href]   # links to /attachments/slug.ATTACH_ID/ (needs login)
#   │       └── .bbMediaWrapper iframe  # embedded videos (PornHub, etc.)
#   ├── time[datetime]               # ISO 8601 timestamp
#   ├── .reaction-score              # like count
#   └── .message-attribution-gadget  # post # permalink
#
# IMAGE RESOLUTION:
#   CDN URL: /data/attachments/{bucket}/{file_id}-{hash}.jpg
#   The hash is a size variant baked into the filename. Thread pages serve thumbnails
#   (200-400px). Query params (?width=) don't change the size. Full-res is ONLY
#   available via /attachments/slug.ATTACH_ID/ pages which require login.
#   ATTACH_ID != file_id in the CDN URL (XF generates separate IDs for each variant).
#
# VIDEO CONTENT:
#   - External embeds: iframe inside .bbMediaWrapper (PornHub, xHamster, etc.)
#   - Uploaded videos: show as 22px-tall JPG thumbnails with .mp4/.mov/.m4v in alt text.
#     The actual video file is behind the same /attachments/ auth wall.

_LPSG_POST_EXTRACT_JS = r"""
(() => {
    const posts = [];
    document.querySelectorAll(".message.message--post").forEach(post => {
        // --- User info ---
        const userCell = post.querySelector(".message-cell--user");
        const userName = userCell?.querySelector(".message-name")?.textContent?.trim() || "";
        const userId = userCell?.querySelector("a[data-user-id]")?.getAttribute("data-user-id") || "";
        const userTitle = userCell?.querySelector(".userTitle")?.textContent?.trim() || "";
        const userProfileUrl = userCell?.querySelector("a[data-user-id]")?.href || "";
        
        // User stats (Joined, Posts, Media, Likes, Points, Location, Sexuality, Gender)
        const userStats = {};
        userCell?.querySelectorAll(".pairs.pairs--justified").forEach(pair => {
            const key = pair.querySelector("dt")?.textContent?.trim() || "";
            const val = pair.querySelector("dd")?.textContent?.trim() || "";
            if (key) userStats[key] = val;
        });

        // --- Post metadata ---
        const postId = (post.getAttribute("data-content") || "").replace("post-", "");
        const postDomId = post.id || "";
        const datetime = post.querySelector("time")?.getAttribute("datetime") || "";
        const timestampText = post.querySelector("time")?.textContent?.trim() || "";
        const reactionScore = post.querySelector(".reaction-score")?.textContent?.trim() || "0";
        const isThreadStarter = post.classList.contains("message-threadStarterPost");
        const postPermalink = post.querySelector(".message-attribution-gadget a")?.href || "";

        // --- Post body ---
        const body = post.querySelector(".message-body .bbWrapper");
        const content = body?.innerText?.trim() || "";

        // --- Images ---
        const images = [];
        body?.querySelectorAll("img.bbImage").forEach(img => {
            const src = img.src || img.dataset.src || "";
            if (!src || !src.startsWith("http")) return;
            
            // Detect logged-in vs logged-out mode:
            // Logged out: src = CDN URL (cdn-videos.lpsg.com), parent <a> has attachment link
            // Logged in: src = attachment URL (/attachments/slug.ID/), no parent <a>, full-res inline
            const isAttachmentSrc = src.includes("/attachments/");
            const isCdnSrc = src.includes("cdn-videos.lpsg.com");
            
            const parentLink = img.closest("a");
            const attachHref = isAttachmentSrc ? src : (parentLink?.href || "");
            const attachMatch = attachHref.match(/\.(\d+)\/$/);
            
            // For CDN thumbs, also get the CDN URL separately
            const cdnUrl = isCdnSrc ? src : "";
            
            images.push({
                url: src,  // the actual image source (CDN thumb or attachment full-res)
                cdn_url: cdnUrl,
                attachment_url: attachHref,
                attachment_id: attachMatch ? attachMatch[1] : "",
                alt: img.alt || "",
                display_w: img.naturalWidth || parseInt(img.getAttribute("width")) || 0,
                display_h: img.naturalHeight || parseInt(img.getAttribute("height")) || 0,
                is_full_res: isAttachmentSrc && img.naturalWidth > 400,
                is_video_thumbnail: /\.(mp4|mov|m4v|avi|mkv)/i.test(img.alt || ""),
            });
        });

        // --- Embedded videos (iframe embeds) ---
        const videos = [];
        post.querySelectorAll(".bbMediaWrapper iframe").forEach(iframe => {
            videos.push({
                embed_url: iframe.src || "",
                width: iframe.width || "",
                height: iframe.height || "",
            });
        });

        posts.push({
            post_id: postId,
            post_dom_id: postDomId,
            is_thread_starter: isThreadStarter,
            datetime: datetime,
            timestamp_text: timestampText,
            reaction_score: reactionScore,
            post_permalink: postPermalink,
            content: content.substring(0, 5000),
            user: {
                name: userName,
                id: userId,
                title: userTitle,
                profile_url: userProfileUrl,
                stats: userStats,
            },
            images: images,
            videos: videos,
        });
    });
    return JSON.stringify(posts);
})()
"""

_LPSG_AUTH_CHECK_JS = r"""
(() => {
    const loginForm = !!document.querySelector('input[name="login"]');
    const loggedIn = !!document.querySelector('.p-navgroup--user .avatar, .p-navgroup-link--user');
    if (loginForm) return { authenticated: false };
    return { authenticated: true };
})()
"""


def lpsg_check_auth() -> bool:
    """Check if LPSG has an active logged-in session."""
    h = _get_helpers()
    h.new_tab("https://www.lpsg.com/")
    h.wait_for_load()
    h.wait(3.0)
    state = h.js(_LPSG_AUTH_CHECK_JS)
    return state.get("authenticated", False) if state else False


def lpsg_login() -> bool:
    """Log into LPSG using 1Password vault credentials.
    
    Retrieves credentials from the 'Lpsg' item in the CLI vault via
    the op service account (no fingerprint needed). Navigates to the
    LPSG login page, fills the form, and submits.
    
    After login, session cookies (including httpOnly xf_user and xf_session)
    are available in the browser for full-res image downloads.
    
    Returns:
        True if login succeeded, False otherwise.
    """
    import subprocess as _sp
    
    h = _get_helpers()
    
    # Retrieve credentials from 1Password
    username = _sp.run(
        ["/opt/homebrew/bin/op", "item", "get", "tskvphvr45jagigcthnxzsvfdy",
         "--vault", "CLI", "--fields", "username"],
        capture_output=True, text=True, timeout=15
    ).stdout.strip()
    password = _sp.run(
        ["/opt/homebrew/bin/op", "item", "get", "tskvphvr45jagigcthnxzsvfdy",
         "--vault", "CLI", "--reveal", "--fields", "password"],
        capture_output=True, text=True, timeout=15
    ).stdout.strip()
    
    if not username or not password:
        return False
    
    # Navigate to login page
    info = h.page_info()
    tabs = h.list_tabs() if hasattr(h, "list_tabs") else []
    if len(tabs) >= 4:
        # Reuse existing tab to avoid hitting tab limit
        h.goto_url("https://www.lpsg.com/login/")
    else:
        h.new_tab("https://www.lpsg.com/login/")
    h.wait(4.0)
    
    # Check if already logged in (login page may redirect)
    if lpsg_check_auth():
        return True
    
    # Fill and submit form
    # Escape any special chars in the password for JS string safety
    safe_user = username.replace("\\", "\\\\").replace('"', '\\"')
    safe_pass = password.replace("\\", "\\\\").replace('"', '\\"')
    
    h.js('document.querySelector(\'input[name="login"]\').value = "%s"' % safe_user)
    h.wait(0.3)
    h.js('document.querySelector(\'input[name="password"]\').value = "%s"' % safe_pass)
    h.wait(0.3)
    h.js('document.querySelector("form").submit()')
    h.wait(5.0)
    
    # Verify login
    return lpsg_check_auth()


def lpsg_scrape_thread(url: str, max_pages: int | None = None) -> dict:
    """Scrape an entire LPSG thread, returning posts and images from all pages.

    Handles XenForo pagination, lazy-loaded images (scrolls each page),
    and filters out avatars/emojis/logos from image results.

    Args:
        url: Full URL to the LPSG thread (any page, any anchor).
        max_pages: Max pages to scrape. None = scrape all pages.

    Returns:
        Dict with:
          - title: thread title
          - slug: URL slug
          - thread_id: numeric thread ID
          - pages_scraped: number of pages scraped
          - total_posts: total posts extracted
          - total_images: total content images found
          - posts: list of per-page dicts, each containing a list of post dicts
            with user, content, time, postId, images (list of {src, alt, w, h, link})
          - all_images: flat list of all content image dicts with page number added
    """
    import json as _json
    import re

    h = _get_helpers()

    # Normalize URL to page 1 (LPSG format: /threads/slug.12345/ or /threads/slug.12345/page-N)
    base = re.match(r"(https?://www\.lpsg\.com/threads/[\w-]+\.\d+/?)", url)
    if not base:
        raise ValueError(f"URL does not look like an LPSG thread: {url}")
    base_url = base.group(1).rstrip("/")

    # Navigate to page 1 and find last page
    h.goto_url(base_url + "/")
    h.wait(4.0)

    title = h.js('document.querySelector("h1.p-title-value")?.textContent?.trim() || ""') or ""
    last_page_str = h.js("""
        const el = document.querySelector(".pageNav-last a");
        return el ? el.getAttribute("href") : "";
    """) or ""

    # Determine page count
    if max_pages is not None:
        total_pages = max_pages
    elif last_page_str:
        m = re.search(r"page-(\d+)", last_page_str)
        total_pages = int(m.group(1)) if m else 1
    else:
        total_pages = 1

    # Extract slug and thread_id
    slug_match = re.search(r"/threads/([^/]+)\.(\d+)", base_url)
    slug = slug_match.group(1) if slug_match else ""
    thread_id = slug_match.group(2) if slug_match else ""

    all_posts = []
    all_images = []

    for page_num in range(1, total_pages + 1):
        page_url = base_url + ("/page-" + str(page_num) if page_num > 1 else "/")
        h.goto_url(page_url)
        h.wait(4.0)

        # Scroll the full page to trigger lazy image loads
        page_h = h.page_info().get("ph", 6000)
        for y in range(0, page_h + 600, 600):
            h.js("window.scrollTo(0, %d)" % y)
            h.wait(0.3)
        h.wait(1.5)

        # Extract posts
        raw = h.js(_LPSG_POST_EXTRACT_JS)
        posts = _json.loads(raw) if raw else []
        all_posts.append({"page": page_num, "posts": posts})

        # Collect images with page number
        for post in posts:
            for img in post.get("images", []):
                img["page"] = page_num
                img["user"] = post["user"]
                all_images.append(img)

    return {
        "title": title,
        "slug": slug,
        "thread_id": thread_id,
        "pages_scraped": total_pages,
        "total_posts": sum(len(p["posts"]) for p in all_posts),
        "total_images": len(all_images),
        "posts": all_posts,
        "all_images": all_images,
    }


def lpsg_filter_photos(images: list[dict], min_height: int = 100) -> list[dict]:
    """Filter LPSG image list to actual photos (exclude video thumbnails).

    Video thumbnails on LPSG are typically 22px tall with filenames containing
    .mp4, .mov, .m4v. Real photos are taller and have image extensions.

    Args:
        images: List of image dicts from lpsg_scrape_thread or the JS extractor.
        min_height: Minimum display height to be considered a real photo (default 100).

    Returns:
        Filtered list of image dicts that are likely real photos or GIFs.
    """
    filtered = []
    for img in images:
        # Use new or old field names
        h = img.get("display_h", 0) or img.get("h", 0) or 0
        is_vid = img.get("is_video_thumbnail", False)
        alt = (img.get("alt", "") or "").lower()
        # Check old-style video detection too
        if not is_vid and any(alt.endswith(ext) for ext in (".mp4", ".mov", ".m4v", ".avi", ".mkv")):
            is_vid = True
        if h < min_height or is_vid:
            continue
        filtered.append(img)
    return filtered


def lpsg_get_cookies() -> str:
    """Extract LPSG session cookies from the current browser session.

    Uses CDP Network.getCookies to capture httpOnly cookies (xf_user, xf_session).
    Falls back to JS document.cookie if CDP fails.

    Returns:
        Cookie string like "xf_user=...; xf_session=...; ..."
        Empty string if the browser is not on an LPSG page or not logged in.
    """
    h = _get_helpers()

    # Make sure we're on LPSG so cookies are available
    info = h.page_info()
    if "lpsg.com" not in info.get("url", ""):
        h.goto_url("https://www.lpsg.com/")
        h.wait(3.0)

    # CDP Network.getCookies captures httpOnly cookies
    try:
        result = h.cdp("Network.getCookies", urls=["https://www.lpsg.com"])
        cookies = result.get("cookies", [])
        if cookies:
            return "; ".join(c["name"] + "=" + c["value"] for c in cookies)
    except Exception:
        pass

    # Fallback: JS document.cookie (misses httpOnly)
    return h.js("document.cookie") or ""


def lpsg_download_image(url: str, output_path: str, cookies: str | None = None) -> bool:
    """Download an LPSG image using curl with session cookies.

    For attachment URLs (/attachments/slug.ID/), the server returns the full-res
    image directly (e.g. 1536x2048). CDN URLs (/data/attachments/) return the
    thumbnail variant baked into the hash.

    Args:
        url: Attachment URL (preferred) or CDN thumbnail URL.
        output_path: Local file path to save the image.
        cookies: Cookie string from lpsg_get_cookies(). Required for attachment URLs.

    Returns:
        True if download succeeded and file is a valid image.
    """
    import subprocess as _sp
    import os

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    cmd = ["curl", "-sL", "-o", output_path]
    if cookies:
        cmd.extend(["-H", "Cookie: " + cookies])
        # Attachment pages need a browser-like user agent
        cmd.extend(["-H", "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"])
    cmd.append(url)

    result = _sp.run(cmd, capture_output=True, timeout=30)
    if result.returncode != 0:
        return False

    # Verify it's an actual image, not an HTML error page
    file_check = _sp.run(["file", output_path], capture_output=True, text=True)
    ftype = file_check.stdout.lower()
    return "image data" in ftype or "jpeg" in ftype or "png" in ftype or "gif" in ftype


# ---------------------------------------------------------------------------
# Google Maps helpers — place panel, popular-times/live-busyness text
# ---------------------------------------------------------------------------


def _google_maps_query_url(query: str) -> str:
    """Build a Google Maps search URL for a place/location query."""
    from urllib.parse import quote_plus
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(query)


def _google_maps_extract_busyness_text(text: str) -> dict:
    """Extract human-readable Google Maps busyness/popular-times signals from visible text."""
    clean = re.sub(r"[ \t]+", " ", text or "")
    lines = [line.strip() for line in clean.splitlines() if line.strip()]
    joined = "\n".join(lines)
    live_lines = [
        line for line in lines
        if re.search(r"\bLive\b|busier than usual|as busy as it gets|not too busy|less busy than usual", line, re.I)
    ]
    popular_index = next((i for i, line in enumerate(lines) if "Popular times" in line), None)
    popular_block = lines[popular_index:popular_index + 30] if popular_index is not None else []
    hour_ticks = [line for line in lines if re.fullmatch(r"(?:[1-9]|1[0-2])\s?(?:AM|PM)", line, re.I)]
    return {
        "visible_live_lines": live_lines,
        "popular_times_visible": popular_index is not None,
        "popular_times_block": popular_block,
        "popular_times_hour_ticks": hour_ticks,
        "contains_busyness_text": bool(live_lines or popular_block),
        "text_excerpt": joined[:4000],
    }


def google_maps_place_panel(query: str, wait_seconds: float = 8.0, screenshot_path: str | None = None, reuse_tab: bool = True) -> dict:
    """Open Google Maps in Browser Harness and extract visible place/busyness text.

    This uses Kosta's signed-in automation browser when available. Google does not
    expose Popular times / live busyness through the official Places API, and the
    web page sometimes withholds that section behind a "limited view". The return
    value therefore reports both the extracted signals and whether Google withheld
    the visible popular-times panel.

    Args:
        query: Place or area query, e.g. "Narragansett Town Beach".
        wait_seconds: Time to wait after navigation for Maps hydration.
        screenshot_path: Optional PNG path for visual evidence.
        reuse_tab: Reuse an existing automation tab to avoid the harness tab cap.

    Returns:
        Dict with url/title, signed-in hint, visible text excerpt, busyness lines,
        limited_view flag, and optional screenshot path.
    """
    h: Any = _get_helpers()
    url = _google_maps_query_url(query)

    if reuse_tab:
        try:
            tabs = h.list_tabs(include_chrome=False)
            if tabs:
                h.switch_tab(tabs[-1])
                h.goto_url(url)
            else:
                h.new_tab(url)
        except Exception:
            h.goto_url(url)
    else:
        h.new_tab(url)

    h.wait_for_load()
    h.wait(wait_seconds)
    info = h.page_info()
    text = h.js("document.body.innerText || ''") or ""
    html_probe = h.js(r"""
(() => {
  const html = document.documentElement.innerHTML || '';
  const needles = ['Popular times','Live:','Busier than usual','busier than usual','less busy than usual','as busy as it gets'];
  const hits = {};
  for (const n of needles) hits[n] = html.indexOf(n) >= 0;
  return hits;
})()
""") or {}
    busyness = _google_maps_extract_busyness_text(text)
    account = h.js(r"""
(() => {
  const s = document.body.innerText || '';
  const account = Array.from(document.querySelectorAll('[aria-label]')).map(e => e.getAttribute('aria-label') || '').find(v => v.includes('Google Account')) || '';
  return account || (s.includes('Your Maps history') ? 'signed-in Google Maps UI visible' : null);
})()
""")
    screenshot = None
    if screenshot_path:
        try:
            screenshot = h.capture_screenshot(screenshot_path)
        except Exception as exc:
            screenshot = "ERROR: " + repr(exc)

    return {
        "query": query,
        "url": info.get("url"),
        "title": info.get("title"),
        "signed_in_hint": account,
        "limited_view": "limited view of Google Maps" in text,
        "visible_text_has_popular_times": busyness["popular_times_visible"],
        "visible_text_has_live_busyness": bool(busyness["visible_live_lines"]),
        "html_string_hits": html_probe,
        "busyness": busyness,
        "screenshot": screenshot,
    }



def lpsg_screenshot_thread(url: str, output_dir: str, max_pages: int | None = None) -> list[str]:
    """Take scrolling screenshots of an entire LPSG thread.

    Uses window.scrollTo (not the harness scroll() helper which doesn't work
    on XenForo). Screenshots are named by page and scroll position.

    Args:
        url: Full URL to the LPSG thread.
        output_dir: Directory to save screenshots.
        max_pages: Max pages to screenshot. None = all pages.

    Returns:
        List of saved screenshot file paths.
    """
    import os
    import re

    os.makedirs(output_dir, exist_ok=True)
    h = _get_helpers()

    base = re.match(r"(https?://www\.lpsg\.com/threads/[\w-]+\.\d+)/?", url)
    if not base:
        raise ValueError(f"Not an LPSG thread URL: {url}")
    base_url = base.group(1)

    # Find total pages
    h.goto_url(base_url + "/")
    h.wait(4.0)
    last_href = h.js("""
        const el = document.querySelector(".pageNav-last a");
        return el ? el.getAttribute("href") : "";
    """) or ""

    if max_pages is not None:
        total_pages = max_pages
    elif last_href:
        m = re.search(r"page-(\d+)", last_href)
        total_pages = int(m.group(1)) if m else 1
    else:
        total_pages = 1

    saved = []
    for page in range(1, total_pages + 1):
        page_url = base_url + ("/page-" + str(page) if page > 1 else "/")
        h.goto_url(page_url)
        h.wait(4.0)

        page_h = h.page_info().get("ph", 6000)
        step = 500
        for y in range(0, page_h + step, step):
            h.js("window.scrollTo(0, %d)" % y)
            h.wait(0.5)
            fname = os.path.join(output_dir, "p%d_%04d.png" % (page, y))
            h.capture_screenshot(fname)
            saved.append(fname)

    return saved
