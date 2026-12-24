# 贡献与测试

当前开发目标是让普通 Windows 用户在本地完成多后端接入。请优先保持安装简单，避免把个人配置写进源码。提交时说明改动、使用场景及验证步骤。

## 快速测试

在 Python 3.12 测试环境、Node.js 环境中，从仓库根目录运行以下命令。

```sh
python -m pip install PyYAML==6.0.3
python -m unittest discover -s tests -v
node --check app/web/desk.js
```

单元测试使用临时目录和回环 HTTP 服务。非 Windows 环境跳过 DPAPI 验证。集成测试使用模拟后端，不需要 GPU、真实密钥或权重。

| 文件 | 验证内容 |
| --- | --- |
| `tests/test_desk.py` | 配置、鉴权、去重、撤销、监听地址、模型发现 |
| `tests/browser_smoke.py` | 在已安装 Playwright 和 Chromium 的环境下运行管理页 |
| `tests/windows_smoke.py` | 使用独立 Windows 虚拟环境中的真实 LiteLLM 代理访问模拟聊天后端 |
| `.github/workflows/ci.yml` | 各平台依赖及运行命令 |

## 代码位置

- `app/routes.py` 处理模型、别名、地址校验和临时配置生成。
- `app/store.py` 管理本地账户加密和原子写入。
- `app/server.py` 与 `app/web/` 提供本机管理页。
- `app/__main__.py` 负责进程启动、鉴权检查和密钥操作。

新增预设时请确认协议和默认路径，使用模拟数据补充发现测试。提交前执行 `git diff --cached --check` 并检查新增文件。请只提交脱敏的示例。
