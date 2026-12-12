# ComfyUI Docker Helper

[English](README.md) | 简体中文

[![CI](https://github.com/jimlee2048/comfyui-docker-helper/actions/workflows/ci.yml/badge.svg?branch=main&event=push)](https://github.com/jimlee2048/comfyui-docker-helper/actions/workflows/ci.yml?query=branch%3Amain+event%3Apush)
[![PyPI version](https://img.shields.io/pypi/v/comfyui-docker-helper.svg)](https://pypi.org/project/comfyui-docker-helper/)
[![Python versions](https://img.shields.io/pypi/pyversions/comfyui-docker-helper.svg)](https://pypi.org/project/comfyui-docker-helper/)

> [!IMPORTANT]
>
> - 本项目是独立开发的非官方工具，与 ComfyUI 项目没有隶属关系，也未获得其背书。
> - 本项目尚处于早期开发阶段，暂不保证功能和配置的稳定性。
> - 本项目的代码、测试和文档均由 AI 编程智能体完成，人类负责需求、方向与审查。

ComfyUI Docker Helper（`cdh`）根据一份 TOML 配置构建带 CUDA 的 ComfyUI 镜像。

- 选择 ComfyUI 和 PyTorch 版本，添加自定义节点和模型。
- 下次构建时复用锁定的版本。
- 使用镜像自带的 `cdh` 管理下载、钩子和日志。

可以在同一台机器上构建和运行镜像，也可以把镜像交给另一台 GPU 主机运行。

```mermaid
flowchart LR
    subgraph build["构建主机"]
        config["cdh.toml"] -->|cdh host build| image["Docker 镜像"]
    end
    subgraph run["GPU 主机"]
        app["ComfyUI"]
    end
    image -->|docker run| app
```

## 快速开始

已有 cdh 镜像？直接[在 GPU 主机上运行](#运行-comfyui)。

### 安装 cdh

cdh 支持 Python **3.12、3.13 和 3.14**，可在以下平台安装。

- **Linux**（x86_64 或 ARM64）
- **Windows**（x86_64）
- **macOS**（ARM64，Apple 芯片）

以下两种安装方式任选一种。

**使用 uv 安装（推荐）**

```bash
uv tool install comfyui-docker-helper
```

**使用 pip 安装**

先激活 Python 虚拟环境，再执行安装命令。

```bash
python -m pip install comfyui-docker-helper
```

**检查安装结果**

运行以下命令，确认能看到 cdh 的版本号。

```bash
cdh --version
```

### 构建第一个镜像

将 [minimal.toml](examples/minimal.toml) 保存到一个空目录，命名为 `cdh.toml`。

在该目录打开终端，检查配置。这一步无需 Docker 或联网。

```bash
cdh host validate -f cdh.toml
```

如果命令没有输出，可以检查退出码。退出码为 0 表示验证通过。

构建前，请确认构建主机满足以下条件。

- 能在终端调用 Git。
- Docker Engine 能运行 Linux `amd64` 容器。
- Docker Buildx 能构建 Linux `amd64` 镜像。

使用 Windows 或 ARM 主机时，请先查看[构建环境说明](docs/user/build-and-lock.zh-CN.md#构建环境)。

构建镜像并载入本地 Docker。首次构建需要下载基础镜像和依赖。

```bash
cdh host build -f cdh.toml -t my-comfy:dev --load
```

本地 Docker 中出现 `my-comfy:dev` 就表示构建完成。

如果要在另一台机器上运行，可以[将镜像推送到仓库](docs/user/build-and-lock.zh-CN.md#发布镜像)，供 GPU 主机拉取。

### 运行 ComfyUI

运行 `my-comfy:dev` 的 Docker 主机需要满足以下条件。

- NVIDIA GPU，架构为 Turing 或更新版本
- NVIDIA 驱动需兼容镜像中的 CUDA 版本。最小示例使用 CUDA 13.2，建议使用 `595.58.03` 或更高版本的 Linux 驱动。
- 已为 Docker 配置 NVIDIA Container Toolkit

启动容器并查看日志。下面的端口映射只向本机开放界面。

```bash
docker run -d --name comfyui --gpus all -p 127.0.0.1:8188:8188 my-comfy:dev
docker logs --follow comfyui
```

等 ComfyUI 启动后，在 GPU 主机上打开 [http://localhost:8188](http://localhost:8188)。

- 如果页面打不开，先检查启动日志和端口映射。
- 要验证 GPU 能否正常工作，请用自己的模型运行一个工作流。

### 停止和再次启动容器

按 `Ctrl-C` 退出日志查看，容器仍在后台运行。

要停止容器，请执行以下命令。

```bash
docker stop comfyui
```

下次用 `docker start comfyui` 启动同一个容器。

删除或替换容器前，先[保存需要的数据](docs/user/runtime.zh-CN.md#保留模型和下载状态)。

## 接下来

- [添加节点、模型和软件包](docs/user/configuration.zh-CN.md)
- [复用锁文件或发布镜像](docs/user/build-and-lock.zh-CN.md)
- [修改设置、重启或查看日志](docs/user/runtime.zh-CN.md)
- [浏览全部指南和示例](docs/README.zh-CN.md)
- [参与开发（英文）](docs/dev/README.md)

## 许可证

[MIT](LICENSE)
