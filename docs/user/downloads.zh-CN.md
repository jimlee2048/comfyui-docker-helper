# 下载模型

[English](downloads.md) | 简体中文

先决定什么时候下载文件。要在替换容器时保留下载内容，请[挂载存储](runtime.zh-CN.md#保留模型和下载状态)。

| 需求 | `[[files]]` 写在哪里 | 效果 |
| --- | --- | --- |
| 镜像内置模型 | `cdh.toml` | 下载失败会使构建失败。HTTP 条目也会成为运行时默认设置 |
| 在 GPU 主机下载 | [挂载的配置](runtime.zh-CN.md#挂载运行配置) | 容器启动和应用重启时检查目标 |

请将示例地址和文件名换成实际值。目标路径相对于 ComfyUI 目录。

私有模型请使用 HTTPX，并根据下载时机配置[构建凭据](credentials.zh-CN.md#私有模型)或[运行时令牌](#轮换运行时令牌)。

```toml
[[files]]
type = "http"
source = "https://models.example.org/model.safetensors"
target = "models/checkpoints/model.safetensors"
download_mode = "sync"
```

运行时仅支持 HTTP 文件。合并配置时，cdh 按[规范化后的目标路径](configuration.zh-CN.md#添加模型和工作流)识别文件。

- 修改文件设置时，填写相同的目标路径和要更新的字段。
- 添加文件时，使用新的目标路径。
- 清空列表时，将 `files = []` 写在配置文件开头。

## 处理启动时的下载失败

**如果启动必须依赖该模型**，请选择 `sync` 和 `fail`。

在 `[cdh]` 下设置尝试次数和失败策略。

- `download_max_attempts` 包括首次尝试。
- `download_failure_policy` 默认为 `"continue"`。普通下载错误耗尽尝试次数后，按下表处理。

| `download_mode` | `continue` | `fail` |
| --- | --- | --- |
| `sync`（启动前钩子之前） | 继续下一个文件 | 中止启动 |
| `async`（ComfyUI 启动前入队） | 继续下一个文件 | 停止队列，ComfyUI 继续运行 |

如果路径、权限或文件状态不安全，操作会直接终止。保存数据或恢复状态失败时也会终止。

## 替换已有文件

要验证文件内容，请将可信来源提供的 64 位十六进制摘要填入 `checksum = "sha256:…"`。缺少校验值时，cdh 无法核对内容摘要。

- **构建时**，校验值相符就复用文件，否则重新下载并替换。
- **运行时**，还可以设置 `overwrite`，默认值为 `false`。

| 已有目标 | `overwrite` | 结果 |
| --- | --- | --- |
| 与校验值相符 | 任意 | 保留已验证文件 |
| 与校验值不符 | `false` | 保留已有文件并失败 |
| 与校验值不符 | `true` | 新内容验证成功后替换 |
| 未提供校验值 | `false` | 保留已有普通文件 |
| 未提供校验值 | `true` | 下载完成后替换 |

新文件准备好之前，旧文件保持不变。如果替换后的操作失败，请先检查目标位置的文件再重试。

## 轮换运行时令牌

运行时不继承构建凭据。在挂载的运行 TOML 中独立声明来源、规则和文件。

```toml
[secrets.hf_read]
file = "/run/secrets/hf_read"

[[cdh.downloader.credentials]]
match = "https://huggingface.co/acme/private-model/"
type = "bearer"
token = { secret = "hf_read" }

[[files]]
type = "http"
source = "https://huggingface.co/acme/private-model/resolve/main/model.safetensors"
target = "models/checkpoints/model.safetensors"
downloader = "httpx"
```

将令牌所在的**目录**只读挂载到 `/run/secrets`，这样容器才能看到替换后的文件。参阅[令牌格式和匹配规则](credentials.zh-CN.md#私有模型)。

- Kubernetes Secret 等部署系统管理的链接必须指向普通文件。
- cdh 不会将令牌写入状态或自身日志。请限制以同一用户运行的其他代码对凭据的访问。

### 更换文件中的令牌

1. 替换挂载来源的值。
2. 执行 `docker exec comfyui cdh container runtime restart`。
3. 查看日志中需要新值的待处理下载。

首次发起受保护的请求时，cdh 读取令牌并复用到应用重启。更换令牌不会触发已完成文件的重新下载。

若通过**环境变量**提供令牌，需要重建容器才能更换。

### 排查令牌错误

| 现象 | 处理方式 |
| --- | --- |
| 令牌缺失、不可读或格式错误 | 本地凭据检查失败，不重试 |
| HTTP 401 或 403 | 按普通下载错误重试，并应用[失败策略](#处理启动时的下载失败) |
