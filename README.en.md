![OnePort Desk · Local model gateway for Windows](docs/cover.svg)

<p align="center">
  <a href="README.md">简体中文</a> · <strong>English</strong>　｜　<a href="#quick-start">Quick start</a> · <a href="#connect-another-backend">Backends</a> · <a href="#troubleshooting">Troubleshooting</a>
</p>

<p align="center">
  <a href="https://github.com/Afishfishfish/oneport-desk/actions/workflows/ci.yml"><img alt="Tests" src="https://github.com/Afishfishfish/oneport-desk/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-1769aa">
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-346880">
  <img alt="v0.1.0-alpha.1" src="https://img.shields.io/badge/preview-v0.1.0--alpha.1-087b70">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-516574"></a>
</p>

<h1 align="center">
  <img src="docs/OnePort-Logo.png" width="100" alt="OnePort Desk Logo">
  <br>
  OnePort Desk
</h1>

**Use Ollama, Strata and LM Studio from one OpenAI-compatible endpoint. Change the model in your chat client and keep the same URL and key.**

OnePort Desk is a Windows launcher and local model manager for [LiteLLM Proxy](https://github.com/BerriAI/litellm). Pick models in a browser, assign short names and start the gateway. Your existing inference servers continue to load and run the models.

**[Download the main branch](https://github.com/Afishfishfish/oneport-desk/archive/refs/heads/main.zip)** · [Test runs](https://github.com/Afishfishfish/oneport-desk/actions) · [Report an issue](https://github.com/Afishfishfish/oneport-desk/issues)

## Try the interface offline

![Illustration of the Chinese interface with three configured aliases and one selected Ollama model](docs/panel.png)

*Interface illustration with sample data.* Extract the ZIP and open [docs/demo.html](docs/demo.html) locally. Click **添加所选模型** to add the selected model as `daily`. Try **改名** to rename it and **撤销上次修改** to undo. The demo uses in-memory samples and resets on reload. It never needs a key or a running server.

## Quick start

You need a Windows 10/11 x64 PC, a browser, internet access for setup and at least one working chat model. The current interface is in Simplified Chinese. The launcher runs without Docker or PostgreSQL.

1. Extract the whole ZIP and double-click **Install.cmd**. The installer looks for [uv](https://docs.astral.sh/uv/), tries WinGet if necessary, and sets up Python 3.12 and dependencies for your Windows account.
2. In the management page, choose **Ollama → 获取模型** (fetch models). Select an installed chat model. Change its client alias to `local-chat` and click **添加所选模型** (add selected).
3. Run **Start.cmd** and keep the window open. Look for `GATEWAY OK` and your alias. Stop the gateway with Ctrl+C.
4. Run **Copy-Key.cmd**. Add an OpenAI-compatible provider in your own copy of Cherry Studio or another Chat Completions client.

| Client setting | Value |
| --- | --- |
| Base URL | `http://127.0.0.1:4000/v1` |
| API key | Paste the gateway administrator key. Clear your clipboard and its history afterwards. |
| Model ID | `local-chat` |
| Request format | OpenAI Chat Completions |

Send a short message. The model list confirms that the alias is registered. A reply verifies that a request reached the model and came back.

## Connect another backend

Run **Manage.cmd**, select **Strata** and check the base URL. Enter the backend key if required. Click **获取模型**. If the server returns `unsloth-q8_0`, keep that ID and set the client alias to `strata-q8`. Save, stop the gateway with Ctrl+C and restart **Start.cmd**. Refresh the model list in the client.

```mermaid
flowchart TD
    C["Cherry Studio or another client"] -->|"Alias and gateway key"| G["LiteLLM Proxy · 4000"]
    M["Local management page"] -.->|"Saved routes applied on restart"| G
    G -->|"local-chat"| O["Ollama · 11434"]
    G -->|"strata-q8"| S["Strata · 47831"]
    G -->|"local-code"| L["LM Studio · 1234"]
```

The management window can close while the gateway keeps running. It only listens on loopback and expires after 30 idle minutes. Each backend controls its own compute, memory use and concurrency.

### Connection presets

These are editable examples. Check your server's actual configuration. A preset does not guarantee compatibility with every server version.

| Preset | Example base URL | Discovery path |
| --- | --- | --- |
| Ollama native | `http://127.0.0.1:11434` | `/api/tags` |
| Strata | `http://127.0.0.1:47831/v1` | `/v1/models` |
| Unsloth Studio | `http://127.0.0.1:8888/v1` | `/v1/models` |
| LM Studio | `http://127.0.0.1:1234/v1` | `/v1/models` |
| llama.cpp | `http://127.0.0.1:8080/v1` | `/v1/models` |
| vLLM | `http://127.0.0.1:8000/v1` | `/v1/models` |

- **Base URL** — OpenAI-compatible discovery appends `/models`. Keep `/v1` if the backend uses `/v1/models`. Omit it for `/models` or native Ollama. Leave out `/chat/completions`.
- **Model ID** — Keep the server's exact ID. OnePort Desk adds the `openai/` or `ollama_chat/` provider prefix. Assign a unique client alias to each route.
- **Manual entry** — Choose **手动添加** if the service has no model list. Custom prefixes work with [LiteLLM providers](https://docs.litellm.ai/docs/providers) configurable through `model`, `api_base` and `api_key`.
- **Credentials** — Provide the upstream key only in the management page. The separate gateway administrator key belongs in your own chat client. Use anonymous access only for backends configured to accept it.

<details>
<summary><strong>Check a real chat request in Windows PowerShell 5.1</strong></summary>

Run the entire block first. When prompted, double-click **Copy-Key.cmd**, return to PowerShell and press Enter. The example assumes the default port and the alias `local-chat`.

```powershell
& {
    $ErrorActionPreference = "Stop"
    # Copy the key after the prompt appears
    $null = Read-Host "Run Copy-Key.cmd, then press Enter"
    $key = (Get-Clipboard -Raw).Trim()
    if (-not $key.StartsWith("sk-")) { throw "Check gateway key" }
    Set-Clipboard -Value " "
    $headers = @{ Authorization = "Bearer $key" }
    $base = "http://127.0.0.1:4000/v1"

    # List registered aliases
    $models = Invoke-RestMethod -Uri "$base/models" -Headers $headers
    $models.data | Select-Object id

    # Send a real chat request to the selected model
    $body = @{
        model = "local-chat"
        messages = @(@{ role = "user"; content = "Reply with OK." })
        stream = $false
    } | ConvertTo-Json -Depth 5
    $options = @{
        Uri = "$base/chat/completions"
        Method = "Post"
        Headers = $headers
        ContentType = "application/json; charset=utf-8"
        Body = [Text.Encoding]::UTF8.GetBytes($body)
        TimeoutSec = 300
    }
    $reply = Invoke-RestMethod @options
    $reply.choices[0].message.content
}
```

</details>

## Daily use

| Task | Action |
| --- | --- |
| Start or stop | Run `Start.cmd` or press Ctrl+C in its terminal |
| Rename, remove or undo | Open `Manage.cmd`. Removal keeps model files. Undo restores the previous configuration once. |
| Replace a backend address or key | Remove the route, add it again and reuse its alias |
| Copy the gateway key | Run `Copy-Key.cmd` |
| Rotate the gateway key | Close the management window, run `Rotate-Key.cmd` and enter `YES`. Restart the gateway and update your clients. |
| Upgrade | Exit both windows, extract the new version and run `Install.cmd` |

**Restart the gateway after changes to routes, addresses, ports or credentials.**

### Personal LAN access

The default listener is `127.0.0.1:4000` so Ollama can keep port `11434`. Under **更改监听地址和端口** (change listening address and port), enter the server's private IPv4 address and a free port, save and restart. Restrict the firewall rule to your own trusted client IPs. On the other device, use the client URL displayed in the management page.

> This preview uses HTTP and one administrator key. Keep it on trusted devices and networks. Never expose it directly to the public internet or give the administrator key to other users. The launcher does not change your firewall. See [SECURITY.md](SECURITY.md).

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Installer cannot find uv | [Install uv](https://docs.astral.sh/uv/getting-started/installation/) and reopen `Install.cmd` |
| Management page unavailable | Run `Manage.cmd` and use the fresh private URL in its terminal |
| 401 while fetching models | Verify the backend URL and upstream key |
| 401 from your chat client | Refresh the gateway key with `Copy-Key.cmd` |
| Models appear but requests fail | Check the model ID and send a chat request directly to the backend |
| Busy port or stale model list | Stop the previous instance, verify the port, restart and refresh the client |

The runtime and encrypted configuration live under `%LOCALAPPDATA%\OnePortDesk`. Copies running under the same Windows account share that directory. Re-enter routes from older `config.yaml` files in the manager. Before resetting Windows or switching accounts, record endpoint addresses and model IDs and make sure you can recover the original backend credentials. Windows account encryption can prevent recovery on another system.

## Tests and license

[CI](.github/workflows/ci.yml) runs LiteLLM against a simulated backend on Windows and exercises the management UI with Chromium on Ubuntu. Real model compatibility depends on each backend.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT license](LICENSE)

OnePort Desk is an independent project. Thanks to [LiteLLM](https://github.com/BerriAI/litellm) for routing and [uv](https://github.com/astral-sh/uv) for Python environment management. Dependencies and models retain their own licenses.
