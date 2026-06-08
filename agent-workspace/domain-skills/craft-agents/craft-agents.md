# Craft Agents Docs

Field-tested patterns for agents.craft.do, the Craft Agents documentation site. Craft Agents is an agent platform built on the Claude Agent SDK, providing a desktop app with MCP integration, browser automation, multi-workspace support, and messaging integrations. Kosta has craft-agent installed at `~/.craft-agent` and headless at `~/.craft-agent-server`.

No login required for docs. The app requires provider API keys (Anthropic, OpenAI, etc.) or subscriptions.

## Documentation index

```
https://agents.craft.do/docs/llms.txt
```

Machine-readable list of all doc pages. Fetch this first for complete page discovery.

## URL patterns

```
agents.craft.do/                                              → marketing landing
agents.craft.do/docs/getting-started/introduction             → introduction / overview
agents.craft.do/docs/getting-started/installation             → install guide
agents.craft.do/docs/sources/overview                         → sources (MCP, API, local)
agents.craft.do/docs/skills/overview                          → skills system
agents.craft.do/docs/browser/overview                         → built-in browser automation
agents.craft.do/docs/browser/api-discovery                    → API auto-discovery
agents.craft.do/docs/browser/examples                         → browser automation recipes
agents.craft.do/docs/core-concepts/conversations              → conversation model
agents.craft.do/docs/core-concepts/permissions                → permission system
agents.craft.do/docs/core-concepts/working-directory          → working directory
agents.craft.do/docs/core-concepts/interactions               → mentions, attachments, shortcuts
agents.craft.do/docs/server/headless                          → headless server setup
agents.craft.do/docs/reference/config/config-file             → config.json reference
agents.craft.do/docs/reference/config/llm-connections         → LLM connection schema
agents.craft.do/docs/reference/cli                            → CLI reference
agents.craft.do/docs/statuses/overview                        → status workflow system
agents.craft.do/docs/statuses/customizing                     → custom statuses
agents.craft.do/docs/labels/overview                          → labels / tags
agents.craft.do/docs/labels/auto-rules                        → auto-label rules
agents.craft.do/docs/automations/overview                     → automations
agents.craft.do/docs/messaging/overview                       → messaging integrations
agents.craft.do/docs/messaging/telegram                       → Telegram bot
agents.craft.do/docs/messaging/whatsapp                       → WhatsApp
agents.craft.do/docs/messaging/lark                           → Lark/Feishu
agents.craft.do/docs/go-further/workspaces                    → workspace management
agents.craft.do/docs/go-further/themes                        → themes
agents.craft.do/docs/go-further/sharing                       → sharing conversations
agents.craft.do/docs/go-further/rich-output                   → rich output rendering
agents.craft.do/docs/go-further/document-tools                → document conversion
agents.craft.do/docs/go-further/deeplinks                     → craftagents:// URL scheme
agents.craft.do/docs/go-further/connect-to-anything           → API aggregator setup
agents.craft.do/docs/customisation/colors                     → color system
agents.craft.do/docs/customisation/icons                      → icon system
agents.craft.do/docs/customisation/themes                     → theme configuration
```

## Navigation

### Docs introduction

```python
new_tab("https://agents.craft.do/docs/getting-started/introduction")
wait_for_load()
wait(2)
```

### Using the docs index

```python
new_tab("https://agents.craft.do/docs/llms.txt")
wait_for_load()
index_text = js("document.body.innerText")
```

### Config reference

```python
new_tab("https://agents.craft.do/docs/reference/config/config-file")
wait_for_load()
wait(2)
```

## Documentation structure

The docs use Mintlify with Guide and Reference top-level tabs.

```
agents.craft.do/docs/
├── Guide
│   ├── Getting Started (introduction, installation)
│   ├── Core Concepts (conversations, interactions, permissions, working directory)
│   ├── Sources (MCP servers, REST APIs, local files)
│   ├── Skills (overview)
│   ├── Browser (overview, API discovery, examples)
│   ├── Automations (overview)
│   ├── Statuses (overview, customizing)
│   ├── Labels (overview, auto-rules)
│   ├── Messaging (overview, Telegram, WhatsApp, Lark)
│   └── Go Further (workspaces, themes, sharing, rich output, document tools, deeplinks)
└── Reference
    ├── Config (config file, LLM connections)
    └── CLI
```

## Local config files

### Main config

```
~/.craft-agent/config.json
```

Schema:
```json
{
  "llmConnections": [
    {
      "slug": "anthropic-api",
      "name": "Anthropic (API Key)",
      "providerType": "anthropic",
      "authType": "api_key",
      "defaultModel": "claude-sonnet-4-6"
    }
  ],
  "defaultLlmConnection": "anthropic-api",
  "workspaces": [
    {
      "id": "ws-abc123",
      "name": "workspace-name",
      "rootPath": "/path/to/workspace"
    }
  ],
  "activeWorkspaceId": "ws-abc123",
  "activeSessionId": "session-id",
  "notificationsEnabled": true,
  "colorTheme": "default"
}
```

### Source types

| Source Type | Examples | Capability |
|-------------|----------|------------|
| MCP servers | GitHub, Linear, Craft | Full integration with tools, issues, docs |
| REST APIs | Any service with API | Query and mutate data |
| Local files | Obsidian vaults, code repos | File read/write on local machine |

### Skills

Skills are YAML frontmatter + markdown files. Placed in workspace skill directories. Invoked with `@mention` syntax.

### Statuses

Configurable workflow states with custom labels, colors, icons, and inbox/archive categories.

## Content extraction

```python
content = js("document.querySelector('article, main, [role=\"main\"]').innerText")
```

### Table extraction

Craft docs pages use HTML tables for config field references and comparisons.

```python
tables = js("""
  Array.from(document.querySelectorAll('table')).map(t => {
    return Array.from(t.querySelectorAll('tr')).map(tr =>
      Array.from(tr.querySelectorAll('th, td')).map(td => td.innerText.trim())
    );
  })
""")
```

## Gotchas

- **Marketing landing vs docs**: `agents.craft.do/` is the marketing page. Docs are at `agents.craft.do/docs/`.
- **Mintlify SPA**: Client-rendered. Wait 1-2s after navigation.
- **`llms.txt` available**: Always fetch `agents.craft.do/docs/llms.txt` first for complete page discovery.
- **Local config is the source of truth**: The real agent configuration lives in `~/.craft-agent/config.json`. The docs reference page documents the schema — read the local file for live values.
- **Headless server**: The headless/remote server is at `~/.craft-agent-server`. Config for the remote server is separate from the desktop config.
- **Built-in browser**: Craft Agents has a built-in Chromium browser for web automation. Docs for this are under `/docs/browser/`.
- **Multi-provider**: Craft supports Anthropic, OpenAI (Codex), OpenRouter, local models (Ollama, LM Studio). All configured via `llmConnections` in config.json.
- **Workspace-scoped MCP**: Each workspace can have its own `mcpUrl` and `mcpAuthType` in the workspace config object.
- **404 on `/docs/overview`**: The correct introduction page is `/docs/getting-started/introduction`, not `/docs/overview`.
