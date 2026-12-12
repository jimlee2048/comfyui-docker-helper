# Documentation

English | [简体中文](README.zh-CN.md)

[Install cdh and build an image](../README.md#quick-start) · [Run an existing image](../README.md#run-comfyui)

## Build an image

| Task | Start here |
| --- | --- |
| Customize ComfyUI | [Nodes](user/configuration.md#add-a-custom-node) · [Models and workflows](user/configuration.md#add-models-and-workflows) · [Packages](user/configuration.md#choose-versions-and-packages) · [Hooks](user/configuration.md#run-build-hooks) |
| Share configuration | [Merge rules](user/configuration.md#combine-configuration-files) · [Field reference](../examples/full.toml) |
| Repeat a build | [Lock modes](user/build-and-lock.md) · [Local files](user/build-and-lock.md#local-files) · [Prepared directories](user/build-and-lock.md#build-a-prepared-directory) |
| Use private sources | [Git and model credentials](user/credentials.md) |
| Publish an image | [Tags and cache](user/build-and-lock.md#publish-an-image) |

## Operate a container

- [Mount storage and configuration](user/runtime.md#keep-models-and-download-state) · [Apply changes](user/runtime.md#apply-a-change)
- [Download models](user/downloads.md) · [Rotate tokens](user/downloads.md#rotate-a-runtime-token)
- [Inspect logs](user/runtime.md#read-logs) · [Enable SSH](user/runtime.md#ssh-access) · [Run hooks](user/runtime.md#runtime-hooks-and-startup-readiness)

## Develop cdh

[Developer guides](dev/README.md) · [Testing](../tests/README.md) · [Releases](dev/releasing.md)
