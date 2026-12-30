# kebab 电池电量显示计划

日期：2026-12-30（Asia/Shanghai）。对象：`yecw/kebab-ios16-gpu`，基线 `orig-display-migration` @ `ac19788000534d6ae8686fbc83a27172eaa452cb`。

**本文件只做规划。** 没有实现电池驱动，没有 Mac 原生构建，没有刷机，没有碰手机。电池百分比与充电图标 UI **尚未资格化**。服务注册、进程存活、串口多几行日志，都不能写成电池 UI 可用。

历史资格原文（`docs/STATUS.md` 既有段落、`docs/qualification/`）保持不变。蓝牙继续延期。面板 120 Hz 仍未测量。

---

## 1. 目标与非目标

### 目标

原版 iOS 16.7.16（20H392）电池 UI 能显示来自 kebab 硬件的真实百分比和充电状态：

- 锁屏 / 状态栏百分比来自电量计实测，并与第二种独立测量一致。
- 插入电源后出现充电状态；拔出后回到电池供电状态。
- 读失败、过期、越界时保持真实失败或未知，不发布伪造的 100% 或固定百分比。

### 非目标

下列能力除非成为“真实百分比”的必要前提，否则本计划不做：

- 完整充电策略、电流爬升、JEITA、VOOC / Warp 快充
- USB-PD / PPS 协商
- 无线充电
- 热节流与充电温控
- 休眠唤醒与功耗
- 把 PM8150B SMB5 或 MP2650 改写成充电器驱动

禁止：假 100%、常数百分比、关日志、跳过初始化、把失败改成成功。

---

## 2. 当前证据

证据分三层：源码/主机、原生构建、实机。本计划写作时只做了源码与公开资料核对。

### 2.1 本仓库已有

| 能力 | 路径 | 现状 |
| --- | --- | --- |
| SPMI 只读探测 | `patches/xnu-8796-kebab/0108-kebab-spmi-readonly.patch` | 映射 arbiter，读 PM8150 PON |
| PON 重启原因 | `patches/xnu-8796-kebab/0114-kebab-pon-reason-write.patch` | 门控写 PON，不是电池 |
| 电源键 / 音量键 | `patches/xnu-8796-kebab/0139-kebab-keys.patch` | PM8150 PON + GPIO6/7 |
| SPMI 总线抽出 | `patches/xnu-8796-kebab/0176-kebab-spmi-bus-extract.patch` | 总线与客户端分离 |
| PMIC 客户端 | `patches/xnu-8796-kebab/0177-kebab-pmic-clients.patch` | PON、按键、只读 rail、RPMh |
| SPMI IOKit 服务 | `patches/xnu-8796-kebab/0178-kebab-spmi-iokit-services.patch` | 既有 SPMI 服务，无电池 nub |
| PMIC RTC | `patches/xnu-8796-kebab/0274-kebab-pmic-rtc-calendar-persistent-offset.patch`、`0611-kebab-rtc-sheng-counter-regress.patch` | 时间源，不是电量 |
| 原版 watchdog | `board.toml` prelink root `com.apple.driver.AppleARMWatchdogTimer`；`porting.toml` power 区 | 监控路径保留 |
| 生产 ADT | `scripts/make-kebab-adt.py` | 有 `kebab-spmi`（`0x0c440000` 等）和触摸 `kebab-geni13`（`0xa94000`） |
| 触摸 I2C | `patches/xnu-8796-kebab/0119-kebab-touch-s3908.patch` | 仅 GENI SE13 / S3908 |
| XNU `IOPMPowerSource` 源 | 0466 源清单含 `iokit/IOKit/pwr_mgt/IOPMPowerSource.h`、`iokit/Kernel/IOPMPowerSource.cpp` | 类在 Apple OSS XNU 8796 中，不等于已有电池发布者 |
| 历史 powerd | `docs/USERLAND-CRASHES-20261031.md` | 0378 后 trampoline 缺失不再出现；没有电池百分比记录 |

`porting.toml` 的 `power` 区当前覆盖 PMIC RTC、SPMI、原版 watchdog，并写明未实测休眠或功耗。它没有记录电池百分比或充电 UI。

`scripts/standardization-run-20261029/a1c/after/bsd/dev/kebab_spmi_power.c` 写明本板 SPMI：PM8150 SID 0/1、PM8150B SID 2/3、PM8150L SID 4/5、PMK8002 SID 6/7。这是总线清单，不是电量计驱动。

### 2.2 本仓库没有

在 `orig-display-migration` 检出中检索 `battery`、`AppleSmartBattery`、`IOPMPowerSource` 发布者、`bq28z610`、`mp2650`、`SMB5`、`fuel gauge`：**没有电池驱动、没有 AppleSmartBattery 发布、没有 SpringBoard 电池实机证据。**

`board.toml` 当前 prelink roots 不含任何电池 kext。生产 ADT 没有 SE5 / SE16 I2C 节点。本分支没有 `dts/kebab.dts`。官方布局分支若另有 DTS，不能假定已合并；生产路径仍是 `scripts/make-kebab-adt.py`。

本环境没有 20H392 kernelcache 文件，因此 **尚未回读供体里实际有哪些电池 kext**。P0 必须补这一步。

### 2.3 文档冲突（验收时不得混用）

| 来源 | 写法 | 本计划采用 |
| --- | --- | --- |
| `docs/STATUS.md` 顶部 | 仍从 2026-12-27 P3.2 写起 | 资格化结论以 STATUS / 封存收据为准 |
| `README.md` / `HANDOFF-ORIG-DISPLAY-MIGRATION.md` | 声称原版显示栈、SpringBoard 进程存活、origdisp10dbg | 交接中的镜像与 `live.log` 不在本 Git 检出，标为未入库声称 |
| 电池 UI 人工可见 | 无记录 | 未资格化 |

P3 要求人工看见锁屏或状态栏百分比。SpringBoard 进程存活不够。若当时屏幕仍不能稳定显示原版 UI，P3 停在该阻塞，不得用串口百分比代替。

---

## 3. 硬件路径

**不要把 kebab 当成“PM8150B QG + SMB5 一体电量计”的普通 SM8250 MTP。** 公开板级资料指向另一条路径。下列地址来自引用源；本机尚未实测。

### 3.1 电池与电量计

LineageOS `android_kernel_oneplus_sm8250` `lineage-23.2` 的 kebab 设备树  
`arch/arm64/boot/dts/vendor/oplus/kebab/kona-mtp.dtsi`：

- `&qupv3_se16_i2c` 上有 `bq27541-battery@55`，`compatible = "oplus,bq27541-battery"`，`reg = <0x55>`，并带 `qcom,batt_bq28z610`。
- 同总线还有 `da9313-divider@68`、`rk826_fastcg@0a`。后两者属于充电/快充路径，本计划只读阶段不写它们。

主线 DTS 补丁（Frieder Hannenheim，linux-arm-msm，2026-12）把 OnePlus 8T 描述为 `&i2c16` 上的 `fuel-gauge@55`，`compatible = "ti,bq28z610"`，并给出设计容量字段。那些容量数字是 DTS 设计值，**不是本机实测**。

Armbian PR [#11752](https://github.com/armbian/build/pull/11752)（2026-12-08 合并）写明：kebab 是 2 串电池，电量计为 TI BQ28Z610，I2C16 地址 `0x55`；旧 compatible `ti,bq27541` 会读错标志位。该 PR 在 Armbian 的 KB2001 上报告过一次读数，**不能替代本移植的实机资格**。

TI 资料：

- 数据手册：[BQ28Z610 datasheet](https://www.ti.com/lit/ds/symlink/bq28z610.pdf)
- 技术参考手册 SLUUA65E：[BQ28Z610 TRM](https://www.ti.com/lit/ug/sluua65e/sluua65e.pdf)

TRM 给出的只读 SBS 命令（7 位地址 `0x55`）包括：

| 命令 | 代码 | 单位 / 含义 |
| --- | --- | --- |
| `Temperature()` | `0x06/07` | 0.1 K |
| `Voltage()` | `0x08/09` | 包电压 mV，范围 0–12000 |
| `BatteryStatus()` | `0x0A/0B` | 含 FC、DSG 等位 |
| `Current()` | `0x0C/0D` | 有符号 mA |
| `RemainingCapacity()` | `0x10/11` | mAh |
| `FullChargeCapacity()` | `0x12/13` | mAh |
| `AverageTimeToEmpty()` | `0x16/17` | 分钟；65535 表示未在放电 |
| `AverageTimeToFull()` | `0x18/19` | 分钟 |
| `RelativeStateOfCharge()` | `0x2C/2D` | 0–100 % |
| `DesignCapacity()` | `0x3C/3D` | mAh |

`BatteryStatus()`：bit 5 `FC` 为满充；bit 6 `DSG` 为 1 表示放电、为 0 表示正在充电。实现前仍须用本机电量计固件核对，不得只抄手册表格。

厂商节点名仍是 `bq27541`，主线改成 `bq28z610`。P0 必须用只读身份命令确认本芯片，禁止按错误 compatible 解码。

### 3.2 充电器

同一份 kebab `kona-mtp.dtsi`：

- `&qupv3_se5_i2c` 上有 `mp2650-charger@5c`，`compatible = "oplus,mp2650-charger"`，`reg = <0x5c 0>`。
- OTG 使能脚写为 `pm8150_gpios 3`。
- `&pm8150b_charger` 在该 vendor DT 里是 `status = "ok"`，并带 SMB5 / Oplus 充电属性。

Armbian PR #11752 的结论相反：PM8150B SMB5 是 1 串充电器，不是 8T 的 2 串充电通路；真正充电走 MP2650。该结论来自社区 Linux，**本移植尚未用原理图或本机只读探测复核**。

LineageOS `pm8150b.dtsi`（同内核树）：

- PM8150B 在 SPMI USID 2。
- `qcom,qpnp-smb5` 默认 `status = "disabled"`，外设窗口包括 `chgr@1000`、`usb@1300`、`typec@1500` 等。
- `qpnp,fg` / `qcom,fg-gen4` 默认 `status = "disabled"`，块地址 `0x4000/0x4100/0x4200/0x4300`。

kebab vendor DT 没有改写 `pm8150b_fg`，因此公开 vendor 树里 **PM8150B 燃料计保持 disabled**。这与“用 QG 当主电量计”的假设不符。

**本计划的电量来源：BQ28Z610。** 充电状态优先来自电量计 `BatteryStatus()` / `Current()` 符号，再用只读充电器或 USB 在位信号交叉核对。在 P0 完成前，不把 SMB5 或 MP2650 寄存器图写进驱动。

### 3.3 I2C 控制器（来自 vendor `kona-qupv3.dtsi`）

| 总线 | 节点 | MMIO | 中断 | 板上设备 |
| --- | --- | --- | --- | --- |
| QUP SE5 | `i2c@994000` | `0x994000` / `0x4000` | GIC SPI 606 | MP2650 `@0x5c` |
| QUP SE16 | `i2c@888000` | `0x888000` / `0x4000` | GIC SPI 584 | BQ28Z610 `@0x55` |

这些是 Linux DT 值。kebab 生产 ADT 目前只有触摸 SE13。P1 必须先证明 SE16 时钟、pinctrl、电源轨在 XNU 下可访问，再读电量计。时钟名、GPIO 脚、TLMM 配置以 kebab 自己的 vendor DT / 原理图为准，本计划不抄 MTP 默认脚。

SE16 时钟在 DT 中为 `GCC_QUPV3_WRAP2_S2_CLK`。XNU 侧如何投票该时钟，当前仓库没有现成客户端。

### 3.4 必须分开的四个量

| 量 | 含义 | 首选来源 | 不能当成 |
| --- | --- | --- | --- |
| 充电器在位 | 外部电源是否接入 | USB / Type-C / 充电器只读状态；P0 锁定具体信号 | 电量百分比 |
| 充电状态 | 电池是否正在充电 | 电量计 `DSG`/`FC` 与电流符号 | 仅“插着线” |
| 电压 / 电流 | 瞬时电气量 | 电量计 `Voltage()` / `Current()` | SOC |
| 荷电状态 | 剩余百分比 | 电量计 `RelativeStateOfCharge()`，并用 remaining/full 交叉检查 | 电压估算法单独充当 UI 百分比 |

电压掉到某阈值不等于 0%。电流接近 0 不等于未插电。插着 USB 调试线时，本移植当前把手机当 CDC 设备，外部供电状态必须单独测，不能从“串口还在”推断。

### 3.5 明确未知

- 本机 BQ28Z610 固件版本、Device Chemistry、电流符号与 `DSG` 是否一致
- SE16 / SE5 在当前 UEFI 交接后时钟与 pinctrl 是否仍可用
- MP2650 只读状态寄存器（须引用 Oplus `oplus_mp2650.c` 或芯片手册，禁止臆造）
- PM8150B SMB5 在本机是否仍被 ABL/固件保持某种充电状态
- 本 SKU 电池设计容量（DTS 有 4500 mAh 写法，未在本机核对）
- 原理图是否还有第二电量计或分流器

---

## 4. iOS / 20H392 软件路径

### 4.1 原版显示链路

原版 iPhone 上，用户看见的百分比不是内核直接画出来的：

1. 板级电源对象以 `IOPMPowerSource` 发布 `CurrentCapacity`、`MaxCapacity`、`IsCharging`、`ExternalConnected`、`Voltage`、`Amperage` 等。
2. `powerd` 汇总 power source，经 `IOPSCopyPowerSourcesInfo` 一类接口提供给用户态。
3. SpringBoard 的电源控制器根据这些字典更新状态栏、锁屏百分比和充电图标。

公开的 iOS 统一日志样例里，SpringBoard 会记录 `Found power source` 字典，其中 `Current Capacity` / `Max Capacity` 在 Apple 电源上是百分比。见 [iOS Unified Logs 示例](https://www.ios-unifiedlogs.com/post/ios-unified-logs-my-parsing-tool-is-out)。该样例不是本机证据。

XNU 8796.141.3 的 `IOPMPowerSource` 头文件要求子类设置属性后调用 `updateStatus()`。Apple OSS 文本：[IOPMPowerSource.h](https://raw.githubusercontent.com/apple-oss-distributions/xnu/xnu-8796.141.3/iokit/IOKit/pwr_mgt/IOPMPowerSource.h)。头文件注释写 `CurrentCapacity` 单位是 mAh；Apple 用户态电源字典又常用百分比。P0 必须用 **钉死的 20H392** `powerd` / SpringBoard 核对单位，禁止按 macOS 或 iOS 17 习惯填写。

### 4.2 供体 kext 与板级驱动

macOS 开源 `AppleSmartBatteryManager` 匹配 `AppleSMC` 或 SMBus，kebab 没有这条 SMC 电池路径。见 [PowerManagement Info.plist](https://github.com/apple-oss-distributions/PowerManagement/blob/e7753e03/AppleSmartBatteryManager/Info.plist)。

iOS 供体 kernelcache 里实际的电池 kext 名称、依赖和是否出现在 20H392 中，**本计划写作时未回读**。P0 必须对钉死的 `kernelcache`（`board.toml` 中 `kernelcache_sha256 = "2ec297bac95bcba01046fd0148e97e7e5885c05a6c18827f39f534ba375c1221"`）做只读清单：

- 是否存在 `AppleSmartBattery` 或 iOS 对应充电器 / 电量计 kext
- 这些 kext 匹配的 provider（通常是 Apple PMU / HDQ / SMC，不是 QUP I2C）
- 预链接它们是否会因缺少 Apple 硬件而 panic 或空转

预期结论（待 P0 证实）：原版 Apple 电池 kext 不能直接驱动 BQ28Z610。kebab 需要 **板级 `IOPMPowerSource` 子类**，按 20H392 ABI 发布属性。是否还要把某个原版 kext 加入 prelink，由 P0 清单决定。当前 `board.toml` roots 没有电池 kext。

`IOPMPowerSource` 已在 XNU 内核中。UniXNU 移植通常内建板级类，而不是再链一份 AppleSmartBattery kext。类名是否必须叫 `AppleSmartBattery`，要以 20H392 `powerd` 匹配规则为准，P0 锁定。

### 4.3 ABI 风险

- 钉死 20H392。禁止把 iOS 17、sheng 当前树、或其它 OS profile 的私有 vtable / 结构尺寸拷到本移植。
- 显示迁移已经证明：同一 selector 在 20H392 与其它参考上的参数个数可以不同。电池路径同样先回读 20H392 再写绑定。
- `ShengBattery.cpp` 含 macOS `IOPMrootDomain` 分支和 SM8550 ADSP/GLINK。那些调用约定不能整文件搬过来。
- 16 KiB 页不改变 SBS 字宽，但 I2C / GENI 映射、时钟和 DMA 窗口必须按本板 16K 内核重做，不能复用 4K 板的假设。

### 4.4 社区移植

| 项目 | 电池路径 | 与 kebab 的关系 |
| --- | --- | --- |
| [GFander/UniXNU-kebab](https://github.com/GFander/UniXNU-kebab) | README 写明完整电池/热管理尚无可用验收 | 同板同 OS，无现成电池发布 |
| [UniXNU/UniXNU-sheng `ShengBattery.cpp`](https://github.com/UniXNU/UniXNU-sheng/blob/main/package/ShengBattery.cpp) | `IOPMPowerSource`，数据来自 ADSP PMIC GLINK `PMIC_RTR_ADSP_APPS` | 可参考发布属性与刷新状态机；传输层不能用。本仓库没有 ADSP/GLINK 栈 |
| [WQSQW/UniXNU-dby_w09 `DbyBattery.cpp`](https://github.com/WQSQW/UniXNU-dby_w09/blob/715814d07840c817317892d5a585f4a3e769e343/package/DbyBattery.cpp) | SM8250 平板，PM8150B gen4 FG + SMB5，SPMI 只读 | 同 SoC 不同板。kebab 主电量计是 I2C BQ28Z610，不能照搬 QG/SMB5 |
| [unixnu.com enuma 设备页](https://unixnu.com/zh/devices/enuma) | 记录 AppleSmartBattery 遥测已在该板验证 | 其它设备的实机结果不是 kebab 资格 |
| [UniXNU 电源移植指南](https://unixnu.com/zh/porting/power) | I2C 电量计板实现芯片协议；DSP 电池管理器板实现消息协议 | 官方方法：先定传输，再选参考 |

GFander 仓库检索未发现 kebab / SM8250 的电池发布实现。

---

## 5. 官方 UniXNU 对照

官方指南 [DSP、音频与电源驱动](https://unixnu.com/zh/porting/power) 第 4 节要求：

1. 先实现目标电量计读取或固件请求。
2. 分开保存有效读数与缺失/失败。
3. 用选定 XNU 的 `IOPMPowerSource` 发布。
4. 首次有效快照后再 `registerService()`，之后 `updateStatus()`。
5. 传输失败时把读数标为过期。
6. 与电量计或原厂读数比较，并验证插拔。

sheng 走 DSP 电池管理器。kebab 按指南属于“直接连接 I2C 电量计的板型”，应实现 BQ28Z610 协议。

可复用：

- `IOPMPowerSource` 属性集合、工作循环、单请求刷新、失败不发布假值
- 首次完整快照后再注册服务
- `native_battery_stats[]` 一类诊断槽的思路（若采用，须单独定义 kebab 布局，不冒充 sheng ABI）

必须保持板级：

- QUP SE16 / BQ28Z610 / 可选 SE5 MP2650 只读
- 时钟、pinctrl、电源轨
- 20H392 属性单位与匹配名
- 不引入 sheng 的充电认证、PD、ADSP 启动依赖

dby 的只读 SPMI 观察者纪律可以借鉴（先读后写、失败保持失败），但其 USID 2 QG/SMB5 寄存器路径不是 kebab 主路径。

---

## 6. 实施阶段

每一阶段都要分开记录：主机测试、Mac 原生构建、`boot_b` 实机。未完成前一阶段的进入条件，不得开始后一阶段的实机验收。

共同安全门（每阶段实机都适用）：确认设备、只动 `boot_b`、不格式化/重分区/覆盖 userdata、保留硬件 Root/nonce、既有 bank/systembag、加密 Data、原版 MACF/ACL/Sandbox、原 watchdog。同一时刻只有一个串口所有者。恢复路径需当前可配合。

### P0 清点与 ABI 锁定

**进入条件：** 本计划已合并或至少在工作分支可读；有合法 20H392 供体输入；不改内核行为。

**工作：**

1. 回读钉死 kernelcache 的电池相关 kext、依赖、匹配 provider。
2. 回读 20H392 `powerd` / SpringBoard 对 power source 名称、容量单位、充电键的要求。
3. 核对 `IOPMPowerSource` 在本移植已链接内核中的符号。
4. 收集 kebab vendor DT、SE16/SE5、BQ28Z610、MP2650、PM8150B 节点；列出仍未知的时钟/GPIO。
5. 确认本仓库仍无电池驱动，避免重复实现。
6. 锁定：百分比来源、充电判定、电流符号、失败时不发布的规则。

**主机：** 清单脚本只读；缺供体则记录未运行，不编造 kext 列表。  
**原生：** 本阶段可不构建。若构建，只证明现有内核仍含 `IOPMPowerSource` 符号。  
**实机：** 不做。

**完成：** 书面 ABI 锁，未知项列表，禁止事项列表。没有锁就进入 P1 实机。

### P1 只读电量计 / 充电器探测（仅串口证据）

**进入条件：** P0 完成；SE16 时钟与脚位有来源；恢复条件满足。

**拟改文件（实施阶段才动）：**

- 新的只读 I2C/GENI 客户端（可参考现有触摸 GENI，但 SE16 窗口是 `0x888000`，不是 `0xa94000`）
- BQ28Z610 SBS 只读解码
- 可选：SE5 上 MP2650 只读状态；PM8150B USB/Type-C 只读。全部禁止写充电 FET、禁止写 SMB5 配置
- `scripts/make-kebab-adt.py` 仅在需要时增加描述节点；未对照前不切换生产 ADT 工具
- 主机测试：解码、边界、NACK、短读、越界百分比

**主机：** 用手册向量做解码测试；错误字、0xFFFF、SOC>100、电压超量程必须拒绝。  
**原生：** Mac 上编进内核或独立对象，检查未解析符号、ADT 回读。  
**实机 `boot_b`：** 串口打印原始 SBS 字与换算值。连续两次读一致。拔插 USB 只观察，不写充电器。

**完成：** 串口上有真实 SOC/电压/电流。这 **不是** 电池 UI 完成。

### P2 发布真实 `IOPMPowerSource`

**进入条件：** P1 实机只读通过；P0 ABI 锁仍有效。

**拟改文件：**

- 板级 `IOPMPowerSource` 子类（建议放 `package/` 或与现有显示桥相同的板级归档方式，P0 选定）
- 启动点：首次完整有效快照后 `registerService()`，之后变化 `updateStatus()`
- 属性至少覆盖 P0 锁定的 20H392 必需键
- 读失败：不更新为 0% 或 100%；保持上次有效值并标记过期，或按 20H392 规则发布未知。具体策略 P0 锁定，禁止静默假值

**主机：** 快照到属性的映射测试；过期/失败路径；禁止常数百分比的变异测试。  
**原生：** 完整 native 链接；prelink 含 P0 决定的家族；回读确认没有误链 iOS 17 对象。  
**实机：** `ioreg` 或等价只读查询能看到电源对象及与串口一致的容量。`ioreg` 不够，留给 P3。

**完成：** 内核发布的是实测值。仍不能声称 UI 可用。

### P3 锁屏 / 状态栏百分比与充电图标（人工可见）

**进入条件：** P2 实机发布成功；原版 UI 能稳定显示。若显示迁移尚未达到可人工观察的 SpringBoard，本阶段阻塞。

**实机：**

1. 人工看见锁屏或状态栏百分比。
2. 同一时刻用第二种方法测量：P1 串口原始 SOC，或经授权的独立只读读取。两者一致（允许电量计 1% 量化误差，须事先写明）。
3. 插入电源后，充电图标或充电状态出现；拔出后消失。
4. 保存画面、串口、boot 哈希。进程存活或 `ioreg` 有节点都不算通过。

**完成：** 人眼可见的真实百分比。硬编码百分比为失败。

### P4 插拔过渡与过期数据

**进入条件：** P3 通过。

**实机：**

- 多次插拔，状态随之变化，无卡死在“充电中”或“100%”。
- 人为制造读失败（断开 I2C 仅在安全夹具上；实机可用停止刷新的诊断开关，但不得改硬件保护）。UI 不得继续显示过期百分比而不标未知/过期。具体 UI 表现以 20H392 原版行为为准。
- 原 300 s 安全回归仍通过。

**完成：** 过渡与失败行为真实。完整充电策略仍不在范围内。

---

## 7. 安全

- 先只读。P1–P3 禁止充电器 FET 实验，禁止写 MP2650 / SMB5 / RK826 配置，禁止开关充电。
- 禁止假满电、禁止固定百分比、禁止关闭热保护来“让读数好看”。
- 保留原 watchdog、MACF/ACL/Sandbox、加密 Data、Root/nonce、既有 bank/systembag。
- 未知 AKS 操作继续返回真实错误。
- 只动确认设备的 `boot_b`。禁止格式化、重分区、覆盖 userdata、重建密钥、降保护类。
- 不把 Linux 或 Android 的充电电流表写进 XNU。
- 失败保留现场，不自动重试写操作。本计划的探测阶段不应有写操作。

---

## 8. 验收

### 主机

- SBS 解码、字节序、有符号电流、SOC 0–100、电压/温度范围
- NACK、短读、忙、越界全部失败
- 过期与错误路径不产生 100% 或常数
- 变异测试必须因行为错误而失败，不能把编译失败当成拒绝成功

### 原生

- 驱动按 20H392 / 16K 编进本移植内核或板级归档
- prelink 含 P0 锁定的必需家族
- 原版组件哈希与 watchdog 映射不被电池改动破坏
- 不能只看 “Build Done”

### 实机

- 可见百分比与第二种测量方法一致
- 插拔后充电状态变化可见
- 仅有 `ioreg`、仅有串口、仅有服务注册，都不算 UI 通过
- 硬编码百分比为失败
- 同步记录 Root/nonce、Data、Sandbox、watchdog 回归窗口

---

## 9. 未决问题与阻塞

1. **20H392 供体电池 kext 清单未回读。** 本环境没有 kernelcache。
2. **20H392 容量单位未锁定。** `IOPMPowerSource` 头文件与用户态百分比字典可能不一致。
3. **服务匹配名未锁定。** `AppleSmartBattery` 还是任意 `IOPMPowerSource`，要以 20H392 `powerd` 为准。
4. **本机芯片身份未实测。** vendor DT 写 `bq27541` + `batt_bq28z610`，主线写 `bq28z610`。
5. **SMB5 角色冲突。** kebab vendor DT 打开 `pm8150b_charger`，Armbian 认为应保持关闭。P1 只读观察，不写。
6. **MP2650 寄存器图未纳入本计划。** 需要 Oplus 驱动或手册后再做只读状态。
7. **SE16 时钟/pinctrl 在 XNU 下未验证。** 当前只有触摸 SE13。
8. **显示 / SpringBoard 在本分支的人工可见性未在本计划中重新资格化。** STATUS 与 README/交接不一致。P3 依赖可见 UI。
9. **本机若仍无加密 Data 或停在维护态，实机电池 UI 验收不能开始。** 不得为验收重建 Data。
10. **第二种测量方法** 需要事先选定：同一次启动的串口原始 SOC，或独立只读工具。禁止用 UI 自己证明 UI。
11. **官方布局 DTS 未接管生产 ADT。** 新 I2C 节点先进入 `make-kebab-adt.py` 或经对照后再进 DTS。
12. **GFander / 本仓库都没有可复用的 kebab 电池发布代码。**

---

## 10. 本轮交付边界

本轮只增加计划与文档指针。不实现驱动，不改 prelink roots，不改 ADT 生产工具，不构建，不刷机。

后续实施从 P0 开始，仍按主机 → Mac 原生 → `boot_b` 的顺序，每层证据分开写。
