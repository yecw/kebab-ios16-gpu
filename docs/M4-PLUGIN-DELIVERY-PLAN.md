# M4 预构建 Metal 插件交付/信任方案与授权清单

日期：2026-12-30（Asia/Shanghai）。对象：kebab / SM8250 / 16 KiB XNU 8796.141.3 /
iOS 16.7.16 20H392，`orig-display-migration` 分支。本文是 M4 的**方案与授权请求**，不是
已执行记录：当前没有安装插件、没有发布 accelerator、没有修改 rootfs/Data/trustcache。

## 1. 当前前置状态

- M2 原版显示栈已收口：原版 `IOSurface`/`IOMobileGraphicsFamily`/`IOGPUFamily` 预链接；
  `NativeLegacyDisplay` + GOP CPU 呈现；GOP source 2 抓帧实测全屏 UI
  `nonblack=2591997`；`0634` + 硬件 INTID115 IRQ sampler 后 `DSIPROBE` 通过
  （`error=0 count=9 power=9c brightness=399/349/399 id=a5/5/1 software-delta=0`）并发布
  `KebabBacklightControl`。详见 `M2-CLEAN-QUALIFICATION.md`。
- M3 已完成 20H392 `IOAcceleratorES`/AGXAccelerator 未发布探针与 `IOGPU` 704 字节 ABI
  记录；预构建 iOS16 `NativeAdrenoMetal.bundle` 与 P33 驱动的离线兼容性审计见
  `METAL-PLUGIN-COMPAT-20H392.md`（ABI v2、open type `0x4147`、tunnel/mailbox、方法
  1–18、BO_IMPORT、Submit 回退；主要阻塞是插件交付/信任，而非驱动方法表）。
- 预构建插件：`metal-16k-20261230/github-20H392/artifacts/NativeAdrenoMetal.bundle`
  - 可执行文件 sha256 `261c13740007392a237fd3690d9703dd4d1e328aa7bca768fd656a995fe42832`
  - adhoc CDHash `0abd6e00c8b1ea63727ed54c84674244215653f2`，min iOS 16.0，
    `NSPrincipalClass=NativeAdrenoMetalDevice`，一并为 `a650.zip`/`trust.json`/`codesign.txt`/`otool.txt`。
- P33 当前不具备（已核对）：
  1. 内核 `gpu-addon` 写入器/挂载器（`NGPUADD2` 文件写入 `/private/var/ngpu` 后把
     `addons` 覆盖到 `/System/Library/Extensions`）与 `GpuAddon` `/chosen/memory-map` 映射；
  2. `adrenoprobed` 及 `org.blu-sharky.adrenoprobed.plist` 等 addon 用户态；
  3. 增加 owner 模块的 trust bundle 构建/打包入口（P33 现用 2 模块原始 trust bundle，
     sha256 `eb1475f643f45a974ebd40596f6e2b1cdf40205d2ca3c6094d774886099399c3`）；
  4. accelerator 的 attach/register/`MetalPluginName` 发布路径（目前只有默认关闭的未发布
     探针，`GpuPowerProbe.cpp` 中相关代码属于 sheng 路径，未在 P33 启用）。

## 1.1 已完成的离线准备（未刷写）

- 用旧树参考 `scripts/trust-append-module.py`，以 P33 原始 2 模块 trust bundle
  （sha256 `eb1475f6…`）为输入，把预构建插件 CDHash `0abd6e00…` 追加为第三个 owner
  模块（布局：原始 OS 模块 + 原始 Cryptex 模块逐字节不变，末尾 1 个 owner 模块，含 1 个
  CDHash、hashType 2），输出到仓库外的
  `maintenance/t12-a650-m4prep/owner-trust-3mod.bundle`：
  - output sha256 `e5fe8b99ce6bb6f447f9e0a264793d8392e8bd6985d2adb8bfe5c16fe72f0c5a`
  - 结构校验（按 DarwinBoot `ValidTrustCaches` 规则）通过；原 Apple 2 模块逐字节相等。
  - 该文件**没有刷入设备**；尚未包含 `adrenoprobed`（尚未构建）的 CDHash；P33
    `mk-arg-boot.py` 目前只替换 kernel/ADT，尚未接入该 3 模块 bundle。
- 预构建 `a650.zip` 只含插件 bundle + trust/codesign 元数据，不含 `adrenoprobed`/plist/
  `NGPUADD2` addon；GPU addon 的完整打包仍需先完成 §2 的移植与守护进程构建。

## 2. 参考实现（必须先于实现确认）

- GPU addon 文件格式与构建：
  - 旧 20H392 树 `scripts/make-gpu-addon.py`（`NGPUADD2` 压缩文件布局）、
    `scripts/add-gpu-plugin-data.py`、`scripts/addon-add-dir.py`；
  - `refs/gts7xlwifi/scripts/t970-addon-add.py`（addon 文件读写格式）；
  - `refs/gts7xlwifi/scripts/t970-gpu-userspace-swap.py`（替换 addon 内插件/守护进程
    文件并追加 trust 模块）。
- 内核 addon 写入/挂载与嵌入式 payload：
  - `refs/gts7xlwifi/patches/xnu/t970-gpu-addon-embedded.patch`、
    `refs/gts7xlwifi/package/T970GpuAddon.S`；
  - `refs/UniXNU-sheng/patches/xnu-12377/zzzz-sheng-ipados27-bringup.patch`
    （`native_gpu_addon_prepare()`/`native_gpu_addon_mount()`，由
    `bsd/kern/kern_exec.c` 在 init 前把 `/private/var/ngpu` 文件写入并 union 到
    `/System/Library/Extensions`；含 `native_ram_block_gpu_addon` 与 `gpu-addon=1`）。
  - 注意：参考基于 iOS27/XNU 12377 或 gts7xlwifi 的 RamBlock/Data seed；P33 的
    Data 是原版加密卷、但已有 `0234` native bindfs 与 original cryptex RO union 基础，
    仍需把 addon 写入器/挂载器按 8796 移植并核对路径/权限/trust。
- 信任模块：
  - 旧 20H392 树 `scripts/make-owner-trust-bundle.py`（owner 模块 + 两个原始 Apple
    模块，原模块逐字节不变；校验 DarwinBoot `ValidTrustCaches` 结构）；
  - 旧树 `scripts/trust-append-module.py`（向已有 trust bundle 追加一个 v2 模块，
    保留原模块；P33 原始 bundle 为 2 模块）；
  - `refs/gts7xlwifi/scripts/t970-gpu-userspace-swap.py` 用 `trust-append-module.py`
    将插件/守护进程/Turnip 的 CDHash 追加为 owner 模块；
  - `refs/nuwa/scripts/build-ios16-system-trust-bundle.py` 等记录 P33 原始 2 模块来源。
- 参考下载/加载与发布：
  - `package/GpuPowerProbe.cpp`（`publishMetal`、`MetalPluginName`/
    `MetalPluginClassName`、`adrenoprobed`/plist 观察，受 `sheng-gpu-selftest` 等门控）；
  - `package/OfflineMetalAddon.h`（P33 已有 offline read-only bindfs 探针，但依赖
    `/private/var/tmp/native-metal-addon.plist` 与用户态 bindfs-allow entitlement，
    不能直接用于原版 iOS rootfs/launchd，只作观察参考）；
  - `metal-16k-20261230/.../perseus-ios16-port/package/PerseusGopDisplay.cpp` 的
    accelerator 分配/发布流程。

## 3. 方案选项

### 方案 A（推荐，最接近 sheng/gts 参考）：移植 GPU addon + owner trust + 发布
1. 将参考 GPU addon 写入器/`/private/var/ngpu` 挂载与 trust 模块打包移植到 P33
   8796，默认关闭（boot arg 控制，未授权/未加 addon 时保持当前干净启动）。
2. 在 Data 上准备 addon 文件（`/private/var/ngpu/addons/NativeAdrenoMetal.bundle/*`、
   `bin/adrenoprobed`、`daemons/org.blu-sharky.adrenoprobed.plist`）；需明确是否允许
   写入 Data 及备份/回滚方式（见 §4）。
3. owner trust bundle = 一个 owner 模块（插件/守护进程 CDHash）+ 原始 Apple 2 模块
   逐字节不变；通过 DarwinBoot payload 加载，原 AMFI/CS 策略不变。
4. 在受控 M4 启动中发布 accelerator（attach/register/`MetalPluginName`）并运行插件，
   按 §5 验收；失败保持原样记录并可回退到 vblank5 干净镜像。

### 方案 B：不写 Data 的只读 addon 视图
- 参考 `OfflineMetalAddon.h` 的 bindfs 方式，把插件放在 Data 只读/临时目录并 union
  到 `/System/Library/Extensions`。仍需 rootfs/用户态触发（P33 rootfs 只有早期静态
  `launchd`，原版 userland 无该钩子）与 bindfs-allow entitlement；找不到 P33 对应
  参考，**不建议作为首选**，除非用户明确接受额外的 rootfs/用户态集成。

### 方案 C：暂缓 M4
- 继续显示收尾（最终屏幕唤醒/可见性、logical 1125×2436、source 3 抓帧、人工目视），
  保持 accelerator/插件不发布。此选项不推进 A650/Metal 目标。

## 4. 需要用户明确授权的决策点

1. **addon/插件交付**：是否允许按方案 A 移植 GPU addon 写入/挂载并安装
   `NativeAdrenoMetal.bundle` + `adrenoprobed`；是否允许在 Data 写入
   `/private/var/ngpu/*`（含备份/回滚方案），或要求完全不写 Data（则需另行确认方案）。
2. **trustcache**：是否允许在 DarwinBoot payload 的 trust bundle 中追加一个 owner
   模块（插件/守护进程 CDHash）；原 Apple 模块必须逐字节不变，不放宽 AMFI/MACF/ACL/
   Sandbox。M4 验证后能否保留或必须恢复原 2 模块 bundle。
3. **accelerator 发布与实机验证**：是否允许一次受控 M4 启动，发布 `AGXAccelerator`
   （attach/register/`MetalPluginName`）并运行预构建插件；允许的失败现场记录与回退
   方式；确认仍禁止 PAS13/`PIPAGPU`（单次授权已用完）。
4. **验收与保留**：三卷 userdata、Preboot/加密 Data、SpringBoard 可恢复；若插件/发布
   导致不可恢复风险，是否允许按原镜像 `origdisp20vblank5` 回退并保留日志。

## 5. M4 验收项目（授权后）

1. 驱动/传输：插件 open `0x4147`、tunnel/mailbox、`QUERY`/`GET_DEVICE_INFO` 返回
   ABI v2 + A650 `0x06050002`、`CREATE_QUEUE`、`GET_STATUS`、`BO_IMPORT`（真实
   IOSurface）、`BO_MAP`、`SUBMIT`（方法 5 回退，方法 19–21 不存在时）、`WAIT_FENCE`。
2. Metal 发现：`NativeAdrenoMetalDevice` 加载、accelerator 注册、Metal 设备可见；
   显示/桌面不回归；`CoreAnimation` 能使用新设备（或明确仍走软件路径及原因）。
3. 真实合成：至少一帧经 A650 写入原版 IOSurface/显示链，GOP 抓帧或帧扫描有非黑像素
   证据；无 panic、无 watchdog 失联、无 SB ABORT。
4. 安全/卷：三卷/Data/Preboot 可挂载，owner/keys/AKS/watchdog 语义未改；trust 原模块
   不变；回退可恢复。
5. 记录：失败原样记录，不以服务存活替代功能验收；最终由用户确认是否保留 M4 改动。

在获得 §4 授权前，不实施上述改动；当前设备保持 `origdisp20vblank5` 干净现场。
