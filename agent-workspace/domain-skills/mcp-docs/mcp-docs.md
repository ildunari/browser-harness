# Model Context Protocol (MCP) Docs

Field-tested patterns for modelcontextprotocol.io, the MCP specification and SDK documentation site. Covers the protocol specification, server/client SDKs, transport types (stdio, SSE, Streamable HTTP), tools/resources/prompts, authorization, extensions, the MCP registry, and community governance.

No login required.

## Documentation index

```
https://modelcontextprotocol.io/llms.txt
```

Machine-readable list of all doc pages. Fetch this first for complete page discovery.

## URL patterns

### Getting started

```
modelcontextprotocol.io/                                    → landing
modelcontextprotocol.io/docs/getting-started/intro          → introduction ("What is MCP?")
```

### Learn

```
modelcontextprotocol.io/docs/learn/architecture             → architecture overview
modelcontextprotocol.io/docs/learn/client-concepts          → client concepts
modelcontextprotocol.io/docs/learn/server-concepts          → server concepts
modelcontextprotocol.io/docs/learn/versioning               → protocol versioning
```

### Develop

```
modelcontextprotocol.io/docs/develop/build-server           → build an MCP server
modelcontextprotocol.io/docs/develop/build-client           → build an MCP client
modelcontextprotocol.io/docs/develop/connect-local-servers  → connect local MCP servers
modelcontextprotocol.io/docs/develop/connect-remote-servers → connect remote MCP servers
modelcontextprotocol.io/docs/develop/build-with-agent-skills → agent skills for MCP
modelcontextprotocol.io/docs/develop/clients/client-best-practices → client scaling patterns
```

### SDKs

```
modelcontextprotocol.io/docs/sdk                            → SDK overview
```

### Tools

```
modelcontextprotocol.io/docs/tools/debugging                → debugging guide
modelcontextprotocol.io/docs/tools/inspector                → MCP Inspector
```

### Tutorials / Security

```
modelcontextprotocol.io/docs/tutorials/security/authorization       → OAuth 2.1 auth
modelcontextprotocol.io/docs/tutorials/security/security_best_practices → security best practices
```

### Specification

```
modelcontextprotocol.io/specification/2025-11-25            → latest spec
modelcontextprotocol.io/specification/                     → spec root (redirects to latest)
```

### Extensions

```
modelcontextprotocol.io/extensions/overview                 → extensions overview
modelcontextprotocol.io/extensions/apps/overview            → MCP Apps (interactive UI)
modelcontextprotocol.io/extensions/apps/build               → build an MCP App
modelcontextprotocol.io/extensions/auth/overview            → authorization extensions
modelcontextprotocol.io/extensions/auth/oauth-client-credentials → client credentials
modelcontextprotocol.io/extensions/auth/enterprise-managed-authorization → enterprise auth
modelcontextprotocol.io/extensions/client-matrix            → client support matrix
```

### Registry

```
modelcontextprotocol.io/registry/about                      → registry overview
modelcontextprotocol.io/registry/quickstart                 → publish quickstart
modelcontextprotocol.io/registry/authentication             → registry auth
modelcontextprotocol.io/registry/package-types              → supported package types
modelcontextprotocol.io/registry/remote-servers             → remote server publishing
modelcontextprotocol.io/registry/github-actions             → CI/CD publishing
```

### SEPs (Specification Enhancement Proposals)

```
modelcontextprotocol.io/seps                                → SEP index
```

### Community

```
modelcontextprotocol.io/community/contributing              → contributing guide
modelcontextprotocol.io/community/governance                → governance
modelcontextprotocol.io/community/roadmap                   → roadmap
```

### Reference lists

```
modelcontextprotocol.io/clients                             → client list
modelcontextprotocol.io/examples                            → example servers list
```

## Navigation

### Docs introduction

```python
new_tab("https://modelcontextprotocol.io/docs/getting-started/intro")
wait_for_load()
wait(2)
```

### Using the docs index

```python
new_tab("https://modelcontextprotocol.io/llms.txt")
wait_for_load()
index_text = js("document.body.innerText")
```

### Specification

```python
new_tab("https://modelcontextprotocol.io/specification/2025-11-25")
wait_for_load()
wait(2)
```

## Documentation structure

```
modelcontextprotocol.io/
├── Docs
│   ├── Getting Started (intro)
│   ├── Learn (architecture, client concepts, server concepts, versioning)
│   ├── Develop (build server, build client, connect local/remote, agent skills, client best practices)
│   ├── SDKs (overview)
│   ├── Tools (debugging, inspector)
│   └── Tutorials (security: authorization, best practices)
├── Extensions
│   ├── Apps (overview, build)
│   ├── Auth (overview, OAuth client credentials, enterprise managed auth)
│   └── Client support matrix
├── Specification (latest dated version)
├── Registry (about, quickstart, authentication, package types, remote servers, GitHub Actions)
├── SEPs (spec enhancement proposals)
├── Community (contributing, governance, roadmap, design principles, contributor ladder)
├── Clients (example client list)
└── Examples (example server list)
```

## Content extraction

### General page content

```python
content = js("document.querySelector('article, main, [role=\"main\"]').innerText")
```

### Specification extraction

The spec pages contain protocol schemas, message formats, and capability definitions.

```python
new_tab("https://modelcontextprotocol.io/specification/2025-11-25")
wait_for_load()
wait(2)
spec_text = js("document.body.innerText")
```

### Code examples

```python
code_blocks = js("""
  Array.from(document.querySelectorAll('pre code')).map(el => ({
    language: (el.className.match(/language-(\\w+)/) || [,''])[1],
    code: el.innerText
  }))
""")
```

### SDK reference

The SDK overview page links to all official SDKs (TypeScript, Python, etc.).

```python
new_tab("https://modelcontextprotocol.io/docs/sdk")
wait_for_load()
wait(2)
```

## MCP core concepts quick reference

### Transport types

- **stdio**: Local subprocess communication (stdin/stdout)
- **SSE**: Server-Sent Events (HTTP-based, legacy)
- **Streamable HTTP**: Modern HTTP transport with streaming support

### Primitives

- **Tools**: Functions the model can call (analogous to function calling)
- **Resources**: Data sources the model can read (files, API responses)
- **Prompts**: Reusable prompt templates

### Authorization

- OAuth 2.1 for remote servers
- Enterprise managed auth via identity providers
- Client credentials for machine-to-machine

## Gotchas

- **Mintlify SPA**: Client-rendered. Wait 1-2s after navigation.
- **`llms.txt` available**: Always fetch `modelcontextprotocol.io/llms.txt` for complete page discovery.
- **Spec version in URL**: The specification URL includes a date (e.g., `2025-11-25`). Check for the latest version.
- **Spec is separate from docs**: The specification pages are under `/specification/`, distinct from the guide docs under `/docs/`.
- **Extensions are optional**: Extensions (Apps, Auth, etc.) are supplementary to the core spec. Not all clients implement all extensions.
- **Client support varies**: Use the `/extensions/client-matrix` page to check which clients support which extensions.
- **Registry is separate**: The MCP Registry (`/registry/`) is for publishing and discovering MCP server packages. It has its own auth and workflow.
- **Community pages include governance**: Charters, contributor ladders, and SEP guidelines are under `/community/`.
- **Open source**: Craft Agents' docs site also links to the MCP spec — cross-references are common.
