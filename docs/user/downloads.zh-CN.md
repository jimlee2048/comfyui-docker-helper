# 下载模型

[English](downloads.md) | 简体中文

先决定什么时候下载文件。要在替换容器时保留下载内容，请[挂载存储](runtime.zh-CN.md#保留模型和下载状态)。

| 需求 | `[[files]]` 写在哪里 | 效果 |
| --- | --- | --- |
| 镜像内置模型 | `cdh.toml` | 下载失败会使构建失败。HTTP 条目也会成为运行时默认设置 |
| 在 GPU 主机下载 | [挂载的配置](runtime.zh-CN.md#挂载运行配置) | 容器启动和应用重启时检查目标 |

将下面的示例地址和文件名换成实际值。目标相对于 ComfyUI 目录。需要认证时，使用 HTTPX，并配置[构建凭据](credentials.zh-CN.md#私有模型)或[运行时令牌](#轮换运行时令牌)。

```toml
[[files]]
type = "http"
source = "https://models.example.org/model.safetensors"
target = "models/checkpoints/model.safetensors"
download_mode = "sync"
```

运行时只支持 HTTP 文件。目标路径规范化后相同的条目会更新已有字段，新目标追加。在文件开头写 `files = []` 可以清空列表。路径须符合[目标命名规则](configuration.zh-CN.md#添加模型和工作流)。

## 处理启动时的下载失败

运行时默认使用 `download_failure_policy = "continue"`，可在 `[cdh]` 下修改。`download_max_attempts` 包括首次尝试。普通下载错误耗尽尝试次数后，按下表处理。

| `download_mode` | `continue` | `fail` |
| --- | --- | --- |
| `sync`（启动前钩子之前） | 继续下一个文件 | 中止启动 |
| `async`（ComfyUI 启动前入队） | 继续下一个文件 | 停止队列，ComfyUI 继续运行 |

如果启动必须依赖该模型，请选 `sync` 和 `fail`。路径、权限或文件状态不安全，以及保存数据或恢复状态失败，都会终止操作。

## 替换已有文件

将可信来源提供的 64 位十六进制摘要填入 `checksum = "sha256:…"`。仅运行时条目接受 `overwrite`，默认为 `false`。构建时若校验值相符则复用文件，否则重新下载并替换。

| 已有目标 | `overwrite` | 结果 |
| --- | --- | --- |
| 与校验值相符 | 任意 | 保留已验证文件 |
| 与校验值不符 | `false` | 保留已有文件并失败 |
| 与校验值不符 | `true` | 新内容验证成功后替换 |
| 未提供校验值 | `false` | 保留已有普通文件 |
| 未提供校验值 | `true` | 下载完成后替换 |

替代文件准备完成前，旧文件保持不变。替换后的后续操作若失败，新文件可能已存在，应先检查再重试。没有校验值时，cdh 无法将文件与预期的内容摘要比较。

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

将令牌目录只读挂载到 `/run/secrets`，这样替换文件后容器仍能看到新值。Kubernetes Secret 等部署系统管理的链接必须指向普通文件。注意限制同一用户运行的其他代码对凭据的访问。见[令牌格式和匹配规则](credentials.zh-CN.md#私有模型)。

1. 替换挂载来源的值。
2. 执行 `docker exec comfyui cdh container runtime restart`。
3. 查看日志中需要新值的待处理下载。

值在首次受保护请求需要时读取，之后复用到应用重启。已完成且无需请求的文件不需要令牌，也不会仅因令牌变化而重新下载。环境变量来源需要重建容器才能改变。

缺失、不可读或格式错误的令牌会在本地失败，不重试该凭据错误。HTTP 401/403 属于普通下载失败，仍遵循同步或异步失败策略。cdh 不将令牌写入状态或自己的日志。同一用户运行的其他代码仍可读取该用户有权访问的凭据。
