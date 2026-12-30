# kebab 蓝牙功能详细计划

日期：2026-12-30（Asia/Shanghai）。对象仓库：`yecw/kebab-ios16-gpu`，基线分支 `orig-display-migration`，HEAD `ac19788000534d6ae8686fbc83a27172eaa452cb`。

本文件是实施计划，不是资格收据。本轮只写计划：未实现驱动，未做 Mac 原生构建，未刷机，未碰手机。蓝牙控制器无线功能当前仍不可用。

`AGENTS.md` 规定蓝牙延期到物理可用 SpringBoard 之后。所有者本轮要求制定详细计划并上传 Git，该顺序保持不变。计划可以现在写完；驱动实现、控制器上电、固件下载和 `boot_b` 验收，都要等物理可用 SpringBoard 资格成立，或所有者另行改口。当前 16K 原版显示栈迁移、SpringBoard 进程存活、swap 计数，都不能当作跳过该门禁的理由。

---

## 1. 目标与非目标

### 1.1 目标

让原版 iOS 16.7.16 / 20H392 蓝牙栈在 kebab 上真正工作：

1. 按本机硬件路径给 Hastings / QCA6390 控制器上电、复位并保持电源所有权。
2. 读取真实 ROM 版本，下载与该版本匹配的固件和 NVM。
3. 用真实蓝牙地址把 HCI 交给原版栈。
4. 完成真实扫描、连接和载荷传输。
5. 冷启动后仍能恢复，错误路径保持真实失败。

完成定义以第 9 节验收为准。`bluetoothd` 存活、IOService 注册、UART 内部回环、固件文件可读、日志变少，都只是前置或旁证。

### 1.2 非目标

- Wi-Fi、蜂窝网络。WLAN 共存只在蓝牙电源/复位时序需要时读取共享状态，不在本计划实现 Wi-Fi。
- 把蓝牙音频当作第一里程碑。A2DP / HFP 要等基础 HCI、扫描、连接和至少一种非音频载荷通过后再单独立项。
- 把 UART 内部回环、SE6 时钟可读、Command DB 别名或 SMEM 板型读取写成蓝牙可用。
- 把 Android HAL、LineageOS 用户态或 iPadOS 27 / iOS 17 私有虚表直接接到 20H392。
- 生成蓝牙地址、发布占位服务、删除 `bluetoothd` 的“本机无蓝牙”退出检查，或把真实 HCI 失败改写成成功。
- 本轮实现任何驱动、预链接新 kext、提交固件 blob，或改 `boot_b`。

---

## 2. 当前证据分层

必须把 **历史 4K 前置收据** 和 **当前 16K `orig-display-migration` 未复验状态** 分开。历史结论保持原文，不改写 `docs/qualification/` 旧收据。当前 16K 分支尚未重新资格化这些蓝牙前置条件，不能把 4K / 历史蓝牙证据继承为当前 16K 资格。

### 2.1 当前 16K 状态（本轮源码核对）

| 项 | 当前事实 | 证据类 |
| --- | --- | --- |
| 基线 | `orig-display-migration` @ `ac19788000534d6ae8686fbc83a27172eaa452cb` | Git |
| 补丁清单 | `patches/xnu/series` 仍列入历史蓝牙补丁 `0292`–`0314`（固件只读加载、SE6 后端、UART 回环、Command DB、SMEM/TCSR） | 源码 |
| 预链接 | `board.toml` 的 20H392 roots 含 APFS、AMFI、watchdog、Sandbox、FairPlay、HID、IOSurface、IOGPUFamily、IOMobileGraphicsFamily；**没有**蓝牙 kext | 源码 |
| `porting.toml` | 本计划同时增加 `bluetooth` 区域，状态保持 `planned`，不声称已实现 | 源码 |
| 组件目录 | `components.toml` 收录 UniXNU `QcaBluetooth`，`os_abi` 为 `ipados-27.0.1-24A446`，`verified_devices = ["sheng"]`。当前 kebab `board.toml` **未** include 该组件 | 源码 |
| 16K 实机蓝牙 | 本分支没有 0398–0424 同级的 16K 蓝牙复验收据 | 缺口 |
| 无线功能 | 不可用 | 与 `docs/STATUS.md` 历史表及 `docs/BLUETOOTH-DEFERRED-20261031.md` 一致 |
| 显示 / SpringBoard | README / 交接声称原版显示栈已跑通、SpringBoard 进程存活；后段帧与人工可用桌面仍待确认。`docs/STATUS.md` 历史表仍写“尚未显示可用 SpringBoard”。无论哪边，都不构成蓝牙开工许可 | 文档冲突本身也说明门禁未关闭 |

当前 16K 内核若仍按 `patches/xnu/series` 回放，历史 `kebab_bluetooth.c` / 固件读取器 / UART 诊断 **可能仍编进内核**。这只说明源码还在，不证明 16K 页、当前 ADT、当前 UFS 布局或当前启动路径上这些前置仍然成立。P0 必须重新盘点。

### 2.2 历史 4K 前置：已证明什么

下列全部是 **2026-10-31 前后 4K 历史资格**，不是当前 16K 资格。

| 版本 | 已证明 | 明确未证明 | 路径 |
| --- | --- | --- | --- |
| 0387 | 原版 20H392 `bluetoothd` SHA-256 `8b7c0a0bea51544db82269d7f2775ab7996b8740927283428c4753e032df3a8f` 因本地地址全零走 `_errx` / `No bluetooth on this device.` 退出。当时内核没有蓝牙 HCI 传输 | 控制器、地址、扫描 | `docs/BLUETOOTH-BRINGUP-20261031.md`、`docs/qualification/0387/README.md` |
| 0396 / 0397 / 0398 | 只读读取 `bluetooth_b` 中 `htbtfw20.tlv` 205836 字节 SHA-256 `e4d3d107db0e5e76b4d4ee14961c35bdeeb3533f316c6ed23546ea120eaad286`，`htnv20.bin` 5815 字节 SHA-256 `ad187a1d94c60cb39fd7bb30e1ddbb0c5dffbebc4e61f474dab21d482644eb1b`。公开消费接口重复读取哈希一致 | 未下载到控制器；未核 ROM；`controller_download=false`，`bluetooth_functional=false` | `docs/BLUETOOTH-FIRMWARE-20261031.md`、`docs/qualification/0398/README.md`、`docs/qualification/0398/BLUETOOTH-FIRMWARE-ACCEPTED-0398.json`、`docs/qualification/0398/0396-btfw-qualified.json` |
| 0402 / 0403 / 0404 | SE6 时钟投票、GENI 协议 2（UART）、微码修订 3、真实 FIFO 参数。`GENI_FW_REVISION` 是 **SoC GENI 微码**，不是 QCA ROM | 未给控制器上电，未发 HCI | `docs/BLUETOOTH-SE6-CLOCK-20261031.md`、`docs/qualification/0404/README.md`、`docs/qualification/0404/BLUETOOTH-SE6-CLOCK-ACCEPTED-0404.json`、`docs/qualification/0404/0402-bt-clock-qualified.json` |
| 0414 / 0415 | 内部 UART 每次 9 组、1225 字节 TX/RX 逐字节比较；重复调用与完整重启通过；GPIO 与 BT_EN 保持原值 | **不是**控制器 HCI 数据；无外部线速测量；无长驻 IRQ | `docs/BLUETOOTH-UART-20261031.md`、`docs/qualification/0415/README.md`、`docs/qualification/0415/BLUETOOTH-UART-ACCEPTED-0415.json`、`docs/qualification/0415/0414-bt-uart-qualified.json` |
| 0421 / 0422 | Command DB：`smpa5=0x40100`、`smpa6=0x40200`、`smpc8=0x40400`；每项两个完整等价别名，冲突仍拒绝 | 无 RPMh 投票，无 PMIC 回读，无电源持有 | `docs/BLUETOOTH-POWER-DISCOVERY-20261031.md`、`docs/qualification/0422/README.md`、`docs/qualification/0422/BLUETOOTH-POWER-DISCOVERY-ACCEPTED-0422.json` |
| 0423 / 0424 | SMEM v12、OCDT v1、project/dtsi 均 19805、记录 100 字节；TCSR3 获取/释放成功；GPIO/GCC 前后快照一致 | 无 PMIC / GPIO / 固件写入；`board_specific_rail_binding_qualified=false`；`bluetooth_functional=false` | `docs/qualification/0424/README.md`、`docs/qualification/0424/BLUETOOTH-BOARD-ACCEPTED-0424.json`、`docs/qualification/0424/bluetooth-19805-dtbo-profile.json`、`docs/qualification/0424/0423-bt-board-qualified.json` |

延期边界与恢复入口：`docs/BLUETOOTH-DEFERRED-20261031.md`。Lineage 对照：`docs/BLUETOOTH-LINEAGE-COMPARISON-20261031.md`。`docs/STATUS.md` 历史表蓝牙行仍指向该延期文档。

### 2.3 历史已明确未证明、当前 16K 仍全部未做

- 有所有权、可与其他消费者共享聚合的 RPMh 票据，以及真实 PMIC 回读。
- GPIO21 复位、GPIO124 输入、GPIO16–19 外部 UART / CTS / RTS 复用。
- 真实控制器 ROM 版本。
- 按 ROM 选择匹配的 Hastings 固件 / NVM，并完成下载。
- 真实蓝牙地址（控制器或本机 persist；禁止生成）。
- IBS 休眠 / 唤醒。
- 原版 20H392 HCI / IOKit / `bluetoothd` 接通。
- 真实扫描、连接、载荷、冷启动、错误恢复。

`docs/qualification/0424/bluetooth-19805-dtbo-profile.json` 在 0424 当时仍写 `selected_on_this_phone_entry_unknown: true`。随后 0423/0424 用 SMEM 把本机 project/dtsi 定为 19805，从而匹配 DTBO entry 2。该匹配属于历史 4K 板型资格，16K 仍须重读 SMEM。

---

## 3. 硬件路径

只记录已有出处的引脚、地址和电源轨。没有出处的标为未知。LineageOS 只作硬件参考，Android HAL 不替代 iOS 接口。

固定内核参考：

- 仓库：[LineageOS/android_kernel_oneplus_sm8250](https://github.com/LineageOS/android_kernel_oneplus_sm8250/tree/98a7970af93b7e01ee77156e7fa0eb7e059a57f0)
- 提交：`98a7970af93b7e01ee77156e7fa0eb7e059a57f0`

### 3.1 控制器与板型

| 项 | 值 | 出处 | 16K 状态 |
| --- | --- | --- | --- |
| SoC | SM8250 / kona | 本仓库 `board.toml` | 当前板级 |
| 板型 | project/dtsi 19805 | 历史 0423/0424 SMEM item 135 | 须重读 |
| DT 兼容 | `qca,qca6390` | kebab overlay `kona-mtp.dtsi` | 静态参考 |
| 固件族 | Hastings 2.0 文件名 `htbtfw20.tlv` / `htnv20.bin` | 历史 0398 实读；HAL 线索见 bring-up 文档 | 须按真实 ROM 再选，禁止凭文件名直接加载 |
| 禁止套用 | 通用 `btqca` 的其他芯片文件分支；sheng 的 `hmtbtfw20.tlv` / WCN7850；gts7xlwifi 的 BT_EN GPIO76 | `docs/BLUETOOTH-LINEAGE-COMPARISON-20261031.md`；[UniXNU 蓝牙适配](https://unixnu.com/porting/bluetooth)；[gts7xlwifi](https://unixnu.com/devices/gts7xlwifi) | 不得发明其他芯片固件名 |

加载器还登记了 `htbtxm.tlv` / `htnv20xm.bin`（`patches/xnu-8796-kebab/0292-kebab-readonly-bluetooth-firmware-loader.patch`）。0398 公开收据只绑定了 `htbtfw20.tlv` 与 `htnv20.bin`。XM 变体是否存在、是否匹配本机 ROM，当前未知。

### 3.2 UART

| 项 | 值 | 出处 |
| --- | --- | --- |
| 引擎 | QUP0 / wrap0 SE6 四线 UART | `docs/qualification/0398/bluetooth-uart-static-contract.json` |
| MMIO | `0x998000` / `0x4000` | 同上；Lineage `kona-qupv3.dtsi` 节点 `qcom,qup_uart@998000` |
| 中断 | GIC SPI 607，另有 `&tlmm 19` 唤醒 | Lineage `kona-qupv3.dtsi` |
| CTS / RTS / TX / RX | GPIO16 / 17 / 18 / 19，功能 `qup6` | 静态合同；`kona-pinctrl.dtsi` 的 `qupv3_se6_*` |
| 默认脚 | sleep 时 GPIO 功能；active 时 CTS+RX、RTS、TX 切到 `qup6` | `kona-pinctrl.dtsi` |
| 唤醒字节 | `0xFD`（与 IBS WAKE_IND 相同值，但是否等于完整 IBS 仍待控制器路径证明） | `kona-qupv3.dtsi` `qcom,wakeup-byte` |
| NORTH tile | TLMM `0x0f900000`，NORTH 偏移 `0x900000` | `0298` 补丁与静态合同 |
| GCC SE6 投票 | GCC 基址 `0x00100000`，投票寄存器偏移 `0x52008` bit16 | `0298` / 静态合同 |
| 历史内部 UART 速率 | 名义 115200 / 8N1，SE6 子 RCG 临时 7.3728 MHz | `docs/BLUETOOTH-UART-20261031.md` |
| 工作速率 | 未知。历史回环不是 HCI 工作速率。gts7xlwifi 记录 QCA6390 在 3 Mbaud，那是另一台设备的 iPadOS 观察，不能直接写成 kebab 参数 | 标未知 |

SE6 与触摸 SE13 不是同一引擎。历史 0387 已记录当时 `KebabGeniBus` 接的是触摸 I2C。

### 3.3 GPIO

| 信号 | GPIO | 方向 / 用途 | 出处 | 未知 |
| --- | --- | --- | --- | --- |
| UART CTS | 16 | 输入，active 时 `qup6` | 静态合同、pinctrl | 16K 实机电平未读 |
| UART RTS | 17 | 输出 | 同上 | 同上 |
| UART TX | 18 | 输出 | 同上 | 同上 |
| UART RX | 19 | 输入，兼 DTS 唤醒脚 | 同上 | 唤醒 IRQ 未资格 |
| BT_EN / reset | 21 | 输出；sleep 默认低、下拉 | kebab overlay；`bt_en_sleep` | 历史上 0400 读到低；16K 未重读 |
| SW_CTRL | 124 | **输入状态**，不是电源使能 | kebab overlay；Lineage 对照文档 | 16K 未读 |
| WL_EN | 20 | 通用 `kona-mtp.dtsi` 写 `qca,wl-reset-gpio = <&tlmm 20 0>` | 通用 MTP DTS | kebab overlay 与 0424 DTBO 摘录未列出该属性。上电前必须从本机 DTBO / 实机再确认，禁止猜 |

GPIO124 是输入。Lineage `bluetooth-power.c` 在 BT_EN 拉高后把它配成输入并读取；SW_CTRL 为低时走调试脚分支。不得把 GPIO124 当输出电源脚。

### 3.4 电源轨

19805 / kebab overlay 使用：

| 功能 | 轨 | 电压 | 出处 |
| --- | --- | --- | --- |
| AON | `pm8150_s6` | 950000 µV | kebab overlay；0424 DTBO entry 2；`docs/BLUETOOTH-DEFERRED-20261031.md` |
| DIG | `pm8150_s6` | 950000 µV | 同上。AON 与 DIG 共用 S6，必须合并票据 |
| RFA1 | `pm8150_s5` | 1900000–2040000 µV | 同上 |
| RFA2 | `pm8150a_s8` | 1350000 µV | 同上 |
| ASD | 19805 节点无 supply 引用 | DTBO 仍留电压/电流属性 | **不能**因此给 `ldoa16` / `pm8150_l16` 投票 |

不要使用：

- DTBO entry 0/1 的 `pm8009_s2` DIG 与 ASD（那是 19821/19855、19811，不是 19805）。
- 通用 `kona-mtp.dtsi` 里 MTP 节点的 `pm8009_s2` / `pm8150_l16`。
- 按 PMIC SID 猜测 RPMh 加速器地址。地址必须来自本机 Command DB。

WLAN 节点 `&wlan` 在 kebab overlay 同样引用 `pm8150_s6` 950000 µV。S6 是共享轨。蓝牙后端必须聚合请求，保留其他消费者的投票，不能把“物理上已经有电”写成 HiOS 已持有票据。

历史 Command DB 地址（4K 实读，16K 须重查）：

- `smpa5` → `0x00040100`（pm8150_s5）
- `smpa6` → `0x00040200`（pm8150_s6）
- `smpc8` → `0x00040400`（pm8150a_s8）

RPMh：历史发现使用 APPS RSC drv-2，窗口 `0x18220000`。TCS0 留有 bootloader CLK 类请求，不能当可用通道。现有板级代码把 TCS1 窗口交给 `kebab_rpmh.c`。蓝牙投票必须与现有 TCS1 使用者串行化，并做完成 / 回收 / 错误隔离。PMIC 寄存器地址必须由原始资料验证。

### 3.5 SMEM、TCSR、IBS

| 项 | 值 | 出处 |
| --- | --- | --- |
| SMEM | PA `0x80900000`，大小 `0x200000`，item 135 | `0314` 补丁；0423/0424 |
| TCSR mutex | PA `0x01f40000`，大小 `0x4000`，lock3 偏移 `0x3000` | `0314` |
| 历史身份 | SMEM `000c0000`，OCDT v1，project 19805，记录 100 字节 | `docs/qualification/0424/0423-bt-board-qualified.json` |
| IBS | HAL 线索：WAKE_IND `0xFD`，WAKE_ACK `0xFC`，SLEEP_IND `0xFE` | `docs/BLUETOOTH-BRINGUP-20261031.md`、Lineage 对照 |

IBS 必须做成独立于 H4 载荷的状态机，带 TX/RX 时钟持有、超时和复位恢复。只实现裸 H4 不够。

### 3.6 固件、NVM、地址来源

| 输入 | 历史事实 | 发布约束 |
| --- | --- | --- |
| 分区 | 槽 b 的 `bluetooth_b`，UFS LU4，1 MiB；内部是逻辑 64 MiB FAT16 前缀 | 只读；不格式化、不写分区 |
| 文件哈希 | 见第 2.2 节 0398 | 公开仓只保留哈希与长度，不提交 blob |
| 选择规则 | 先读真实 ROM，再选匹配 patch/NVM | 文件存在不等于已下载或已运行 |
| 地址 | 历史未读。HAL 线索指向 persist 记录；`bluetoothd` 需要非零 `local-mac-address` | 禁止生成地址，禁止复用 iPhone 地址，禁止把地址写入公开日志 |
| persist | `/mnt/vendor/persist/bluetooth/.bt_nv.bin` 只是 Android 线索 | 只读核对本机记录，不覆盖 persist |

Lineage 用户态线索（只帮助理解层次）：`/dev/ttyHS0`、`/dev/btpower`。OTA `lineage-24.0-20261016-nightly-kebab-signed.zip` SHA-256 `e8d823da5208712379a29e913dbfde65a202162637dfdf2ef7c7c57b8c2bf975`，vendor SHA-256 `f17cfaa173f95e22d806dc31db1e4dc11930e9c931b9151b8ee05c7ffab745f4`。见 `docs/qualification/0389/bluetooth-reference-inputs.json`。0389 当时 `bluetooth_b` 尚未读取；0398 才完成只读加载。以较新收据为准，旧文保留历史。

---

## 4. iOS / 20H392 软件路径

### 4.1 原版栈如何发现控制器

历史 0387 / bring-up 已核对固定 20H392 `bluetoothd`：

- 查询名为 `bluetooth` 或 `marconi-bt` 的服务。
- 读取 `local-mac-address`。
- 检查蓝牙串口。
- 6 字节本地地址全零则 `No bluetooth on this device.` 并退出。

社区对 Apple UART 传输的描述（**不是**本机 20H392 供体回读）：服务上的 `transport-encoding`（UART 常记为 3），以及内核控制 `com.apple.uart.sk.bluetooth`。这些名字必须在所有者合法持有的 20H392 kernelcache / `bluetoothd` / dyld cache 上重新定位。禁止把 iOS 16.5、iPadOS 27 或 sheng 的调用约定直接写进 20H392。

原版扫描、配对、密钥、BLE 与配置文件属于 `bluetoothd` 与设置界面。板级代码只负责电源、UART、固件、真实地址和把 HCI 字节交给原版栈。

### 4.2 必须预链接的供体组件

当前 `board.toml` roots 没有蓝牙 kext。实施前必须对钉死的 20H392 kernelcache（`board.toml` 记录 `kernelcache_sha256 = "2ec297bac95bcba01046fd0148e97e7e5885c05a6c18827f39f534ba375c1221"`）做只读清单：

1. 列出实际存在的 Bluetooth / UART / Skywalk 相关 identifier、类名、依赖。
2. 只把 **该供体里真实存在、且 20H392 `bluetoothd` 会匹配** 的 kext 加入 prelink。
3. 缺哪个就记缺口，不从 iOS 17 / 27 供体借 kext。

在供体回读完成前，计划不预先填写一份“必须预链接”的 identifier 清单。历史显示迁移已经证明：抄错 ABI 会直接打坏原版调用约定。

### 4.3 20H392 ABI 风险

- 匹配钉死的 20H392，不匹配 iOS 17 / 16.5 / iPadOS 27。
- 禁止把 sheng `QcaBluetooth` 的 `bluetooth_target = "ios27"`、BlueTool 替换、`QcaBTType0.dylib`、或 24A446 `bluetoothd` 补丁搬到 20H392。
- `components.toml` 中的 `QcaBluetooth` 绑定 `ipados-27.0.1-24A446` 与 WCN7850。它可以提供 GENI / H4 / IBS 的结构参考，其用户态适配器不是 kebab 20H392 接口。
- gts7xlwifi 记录：原版栈对 QCA6390 发出芯片不支持的 HCI 命令后，需要针对 **该机当时的 OS** 做 `bluetoothd` 修补才让设置页可打开。kebab 若遇到同类失败，必须先保存 20H392 真实 HCI 轨迹，再单独审计 20H392 调用点。禁止预先改 `bluetoothd`，禁止伪造 HCI 完成事件来“让开关变亮”。
- 配对密钥依赖 keychain。本仓库仍保留 factory 无口令与既有 bank/systembag 边界；keychain 失败必须保持真实失败，不重建密钥、不降保护类。

### 4.4 板级 UART / HCI 驱动如何发布给原版栈

实施时的发布顺序必须是：

1. 控制器已上电，ROM 已读，匹配固件已下载，真实地址已取得。任一步失败则停止，不发布服务。
2. 按 20H392 供体回读结果发布原版栈查找的节点：至少包括历史已证实的服务名 `bluetooth` / `marconi-bt` 与非零 `local-mac-address`。`transport-encoding`、`/chosen/mac-address-bluetooth0`、UART.SK 控制名，一律以 20H392 回读为准。
3. HCI 字节走真实 SE6，经 H4 + IBS，进入原版 `bluetoothd` 打开的传输端点。
4. 不注册假控制器，不在 ROM 未读时发布地址，不把内部回环字节当成 HCI。

建议实现落点（实施阶段再改代码，本轮不动）：

- 继续以现有 `bsd/dev/kebab_bluetooth.c`、`kebab_bt_uart.c`、固件读取器为 4K 历史起点，先做 16K 盘点，再决定是修补还是按 20H392 重写传输。
- 电源后端独立于触摸 rail 白名单。
- 主机测试继续放 `scripts/tests/run-bt-*.py`，新阶段新增 HCI / 固件边界 / IBS 测试。
- 新补丁进入 `patches/xnu-8796-kebab/` 并写入 `patches/xnu/series`，保持有序回放。

---

## 5. 官方与社区对照

| 来源 | 可借鉴 | 不可照搬 |
| --- | --- | --- |
| [UniXNU 蓝牙适配](https://unixnu.com/porting/bluetooth) | 先齐中断/DMA/电源，再跑控制器初始化，再用 UART 把 H4 交给 Apple `bluetoothd`；验收看设置页、配对、重启回连 | 页面绑定 sheng WCN7850、GPIO76–81、`0x898000`、3.2 Mbaud、`hmtbtfw20.tlv`、`bluetooth_target = "ios27"` |
| [UniXNU/QcaBluetooth](https://github.com/UniXNU/QcaBluetooth) | GENI UART、H4、IBS、与 `bluetoothd` 的内核管道分层 | 设备是 sheng / iPadOS 27；组件 ABI 不是 20H392 |
| [gts7xlwifi 蓝牙页](https://unixnu.com/devices/gts7xlwifi) | 同族 QCA6390、SE6、GPIO16–19、`htbtfw20.tlv` / `htnv20.bin`；记录了原版栈与 QCA 命令集不合时的真实失败 | BT_EN 是 GPIO76 不是 21；OS 不是 20H392；页面同时写了设置页可打开与“HCI 尚未进入 iPadOS”，不能当 kebab 资格 |
| 本仓库历史蓝牙文档 | 第 2 节所列路径 | 全部是 4K 历史，16K 须重检 |
| Lineage `98a7970` | `kona-mtp.dtsi`（kebab overlay）、`kona-qupv3.dtsi`、`kona-pinctrl.dtsi`、`bluetooth-power.c`、`hci_qca.c`、`cmd-db.c`、`rpmh-regulator.c` | GPL 代码不直接拷进现有驱动；Android HAL 不是 iOS ABI；通用 `btqca` 无本机 Hastings 选择分支 |
| Lineage HAL `bt_vendor_qcom.c` | Hastings 文件选择层次 | 与本机已提取 QTI HAL 不一定相同；HIDL 不是 iOS 接口 |

电源参考顺序（Lineage `bluetooth-power.c`，只作时序事实，实施时要按本机回读重证）：申请电源与可选时钟 → BT_EN 拉低约 50 ms → 若 WLAN reset 有效且为低，再处理共享放电等待 → BT_EN 拉高约 50 ms → SW_CTRL 改为输入并读取。不能省略共享 WLAN 时序，也不能在 WLAN GPIO 未确认时猜测 GPIO20。

---

## 6. 顺序与门禁

```
现在：只维护本计划与文档指针
        │
        ▼
物理可用 SpringBoard 资格成立
（人工可见 UI / 点击 / 返回；进程存活与启动 logo 帧不够）
        │
        ▼
P0 盘点 16K 树
        │
        ▼
P1 在当前 16K 上重做电源/时钟/UART 前置
        │
        ▼
P2 复位、ROM、匹配固件/NVM
        │
        ▼
P3 原版 HCI 接通
        │
        ▼
P4 设置开关、扫描、配对/连接、载荷
        │
        ▼
P5 冷启动、错误恢复、禁止假成功
```

规则：

- 本计划现在就可以合并。
- 实现仍排在物理可用 SpringBoard 之后，除非所有者以后明确改口。
- 当前 16K 显示迁移进展不是跳过该门禁的理由。
- 每一阶段都分开记录：源码/主机测试、Mac 原生构建、`boot_b` 实机。
- 不得从 UART 回环直接跳到“蓝牙已工作”。

设备测试只使用已确认设备与 `boot_b`。不重格式化、不重分区、不覆盖 userdata。单 Mac 构建树、单串口所有者。刷写前按 `docs/DEVELOPMENT.md` 复核恢复路径。

---

## 7. 分阶段计划

下列文件名是实施时的建议落点。本轮不创建驱动代码。

### P0 — 盘点当前 16K 树与历史蓝牙补丁

**进入条件。** 本计划已合并。物理可用 SpringBoard 仍未成立时，本阶段只允许主机/源码盘点，不允许上电或刷机。

**工作。**

- 按 `patches/xnu/series` 回放，确认 `0292`–`0314` 是否仍生成 `kebab_bluetooth.c`、`kebab_bt_uart.c`、`kebab_board.c` 与 USB 诊断命令。
- 对照 16K 页、当前 UFS / GPT、当前 ADT，列出与 4K 历史的差异。
- 确认 `board.toml` 仍未预链接蓝牙 kext。
- 只读列出 20H392 供体中的蓝牙相关组件（私有输入，不入库）。
- 不改内核行为。

**主机测试。** 现有 `scripts/tests/run-bt-firmware.py`、`run-bt-hardware.py`、`run-bt-uart.py`、`run-bt-power.py`、`run-bt-board.py` 在回放树上重跑。旧夹具绑定的是历史生产片段，通过只说明主机模型，不说明 16K 实机。

**Mac 原生检查。** 本阶段可不构建。若已有当前 orig-display 原生产物，只核对其是否仍包含蓝牙诊断符号，不把符号存在写成资格。

**`boot_b` 验收。** 不做。

**完成定义。** 形成 16K 盘点记录：哪些历史补丁仍在、哪些接口已漂移、供体蓝牙 kext 清单、明确“尚未 16K 复验”。

### P1 — 在当前 16K 上重做电源 / 时钟 / UART 前置

**进入条件。** 物理可用 SpringBoard 已资格化。P0 完成。原安全基线可回归。

**工作。**

- 重读 SMEM 19805、Command DB 三条轨、SE6 时钟与 GENI 协议 2。
- 实现有所有权的 RPMh 票据：S6 合并 AON/DIG/WLAN 共享请求；S5、S8 分轨；PMIC 回读。不碰 TCS0，与现有 TCS1 使用者串行。
- 重做内部 UART 回环，只作为 P1 出口，不升级为 HCI。
- 失败保持隔离，不重试写坏现场。

**主机测试。** Command DB 冲突拒绝、等价别名合并、TCS0 拒绝、共享 S6 引用计数、UART 帧边界、panic 上下文拒绝。夹具必须标明硬件替身。

**Mac 原生检查。** 完整 native 链接；20H392 ABI / HID / 存储审计保持；prelink 仍匹配当前显示栈。

**`boot_b` 验收。** 仅确认设备。重现：SMEM 身份、Command DB 地址、SE6 协议 2、内部 UART 比较、PMIC 回读与票据持有/释放。GPIO 在本阶段仍应保持可解释；若开始外部脚，必须单独记录。原 Root/nonce、bank/systembag、加密 Data、MACF/ACL/Sandbox、watchdog 回归。

**完成定义。** 16K 上重新取得与 0404 / 0415 / 0422 / 0424 同级的前置证据，外加真实电源票据与 PMIC 回读。内部回环通过仍写 `bluetooth_functional=false`。

### P2 — 控制器复位、ROM、固件 / NVM 下载

**进入条件。** P1 通过。WLAN 共享 GPIO / 轨已按本机资料确认。

**工作。**

- 按已核实顺序操作 GPIO21、GPIO16–19 复用、GPIO124 输入。
- 外部 UART 上读取真实 ROM / 版本。
- 16K 上重新只读 `bluetooth_b`，核对 0398 哈希；ROM 匹配后再下载。
- 下载后再次读取版本，确认 patch 已运行。
- 只读取得真实地址。失败则停止，不发布地址。

**主机测试。** 固件长度/哈希/TLV 边界；错误 ROM 拒绝下载；短包、超时、半下载隔离；地址全零拒绝发布。

**Mac 原生检查。** 下载路径编进 native；不把 blob 打进公开 Git。

**`boot_b` 验收。** 保存 ROM 原始回复、下载结果、下载后版本、地址来源类别（控制器或 persist），公开材料继续脱敏。UART 回环日志不能代替本阶段。

**完成定义。** 控制器在跑匹配固件，地址来自本机真实来源。仍无扫描。

### P3 — 原版 HCI 接通

**进入条件。** P2 通过。20H392 供体 HCI 接口已回读。

**工作。**

- 实现 H4 与 IBS。
- 按第 4.4 节向原版栈发布节点与传输。
- 让原版 `bluetoothd` 自己完成 HCI Reset / 读版本 / 读地址。不代替它伪造事件。
- 若原版栈因 QCA 不支持的命令退出，保存轨迹，进入单独 ABI 审计，不在本阶段改用户态凑成功。

**主机测试。** H4 重组、超长/截断拒绝、IBS 状态转换、睡眠中 TX 拒绝或唤醒后再发、传输端点生命周期。

**Mac 原生检查。** 预链接清单与供体 identifier 一致；无 iOS 17 虚表。

**`boot_b` 验收。** 原版 `bluetoothd` 不再因“全零地址 / 无设备”立即退出，并且 HCI 轨迹显示真实控制器回复。进程存活不够。`ioreg` 出现服务不够。

**完成定义。** 原版栈与真实控制器之间有双向 HCI。设置页能否打开留给 P4。

### P4 — 设置开关、扫描、配对 / 连接、载荷

**进入条件。** P3 通过。有一台真实对端设备。人工可操作已确认的可用界面。

**工作。**

- 设置中打开蓝牙。
- BLE 扫描列出真实附近设备。
- 配对或连接一台真实设备。
- 至少一种非音频载荷：建议 GATT 读写。经典蓝牙发现 / 连接可并列记录。
- 音频单独立项。

**主机测试。** 本阶段以实机为主；主机继续守 HCI / 权限失败路径。

**Mac 原生检查。** 与 P3 相同的 ABI / prelink 回读。

**`boot_b` 验收。** 保存扫描列表、连接对象、载荷字节或对端确认、设置页实际状态。对端可以是所有者指定的真实配件，不把模拟器当射频。

**完成定义。** 真实扫描列表 + 真实连接 + 真实载荷。缺一项则本阶段未完成。

### P5 — 冷启动、错误恢复、禁止假成功

**进入条件。** P4 通过。

**工作。**

- 完整冷启动后再扫描 / 回连。
- 开关蓝牙、对端离开、UART 超时、下载失败、电源回读失败，均保持真实错误并可再次进入已知状态。
- 回归 Root/nonce、bank/systembag、加密 Data、MACF/ACL/Sandbox、watchdog。

**主机测试。** 失败注入：超时、坏 CRC/短帧、电源回读不符、重复初始化拒绝。

**Mac 原生检查。** 最终 native 哈希与源清单绑定。

**`boot_b` 验收。** 冷启动记录、一次受控错误恢复、安全回归。不把“这次没 panic”写成恢复成功。

**完成定义。** 第 9 节全部实机项通过。此前 `bluetooth_functional` 保持 false。

---

## 8. 安全

- 只动已确认设备的 `boot_b`。不格式化、不重分区、不覆盖 userdata、不写 `bluetooth_b`、不覆盖 persist。
- 保留硬件 Root/nonce、既有 class bank/systembag、加密 Data、原版 MACF/ACL/Sandbox、原 watchdog。
- 不把真实失败改成成功，不关日志，不跳过初始化，不重建密钥，不降保护类。
- 不按猜测投票稳压器。地址来自 Command DB，回读来自 PMIC。
- 不碰 bootloader 使用的 TCS0。与现有 TCS1 使用者串行，完成与回收必须可证明。
- 不发布假蓝牙地址，不假装固件下载成功。
- 不把 4K 历史蓝牙收据继承为 16K 资格。
- 不复制 iOS 17 / sheng 私有虚表到 20H392。
- 公开仓不提交 IPSW、专有二进制、可刷固件、硬件密钥、keyblob、凭据、私人 Data、蓝牙固件 blob、设备地址或原始私有日志。
- 历史 `docs/qualification/0398`、`0404`、`0415`、`0422`、`0424` 原文不改。

---

## 9. 验收

三层分开写。任何一层通过都不能代替另一层。

### 9.1 主机

- GPT / FAT / LFN 解析与损坏拒绝。
- 固件长度、哈希、TLV 边界；错误 ROM 不得进入下载。
- UART / H4 / IBS 组帧与超时。
- Command DB 冲突、TCS0 拒绝、共享轨引用计数。
- 失败路径：全零地址、下载中断、HCI 超时、重复初始化。
- 行为变异必须实际编译并因行为错误失败。

### 9.2 原生

- 完整 Mac native 构建与源清单。
- 20H392 供体 ABI、prelink 回读、无重复类名。
- 蓝牙相关 kext 仅来自该 20H392 供体。
- 原 HID / 存储 / FairPlay 重定位审计不被蓝牙改动破坏。

### 9.3 实机

必须同时具备：

1. 真实扫描列表。
2. 真实连接。
3. 真实载荷。
4. 冷启动后仍能工作。
5. 错误恢复保持真实失败语义。
6. 原安全与加密 Data 回归。

下列各项单独都不够：`ioreg` 出现 `bluetooth`、`bluetoothd` 存活、UART 回环、ROM 字符串、固件哈希匹配、设置页图标不再灰色。

---

## 10. 开放问题与阻塞

| 项 | 状态 | 关闭它需要的证据 |
| --- | --- | --- |
| 物理可用 SpringBoard | 阻塞实现 | 人工可见 UI、点击、返回的独立资格。进程存活不够 |
| 当前 16K 复验 | 未做 | P0 盘点 + P1 在 16K 上重做前置 |
| 公开仓无固件 blob | 有意为之 | 实施时从本机 `bluetooth_b` 只读加载，不把 blob 提交 Git |
| ROM 未读 | 历史与当前均未读 | P2 外部 UART 上的真实版本回复 |
| HCI 未接通 | 未做 | P3 原版栈与控制器的双向 HCI 轨迹 |
| 20H392 蓝牙 kext / 传输 ABI | 未回读 | 供体 kernelcache 与 `bluetoothd` 只读审计 |
| 真实地址 | 未读 | 控制器或 persist 只读记录，公开材料脱敏 |
| GPIO20 / WL_EN | kebab overlay 未列出 | 本机 DTBO 或实机只读确认 |
| 工作波特率 | 未知 | 控制器路径上的实测，不沿用 115200 回环或他机 3 Mbaud |
| IBS 与 DTS 唤醒字节 | 仅有 HAL / DTS 线索 | 控制器睡眠唤醒实测 |
| S6 与 WLAN 共享 | 资料显示共享 | 16K 上的票据聚合与回读 |
| TCS1 当前持有者 | 历史代码使用 TCS1 | P1 前重新审计现有 RPMh 用户 |
| keychain / 配对密钥 | 仓库仍有 factory / SEP 边界 | 配对失败时保持真实 keychain 错误 |
| QCA 与原版 HCI 命令集 | 他机曾失败 | 20H392 实机轨迹；需要改用户态时另开审计 |
| 音频 | 非目标 | P4 之后单独立项 |
| 当前显示交接声称 | 未全部入库 | 不把 README 的 SpringBoard 存活写成可用桌面，更不写成蓝牙可开工 |

---

## 11. 本轮未做的事

- 未实现驱动，未改补丁，未改 `board.toml` prelink roots。
- 未做主机蓝牙测试重跑以外的构建；本轮也未重跑那些历史主机测试。
- 未做 Mac 原生构建。
- 未刷 `boot_b`，未碰手机。
- 未把历史 4K 蓝牙前置写成当前 16K 资格。
- 未宣称蓝牙可用。
