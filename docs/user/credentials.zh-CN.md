# 构建时访问私有来源

[English](credentials.md) | 简体中文

把凭据值留在 `cdh.toml` 之外。根据需要访问的资源选择认证方式。启动容器后用到的令牌见[运行时下载](downloads.zh-CN.md#轮换运行时令牌)。

| 来源 | 方式 | 构建时谁能使用凭据 |
| --- | --- | --- |
| HTTPS Git 仓库 | [用户名和令牌](#通过-https-访问-git) | 宿主机 Git 和安装所有节点的构建步骤 |
| SSH Git 仓库 | [转发默认代理](#通过-ssh-访问-git) | 安装节点的构建步骤 |
| HTTP 文件 | [HTTPX Bearer 令牌](#私有模型) | 文件下载步骤 |

**确保信任同一步骤内的所有节点安装程序和钩子。** 只要有直接从 Git 安装的节点，整个节点安装步骤就能使用所有生效 Git 规则引用的令牌，包括访问子模块所需的令牌。脚本能使用转发的代理，也能把凭据写进文件或输出。优先使用仅限所需仓库、短期有效的只读凭据。

## 通过 HTTPS 访问 Git

在 `cdh.toml` 旁新建 `private.toml`。将两处地址中的示例组织和仓库改成实际值，在构建前设置宿主机环境变量 `CDH_GITHUB_PAT`。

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

```bash
cdh host build -f cdh.toml -f private.toml -t my-comfy:dev --load
```

来源必须且只能选择 `env` 或 `file`。文件来源可写为 `file = "secrets/github-pat"`。创建不带末尾换行的普通文件，并限制权限或 Windows ACL。宿主机凭据文件不能是符号链接。值最多为 65,525 字节。Git 密码不能为空，也不能含 NUL、回车或换行。

规则按协议、主机、端口和路径段前缀匹配，最长的匹配路径优先。应使用 HTTPS。HTTP 规则会警告，因为传输途中凭据不受加密保护。Git 会使用自身的 URL 改写和重定向设置。限制凭据用途时，也应检查这些设置。用户名要求请查阅凭据提供方的说明。

## 通过 SSH 访问 Git

先将所需密钥加载到默认 SSH 代理，并把服务器主机密钥加入默认 known-hosts 文件，然后构建。

```bash
cdh host build -f cdh.toml -t my-comfy:dev --load --ssh
```

| 宿主机 | 代理与信任文件 |
| --- | --- |
| POSIX | 要求 `SSH_AUTH_SOCK`，转发默认代理和已有的默认用户级、系统级 known-hosts 文件 |
| Windows | Docker/BuildKit 选择默认代理。cdh 提供已有的用户 `~/.ssh/known_hosts` 和 `known_hosts2`，不提供系统级文件 |

cdh 不加载密钥、不添加主机密钥，也不复制 `~/.ssh/config`。应使用显式主机和端口，例如 `ssh://git@example.test:2222/group/node.git`，并准备匹配的 known-hosts 条目。不支持 SSH 别名、`ProxyJump`、自定义密钥或信任文件选择器，以及原始私钥文件。HTTPS 凭据单独配置。

没有直接 Git 节点时，cdh 会警告并跳过转发。主机密钥、子模块或认证出错时，查看 Git 和 OpenSSH 的诊断。

## 私有模型

将下面的配置写入构建配置层。换成自己的模型地址和匹配前缀，在宿主机设置 `HF_TOKEN`。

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

只提供令牌本身，不加 `Bearer ` 前缀、空白或末尾换行。HTTPX 对每次请求（包括重定向）选择规则：离开所有规则范围时移除 cdh 令牌，进入另一规则时使用它的令牌。查询参数不参与选择。HTTPS 规则不授权 HTTP 目标。

aria2 无法执行同样的凭据范围限制。初始 URL 需要认证却选择 aria2 时会被拒绝。公开 aria2 请求后来跳转到受保护端点时，也不会收到 cdh 令牌。

只要有文件使用 HTTPX，`host build` 就会读取所有生效下载规则引用的令牌。验证和准备目录只检查下载凭据引用。若容器还需重新获取模型，请另行配置[运行时凭据](downloads.zh-CN.md#轮换运行时令牌)。

## 验证新凭据

更换令牌或 SSH 密钥后，BuildKit 仍可能复用缓存。要验证访问权限，需要让认证步骤重新执行，例如[手工用 Buildx 构建](build-and-lock.zh-CN.md#直接构建已准备的目录)时加上 `--no-cache`。
