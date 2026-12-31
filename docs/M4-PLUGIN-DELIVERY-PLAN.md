# M4 预构建 Metal 插件交付/信任方案与授权清单

> **2026-12-31 交接更新**：用户已指示“亮度不是重点，优先搞 GPU”，但尚未确认本文件 §4 的
> Preboot staging / owner trust / accelerator 发布授权。交接文档见
> [`CODEX-GPU-HANDOFF-20261231.md`](CODEX-GPU-HANDOFF-20261231.md)；当前设备运行
> `origdisp30dvals`（显示亮、触摸正常）。旧 0068/0071/0072 对 P33 的 dry-run 结果：
> 0072 仅 `bsd/conf/files`、`bsd/dev/kebab_usb.c`、`bsd/kern/kebab_apfs_probe.c` 冲突，
> 0071 仅 `kebab_usb.c` 冲突；0068 尚未 dry-run。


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
  1. 同机旧 `kebab-ios16` 分支的 Preboot GPU overlay/accelerator/trust 补丁
     （0068 accelerator 开关、0071 trust 报告、0072 Preboot overlay/staging）尚未移植到
     P33 分支；`kebab_ufs_boot_b_read()`、`kebab_gpu_overlay_prepare()`、console
     `OVERLAY?`/`ACCEL?` 等均不在当前 P33 树；
  2. P33 现用 2 模块原始 trust bundle（sha256 `eb1475f6…`），未接 owner 模块的 boot
     payload 打包入口；`mk-arg-boot.py` 目前只替换 kernel/ADT；
  3. accelerator 的 attach/register/`MetalPluginName` 发布路径（目前只有默认关闭的未发布
     探针；旧 0068 的 `KebabNoAccelerator`/IOGPU 开关与 P33 新 Adreno650/AGX 代码需要整合）；
  4. 旧 `kebab-ios16` 的 `adrenoprobed`/clients/publish 约定（预构建 iOS16 插件只带 bundle；
     `NativeAdrenoMetal.publish`/`.clients` 由 overlay 提供；daemon 属旧分支用户态测试，
     非本次预构建产物的一部分）。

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

## 1.2 已完成的离线 Preboot overlay 记录准备（未 staging/未刷写）

同一 20H392 设备在旧 `kebab-ios16` 分支已有完整的 **Preboot GPU overlay** 参考实现
（0068/0071/0072，见 §2），其 boot 镜像布局与 P33 相同：boot 镜像 74,199,040 B、
boot_b 96 MiB、overlay 尾段固定偏移 `0x4800000`；P33 已有 `0234` native bindfs 基础。
用旧分支的 `tools/kebab-gpu-overlay.py` 对**预构建 iOS16 插件**生成 generation 1 记录
（`maintenance/t12-a650-m4prep/overlay-gen1/`）：

- 输入：`NativeAdrenoMetal.bundle`（16,244,864 B 可执行文件）+ `NativeAdrenoMetal.clients`
  （`backboardd\nSpringBoard\n`，23 B，按旧 PLAN generation 30 示例）+ `--publish`
  （空 `NativeAdrenoMetal.publish` marker，插件 `nm_check_publish_marker()` 检查）。
- 输出 8 个条目（bundle 目录/Info.plist/可执行文件/_CodeSignature/CodeResources/
  gpu-build.json + clients + publish），file_bytes 16,247,928：
  - manifest `hios-gpu-overlay-1.bin` 704 B，sha256 `e700bf10455bc15503fab71904a3bda4c03f4948e1b1304b66e5007246c96116`
  - stage `hios-gpu-overlay-stage-1.bin` 64 B，sha256 `c79a662e5e033c7738458be4178762acca1817dfd3c453e74f5bb2235d9c4158`
  - blob `gpu-overlay-1.zlib` 3,555,496 B，sha256 `469a0e4b8cbbb6920cda1338b6235bb6c8697674c83f84f9d398c54559531311`，
    位于 boot_b offset `0x4800000`，结束约 79.1 MiB < 96 MiB（可容纳）。
  - 插件 Mach-O cdhash `0abd6e00…` 已与 owner trust record 核对一致；
    archive sha256 `80c2eb8e940189b58f492373344051e637794d76d2ba5556b388c83517b5c0de`。
- 已用旧分支的 C host test（`tools/host-tests/gpu-overlay`，ASan+UBSan）验证记录格式/挂载：
  - 真实 generation 1 记录：**588 passed, 1 failed**；唯一失败是测试的 `wrong_mode` 硬编码
    `NativeAdrenoMetal.bundle/libvulkan_freedreno.dylib`，而该 iOS16 预构建插件自包含、
    不含 Turnip dylib；其余格式/变异/staging/每启动检查/mount/权限/链接/panic 路径全通过
    （`maintenance/t12-a650-m4prep/overlay-gen1/hosttest.log`）。
  - 同布局 fixture generation 1（8 条目，用签名的 arm64 `libvulkan_freedreno.dylib` 夹具
    替换 `gpu-build.json`，仅用于测试）：**591 passed, 0 failed**
    （`maintenance/t12-a650-m4prep/overlay-fixture/hosttest.log`）。
  - 本机 macOS 运行参考 harness 时需临时 gcc wrapper 补 errno 宏并加 OpenSSL include 路径；
    未改参考源码，不进入仓库或镜像。
- **未做**：未写入 Preboot、未生成/刷写带 tail 的 boot 镜像、未修改 device tree
  `/chosen/hios-gpu-overlay`/`hios-gpu-metal`、未加载插件或发布 accelerator。旧
  `kebab_gpu_overlay.c`/`kebab-boot-tail.py` 与 0072 kernel 支持尚未移植到 P33 分支。
  旧 `kebab-trust-bundle.py` 需要原始 IPSW，当前 P33 未提供 IPSW；已有 3 模块 owner trust
  bundle 可通过结构校验。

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

### 方案 A（推荐，同机旧 `kebab-ios16` Preboot overlay 路线，不写 Data）

1. 移植旧 `kebab-ios16` 同机参考：`0072` Preboot GPU overlay（staging 维护模式从 boot_b 尾段
   读压缩 bundle，验证 SHA-256/权限后写入 `/private/preboot/.hios-gpu-<generation>`；每次
   正常启动以只读 union 方式 bind-mount 到 `/System/Library/Extensions`；失败不挂载/可卸载）、
   `0071` trust 报告/owner 模块加载、`0068` accelerator 开关。
2. 使用同机旧工具链：`kebab-gpu-overlay.py` 生成 manifest/stage/blob（本方案 §1.2 已对预构建
   iOS16 插件生成 generation 1 离线记录），`kebab-boot-tail.py` 把 blob 追加到 boot 镜像尾段，
   DT 加入 `/chosen/hios-gpu-overlay`/`/chosen/hios-gpu-metal`（均默认关闭/可回退）。
3. owner trust bundle（原 Apple 2 模块不变 + owner 模块含插件 CDHash）写入 boot payload；
   插件通过 `/System/Library/Extensions/NativeAdrenoMetal.bundle` 被 Metal 发现。
4. 在受控 M4 启动打开 switch，发布 accelerator（attach/register/`MetalPluginName`）并验收；
   失败保持原样记录并可回退到 `origdisp20vblank5` 干净镜像/原 Preboot 快照。

**优点**：同设备已有完整参考与 591 项 host test；不写 Data/SystemOS（只经维护 staging 写
Preboot 目录，正常启动 RO）；与 P33 现有 `0234` bindfs、74,199,040 B boot 镜像布局一致。
**代价**：需移植 0072/0071/0068 与 boot tail/DT 工具，M4 验证周期较长，仍需用户授权。

### 方案 B（Data addon 路线，参考 sheng/gts）：移植 GPU addon + owner trust + 发布
1. 将参考 GPU addon 写入器/`/private/var/ngpu` 挂载与 trust 模块打包移植到 P33
   8796，默认关闭（boot arg 控制，未授权/未加 addon 时保持当前干净启动）。
2. 在 Data 上准备 addon 文件（`/private/var/ngpu/addons/NativeAdrenoMetal.bundle/*`、
   `bin/adrenoprobed`、`daemons/org.blu-sharky.adrenoprobed.plist`）；需明确是否允许
   写入 Data 及备份/回滚方式（见 §4）。
3. owner trust bundle = 一个 owner 模块（插件/守护进程 CDHash）+ 原始 Apple 2 模块
   逐字节不变；通过 DarwinBoot payload 加载，原 AMFI/CS 策略不变。
4. 在受控 M4 启动中发布 accelerator（attach/register/`MetalPluginName`）并运行插件，
   按 §5 验收；失败保持原样记录并可回退到 vblank5 干净镜像。

### 方案 C：Data 上的只读 bindfs addon 视图（无同机 rootfs 参考）
- 参考 `OfflineMetalAddon.h` 的 bindfs 方式，把插件放在 Data 只读/临时目录并 union
  到 `/System/Library/Extensions`。仍需 rootfs/用户态触发（P33 rootfs 只有早期静态
  `launchd`，原版 userland 无该钩子）与 bindfs-allow entitlement；找不到 P33 对应
  参考，**不建议作为首选**，除非用户明确接受额外的 rootfs/用户态集成。

### 方案 D：暂缓 M4
- 继续显示收尾（最终屏幕唤醒/可见性、logical 1125×2436、source 3 抓帧、人工目视），
  保持 accelerator/插件不发布。此选项不推进 A650/Metal 目标。

## 4. 需要用户明确授权的决策点

1. **交付路线**：是否同意采用方案 A（同机 Preboot GPU overlay，不写 Data/SystemOS），
   移植旧 `kebab-ios16` 的 0068/0071/0072 + overlay/staging/DT 开关；或选择方案 B（Data
   `/private/var/ngpu` addon）；或暂缓。
2. **Preboot/维护 staging**：方案 A 需要一次维护模式写入 `/private/preboot/.hios-gpu-1`
   （Preboot 可写、正常启动只读；不触碰 Data/SystemOS）；是否允许，以及允许的前置备份/
   回滚方式（例如保留 Preboot 原状/恢复原镜像）。
3. **trustcache**：是否允许在 DarwinBoot payload boot bundle 中追加 owner 模块（插件
   CDHash `0abd6e00…`；当前已有离线 3 模块 bundle，未刷写）；原 Apple 2 模块必须逐字节
   不变，不放宽 AMFI/MACF/ACL/Sandbox；M4 后保留或恢复原 bundle。
4. **accelerator 发布与受控 M4 启动**：是否允许一次受控 M4 启动，打开 overlay/accelerator
   开关（`/chosen/hios-gpu-overlay`、`/chosen/hios-gpu-metal` 或等价配置），发布
   `AGXAccelerator`（attach/register/`MetalPluginName`/`MetalPluginClassName`）并运行预构建
   插件；允许的失败现场记录与回退；确认仍禁止 PAS13/`PIPAGPU`。
5. **验收与保留**：三卷 userdata、Preboot/加密 Data、SpringBoard 可恢复；若插件/发布
   导致不可恢复风险，是否允许按原镜像 `origdisp20vblank5` 回退并保留日志。

## 5. M4 验收项目（授权后）

1. 驱动/传输：插件 open `0x4147`、tunnel/mailbox、`QUERY`/`GET_DEVICE_INFO` 返回
   ABI v2 + A650 `0x06050002`、`CREATE_QUEUE`、`GET_STATUS`、`BO_IMPORT`（真实
   IOSurface）、`BO_MAP`、`SUBMIT`（方法 5 回退，方法 19–21 不存在时）、`WAIT_FENCE`。
2. Metal 发现：`NativeAdrenoMetalDevice` 加载、accelerator 注册、Metal 设备可见；
   显示/桌面不回归；`CoreAnimation` 能使用新设备（或明确仍走软件路径及原因）。
3. 真实合成：至少一帧经 A650 写入原版 IOSurface/显示链，GOP 抓帧或帧扫描有非黑像素
   证据；无 panic、无 watchdog 失联、无 SB ABORT；插件/overlay 记录（manifest/stage/
   cdhash）与 boot 日志一致。
4. 安全/卷：三卷/Data/Preboot 可挂载，owner/keys/AKS/watchdog 语义未改；trust 原模块
   不变；回退可恢复。
5. 记录：失败原样记录，不以服务存活替代功能验收；最终由用户确认是否保留 M4 改动。

在获得 §4 授权前，不实施上述改动；当前设备保持 `origdisp20vblank5` 干净现场。

## 6. 2026-12-31 12:40 阶段 1 实施记录（默认关闭，未授权 M4 激活）

- 已实现并默认关闭构建（series 501 项，raw `f6daddb9…` / adapted `3a4d3c29…`）：
  - `0641`：0072 Preboot GPU overlay/staging；`OVERLAY?`；无 `/chosen/hios-gpu-overlay`
    时不挂载、不写，默认启动日志 `KEBAB GPU OVERLAY: no manifest in the device tree, nothing mounted`。
  - `0642`：0071 `TRUST?` 只读报告（默认关闭实机已验证 base 2 模块、control absent）。
  - `0643`：参考 zzw 的 `NativeSandboxGrantProcess`（仅显式设置该属性的服务按进程名放行）。
  - `GpuPowerProbe.cpp`：`/chosen/hios-gpu-metal` DT 开关接 P33 现有 Adreno650 AGX 与
    `publishMetal`（1/2 运行 M3 链，2 发布插件名）；旧 0068 `KebabNoAccelerator`/`ACCEL?`
    open 计数未移植（P33 已有新 AGX 类与 metal rows）。
- 离线产物（`maintenance/t12-a650-m4-stage1/`）：staging-tail img `dbb49a48…`（79,056,896B）、
  normal-metal0 `00ed3a46…`、normal-metal2 `060ba791…`、owner trust 3 模块 `e5fe8b99…`、
  staging/normal ADTs 与记录；`mk-arg-boot.py --trustcache` 已加（`patches/hosts/mk-arg-boot-trustcache.patch`）。
- 默认关闭实机：`t12-a650-m4-defaultoff`（raw `f6daddb9…`、boot `b7436439…`、原 ADT
  `a12d6f7e…`、原 2 模块 trustcache `eb1475f6…`）已刷 boot_b 并启动；`OVERLAY?` 无 manifest、
  `TRUST?` 2 个 base 模块、UI state=2、无 panic（~4min 窗口）。
- **仍未授权/未执行**：Preboot staging、owner trust 写入、normal-metal2 启动、accelerator/
  插件发布、M4 验收；这些仍须用户明确确认。M3 mode 9/publishMetal 硬件链尚未在 M4 场景实机验证。
- 设备在前一 30dvals 长时 panic 后经 fastboot 刷回默认关闭候选恢复；panic 原因未保留，
  不声称长期稳定。
