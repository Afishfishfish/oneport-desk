![OnePort Desk｜把多个本地推理服务接到同一个 API 地址](docs/cover.svg)

# OnePort Desk

**在 Windows 上，把 Ollama、Strata、LM Studio 等服务接到一个 API 地址。** 在浏览器里选模型、改别名，客户端只配一次网关。底层转发由 [LiteLLM](https://github.com/BerriAI/litellm) 完成。

A Windows launcher and local model manager for LiteLLM Proxy. Discover models, assign aliases and use a single OpenAI-compatible endpoint.

**预览版 · v0.1.0-alpha.1**　界面为简体中文。请先用测试模型验证。Windows 安装和真实后端兼容性仍需实机验证。

## 为什么做这个小工具

我在同一台电脑上跑过几个推理服务。每换一个服务，就要在聊天软件里找端口、填密钥、记模型 ID。重装系统后，还得回忆哪些配置改过。

现在可以给模型取两个好记的名字，比如 `local-chat` 和 `strata-q8`。在 Cherry Studio 里选不同名字，就能切换到对应的服务。换模型时只要沿用原来的别名，客户端地址就可以保持不变。

| 想做什么 | 打开哪个文件 |
| --- | --- |
| 首次安装或补装依赖 | `Install.cmd` |
| 发现模型、批量添加、改名、移除、撤销上次修改 | `Manage.cmd` |
| 启动网关并检查模型列表与鉴权 | `Start.cmd` |
| 把网关管理员密钥复制到剪贴板 | `Copy-Key.cmd` |
| 重新生成管理员密钥 | 关闭管理窗口后运行 `Rotate-Key.cmd`，输入 `YES` |

## 第一次用，先接通一个模型

需要 Windows 10/11 x64、浏览器、可联网安装依赖的环境，以及至少一个能正常回答问题的推理服务。程序不下载模型，也不启动推理后端。此版本不依赖 Docker 或 PostgreSQL。

1. 在 GitHub 选择 **Code → Download ZIP**，完整解压到可长期保留的文件夹。使用日常 Windows 账户双击 **Install.cmd**。脚本会查找 [uv](https://docs.astral.sh/uv/)，缺少时尝试通过 WinGet 安装，再创建 Python 3.12 环境并安装依赖。若找不到 uv，按窗口提示安装后重新运行。
2. 等待管理页打开。以 Ollama 为例，点击 **Ollama → 获取模型**，勾选一个已经安装的模型，把客户端别名改成 `local-chat`，点击 **添加所选模型**。首次安装列表为空是正常的。
3. 双击 **Start.cmd**，看到 `GATEWAY OK` 和 `local-chat` 后保留这个窗口。若已运行旧实例，先在原窗口按 Ctrl+C 停止。**修改模型、地址、端口或网关密钥后，都要重启网关。**
4. 双击 **Copy-Key.cmd**。在自己的 Cherry Studio 中添加 OpenAI 兼容服务，填入下表内容。选择 `local-chat`，发送一句“只回答 OK”。能收到模型回复，才说明推理链路也已接通。

| 客户端字段 | 本机默认值 |
| --- | --- |
| 服务类型 | OpenAI 兼容，使用 Chat Completions |
| API 地址 | `http://127.0.0.1:4000/v1` |
| API Key | 粘贴刚复制的网关密钥，粘贴后清理剪贴板 |
| 模型 ID | `local-chat` 或你保存的别名 |

启动管理页和启动网关可以分开操作。管理页仅在本机可用，闲置 30 分钟会退出。关闭管理窗口不影响已启动的网关。

## 再接入其他服务

打开 **Manage.cmd**，按后端实际地址和密钥配置。下表是面板预填的示例，端口可以改。只有正在提供 API 的服务才能返回模型列表。

| 预设 | API 基础地址示例 | 获取列表时请求的路径 |
| --- | --- | --- |
| Ollama 原生 | `http://127.0.0.1:11434` | `/api/tags` |
| Strata | `http://127.0.0.1:47831/v1` | `/v1/models` |
| Unsloth Studio | `http://127.0.0.1:8888/v1` | `/v1/models` |
| LM Studio | `http://127.0.0.1:1234/v1` | `/v1/models` |
| llama.cpp | `http://127.0.0.1:8080/v1` | `/v1/models` |
| vLLM | `http://127.0.0.1:8000/v1` | `/v1/models` |

- **使用真实 ID**。如果 Strata 返回 `unsloth-q8_0`，后端模型 ID 就填 `unsloth-q8_0`，客户端别名可以填 `strata-q8`。工具会自动拼接 `openai/` 或 `ollama_chat/` 前缀。
- **基础地址按后端填写**。OpenAI 兼容服务若提供 `/models`，基础地址可写到端口为止。若提供 `/v1/models`，则保留 `/v1`。不要把 `/chat/completions` 也填进去。
- **两种密钥分开用**。面板里的后端密钥由推理服务签发。客户端用 OnePort Desk 生成的网关管理员密钥。选择免密只适用于明确允许匿名调用的后端。
- **手动添加**适用于没有列表接口的服务。自定义前缀仅适合能用 `model`、`api_base`、`api_key` 接入的 [LiteLLM 提供商](https://docs.litellm.ai/docs/providers)。预设不代表已逐个通过实机测试。
- **更换后端地址或密钥**时，移除对应旧条目后重新添加。移除不删除模型权重。撤销仅保留最近一次配置变更，无法撤销密钥轮换。

## 只想用 PowerShell 验证

先双击 **Copy-Key.cmd**，在本机 Windows PowerShell 5.1 中执行。下面的命令不会打印密钥。第一个请求检查路由，第二个请求会实际调用模型。

```powershell
$base = "http://127.0.0.1:4000/v1"
$headers = @{ Authorization = "Bearer " + (Get-Clipboard -Raw).Trim() }
Set-Clipboard -Value " "

# 查看网关中能用的别名
$models = Invoke-RestMethod -Uri "$base/models" -Headers $headers -ErrorAction Stop
$models.data | Select-Object id

# 用上面保存的别名发起一次简短对话
$body = @{
    model = "local-chat"
    messages = @(@{role = "user"; content = "Reply with OK."})
    stream = $false
} | ConvertTo-Json -Depth 6
$reply = Invoke-RestMethod -Method Post -Uri "$base/chat/completions" `
    -Headers $headers -ContentType "application/json; charset=utf-8" `
    -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 300 -ErrorAction Stop
$reply.choices[0].message.content
Remove-Variable headers
```

如果启用了剪贴板历史或云同步，请一并清理或关闭。

## 需要在自己的另一台设备上使用？

默认只监听 `127.0.0.1:4000`，以便与 Ollama 的 `11434` 并存。先在本机验证通过，再决定是否开放。

1. 运行 `ipconfig`，找到服务器连接可信网络的网卡 IPv4。
2. 在管理页展开 **更改监听地址和端口**，填本机私有 IPv4 和空闲端口，保存并重启。若原来的 `11434` 已空闲，也能改回这个端口。
3. 在 Windows 防火墙里只允许可信客户端的来源 IP 访问该 TCP 端口。程序不会代你添加规则。另一台设备使用管理页显示的客户端地址。
4. 如需收回共享，改回 `127.0.0.1` 并重启，移除之前手动添加的放行规则。

**请勿把网关直接映射到公网。** 本版使用 HTTP 和单个管理员密钥，适合本人在受信任设备间试用。多人授权、单独撤销、配额与审计需要另行配置。详见 [安全说明](SECURITY.md)。

## 配置、升级与常见问题

| 现象 | 优先检查 |
| --- | --- |
| 打不开管理页 | 保留管理窗口，用窗口里的临时地址在本机浏览器打开。旧链接会失效 |
| 获取模型时报 401 | 核对选中的后端、端口及后端密钥 |
| 列表有模型，对话失败 | 在后端直接测试该模型，核对真实 ID、加载状态和聊天接口 |
| 启动提示端口占用 | 关闭旧网关或改用空闲端口，避免把后端地址指回网关 |
| 配置保存后客户端没变化 | 重启 Start.cmd 并刷新客户端列表 |

运行环境和加密配置放在 `%LOCALAPPDATA%\OnePortDesk`。源码目录可以移动。同一 Windows 账户下的多份源码默认共用这些数据。旧版手写的 `config.yaml` 不会自动导入或覆盖，需要在面板中重新添加服务。

升级时先退出两个窗口，解压新版后再运行 Install.cmd。卸载前先记录模型 ID 和地址，并确认能从后端重新获得密钥。删除源码不会清除本地配置。删除上述运行目录会同时清除环境与配置。系统重置或换账户后，旧加密文件可能无法恢复。

## 参与开发

见 [贡献与测试](CONTRIBUTING.md) 和 [发布清单](docs/RELEASE.md)。本项目是独立工具，与各推理服务无官方隶属关系。项目代码使用 [MIT 许可证](LICENSE)，依赖与模型各自遵循其许可。
