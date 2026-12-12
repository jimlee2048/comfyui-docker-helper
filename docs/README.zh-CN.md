# 文档导航

[English](README.md) | 简体中文

[安装 cdh 并构建镜像](../README.zh-CN.md#快速开始) · [运行已有镜像](../README.zh-CN.md#运行-comfyui)

## 构建镜像

| 任务 | 从这里开始 |
| --- | --- |
| 定制 ComfyUI | [节点](user/configuration.zh-CN.md#添加自定义节点) · [模型和工作流](user/configuration.zh-CN.md#添加模型和工作流) · [软件包](user/configuration.zh-CN.md#选择版本和软件包) · [钩子](user/configuration.zh-CN.md#运行构建钩子) |
| 共享配置 | [合并规则](user/configuration.zh-CN.md#合并配置文件) · [字段参考](../examples/full.toml) |
| 重复构建 | [锁定模式](user/build-and-lock.zh-CN.md) · [本地文件](user/build-and-lock.zh-CN.md#本地文件) · [准备好的目录](user/build-and-lock.zh-CN.md#直接构建已准备的目录) |
| 访问私有来源 | [Git 和模型凭据](user/credentials.zh-CN.md) |
| 发布镜像 | [标签与缓存](user/build-and-lock.zh-CN.md#发布镜像) |

## 管理容器

- [挂载存储和配置](user/runtime.zh-CN.md#保留模型和下载状态) · [让修改生效](user/runtime.zh-CN.md#让修改生效)
- [下载模型](user/downloads.zh-CN.md) · [轮换令牌](user/downloads.zh-CN.md#轮换运行时令牌)
- [查看日志](user/runtime.zh-CN.md#查看日志) · [开启 SSH](user/runtime.zh-CN.md#ssh-访问) · [执行钩子](user/runtime.zh-CN.md#运行时钩子与启动顺序)

## 参与开发（英文）

[开发指南](dev/README.md) · [测试](../tests/README.md) · [发布](dev/releasing.md)
