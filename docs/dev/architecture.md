# Architecture

One Python distribution supplies the host CLI and the helpers installed in each Linux image. The host decides what to build. Docker runs the build. The installed runtime manages ComfyUI within one container.

```mermaid
flowchart TD
    Config["TOML layers"] --> Validate["Validate on the host"]
    Validate --> Prepare["Prepare a build context"]
    Sources["Local sources and providers"] --> Prepare
    Prepare <--> Lock["config.lock.toml"]
    Prepare --> Buildx["Docker Buildx"]
    Publish["Tags, output and cache settings"] --> Buildx
    Buildx --> Helpers["Container build helpers"]
    Helpers --> Image["Image and final manifest"]
    Image --> Serve["Tini → cdh container runtime serve"]
    Deploy["Mounted configuration, hooks and environment"] --> Serve
    Serve --> App["ComfyUI, downloads and optional SSH"]
```

`validate` stops before acquisition. `render` prepares or checks the context. `build` uses the same preparation path before invoking Buildx. At runtime, changing a mount can change the next ComfyUI process without rebuilding the image.

## Find the owner of a change

All paths below are in [the package](../../src/comfyui_docker_helper/). Start at the entry point for the behavior and follow the linked constraint before editing.

| Change | Start here | Preserve |
| --- | --- | --- |
| TOML fields, merging or validation | [Build inputs](../../src/comfyui_docker_helper/config/authored/) or [runtime overrides](../../src/comfyui_docker_helper/config/runtime/) | [Separate build and runtime inputs](contracts.md#configuration-lifetimes) |
| Resolution, lock or plan | [Planning](../../src/comfyui_docker_helper/config/planning/) and [host preparation](../../src/comfyui_docker_helper/host/context/service.py) | [Artifact roles](contracts.md#build-artifacts) |
| Local files or nodes | [Files](../../src/comfyui_docker_helper/host/context/local_inputs.py), [nodes](../../src/comfyui_docker_helper/host/context/local_nodes.py) and [filesystem primitives](../../src/comfyui_docker_helper/filesystem/) | [Filesystem boundaries](contracts.md#filesystem-boundaries) |
| Context or Dockerfile | [Materializer](../../src/comfyui_docker_helper/rendering/final_materializer.py) and [renderer](../../src/comfyui_docker_helper/rendering/final_renderer.py) | [Publication and execution](contracts.md#publish-a-context) |
| Package or node installation | [Build helpers](../../src/comfyui_docker_helper/container/build/) | [Package sources](contracts.md#package-sources) and [node order](contracts.md#node-installation) |
| Authentication | [Host session](../../src/comfyui_docker_helper/host/credentials/session.py) and [routes](../../src/comfyui_docker_helper/config/credentials/) | [Credential scope](contracts.md#credentials) |
| Final image checks | [Observer](../../src/comfyui_docker_helper/container/build/manifest/observer.py) and [evidence models](../../src/comfyui_docker_helper/config/evidence/) | [Limits of verification](contracts.md#build-artifacts) |
| File downloads | [Transfer core](../../src/comfyui_docker_helper/container/transfer/core.py) and [runtime files](../../src/comfyui_docker_helper/container/runtime/files/) | [Placement and recovery](contracts.md#download-recovery) |
| Startup, restart or shutdown | [Controller](../../src/comfyui_docker_helper/container/runtime/controller.py) and [lifecycle](../../src/comfyui_docker_helper/container/runtime/lifecycle.py) | [Process ownership](contracts.md#process-ownership) |
| CLI output or retained logs | [Shared output primitives](../../src/comfyui_docker_helper/cli_output/) and [runtime logging](../../src/comfyui_docker_helper/container/runtime/logging.py) | [Streams and history](contracts.md#output-and-logs) |

## Dependency direction

Host orchestration supplies providers to planning. Rendering consumes the result. Keep provider calls out of rendering so checking a context cannot silently acquire different inputs. Shared filesystem primitives support all three layers without importing orchestration policy.

Linux-only implementations stay outside the host import path. Dockerfile instructions invoke narrow container helpers. A helper receives the part of the build plan it needs, so it can run without importing the host workflow.

The [dependency tests](../../tests/unit/host/architecture/test_dependency_direction.py) define the precise import restrictions. Use [Contributing](contributing.md) for environment setup and native-platform expectations.
