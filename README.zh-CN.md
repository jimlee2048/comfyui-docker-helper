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

ComfyUI Docker Helper（`cdh`）能用一份 TOML 配置构建带 CUDA 的 ComfyUI 镜像。你可以选择 ComfyUI 和 PyTorch 版本，加入自定义节点和模型，下次构建时复用锁定的版本。

构建和运行可以在不同机器上完成。镜像自带 `cdh`，用于管理 ComfyUI、下载、钩子和日志。

```text
构建主机                       GPU 主机
cdh.toml → cdh host build → 镜像 → docker run → ComfyUI
```

## 快速开始

已有 cdh 镜像？直接[在 GPU 主机上运行](#运行-comfyui)。

### 安装 cdh

在 Linux（x86_64 或 ARM64）、Windows（x86_64）或 macOS（ARM64）上使用 Python 3.12–3.14。推荐用 uv 安装，也可以在虚拟环境中执行 `pip install comfyui-docker-helper`。

```bash
uv tool install comfyui-docker-helper
cdh --version
```

### 构建第一个镜像

将 [minimal.toml](examples/minimal.toml) 保存到一个空目录，命名为 `cdh.toml`。在该目录打开终端，先在本地检查配置。

```bash
cdh host validate -f cdh.toml
```

退出码为 0 表示配置有效。验证成功时可能没有输出。这一步无需 Docker 或联网。

构建前，确保可以在终端调用 Git，Docker Engine 能运行 Linux `amd64` 容器，Buildx 能构建该平台的镜像。使用 Windows 或 ARM 主机时，先检查[构建环境](docs/user/build-and-lock.zh-CN.md#构建环境)。首次构建需要下载基础镜像和依赖。

```bash
cdh host build -f cdh.toml -t my-comfy:dev --load
```

构建成功后，本地 Docker 中会出现 `my-comfy:dev`。如果只负责构建，可以到此结束，或[推送到镜像仓库](docs/user/build-and-lock.zh-CN.md#发布镜像)供其他机器使用。

### 运行 ComfyUI

在已有该镜像的 Docker 主机上运行。需要 NVIDIA GPU（Turing 或更新架构）、`580.65.06` 或更高版本的驱动和 NVIDIA Container Toolkit 支持。下面的命令只向本机开放界面。

```bash
docker run -d --name comfyui --gpus all -p 127.0.0.1:8188:8188 my-comfy:dev
docker logs --follow comfyui
```

等 ComfyUI 启动后，在该主机打开 [http://localhost:8188](http://localhost:8188)。若页面打不开，先检查启动日志和端口映射。要确认 GPU 能正常工作，请用自己的模型运行一个工作流。

按 `Ctrl-C` 退出日志查看，容器仍在后台运行。执行下列命令停止容器。

```bash
docker stop comfyui
```

下次用 `docker start comfyui` 启动同一个容器。删除或替换容器前，先[保存需要的数据](docs/user/runtime.zh-CN.md#保留模型和下载状态)。

## 接下来

- [添加节点、模型和软件包](docs/user/configuration.zh-CN.md)
- [复用锁文件或发布镜像](docs/user/build-and-lock.zh-CN.md)
- [修改设置、重启或查看日志](docs/user/runtime.zh-CN.md)
- [浏览全部指南和示例](docs/README.zh-CN.md) · [参与开发（英文）](docs/dev/README.md)

## 许可证

[MIT](LICENSE)
