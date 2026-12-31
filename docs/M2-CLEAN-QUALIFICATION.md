# M2 原版显示栈收口与干净候选（2026-12-30 22:0x）

对象：kebab / SM8250 / 16 KiB XNU 8796.141.3 / iOS 16.7.16 20H392，分支
`orig-display-migration`。本文记录 M2 显示依赖的清理、干净候选实机证据与可选项
selftest 的已知问题；不是 M4 Metal 资格。

## 1. 清理与候选

- 临时 `0699-temp-paniclog-usb.patch` 已从 `patches/xnu/series` 移除并删除；series 现
  493 项（含 `0625`–`0635`）。`scripts/apply-orig-iosurface-patches.sh` 同步到 0635。
- `0632-kebab-orig-iosurface-selftest-open-close-only.patch`：修复 0627 自测对原版
  `IOSurfaceRootUserClient` 调用 legacy `externalMethod(13)` 的问题。20H392 的
  `IOSurfaceRootUserClient` 是 `IOUserClient2022`，legacy `externalMethod` 会 panic
  （参考 `refs/UniXNU-sheng/drivers/QcomIris/kernel/VtHost.cpp:229-232`）；0632 改为只做
  `IOCoreSurfaceRoot` 名字匹配、`newUserClient` 打开与 `clientClose` 关闭。
- `0633-kebab-orig-display-capture-gop-source2.patch` + `package/KebabGopDisplay.cpp`
  hook：USB capture **source 2** 改为读取原版 `NativeLegacyDisplay` 的 `bootMapping`
  （`native_legacy_gop_mapping_observed` 已收到该映射；`snapshotLocked`/J716f
  `screen.snapshot` 同源），返回带 `nonblack`/`bbox` 遥测的 GOP 稳定 BGRA 快照；
  **source 3 原版 IOSurface 整数 ID 抓帧仍返回 95**。
- `0634-kebab-orig-display-use-nld-vblank-snapshot.patch` + `package/KebabGopDisplay.cpp`
  sampler：原版显示栈激活时，`kebab_fb_vblank_snapshot()` 读取 bridge 的 NLD vblank
  快照；bridge 在首帧 transfer 后调用 `kebab_display_irq_start()` 并每 8ms 采样
  INTID115 显示 IRQ 邮箱，用 `KebabVblankStep` 产生 mode/hardware/software/seen，保持
  DCS/DCLK 资格门槛的“真实硬件 IRQ、无软件 fallback”语义（参考 built-in
  `KebabAppleCLCD::vsyncFired`）。
- `0635-kebab-orig-display-backlight-applearmbacklight-identity.patch` + bridge：按
  `refs/UniXNU-sheng/package/AppleARMBacklight.cpp` 与 `docs/drivers/sheng-backlight.md`，
  `KebabBacklightControl` 在非 PAC arm64 上复制 vtable 并让 slot 7 (`getMetaClass`) 回答原版
  `AppleARMBacklight` metaclass（`impersonate=1` / `conforms=1`），设置
  `backlight-control`/`NativeSandboxGrantProcess`；`setProperties` 接受 CoreBrightness 的
  `brightness-nits`/`brightness` + 可选 `FadePeriod`/cap（后两者忽略）。bridge 在显示 start
  后立即启动硬件 IRQ sampler，并在 mode=1 时自动执行既有 DCS qualification（不再等手动
  `DSIPROBE`），使用户态初始化前已发布背光服务。
- `package/KebabGopDisplay.cpp`：ABI/AGX 探针改由启动参数 `kebab-m3-probe` 控制
  （默认关）；状态/帧/表面/客户端 vptr 详细日志由 `kebab-gop-dbg` 控制（默认关）；默认
  仅保留生命周期和有界 first-swap/retire/client 日志。
- `drivers/GopFramebuffer/NativeLegacyDisplay.cpp`：移除 P1 帧内容扫描探针。
- 最终干净候选：`maintenance/t12-a650-origdisp17m2final/boot-t12-a650-origdisp17m2final.img`
  - boot img sha256 `00966dc3013f34bda892b1ca76fd6ffce4c0bdb2e75c999f43532faf9725aacf`
  - raw kernel `0efec8f29b9215b55dd6139cdca96a082eee6083848ab24ae4f66a71f7a2317c`
  - adapted kernel `06c58f35679a59c26515e684c73de7f408a32759defd8a5059617a4297ce4105`
  - boot args 606B（未改原有三卷/加密 Data/owner/keys 参数，无 `kebab_driver_test`）
  - 构建日志 `build-origdisp-m2clean.log`、`build-origdisp-m2selftest2.log`
- GOP 抓帧候选：`maintenance/t12-a650-origdisp19gopcap3/boot-t12-a650-origdisp19gopcap3.img`
  - boot img sha256 `89661d1fd756e1bbb3e033f1b7fc78fdb346c7f77934467174a548b4fd038787`
  - raw kernel `cf8964f6f161e296fc6c1be7c739cdb6b1b92eea021b98879812e80fc142435c`
  - adapted kernel `2d319904b96c52900fe37b52dc60f5fa0e080628496c3b2e8a2c5b8bbc15c216`
  - boot args 606B；含 0632 + 0633，无 0699；构建日志 `build-origdisp-gopcap3.log`
- DCS/背光候选：`maintenance/t12-a650-origdisp20vblank5/boot-t12-a650-origdisp20vblank5.img`
  - boot img sha256 `b2b938902a5eb34f29457cb06082c9f2993300e2eafbb0ec9822490d73ea46e3`
  - raw kernel `524135ed0b662c8b4fc2cedbc36d8d9bb78166adeca82a6c8f38a15becb37800`
  - adapted kernel `4beed218a35938b15e4df1784d7d1e4abfbcafc5d6b29f78b71e0cfc69606c44`
  - boot args 606B；含 0632 + 0633 + 0634，无 0699；构建日志 `build-origdisp-vblank5.log`
- 背光消费端候选：`maintenance/t12-a650-origdisp22bkl2/boot-t12-a650-origdisp22bkl2.img`
  - boot img sha256 `fec004a5f657d15c212c088f17c07c2aa6ae69407159fbb9b10887f5979a0a42`
  - raw kernel `3d23f107b553b7bff255208a51d5f4a57d1961e2ec4a56412a583c40fc172fde`
  - adapted kernel `2b01c748d65c09066e25a49887f9615591861f7f598c3445473ffed0354749a1`
  - boot args 606B；含 0632–0635，无 0699；构建日志 `build-origdisp-bkl2.log`

## 2. 干净候选实机结果（`origdisp17m2final/live.log`）

- 显示：`NativeLegacyDisplay start ok (1080x2400 @ 0x9c000000)`，`native backlight bind ok`；
  `swap #1..#3 rc=0x0 bytes=10368000`、`retire #1..#3`。
- 客户端：`IOMFB_FDR_Loader`、`backboardd`、`aggregated`、`CollectionsPoster` 等打开原版
  `IOMobileFramebuffer` 用户客户端；未出现 `KebabSurfaceRoot` 注册日志。
- 用户态：`UI?` 最终 `KEBAB UI-SB: fixed process pid=26 ...`，
  `KEBAB SHELL: original20H392 result=0 state=2 checkin-completed=1`；
  `KEBAB UI SCREEN: result=3 ...`（健康基线同样为 2/3）。
- 稳定性：watchdog `clients=1 polls=150 beats=16 enabled=1`；无 panic、无 SB ABORT。
  （前一轮同配置 `origdisp17m2` 在约 240s 时 SpringBoard 仍处于 checkin 中，随后也到达
  `state=2`；干净候选启动到桌面比带探针镜像慢，需按最终 UI 状态判断。）
- USB capture source 2/3：`@F1` 打开均返回 `kind=5 error=95`（`origdisp17m2/capture-test.log`）。
- 原版 IOSurface 属性、全屏 UI 帧像素证据见 `docs/IOSURFACE-MIGRATION.md` 的
  `origdisp14clean` 记录；本次干净候选保留相同代码路径与呈现方式。
- 安全/卷：日志中 AKS/AES/owner/keys 路径正常，三卷 userdata 可挂载；未改 MACF/ACL/
  Sandbox/owner/watchdog，未触发 PAS13/`PIPAGPU`。

### 2.1 GOP 抓帧与最终空屏观察（`origdisp19gopcap3`）

`origdisp19gopcap3` 上通过 `@F1` 反复打开 source 2，并解析内核
`KEBAB CAPTURE GOP` 行与 meta（日志 `boot-capture-poll*.log`、`capture-gop-test.bin`）：

- source 2 meta：`1080x2400, stride=4320, format=0x42475241 (BGRA),
  total=10368000, stable=1`；source 3 仍返回 `kind=5 error=95`。
- 启动期间 GOP 实测状态变化：
  - 启动内容 `nonblack=32556 bbox=0,2-991,2375`；
  - logo 形态 `nonblack=28287/28303 bbox=447,1028-633,1260`；
  - 空屏帧（NLD blank 路径填 `0xff000000`，crc `0x61d6ba15`，`nonblack=0`）；
  - **全屏 UI** `nonblack=2591997 bbox=0,0-1079,2399`，crc `0xb6fe5b44`；
  - 全屏 UI 之后约 3.4s，GOP 再次变为 blank（`0xff000000`，`nonblack=0`），
    此后不再变化；最终空闲态 GOP 为空屏，`UI?` 仍为 SpringBoard `state=2
    checkin-completed=1`、`backboardd`/`aggregated` 存活。
- `BBOARD?`：`BACKLIGHT DISPLAY: ... ready=0 ...`、`CA PAGE present=0`；
  `DSIPROBE` 返回 `result error=95 count=0 ... software-delta=0`（无硬件写入）。
- 结论：**全屏 UI 确实进入了实际 GOP/扫描输出内存**（此前只有 source surface 帧扫描，
  现在有 scanout 内存证据）；但随后 CA 提交 blank 帧使 GOP 清空，最终无人交互时屏幕为
  空屏/可能休眠。

### 2.2 DCS 资格与 BrightnessControl 发布（`origdisp20vblank5`）

`0634` 接入 NLD 硬件 vblank 采样后，`origdisp20vblank5` 上 `KEBAB GOPDISP: display
irq start rc=0 (vblank sampler)`；串口执行既有 `DSIPROBE`：

```
KEBAB DSIPROBE: result error=0 count=9 power=9c brightness=399/349/399 id=a5/5/1 software-delta=0; PIO panel read and restored DCS51 brightness test
KEBAB BACKLIGHT: native backlight-control published after real DCS qualification; nominal540nits/2047levels, linear reference profile
KEBAB DSIPROBE: end;
```

- 含义：真实硬件 IRQ mode=1；`software-delta=0` 表示测试期间没有软件 fallback
  （`KebabNativeDsiProbe.h` 的最终检查要求 `after[3]==before[3]` 且 `after[4]==before[4]`）；
  真实 DCS 读 `0a/52/da/db/dc`（power `0x9c`, id `a5/5/1`），DCS51 亮度 `399 → 349 → 399`
  读回并恢复，`count=9`；`KebabBacklightControl` 已注册发布（`native backlight-control
  published`）。
- 之前 `origdisp19gopcap3` 的 `DSIPROBE error=95 count=0` 原因是 built-in
  `KebabAppleCLCD` 未启动，`kebab_fb_vblank_snapshot()` 读到 mode=0 且 INTID115 IRQ 未开启；
  0634 用原版 NLD 的硬件 IRQ 观察补齐该门槛，未放宽检查条件。
- 发布后观察：`UI?` 多数为 `state=2 checkin-completed=1`（偶发瞬时 `state=1`），
  SpringBoard/backboardd/aggregated 存活，无 panic；原 IOMFB 观察器的
  `BACKLIGHT DISPLAY ready` 仍为 0；最终空闲 GOP 仍为 blank；发布后 20s 串口未见
  userland `KEBAB BRIGHTNESS` 请求日志。
- 因果核对（fresh vblank5 启动，未执行 DSIPROBE 时先查 `BBOARD?`）：启动后已出现
  `CA ARRAY active=4 index=0` 与 `display-index=0 ... software-path=1`；执行 DSIPROBE
  并发布背光后仍为 index=0。因此该 CA display 选择是启动后的 CA 状态，**不是 DCS/背光
  发布引起**；其与空闲/桌面状态的关系、最终空屏是自动锁屏还是背光消费端未匹配，仍需
  人工唤醒与 IORegistry 核对。
- 注意：`DSIPROBE` 是每次启动后需手动触发的既有维护命令；重建后 BrightnessControl 不会
  自动发布，需重新执行 `DSIPROBE`（或后续设计受控的启动资格流程，未自创）。

### 2.3 AppleARMBacklight 身份、自启动 DCS 与 CoreBrightness 请求（`origdisp22bkl2`）

`origdisp22bkl2` 上：

- 显示 start 后 1s 启动硬件 IRQ sampler：`KEBAB GOPDISP: display irq start rc=0 (after display start)`；
  随后自动执行既有 DCS 资格：`KEBAB GOPDISP: auto DCS qualification before userland`。
- 资格通过并发布：`KEBAB DSIPROBE: result error=0 count=9 power=9c
  brightness=399/349/399 id=a5/5/1 software-delta=0`；
  `KEBAB BACKLIGHT: AppleARMBacklight metaclass=0xfffffe000ac42608 impersonate=1 conforms=1`；
  `KEBAB BACKLIGHT: native backlight-control published after real DCS qualification`。
- **用户态 CoreBrightness 已匹配并发出真实请求**：
  `KEBAB BACKLIGHT: service input=0 unit=nits-Q16.16 target=0 error=0; actual DCS51/52 before success`
  （在 swap #1 之后；经 impersonate 的 AppleARMBacklight 身份 + `backlight-control` 匹配，
  并通过我们的 `setProperties` → DCS 应用到面板）。
- 本次请求为 0 nits（面板背光关闭/空闲息屏），之后无新 swap，GOP 最终 blank；`UI?` 仍
  SpringBoard `state=2 checkin-completed=1`，backboardd/aggregated 存活，无 panic；
  `BBOARD?` 的 `BACKLIGHT LOADER ready=0`/`BACKLIGHT DISPLAY ready=0` 仍读原 IOMFB globals
  （不是我们服务），`CA ARRAY index=0`。未做人工唤醒/亮度滑块/屏亮目视验证；物理唤醒后
  CoreBrightness 应继续通过同一 setProperties 驱动亮度（待确认）。
- 该候选无需手动 `DSIPROBE`（自动资格在用户态前完成）；`origdisp20vblank5` 的手动路径
  仍保留为历史对照。

### 2.4 显示时钟 DCLKTEST（`origdisp22bkl2`）

在 `origdisp22bkl2` 上串口执行既有 `DCLKTEST`：

```
KEBAB DCLKTEST: result error=0 restored=1 cfg=100403/100405/100403 cmd=0/0 frames=25600/25600/25608/25609 writes=6 irq=23091/23100/23102 software-delta=0; nominal divider change, no PLL/voltage writes
KEBAB DCLKTEST: end;
```

- 验证 MDP 时钟 divider 300→200→300 MHz 的寄存器读写/等待、低时钟期间帧计数推进
  (`25600 → 25608`)、恢复后帧计数继续 (`25609`)，真实硬件 IRQ 计数推进
  (`23091/23100/23102`)，无软件 fallback，6 次写，未改 PLL/电压。
- DCLKTEST 后 `UI?` 仍 SpringBoard `state=2 checkin-completed=1`，backboardd/
  aggregated 存活，无 panic；GOP 仍 blank（背光 0 nits/息屏）。
- 该项不属于原始 M2 显示依赖表，但补强了原版显示栈的时钟/IRQ 资格证据。

### 2.5 可见显示 + 触摸恢复（`origdisp27hold` / `origdisp30dvals`）

在 `origdisp24cal`（sheng 校准字典缺键导致 backboardd SIGSEGV）与 `origdisp25plain`
（无 AppleARMBacklight 身份导致 backboardd 在 swap #1 被 watchdog 杀、触摸失效）之后，回到
`0635` 身份并加入临时 hold-zero：CoreBrightness 启动时发出 `brightness-nits-cap=65536`、
`brightness-nits=0`，服务暂不把已由 DCS 确认的初始亮度 399 写为 0；保持
`AppleARMBacklight` 身份以维持 backboardd/触摸链稳定。

- 用户实机确认：**显示亮、触摸正常**（`origdisp27hold`）。
- 运行状态：SpringBoard `state=2 checkin-completed=1`，backboardd pid=56 稳定（无 SIGSEGV/
  watchdog 退出），GOP/CA 页正常刷新。
- 后续亮度诊断（已按用户要求暂缓，优先 GPU）：
  - `0636` 发布的 `digital-dimming-min-nits`/`user-accessible-max-nits` 未消除 CoreBrightness
    的 0 nits 初始请求。
  - 滑块变化实际发送到本服务的是未处理的 `DisplayBrightness`（OSDictionary：`Brightness`、
    `Nits`、`NitsPhysical`、`DisplayType`）与 `DisplayBrightnessSliderPosition`；未处理时
    走 `IOService::setProperties`，亮度不变。
  - `0637` 仅作 hold-zero 诊断；`0638`-`0640` 为属性键/字典值诊断日志。
- 用户明确：亮度不是当前重点，优先 GPU。

## 3. 可选 selftest 结果与已知问题

### 3.1 先前的“selftest 后续 panic”已定位为 APFS tool 策略冲突

最初在 `origdisp17m2st`（tool=12 + `kebab_driver_test=1`，且为腾参数删掉
`kebab_qsee_time=1` 等）上看到启动后续进入 panic。临时加回 `0699` paniclog 补丁后，
`origdisp18stdiag` 得到明确原因：

```
KEBAB PANICLOG BEGIN len=10378 size=737119
panic(cpu 2 caller 0xfffffe00069b517c): KEBAB APFS TOOL: early profile rejected 1 @kern_exec.c:7219
```

即 `kdf_policy()` 对 `kebab_apfs_tool=12` 有严格参数白名单：要求
`kebab_qsee_time=1`、`kebab_driver_test=0` 等；设置 `kebab_driver_test=1` 或删必要参数会
返回 `EPERM`，在 `load_init_program()` 里 panic。**这不是 selftest 自身或
IOSurface/IOUserClient 的后续崩溃**；正常 tool=12 启动（不带 `kebab_driver_test`）没有该
问题。临时 `0699` 仅用于本次定位，定位后已再次移除。

### 3.2 0627 自测的 legacy externalMethod 问题

0627 原版自测会打开原版 `IOCoreSurfaceRoot` 并调用 legacy `externalMethod(13)`；
`IOSurfaceRootUserClient` 是 `IOUserClient2022`，legacy `externalMethod` 会 panic
（参考 `VtHost.cpp:229-232`）。`0632` 改为只做名字匹配、`newUserClient` 打开和
`clientClose` 关闭，避免该问题。

### 3.3 tool=1 维护 profile 下的 selftest 结果

由于 tool=12 白名单不允许 `kebab_driver_test=1`（且不能放宽策略），另做
`origdisp18st1`：改用 `kebab_apfs_tool=1`（`kat_policy()` 的维护 profile，参数按其
expected 列表），当前内核含 0632 + 临时 0699，启动串 466B。日志
`maintenance/t12-a650-origdisp18st1/live.log`：

```
KEBAB DRIVER TEST: IOCoreSurfaceRoot name/open/close PASS (open=0x0 close=0x0)
KEBAB DRIVER TEST: IOMobileFramebuffer published class=NativeLegacyDisplay; built-in selector 8 is not applied
KEBAB DRIVER TEST: native CPX protected I/O rejection PASS
KEBAB DRIVER TEST: UFS NXSB/completion/reentry/short/bounds/RO PASS (...)
```

- tool=1 profile 下 UFS/存储自测可 PASS；随后维护 boot 进入 cryptex/init 阶段，日志
  未显示最终 `read-only native contracts` 汇总，设备之后进入 panic 状态（该工具 profile
  不是正常桌面启动路径，未单独取证其 panic 原因）。
- 结论：`kebab_driver_test` 在正常 tool=12 Data 启动中受策略限制，保持默认关闭；
  **selftest 不是 M2 正常启动/M2 门槛的一部分**，也不应通过放宽 `kdf_policy()` 来启用。
  后续若需完整自测，应设计独立维护 profile 并单独取证，而不是改安全策略。

## 4. M2 门槛对照（显示依赖）

| M2 要求 | 当前证据 | 结论 |
| --- | --- | --- |
| 单一 `IOCoreSurfaceRoot` | 原版 root 工作；`KebabSurfaceRoot` personality 移除、未注册 | 通过 |
| 原版 IOSurface/Kernel 图形栈 | 原版 IOSurface+IOMobileGraphicsFamily+IOGPUFamily 预链接；真实原版 IOSurface 1080x2400 stride 4352 alloc 10444800 | 通过 |
| 内置 surface/framebuffer 退出活跃路径 | `KebabSurface.cpp`/`KebabSoftwareScaler.cpp` 不再编译；`KebabFramebuffer.cpp` 仅保留硬件辅助，内置呈现禁用；`KebabSurfaceRoot` 不发布 | 通过（旧 framebuffer 源码仍在树中作硬件辅助） |
| 保留触控/显示/内存/安全语义 | AKS/AES/owner/keys/watchdog/三卷 userdata 路径未改；touch 参数与驱动保留；未触发新认证 | 通过（未见回归） |
| 完整预链接与实机候选 | clean prelink 通过；`origdisp17m2final` 启动、显示、SpringBoard state=2、>240s 无 panic | 通过 |
| 后段帧与 UI | `origdisp14clean`/`origdisp16agx` source 扫描帧 #14–#16 全屏 UI 2.56M/2.59M 非黑像素；`origdisp19gopcap3` GOP source 2 抓帧实测全屏 UI `2591997` 非黑像素 bbox 0,0–1079,2399；SpringBoard state=2 | 通过（自动像素证据 + checkin；未人工目视；随后 CA blank 帧使最终空闲态为空屏，见 §2.1） |
| capture source 2/3 | source 3 仍返回 95；source 2 改接原版 `bootMapping` 后可用，能抓 GOP 全屏 UI 与 blank 状态（0633） | 通过（source 2 GOP 抓帧；source 3 原版 IOSurface ID 仍待实现） |
| 可见显示 / 触摸 | `origdisp27hold`（0635 身份 + hold-zero）：用户实机确认**显示亮、触摸正常**；backboardd pid=56 稳定、SpringBoard `state=2`、CA/GOP 刷新 | 通过（屏幕可见与触摸已恢复；亮度滑块/休眠关屏暂缓，优先 GPU） |
| 显示时钟 / 硬件 IRQ | `DCLKTEST error=0 restored=1`：divider 300→200→300、帧计数 25600→25609、IRQ 23091→23102、无软件 fallback、6 次写、无 PLL/电压 | 通过（补充资格；非原始 M2 门槛） |

**M2 显示依赖判定：达到干净候选门槛**（仍非 M4/Metal 完成；selftest 可选项目前不可用）。

## 5. 未完成 / 下一步

1. A650 Metal 路线：20H392 插件/ABI/addon/trust 仍未接入。参考树存在
   `metal-16k-20261230/github-20H392/artifacts/NativeAdrenoMetal.bundle`（iOS16 arm64,
   minos 16.0, binary sha256 `261c1374…`, target A650v2 `0x06050002`），但 P33 当前：
   - 没有 `NativeAdrenoMetal.bundle` 的 rootfs/addon 安装物与 `gpu-addon`/信任链；
   - P33 `Adreno650` ABI version 2 与插件一致，但缺少 NativeMetal v2 可选 manifest/status
     扩展（方法 19–21）；预期插件回退到方法 5 `Submit`，未实机验证；
   - 因此未发布 accelerator、未把插件装入桌面，M4 仍需受控授权。驱动/插件兼容性
     细目见 [`METAL-PLUGIN-COMPAT-20H392.md`](METAL-PLUGIN-COMPAT-20H392.md)；交付/trust/M4
     授权清单见 [`M4-PLUGIN-DELIVERY-PLAN.md`](M4-PLUGIN-DELIVERY-PLAN.md)。
2. 原版 `IOGPU` 704 字节 ABI 与 provider/生命周期；当前只记录了类形状（见
   `docs/ACCELERATOR-ABI-20H392.md` 第 7 节），不能套用旧 736 参考。
3. A650 对原版 IOSurface 的 GPU BO 导入与显示 fence；原版 IOSurface 整数 ID 抓帧
   （source 3，仍返回 95）。
4. 最终空屏/背光：DCS 资格、AppleARMBacklight 身份与 CoreBrightness 请求已通过
   （`origdisp22bkl2` 自动资格 + impersonate；CoreBrightness 发出 0 nits 请求并成功应用 DCS）；
   仍需人工唤醒/屏亮确认、亮度滑块与 `BACKLIGHT DISPLAY ready`/CA 状态核对；当前空闲请求为
   0 nits、GOP 最终 blank，是正常息屏还是其它原因待人工确认。
5. selftest 独立维护 profile 设计（tool=12 白名单不允许 driver_test）、logical
   1125×2436、人工 UI 目视确认。

不引入 MiniIOSurface，不放宽 Sandbox/MACF/ACL，不伪造完成记录，不重放 PAS13/`PIPAGPU`。
