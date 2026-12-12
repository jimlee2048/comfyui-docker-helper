# 管理 ComfyUI 容器

[English](runtime.md) | 简体中文

[首次启动和 GPU 要求](../../README.zh-CN.md#运行-comfyui)见 README。下文使用镜像 `my-comfy:dev` 和容器名 `comfyui`。

| 操作 | 命令 |
| --- | --- |
| 检查启动错误 | `docker logs --tail 100 comfyui` |
| 检查应用状态 | `docker exec comfyui cdh container runtime status` |
| 停止容器 | `docker stop comfyui` |
| 再次启动同一个容器 | `docker start comfyui` |

## 保留模型和下载状态

**删除容器前**，先把可写层中需要保留的工作流、输出等数据复制出来。给新容器加卷无法找回已删除容器中的文件。

创建新容器时，同时挂载模型目录和 cdh 下载恢复状态。使用默认 ComfyUI 路径时，在 `docker run` 的镜像名之前加入下面两个选项。

```text
--mount type=volume,source=comfy-models,target=/workspace/ComfyUI/models
--mount type=volume,source=cdh-state,target=/var/lib/cdh/runtime
```

- 先停止旧容器，再复用这两个卷。同一时间只能有一个容器写入下载目标和恢复状态。
- 其他[下载目标](downloads.zh-CN.md)需单独挂载。
- 请将 `state.json` 交给 cdh 管理。

## 挂载运行配置

在 Docker 主机上创建 `runtime/config.toml`。例如，给应用留出 20 秒关闭时间。

```toml
[cdh]
shutdown_timeout = 20
```

**运行示例前**，请确认容器名和端口空闲。如果已运行快速开始示例，请先保存数据，再停止并删除旧容器。

挂载整个**目录**，这样替换文件后 cdh 仍能读取新内容。

下例使用 POSIX shell，其他 shell 请直接填写宿主机绝对路径。

```bash
docker run -d --name comfyui --gpus all \
  -p 127.0.0.1:8188:8188 \
  --mount "type=bind,source=$(pwd)/runtime,target=/etc/cdh/runtime,readonly" \
  --mount type=volume,source=comfy-models,target=/workspace/ComfyUI/models \
  --mount type=volume,source=cdh-state,target=/var/lib/cdh/runtime \
  --stop-timeout 30 \
  --env TZ=Asia/Shanghai \
  my-comfy:dev
```

### 同一项设置以哪个来源为准？

以下来源按优先级从高到低排列。

1. 容器环境变量
2. 挂载的 `config.toml`
3. 镜像默认值
4. cdh 内置默认值

**启动时的检查**

- 未知字段或无效设置会阻止启动。
- 对于已知的构建专用字段，cdh 会发出警告并忽略这些字段。

### 挂载配置的合并规则

| 配置项 | 合并方式 |
| --- | --- |
| 表 | 继承省略的字段 |
| 普通列表 | 整体替换，用 `[]` 清空 |
| 文件 | 按目标路径合并 |
| 凭据规则 | 匹配范围相同时整条替换 |
| 命名凭据来源 | 同名定义整体替换 |

## 让修改生效

| 修改内容 | 生效方式 |
| --- | --- |
| 挂载的 ComfyUI、下载、SSH 设置或钩子 | 在容器内执行 `cdh container runtime restart` |
| 文件形式的下载令牌 | 替换文件并重启应用。待处理请求会读取新值 |
| 有效的日志记录设置 | 重启整个容器。应用重启仍沿用原记录设置 |
| 容器环境变量、端口发布或挂载 | 用新的 Docker 选项重建容器 |
| 已安装软件包、ComfyUI 版本、镜像内置文件或钩子 | 重建镜像，再重建容器 |

**仅重启应用**时，请使用容器的默认用户。

```bash
docker exec comfyui cdh container runtime restart
```

**重启整个容器**可以重新加载日志记录设置。

```bash
docker restart comfyui
```

**查看重启后的应用状态**。

```bash
docker exec comfyui cdh container runtime status
```

脚本需要 JSON 输出时，使用以下命令。

```bash
docker exec comfyui cdh container runtime status --json
```

要确认模型和 GPU 能正常工作，请实际运行一个工作流。

### 应用重启时会发生什么

| 情况 | 结果 |
| --- | --- |
| 正常重启 | 等到 ComfyUI 进程启动。有启动后钩子时，还会等待就绪及钩子完成 |
| 异步下载 | 接受入队即可，不等待所有传输完成 |
| 已有重启正在进行 | 新请求报告忙碌并失败 |
| 请求接受前按 `Ctrl-C` | 取消请求 |
| 请求接受后按 `Ctrl-C` | 结束本地等待，操作继续。用 `status` 查看 |
| 重启失败 | 报告失败、清理并让容器以非零状态退出 |

## 环境变量

应用重启后仍使用容器启动时的环境变量。传给 `docker exec` 的变量只影响客户端。

| 设置 | 环境变量 |
| --- | --- |
| 监听地址（`comfyui.listen`） | `CDH_COMFYUI_LISTEN` |
| 端口（`comfyui.port`） | `CDH_COMFYUI_PORT` |
| 额外启动参数 | `CDH_COMFYUI_EXTRA_ARGS` |
| 默认下载器 | `CDH_DEFAULT_DOWNLOADER` |
| 默认下载模式 | `CDH_DEFAULT_DOWNLOAD_MODE` |
| 最大尝试次数 | `CDH_DOWNLOAD_MAX_ATTEMPTS` |
| 下载失败策略 | `CDH_DOWNLOAD_FAILURE_POLICY` |
| 关闭时限 | `CDH_SHUTDOWN_TIMEOUT` |
| SSH 服务 | `SSH_ENABLE`、`SSH_PORT` |
| SSH 凭据 | `SSH_PASSWORD`、`SSH_PUB_KEY` |
| 时区（仅对支持该变量的程序生效） | `TZ` |

- 覆盖 `PATH` 时请保留 `/opt/uv/bin`。
- 配置合并后，`SSH_PUB_KEY` 会追加一个公钥，已有相同密钥时跳过。
- `CDH_COMFYUI_EXTRA_ARGS` 按 shell 语法拆分单词，不执行 shell。
- 请勿在 `extra_args` 中加入 `--listen`、`--port`、`--auto-launch` 或 `--disable-auto-launch`。

设置值和 `CDH_LOG_*` 日志覆盖项见[完整示例](../../examples/full.toml)。

## 查看日志

**分享前请检查日志。** 子进程输出可能包含凭据。

启动早期出现错误时，先查看 Docker 日志。

```bash
docker logs comfyui
```

容器运行期间，可用 cdh 查看 ComfyUI、钩子和服务的输出。

**查看最近 200 行**

```bash
docker exec comfyui cdh container runtime logs --tail 200
```

**从最近 200 行开始持续查看**

```bash
docker exec comfyui cdh container runtime logs --tail 200 --follow
```

**只看新增输出**

```bash
docker exec comfyui cdh container runtime logs --tail 0 --follow
```

**导出全部保留的历史记录**

```bash
docker exec comfyui cdh container runtime logs > runtime.log
```

- `-n` 是 `--tail` 的简写。省略时返回全部保留历史，与 `--tail all` 相同。
- `-f` 是 `--follow` 的简写。应用重启后会继续显示输出，容器重启后需要重新连接。
- `Ctrl-C` 只关闭客户端，退出码为 130。

客户端把捕获的标准输出和错误输出合并写到 stdout，自身诊断写到 stderr。独立的 exec 和 SSH 会话不在记录范围内。

### 选择日志记录方式

在镜像或挂载 TOML 中配置 `[cdh.logs]`。

| 模式 | 可用历史 |
| --- | --- |
| `file`（默认） | 轮转文件和近期内存输出，不重复返回相同字节 |
| `memory` | 近期保留在内存中的输出，不读取旧文件 |
| `none` | 不记录新历史。仍可读取已有的 cdh 日志文件，同时警告 |

所有模式都支持查看实时输出，也都会保留 Docker 输出。

选择 `none` 时，如果没有历史文件，查询会成功返回空结果。从历史切换到实时查看时，cdh 会提示未记录的时间段。

[日志设置](../../examples/full.toml)分别限制内存和单个文件的容量。默认最多保留 20 MiB 内存内容和 100 MiB 文件内容，另有管理开销。

### 持久化日志

| 操作 | 能保留的日志 |
| --- | --- |
| 重启应用 | 内存记录和已写入的文件 |
| 重启同一容器 | 已写入持久存储或容器可写层的文件 |
| 替换容器 | 复用的卷或绑定挂载中的文件 |

tmpfs 中的文件无法持久保留。

挂载父目录，让 cdh 创建私有子目录。创建新容器时添加。

```text
--mount type=volume,source=cdh-logs,target=/logs
--env CDH_LOG_DIRECTORY=/logs/cdh
```

- 父目录及各级路径的所有权必须安全，不能包含链接。常见的 `0755` 卷根目录可作父目录。
- 运行用户必须拥有私有目录（`0700`）及其文件（`0600`）。cdh 不会调整已有挂载的权限。
- 复用目录前先停止旧容器。并行运行的副本各用独立目录。
- cdh 管理期间请勿修改日志文件或轮转标记。

### 处理记录和查询失败

| 现象 | 处理或限制 |
| --- | --- |
| 文件记录失败 | cdh 警告，后续输出仅记入内存。修复存储并重启容器后重试，不回填遗漏的文件内容 |
| 查询报告缺口或读取失败 | 可能仍返回可用内容，但命令失败。历史不完整时不进入持续查看 |
| 旧输出被正常轮转删除 | 不属于错误。按需增加保留量或使用外部日志系统 |
| 慢客户端被断开 | 重新连接。它不会拖慢主输出或停止 ComfyUI |
| 很早的启动错误 | 查 Docker 日志，此时 cdh 记录可能尚未建立 |

即使早期记录有缺口，也可能成功读取最近几行。强制关闭或存储故障可能导致末尾内容丢失。

## SSH 访问

**SSH 会授予 root 权限，会话也能读取容器环境中的凭据。** 只向你信任的人开放 SSH。

OpenSSH 为每次连接单独提供 `TERM` 和 `SSH_AUTH_SOCK`。

1. SSH 默认关闭。在启动时设置 `SSH_ENABLE=true`，并提供 `SSH_PUB_KEY` 或 `SSH_PASSWORD`。
2. 使用公钥时，复制 OpenSSH `.pub` 中的一行普通公钥，去掉选项，不使用证书。支持 FIDO Ed25519 和 ECDSA P-256 密钥。
3. 按需通过 Docker 发布 SSH 端口。容器自行生成主机密钥。

| 情况 | 结果 |
| --- | --- |
| 启用但没有有效凭据 | 警告，继续运行但不提供 SSH |
| 启用且有凭据，但准备失败 | 容器启动失败 |
| ComfyUI 启动后 sshd 退出 | 警告，ComfyUI 继续运行 |

- **登录 shell** 读取系统 profile 后进入 `WORKSPACE`。如果无法进入，会发出警告并退回 `/root`。
- **普通远程命令**（例如 `ssh root@host pwd`）跳过 profile，从 `/root` 开始。

### 挂载 SSH 公钥

建议通过运行配置提供公钥。需要挂载时，请挂载整个 `.ssh` 目录，以便 cdh 原子替换 `authorized_keys`。

- 已有条目必须属于 root，且组和其他用户不可写。
- cdh 以 `0700` 创建 `.ssh`，以 `0600` 写入公钥。已有权限较宽但仍安全时会发出警告。
- 不安全的链接、错误的所有权、只读挂载或其他写入失败会阻止启动。

## 运行时钩子与启动顺序

只运行可信的[钩子脚本](../../examples/runtime-hooks/)。根据脚本的更新时机选择存放位置。

| 来源 | 提供方式 |
| --- | --- |
| 镜像内置 | 构建时传入 `--runtime-hooks-dir` |
| 部署时提供 | 挂载到 `/etc/cdh/runtime/hooks`，不受镜像锁定 |

每个来源按阶段使用 `pre-start.d`、`post-start.d` 和 `stop.d`。

同一阶段先执行内置钩子，再执行挂载钩子。各来源内按文件名字典顺序执行。

- 将普通文件直接放入对应的阶段目录。`.sh` 用 Bash 执行，`.py` 用应用的 Python 解释器执行。
- 两者的工作目录都是 `COMFYUI_PATH`。
- 遇到其他普通条目时，cdh 会警告并跳过。条目不安全或读取失败会阻止启动。

### 启动顺序

首次启动和接受的重启均按以下顺序执行。

1. 完成同步下载。
2. 执行启动前钩子，启动可选 SSH。
3. 接受异步下载队列，启动 ComfyUI。
4. 如果有启动后钩子，等待 ComfyUI API 响应，再执行这些钩子。

等待期间进程退出或等待超时会使启动失败。没有启动后钩子时，cdh 跳过就绪检查。

**后台服务**可能在启动它的钩子退出后继续运行。此时 cdh 不再监督该服务。

请配套提供停止钩子，通过服务控制接口或经过验证的进程身份请求关闭，并等待服务退出。

## 信号与关闭

Tini 会将 Docker 的停止信号转发给 cdh。首次收到 `SIGTERM` 或 `SIGINT` 后，cdh 依次执行以下操作。

1. 取消下载并停止 SSH。
2. 在 ComfyUI 仍可用时执行停止钩子。
3. 向 ComfyUI 发信号，等待受管理的进程退出。

| 设置或事件 | 效果 |
| --- | --- |
| `shutdown_timeout`（默认 8 秒） | 关闭或重启的总时限，最后两秒留给 ComfyUI 信号和子进程回收 |
| 钩子时间用尽 | 终止当前钩子，跳过后续钩子 |
| 总时间用尽，或收到第二次信号 | 强制关闭。ComfyUI 被强杀时通常返回 137 |
| 应用重启期间收到 Docker 停止请求 | 关闭优先，不再启动 ComfyUI |
| ComfyUI 自然退出 | 保留退出结果，清理辅助工作，不执行仅由信号触发的停止钩子 |
| `shutdown_timeout = -1` | 关闭 cdh 外层和钩子期限，不关闭组件限制或 Docker 期限 |

Docker 的 `--stop-timeout` 或 Compose 的 `stop_grace_period` 应大于 cdh 总时限。前面的示例为 cdh 留出 20 秒，为 Docker 留出 30 秒。

外部时限独立生效。一旦收到 `SIGKILL`，清理工作就会立即中断。
