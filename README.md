![OnePort Desk · Windows 本地模型网关](docs/cover.svg)

<p align="center">
  <strong>简体中文</strong> · <a href="README.en.md">English</a>　｜　<a href="#快速开始">快速开始</a> · <a href="#接入其他服务">接入其他服务</a> · <a href="#常见问题">常见问题</a>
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

**把 Ollama、Strata 和 LM Studio 接到同一个地址，在 Cherry Studio 里选模型就能切换服务。**

我最初只想解决一个麻烦。Ollama 在 `11434`，Strata 在 `47831`，每多装一个推理工具，我都得在聊天软件里再配一次地址和密钥。后来我给模型取了别名，把端口和后端密钥留给网关管理。

OnePort Desk 把这套配置做成了 Windows 上的本地管理页。你可以勾选多个模型、改别名、撤销上次修改。客户端只需记住一个地址 `http://127.0.0.1:4000/v1`。请求由 [LiteLLM](https://github.com/BerriAI/litellm) 转发。

**[下载 main 分支源码 ZIP](https://github.com/Afishfishfish/oneport-desk/archive/refs/heads/main.zip)**　·　[查看测试](https://github.com/Afishfishfish/oneport-desk/actions)　·　[反馈问题](https://github.com/Afishfishfish/oneport-desk/issues)

## 先试试管理页

![管理页示意图。左侧有来自三个后端的模型，右侧勾选了一个 Ollama 模型，别名为 daily。](docs/panel.png)

*界面示意图，使用示例数据。* 下载并解压项目，双击 [docs/demo.html](docs/demo.html)，点击「添加所选模型」，观察左侧增加的 `daily`，再试试改名和撤销。演示页离线运行，刷新即重置，无需安装依赖或输入密钥。

## 快速开始

准备一台 Windows 10/11 x64 电脑和一个已经能对话的推理服务。下面以 Ollama 为例。首次安装需要联网下载依赖，无需 Docker 或 PostgreSQL。模型文件和推理服务仍由各自的软件管理。

### 1. 安装并添加模型

1. 完整解压项目，在含有 `README.md` 的目录双击 **Install.cmd**。它会查找 [uv](https://docs.astral.sh/uv/)，缺少时尝试用 WinGet 安装，再创建 Python 3.12 环境并安装依赖。
2. 管理页打开后，点击 **Ollama → 获取模型**。勾选本机已有的一个聊天模型，把「客户端别名」改成 `local-chat`，点击 **添加所选模型**。
3. 双击 **Start.cmd**。看到 `GATEWAY OK` 和 `local-chat` 后，保留这个窗口。用 Ctrl+C 可以停止网关。

### 2. 连接 Cherry Studio

双击 **Copy-Key.cmd**，在自己的 Cherry Studio 中新增一个 OpenAI 兼容服务。

| 设置项 | 填写内容 |
| --- | --- |
| 接口类型 | OpenAI 兼容，Chat Completions |
| API 基础地址 | `http://127.0.0.1:4000/v1` |
| API Key | 粘贴刚复制的网关管理员密钥，用完清理剪贴板和历史记录 |
| 模型 ID | `local-chat` |

选中 `local-chat`，发送一句“只回答 OK”。看到模型列表说明网关已登记别名，收到对话回复才能确认后端也接通了。

### 3. 接入第二个模型

双击 **Manage.cmd**，选 **Strata**，核对地址，按后端要求填写密钥。点击 **获取模型**。假设列表返回 `unsloth-q8_0`，保留这个 ID，把别名改成 `strata-q8` 并保存。

**在网关窗口按 Ctrl+C，再双击 Start.cmd。** 刷新 Cherry Studio 的模型列表。现在选 `local-chat` 会调用 Ollama，选 `strata-q8` 会调用 Strata，客户端地址和密钥都不用改。

## 一条消息如何找到模型

```mermaid
flowchart TD
    C["Cherry Studio 或其他客户端"] -->|"模型别名 · 网关密钥"| G["LiteLLM Proxy · 4000"]
    M["OnePort Desk 本机管理页"] -.->|"保存路由，重启后生效"| G
    G -->|"local-chat"| O["Ollama · 11434"]
    G -->|"strata-q8"| S["Strata · 47831"]
    G -->|"local-code"| L["LM Studio · 1234"]
```

管理页负责保存配置，LiteLLM 按别名转发请求，对应的推理服务执行计算。关闭管理页后可以继续对话。统一端口不会合并显存，也不会自动启动后端或提高模型并发能力。

## 接入其他服务

以下是面板的预填地址。按各服务实际显示的地址修改，端口可以不同。预设仅用于快速填写，具体可用功能取决于后端版本。

| 服务 | API 基础地址示例 | 获取模型时访问 |
| --- | --- | --- |
| Ollama 原生 | `http://127.0.0.1:11434` | `/api/tags` |
| Strata | `http://127.0.0.1:47831/v1` | `/v1/models` |
| Unsloth Studio | `http://127.0.0.1:8888/v1` | `/v1/models` |
| LM Studio | `http://127.0.0.1:1234/v1` | `/v1/models` |
| llama.cpp | `http://127.0.0.1:8080/v1` | `/v1/models` |
| vLLM | `http://127.0.0.1:8000/v1` | `/v1/models` |

<details>
<summary><strong>地址要不要加 /v1？模型 ID 和别名怎么填？</strong></summary>

- **基础地址**。OpenAI 兼容接口会在基础地址后加 `/models`。如果后端提供 `/v1/models`，就保留 `/v1`。如果提供 `/models`，就填到端口为止。Ollama 原生接口通常填到端口。不要附加 `/chat/completions`。
- **后端模型 ID**。使用服务返回的原始名称，保留大小写、冒号和下划线。程序会按所选协议添加 `openai/` 或 `ollama_chat/` 前缀。
- **客户端别名**。用自己好记的名字，每个别名只对应一条路由。更换后端时移除旧条目，再用相同别名添加新条目，可以沿用客户端配置。
- **没有模型列表**。选「手动添加」，填写真实 ID 和别名。「自定义前缀」只适用于可通过 `model`、`api_base`、`api_key` 配置的 [LiteLLM 提供商](https://docs.litellm.ai/docs/providers)。

</details>

<details>
<summary><strong>两种 API Key 分别填在哪里？</strong></summary>

| 密钥 | 从哪里来 | 在哪里用 |
| --- | --- | --- |
| 后端 API Key | Strata 等推理服务的设置页 | OnePort Desk 的「后端 API Key」 |
| 网关管理员密钥 | 首次运行自动生成，双击 `Copy-Key.cmd` 复制 | 你自己的 Cherry Studio 或脚本 |

新后端明确允许免密访问时，才选择免密。已有同协议、同地址的配置可沿用已有密钥。更换后端密钥需要重新添加对应条目。网关管理员密钥仅供本人使用。

</details>

<details>
<summary><strong>用 Windows PowerShell 5.1 测试一次请求</strong></summary>

先把整段代码粘贴到 PowerShell 并执行。看到提示后再双击 `Copy-Key.cmd`，回到 PowerShell 按回车。这样复制代码就不会覆盖密钥。示例使用本机默认端口和前文的别名。

```powershell
& {
    $ErrorActionPreference = "Stop"
    # 在提示出现后再复制密钥
    $null = Read-Host "Run Copy-Key.cmd, then press Enter"
    $key = (Get-Clipboard -Raw).Trim()
    if (-not $key.StartsWith("sk-")) { throw "Check gateway key" }
    Set-Clipboard -Value " "
    $headers = @{ Authorization = "Bearer $key" }
    $base = "http://127.0.0.1:4000/v1"

    # 第一次请求检查模型列表
    $models = Invoke-RestMethod -Uri "$base/models" -Headers $headers
    $models.data | Select-Object id

    # 第二次请求会实际调用所选模型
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

## 日常使用

| 要做的事 | 操作 |
| --- | --- |
| 启动或停止 | 双击 `Start.cmd` 启动，按 Ctrl+C 停止 |
| 改名、移除、撤销一次 | 双击 `Manage.cmd`。移除网关条目会保留模型文件 |
| 复制网关密钥 | 双击 `Copy-Key.cmd` |
| 轮换网关密钥 | 关闭管理窗口，运行 `Rotate-Key.cmd` 并输入 `YES`。重启网关，更新自己的客户端 |
| 更新依赖 | 退出管理页和网关，解压新版后运行 `Install.cmd` |

保存模型、地址、端口或密钥后都需要重启网关。管理页仅限本机，闲置 30 分钟后会退出。

### 在自己的另一台设备上使用

默认仅监听 `127.0.0.1:4000`，能与默认端口为 `11434` 的 Ollama 共存。需要局域网访问时，在管理页展开「更改监听地址和端口」，填写服务器在可信网络中的私有 IPv4 和空闲端口，保存并重启。防火墙只放行自己设备的来源 IP。客户端使用面板显示的新地址。

> **本版使用 HTTP 和单个管理员密钥。** 仅在受信任设备和网络间使用。请勿开放公网或将管理员密钥发给其他人。程序不会自动修改防火墙。详见 [安全说明](SECURITY.md)。

## 常见问题

| 现象 | 先检查什么 |
| --- | --- |
| 安装时找不到 uv | 安装 [uv](https://docs.astral.sh/uv/getting-started/installation/) 后，重新打开 `Install.cmd` |
| 管理页打不开 | 打开 `Manage.cmd`，使用新窗口里的临时链接，不要分享链接 |
| 获取模型时报 401 | 检查面板中的后端地址和后端密钥 |
| Cherry Studio 报 401 | 用 `Copy-Key.cmd` 更新客户端的网关密钥 |
| 能看到模型但无法对话 | 在后端直接请求该模型，核对真实 ID、加载状态和聊天接口 |
| 端口占用或列表没更新 | 停止旧网关，核对端口，重启后刷新客户端 |

运行环境和加密配置位于 `%LOCALAPPDATA%\OnePortDesk`。同一账户的多份源码默认共用此目录。旧版手写的 `config.yaml` 需要在面板中重新录入。重装系统或更换账户前，记下服务地址和模型 ID，确认能从各后端重新取得密钥。Windows 账户加密文件可能无法跨系统恢复。

## 测试与许可

[自动化测试](.github/workflows/ci.yml) 在 Windows 上用真实 LiteLLM 进程转发到模拟后端，在 Ubuntu 上用 Chromium 测试管理页。各推理服务的真实模型仍需单独验证。

[贡献指南](CONTRIBUTING.md) · [安全说明](SECURITY.md) · [MIT 许可证](LICENSE)

OnePort Desk 是独立项目。感谢 [LiteLLM](https://github.com/BerriAI/litellm) 提供网关能力，感谢 [uv](https://github.com/astral-sh/uv) 提供 Python 环境管理。依赖与模型各自遵循其许可。
