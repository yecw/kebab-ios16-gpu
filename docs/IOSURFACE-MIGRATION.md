# 原版 IOSurface 迁移计划与可调用补丁

日期：2026-12-30（Asia/Shanghai）。本文描述 `orig-display-migration` 上从内置
`KebabSurface` 收到原版 `IOSurface` 的步骤。补丁已列入
[`patches/xnu/series`](../patches/xnu/series)。`docs/STATUS.md` 仍以 P3.2 / 0609 为
公开资格记录；本页记录的是迁移分支的实机证据，不替代完整 M2/公开资格。

> **2026-12-30 22:0x 更新**：`0625`–`0635` 已原生构建；临时 `0699` 与默认探针已清理/门控；
> `origdisp17m2final` 为 M2 干净候选，`origdisp19gopcap3` 增加 GOP source 2 抓帧验证；M2 显示
> 依赖见 [`M2-CLEAN-QUALIFICATION.md`](M2-CLEAN-QUALIFICATION.md)。GOP 抓帧实测到全屏 UI
> （2,591,997 非黑像素），随后 CA blank 帧使最终空闲态为空屏；`0634` + NLD 硬件 IRQ
> sampler 后 `DSIPROBE` 通过并发布 `KebabBacklightControl`；`0635` + 自动 DCS 后
> `AppleARMBacklight` 身份 impersonate=1/conforms=1，CoreBrightness 实际发出请求并成功
> 应用到 DCS51（`service input=0 unit=nits-Q16.16 target=0 error=0`）。仍不是 Metal/M4 完成。

## 背景与已关闭的双栈残留

`0621`/`0622` 已拆开类名和服务名：内置根改名 `KebabSurfaceRoot`，原版路径等待
`IOCoreSurfaceRoot`。当时的问题是双栈残留：

- `board.toml` 预链接原版 `IOSurface` / `IOMobileGraphicsFamily` / `IOGPUFamily`；
- `NativeLegacyDisplay` 只接受 `metaCast("IOSurface")`；
- 内置 `KebabSurface.cpp` 仍编译并匹配/注册 `KebabSurfaceRoot`；
- USB capture source 2/3 仍按内置整数 ID 查表。

`0625`–`0631` 已关闭上述残留：内置 `KebabSurfaceRoot` 不再发布；内置 surface/scaler
对象不再编译；`KebabFramebuffer.cpp` 仅保留硬件观测/背光/GPU 等辅助函数，内置
`KebabAppleCLCD` 启动与呈现路径已隔离为不可用，背光改绑到原版 display 服务。

## 本分支新增补丁

这些补丁接在当前 series（含 `0621`–`0624` 与临时 `0699`）之后。

| 补丁 | 作用 | 边界 / 未做 |
| --- | --- | --- |
| `0625-kebab-orig-iosurface-unpublish-builtin-surface-root.patch` | 从 KEBAB `KernelConfigTables` 去掉 `KebabSurfaceRoot` personality；`start` 不再 `registerService` | 保留 `KebabSurfaceRoot` 类定义供历史参考 |
| `0626-kebab-orig-iosurface-reject-builtin-surface-capture.patch` | USB capture source 2/3 明确返回 95，不再把内置 ID 当 compositor 帧 | 由 `0633` 将 source 2 改接原版 GOP；source 3 仍拒绝 |
| `0627-kebab-orig-iosurface-selftest-original-roots.patch` | 自测按名字等待 `IOCoreSurfaceRoot`，显示等待 `IOMobileFramebuffer`；manifest 不再写内置类名 | 不把 selector 13 的内置 `limits[0x16]==1` 套到原版根上凑 PASS；实机尚未触发自测 |
| `0628-kebab-orig-display-bind-backlight-to-original-service.patch` | 在 `KebabFramebuffer.cpp` 导出 `kebab_orig_display_backlight_bind()`，把 native backlight child 绑到当前原版 display 服务（原 start/bind 只有旧 framebuffer 会调用） | 仍等待真实 DCS command/readback qualification 才发布 BrightnessControl；本批不假装亮度服务已发布 |
| `0629-kebab-orig-display-stop-compiling-builtin-scaler.patch` | 从 `iokit/conf/files.arm64` 去掉 `KebabSoftwareScaler.cpp`；原版 `AppleM2ScalerCSCDriver` 为 scaler 提供者 | `KebabSoftwareScaler.cpp` 源码与主机测试仍在树中；不重启内置 scaler |
| `0630-kebab-orig-display-isolate-builtin-surface-calls.patch` | 隔离 `KebabFramebuffer.cpp` 内最后的内置 surface 调用：移除 `KebabSurface` 字段/创建/释放，`KebabAppleCLCD::present` 置空，旧 userclient default/copy surface selector 返回 unsupported | `KebabFramebuffer.cpp` 仍编译（含 DSI/背光/GPU 等辅助函数）；内置 `KebabAppleCLCD` 不可启动/不呈现 |
| `0631-kebab-orig-display-stop-compiling-builtin-surface.patch` | 从 `iokit/conf/files.arm64` 去掉 `KebabSurface.cpp`；内核不再包含内置 surface 对象/用户客户端 | `KebabSurface.cpp` 源码与历史测试保留在仓库；`KebabSurfaceRoot` NEGRONI 项不影响 KEBAB |
| `0632-kebab-orig-iosurface-selftest-open-close-only.patch` | 修复 0627 自测：原版 `IOSurfaceRootUserClient` 是 `IOUserClient2022`，legacy `externalMethod(13)` 会 panic；改为只做名字匹配、打开与关闭 | 后续“selftest panic”已定位为 APFS tool=12 白名单不允许 `kebab_driver_test=1`（非 selftest 崩溃）；tool=1 下 surface/display/CPX/UFS 子项 PASS；正常启动保持默认关闭 |
| `0633-kebab-orig-display-capture-gop-source2.patch` | 新增 GOP source 2 抓帧：经 `KebabGopDisplay.cpp` 保存的 NLD `bootMapping` 读取 scanout 内存，返回稳定 BGRA + nonblack/bbox；参考 J716f `screen.snapshot` 与 NLD `snapshotLocked` | source 3 原版 IOSurface 整数 ID 抓帧仍未实现（返回 95） |
| `0634-kebab-orig-display-use-nld-vblank-snapshot.patch` | 原版显示栈激活时 `kebab_fb_vblank_snapshot()` 读取 NLD 硬件 IRQ vblank 快照；bridge 启动 INTID115 采样线程（8ms，KebabVblankStep）供 DCS/DCLK 资格门槛使用 | 保持“真实硬件 IRQ、无软件 fallback”检查 |
| `0635-kebab-orig-display-backlight-applearmbacklight-identity.patch` | 参考 sheng `AppleARMBacklight.cpp`：非 PAC arm64 复制 vtable 使 `getMetaClass` 回答 `AppleARMBacklight`，设置 `backlight-control`/`NativeSandboxGrantProcess`；`setProperties` 接受 CoreBrightness brightness/FadePeriod；bridge 自动运行 DCS 并在用户态前发布 | 需人工唤醒/屏亮与亮度滑块确认；`BACKLIGHT LOADER/DISPLAY ready` 观察器仍读原 IOMFB globals |

## macOS 上调用

正常内核构建会按 `patches/xnu/series` 自动打上这些补丁。若已有一棵打完
`orig-display-migration` 当前 series 的 XNU 工作树，也可以单独调用：

```sh
scripts/apply-orig-iosurface-patches.sh /path/to/xnu-work
```

主机回放检查（需要本机已有 pristine `xnu-8796.141.3` / `1b191cb`）：

```sh
python3 scripts/tests/orig-iosurface/run-replay-checks.py --xnu /path/to/xnu-8796
```

构建仍走现有 P33 / `unixnu build kernel` 流程。只刷已确认设备的 `boot_b`。不要写
userdata，不要重放 PAS13/`PIPAGPU`。

## 实机核对清单与结果

仅 `boot_b`。保留硬件 Root/nonce、既有 class bank/systembag、加密 Data、原版
MACF/ACL/Sandbox、原 watchdog。`supportedFrameInfo` 保持 20H392 三参数。

### A. `origdisp12ios`（0625–0627 首次实机验证）+ `origdisp14clean`（0625–0631 收口）

当前稳定候选：`maintenance/t12-a650-origdisp14clean/boot-t12-a650-origdisp14clean.img`
- boot img sha256 `3ec6bcd7a5f358f2ab056cde52a9b272434080c4ac48cd8d91ef8bb86d432fd6`
- adapted kernel `79db8533…`（policy offset 31279675），raw kernel `132665bf…`
- 构建日志 `build-origdisp-iosurface3b.log`，运行日志 `maintenance/t12-a650-origdisp14clean/live.log`

前序验证候选：`origdisp12ios`（0625–0627，raw `e3f69af9…`）、`origdisp13bl`
（+0628/0629，raw `b601b362…`）。`origdisp14clean` 实机结果：

1. **单一原版 surface 根**：启动日志无 `KEBAB SURF: KebabSurfaceRoot registered`；
   0625 已去掉 KEBAB personality。`IOMobileFramebufferLegacy` 注册成功；
   `IOMFB_FDR_Loader`/`backboardd`/`aggregated` 均打开原版用户客户端（clients=7）。
2. **原版 IOSurface create/lookup/map 实际路径**：CA/backboardd 创建并使用真实原版
   IOSurface；`NativeLegacyDisplay` 的绑定 getter 读到
   `1080x2400, stride=4352, fmt=0x42475241, planes=0, alloc=10444800`（对象指针
   `0xfffffe130177c4b0`/`0xfffffe130177c940`），经 `metaCast("IOSurface")` 与 descriptor
   拷贝到 GOP。独立"小表面 create/lookup/map"脚本尚未单独编写；当前证据来自真实
   compositor 帧路径。
3. **swap/retire 与稳定性**：t=240s 时 swaps=21、retire=21，无 swap reject、无 surface
   reject；`SpringBoard pid=26`、`backboardd pid=56`、`aggregated pid=74` 存活；
   `KEBAB SHELL: original20H392 result=0 state=2 checkin-completed=1`；watchdog
   `clients=1 polls=210 beats=22 enabled=1`；>240s 无 panic。
4. **capture source 2/3**：在 `origdisp14clean`/`origdisp17m2final` 上 source 2/3 均返回
   `kind=KC_ERROR(5), error=95`；`0633` 后 `origdisp19gopcap3` 的 source 2 可读原版
   `bootMapping`（1080x2400/stride 4320/BGRA，stable=1），实测到全屏 UI
   `2591997` 非黑像素 bbox 0,0–1079,2399，随后 blank 帧（crc `0x61d6ba15`）；source 3 仍 95。
5. **后段帧与启动 logo 分开**：前 14 个非黑帧为启动 logo（≈28k 像素，bbox
   447,1028–633,1260）；frame #14–#16 为全屏内容（2,558,046 / 2,591,997 /
   2,591,997 非黑像素，bbox 0,0–1079,2399）；中间有 5 个 blank 帧。未做人工视觉确认。
6. **背光绑定位点**：`KEBAB GOPDISP: native backlight bind ok (publication waits for DCS
   qualification)`；原版 display 服务下已挂 `KebabBacklightControl` 子节点（未发布，
   等待真实 DCS qualification）。
7. **内置 surface/scaler 停编译**：内核无 `KebabSurface`/`KebabSoftwareScaler` 对象/符号；
   仅 `KebabFramebuffer.cpp` 保留为硬件辅助库，内置呈现路径隔离。

后续清理与 M2 收口：临时 `0699` patch 已移除；状态/帧/表面诊断由 `kebab-gop-dbg`
门控、M3 类/AGX 探针由 `kebab-m3-probe` 门控（默认均关）；干净候选
`origdisp17m2final` 已验证显示、客户端、watchdog、SpringBoard `state=2
checkin-completed=1` 与 capture 2/3 返回 95；`origdisp19gopcap3`（含 0633）用 GOP
source 2 抓帧证实全屏 UI 进入扫描内存（2,591,997 非黑像素），随后 CA blank 帧使最终空闲态
为空屏；`origdisp20vblank5`（含 0634 + 硬件 IRQ sampler）使 `DSIPROBE` 通过并发布
`KebabBacklightControl`；`origdisp22bkl2`（含 0635 + 自动 DCS）使 AppleARMBacklight
身份 impersonate=1/conforms=1，CoreBrightness 发出真实请求
`service input=0 unit=nits-Q16.16 target=0 error=0` 并成功应用到 DCS51。详见
[`M2-CLEAN-QUALIFICATION.md`](M2-CLEAN-QUALIFICATION.md)。
可选 selftest 的“后续 panic”已定位为 APFS 工具策略冲突，正常启动保持默认关闭、不作 M2
门槛。logical 1125×2436 与最终屏幕可见性/CA display 重选/背光消费端匹配仍未完成；A650
GPU/Metal 尚未接入/发布；尚未完成 M4。

## 后续阶段

1. **A650 对原版 IOSurface 的 GPU BO 导入**（下一步主线）：在只有原版 IOSurface 的
   内核上接入 A650 GPU 内存/BO 导入与显示 fence；20H392 类 ABI 与未发布 staged
   AGXAccelerator 探针见 [`ACCELERATOR-ABI-20H392.md`](ACCELERATOR-ABI-20H392.md)；
   当前启动不发布 accelerator。
2. **原版 IOSurface 像素抓帧**（可选/调试支撑）：source 2 已改接原版 NLD `bootMapping`
   （GOP）；source 3 原版 IOSurface 整数 ID 仍保持 95 拒绝。
3. **scaler**：原版 `AppleM2ScalerCSCDriver` 已预链接；继续确认原版 provider 或明确
   `MaxNumLayers=1`；不得重新 start 内置 `KebabSoftwareScaler`。
4. **logical 1125×2436 / 背光发布**：当前显示报物理 1080×2400；`0634` + NLD 硬件 IRQ
   sampler 后 `DSIPROBE` 已通过并发布 `KebabBacklightControl`（真实 DCS 读回/恢复，硬件
   mode=1，无软件 fallback）；仍需确认最终空屏/CA display-index 0 software-path/背光
   消费端匹配，以及设计每次启动后的受控资格流程（当前需手动 `DSIPROBE`）。
5. **selftest 后续**：已定位先前“后续 panic”为 APFS tool=12 策略白名单不允许
   `kebab_driver_test=1`；`0632` 修复 legacy externalMethod 问题；tool=1 维护 profile 下
   surface/display/CPX/UFS 子项 PASS；正常启动保持 `kebab_driver_test` 关闭。
6. **收尾资格**：复核三卷 userdata、Preboot/加密 Data、MACF/ACL/Sandbox/owner/watchdog、
   SpringBoard 可恢复性；人工 UI 目视；更新 `PLAN-METAL-16K`、`README`、手交文档并提交
   （`docs/M2-CLEAN-QUALIFICATION.md` 已记录 M2 干净候选）。

不引入 MiniIOSurface，不放宽 Sandbox，不把 kext load 返回 0 或服务注册写成迁移完成。
