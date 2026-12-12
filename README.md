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

ComfyUI Docker Helper (`cdh`) builds a CUDA image for ComfyUI from a TOML file. Choose the ComfyUI and PyTorch versions, add custom nodes and models, then reuse the locked inputs for your next build.

You can build and run on different machines. The image includes cdh to manage ComfyUI, downloads, hooks and logs.

```text
Build host                      GPU host
cdh.toml → cdh host build → image → docker run → ComfyUI
```

## Quick start

Already have a cdh image? [Start it on a GPU host](#run-comfyui).

### Install cdh

Use Python 3.12–3.14 on Linux (x86_64 or ARM64), Windows (x86_64) or macOS (ARM64). Install with uv, or use `pip install comfyui-docker-helper` in a virtual environment.

```bash
uv tool install comfyui-docker-helper
cdh --version
```

### Build your first image

Save [minimal.toml](examples/minimal.toml) as `cdh.toml` in an empty directory. Open a terminal there and check the configuration locally.

```bash
cdh host validate -f cdh.toml
```

An exit code of 0 means the configuration is valid. Validation can be silent and needs neither Docker nor network access.

For the build, put Git on `PATH` and make sure Docker Engine can run Linux `amd64` containers and Buildx can build them. Check the [Windows and ARM requirements](docs/user/build-and-lock.md#build-hosts) if applicable. The first build downloads the base image and dependencies.

```bash
cdh host build -f cdh.toml -t my-comfy:dev --load
```

A successful build loads `my-comfy:dev` into local Docker. If you build for another machine, you can stop here or [push to a registry](docs/user/build-and-lock.md#publish-an-image).

### Run ComfyUI

On the Docker host with the image, use an NVIDIA GPU (Turing or newer), driver `580.65.06` or later and NVIDIA Container Toolkit support. The example publishes the UI only on that machine.

```bash
docker run -d --name comfyui --gpus all -p 127.0.0.1:8188:8188 my-comfy:dev
docker logs --follow comfyui
```

Open [http://localhost:8188](http://localhost:8188) on the host once ComfyUI starts. If the page fails to load, check the startup log and port mapping. To verify GPU execution, run a workflow with your own model.

Press `Ctrl-C` to leave the log viewer. The container keeps running. Run the following command to stop it.

```bash
docker stop comfyui
```

Use `docker start comfyui` to run the same container again. [Save your data](docs/user/runtime.md#keep-models-and-download-state) before removing or replacing it.

## Next steps

- [Add nodes, models and packages](docs/user/configuration.md)
- [Reuse a lock or publish images](docs/user/build-and-lock.md)
- [Change settings, restart or read logs](docs/user/runtime.md)
- [Browse all guides and examples](docs/README.md) · [Contribute](docs/dev/README.md)

## License

[MIT](LICENSE)
