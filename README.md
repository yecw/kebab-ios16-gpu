# kebab-ios16-gpu

OnePlus 8T（一加 8T，kebab / Qualcomm SM8250）16 KiB 页原生 XNU 设备仓库，当前工作分支
`orig-display-migration`：在保持三卷 userdata、Preboot/加密 Data 与 SpringBoard 可恢复的
前提下，把显示栈从内置 `KebabSurface`/`KebabFramebuffer` 迁移到原版
`IOSurface` + `IOMobileGraphicsFamily` + `IOGPUFamily`（GOP/legacy 呈现后端）。

> **2026-12-30 13:59 暂停交接**：最新状态、根因、镜像和后续任务见
> [`HANDOFF-ORIG-DISPLAY-MIGRATION.md`](HANDOFF-ORIG-DISPLAY-MIGRATION.md)。
> 该文档是本分支当前事实来源；以下内容为仓库总览。
> 18:3x 更新：原版 IOSurface 迁移的 `0625`–`0631` 已原生构建并实机验证，详见
> [`docs/IOSURFACE-MIGRATION.md`](docs/IOSURFACE-MIGRATION.md)。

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
- 测试候选镜像：`maintenance/t12-a650-origdisp14clean/`（显示/IOSurface 收口镜像）；
  当前设备 `boot_b` 运行 `maintenance/t12-a650-origdisp16agx/`（增加 20H392 类 ABI 与
  未发布 AGXAccelerator 构造探针，显示/UI 回归正常，未回滚）。证据见
  `maintenance/t12-a650-origdisp16agx/live.log`。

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
  未做 GPU 提交。见
  [`docs/ACCELERATOR-ABI-20H392.md`](docs/ACCELERATOR-ABI-20H392.md)。GPU 驱动独立仓库：
  [`yecw/Adreno650`](https://github.com/yecw/Adreno650)。
- **显示收尾**：处理 logical 1125×2436 与物理 1080×2400 差异；BrightnessControl 尚需
  DCS qualification 才能发布。
- **原版 IOSurface 后续**：计划、补丁（`0625`–`0631`）与实机结果见
  [`docs/IOSURFACE-MIGRATION.md`](docs/IOSURFACE-MIGRATION.md)。下一步为 A650 对原版
  IOSurface 的 GPU BO 导入；原版 IOSurface 像素抓帧（当前 source 2/3 返回 95）与
  `0627` 自测触发尚未做；scaler 原版提供者/`MaxNumLayers=1` 边界待确认。
- **清理**：删除临时 paniclog 补丁 `0699-temp-paniclog-usb.patch`、bridge status/frame
  探针。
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
python3 -B unixnu build kernel \
  -D /Users/luminzhi/UniXNU/kebabwork/align16-20261227/p33-three-volumes-20261229/kebab-ios16-gpu \
  --out /Users/luminzhi/UniXNU/kebabwork/align16-20261227/p33-three-volumes-20261229/out-gpu \
  --kernelcache /Users/luminzhi/UniXNU/kebabwork/ipsw16/kernelcache20H392.macho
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
