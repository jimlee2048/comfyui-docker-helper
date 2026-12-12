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

替换容器时复用这两个卷。其他[下载目标](downloads.zh-CN.md)需要单独挂载。先停止旧容器，同一时间只能有一个容器写入这些目标和状态。`state.json` 由 cdh 管理。

## 挂载运行配置

在 Docker 主机上创建 `runtime/config.toml`。例如，给应用留出 20 秒关闭时间。

```toml
[cdh]
shutdown_timeout = 20
```

容器名和端口必须空闲。如果已运行快速开始示例，请先保存数据，再停止并删除旧容器。以下 POSIX shell 示例挂载整个**目录**，这样替换文件后 cdh 仍能读取新内容。其他 shell 请直接填写宿主机绝对路径。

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

后面的来源优先。未知字段或无效设置会阻止启动。已知的构建专用字段会被忽略并产生警告。

```text
内置默认值 → 镜像默认值 → 挂载的 config.toml → 容器启动环境变量
```

## 让修改生效

| 修改内容 | 生效方式 |
| --- | --- |
| 挂载的 ComfyUI、下载、SSH 设置或钩子 | 在容器内执行 `cdh container runtime restart` |
| 文件形式的下载令牌 | 替换文件并重启应用。待处理请求会读取新值 |
| 有效的日志记录设置 | 重启整个容器。应用重启仍沿用原记录设置 |
| 容器环境变量、端口发布或挂载 | 用新的 Docker 选项重建容器 |
| 已安装软件包、ComfyUI 版本、镜像内置文件或钩子 | 重建镜像，再重建容器 |

用 `docker restart comfyui` 重启整个容器。若只需要重新加载应用设置，以容器默认用户执行以下命令。

```bash
docker exec comfyui cdh container runtime restart
docker exec comfyui cdh container runtime status
docker exec comfyui cdh container runtime status --json
```

应用重启时仍使用容器启动时的环境变量。传给 `docker exec` 的变量只影响客户端。覆盖 `PATH` 时请保留 `/opt/uv/bin`。模型和 GPU 是否正常工作，需要运行工作流验证。

| 情况 | 结果 |
| --- | --- |
| 正常重启 | 等到 ComfyUI 进程启动。有启动后钩子时，还会等待就绪及钩子完成 |
| 异步下载 | 接受入队即可，不等待所有传输完成 |
| 已有重启正在进行 | 新请求报告忙碌并失败 |
| 请求接受前按 `Ctrl-C` | 取消请求 |
| 请求接受后按 `Ctrl-C` | 结束本地等待，操作继续。用 `status` 查看 |
| 重启失败 | 报告失败、清理并让容器以非零状态退出 |

## 环境变量

挂载配置的表会继承省略的字段。普通列表整体替换，`[]` 清空。文件按目标合并，凭据规则按匹配范围整体替换，命名凭据来源也整体替换。`SSH_PUB_KEY` 是例外：配置合并后追加一个公钥，已有相同密钥时忽略。

监听地址和端口使用 `comfyui.listen`、`comfyui.port`，或 `CDH_COMFYUI_LISTEN`、`CDH_COMFYUI_PORT`。不要把 `--listen`、`--port`、`--auto-launch`、`--disable-auto-launch` 放入 `extra_args`。`CDH_COMFYUI_EXTRA_ARGS` 按 shell 风格拆分单词，但不执行 shell。`TZ` 为遵循它的程序覆盖镜像时区。其他容器启动覆盖项如下。

| 设置 | 环境变量 |
| --- | --- |
| 默认下载器和模式 | `CDH_DEFAULT_DOWNLOADER`、`CDH_DEFAULT_DOWNLOAD_MODE` |
| 尝试次数和失败策略 | `CDH_DOWNLOAD_MAX_ATTEMPTS`、`CDH_DOWNLOAD_FAILURE_POLICY` |
| 关闭时限 | `CDH_SHUTDOWN_TIMEOUT` |
| SSH 访问 | `SSH_ENABLE`、`SSH_PORT`、`SSH_PASSWORD`、`SSH_PUB_KEY` |

设置值和 `CDH_LOG_*` 日志覆盖项见[完整示例](../../examples/full.toml)。

## 查看日志

启动早期失败时，先看 `docker logs comfyui`。容器运行期间，可用 cdh 查看保留的 ComfyUI、钩子和服务输出。**分享日志前检查敏感信息。** 子进程输出可能包含凭据。

```bash
docker exec comfyui cdh container runtime logs --tail 200
docker exec comfyui cdh container runtime logs --tail 200 --follow
docker exec comfyui cdh container runtime logs --tail 0 --follow
docker exec comfyui cdh container runtime logs > runtime.log
```

不指定条数时返回全部保留历史，`--tail all` 效果相同。`-n` 和 `-f` 是简写。`--tail 0 --follow` 只看新输出。持续查看可以跨应用重启，但容器重启后需要重新连接。`Ctrl-C` 只关闭客户端，退出码为 130。

客户端把捕获的标准输出和错误输出合并写到 stdout，自身诊断写到 stderr。独立的 exec 和 SSH 会话不在记录范围内。

在镜像或挂载 TOML 中配置 `[cdh.logs]`。

| 模式 | 可用历史 |
| --- | --- |
| `file`（默认） | 轮转文件和近期内存输出，不重复返回相同字节 |
| `memory` | 近期保留在内存中的输出，不读取旧文件 |
| `none` | 不记录新历史。仍可读取已有的 cdh 日志文件，同时警告 |

所有模式都可只看实时输出，记录选择不会关闭 Docker 输出。`none` 模式从历史进入实时查看时，会警告未记录的间隔。没有历史文件时，查询成功返回空结果。

[日志设置](../../examples/full.toml)分别限制内存和单个文件的容量。默认最多保留 20 MiB 内存内容和 100 MiB 文件内容，另有管理开销。

### 持久化日志

内存可跨应用重启保留，不能跨容器重启。已写入的文件可在同一容器重启后保留。替换容器时，需要卷或绑定挂载。tmpfs 不提供持久化。

挂载父目录，让 cdh 创建私有子目录。创建新容器时添加。

```text
--mount type=volume,source=cdh-logs,target=/logs
--env CDH_LOG_DIRECTORY=/logs/cdh
```

- 常见的 `0755` 卷根目录适合作为父目录。各级目录都要有安全的所有权，不能包含链接。运行用户必须拥有私有子目录（`0700`）及其文件（`0600`）。cdh 不会修复已有挂载的权限。
- 复用日志目录前，先停止旧容器。并行副本各用独立目录。cdh 管理期间不要修改日志文件或轮转标记。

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

**SSH 提供 root 访问权限。** 会话会继承容器环境，包括其中的凭据。`TERM` 和 `SSH_AUTH_SOCK` 由 OpenSSH 为每次连接提供。只向你信任的人开放 SSH。

1. SSH 默认关闭。在启动时设置 `SSH_ENABLE=true`，并提供 `SSH_PUB_KEY` 或 `SSH_PASSWORD`。
2. 使用公钥时，复制 OpenSSH `.pub` 中的一行普通公钥，去掉选项，不使用证书。支持 FIDO Ed25519 和 ECDSA P-256 密钥。
3. 按需通过 Docker 发布 SSH 端口。容器自行生成主机密钥。

| 情况 | 结果 |
| --- | --- |
| 启用但没有有效凭据 | 警告，继续运行但不提供 SSH |
| 启用且有凭据，但准备失败 | 容器启动失败 |
| ComfyUI 启动后 sshd 退出 | 警告，ComfyUI 继续运行 |

读取系统 profile 的登录 shell 会进入 `WORKSPACE`，失败时警告并退回 `/root`。`ssh root@host pwd` 这样的普通远程命令不读取 profile，从 `/root` 开始。

优先通过运行配置提供公钥。若挂载 `.ssh`，应挂载所有权安全的父目录，而不是单独挂载 `authorized_keys`：cdh 原子替换文件，直接文件挂载可能阻止替换。已有条目必须属于 root，且组或其他用户不可写。不安全链接、所有权、只读挂载或写入失败会阻止启动。cdh 以 `0700` 创建 `.ssh`、以 `0600` 写入公钥。安全但较宽松的已有权限会警告。

## 运行时钩子与启动顺序

用 `--runtime-hooks-dir` 将脚本加入镜像，或将部署脚本挂载到 `/etc/cdh/runtime/hooks`。每个来源包含 `pre-start.d`、`post-start.d` 和 `stop.d`。只执行直接的普通 `.sh`、`.py` 文件。其他普通条目忽略并警告，不安全条目或读取失败会阻止启动。

同一阶段先执行镜像内钩子，再执行挂载钩子，各来源内按文件名字典顺序执行。Shell 脚本使用 Bash，Python 脚本使用应用解释器，工作目录为 `COMFYUI_PATH`。两者都是可信代码。挂载钩子不受镜像锁定。见[示例](../../examples/runtime-hooks/)。

首次启动和接受的重启均按以下顺序执行。

1. 完成同步下载。
2. 执行启动前钩子，启动可选 SSH。
3. 接受异步下载队列，启动 ComfyUI。
4. 如果有启动后钩子，等待就绪，再执行它们。

有启动后钩子时，cdh 会等 ComfyUI 的 API 可响应后再执行它们。进程退出或等待超时会使启动失败。没有这些钩子时，cdh 启动 ComfyUI 后不等待 API 就绪。

钩子启动后台服务后自身退出，cdh 就不再监督该服务。应配套停止钩子，通过服务控制接口或经过验证的进程身份请求关闭并等待退出。这样可让服务在容器退出前有机会完成收尾工作。

## 信号与关闭

Docker 停止信号经 Tini 传给 cdh。收到第一次 `SIGTERM` 或 `SIGINT` 后，cdh 取消下载和 SSH，在 ComfyUI 仍可用时执行停止钩子，再向 ComfyUI 发信号并等待所管理的进程退出。

| 设置或事件 | 效果 |
| --- | --- |
| `shutdown_timeout`（默认 8 秒） | 关闭或重启的总时限，最后两秒留给 ComfyUI 信号和子进程回收 |
| 钩子时间用尽 | 终止当前钩子，跳过后续钩子 |
| 总时间用尽，或收到第二次信号 | 强制关闭。ComfyUI 被强杀时通常返回 137 |
| 应用重启期间收到 Docker 停止请求 | 关闭优先，不再启动 ComfyUI |
| ComfyUI 自然退出 | 保留退出结果，清理辅助工作，不执行仅由信号触发的停止钩子 |
| `shutdown_timeout = -1` | 关闭 cdh 外层和钩子期限，不关闭组件限制或 Docker 期限 |

Docker `--stop-timeout` 或 Compose `stop_grace_period` 应大于 cdh 总时限。前面的示例为 cdh 设置 20 秒、Docker 设置 30 秒。外部硬时限独立生效。收到 `SIGKILL` 后无法继续清理。
