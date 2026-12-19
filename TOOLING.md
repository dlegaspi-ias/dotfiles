# Development Tooling

Tools and utilities installed on this machine for Java/AI development workflow.

## Package Managers

| Tool | Install | Purpose |
|------|---------|---------|
| [Homebrew](https://brew.sh) | `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"` | macOS package manager |
| [SDKMAN](https://sdkman.io) | `curl -s "https://get.sdkman.io" \| bash` | Java/Gradle/Kotlin version manager |
| [uv](https://docs.astral.sh/uv/) | `brew install uv` | Fast Python package/tool manager |
| [Yarn](https://yarnpkg.com) via [Corepack](https://nodejs.org/api/corepack.html) | `npm install -g corepack && corepack enable` | JS package manager; runs whatever version each repo pins |

### Yarn (via Corepack, not Homebrew)

Use Corepack rather than `brew install yarn`. The Homebrew formula only ships
Yarn **1.22.22** (Classic, maintenance mode), which can't honor a repo's
`"packageManager"` pin and ignores `.yarnrc.yml` settings like `nodeLinker` —
the `ias-backstage` repo, for example, pins `yarn@4.13.0`. Corepack reads that
field and runs the exact version the repo declares.

```bash
npm install -g corepack    # Node 26 unbundled corepack; it is NOT preinstalled
corepack enable            # creates yarn/yarnpkg shims in the npm global bin
```

Resolved version depends on where you run it:

| Directory | Yarn used |
|---|---|
| Repo with `"packageManager": "yarn@x.y.z"` | that exact version (e.g. `ias-backstage` → 4.13.0) |
| Any directory without a pin | `1.22.22` (Corepack's default) |

`corepack install --global yarn@4.13.0` sets the unpinned default too.

> **Gotcha:** the Homebrew `yarn` formula **conflicts with `corepack`** — both
> install `yarn`/`yarnpkg` binaries. Don't `brew install yarn` afterwards; it
> would clobber the shims.
>
> **Gotcha:** Node 25+ no longer bundles Corepack, so `corepack: command not
> found` on a fresh Node install means it needs the `npm install -g` above
> (older guides assume it ships with Node).

## Java (via SDKMAN)

```bash
sdk install java 11.0.28-zulu
sdk install java 17.0.16-amzn
sdk install java 21.0.8-tem
sdk install java 24.0.2-amzn    # default
```

## CLI Tools

| Tool | Install | Purpose |
|------|---------|---------|
| [Neovim](https://neovim.io) 0.12+ | `brew install neovim` | Editor |
| [ripgrep](https://github.com/BurntSushi/ripgrep) | `brew install ripgrep` | Fast grep (used by Telescope) |
| [lazygit](https://github.com/jesseduffield/lazygit) | `brew install lazygit` | Terminal Git UI |
| [Starship](https://starship.rs) | `brew install starship` | Shell prompt |
| [GitHub CLI](https://cli.github.com) | `brew install gh` | GitHub from terminal |
| [Databricks CLI](https://docs.databricks.com/en/dev-tools/cli/index.html) | `brew tap databricks/tap && brew install databricks` | Databricks workspace CLI |

## AI / LLM Tools

| Tool | Install | Purpose |
|------|---------|---------|
| [LiteLLM](https://docs.litellm.ai) | `uv tool install --force 'litellm[proxy]' --with prometheus_client==0.20.0` | Unified LLM API proxy (OpenAI-compatible) |
| [pi](https://pi.dev) | — | AI coding agent |

### LiteLLM Setup

LiteLLM provides an OpenAI-compatible proxy for unified LLM access, load balancing, and observability (Langfuse).

**Config (`~/litellm_config.yaml`):**
```yaml
model_list:
  - model_name: opus-4-6
    litellm_params:
      model: bedrock/us.anthropic.claude-opus-4-6-v1
      aws_profile_name: saml
      aws_region_name: us-east-1

litellm_settings:
  drop_params: true
  modify_params: true
  success_callback: ["prometheus"]
  failure_callback: ["prometheus"]
  require_auth_for_metrics_endpoint: false

general_settings:
  master_key: sk-1234
```

**Start:**
```bash
litellm --config ~/litellm_config.yaml
```

**Pi integration (via extension):**
```bash
pi install npm:pi-provider-litellm
```

The extension auto-discovers models from LiteLLM. Configure via env vars:
```bash
export LITELLM_BASE_URL=http://localhost:4000
export LITELLM_API_KEY=sk-1234
```

Then use: `pi --provider litellm --model opus-4-6`

> **Note:** Do NOT use `models.json` for LiteLLM — use the extension instead.
> It auto-detects context windows, capabilities, and supports `/litellm-refresh`.

### Pi Launch Scripts

**Direct Bedrock (`my-pi.sh`):**
```bash
export AWS_PROFILE=saml && \
export GITHUB_PERSONAL_ACCESS_TOKEN=<your-gh-token> && \
pi --no-themes --provider amazon-bedrock --model us.anthropic.claude-opus-4-6-v1 $1
```

**Both providers at once (`my-pi-all.sh`):**
```bash
export AWS_PROFILE=saml && \
export DATABRICKS_PROFILE=claude && \
export GITHUB_PERSONAL_ACCESS_TOKEN=<your-gh-token> && \
pi --no-themes \
   --provider ${PI_PROVIDER:-amazon-bedrock} \
   --model ${PI_MODEL:-us.anthropic.claude-sonnet-5} \
   --models "amazon-bedrock/*,databricks-fmapi/*" $1
```

Exports **both** `AWS_PROFILE` (Bedrock) and `DATABRICKS_PROFILE` (Databricks AI
Gateway) in the same process — the two credential sets don't conflict, so both
providers are usable in one session. `--provider`/`--model` only choose the
*starting* model, not which providers are available, so this is what makes
mixed-provider work possible — notably **microbot**, where each role can be
pointed at a different provider/model via
`microbot config set <role>.model <provider/modelId>`.
`--models "amazon-bedrock/*,databricks-fmapi/*"` makes Ctrl+P cycling cover both.

> **Bedrock gotcha — inference-profile prefix is required.** Bedrock lists *both*
> a bare ID (`anthropic.claude-sonnet-5`) and region-prefixed inference-profile
> IDs (`us.`/`eu.`/`au.`/`ca.` prefixed) for newer Claude models. Both appear in
> `pi --list-models` and Ctrl+P cycling, but only the **prefixed** ones are
> invocable with on-demand throughput. Picking the bare one fails with:
>
> ```
> Validation error: Invocation of model ID anthropic.claude-sonnet-5 with
> on-demand throughput isn't supported. Retry your request with the ID or ARN
> of an inference profile that contains this model.
> ```
>
> Hit this on any model, add the `us.` prefix. All other launch scripts here
> (`my-pi.sh`, `my-pi-haiku.sh`) already do this — match them.

**Via LiteLLM proxy (`my-pi-litellm.sh`):**
```bash
export AWS_PROFILE=saml && \
export GITHUB_PERSONAL_ACCESS_TOKEN=<your-gh-token> && \
export LITELLM_BASE_URL=http://localhost:4000 && \
export LITELLM_API_KEY=sk-1234 && \
pi --no-themes --provider litellm --model opus-4-6 $1
```

Usage:
```bash
# Normal start
./my-pi-litellm.sh

# Continue last session
./my-pi-litellm.sh --continue
```

> **Note:** LiteLLM proxy must be running first: `litellm --config ~/litellm_config.yaml`

### Pi Extensions

Installed via `pi install npm:<package>`. Check what's installed: `pi list`.

| Extension | Purpose |
|---|---|
| `pi-mcp-adapter` | Bridges pi to MCP servers (Atlassian, GitHub, etc.) via `~/.config/mcp/mcp.json` |
| `pi-web-access` | Web search / fetch_content / get_search_content tools |
| `pi-subagents` | Subagent orchestration (single/chain/parallel delegation) |
| `pi-clear` | Context/session clearing utility |
| `pi-provider-litellm` | LiteLLM proxy provider integration (auto-discovers models) |
| `@petechu/pi-extension-toggle` | Enable/disable installed extensions, skills, prompts, and themes from an interactive picker inside pi — `/extension-toggle` or `Ctrl+Shift+E` |
| `pi-footer` | Configurable multi-line footer/statusline — model, provider, context usage (bar + %), tokens, cost, git state, session activity, extension statuses. Compact, plain, or powerline styles. Replaced `pi-context-footer` (removed — less configurable). |

**`MCP_UI_VIEWER=none`** (`~/.zshrc`) — `pi-mcp-adapter` 2.31+ added "MCP Apps":
MCP tools can declare an interactive UI (`_meta.ui.resourceUri`) that opens in
a browser tab or native WKWebView (via optional `glimpseui`). Atlassian's
`transitionJiraIssue` triggers one of these and it's been flaky ("Connection
lost", blank page). `MCP_UI_VIEWER=none` suppresses the popup window
entirely — tool calls still run and return their result inline as text, no
browser/webview opens. Other values: `browser` (force browser tab),
`glimpse` (require native rendering, needs `pi install npm:glimpseui`).

### Custom Extensions

Global, auto-discovered extensions live in `~/.pi/agent/extensions/*.ts` (`/reload` picks up changes without a full restart). Unlike the npm-installed ones above, these are local files, not installed via `pi install`.

As of this writing there are no purely-personal local extensions left here —
the one that used to live in this repo (`compaction-progress.ts`, a cosmetic
progress bar during pi's native session compaction) has been moved into the
team-shared package **[integralads/ias-pi-extensions](https://github.com/integralads/ias-pi-extensions)**
and is installed via `pi install git:github.com/integralads/ias-pi-extensions`
instead of a loose file here. See that repo's own README for what's in it
and how to install/filter individual extensions/skills/prompts.

> **Install only what you want from that package.** `pi install <path>` pulls in
> *every* extension/skill/prompt in the package — which silently broke this
> machine's footer once, because the package's bundled `status-footer` extension
> collided with the separately-installed `pi-footer`. Fix: make the
> `settings.json` `packages` entry an object with glob filters instead of a bare
> string, e.g.
> ```json
> { "source": "../../Documents/Projects/GitHub/IAS/ias-pi-extensions",
>   "extensions": ["extensions/compaction-progress.ts"],
>   "skills": [], "prompts": [] }
> ```
> Omitted key = load all of that type; `[]` = load none. `pi list` shows the
> entry as `(filtered)`. `pi config` offers the same thing interactively.

**How the compaction bar estimates progress.** pi exposes no incremental
compaction-progress event (requested upstream as `earendil-works/pi#10674`,
declined), and no provider API declares output length in advance — so the
percentage is necessarily an elapsed-time curve, not a measurement. Two
design details worth keeping, both learned from real failures:

- The curve is anchored to the start of compaction and **always moves**. An
  earlier version anchored to the first stream chunk instead; some
  provider/transport combos (observed on Bedrock) emit no per-chunk event for
  the compaction call at all, so the bar sat frozen at 0% for the whole run and
  looked hung — which caused a perfectly healthy compaction to be cancelled.
  Stream chunks are now used only as a *confidence* signal (bar capped at 40%
  until any activity is observed, then 95%), never to gate motion.
- Assume the duration estimate from the user's **own history** rather than a
  fixed constant. Each successfully completed compaction records its real
  `{tokensBefore, durationMs}` to `~/.pi/agent/compaction-progress-history.json`
  (capped at 20 entries, atomic writes, aborted/failed runs never recorded);
  with 3+ samples the assumed rate is the median of observed tokens/sec. The
  earlier fixed `tokens/1500` heuristic assumed at most 15s, so on a real
  ~2-minute compaction of a 128k-token context the bar raced to its cap and
  then flatlined for the remainder — reading as "stuck" when it was accurate.

### Local Models (Ollama + LM Studio)

### Databricks

CLI installed via Homebrew's official tap (`brew install databricks`, not
pip's deprecated `databricks-cli`) — see `CLI Tools` table above.

**Auth profiles** (`~/.databrickscfg`, one OAuth login per workspace via
`databricks auth login --profile <name> --host <workspace-url>`):

| Profile | Workspace | Purpose |
|---|---|---|
| `claude` (default) | `ias-programmatic-dev.cloud.databricks.com` | Dev |
| `prod` | `ias-programmatic-prod.cloud.databricks.com` | Prod — URL inferred from the dev hostname's naming pattern, confirmed via DNS/HTTP before use |

Each profile's OAuth session is independent — `databricks auth token -p <profile>`
mints/refreshes an access token from the CLI's own credential cache, no manual
token copy-paste needed.

**Skills**: the official [`databricks/databricks-agent-skills`](https://github.com/databricks/databricks-agent-skills)
repo's full stable skill set (30 skills — `databricks-core`, `databricks-dbsql`,
`databricks-jobs`, `databricks-unity-catalog`, `databricks-apps`, etc.) is
vendored into `~/.agents/skills/` (not tracked in this repo — pulled directly
from upstream). Not installed via `databricks aitools install` since pi isn't
in its auto-detected agent list, but the skills are plain `SKILL.md` files
following the same open Agent Skills standard pi implements, so they load
fine when copied in manually. Re-sync by re-copying `skills/databricks-*`
from that repo's `skills/` directory (not `skills/databricks-*/`  — the
trailing slash makes `cp -R` merge dir *contents* into the destination
instead of copying the directory itself, which silently corrupts multiple
skills sharing generic filenames like `SKILL.md`).

**MCP**: two lazy-connect entries in `~/.config/mcp/mcp.json`, pointing at
Databricks' first-party **managed MCP servers** (Public Preview, not
deprecated — that status applies only to the community `databrickslabs/mcp`
repo's older Unity Catalog server, which explicitly recommends the managed
servers as its replacement):

```json
"databricks-sql-dev": {
  "url": "https://ias-programmatic-dev.cloud.databricks.com/api/2.0/mcp/sql",
  "auth": "bearer",
  "bearerToken": "!databricks auth token -p claude -o json | jq -r .access_token",
  "lifecycle": "lazy"
},
"databricks-sql-prod": {
  "url": "https://ias-programmatic-prod.cloud.databricks.com/api/2.0/mcp/sql",
  "auth": "bearer",
  "bearerToken": "!databricks auth token -p prod -o json | jq -r .access_token",
  "lifecycle": "lazy"
}
```

Key design point: `bearerToken` uses pi-mcp-adapter's `!command` prefix to
**mint a fresh OAuth token on every connect** rather than a hardcoded PAT —
pulls straight from the CLI's own refreshable credential cache, so it never
goes stale like a pasted-in static token would. Each of dev/prod uses its own
profile (`-p claude` vs `-p prod`), so there's no risk of a stale/shared
credential crossing environments. Tool names are namespaced per server
(`databricks_sql_dev_execute_sql` vs `databricks_sql_prod_execute_sql`), so
there's no ambiguity about which environment a query actually hits.

Other managed-MCP server types exist (Genie, AI Search, Unity Catalog
functions) with different URL patterns under the same `/api/2.0/mcp/*`
family — SQL was chosen first since it doesn't require pre-picking a
catalog/schema/Genie space up front.


Both run OpenAI-compatible local servers and are wired into pi via `~/.pi/agent/models.json` (not the litellm extension, since these are direct local servers).

**Ollama** — `http://localhost:11434/v1`
```bash
brew install ollama
ollama serve
ollama pull hf.co/Qwen/Qwen3-30B-A3B-GGUF:Q5_K_M
```

**LM Studio** — `http://localhost:1234/v1`
- Install the LM Studio app, load a model, then in the **Developer/Local Server** tab click **Start Server**
- Confirm the exact model id being served: `curl -s http://localhost:1234/v1/models`

**`~/.pi/agent/models.json`:**
```json
{
  "providers": {
    "lmstudio": {
      "baseUrl": "http://localhost:1234/v1",
      "api": "openai-completions",
      "apiKey": "lm-studio",
      "compat": {
        "supportsDeveloperRole": false,
        "supportsReasoningEffort": false
      },
      "models": [
        {
          "id": "qwen/qwen3.6-27b",
          "name": "Qwen3.6 27B (LM Studio)",
          "reasoning": true,
          "input": ["text"],
          "contextWindow": 128000,
          "maxTokens": 32768,
          "cost": { "input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0 }
        }
      ]
    },
    "ollama": {
      "baseUrl": "http://localhost:11434/v1",
      "api": "openai-completions",
      "apiKey": "ollama",
      "compat": {
        "supportsDeveloperRole": false,
        "supportsReasoningEffort": false
      },
      "models": [
        {
          "id": "hf.co/bartowski/Qwen2.5-Coder-32B-Instruct-GGUF:Q6_K",
          "name": "Qwen2.5 Coder 32B (Local)",
          "reasoning": false,
          "input": ["text"],
          "contextWindow": 32768,
          "maxTokens": 8192,
          "cost": { "input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0 }
        },
        {
          "id": "hf.co/Qwen/Qwen3-30B-A3B-GGUF:Q5_K_M",
          "name": "Qwen3 30B A3B (Local)",
          "reasoning": true,
          "input": ["text"],
          "contextWindow": 40960,
          "maxTokens": 32768,
          "cost": { "input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0 },
          "compat": {
            "thinkingFormat": "qwen-chat-template",
            "chatTemplateKwargs": {
              "enable_thinking": { "$var": "thinking.enabled" }
            }
          }
        }
      ]
    }
  }
}
```

Usage:
```bash
pi --provider ollama --model "hf.co/Qwen/Qwen3-30B-A3B-GGUF:Q5_K_M"
pi --provider lmstudio --model "qwen/qwen3.6-27b"
```
Or pick from `/model` inside a running pi session (requires a fresh session/restart to pick up new local servers — there's no live provider-refresh command for these, unlike LiteLLM's `/litellm-refresh`).

> **Note:** LM Studio's served model `id` changes whenever a different model is loaded in the app — re-check with `curl http://localhost:1234/v1/models` and update `models.json` if you swap models.
>
> **Note:** If you change the context size for a loaded model in LM Studio's UI, `contextWindow` in `models.json` won't auto-update. Check the actual loaded value and sync it:
> ```bash
> curl -s http://localhost:1234/api/v0/models | grep -A2 loaded_context_length
> ```

## cmux (experimental, alongside WezTerm)

Native macOS terminal app (Swift/AppKit, `libghostty` rendering), built around
running multiple AI coding agents in parallel — vertical-tab sidebar with git
branch/PR status per workspace, notification rings, in-app browser. Installed
purely additively, same philosophy as Zellij: **not** a replacement for
WezTerm, kept around to try for multi-agent-parallel workflows specifically.

```bash
brew tap manaflow-ai/cmux
brew install cmux   # needs sudo password interactively for the /Applications move
```

Reads Ghostty's config format (not `wezterm.lua`) for font/theme, since it's
built on Ghostty's rendering engine: `~/.config/ghostty/config`

```
font-family = JetBrainsMono Nerd Font
font-size = 14
theme = JetBrains Darcula
```

- Font matches WezTerm's choice for consistency.
- Theme: tried Ghostty's bundled `TokyoNight Storm` first to match WezTerm's
  Tokyo Night scheme, but it read as too purple side-by-side; landed on
  `JetBrains Darcula` (also bundled) instead, which ended up close to cmux's
  own native default anyway. Note: Darcula is technically JetBrains' *legacy*
  dark theme now — current IntelliJ default is a separate, unnamed-in-Ghostty
  "Dark" scheme — didn't chase pixel-exact match since Darcula already looked
  fine.
- `theme`/`font-family` only affect terminal *pane content*. cmux's native
  sidebar/chrome is a separate macOS UI layer with its own light/dark
  appearance handling — check cmux's own Settings if that ever looks
  mismatched against the terminal theme.
- Workspaces/panes/agent sessions persist across quit by default
  (`terminal.autoResumeAgentSessions`); `app.confirmQuit` guards against
  losing them accidentally.
- What you'd lose fully switching WezTerm+Zellij to cmux (not done, evaluated
  only): Lua config power (cmux config is flatter JSON), the exact
  Ctrl+letter keybinding-collision exercise already solved for Zellij would
  need redoing for cmux's default `ctrl+b`-prefix chords, and project
  maturity (launched Feb 2026, thousands of open GitHub issues at last check).

## Shell Configuration

- **Shell:** zsh
- **Prompt:** Starship (`~/.config/starship.toml`)
- **AWS:** `~/.aws/credentials` with profiles: `default`, `ias-dev`, `saml`, `ias-prod`
- **AWS default profile:** `saml` (set in `~/.zshrc`)
- **Helper:** `awsp <profile>` to switch AWS profiles

> **Terminal.app renders Starship glyphs as boxes** (▯ with `?`). Starship
> emits Nerd Font codepoints; Terminal.app's profile uses a plain system font
> with no glyphs for them, so they fall back to "tofu". Other terminals here
> (Ghostty, WezTerm, cmux) are already configured with `JetBrainsMono Nerd Font`.
> Terminal.app has **no config file or CLI for this** — set it in the GUI:
> Settings (⌘,) → Profiles → your profile → Text → Font → *Change…* →
> `JetBrainsMono Nerd Font` 14, then **Default** to apply to new windows.

## Neovim Plugins (managed by lazy.nvim)

See `init.lua` for the full config. Key plugins:
- **LSP:** nvim-lspconfig, nvim-jdtls (Java + Lombok), Mason
- **Completion:** nvim-cmp
- **Debug:** nvim-dap + java-debug-adapter + java-test
- **DB:** vim-dadbod-ui (requires native DB CLIs like `mysql`/`psql` on `PATH`
  for `vim-dadbod-completion` to work — e.g. `brew install mysql-client`)
- **Git:** gitsigns, lazygit (via toggleterm)
- **UI:** jb.nvim (JetBrains dark theme), lualine, neo-tree, telescope

