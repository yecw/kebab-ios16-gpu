# kebab-ios16-gpu

> [A650 离线复核与 PR #12 评审](docs/A650-OFFLINE-20H392.md) · 15 个组件已固定，500 项补丁的 16 KiB 内核已实机启动（修复 `XnuPrelink` 的 `__PRELINK_INFO` 布局后）；M4 staging/overlay owner-trust 已验证，metal=0 未触发 GPU/PAS13。已合并 PR #13 推进计划（`docs/ADVANCEMENT-PLAN-20270101.md`，基线 `a640a55`）；当前设备为 normal0 `a3082758…`（overlay gen2/TRUST 3/metal=0；本次 DCS error=0、BACKLIGHT 发布、UI state=2）。normal-metal2 已实机 `METAL ok` 注册，但 grant 候选显示端拒绝 `&w4a`；关闭 XR10 alias 会让 backboardd Metal pipeline 崩溃。P1 主机审计见 `docs/XR10-DISPLAY-AUDIT-20270101.md`；下一步实机实验待 P3 当次授权。以下 501 项记录仅适用于旧设备现场。

> **2026-12-31 Codex 交接**：GPU/M4 任务交接与当前设备/授权状态见
> [`docs/CODEX-GPU-HANDOFF-20261231.md`](docs/CODEX-GPU-HANDOFF-20261231.md)。
> 当前设备运行 `t12-a650-m4-defaultoff`（M4 阶段 1 默认关闭移植；`OVERLAY?` 无 manifest、
> `TRUST?` 2 个 base 模块、UI state=2、无 panic）；显示/触摸沿用在 27hold 已验证的路径，
> 亮度滑块暂缓；M4 的 Preboot staging/owner trust/accelerator 发布授权尚未确认。


OnePlus 8T（一加 8T，kebab / Qualcomm SM8250）16 KiB 页原生 XNU 设备仓库，当前工作分支
`orig-display-migration`：在保持三卷 userdata、Preboot/加密 Data 与 SpringBoard 可恢复的
前提下，把显示栈从内置 `KebabSurface`/`KebabFramebuffer` 迁移到原版
`IOSurface` + `IOMobileGraphicsFamily` + `IOGPUFamily`（GOP/legacy 呈现后端）。

> **2026-12-30 13:59 暂停交接**：最新状态、根因、镜像和后续任务见
> [`HANDOFF-ORIG-DISPLAY-MIGRATION.md`](HANDOFF-ORIG-DISPLAY-MIGRATION.md)。
> 该文档是本分支当前事实来源；以下内容为仓库总览。
> 21:4x 更新：M2 显示栈收口完成干净候选 `origdisp17m2final`，新增 GOP capture source 2
> `origdisp19gopcap3` 与 DCS/背光资格 `origdisp20vblank5`（`0625`–`0634`；
> 临时 `0699` 已移除、探针默认关闭）；M2 判定见
> [`docs/M2-CLEAN-QUALIFICATION.md`](docs/M2-CLEAN-QUALIFICATION.md)，IOSurface 细节见
> [`docs/IOSURFACE-MIGRATION.md`](docs/IOSURFACE-MIGRATION.md)，M4 交付/信任方案与授权清单见
> [`docs/M4-PLUGIN-DELIVERY-PLAN.md`](docs/M4-PLUGIN-DELIVERY-PLAN.md)。

## 当前状态（`orig-display-migration`）

原版显示栈已在本机跑通，P0 崩溃已修复并实机验证：

- 预链接组件 32 个：含原版 `com.apple.iokit.IOSurface`、
  `com.apple.iokit.IOMobileGraphicsFamily`、`com.apple.iokit.IOGPUFamily` 及其依赖；
  原版 `IOCoreSurfaceRoot` 服务生效。
- 原版 `IOMobileFramebufferLegacy` 生命周期由 `NativeLegacyDisplay` 绑定，
  `package/KebabGopDisplay.cpp` 完成 kext 启动、GOP nub 创建/挂接、
  `NativeLegacyDisplay` 分配与启动。
- GOP/legacy 呈现：`NativeLegacyDisplay` 把原版 compositor 帧 CPU 拷贝到 firmware GOP
  （`0x9c000000`, 1080×2400, stride 4320）；`origdisp14clean` 实测 **21 swaps / 21
  retirements**，无 reject。
- 用户态：`SpringBoard`（pid 26）、`backboardd`（pid 56）、`aggregated`（pid 74）存活；
  `IOMFB_FDR_Loader`/`backboardd`/`aggregated` 通过原版用户客户端打开显示。
- 原版 IOSurface 路径：真实原版 IOSurface 对象（`1080x2400, stride=4352,
  fmt=0x42475241, planes=0, alloc=10444800`）经 descriptor 拷贝到 GOP；前 14 个非黑帧为
  启动 logo（≈28k 像素，bbox 447,1028–633,1260），frame #14–#16 为全屏 UI 内容
  （2.56M/2.59M 非黑像素，bbox 0,0–1079,2399）；中间 5 帧 blank。未做人工视觉确认。
- 内置表面收口：`KebabSurfaceRoot` 不再发布；`KebabSurface.cpp` 与
  `KebabSoftwareScaler.cpp` 已从 `iokit/conf/files.arm64` 移除；`KebabFramebuffer.cpp`
  仅保留硬件辅助，内置呈现路径隔离；native backlight child 改绑到原版 display 服务
  （仍等待 DCS qualification 才发布 BrightnessControl）。
- 稳定性：长跑 >240s 无 panic，watchdog beats/polls 正常；未触发任何新的
  PAS13/`PIPAGPU`。
- M2 干净候选：`maintenance/t12-a650-origdisp17m2final/`（当前设备 `boot_b` 运行镜像；
  606B 启动参数，无 `kebab_driver_test`、无默认探针日志；SpringBoard `state=2
  checkin-completed=1`，watchdog 正常，无 panic）。M3 类 ABI/未发布 AGX 探针镜像保留在
  `maintenance/t12-a650-origdisp16agx/`，需 `kebab-m3-probe` 门控。证据与清理详情见
  [`docs/M2-CLEAN-QUALIFICATION.md`](docs/M2-CLEAN-QUALIFICATION.md)。

### P0 根因摘要

`backboardd` 调 selector `0x4a` 后，用户客户端 vptr 变为 `0xfffffe0000000000`，在
`IOUserClient::callExternalMethod` 的 KEBAB 诊断处 data abort。原因是 20H392 原版
display vtable slot 212 的 `supportedFrameInfo` 调用只传 `(index, count, key)` 三参数，
未设置 `x4`；旧 4 参数 ABI 的 `*mask=0` 把调用链残留的 client/target 指针当 mask，清零了
client vptr 低 32 位。已在 ABI header 与 `NativeLegacyDisplay::supportedFrameInfo` 改为
3 参数并验证。详细链路、地址与证据见交接文档。

### 尚未完成（M2 / 后续）

- **A650 GPU/Metal 接入原版 IOGPUFamily**：`IOGPUFamily` 已预链接，但尚未发布
  `IOAcceleratorES`/`AGXAccelerator`，A650 GPU 尚未接入原版 display；当前不能宣称
  Metal/CoreAnimation GPU 合成或桌面 GPU 加速完成。已实测 20H392 `IOAcceleratorES`
  ABI（136 字节、168 项 vtable，仅 `[0,1,7]` 覆写；`IOGPU` 为 704 字节），并在实机构造
  未发布的 staged `AGXAccelerator` 对象成功；仍未 attach/register、未加载 Metal 插件、
  未做 GPU 提交。参考树已有 iOS16 A650 `NativeAdrenoMetal.bundle` 产物；审计显示 P33 驱动
  传输/ABI 大概率兼容（tunnel/mailbox/ABI v2/Submit 回退）。同机旧 `kebab-ios16` 分支已有
  Preboot GPU overlay/trust/accelerator 参考（0068/0071/0072），P33 已离线生成该插件的
  generation 1 overlay 记录及 3 模块 owner trust bundle（未 staging/刷写）。M4 方案、参考与
  授权清单见 [`docs/M4-PLUGIN-DELIVERY-PLAN.md`](docs/M4-PLUGIN-DELIVERY-PLAN.md)；未获授权前
  不安装插件、不发布 accelerator。见 [`docs/ACCELERATOR-ABI-20H392.md`](docs/ACCELERATOR-ABI-20H392.md)。
  GPU 驱动独立仓库：[`yecw/Adreno650`](https://github.com/yecw/Adreno650)。
- **显示收尾**：`origdisp27hold` 上用户实机确认**显示亮、触摸正常**（0635
  AppleARMBacklight 身份 + 临时 hold-zero 保持初始 DCS 399；backboardd/SpringBoard 稳定）。
  亮度滑块暂缓（滑块走未处理的 `DisplayBrightness` 字典；用户指示优先 GPU）；
  显示时钟 `DCLKTEST` 已通过。
- **原版 IOSurface 后续**：计划、补丁（`0625`–`0635`）与实机结果见
  [`docs/IOSURFACE-MIGRATION.md`](docs/IOSURFACE-MIGRATION.md)。下一步为 A650 对原版
  IOSurface 的 GPU BO 导入；`0632` 修复了 selftest 的 `IOUserClient2022` legacy
  `externalMethod` panic；后续“selftest panic”已定位为 `kebab_apfs_tool=12` 策略白名单
  不允许 `kebab_driver_test=1`（非 selftest 崩溃），selftest 在正常启动保持默认关闭、
  不作 M2 门槛；GOP capture source 2 已实现并实测到全屏 UI（2,591,997 非黑像素），但
  source 3 原版 IOSurface ID 抓帧仍返回 95；GOP 随后被 CA blank 帧清空为最终空屏。
- **清理**：`0699-temp-paniclog-usb.patch` 已移除；状态/帧/表面探针由 `kebab-gop-dbg`
  门控、M3 探针由 `kebab-m3-probe` 门控，默认关闭；`0632`–`0635` 已纳入 series（493 项）。
- **验收**：三卷 userdata、Preboot/加密 Data、MACF/ACL/Sandbox/owner/watchdog 复核；
  更新 `PLAN-METAL-16K` 与交接文档。用户要求“先做完再提交”，收尾前不要提交半成品。

## 仓库与历史

本仓库是 16K P33 设备仓库（原 `UniXNU-kebab` 16K / csfix 线的延续），用于承载：

- `package/`、`drivers/`、`firmware/`、`kits/` 等设备 kit 与驱动源码；
- `patches/xnu-8796-kebab/` 按序回放的 XNU 板级补丁（当前迁移新增 `0621`–`0631` 等）；
- `board.toml`、`components.toml`、`scripts/`、`rootfs/`、`configs/` 等构建/设备配置；
- 历史 bring-up 与 GPU/A650 资格记录仍保存在 `docs/`（含
  [`docs/STATUS.md`](docs/STATUS.md)、[`docs/GPU-ADRENO650-ARCHITECTURE.md`](docs/GPU-ADRENO650-ARCHITECTURE.md)、
  [`docs/16K-BRING-UP-20261203.md`](docs/16K-BRING-UP-20261203.md) 与 `docs/qualification/`）。

历史里程碑（上游 0609 的 A650 命令执行/ZAP/离屏 2D 渲染、16K bring-up 等）属于迁移前
基线，不等于当前原版显示栈或 Metal 已验收；具体边界以 `docs/` 中对应资格记录为准。

## 构建与运行

实际路线使用 Apple OSS XNU 8796.141.3、ARM64/16 KiB 页与 `KEBAB` 板级配置；在具备
Xcode/SDK 与合法 20H392 供体输入的 P33 工作区中构建：

```sh
cd /Users/luminzhi/UniXNU/UniXNU-main
export LC_ALL=C PATH="/opt/homebrew/bin:/opt/homebrew/opt/llvm/bin:$PATH" UNIXNU_NO_PRAM=1 JOBS=10
unset UNIXNU_XNU_COMMIT XNU_NATIVE_PAN
export UNIXNU_UNIQUE_CHIP_ID="$(cat /Users/luminzhi/UniXNU/secrets/UNIXNU_UNIQUE_CHIP_ID)"
export UNIXNU_KERNELCACHE=/Users/luminzhi/UniXNU/kebabwork/ipsw16/kernelcache20H392.macho
python3 -B unixnu build kernel \
  -D /Users/luminzhi/UniXNU/kebabwork/align16-20261227/p33-three-volumes-20261229/kebab-ios16-gpu \
  --out /Users/luminzhi/UniXNU/kebabwork/align16-20261227/p33-three-volumes-20261229/out-gpu \
  --kernelcache "$UNIXNU_KERNELCACHE"
```

之后需按 P33 工作区流程运行 `adapt-watchdog-sandbox-policy.py` 与 `mk-arg-boot.py` 打包；
具体候选镜像、参数、串口日志与交接证据见
[`HANDOFF-ORIG-DISPLAY-MIGRATION.md`](HANDOFF-ORIG-DISPLAY-MIGRATION.md) 及工作区
`HANDOFF-16K-P33-DISPLAY-MIGRATION.md`。

**注意**：公开仓库不保证从全新环境一键复现可刷镜像；刷机只操作 `boot_b`。禁止再次
触发 PAS13/`PIPAGPU`（单次授权已用完）；保留真实 MACF/ACL/Sandbox/owner/watchdog 与
加密 Data；失败时不要提前回滚，先保留现场并定位。

## License

见 [LICENSE](LICENSE)。
