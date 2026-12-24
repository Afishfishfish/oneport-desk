# 首次发布清单

建议先建私有仓库，完成 Windows 实测后再公开。不要上传自己日常运行的网关目录。

## 1. 确认项目资料

| 项目 | 建议值 |
| --- | --- |
| Repository name | `oneport-desk` |
| Description | A Windows launcher and local model manager for LiteLLM. Connect Ollama, Strata and OpenAI-compatible services through one API endpoint. |
| Topics | `windows` · `litellm` · `ollama` · `local-llm` · `openai-compatible` · `llm-gateway` |
| 首个标签 | `v0.1.0-alpha.1`，勾选 Pre-release |

确认名称、MIT 授权和 LICENSE 的版权署名符合你的意愿，确认有权公开所用代码与图片。README 和文件名如有改动请同步更新。公开提交的作者名和邮箱也会对外显示，可选用 GitHub 提供的隐私邮箱。

## 2. 上传源码

**网页方式**　登录 [GitHub](https://github.com/new)，创建空白的 Private 仓库，跳过自动创建 README、许可证和 .gitignore。在仓库里选择上传已有文件，把解压后和 README 同一级的所有文件、文件夹拖进去。确认根目录能看到 README.md、Install.cmd、app 和 .github/workflows/ci.yml。不要只上传 ZIP。若网页遗漏隐藏文件或不能提交工作流，改用 Git 推送。

**命令行方式**　适用于已安装 Git、[GitHub CLI](https://cli.github.com/manual/gh_repo_create) 且尚未建仓的情况。解压后进入含 README.md 的目录，打开 PowerShell。按顺序执行，遇到错误先停止。

```powershell
gh auth login
git init -b main
git config user.name
git config user.email
git add .
git diff --cached --check
git diff --cached --name-only
```

核对作者信息和文件清单后执行。若已创建同名仓库，跳过下面的建仓命令，使用该仓库页面给出的推送指引。

```powershell
git commit -m "Initial OnePort Desk preview"
gh repo create oneport-desk --private --source=. --remote=origin --push
```

## 3. 对照验收

- [ ] 在仓库 Actions 页确认 Windows 与 Ubuntu 两项测试都通过。若未运行，请先确认工作流文件已上传且 Actions 已开启。
- [ ] 用没有旧配置的新 Windows 测试账户解压、安装。确认首次为空，再次运行保留设置。
- [ ] 连接至少一个真实后端。走完获取模型、批量添加、改名、撤销、重启，在 Cherry Studio 收到一次真实回复。
- [ ] 检查更换密钥后重启网关，旧密钥不能访问模型列表，新密钥可以。
- [ ] 用第二台可信设备验证可选的局域网模式，再恢复本机模式。确认管理页只能从本机打开。
- [ ] 确认仓库、提交历史、Actions 日志和展示图均无个人地址、密钥、临时管理链接或私人聊天。若误传密钥，先吊销，再处理历史。
- [ ] 按实测结果更新 README 的预览说明，并写清楚测试过的系统、推理服务和版本。

## 4. 公开并发布预览版

核对仓库 Settings 里的可见性设置。确认允许公开后再切换为 Public。在 Releases 新建预发布，选择已验收的提交，创建标签。可使用以下说明。

> **OnePort Desk v0.1.0-alpha.1 · Windows 预览版**
>
> 在浏览器中选择来自不同推理服务的模型，用一个地址接入 Cherry Studio。首版提供模型列表发现、批量添加、别名、单步撤销和本机密钥管理。
>
> 下载 Source code (zip)，完整解压，运行 Install.cmd。首次安装需要联网，推理服务和模型需自行准备。保存配置后请重启 Start.cmd。请勿将管理员密钥发送给其他人。
