# 构建时访问私有来源

[English](credentials.md) | 简体中文

请把凭据值保存在 `cdh.toml` 之外。构建时，按来源选择认证方式。

容器启动后需要使用令牌时，请参阅[运行时下载](downloads.zh-CN.md#轮换运行时令牌)。

| 来源 | 方式 | 构建时谁能使用凭据 |
| --- | --- | --- |
| HTTPS Git 仓库 | [用户名和令牌](#通过-https-访问-git) | 宿主机 Git 和安装所有节点的构建步骤 |
| SSH Git 仓库 | [转发默认代理](#通过-ssh-访问-git) | 安装节点的构建步骤 |
| HTTP 文件 | [HTTPX Bearer 令牌](#私有模型) | 文件下载步骤 |

> [!WARNING]
> **请确认你信任节点安装步骤中的所有安装程序和钩子。**
>
> - 只要有直接从 Git 安装的节点，整个步骤就能访问所有生效 Git 规则引用的令牌，包括子模块所需的令牌。
> - 脚本可以使用转发的代理，也能将凭据写入文件或输出。

建议使用短期有效的只读凭据，并将权限限制在所需仓库内。

## 通过 HTTPS 访问 Git

在 `cdh.toml` 旁新建 `private.toml`，填入以下内容。请替换两处示例地址，并按凭据提供方的要求填写用户名。

```toml
[secrets.github_pat]
env = "CDH_GITHUB_PAT"

[[cdh.git.credentials]]
match = "https://github.com/example-private/"
username = "x-access-token"
password = { secret = "github_pat" }

[[comfyui.custom_nodes]]
type = "git"
url = "https://github.com/example-private/private-node.git"
```

在宿主机上设置 `CDH_GITHUB_PAT`，然后用这两个配置文件构建镜像。

```bash
cdh host build -f cdh.toml -f private.toml -t my-comfy:dev --load
```

### 选择凭据来源

| 来源 | 配置示例 |
| --- | --- |
| 宿主机环境变量 | `env = "CDH_GITHUB_PAT"` |
| 本地文件 | `file = "secrets/github-pat"` |

- `env` 和 `file` 必须二选一。凭据值最多为 65,525 字节。
- 使用普通文件，避开符号链接，文件末尾不要加换行。通过文件权限或 Windows ACL 限制访问。
- Git 密码不能为空，也不能含 NUL、回车或换行。

### 限制 Git 凭据的使用范围

- 按协议、主机、端口和路径段前缀匹配。匹配多条规则时，路径最长的优先。
- 优先使用 HTTPS。HTTP 会以明文传输凭据，cdh 会发出警告。
- 同时检查 Git 自身的 URL 改写和重定向设置。

## 通过 SSH 访问 Git

1. 将密钥加载到默认 SSH 代理。
2. 将服务器主机密钥加入默认 known-hosts 文件。
3. 在地址中写明与该条目匹配的主机和端口，例如 `ssh://git@example.test:2222/group/node.git`。
4. 构建时加上 `--ssh`。

```bash
cdh host build -f cdh.toml -t my-comfy:dev --load --ssh
```

| 宿主机 | 代理与信任文件 |
| --- | --- |
| POSIX | 要求 `SSH_AUTH_SOCK`，转发默认代理和已有的默认用户级、系统级 known-hosts 文件 |
| Windows | Docker/BuildKit 选择默认代理。cdh 提供已有的用户 `~/.ssh/known_hosts` 和 `known_hosts2`，不提供系统级文件 |

- 密钥和信任文件需要手动准备。cdh 不会复制 `~/.ssh/config`。
- 不支持 SSH 别名、`ProxyJump`、自定义密钥或信任文件选择器，以及直接提供私钥文件。
- HTTPS 凭据需要单独配置。

没有直接 Git 节点时，cdh 会警告并跳过转发。主机密钥、子模块或认证出错时，查看 Git 和 OpenSSH 的诊断。

## 私有模型

在宿主机上设置 `HF_TOKEN`。只填写令牌本身，去掉 `Bearer ` 前缀、空白和末尾换行。

将下面的内容加入构建配置。请同时替换模型地址和匹配前缀。

```toml
[secrets.hf_read]
env = "HF_TOKEN"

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

### cdh 何时读取令牌？

- 验证配置和生成构建目录时，只检查下载凭据引用。
- 只要有文件使用 HTTPX，`host build` 就会读取所有生效下载规则引用的令牌。
- 启动容器后如需重新下载模型，请另行提供[运行时凭据](downloads.zh-CN.md#轮换运行时令牌)。

### 下载地址重定向时会怎样？

HTTPX 会为每次请求重新匹配目标地址，忽略查询参数。HTTPS 规则只授权 HTTPS 请求。

| 跳转目标 | HTTPX 的处理方式 |
| --- | --- |
| 仍匹配原规则 | 继续使用原令牌 |
| 匹配另一条规则 | 换用新规则的令牌 |
| 没有匹配规则 | 移除 cdh 令牌 |

aria2 无法执行这些凭据规则。起始地址需要认证时，cdh 会拒绝使用 aria2。

如果公开的 aria2 下载请求跳转到了受保护的地址，cdh 也不会提供令牌。

## 验证新凭据

更换令牌或 SSH 密钥后，BuildKit 仍可能复用缓存。要验证访问权限，需要让认证步骤重新执行，例如[手工用 Buildx 构建](build-and-lock.zh-CN.md#直接构建已准备的目录)时加上 `--no-cache`。
