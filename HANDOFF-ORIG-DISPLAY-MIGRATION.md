# HANDOFF — P33 16K 原版显示栈迁移（2026-12-30 13:59 暂停交接）


- M4 阶段 1 默认关闭移植完成（0641/0642/0643 + DT `hios-gpu-metal`）；默认关闭候选
  `t12-a650-m4-defaultoff` 已刷并启动验证（`OVERLAY?` 无 manifest、`TRUST?` 2 个 base 模块、
  UI state=2）；M4 激活仍待用户授权。


> **2026-12-31 Codex 交接**：优先 GPU/M4；显示亮+触摸正常（用户确认于 `origdisp27hold`，
> 当前设备 `origdisp30dvals`）；亮度滑块按用户要求暂缓。完整现场、授权边界与 GPU 下一步见
> [`docs/CODEX-GPU-HANDOFF-20261231.md`](docs/CODEX-GPU-HANDOFF-20261231.md)。


## 2026-12-30 22:10 更新 — AppleARMBacklight 身份、自动 DCS、CoreBrightness 请求

- `0635` 参考 sheng `AppleARMBacklight.cpp`：非 PAC arm64 vtable impersonation 使
  `KebabBacklightControl` conforms AppleARMBacklight；`setProperties` 接受 CoreBrightness
  请求；bridge 显示 start 后自动 DCS 资格并在用户态前发布。
- 候选 `origdisp22bkl2`（raw `3d23f107…`, adapted `2b01c748…`, boot `fec004a5…`, 606B）：
  `display irq start rc=0 (after display start)`、`auto DCS`、`DSIPROBE error=0 count=9
  brightness=399/349/399`、`AppleARMBacklight impersonate=1 conforms=1`；
  **CoreBrightness 发出 `service input=0 unit=nits-Q16.16 target=0 error=0` 并成功应用
  DCS51**。当前空闲请求 0 nits、GOP 最终 blank；人工唤醒/屏亮/亮度滑块待确认；
  BACKLIGHT LOADER/DISPLAY observer 仍读原 IOMFB globals 为 0。

- `DCLKTEST` 于 `origdisp22bkl2` 通过：`error=0 restored=1`，divider 300→200→300、
  帧计数 25600→25609、IRQ 23091→23102、software-delta=0、6 次写、无 PLL/电压写；
  测试后 UI state=2、无 panic。M4 仍等待授权。

- 设备运行 `origdisp22bkl2`

- 显示亮 + 触摸正常已由用户确认（`origdisp27hold`，0632–0637）；亮度滑块走未处理的
  `DisplayBrightness` 字典，用户指示暂缓、优先 GPU。设备当前 `origdisp30dvals`。

；未发布 accelerator/插件、未改 M4 trust/Preboot/Data；禁止
  PAS13/PIPAGPU。


## 2026-12-30 21:50 更新 — DCS fresh-boot 复验、CA 因果核对与 M4 授权清单

- fresh boot `origdisp20vblank5`：DSIPROBE 前 `CA ARRAY index=0`/display-index=0
  software-path=1 已存在；DSIPROBE 仍 `error=0 count=9 brightness=399/349/399
  software-delta=0` 并发布 BrightnessControl，CA index 不变。CA 选择非发布引起；20s 无
  userland 亮度请求，原 BACKLIGHT DISPLAY ready 仍 0，最终空闲 GOP blank。
- 新增 `docs/M4-PLUGIN-DELIVERY-PLAN.md`：M4 插件交付/trust/加速器发布方案（参考
  gts7xlwifi/sheng GPU addon、owner trust、trust-append-module）与需要用户授权的清单
  （addon/Data 写入、trust 追加、受控 M4 启动、回退/保留）。当前未安装插件、未改
  trust/rootfs/Data、未发布 accelerator。

- 找到同机旧 `kebab-ios16` Preboot GPU overlay 参考（0068/0071/0072 + overlay/trust 工具），
  其 boot 镜像/boot_b 布局与 P33 相同；已离线生成预构建 iOS16 插件的 generation 1 overlay
  记录（blob `469a0e4b…`，3,555,496 B，boot_b offset 0x4800000，未 staging/刷写）。M4 授权
  清单已更新为 Preboot overlay 方案（不写 Data/SystemOS），详见 `docs/M4-PLUGIN-DELIVERY-PLAN.md`。

- 设备运行 origdisp20vblank5；三卷/加密 Data/Preboot 未改；禁止 PAS13/PIPAGPU。下一步
  等待用户确认 M4 方案授权，或继续显示收尾（人工唤醒/可见性、logical、source 3）。

- 另已离线准备 3 模块 owner trust bundle（原 Apple 2 模块逐字节不变 + 插件 CDHash
  `0abd6e00…`，sha256 `e5fe8b99…`，位于 `maintenance/t12-a650-m4prep/`，**未刷写**）；
  `adrenoprobed`/addon payload 尚未构建，`mk-arg-boot.py` 尚未接入。M4 仍需授权。



## 2026-12-30 21:40 更新 — DCS 资格通过并发布 BrightnessControl

- 0634 + bridge NLD 硬件 IRQ sampler（INTID115，8ms，`KebabVblankStep`）：候选
  `origdisp20vblank5`（raw `524135ed…`, adapted `4beed218…`, boot `b2b93890…`）实测
  `display irq start rc=0`；`DSIPROBE` 返回 `error=0 count=9 power=9c
  brightness=399/349/399 id=a5/5/1 software-delta=0`（真实硬件 IRQ mode=1、无软件
  fallback、真实 DCS 读回/恢复），并 `native backlight-control published`。此前
  gopcap3 DSIPROBE error=95 的原因已解决。
- 发布后：UI state=2（偶发瞬时 1）、SpringBoard/backboardd/aggregated 存活、无 panic；
  `BBOARD?` 出现 CA display-index=0 software-path=1 current=1（原 current=3），原
  `BACKLIGHT DISPLAY ready` 仍 0，最终空闲 GOP blank。后续需人工唤醒/背光消费端/CA
  display 重选确认，以及每次启动后 DCS 资格流程（当前手动 `DSIPROBE`，未自创自动策略）。
- 设备运行 `origdisp20vblank5`；未发布 accelerator/插件；禁止 PAS13/PIPAGPU。M4 仍需
  插件 addon/trust 交付与授权。


## 2026-12-30 21:20 更新 — GOP 抓帧、空屏与背光资格发现

- 新增 `0633` + `KebabGopDisplay.cpp`：capture source 2 读取 NLD `bootMapping`；候选
  `origdisp19gopcap3`（raw `cf8964f6…`, adapted `2d319904…`, boot `89661d1f…`）实机
  抓到全屏 UI `nonblack=2591997 bbox=0,0-1079,2399 crc=0xb6fe5b44`；随后约 3.4s 被 CA
  blank 帧清为 `0xff000000`，最终空闲 GOP 为空；UI state=2，无 panic。source 3 仍 95。
- `DSIPROBE` 在当前原版显示栈返回 `error=95 count=0`（无硬件写入）：`kebab_native_dsi_probe`
  依赖 built-in `KebabFramebuffer` 的 `kebab_fb_vblank_snapshot()`（`before[0]==1`），
  NLD 未启动 built-in，故 DCS qualification/BrightnessControl 发布仍阻塞；需把 DCS 资格
  接到 NLD 软件 vsync 统计（参考 NLD `native_legacy_vsync_observed(1)`/KebabVblankClock）。
- 设备运行 `origdisp19gopcap3`，SpringBoard state=2；未发布 accelerator/插件；禁止
  PAS13/PIPAGPU。M4 仍需插件 addon/trust 交付与授权。


## 2026-12-30 20:55 更新 — selftest 根因与 Metal 插件兼容审计

- “selftest 后续 panic”根因：`origdisp17m2st` 用临时 0699 得到 paniclog
  `KEBAB APFS TOOL: early profile rejected 1 @kern_exec.c:7219`；`kdf_policy()` 对
  `kebab_apfs_tool=12` 要求 `kebab_driver_test=0`/`kebab_qsee_time=1` 等，设
  `kebab_driver_test=1` 即被拒；不是 selftest/IOUserClient 崩溃。临时 0699 已再次移除，
  未放宽策略。0632 保留；`tool=1` 维护 profile 下 surface/display/CPX/UFS 自测 PASS，
  但该维护 boot 不是正常桌面路径；selftest 保持默认关闭、不作 M2 门槛。
- Metal 插件兼容审计：`docs/METAL-PLUGIN-COMPAT-20H392.md`。预构建 iOS16 插件
  (`NativeAdrenoMetal.bundle`, adhoc cdhash `0abd6e00…`) 与 P33 驱动 ABI v2/open type
  0x4147/tunnel/mailbox/方法 1–18/BO_IMPORT/Submit 回退对齐；主要阻塞是插件
  addon/rootfs/trust 交付与 M4 授权，非驱动方法表。
- 设备已恢复运行干净镜像 `origdisp17m2final`；未发布 accelerator、未安装插件、未改
  rootfs/Data/trust；禁止 PAS13/PIPAGPU。下一步需用户对 M4/插件 addon+trust 方案授权，
  再推进 IOGPU 704 provider 与 A650 BO 导入。


## 2026-12-30 20:45 更新 — M2 干净候选与 selftest/Metal 状态

- 已清理：`0699` 临时 paniclog patch 删除；`KebabSurface`/`KebabSoftwareScaler` 停编译；
  诊断日志默认关闭（`kebab-gop-dbg`）；M3 ABI/AGX 探针由 `kebab-m3-probe` 门控；新增
  `0632` 修复 selftest `IOUserClient2022` legacy externalMethod panic。
- 当前设备 `boot_b`：`maintenance/t12-a650-origdisp17m2final/boot-t12-a650-origdisp17m2final.img`
  （boot sha256 `00966dc3…`，raw kernel `0efec8f2…`，adapted `06c58f35…`，606B args）。
  实机：swap/retire 1–3、FDR/backboardd/aggregated/CollectionsPoster 客户端、SpringBoard
  `state=2 checkin-completed=1`、watchdog `polls=150 beats=16`、无 panic、capture 2/3 返回 95。
  M2 显示依赖判定/证据见 `kebab-ios16-gpu/docs/M2-CLEAN-QUALIFICATION.md`。
- selftest：0632 后 `IOCoreSurfaceRoot name/open/close PASS`、`IOMobileFramebuffer published
  NativeLegacyDisplay`、SPMI/GENI/keys PASS；storage 早期因媒体未 online FAIL；完整
  selftest 后续仍 panic（子项未定位、无 paniclog），保持默认关闭，不作 M2 门槛。
- Metal：20H392 ABI/未发布 AGX 探针见 `docs/ACCELERATOR-ABI-20H392.md`；参考树有 iOS16
  `NativeAdrenoMetal.bundle`（minos 16.0/A650v2）但缺 P33 addon/trust 安装链与 ABI v2
  兼容；M4 前不发布。下一步：selftest 根因、ABI v2/插件路线、IOGPU 704 provider、A650 BO
  导入原版 IOSurface、人工目视/logical/背光。


## 2026-12-30 20:15 进展（20H392 IOAcceleratorES ABI 与 staged AGXAccelerator）

- 在原版显示栈（`origdisp14clean`）上增加类 ABI 探针（`origdisp15abi2`）：实测 20H392
  `IOAcceleratorES` 136 字节/168 vtable、仅 `[0,1,7]` 覆写；`IOGPU` **704 字节**（非旧参考
  736）；`IOGPUDeviceUserClient` 304；IOAccelerator 不存在；AppleM2ScalerCSCDriver 1792
  但实例 0。
- 推导并固化 `scripts/data/ioaccelerator-base-abi-20H392.json`：metaclass
  `0xfffffe000adee448`，vtable `0xfffffe000a201e78`，constructor aliases
  `0x9d7d228/0x9d7d248`，non-deleting destructor thunk `0x9d7d26c`，getter `0x9d7d2b4`；
  均经 IOGPUFamily GOT 核到原版 IOService C2/D2；IOGPUFamily text sha 与 20H392
  参考一致。
- `scripts/build-gpu-pipa-16k.py` 现编译并 staged `drivers/Adreno650/NativeAdrenoAccelerator.cpp`
  （绑定 20H392 ABI、移除 `__mod_init_func`、全局化 static init）；`package/KebabGopDisplay.cpp`
  在显示启动后先打印类 ABI，再仅在 metaclass 地址匹配时构造一个 **未发布** AGXAccelerator
  对象并释放。
- 实机 `origdisp16agx`：postModLoad=0、instance_size=136、obj=0xfffffe1302134a40、
  vptr=0xfffffe00064a1f00、init=1、parentMatch=1、superMatch=1、instances=1；unpublished；
  无 panic，显示/UI 回归 21 swaps/retire、全屏 UI 帧正常。仍未 attach/register、未加载
  Metal 插件、未做 GPU 提交/BO 导入。
- 详见 `kebab-ios16-gpu/docs/ACCELERATOR-ABI-20H392.md` 与
  `maintenance/t12-a650-origdisp16agx/live.log`。下一步：IOGPU 704 ABI 与插件路线，然后
  在 M4 授权下做受控 attach/register。


## 2026-12-30 18:35 更新 — IOSurface 计划已推进并提交

- PR #1（`cursor/plan-iosurface-migration-f2da`，0625–0627）已合并：`b6568ca`；本分支提交
  `362289a`（已推送 `yecw/kebab-ios16-gpu` 的 `orig-display-migration`）。
- 已落地并原生构建/实机验证：
  - `0625` 停发内置 `KebabSurfaceRoot`；`0626` capture source 2/3 返回 95；
  - `0628` native backlight child 改绑原版 display 服务（仍待 DCS qualification 发布）；
  - `0629`/`0631` 停编译内置 `KebabSoftwareScaler.cpp`、`KebabSurface.cpp`；
  - `0630` 隔离旧 `KebabAppleCLCD` 的内置 surface 调用（`KebabFramebuffer.cpp` 仅保留硬件辅助）。
- 当前设备 `boot_b`：`maintenance/t12-a650-origdisp14clean/boot-t12-a650-origdisp14clean.img`
  （sha256 `3ec6bcd7…`，raw kernel `132665bf…`，adapted `79db8533…`）。
  证据：`maintenance/t12-a650-origdisp14clean/live.log`、`runtime-ui-proc.log`、`capture-test.log`。
  - 无 panic，>240s；watchdog `clients=1 polls=210 beats=22 enabled=1`；
  - 无 `KebabSurfaceRoot`；真实原版 IOSurface `1080x2400, stride=4352, fmt=0x42475241,
    planes=0, alloc=10444800`，对象 `0xfffffe130177c4b0/…c940`；
  - swaps=21/retire=21，无 reject；frame #14–#16 全屏 UI（2.56M/2.59M 非黑像素，
    bbox 0,0–1079,2399），前 14 帧为启动 logo（≈28k 像素），5 帧 blank；
  - capture `@F1` source 2/3 均返回 `kind=5 error=95`；SpringBoard `state=2
    checkin-completed=1`，backboardd/aggregated/SpringBoard 存活。
- 当前候选仍带临时状态/帧/表面探针与 `0699` paniclog 补丁；`0627` 自测未触发；未做人工视觉确认。
- 下一步主线：A650 对原版 IOSurface 的 GPU BO 导入与 IOGPUFamily/IOAcceleratorES/Metal；
  随后原版 IOSurface 抓帧、logical 1125×2436/BrightnessControl 发布、清理与三卷/MACF/ACL/
  watchdog 资格重跑；更新 `PLAN-METAL-16K`/`STATUS` 并按里程碑提交。


用户要求：13:59 前提交代码到 GitHub，然后暂停并交接给下一个 AI。当前工作暂停，目标保持 active 但不再继续自动推进。

## 1. 一句话状态

**P0 崩溃已修复，原版显示栈已真正工作**：20H392 原版 `IOSurface + IOMobileGraphicsFamily + IOGPUFamily` 已预链接；`NativeLegacyDisplay` 绑定原版 `IOMobileFramebufferLegacy` 启动并注册；`backboardd`、`aggregated`、`SpringBoard` 存活；原版用户客户端完成 **25 swaps / 25 retirements**，`NativeLegacyDisplay` CPU 拷贝到 GOP 正常，前 4 帧内容扫描确认非黑（启动 logo/进度：28303 非黑像素，bbox 447,1028–633,1260）；5 帧 blank；无 panic、无 swap reject，watchdog 正常超过 240s。设备当前运行 `origdisp10dbg` 镜像，未回滚。

## 2. 仓库 / 提交

- **GPU 代码**：https://github.com/yecw/Adreno650 （public，`main`，commit `864a6f0`，107 files = P33 `drivers/Adreno650` 全部内容；原目录保留）。
- **P33 设备仓库**：https://github.com/yecw/kebab-ios16-gpu （public，默认分支 `orig-display-migration`）
  - 本地：`/Users/luminzhi/UniXNU/kebabwork/align16-20261227/p33-three-volumes-20261229/kebab-ios16-gpu`
  - `orig-display-migration` HEAD：`82547dd` — `orig-display: fix 20H392 selector 74 supportedFrameInfo 3-arg ABI; verified swaps/retire and SpringBoard alive`
  - 之前关键提交：`1219962`（重命名内置 IOSurfaceAccelerator 类、停内置 scaler、bridge 加载原版 kext）、`16925de`（临时 paniclog dump 诊断补丁，仍需要时保留）、`d9f0210`（mask GOP bit0）、`a28aa79`（Libm 第 7 个 math literal pool）、`93a5e8a`（step2：预链接 IOMobileGraphicsFamily + GOP archive）、`31434f9`/`aecfe87`（step1：原版 IOSurface/IOGPUFamily 与内置 surface 改名）。
  - `main` 同步推到 `94037fe`（迁移前基线）。
- 其他工作区文件（`HANDOFF-16K-P33.md`、`PLAN-METAL-16K.md`、`notes/orig-display-migration.md`、`maintenance/` 镜像与日志）不在 git 仓库内，仅在本地；交接以此文件为准。
- 下一 AI 继续前先读：`HANDOFF-16K-P33.md`、`PLAN-METAL-16K.md`、`notes/orig-display-migration.md`、本文件。

## 3. P0 根因与修复（关键，已实机验证）

- 早期崩溃：`backboardd` 调 selector `0x4a` 后 client vptr 变成 `0xfffffe0000000000`，在 p33 `IOUserClient::callExternalMethod` 的 KEBAB `getMetaClass()` 诊断处 data abort。
- 根因：20H392 原版 `IOMobileGraphicsFamily` 的 selector `0x4a` 路径（`0x5bff2a0` externalMethod → dispatch 表 → `0x5bfec14` → display vtable `+0x6a0` = slot 212）**只传 3 个参数**：
  - `w1 = index`，`x2 = count*`，`x3 = key*`（structOut 64B），**没有 mask 参数，也没有初始化 x4**；
  - x4 残留为调用链中的 client/target 指针；
  - 原 ABI header 按其它 OS/参考写成 4 参数 `supportedFrameInfo(index, count, key, mask)`，`*mask=0` 正好把 client 对象前 4 字节（vptr 低 32 位）清零。
- 修复：
  - `drivers/GopFramebuffer/NativeLegacyDisplay.cpp`：`supportedFrameInfo` 改为 3 参数，去掉 mask 读写；
  - `scripts/build-gop-legacy-display-16k.py`：slot 212 header 声明同步改为 3 参数；
  - 参考：`refs/UniXNU-sheng/scripts/legacy-display-24A446.json` 其它 OS 为 4 参数；20H392 以 donor `0x5bfec14` 实际调用约定为准（已注释在代码/脚本中）。
- 验证：`origdisp8dbg` 起无 panic；`origdisp9dbg` 运行 5+ 分钟（swaps 23/retire 23，watchdog beats/polls 正常，`c2[0]=1` 表示 supportedFrameInfo 已调用）；`origdisp10dbg` 运行 3+ 分钟，25 swaps / 25 retires、`SpringBoard pid=26`、`backboardd pid=56`、`aggregated pid=74` 均存活。

## 4. 当前设备与镜像

- 设备：kebab / SM8250 / 16K XNU 8796.141.3 / 20H392，slot b，只动 `boot_b`；serial `/dev/cu.usbmodem00011`。
- **当前 boot_b**：`maintenance/t12-a650-origdisp10dbg/boot-t12-a650-origdisp10dbg.img`
  - sha256 `2b0809bf09d4fe407f1faab5cfbb14c119298303567fcdf130a1db21ab72e9c0`
  - adapted kernel `16b6bd1fd598cea6eca48dbd1c7846f3256043e612c7e553c6da52a7c165b3eb`（policy offset 31386171）
  - raw kernel `57b274d0debf83a243a08a25099d9692fe6be4238b09377656d3aee907667b0d`
  - 日志：`maintenance/t12-a650-origdisp10dbg/live.log`（约 13:52 停止抓取）
- 当前设备仍在运行该镜像（无 panic，未刷回）。若掉入 panic loop，串口发 `FASTBOOT\n`；正常运行时支持 `UI?`/`PROC?`/`FWLOG? all`/`FASTBOOT`。
- 其它镜像：
  - `maintenance/t12-a650-origdisp9dbg/`：长跑 5 分钟验证（23 swaps/retire，watchdog 正常）。
  - `maintenance/t12-a650-origdisp8dbg/`：首次无 panic + 3 次 swap。
  - `maintenance/t12-a650-origdisp7dbg/`：修复前 paniclog 现场（selector 0x4a 崩溃）。
  - `maintenance/t12-a650-pipa-pgpu15g/`：安全基线；`maintenance/t12-a650-pipa-pgpu16i/`：单次 PAS13 后离线镜像。
  - **禁止再次触发 `PIPAGPU`/PAS13**（单次授权已用完）。
- 参数仍是 606B 旧串（`pg=15`，未加 `fb-gpu`/debug/-v）；legacy 显示 flags 由 `KebabGopDisplay.cpp` 的 `kebab_parse_boot_argn` 默认值提供。

## 5. 当前已工作链路

> 注：§5–§7 为 2026-12-30 20:00 前基线记录；当前状态以顶部时间更新与 `docs/M2-CLEAN-QUALIFICATION.md` 为准。


- 预链接组件 32 个：含原版 `com.apple.iokit.IOSurface`、`IOGPUFamily`、`IOMobileGraphicsFamily` 及依赖；原版 `IOCoreSurfaceRoot` 服务生效。
- `KebabGopDisplay.cpp`（`package/`）：
  - 调 `OSKextLoadKextWithIdentifier` 启动 IOSurface/IOMobileGraphicsFamily/IOGPUFamily（返回均 0）；
  - 创建 GOP nub（base 0x9c000000, 1080x2400, stride 4320）并挂到 `/arm-io/kebab-display`；
  - 分配/启动 `NativeLegacyDisplay`；`preModLoad/postModLoad` 注册 metaclass；
  - 使用 `kebab_parse_boot_argn` 提供 legacy flags（register/pm/phase/validate/transfer/cpu-present/gop/vsync=60…）。
- 去掉了内置 framebuffer 启动（`KebabFramebuffer` 类已改名 `KebabMobileFramebuffer/KebabAppleCLCD/KebabMobileFramebufferUserClient`），自定义 scaler 类已改名 `KebabM2ScalerService/KebabScalerClient` 且不启动。
- `NativeLegacyDisplay` 使用原版 `IOMobileFramebufferLegacy` 生命周期与 vtable，`startHardware` 绑 GOP，CPU 拷贝呈现；原版 `IOMobileFramebufferUserClient` 接受 FDR/backboardd/aggregated 等客户端。
- 注意：原版类继承链实际为 `IOMobileFramebufferLegacy : IOMobileFramebufferService : IOMobileFramebuffer : IOService`；ABI header 仍按 `: IOService` 生成，但父 gMetaClass 绑定到原版 Legacy（metaCast 到 IOMobileFramebuffer 正常工作）。修改 ABI 时务必核对原版调用约定，不能只照其它 OS 参考。

## 6. 仍存在的临时诊断（下一 AI 清理/注意）

1. `patches/xnu-8796-kebab/0699-temp-paniclog-usb.patch` 仍在 `patches/xnu/series`（commit `16925de`）：panic 时自动 dump paniclog 到 USB；便于继续抓崩溃，收尾前删除。
2. `package/KebabGopDisplay.cpp` 有较长的状态线程（10–240s 每 10s 输出 swaps/retire/content/blank/c2 等）、client vptr 诊断、frame/retire 日志；部分为临时探针。
3. `drivers/GopFramebuffer/NativeLegacyDisplay.cpp` 末尾的 `frameProbes < 4` 像素扫描是临时 P1 遥测；下一轮建议改成扫描后段帧（如 normal frame 5/8/12/16/20/24/28）以确认 SpringBoard 全屏 UI 内容。
4. 当前 `origdisp10dbg` 日志证明前 4 个非黑帧是 boot logo/进度条；后 16 个正常帧尚未扫描内容（5 个 blank 之外）；SpringBoard/backboardd/aggregated 已存活，桌面可能已显示，需后续帧扫描/人工确认。

## 7. 后续任务（按优先级，来自 PLAN-METAL-16K M2）

1. **P1 显示收尾**
   - 扩展帧内容扫描到后段帧，确认 SpringBoard UI 全屏内容；如需，人工确认屏幕。
   - 处理 logical 1125x2436 与物理 1080x2400 的差异（当前 display 报 1080x2400；参考 Perseus 用 logical+DPU scaling，当前 CPU-only GOP 无缩放；p33 ADT 有 `display-scale=3`，需要评估是否用 CPU 缩放/接受物理尺寸）。
   - 恢复/保留 native backlight 控制：`KebabFramebuffer` 未启动导致 `kebab_native_backlight_start()`/`kebab_native_backlight_bind()` 未调用，`KebabBacklightControl`/BrightnessControl 未发布；面板目前应保持 firmware 默认亮度；参考 `package/KebabNativeDsiProbe.h`、`KebabNativeBacklightService.h`、patch 0435/0436，独立启动并绑定到 NativeLegacyDisplay。
   - 评估/清理仍注册的内置 `KebabSurfaceRoot`（目前只注册未用；`KEBAB SURF: KebabSurfaceRoot registered`），确保 M2“整套替换”干净；内置 `KebabSoftwareScaler` 未启动。
2. **P1 A650 GPU/Metal 接入原版 IOGPUFamily（当前最大未完成项）**
   - 原版 `IOGPUFamily` 已预链接，但尚无 `IOAcceleratorES`/`AGXAccelerator` 或 A650 服务挂到原版 display；`pg=15` 启动路径不发布 accelerator。
   - 参考：Perseus `package/PerseusGopDisplay.cpp:805+` 在 NativeLegacyDisplay 启动后分配 `native_adreno_accelerator_allocate()` / offline accelerator、设置 `MetalPluginName` 等属性、`attach(display)`、`registerService`；kebab 侧有 `drivers/Adreno650/NativeAdrenoAccelerator.cpp`（`AGXAccelerator : IOAcceleratorES`）、`package/gpu-pipa/GpuProbe.cpp`、`gpu-port-support.cpp`、`build-gpu-pipa-16k.py`、Adreno650 仓库。
   - 目标：把 A650 GPU + Metal 接到原版 `IOMobileFramebuffer`/`IOGPUFamily`/`IOAcceleratorES`；`PLAN-METAL-16K` M2 不允许改校验/造记录/桩接。
3. **P2 收尾/合规**
   - 删除临时 paniclog 补丁、frame/status/vptr 探针；保留真实 MACF/ACL/Sandbox/owner/watchdog。
   - 复核三卷 userdata、Preboot/加密 Data、`SpringBoard` 可恢复性、MACF/ACL/watchdog 长跑（>230s）。
   - 更新 `notes/orig-display-migration.md`、`PLAN-METAL-16K.md`、`HANDOFF-16K-P33.md`；用户要求“先做完再提交”，所以收尾前不要提交半成品；所有代码最终同步 GitHub `yecw/kebab-ios16-gpu`（默认分支 `orig-display-migration`）与 `yecw/Adreno650`。

## 8. 构建 / 刷机 / 日志命令（本地）

```sh
P33=/Users/luminzhi/UniXNU/kebabwork/align16-20261227/p33-three-volumes-20261229
cd /Users/luminzhi/UniXNU/UniXNU-main
export LC_ALL=C PATH="/opt/homebrew/bin:/opt/homebrew/opt/llvm/bin:$PATH" UNIXNU_NO_PRAM=1 JOBS=10
unset UNIXNU_XNU_COMMIT XNU_NATIVE_PAN
export UNIXNU_UNIQUE_CHIP_ID="$(cat /Users/luminzhi/UniXNU/secrets/UNIXNU_UNIQUE_CHIP_ID)"
python3 -B unixnu build kernel -D "$P33/kebab-ios16-gpu" --out "$P33/out-gpu" --kernelcache /Users/luminzhi/UniXNU/kebabwork/ipsw16/kernelcache20H392.macho
# adapt: maintenance/t12-a650-origdisp10dbg 内脚本调用 adapt-watchdog-sandbox-policy.py
# pack: mk-arg-boot.py --name ... --kernel <adapted> --adt maintenance/a650-gmu-test/kernel.macho.adt --args "<606B args> pg=15"
```

- 构建日志：`$P33/build-origdisp-step2*.log`；live 日志：`maintenance/t12-a650-origdisp*/live.log`。
- 刷写纪律：只刷 `boot_b`；小镜像可 `fastboot reboot`；不要刷 userdata/大镜像；失败不要提前回滚，先保现场。
- 目标/计划状态：用户已要求暂停；下一个会话继续前先 `get_goal`/确认是否恢复（目标未完成）。禁止 PAS13/PIPAGPU。
