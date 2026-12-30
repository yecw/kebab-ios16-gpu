# 音量按键与原版音量进度条推进计划

日期：2026-12-30（Asia/Shanghai）。分支基线：`orig-display-migration` @ `ac19788000534d6ae8686fbc83a27172eaa452cb`。

本文只规划。不实现驱动或界面代码，不构建，不刷机，不把音量 HUD 写成已工作。

相关历史（原文不改写）：

- [HID-INPUT-AND-DATA-IDENTITY-20261031.md](HID-INPUT-AND-DATA-IDENTITY-20261031.md)
- [qualification/0430/README.md](qualification/0430/README.md)
- [16K-BRING-UP-20261203.md](16K-BRING-UP-20261203.md)
- [CHECKPOINT-16K-t12keys0615-20261205.md](CHECKPOINT-16K-t12keys0615-20261205.md)
- [HANDOFF-ORIG-DISPLAY-MIGRATION.md](../HANDOFF-ORIG-DISPLAY-MIGRATION.md)

---

## 1. 目标与非目标

### 目标

按下音量上或音量下后，屏幕出现**原版 iOS 音量图标 / 音量进度条**，并且进度条随按键改变。验收以人眼可见的原版 HUD 为准。

### 非目标（除非后续证据证明是 HUD 的硬前置）

- 完整扬声器播放、录音、耳机路由、蓝牙音频。
- 静音拨杆 / 铃声音量策略本身。
- 自制音量条、诊断叠加层、注入假 HID 事件来“做出”HUD。
- 把 HID 日志、进程存活、swap 计数写成音量 HUD 已通过。

若后续只为定位而加诊断叠加层，必须标明 **diagnostic only**，不得当作验收。

### HUD 与音频路由的关系（必须先说清）

可见原版音量条**不只是** HID 加 SpringBoard 画一层图。

原版路径在公开符号与社区移植记录里是：

1. 硬件音量键 → Consumer Control HID（Usage Page `0x0C`，Volume Increment `0xE9` / Volume Decrement `0xEA`）。
2. `backboardd` 消费 HID。
3. SpringBoard `SBVolumeHardwareButton` → `SBVolumeControl`。
4. `SBVolumeControl` 经 `AVSystemController` 改当前音量类别；该控制器连到 `coreaudiod` / MediaExperience。
5. SpringBoard 再调用 `_presentVolumeHUDWithVolume:`，由 `SBVolumeHUDViewController` 画出进度条。

因此：

- **完整音频播放不是本计划目标。**
- **可见 HUD 是否要求一条可工作的音量控制会话，目前没有本机 20H392 实机结论。** 历史 16K 记录写过「音量条 GUI：无参考修法；无 `coreaudiod`」，以及「HID≠GUI」。sheng / OneiOS 等移植把 HUD 能否移动与 HAL 音量对象、`coreaudiod` 绑在一起。本计划把「仅 HID + 存活的 SpringBoard/backboardd 就够」和「还需要音量控制会话」列为待关闭假设，不预先选定。
- 若 P2 已证明按键事件进入 SpringBoard，而 P3 仍无 HUD，才进入最小音量控制会话调查。扬声器真正出声仍单独记为音频未验收。

---

## 2. 当前症状与证据分层

### 2.1 机主当前观察

按下音量键**不显示音量进度条**。本任务未上机复核该观察，也未取得当前 `boot_b` 的新串口日志。该观察作为待验证症状，不写成已定位根因。

### 2.2 三层证据必须分开

| 层 | 本计划采用的结论 |
| --- | --- |
| 源码 / 主机 | 当前 `patches/xnu/series` 仍包含按键与 HID 路径；`board.toml` prelink roots 仍含 `com.apple.iokit.IOHIDFamily` 与 `com.apple.iokit.IOHIDEventDriver`。这只证明源码意图。 |
| 原生构建 | 本任务未做 Mac 构建，未回读当前 orig-display 镜像的 prelink 清单。 |
| 实机 | 当前 16K orig-display **没有**本任务可核对的音量键 HID 收据，也没有可见 HUD 收据。 |

服务注册、进程存活、HID `role=1 sent` 递增、swap 次数，都不能代替可见进度条。

### 2.3 历史证据，不得自动继承到当前 16K orig-display

| 证据 | 范围 | 不能推出 |
| --- | --- | --- |
| 0429/0430，4K GFander 基线 | 真实音量上/下按下与释放进入原版 HID；`IOHIDDevice` / `IOHIDInterface` / `IOHIDEventDriver` 匹配。0430 README 写明：**No working touch, UI consumption, GPU or usable SpringBoard is claimed.** | GUI 消费、音量 HUD、当前 16K、当前 orig-display |
| STATUS「已验收与未验收」表中的音量键行 | 历史表述：真实按下与释放已进入原版 HID，**不等于 GUI 消费** | 当前进度条可见 |
| 16K `t12keys0615`（2026-12-05） | 电源/音量 HID PASS（GPIO7 pull `0x04→0x00`，`role=1`）；当时显示是 CPU FB；**音量条 / `coreaudiod`：参考无修法（HID≠GUI）；无 coreaudiod** | 当前 orig-display 仍有同样 HID；HUD 已修 |
| 16K P3.2（STATUS 顶部） | 用户态停在 MKB_INIT；Data 新增失败。P3.2 主机记录 HID 掩码为 3，并写明未验证本机物理触控 | 当前设备仍停在 P3.2；当前按键已复验 |
| README / 交接 orig-display | 声称 SpringBoard / backboardd 存活、GOP 25 swaps / 25 retirements、前 4 帧为启动 logo | 可用 SpringBoard、后段 UI、音量 HUD。交接 `live.log` 不在本 Git 检出 |

`docs/STATUS.md` 顶部仍是 16K P3.2。README / 交接把 orig-display 写成当前事实来源。两套文档冲突时：资格结论以可核对收据为准；交接数字在原始日志入库或重新受控观察前，只作未证实声称。

### 2.4 必须拆开的五段链路

后续每一阶段只关闭其中一段，禁止跳段：

1. **按键硬件**：PM8150 GPIO6/7、PON、去抖、按下/释放。
2. **内核 HID 发布**：`kebab_keys` → `KebabHIDDevice` role=1 → 原版 `IOHIDFamily` / `IOHIDEventDriver`。
3. **backboardd 消费**：原版 backboardd 打开按键事件服务并收到 Volume Increment/Decrement。
4. **SpringBoard HUD**：`SBVolumeControl` 决定显示原版进度条，并可能改音量。
5. **显示呈现**：HUD 作为 SpringBoard/backboardd 叠加层，经当前 `IOSurface` + `IOMobileGraphicsFamily` + `NativeLegacyDisplay` CPU 拷贝到 GOP 后，被人眼看见。

---

## 3. 硬件与内核路径

### 3.1 本板按键硬件（vendor 证据，见 BRING-UP-STATE 第七十一节）

| 键 | 来源 | 寄存器 | 极性 |
| --- | --- | --- | --- |
| 电源 | PM8150 PON KPDPWR | `0x0810` bit0 | 1 = 按住 |
| 音量上 | PM8150 GPIO6 | `0x0c510` bit0 | 0 = 按住（active low） |
| 音量下 | PM8150 GPIO7 | `0x0c610` bit0 | 0 = 按住 |
| 音量下备用 | PON RESIN | `0x0810` bit1 | 1 = 按住；vendor DT 也映射 `KEY_VOLUMEDOWN` |

采样四字节：PON、GPIO6、GPIO7、GPIO6 type。type 期望 `0x10`。四字节全零判为总线不可信，不得当成两键同时按下。vendor 去抖 15 ms；驱动默认轮询 16 ms。

GPIO 需要 enabled input + pull-up。配置不对时驱动 withhold 该键，避免把悬空低电平当成一直按下。`0613` 允许在 `kebab_keys_gpio_write=1` 且 mode/en 已匹配、pull 为 pull-down 时修复 GPIO7 `DIG_PULL_CTL`；`0614` 在该写之后恢复 PON 通道。当前 orig-display 启动参数是否打开该写，本任务未核对设备，列为 P0。

### 3.2 当前 16K series 仍包含的按键 / HID 补丁

`patches/xnu/series` 中与本计划直接相关的条目（源码盘点，不是实机资格）：

| 补丁 | 作用 |
| --- | --- |
| `0139-kebab-keys.patch` | 加入 `kebab_keys.c` / `kebab_keys_core.c`；记录 PM8150 GPIO6/7 与 RESIN→`KEY_VOLUMEDOWN` |
| `0182-kebab-keys-devfs-phase.patch` | `/dev/kebab_keys` 发布阶段 |
| `0316-kebab-original-hid-registry-observation.patch` | 原版 HID 注册观察 |
| `0317-kebab-original-hid-hardware-input.patch` | 把真实按键快照送进 20H392 `IOHIDDevice`；Consumer 描述符 |
| `0319-kebab-selected-hid-touch-startup.patch` | 按掩码启动 HID |
| `0419-kebab-associate-real-HID-events-with-builtin-panel.patch` | 触摸事件与内建屏关联；按键 role 仍走原版 translator |
| `0612`–`0614` | GPIO7 withhold 时仍可发布 HID；可选 GPIO7 pull 修复；修复后恢复 PON 通道 |

`board.toml` `[os_overrides."ios-16.7.16-20H392".kernel.prelink].roots` 含：

- `com.apple.iokit.IOHIDFamily`
- `com.apple.iokit.IOHIDEventDriver`

`porting.toml` input 区写明：预链接根包含这两项；真实按键与触摸仍待后续验证。P3.2 主机转换使用 HID 掩码 3（keys|touch）。当前设备 ADT 是否仍为掩码 3，要在 P0/P1 回读，不能从历史 P3.2 自动继承。

### 3.3 kebab 如何把按键送进 IOHIDFamily

`0317` 的按键 HID 描述符（源码）：

```text
Usage Page 0x0C Consumer
Usage 0x01 Consumer Control
Report ID 2
  bit0 Power            0x30
  bit1 Volume Increment 0xE9
  bit2 Volume Decrement 0xEA
  5 bit padding
```

`kebab_hid_frame.keys`：bit0 电源、bit1 音量上、bit2 音量下。报告 2 字节：`[report id=2][keys]`。

`KebabHIDDevice::start` 设置 `Built-In=true`。触摸 role 另设 `DisplayIntegrated` / `DigitizerCollectionDispatch`；按键 role 不设这两项。`0419` 的 `KebabTouchEventDriver` 只匹配触摸 `PrimaryUsagePage=13` / `PrimaryUsage=4`。按键事件仍依赖原版 `IOHIDEventDriver`。

启动门闩 `kebab_hid_backend_requested(role=1)`：

- 若 boot-arg `kebab_keys=0`，按键 HID 关闭。
- 若 `kebab_keys=2`，强制打开。
- 否则读 ADT `/defaults/kebab,hid-input`，bit0 为 keys。

`0612` 之后：配置可读且至少音量上确认时，即使音量下被 withhold，仍 `kebab_hid_backend_ready(KEBAB_HID_KEYS)`。音量下 withhold 时该键保持安静。

历史 0429 位序列 `0、2、0、4、0` 对应：空闲、音量上（bit1）、空闲、音量下（bit2）、空闲。这是 4K 基线 HID 报告，不是 HUD。

### 3.4 20H392 HID ABI 风险

- 钉死供体：iPhone X / D22AP，iOS 16.7.16，kernelcache SHA-256 `2ec297bac95bcba01046fd0148e97e7e5885c05a6c18827f39f534ba375c1221`。
- 0430 记录：原版 `IOHIDDevice` 对象 208 字节、207 个虚表槽。公共 Apple `IOHIDFamily-1915.140.3` 只作语义参考。
- **禁止**把 iOS 17 / sheng 的 HID 虚表、`IOHIDFamily-2031.120.4` 绑定、`IOProbeScore=50000` 专用 Consumer 服务、或 sheng 的 Home/`0x40` 位布局拷到 20H392。
- orig-display 迁移改了显示栈，没有在本任务中重审 HID 槽位。P0 必须在回放后的当前源上重核 0317 绑定地址仍指向该 20H392 cache，且 0621–0624 / 0699 没有改 HID 描述符。

---

## 4. 用户态 / UI 路径

### 4.1 原版路径（计划采用的工作模型，待 20H392 供体回读确认）

```text
PM8150 音量键
  → kebab_keys 去抖快照
  → KebabHIDDevice role=1，Consumer report 2
  → 原版 IOHIDFamily 解析
  → 原版 IOHIDEventDriver 发布按键事件
  → backboardd 消费
  → SpringBoard SBVolumeHardwareButton / SBVolumeControl
  → （可能）AVSystemController / coreaudiod 音量会话
  → SBVolumeHUDViewController 画出原版图标与进度条
  → 当前显示栈：原版 IOSurface + IOMobileGraphicsFamily
       + NativeLegacyDisplay CPU 拷贝到 GOP 1080×2400
  → 人眼看见进度条，且条随按键变化
```

公开对照（不是本机资格）：

- iOS 13+ SpringBoard 符号含 `SBVolumeControl`、`SBVolumeHUDViewController`、`SBVolumeHardwareButton`。见 [iPhoneOS13 SpringBoard.tbd](https://github.com/xybp888/iOS-SDKs/blob/master/iPhoneOS13.0.sdk/System/Library/PrivateFrameworks/SpringBoard.framework/SpringBoard.tbd)。
- 社区头文件描述 `handleVolumeButtonWithType:down:`、`_presentVolumeHUDWithVolume:`、`AVSystemController changeActiveCategoryVolumeBy:`。见 [speaknotification classes.h](https://github.com/merdok/speaknotification/blob/main/classes.h)、[VolumeController.xm](https://github.com/tomaszpoliszuk/VolumeController/blob/master/VolumeController.xm)。

P0 应用只读方式核对 **20H392** SpringBoard / backboardd / MediaExperience 中的对应类名与依赖，不得用 iOS 17 符号表代替。

### 4.2 必须存活并真正消费事件的组件

至少同时满足，缺一不可进入 P3 验收：

- 原版 `IOHIDEventDriver` 已匹配按键设备，且收到真实 press/release。
- `backboardd` 打开该事件服务并处理 Consumer 音量用法。进程在跑不够。
- SpringBoard 已越过锁屏/设置向导中会吞掉或改写音量键的状态，或这些状态被单独记录。
- 当前 GOP 呈现能把 SpringBoard 叠加层送到面板。前 4 帧启动 logo、swap 计数、pid 存活都不够。
- 若原版 HUD 依赖音量会话：`coreaudiod`（或 20H392 上的实际音频服务名）能提供当前类别音量。无播放不等于无会话。

### 4.3 按键进入 HID 之后仍可能没有进度条

下列假设按**现有证据强度**排序。没有新实机证据前，不选定根因。

| 序 | 假设 | 已有证据 | 关闭它需要的证据 |
| --- | --- | --- | --- |
| 1 | 当前 16K orig-display 上，音量键尚未重新证明进入原版 HID | 机主只报告无进度条。0429/0430 与 t12keys0615 是更早基线。orig-display 交接未提按键或 HUD。P3.2 未验证物理按键。 | 当前 `boot_b` 上真实按下/释放，原版 HID 报告返回成功，role=1 计数增加，且与 GPIO 原始位一致 |
| 2 | HID 已到，但 backboardd / SpringBoard 未消费 | 0430 明确不声称 UI consumption。历史多次出现「HID 有、GUI 无」。 | 同一按键窗口内，backboardd 事件计数或等价只读观察证明消费；仍不能代替 HUD |
| 3 | SpringBoard UI / 后段帧尚未资格化，HUD 即使画出也看不见 | 交接只扫到前 4 帧启动 logo；可用 SpringBoard 未独立资格化。当前显示是 GOP CPU 拷贝。 | 后段帧能区分 SpringBoard UI；人工确认亮屏、可见界面。然后再测 HUD |
| 4 | 缺少音量控制会话：`coreaudiod` / AVSystemController 不可用，HUD 无音量可显示 | t12keys0615 写明无 coreaudiod、HID≠GUI。`porting.toml` audio 为 planned / 未验收。sheng/OneiOS 把 HUD 与 HAL 音量对象相连。 | 只读确认 20H392 上音频服务是否在跑、SpringBoard 是否连上 AVSystemController；失败保持真实错误 |
| 5 | ADT `kebab,hid-input` 未含 keys 位，或 `kebab_keys=0`，或 GPIO7 withhold / pull 未修复 | 16K bring-up 曾因缺 hid-input 掩码而完全没有 `KEBAB HID:`。0612 前 GPIO7 错误 pull 会 withhold 音量下，并曾挡住整个 keys HID。 | 回读当前 ADT 与 boot args；记录 GPIO6/7 mode/pull/en；按键日志 |
| 6 | 用法页或 Built-In 匹配不对，事件进了错误消费者 | 源码描述符是 `0x0C/0x01`，与 UniXNU 输入指南一致。尚未在当前 orig-display 上 ioreg 核对 PrimaryUsage。 | 实机 ioreg：按键设备 PrimaryUsagePage/Usage、Built-In、匹配的 event driver |
| 7 | HUD 被抑制：锁屏策略、控制中心、`SBSetSystemVolumeHUDEnabled`、设置向导、EU 音量限制 | 原版存在 HUD enable 与 hidden assertion。本机当前 UI 状态未知。 | 在已解锁、非控制中心、非通话的界面复测；记录 SpringBoard 状态 |
| 8 | 逻辑画布 1125×2436 与物理 GOP 1080×2400 导致 HUD 画在不可见区域 | 交接把该差异列为显示收尾项。0541 是旧 CPU FB 画布记录。 | 可见 UI 资格化时同时看 HUD 位置；截 GOP 帧核对进度条像素 |

P1 失败则停在假设 1/5，不进入「SpringBoard 坏了」或「先做音频」。P1 通过而 P2 失败，才聚焦消费。P2 通过而 P3 失败，才在假设 3/4/7/8 之间用证据区分。

---

## 5. 官方 / 社区对照

只作对照，不把其他 OS 或其他板的结果写成 kebab 已通过。

| 来源 | 可借鉴 | 不可照搬 |
| --- | --- | --- |
| [UniXNU 输入适配](https://unixnu.com/porting/input)、[中文页](https://unixnu.com/zh/porting/input) | 按键接到 HID Consumer Control `0x0C/0x01`；每次按下和释放都要有报告，含长按与同时按键 | 其完成定义停在 HID 报告，没有把音量 HUD 写成该页验收 |
| [UniXNU/ShengHidInput](https://github.com/UniXNU/ShengHidInput)、[NativeHidInput.cpp](https://github.com/UniXNU/ShengHidInput/blob/main/NativeHidInput.cpp)、[sheng HID 说明](https://unixnu.com/drivers/sheng-hid-input) | sheng 用独立 Consumer 描述符发布 Power / Volume Increment / Volume Decrement；`buttons=1` | **arm64 iOS 17 / IOHIDFamily 2031.120.4**。禁止把其虚表、Home `0x40`、ProbeScore 50000 专用服务拷到 20H392 |
| [sheng porting record](https://github.com/UniXNU/UniXNU/blob/f61fd6c1/docs/.vitepress/device-records/sheng.toml) | 输入完成定义是按钮产生预期 HID 报告 | 不是音量条 GUI 资格 |
| [UniXNU-sheng ShengAudioPlugIn.c](https://github.com/UniXNU/UniXNU-sheng/blob/main/hal/ShengAudioPlugIn.c) | 向音频服务器发布 `kAudioVolumeControlClassID` 音量对象，供 coreaudiod 读写 | 这是 sheng 音频 HAL，不是 kebab 20H392 已有组件。完整播放仍非本计划目标 |
| [OneiOS hardware.md 音量节](https://github.com/akshaynexus/OneiOS/blob/main/docs/hardware.md) | 记录过：键已到 guest HID、声音能播，但 HUD 不移动，因为扬声器路由缺少硬件音量控制 | 那是另一移植、另一 iOS 版本。只说明「HID 到达 ≠ HUD 移动」 |
| GFander / yecw `UniXNU-kebab` README | 音频模块未完成或未验收 | 无单独音量 HUD 修法 |
| 本仓 [16K-BRING-UP-20261203.md](16K-BRING-UP-20261203.md)、[CHECKPOINT-16K-t12keys0615-20261205.md](CHECKPOINT-16K-t12keys0615-20261205.md) | 16K 上音量 HID 曾 PASS；音量条无参考修法；无 coreaudiod | 不得继承为当前 orig-display 资格 |
| 本仓 [GRAPHICS-PREREQUISITE-20261031.md](GRAPHICS-PREREQUISITE-20261031.md) | 0425–0427 只完成 HID 预链接闭包，当时尚无 EventDriver 匹配 | 历史阶段，不是当前 HUD |

---

## 6. 分阶段计划

每阶段都写进入条件、文件、主机测试、Mac 原生检查、`boot_b` 验收。未恢复设备工作前，只做 P0。实机只动已确认设备的 `boot_b`。单串口所有者。不触发 PAS13 / `PIPAGPU`。

### P0 — 盘点当前 16K 按键 / HID / 显示 / SpringBoard 证据

**进入条件。** 只读。不改内核行为，不构建，不碰设备。

**文件。**

- `patches/xnu/series`、`0139`、`0317`、`0419`、`0612`–`0614`
- `board.toml` prelink roots
- `scripts/boot123-20261029/adt-hid-input.py`
- `docs/STATUS.md`、`README.md`、`HANDOFF-ORIG-DISPLAY-MIGRATION.md`
- 回放后的 `bsd/dev/kebab_keys.c`、`kebab_hid_reports.h`、`iokit/Kernel/arm/KebabHIDInput.cpp`

**主机。** 按 series 回放后确认：按键描述符仍是 Report 2 + `0x30/0xE9/0xEA`；`KebabHIDDevice` 仍绑定 20H392 `IOHIDDevice`；0621–0624 未改 HID 类名。0430 主机测试绑定的是历史源哈希，对当前树必须重跑或明确记录「历史夹具，不能代表当前 orig-display」。

**原生。** 本阶段不做。若工作区已有 orig-display 原生产物，只核对其是否在 Git 外，缺失日志不写成 PASS。

**实机。** 不做。

**完成定义。** 形成与本文一致的盘点表：哪些是源码事实，哪些是历史收据，哪些是交接未入库声称。

### P1 — 证明当前 boot_b 仍把音量按下/释放送进原版 HID

**进入条件。** P0。设备工作已恢复。确认设备与 `boot_b`。当前镜像哈希入库或当场记录。不写 userdata。

**文件。** 若 P1 失败，先只查配置与既有 0139/0317/0612–0614，不新写 HUD 代码。候选检查：ADT hid-input 掩码、boot args、GPIO6/7 配置、`KEBAB HID: original IOHIDDevice started role=1`、原版 HID 报告返回值。

**主机。** 按键解码、全零拒绝、ident `0x10`、按下/释放、同时两键、RESIN 并入音量下、withhold 不产生假按下。复用 `scripts/tests/run-hid-input.py` 时必须改绑**当前**回放源，不能只复跑 0430 冻结哈希。

**原生。** 完整内核；prelink 回读含 `IOHIDFamily` 与 `IOHIDEventDriver`；207 槽 HID ABI 对当前 20H392 cache 复核。

**实机 `boot_b`。** 人工按音量上、音量下，各做按下与释放。记录 GPIO 原始位、HID 报告、role=1 计数。0429 那种位序列可以作对照，但必须是**本次**启动的新记录。

**完成定义。** 当前镜像上，真实音量上/下的按下与释放进入原版 HID。这仍不是 GUI，更不是 HUD。

**失败。** 保留现场。不注入假事件凑 P1。

### P2 — 证明 backboardd / SpringBoard 消费这些事件

**进入条件。** P1 通过。backboardd 与 SpringBoard 在本次启动中真实存活只是前提，不是完成。

**文件。** 原则上不改驱动。若消费失败，先只读核对 20H392 backboardd 对 Consumer 音量用法的处理，以及按键设备是否 Built-In、是否被原版 EventDriver 匹配。禁止为通过而放宽 Sandbox。

**主机。** 无合格的用户态替身可以代替 backboardd。可做的是描述符/用法页主机核对。

**原生。** 确认未把 sheng EventDriver 包装或 iOS 17 槽位打进 20H392。

**实机。** 同一按键窗口：HID 报告成功，并且有 backboardd 消费证据（事件服务打开、只读计数或等价观察）。SpringBoard 是否收到 `SBVolumeHardwareButton` 必须另记。进程列表不够。

**完成定义。** 真实物理按键被 backboardd 消费。仍不声称 HUD。

### P3 — 证明原版音量 HUD 出现，且进度条随按键变化

**进入条件。** P2 通过。人工确认屏幕亮、能看见当前界面。若界面仍停在启动 logo 或黑屏，先回到显示收尾，不把「无 HUD」单独判给按键。

**文件。** 仍优先恢复原版 SpringBoard 路径。只有在 P2 已消费、UI 可见、且只读证据指向音量会话缺失时，才单独立项最小音量控制会话（HAL 音量对象 / 让 `coreaudiod` 起来）。该项即使开始，也不把扬声器出声写进本阶段完成定义。禁止自制音量条。

**主机。** 若新增音频 HAL，另做主机测试；不得用主机模型代替实机 HUD。

**原生。** 若 prelink 或用户态组件有变，重新回读。HID ABI 保持 20H392。

**实机。** 人眼看到原版音量图标和进度条；按音量上，条向增大方向移动；按音量下，条向减小方向移动。GOP 截帧可作辅助，不能代替人工看见。串口 HID 日志不够。

**完成定义。** 原版 HUD 可见，且进度条随两键变化。音频播放仍可保持未验收。

### P4 — 长按重复、双键、锁屏/解锁、事件停止后的失败行为

**进入条件。** P3 通过。

**实机。**

- 按住音量上/下，进度条按原版重复步进，松开后停止。
- 两键分别测，再测同时按下（原版行为按实机记录，不预先规定必须加减抵消）。
- 锁屏与解锁后各测一次。
- 停止按键后 HUD 按原版超时消失；若人为停止 HID 发布，HUD 不得继续假装音量在变。
- 失败保持真实失败。不靠诊断叠加层通过。

**完成定义。** 上述场景分别有人工记录。单次点按出现 HUD 不够。

---

## 7. 安全

- 只写已确认设备的 `boot_b`。不格式化、不重分区、不覆盖 userdata。
- 保留硬件 Root/nonce、既有 class bank/systembag、加密 Data、原版 MACF/ACL/Sandbox、原 watchdog。
- 不把真实失败改成成功，不关日志，不跳过初始化，不重建密钥，不降保护类。
- 验收必须用物理音量键。禁止注入假 HID 事件代替真键。
- 不复制 iOS 17 / sheng HID 虚表到 20H392。
- 不触发 PAS13 / `PIPAGPU`。
- 蓝牙继续延期。面板 120 Hz 未测，本文不把它写成已测。
- 单 Mac 构建树、单串口所有者。等待结束前复核真实进程。

---

## 8. 验收

### 主机

- 按键解码：GPIO6/7 极性、RESIN 并入音量下、ident、全零拒绝。
- HID 报告：Report ID 2，bit1/bit2 对应音量上/下，press 与 release 成对。
- 卡住键：配置不合格时 withhold，不得报永久按下。
- 行为变异必须因行为错误失败，不能把编译失败当成拒绝成功。
- 主机通过只证明源码模型，不证明 HUD。

### 原生

- 20H392 `IOHIDDevice` 208 字节 / 207 槽与当前绑定一致。
- prelink 含原版 `IOHIDFamily`、`IOHIDEventDriver`。
- 当前 orig-display 显示根（`IOSurface`、`IOMobileGraphicsFamily`）仍在。HUD 依赖该呈现栈，但不在本计划里重做显示迁移。

### 实机

- 人眼在音量上和音量下时看见**原版**音量图标 / 进度条，并且条移动。
- 串口 HID 日志不够。
- 进程存活不够。
- swap/retire 不够。
- 自制叠加层不够。

建议收据目录（实施时再建，本文不预写 PASS）：`docs/qualification/volume-hud/`。历史 `docs/qualification/0430/` 原文保持不变。

---

## 9. 开放问题与阻塞

| 项 | 现状 |
| --- | --- |
| 当前 16K orig-display 按键路径 | 源码仍在 series 与 prelink roots 中；**未**在本分支重新资格化 |
| 当前设备镜像与 ADT hid-input 掩码 | 交接称 `boot_b` 跑 origdisp10dbg；本任务未观察设备 |
| SpringBoard UI | 交接声称进程存活与前 4 帧 logo；后段 UI 与人工可用界面未独立资格化 |
| 音量 HUD | 机主报告不显示；历史 16K 亦未验收 GUI |
| 音频 / `coreaudiod` | `porting.toml` 为 planned；历史 16K 记录无 coreaudiod。HUD 是否硬依赖音量会话，待 P2 之后用证据关闭 |
| 显示呈现 HUD | 当前路径是 GOP CPU 拷贝；HUD 叠加层是否进入后段帧未知 |
| GPIO7 pull / `kebab_keys_gpio_write` | 0613 为可选写；当前启动是否启用未知 |
| STATUS 与 README 冲突 | STATUS 顶部仍 P3.2；README 写 orig-display。实施前先按 P0 分开书写 |
| 20H392 SpringBoard 音量类 | 需供体只读回读；不得用 iOS 17 符号代替 |
| 逻辑/物理画布 | 1125×2436 与 1080×2400 差异仍是显示收尾项，可能影响 HUD 位置 |

阻塞解除顺序：先 P0 盘点，再在恢复设备后做 P1。在 P1 之前不改 HID 描述符，不开始音频驱动，不画诊断音量条。

---

## 10. 本任务未做的事

- 未改按键、HID、显示或 SpringBoard 代码。
- 未跑 Mac 构建，未刷 `boot_b`，未碰手机。
- 未把历史 0429/0430 或 t12keys0615 HID 写成当前 HUD 资格。
- 未声称音量进度条已经显示。
