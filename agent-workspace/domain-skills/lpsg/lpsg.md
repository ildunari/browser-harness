# LPSG Domain Skill (browser-harness)

Auto-loaded by browser-harness when navigating to `lpsg.com`.

## Helpers Available

```python
import sys
sys.path.insert(0, "/Users/Kosta/LocalDev/browser-harness/agent-workspace")
from agent_helpers import (
    lpsg_scrape_thread, lpsg_filter_photos, lpsg_screenshot_thread,
    lpsg_get_cookies, lpsg_download_image, lpsg_check_auth,
)
```

## Quick Scrape

```python
data = lpsg_scrape_thread(url, max_pages=None)  # None = all pages
photos = lpsg_filter_photos(data["all_images"])  # real photos only
```

## Key Selectors

```
Thread title:    h1.p-title-value
Post:            .message.message--post
Username:        .message-name
Post body:       .message-body .bbWrapper
Post time:       time[datetime]
Content images:  .bbWrapper img.bbImage
Attachment link: .bbWrapper a[href*="/attachments/"]
Last page:       .pageNav-last a
```

## Scrolling

`scroll()` does NOT work on XenForo. Use `js("window.scrollTo(0, %d)" % y)`.

## Auth

- 1Password vault: `Lpsg` (ID: `tskvphvr45jagigcthnxzsvfdy`, vault: `CLI`)
- Headless Chrome is NOT logged in by default — thread pages work with public CDN
- Full-res downloads need login + cookies via `lpsg_get_cookies()`

## Image Filtering

- Real photos: `naturalHeight > 100`, no video extensions
- Video thumbnails: 22px tall, filenames with `.mp4/.mov/.m4v`
- CDN thumbnails: ~200px wide (full-res needs auth)

## Rate Limits

4 seconds minimum between page navigations (Cloudflare).
