# ComfyUI Docker Helper

English | [简体中文](README.zh-CN.md)

[![CI](https://github.com/jimlee2048/comfyui-docker-helper/actions/workflows/ci.yml/badge.svg?branch=main&event=push)](https://github.com/jimlee2048/comfyui-docker-helper/actions/workflows/ci.yml?query=branch%3Amain+event%3Apush)
[![PyPI version](https://img.shields.io/pypi/v/comfyui-docker-helper.svg)](https://pypi.org/project/comfyui-docker-helper/)
[![Python versions](https://img.shields.io/pypi/pyversions/comfyui-docker-helper.svg)](https://pypi.org/project/comfyui-docker-helper/)

> [!IMPORTANT]
>
> - This is an independent, unofficial project. It is not affiliated with or endorsed by the ComfyUI project.
> - This project is in early development; features and configuration are not guaranteed to remain stable.
> - All code, tests, and documentation in this project are produced by AI coding agents, with humans providing requirements, direction, and review.

ComfyUI Docker Helper (`cdh`) builds a CUDA image for ComfyUI from a TOML file.

- Choose ComfyUI and PyTorch versions, then add your nodes and models.
- Reuse locked versions across builds.
- Manage downloads, hooks and logs with the `cdh` command included in the image.

You can build and run the image on the same machine or use a separate GPU host.

```mermaid
flowchart LR
    subgraph build["Build host"]
        config["cdh.toml"] -->|cdh host build| image["Docker image"]
    end
    subgraph run["GPU host"]
        app["ComfyUI"]
    end
    image -->|docker run| app
```

## Quick start

Already have a cdh image? [Start it on a GPU host](#run-comfyui).

### Install cdh

cdh supports Python **3.12, 3.13 and 3.14** on these hosts.

- **Linux** — x86_64 or ARM64
- **Windows** — x86_64
- **macOS** — ARM64 (Apple silicon)

Choose one installation method.

**Install with uv (recommended)**

```bash
uv tool install comfyui-docker-helper
```

**Install with pip**

Activate your Python virtual environment first.

```bash
python -m pip install comfyui-docker-helper
```

**Check the installation**

Run this command to see the installed version.

```bash
cdh --version
```

### Build your first image

Save [minimal.toml](examples/minimal.toml) as `cdh.toml` in an empty directory.

Open a terminal in that directory and validate the file. This step works offline without Docker.

```bash
cdh host validate -f cdh.toml
```

An exit code of 0 means the file passed validation, even if the command printed nothing.

Before building, check that your machine can do the following.

- Run Git from the terminal.
- Run Linux `amd64` containers with Docker Engine.
- Build Linux `amd64` images with Docker Buildx.

On Windows or ARM, check the [additional requirements](docs/user/build-and-lock.md#build-hosts).

Build the image and load it into local Docker. The first build downloads the base image and dependencies.

```bash
cdh host build -f cdh.toml -t my-comfy:dev --load
```

Once `my-comfy:dev` is available locally, the build is complete.

Building for another machine? [Push the image to a registry](docs/user/build-and-lock.md#publish-an-image) so the GPU host can pull it.

### Run ComfyUI

The Docker host running `my-comfy:dev` needs all three prerequisites.

- NVIDIA GPU with Turing architecture or newer
- NVIDIA driver compatible with the image’s CUDA version. For the minimal example (CUDA 13.2), we recommend Linux driver `595.58.03` or later.
- NVIDIA Container Toolkit configured for Docker

Start the container and follow its logs. This port mapping limits access to the local host.

```bash
docker run -d --name comfyui --gpus all -p 127.0.0.1:8188:8188 my-comfy:dev
docker logs --follow comfyui
```

Once ComfyUI starts, open [http://localhost:8188](http://localhost:8188) on the GPU host.

- If the page fails to load, check the startup log and port mapping.
- To verify GPU execution, run a workflow with your own model.

### Stop and start the container

Press `Ctrl-C` to leave the log viewer. The container keeps running in the background.

To stop the container, run the following command.

```bash
docker stop comfyui
```

Use `docker start comfyui` to start the same container again.

[Save your data](docs/user/runtime.md#keep-models-and-download-state) before removing or replacing the container.

## Next steps

- [Add nodes, models and packages](docs/user/configuration.md)
- [Reuse a lock or publish images](docs/user/build-and-lock.md)
- [Change settings, restart or read logs](docs/user/runtime.md)
- [Browse all guides and examples](docs/README.md)
- [Contribute](docs/dev/README.md)

## License

[MIT](LICENSE)
