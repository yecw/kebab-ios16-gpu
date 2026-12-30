# kebab 充电与快充计划

日期：2026-12-30（Asia/Shanghai）。对象：`yecw/kebab-ios16-gpu`，基线 `orig-display-migration` @ `ac19788000534d6ae8686fbc83a27172eaa452cb`。

**本文件只做规划。** 没有实现充电器驱动，没有 Mac 原生构建，没有刷机，没有写充电器寄存器，没有碰手机。普通充电和 Warp / PD 快充都 **尚未资格化**。USB 串口仍在、充电器 IRQ、电池百分比计划、充电图标，都不能写成充电或快充可用。

历史资格原文（`docs/STATUS.md` 既有段落、`docs/qualification/`）保持不变。蓝牙继续延期。面板 120 Hz 仍未测量。

相关计划（他人所有，只交叉引用，不改那些分支）：

- 电池百分比与充电状态 UI：PR #3 / `cursor/plan-battery-display-f2da` 上的 `docs/BATTERY-DISPLAY-PLAN.md`。当前 `orig-display-migration` **没有** 这份文件。本计划不重写该 UI 计划。
- 音频、Wi-Fi、蓝牙、基带、音量 HUD 计划在其他分支。本任务不改那些分支。

---

## 1. 目标与非目标

### 目标

在 OnePlus 8T / kebab / SM8250 上，让钉死的 iOS 16.7.16（20H392）能够：

1. 检测到真实充电器接入。
2. 在热保护和电压/电流上限内给电池安全充电。
3. 报告真实充电状态：外部电源在位、是否正在充电、电压、电流。读失败保持失败。
4. 在普通充电已经安全之后，若本机硬件支持，再协商板上真实快充路径。

普通充电和快充是两道独立门：

| 门 | 含义 | 不能当成 |
| --- | --- | --- |
| 普通充电 | 检测到真实充电器，电池电流方向表明在充电，电压/电流有测量，拔出后停止 | USB 调试供电、串口还在、仅有充电图标 |
| 快充 | 在普通充电已安全后，协商本板真实快充路径，并单独给出电压/电流证据 | USB 调试线、5 V 普通充电、PD 9 V 试验、图标写着“快充” |

USB 调试电源 **不是** Warp / PD 快充。当前移植把手机当 CDC 设备；“串口还在”只说明 USB 设备控制器还活着。

### 非目标

- 用电池百分比 UI 代替充电功能。百分比显示属于电池计划，本计划不重写。
- 无线充电。公开规格写明 OnePlus 8T 无无线充电；除非后续本机资料证明有线圈，否则不做。
- 假充电图标、硬编码 `IsCharging=true`、固定电流。
- 把 sheng 的 PD / PPS / MiPPS 充电认证、`ShengChargeAuth.c`、Xiaomi SVID `0x2717` 或 ADSP 电池管理器拷到 kebab。
- 把 iOS 17 / 21H461 / sheng / fuxi 私有虚表或充电认证守护进程接到 20H392。
- 本轮实施驱动、写寄存器、改 userdata、提交固件 blob。
- OTG 对外供电、USB 主机完整产品化。公开资料里 MP2650 也做 OTG 5 V，但那是另一道门，且必须与充电互斥。

禁止：假充电状态、关热保护、猜寄存器写入、把失败改成成功、跳过初始化、屏蔽日志。

---

## 2. 当前代码盘点

以下结论来自 fetch 后的 `orig-display-migration` @ `ac19788`，不是历史口头状态。本轮检索了 `charg`、`battery`、`bq28`、`mp2650`、`smb5`、`warp`、`vooc`、`fuel gauge`、`IOPMPowerSource` 发布者。

### 2.1 本仓库已有、但不是充电器驱动的材料

| 能力 | 路径 | 现状 |
| --- | --- | --- |
| SPMI 只读探测 | `patches/xnu-8796-kebab/0108-kebab-spmi-readonly.patch` | 映射 arbiter，读 PM8150 PON |
| PON 重启原因 | `patches/xnu-8796-kebab/0114-kebab-pon-reason-write.patch` | 门控写 PON，不是充电 |
| 电源键 / 音量键 | `patches/xnu-8796-kebab/0139-kebab-keys.patch` | PM8150 PON + GPIO6/7 |
| SPMI 总线抽出 | `patches/xnu-8796-kebab/0176-kebab-spmi-bus-extract.patch` | 总线与客户端分离 |
| PMIC 客户端 | `patches/xnu-8796-kebab/0177-kebab-pmic-clients.patch` | 编进 `bsd/dev/kebab_spmi_pon.c`、`kebab_spmi_keys.c`、`kebab_spmi_power.c`、`kebab_rpmh.c`。只读 rail / RPMh，无充电 FET |
| SPMI IOKit 服务 | `patches/xnu-8796-kebab/0178-kebab-spmi-iokit-services.patch` | 既有 SPMI 服务，无充电器 nub |
| 只读 rail | `patches/xnu-8796-kebab/0122-kebab-spmi-power.patch` | `PWR?` 读触摸 rail，明确不写外设 |
| PMIC RTC | `patches/xnu-8796-kebab/0274-kebab-pmic-rtc-calendar-persistent-offset.patch`、`0611-kebab-rtc-sheng-counter-regress.patch` | 时间源，不是充电 |
| 原版 watchdog | `board.toml` prelink root `com.apple.driver.AppleARMWatchdogTimer`；`porting.toml` power 区 | 监控路径保留 |
| USB CDC-ACM 串口 | `patches/xnu-8796-kebab/0091-kebab-usb-cdc-acm.patch`、`0092-kebab-usb-console.patch`、`0165-kebab-usb-early-console.patch` | DWC3 设备模式，物理地址 `0x0a600000`。注释写明 bootloader 已把 DWC3 留在 device mode。这是调试串口，不是充电 |
| 触摸 I2C | `patches/xnu-8796-kebab/0119-kebab-touch-s3908.patch` | 仅 GENI SE13 / `i2c@a94000` / S3908 |
| 生产 ADT | `scripts/make-kebab-adt.py` | 有 `kebab-spmi`（`0x0c440000` 等）和触摸 `kebab-geni13`（`0xa94000`）。**没有** SE5 / SE16、充电器、电量计、Type-C、PD 节点 |
| 只读 TSENS 快照 | `patches/xnu-8796-kebab/0424-kebab-admit-fixed-hardware-snapshots-and-observe-TSENS24xx.patch` | GPU/平台温度观察，不是充电热策略 |
| XNU `IOPMPowerSource` 源 | Apple OSS XNU 8796 含该类 | 类在内核中，不等于已有充电发布者 |
| 历史 powerd | `docs/USERLAND-CRASHES-20261031.md` | 0378 后 trampoline 缺失不再出现；没有充电电流记录 |
| 组件清单 | `components.toml` 的 `QcomDwc3` | 面向 sheng / SM8550 / 24A446，含 “UCSI over the charger channel”。**没有**被 kebab 选为当前 USB 或充电驱动 |

`porting.toml` 的 `power` 区当前覆盖 PMIC RTC、SPMI、原版 watchdog，并写明未实测休眠或功耗。它没有记录充电或快充。

`board.toml` 当前 prelink roots 为 APFS、AMFI、压缩、watchdog、sandbox、FairPlay、IOTextEncryptionFamily、IOHIDFamily、IOHIDEventDriver、IOSurface、IOGPUFamily、IOMobileGraphicsFamily。`kernelcache_sha256 = "2ec297bac95bcba01046fd0148e97e7e5885c05a6c18827f39f534ba375c1221"`。**没有**电池或充电器 kext。

`scripts/standardization-run-20261029/a1c/after/bsd/dev/kebab_spmi_power.c` 写明本板 SPMI：PM8150 SID 0/1、PM8150B SID 2/3、PM8150L SID 4/5、PMK8002 SID 6/7。这是总线清单，不是充电器驱动。

当前分支没有 `dts/kebab.dts`。生产路径仍是 `scripts/make-kebab-adt.py`。

### 2.2 本仓库没有

在当前检出中：**没有充电器驱动、没有 MP2650 / RK826 / DA9313 / SMB5 客户端、没有 Type-C / PD / UCSI 栈、没有 Warp 协议、没有充电固件、没有 `IOPMPowerSource` 充电发布者、没有充电电流实机证据。**

`drivers/` 现有 `Adreno650`、`DarwinBoot`、`GopFramebuffer`、`KebabCPU`、`KebabEarlyConsole`。没有充电目录。`firmware/` 没有 `oplus_vooc_fw_rk826.bin` 一类快充固件。仓库不得提交这些 blob。

本环境没有 20H392 kernelcache 文件，因此 **尚未回读供体里实际有哪些电池 / USB / Type-C kext**。P0 必须补这一步。缺供体则记录未运行，不编造清单。

### 2.3 与电池计划的关系

电池计划（PR #3）的目标是锁屏 / 状态栏真实百分比和充电图标。它明确把完整充电策略、电流爬升、JEITA、VOOC / Warp、USB-PD / PPS、热节流排除在该 UI 目标之外。

本计划负责：

- 真实充电器检测
- 安全普通充电
- 真实充电电流 / 电压证据
- 普通充电安全之后的快充协商

交叉约束：

- 充电状态发布应复用电池计划锁定的 20H392 `IOPMPowerSource` 匹配名和单位，不另造一套假电源对象。
- 电池计划 P1 只读电量计，禁止写 MP2650 / SMB5 / RK826。本计划 P1 同样只读。
- 电池 UI 通过不等于充电通过。充电电流测到了也不等于百分比 UI 通过。
- 两份计划都要求先只读、失败保持失败。

### 2.4 文档冲突（验收时不得混用）

| 来源 | 写法 | 本计划采用 |
| --- | --- | --- |
| `docs/STATUS.md` 顶部 | 仍从 2026-12-27 P3.2 写起 | 资格化结论以 STATUS / 封存收据为准 |
| `README.md` / `HANDOFF-ORIG-DISPLAY-MIGRATION.md` | 声称原版显示栈、SpringBoard 进程存活、origdisp10dbg | 交接中的镜像与 `live.log` 不在本 Git 检出，标为未入库声称 |
| 充电 / 快充实机 | 无记录 | 未资格化 |
| 当前主线 | 原版显示 / SpringBoard 收尾仍未完成 | 本计划现在可写；实施默认排在显示收尾之后 |

---

## 3. 硬件路径

**不要把 kebab 当成“PM8150B SMB5 给单串电池充电”的普通 SM8250 MTP。** 公开板级资料指向 2 串电池、I2C 电量计和独立充电 / 快充芯片。下列地址来自引用源；本机尚未实测。本计划 **不编写** MP2650 或 SMB5 寄存器图。

### 3.1 官方规格（产品页，不是本机测量）

[OnePlus 8T 规格](https://www.oneplus.com/global/8t/specs)：

- 电池：4,500 mAh（2S1P，两颗 2,250 mAh，不可拆）
- Warp Charge 65（10V/6.5A）
- 接口：USB 3.1 GEN1 Type-C

[OnePlus 8T 发布稿](https://www.oneplus.com/global/press/press-release/ultra-fast-charging-ultra-smooth-scrolling-oneplus-launches-oneplus-8t-premium-smartphone-301152351) 写明双电芯串联、12 个温度传感器、适配器和线缆中的加密芯片。这些是厂商宣传，本移植尚未核对传感器清单或加密协议。

第三方评测（[GSMArena](https://www.gsmarena.com/oneplus_8t-review-2183p3.php)、[XDA](https://www.xda-developers.com/oneplus-8t-specifications-features-pricing-availability/)）写：随附 Warp Charge 65 适配器可对其他设备做最高约 45 W USB-PD；手机对第三方 PD 充电器大约到 27 W；无无线充电。这些数字 **不是** 本移植资格，P4 必须用本机电压/电流重测。

### 3.2 电量计（充电交叉核对需要，细节见电池计划）

LineageOS `android_kernel_oneplus_sm8250` `lineage-23.2` 的 kebab 设备树  
[`arch/arm64/boot/dts/vendor/oplus/kebab/kona-mtp.dtsi`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/arch/arm64/boot/dts/vendor/oplus/kebab/kona-mtp.dtsi)：

- `&qupv3_se16_i2c` 上有 `bq27541-battery@55`，`compatible = "oplus,bq27541-battery"`，`reg = <0x55>`，并带 `qcom,batt_bq28z610`。
- 同总线还有 `da9313-divider@68`、`rk826_fastcg@0a`。

主线 DTS 补丁（Frieder Hannenheim，linux-arm-msm，2026-12，[PATCH v7](https://lore.kernel.org/linux-arm-msm/) 系列 “Add OnePlus 8T”）把 OnePlus 8T 描述为 `&i2c16` 上的 `fuel-gauge@55`，`compatible = "ti,bq28z610"`。DTS 设计容量字段不是本机实测。

Armbian PR [#11752](https://github.com/armbian/build/pull/11752) 写明：kebab 是 2 串电池，电量计为 TI BQ28Z610，I2C16 地址 `0x55`。该 PR 在 Armbian 的 KB2001 上报告过一次读数，**不能替代本移植的实机资格**。

充电验收需要电量计提供包电压、有符号电流、温度。百分比 UI 仍由电池计划负责。

### 3.3 普通充电器：MP2650

同一份 kebab `kona-mtp.dtsi`：

- `&qupv3_se5_i2c` 上有 `mp2650-charger@5c`，`compatible = "oplus,mp2650-charger"`，`reg = <0x5c 0>`。
- OTG 使能脚写为 `pm8150_gpios 3`。
- SE5 时钟频率在该节点为 `400000`。

Oplus 驱动路径（Lineage 导入）：  
[`drivers/power/oplus/charger_ic/oplus_mp2650.c`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/drivers/power/oplus/charger_ic/oplus_mp2650.c)。  
**本计划不从该文件抄寄存器图。** P0 若要做只读状态，必须再引用该驱动或芯片手册，并先锁定只读偏移。

Armbian PR [#11753](https://github.com/armbian/build/pull/11753)（2026-12-14 合并）写明：OnePlus 8T 通过 I2C5 `0x5c` 的 MPS MP2650 给 2 串电池充电；同一芯片做 USB 主机 5 V；OTG 使能是 PM8150 GPIO3。该 PR 把充电限制在其自定的保守曲线，并明确 **不支持 Warp Charge 65W**。其 9 V PD 试验是社区 Linux 结果，不是本移植资格。Armbian 还写：MP2650 温度输入在该板上未接线，驱动改读电量计温度。这条接线结论待本机原理图或只读探测复核。

Device Info HW 的 KB2000 条目列出充电器节点名 `bq27541-battery mp2650-charger rk826-fastcg`：  
http://deviceinfohw.ru/devices/item.php?item=113850  
这是 Android 运行时节点名，不是本机 XNU 证据。

### 3.4 快充：RK826、DA9313、VOOC GPIO

同一份 kebab `kona-mtp.dtsi` 在 SE16 上：

- `rk826_fastcg@0a`，`compatible = "oplus,rk826-fastcg"`，`reg = <0x0a 0>`
- 带 `qcom,support_vooc_by_normal_charger_path`、VOOC 温度 / SOC 窗口、多档电流策略字段
- GPIO：`charging_switch1` = TLMM 82，`charging_switch1_ctr1` = TLMM 141，`charging_reset` = TLMM 10，`charging_clock` = TLMM 54，`charging_data` = TLMM 55，`vooc_asic_id` = TLMM 50
- `oplus,track-charge` 写 `track,wired_max_power = <65000>`、`track,voocphy_type = <4>`

这些 DT 电流/温度字段是厂商策略表，**不是** 本移植可以照抄进 XNU 的充电曲线。P4 之前禁止按这些字段写电流。

Lineage `sm8250-common` [`proprietary-files.txt`](https://github.com/LineageOS/android_device_oneplus_sm8250-common/blob/lineage-23.2/proprietary-files.txt) 为工程号 `19805` 列出 `odm/firmware/fastchg/19805/oplus_vooc_fw_rk826.bin`。固件 blob 不入库。本机是否仍是这块固件、哈希是什么，P0 只读盘点。

Oplus 快充驱动参考：  
[`drivers/power/oplus/vooc_ic/oplus_rk826.c`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/drivers/power/oplus/vooc_ic/oplus_rk826.c)、  
[`drivers/power/oplus/charger_ic/oplus_charge_pump.c`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/drivers/power/oplus/charger_ic/oplus_charge_pump.c)、  
[`drivers/power/oplus/charger_ic/oplus_da9313.c`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/drivers/power/oplus/charger_ic/oplus_da9313.c)。  
DA9313 在 DT 里叫 `divider`。它在 2 串通路里的精确分工（分压、电荷泵或旁路）**本计划标为未知**，实施前必须对照 Oplus 驱动和原理图，禁止猜。

Warp / VOOC 是 OnePlus 私有协议，通常依赖专用适配器、线缆和板上 MCU / 电荷泵。它与 USB-PD 不是同一条路径。P4 必须先确认本机实际走哪条，再谈协商。

### 3.5 PM8150B SMB5 角色有争议

kebab vendor DT：

- `&pm8150b_charger { status = "ok"; ...}`
- 带 SMB5 风格属性，例如 `qcom,usb-icl-ua`、`qcom,fcc-max-ua`、`qcom,qc3-disable`、`qcom,hvdcp-disable`
- `qcom,oplus-pps-usbpd-detection = <&pm8150b_pdphy>`
- ADC 通道包括 `usb_in_current`、`usb_in_voltage`、`usb_temp_adc`

LineageOS `pm8150b.dtsi`（同内核树）：PM8150B 在 SPMI USID 2；`qcom,qpnp-smb5` 默认 `status = "disabled"`；`qpnp,fg` / `qcom,fg-gen4` 默认 `status = "disabled"`。

Armbian PR #11752 的结论相反：应保持 `&pm8150b_charger` 关闭；PM8150B SMB5 是 1 串充电器，不是 8T 的 2 串充电通路；真正充电走 MP2650。

**本计划把 SMB5 角色列为未决问题。** P1 只允许只读观察 PM8150B USB / Type-C / PD PHY 状态，禁止写 SMB5 充电配置，禁止按 1 串浮充电压去编程 2 串电池。

### 3.6 USB-C / PD

- 产品接口是 USB Type-C。
- 当前 XNU 移植只做 DWC3 设备模式 CDC 串口，没有 Type-C 角色切换，没有 PD PHY 驱动，没有 UCSI。
- vendor DT 把 PPS / USB-PD 检测指向 `pm8150b_pdphy`。PD PHY 是否在本机 XNU 交接后仍可用，未知。
- 普通 USB 主机口给手机的 5 V，与 Warp 65 W、与第三方 PD，是不同电源合同。
- 第三方 PD 即使能充电，也要单独测电压/电流，不能写成 Warp 65。

### 3.7 I2C 控制器（来自 vendor `kona-qupv3.dtsi`）

| 总线 | 节点 | MMIO | 中断 | 时钟（DT） | 板上设备 |
| --- | --- | --- | --- | --- | --- |
| QUP SE5 | `i2c@994000` | `0x994000` / `0x4000` | GIC SPI 606 | `GCC_QUPV3_WRAP0_S5_CLK` | MP2650 `@0x5c` |
| QUP SE16 | `i2c@888000` | `0x888000` / `0x4000` | GIC SPI 584 | `GCC_QUPV3_WRAP2_S2_CLK` | BQ28Z610 `@0x55`、DA9313 `@0x68`、RK826 `@0x0a` |

来源：[19805 `kona-qupv3.dtsi`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/arch/arm64/boot/dts/vendor/19805/kona-qupv3.dtsi)。默认 `status = "disabled"`，由 kebab overlay 打开。

这些是 Linux DT 值。kebab 生产 ADT 目前只有触摸 SE13。P1 必须先证明 SE5 / SE16 时钟、pinctrl、电源轨在 XNU 下可访问，再读芯片。时钟投票、GPIO 脚、TLMM 配置以 kebab 自己的 vendor DT / 原理图为准，本计划不抄 MTP 默认脚。当前仓库没有 SE5 / SE16 客户端。

### 3.8 必须分开的量

| 量 | 含义 | 首选来源 | 不能当成 |
| --- | --- | --- | --- |
| USB 串口仍在 | CDC 设备还在枚举 | 当前 `kebab_usb` | 充电器类型、充电电流、快充 |
| 充电器在位 | 外部电源是否接入 | Type-C / PD PHY / 充电器只读状态；P0 锁定具体信号 | 电量百分比 |
| 普通充电 | 电池正在被安全电流充电 | 电量计电流符号 + 充电器只读状态 + 实测电压 | 仅“插着线” |
| 快充 | 本板真实快充合同已建立 | 单独的输入电压/电流、电荷泵或 Warp 状态 | 普通 5 V 充电、PD 图标 |
| 电压 / 电流 | 瞬时电气量 | 电量计与充电器只读 ADC / 寄存器 | SOC |
| 温度 | 充电热保护输入 | 电量计温度，以及 P0 锁定的板级传感器 | TSENS GPU 观察快照单独充当充电许可 |

电压掉到某阈值不等于停止充电成功。电流接近 0 不等于未插电。插着 USB 调试线时，外部供电状态必须单独测。

### 3.9 明确未知

- 本机 MP2650 / RK826 / DA9313 / BQ28Z610 芯片身份与固件版本
- SE5 / SE16 在当前 UEFI 交接后时钟与 pinctrl 是否仍可用
- MP2650 / RK826 / DA9313 / SMB5 只读状态寄存器（须引用驱动或手册，禁止臆造）
- PM8150B SMB5 在本机是否仍被 ABL / 固件保持某种充电状态
- Type-C / PD PHY 在当前启动链中的所有者
- Warp 适配器加密握手是否为 65 W 的必要条件
- DA9313 在本板的精确角色
- 12 个温度传感器的实际清单与可读路径
- 冷启动后充电器是停在芯片上电默认曲线，还是已被固件改过
- 本 SKU 电池设计容量（官方 4500 mAh、DT 有 4500 mAh 写法，未在本机核对）

---

## 4. iOS / 20H392 软件路径

### 4.1 原版充电 / 电源 UI 链路

原版 iPhone 上，用户看见的充电状态不是内核直接画出来的：

1. 板级电源对象以 `IOPMPowerSource` 发布 `ExternalConnected`、`ExternalChargeCapable`、`IsCharging`、`Voltage`、`Amperage`、容量等。
2. `powerd` 汇总 power source，经 `IOPSCopyPowerSourcesInfo` 一类接口提供给用户态。
3. SpringBoard 的电源控制器根据这些字典更新状态栏、锁屏充电图标。

XNU 8796.141.3 的 [`IOPMPowerSource.h`](https://raw.githubusercontent.com/apple-oss-distributions/xnu/xnu-8796.141.3/iokit/IOKit/pwr_mgt/IOPMPowerSource.h) 要求子类设置属性后调用 `updateStatus()`。头文件注释写 `CurrentCapacity` 单位是 mAh；Apple 用户态电源字典又常用百分比。P0 必须用 **钉死的 20H392** `powerd` / SpringBoard 核对单位和充电键，禁止按 macOS 或 iOS 17 习惯填写。

`IsCharging=true` 而电流测量不是充电，是失败。充电图标出现而没有电流证据，也是失败。

### 4.2 USB / Type-C

当前板级 USB 是内建 DWC3 CDC，不是原版 Apple USB 栈，也不是 `components.toml` 里面向 sheng 的 `QcomDwc3`。充电实施不得为了“看起来像在充电”去改现有串口路径，也不得把 sheng 的 UCSI / eUSB2 / PM8550B repeater 布局套到 SM8250。

iOS 供体 kernelcache 里实际的 USB、Type-C、Apple PMU 充电 kext 名称、依赖和是否出现在 20H392 中，**本计划写作时未回读**。P0 必须对钉死的 kernelcache 做只读清单。预期结论（待 P0 证实）：原版 Apple 充电 kext 匹配 Apple PMU / SMC，不能直接驱动 MP2650 或 RK826。kebab 需要板级充电器后端，再按 20H392 ABI 把真实状态交给 `IOPMPowerSource`。

### 4.3 供体 kext 与板级驱动

macOS 开源 `AppleSmartBatteryManager` 匹配 SMC 或 SMBus，kebab 没有这条路径。

P0 在 Mac 上必须完成：

1. 核对供体 kernelcache 哈希与 `board.toml` 一致。
2. 列出电池、USB、Type-C、电源相关 kext、Info.plist 匹配键、IOClass、依赖。
3. 回读 20H392 `powerd` / SpringBoard 对 `ExternalConnected`、`IsCharging`、`ExternalChargeCapable`、适配器信息的要求。
4. 确认哪些 20H392 入口是稳定 KPI，哪些是私有虚表。私有虚表只能按 20H392 供体测量。
5. 记录预链接这些 kext 是否会因缺少 Apple 硬件而 panic 或空转。

本 Ubuntu 环境没有 kernelcache。缺供体则记录未运行。

### 4.4 ABI 风险

- 钉死 20H392。禁止把 iOS 17、21H461、sheng、fuxi 当前树的私有 vtable / 结构尺寸 / 充电认证守护进程拷到本移植。
- 显示迁移已经证明：同一 selector 在 20H392 与其它参考上的参数个数可以不同。充电路径同样先回读 20H392 再写绑定。
- sheng 的 PD / PPS / MiPPS 认证、HMAC 电量计挑战、Xiaomi 适配器 SVID，是另一台设备的协议。kebab 的 Warp 适配器即使也有加密芯片，也不能复用 `ShengChargeAuth.c`。
- 16 KiB 页不改变 I2C 字宽，但 GENI 映射、时钟和 DMA 窗口必须按本板 16K 内核重做。
- 原版 sandbox / MACF 会限制 `powerd` 打开的用户客户端。不能为了显示充电而放宽策略。

### 4.5 与电池百分比计划的关系

电池计划 P2/P3 要把真实容量和充电状态发布到原版 UI。本计划 P3 要求充电状态来自真实充电器检测和真实电流，而不是 UI 自己宣布。

建议顺序（实施阶段）：

1. 电池计划与本计划共享 P0 ABI 锁和只读 I2C 前提。
2. 只读电量计 / 充电器观察可以共用 SE16 / SE5  bring-up，但写操作仍分开授权。
3. 普通充电电流证据属于本计划 P2。
4. 充电图标属于电池计划 P3，且必须与本计划的电流证据一致。

任一计划都不得把对方的未完成项写成自己已完成。

---

## 5. 官方 / 社区对照

| 来源 | 能用什么 | 不能用什么 |
| --- | --- | --- |
| [UniXNU 电源移植指南](https://unixnu.com/zh/porting/power) | 先定传输，再选参考；I2C 电量计板实现芯片协议；充电策略与测量发布分开 | 把 sheng 的 DSP 电池管理器当成 kebab 路径 |
| [UniXNU-sheng 充电说明](https://unixnu.com/porting/power) 与 [`ShengChargeAuth.c`](https://github.com/UniXNU/UniXNU-sheng) | 了解另一台设备如何把 PD/PPS 认证和测量发布分开 | Xiaomi 适配器认证、ADSP GLINK、140 W 合同、`smart_chg` 旁路 |
| [UniXNU USB 适配](https://unixnu.com/porting/usb) | 了解 Type-C / UCSI 在 UniXNU 上的位置 | sheng 的 SM8550 USB / PM8550B 布局 |
| [GFander/UniXNU-kebab](https://github.com/GFander/UniXNU-kebab) | README 写明完整电池/热管理尚无可用验收 | 同板同 OS，无现成充电发布 |
| [unixnu.com kebab 设备页](https://unixnu.com/devices/kebab) | 社区移植索引 | 该页当前记录仍是早期 bring-up，不是充电资格 |
| Lineage `android_kernel_oneplus_sm8250` | kebab DT、MP2650 / RK826 / DA9313 / BQ28Z610 节点、Oplus 驱动路径 | Android `power_supply` / Oplus 框架不能代替 20H392 ABI；DT 电流表不能直接写入 XNU |
| Lineage `sm8250-common` proprietary-files | 19805 使用 `oplus_vooc_fw_rk826.bin` | 专有 blob 不进本仓库 |
| Armbian PR #11752 / #11753 | 社区 Linux 对 2 串、BQ28Z610、MP2650、SMB5 应关闭的判断；保守充电与 9 V PD 试验记录 | 不是本移植 `boot_b` 资格；其电流上限不是本计划授权值 |
| 主线 kebab DTS v7 | BQ28Z610 与电池设计字段 | 该基础 DTS 尚未把 Warp 65 W 作为已上游功能 |
| dby 等 SM8250 平板 | 只读观察纪律 | 那些板走 PM8150B QG / SMB5，不是 kebab 主路径 |

对照用 URL：

- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/arch/arm64/boot/dts/vendor/oplus/kebab/kona-mtp.dtsi
- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/arch/arm64/boot/dts/vendor/oplus/kona-kebab-overlay.dts
- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/drivers/power/oplus/charger_ic/oplus_mp2650.c
- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/drivers/power/oplus/vooc_ic/oplus_rk826.c
- https://github.com/LineageOS/android_device_oneplus_sm8250-common/blob/lineage-23.2/proprietary-files.txt
- https://github.com/armbian/build/pull/11752
- https://github.com/armbian/build/pull/11753
- https://www.oneplus.com/global/8t/specs
- https://unixnu.com/zh/porting/power
- https://github.com/UniXNU/UniXNU-sheng
- https://github.com/GFander/UniXNU-kebab
- https://www.ti.com/lit/ds/symlink/bq28z610.pdf

---

## 6. 实施顺序

1. **现在**：只保留本计划。当前主线仍是 `orig-display-migration` 的原版显示和可观察 SpringBoard。`HANDOFF-ORIG-DISPLAY-MIGRATION.md` 与首页写明显示收尾、GPU 接入、背光和桌面确认仍未完成。本计划 **不** 把充电写成当前显示 P0。
2. **实施充电**：默认排在当前显示 / SpringBoard 收尾之后。若机主之后改优先级，以机主书面决定为准。
3. **先只读，后写入。** 任何充电器 FET、电流、电压、OTG、VOOC GPIO 写入，都必须在只读身份和热保护观察通过之后，并另有书面授权。
4. **先普通充电，后快充。** 不得从“USB 插上了”跳到“快充可用”。
5. **电池 UI 不是充电完成。** 充电图标计划可以并行存在，但不能代替电流测量。
6. 每一阶段都分开写：主机测试、Mac 原生构建、`boot_b` 实机。缺一层就停在那一层。

---

## 7. 分阶段计划

每一阶段都要分开记录：主机测试、Mac 原生构建、`boot_b` 实机。未完成前一阶段的进入条件，不得开始后一阶段的实机验收。

共同安全门（每阶段实机都适用）：确认设备、只动 `boot_b`、不格式化 / 重分区 / 覆盖 userdata、保留硬件 Root/nonce、既有 bank/systembag、加密 Data、原版 MACF/ACL/Sandbox、原 watchdog。同一时刻只有一个串口所有者。恢复路径需当前可配合。同一 Mac 构建树只留一个构建者。

### P0 盘点当前 16K 树、供体 ABI、板级充电资源

**进入条件：** 本计划已合并或机主同意按此执行；Mac 能读到钉死的 20H392 供体。本阶段不改内核行为，不刷充电镜像。

**工作：**

1. 再核对本树仍然没有充电器驱动、没有 SE5 / SE16 ADT、`porting.toml` power 仍只覆盖 RTC/SPMI/watchdog。
2. Mac 回读 20H392 kernelcache / System 中的电池、USB、Type-C、电源 kext 与 `powerd` 匹配规则。
3. 收集 kebab vendor DT、SE5 / SE16、MP2650、RK826、DA9313、BQ28Z610、PM8150B、PD PHY 节点；列出仍未知的时钟 / GPIO。
4. 只读列出本机 fastchg 固件名、大小、SHA-256。哈希可进资格 JSON；blob 留在本地，不提交。
5. 锁定：普通充电判定、快充分判、电流符号、失败时不发布假充电的规则。
6. 书面记录 SMB5 争议，P1 只读，不选边写硬件。

**主机：** 清单脚本只读；缺供体则记录未运行，不编造 kext 列表。  
**原生：** 本阶段可不构建。  
**实机：** 不做充电动作。若只读盘点固件，不得写充电器。

**完成：** 书面 ABI 锁，未知项列表，禁止事项列表。没有锁就进入 P1 实机。

### P1 只读充电器 / USB / 电量计观察

**进入条件：** P0 完成；SE5 / SE16 时钟与脚位有来源；恢复条件满足。显示主线不再被充电实验打断，或机主明确允许并行。

**拟改文件（实施阶段才动）：**

- 新的只读 I2C / GENI 客户端。SE5 窗口是 `0x994000`，SE16 是 `0x888000`，都不是触摸 `0xa94000`
- MP2650 / RK826 / DA9313 / BQ28Z610 只读身份与状态解码。寄存器偏移必须来自已引用驱动或手册
- 可选：PM8150B USB / Type-C / PD PHY 只读。全部禁止写充电 FET、禁止写 SMB5 配置、禁止拉 VOOC GPIO
- `scripts/make-kebab-adt.py` 仅在需要时增加描述节点；未对照前不切换生产 ADT 工具
- 主机测试：解码、边界、NACK、短读、越界电压/电流

**主机：** 错误字、NACK、短读必须拒绝。  
**原生：** Mac 上编进内核或独立对象，检查未解析符号、ADT 回读。  
**实机 `boot_b`：** 串口打印原始身份与状态字。连续两次读一致。拔插 USB **只观察**，不写充电器。记录当前 USB 调试供电下的电压/电流，并明确标注这不是快充。

**完成：** 串口上有真实充电器/电量计只读状态。这 **不是** 普通充电完成，更不是快充完成。

### P2 安全普通充电，必须有真实电流/电压证据

**进入条件：** P1 实机只读通过；热保护输入可读；充电上限有来源且低于或等于厂商安全范围；机主授权有界写入。

**工作：**

- 在已锁定的只读身份上，按引用驱动做最小普通充电使能。
- 第一次写入使用保守输入电流和充电电流。具体数字 P0/P2 书面锁定，禁止抄 Warp 6.5 A，禁止猜寄存器。
- 保持芯片或板级 watchdog / 热保护。禁止为了“充得上”关闭保护。
- 同步记录电量计包电压、有符号电流、温度，以及输入电压。
- 写后回读。回读失败则停止充电并保持失败。
- OTG 与充电互斥。本阶段不做 OTG。

**主机：** 状态机、限流、过温拒绝、写失败回读、禁止越权电流的变异测试。  
**原生：** 完整 native 链接；确认没有误链 iOS 17 / sheng 充电对象。  
**实机：** 插入已知普通充电器或 USB 电源后，电流方向表明在充电，电压在 2 串合理范围，温度未越限。拔出后电流回到放电或空闲。仅有图标、仅有 IRQ、仅有串口，都不算通过。

**完成：** 普通充电有测量证据。仍不能声称快充。

### P3 把真实充电状态发布到原版电源 UI

**进入条件：** P2 普通充电实机通过；P0 ABI 锁仍有效；电池计划若已发布 `IOPMPowerSource`，复用同一发布者，不注册第二个互相矛盾的电源对象。

**工作：**

- 用真实 `ExternalConnected` / `IsCharging` / `Voltage` / `Amperage` 更新 20H392 电源对象。
- 读失败：不把 `IsCharging` 留在 true，不发布假电流。
- 若原版 UI 当时仍不能稳定显示，本阶段停在阻塞，不得用串口状态代替 UI。UI 可见性验收与电池计划交叉，但不互相替代。

**主机：** 快照到属性的映射；过期/失败路径；禁止常数 `IsCharging` 的变异测试。  
**原生：** prelink 含 P0 决定的家族；原版组件哈希与 watchdog 映射不被破坏。  
**实机：** 插拔后 UI 或原版 power source 字典与电流测量一致。`ioreg` 有节点不够。充电图标单独出现、电流未测，不算通过。

**完成：** 原版电源路径看到的是实测充电状态。

### P4 快充协商，仅在普通充电已安全之后

**进入条件：** P2 与 P3 通过；P0 已确认本机快充硬件身份和固件哈希；热保护在快充电流下仍有效；机主再次授权。普通充电未通过则本阶段不得开始。

**工作：**

1. 先区分三条路径，禁止混称：
   - USB 调试 / 普通 5 V
   - 第三方 USB-PD
   - OnePlus Warp Charge 65（10 V / 6.5 A，需匹配适配器和线缆）
2. 若做 PD：先只读 PD PHY / Type-C 状态，再申请有上限的合同。Armbian 的 9 V / 2 A 只是社区参考，不是本计划默认授权。
3. 若做 Warp：需要 RK826 身份、VOOC GPIO、匹配固件、匹配适配器。固件加载失败就失败，不跳过认证去抬电流。
4. 快充期间持续看电量计电压/电流/温度。越限立即回到普通充电或停止。
5. 单独记录输入电压、输入电流、电池电流。没有这些测量，不得写“快充可用”。

**主机：** 协议状态机、超时、适配器拔出、错误适配器拒绝、过温退出。  
**原生：** 快充对象不引入 sheng 认证代码。  
**实机：** 使用与路径匹配的真实适配器。Warp 门必须看到接近该合同的电压/电流，而不是 5 V 调试供电。PD 门必须看到协商后的电压，并标明不是 Warp 65。

**完成：** 至少一条本板真实快充路径有电压/电流证据。未测的另一条保持未资格化。

### P5 热限制、拔出、故障恢复、冷启动

**进入条件：** P2 通过。若已做 P4，快充路径也要走同样的退出纪律。

**实机：**

- 充电中拔出，电流和 `IsCharging` 在约定时间内回到非充电。
- 过温或读温失败时停止或拒绝充电，不关闭热保护。
- 充电器 NACK、I2C 超时、回读失败时保持失败，不自动改电流去“恢复成功”。
- 冷启动后重新只读身份，再进入普通充电。不得假设上次寄存器还在。
- 原 300 s 安全回归仍通过。Root/nonce、Data、Sandbox、watchdog 保持。

**完成：** 退出与失败行为真实。无线充电、完整 JEITA 产品策略、休眠功耗仍可单列，但热保护不得缺席。

---

## 8. 安全

- 先只读。P1 禁止充电器 FET 实验，禁止写 MP2650 / SMB5 / RK826 / DA9313 配置，禁止开关充电，禁止拉 VOOC 时钟/数据脚做协议试验。
- P2 起的任何写入必须有来源、有上限、有回读、有失败停充。禁止不安全电流/电压，禁止关闭热保护，禁止猜寄存器。
- 禁止假充电状态、禁止固定电流、禁止把 USB 串口当成充电证明。
- 保留原 watchdog、MACF/ACL/Sandbox、加密 Data、Root/nonce、既有 bank/systembag。
- 未知 AKS 操作继续返回真实错误。
- 只动确认设备的 `boot_b`。禁止格式化、重分区、覆盖 userdata、重建密钥、降保护类。
- 不把 Linux 或 Android 的 Warp 电流表直接写进 XNU。
- 失败保留现场，不自动重试写操作。
- 不提交 IPSW、专有二进制、可刷固件、硬件密钥、keyblob、凭据或私人 Data。
- 2 串电池禁止按 1 串 SMB5 浮充电压编程。

---

## 9. 验收

### 主机

- 只读解码、字节序、有符号电流、电压/温度范围
- NACK、短读、忙、越界全部失败
- 过期与错误路径不产生假 `IsCharging` 或常数电流
- 限流与过温拒绝路径
- 变异测试必须因行为错误而失败，不能把编译失败当成拒绝成功

### 原生

- 驱动按 20H392 / 16K 编进本移植内核或板级归档
- prelink 含 P0 锁定的必需家族
- 原版组件哈希与 watchdog 映射不被充电改动破坏
- 不能只看 “Build Done”
- 确认没有链入 sheng / 21H461 / 24A446 充电对象

### 实机

- 真实充电器检测：插上已知电源后，只读状态与物理插拔一致
- 真实充电电流：普通充电门必须测到充电方向电流和合理电压
- 真实拔出：拔出后停止充电
- 快充另测电压/电流。充电图标不够
- USB 串口仍在不够
- 充电器 IRQ 不够
- 电池百分比计划不够
- 同步记录 Root/nonce、Data、Sandbox、watchdog 回归窗口

每阶段资格记录写明镜像哈希、设备槽位、时间窗口、失败项。历史资格原文不改写成充电证据。

---

## 10. 未决问题与阻塞

1. **当前主线仍是原版显示 / SpringBoard 收尾。** 充电实施默认让路。
2. **20H392 供体电池 / USB / Type-C kext 清单未回读。** 本环境没有 kernelcache。
3. **20H392 充电键与容量单位未锁定。**
4. **本机芯片身份未实测。** vendor DT 写 MP2650 / RK826 / DA9313 / `bq27541` + `batt_bq28z610`。
5. **SMB5 角色冲突。** kebab vendor DT 打开 `pm8150b_charger`，Armbian 认为应保持关闭。P1 只读观察，不写。
6. **MP2650 / RK826 / DA9313 / SMB5 寄存器图未纳入本计划。** 需要驱动或手册后再做只读状态。
7. **SE5 / SE16 时钟与 pinctrl 在 XNU 下未验证。** 当前只有触摸 SE13。
8. **Warp 65 W 的适配器认证、线缆和固件哈希未盘点。**
9. **DA9313 精确角色未知。**
10. **Type-C / PD PHY 所有者未知。** 当前 USB 只是 DWC3 CDC 设备。
11. **显示 / SpringBoard 人工可见性未在本计划中重新资格化。** P3 UI 交叉验收依赖可见 UI。
12. **本机若仍无加密 Data 或停在维护态，实机充电验收不能开始。** 不得为验收重建 Data。
13. **官方布局 DTS 未接管生产 ADT。** 新 I2C 节点先进入 `make-kebab-adt.py` 或经对照后再进 DTS。
14. **GFander / 本仓库都没有可复用的 kebab 充电发布代码。**
15. **电池计划仍在 PR #3，尚未合入本基线。** 实施时要重新读取当时的 ABI 锁，不把本文件的交叉引用当成电池 UI 已完成。

---

## 本轮交付边界

本轮只增加计划与文档指针。不实现驱动，不改 prelink roots，不改 ADT 生产工具，不构建，不刷机，不写充电器寄存器。

`porting.toml` 的 power 区继续把 RTC / SPMI / watchdog 标为既有范围，并注明充电计划存在但充电 / 快充未资格化。不把 power 完成条件改成充电完成。

后续实施从 P0 开始，仍按主机 → Mac 原生 → `boot_b` 的顺序，每层证据分开写。
