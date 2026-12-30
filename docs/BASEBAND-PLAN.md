# kebab 基带 / 蜂窝功能计划

日期：2026-12-30（Asia/Shanghai）。基线：`orig-display-migration` @ `ac19788`。
本文件只写计划。**蜂窝仍未资格化。** 本轮没有实现驱动，没有 Mac 构建，没有刷机，
没有碰手机，没有读写 modem / persist / EFS / NV 分区。

当前主线仍是原版显示 / SpringBoard 收尾，见
[`HANDOFF-ORIG-DISPLAY-MIGRATION.md`](../HANDOFF-ORIG-DISPLAY-MIGRATION.md)
与 [`README.md`](../README.md)。蜂窝实施排在显示 P0 之后，除非所有者另行改序。

## 1. 目标与非目标

### 目标

原版 iOS 16.7.16（20H392）在 kebab 上启动本机 modem，挂上原版基带栈，在有真实
SIM 时读到真实卡状态，注册到真实网络，并按后续阶段分别通过真实通话 / 短信或
分组数据检查。

第一里程碑必须诚实：**modem 启动 + 原版基带挂接**，然后才谈电话 UI。
`CommCenter` 存活、`AppleBaseband` 注册、或出现名为 `pdp_ip*` 的接口，都不算
蜂窝可用。

### 非目标

- 用 Wi-Fi 冒充蜂窝。
- 伪造信号格、运营商名、IMEI、ICCID、IMSI 或注册状态。
- 改写 IMEI / EFS / NV / persist。
- 解锁、运营商绕过、改基带身份。
- 把 Android RIL / ModemManager 用户态搬进 iOS。
- 把 UniXNU `QcomBaseband` 的 21H461 / SC7180 / coachz 板级文件直接拷到 20H392 kebab。
- 本轮实现驱动、打包 modem 固件、或改 GPT。

## 2. 当前代码清点

以下结论来自本轮对 `orig-display-migration` 的只读核对。树内**没有** kebab
基带驱动，**没有** modem 启动路径，**没有** 蜂窝 prelink。

### 2.1 树内已有、但不是蜂窝资格

| 路径 | 实际内容 | 边界 |
| --- | --- | --- |
| [`components.toml`](../components.toml) `QcomBaseband` | 官方目录项。仓库 `https://github.com/UniXNU/QcomBaseband.git`，revision `dd0199cf3300764ed52b23f4a47761f91fab21a2`。功能写 Qualcomm baseband IOKit bridge、QMUX/QRTR、IPA v4.2。硬件写 Qualcomm QMI over QRTR、SC7180 IPA v4.2 reference。`os_abi` 为 `ipados-17.7.11-21H461 AppleBaseband IOUserClient`。`verified_devices = []`。源文件是 `coachz_*`。 | 目录项，不是 kebab 20H392 资格，也不是已移植。 |
| [`board.toml`](../board.toml) `[components] include` | 只有 `XnuPrelink`、`DarwinBoot`。 | 未选中 `QcomBaseband`。 |
| [`board.toml`](../board.toml) prelink `roots` | APFS、AMFI、zlib、watchdog、sandbox、FairPlay、IOTextEncryption、HID、IOSurface、IOGPUFamily、IOMobileGraphicsFamily。 | 没有 `AppleBaseband*`、`CoreTelephony` 相关 kext。 |
| [`porting.toml`](../porting.toml) `area id = "network"` | `status = "planned"`。findings：现有记录未验收 Wi-Fi 或蜂窝。completion：实机联网和双向数据。 | 保持 planned。 |
| [`scripts/make-kebab-adt.py`](../scripts/make-kebab-adt.py) | 生产 ADT：GIC、timer、UFS、SPMI、GENI13 触摸、可选 iPhone `/product`。 | 没有 PCIe、MHI、IPA、modem、SIM、`/baseband` 节点。 |
| [`configs/d22ap-product.json`](../configs/d22ap-product.json) | iPhone X / D22AP 产品属性，含 `"baseband-chipset": "mav17"`。 | 这是供体 iPhone 身份，不是 kebab SDX55 证明。 |
| [`drivers/DarwinBoot/DarwinBootPkg/Driver/LoaderInputs.h`](../drivers/DarwinBoot/DarwinBootPkg/Driver/LoaderInputs.h) `DarwinFdtUnusedPil` | 解析固件 FDT 的 `mpss_region` / `mpss_dsm_region` 等保留内存。仅当 `mpss_region` 为 disabled 时，才把部分 modem 保留区当作可释放内存。 | 内存窗口处理，不是 modem 启动。 |
| [`drivers/DarwinBoot/DarwinBootPkg/Driver/DarwinBoot.c`](../drivers/DarwinBoot/DarwinBootPkg/Driver/DarwinBoot.c) | `outside-unused-pil=1` 时调用上述解析。 | 不加载 modem 固件，不碰 PCIe/MHI。 |
| [`docs/STORAGE-PLAN.md`](STORAGE-PLAN.md) | Qualcomm 启动链、boot/recovery、modem、persist 仍承担本机固件职责。当前方案只使用现有 userdata，不搬其他 GPT 分区。 | 计划不得把 modem/EFS/NV 当开发暂存盘。 |
| [`docs/OFFLINE-SETUP-0536.md`](OFFLINE-SETUP-0536.md) | 写明 Wi-Fi/蜂窝尚未实现。 | 历史边界，不是当前可用证明。 |
| [`firmware/`](../firmware/) | 仅 KFLG 日志环与 RPMh 探针。 | 没有 modem 固件打包。 |
| [`drivers/`](../drivers/) | `KebabCPU`、`KebabEarlyConsole`、`DarwinBoot`、`GopFramebuffer`、`Adreno650`。 | 没有 `drivers/QcomBaseband`，也没有 PCIe/MHI/IPA 驱动。 |
| [`.gitmodules`](../.gitmodules) | 只有 `KebabCPU`、`KebabEarlyConsole`。 | `QcomBaseband` 未作为子模块接入。 |
| 本仓库 | 无 `proprietary-files.txt`。 | 后续若引用外部 modem 固件，只记录来源与目标路径，不把固件提交进 Git。 |

`feeds.toml` / `unixnu.lock` 钉的是 XNU 8796、sm8250 SoC 源和主机工具，没有基带组件 pin。

### 2.2 明确缺失

- kebab 板级 modem 电源 / 复位 / GPIO / PCIe2 / MHI 驱动。
- Sahara 固件装载，或任何已证明适用于本机的 PIL/MBA/MSA 路径。
- QRTR 传输、QMI 客户端、EFS/TFTP 服务（只读策略下的实现）。
- IPA 或 MHI `IP_HW0` 数据通路。
- 20H392 `AppleBaseband*` 预链接与 ABI 审计。
- 蜂窝 ADT / `/product` 与 launchd CommCenter 选择条件。
- Apple `.bbfw` 与 Qualcomm modem 镜像的分离打包记录。
- 主机 QMI/QRTR/Sahara 解析测试。
- 任何 boot_b 蜂窝实机证据。

本轮工作区没有 20H392 kernelcache，因此**没有**回读供体 kext 清单、UserClient
selector 或实例大小。这些必须在 P0 用钉死的
`kernelcache_sha256 = 2ec297bac95bcba01046fd0148e97e7e5885c05a6c18827f39f534ba375c1221`
（见 [`board.toml`](../board.toml)）重新审计，不能用 21H461 或公开 iOS 18
entitlement 表代替。

## 3. 硬件 / 固件路径

只记录有来源的事实。本机 iOS 端口**尚未**实测这些节点。未知项单独标出。
公开日志里的 IMEI、ICCID、IMSI、NV 内容一律不写入本仓库。

### 3.1 Modem 代际与连接方式

公开 kebab / SM8250 资料指向**外挂、无闪存的 Snapdragon X55 / SDX55M**，经
**PCIe2 + MHI** 连接，不是把固件装进 AP 共享内存的集成 MPSS。

| 事实 | 来源 |
| --- | --- |
| kebab 板级 overlay 为 `kona MTP 19805 20809` | [LineageOS `kona-kebab-overlay.dts`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/arch/arm64/boot/dts/vendor/oplus/kona-kebab-overlay.dts) |
| `mdm0` 的 `compatible = "qcom,ext-sdx55m"`；GPIO：mdm2ap errfatal/status = tlmm 1/3，ap2mdm status/errfatal = tlmm 56/57；`mdm-link-info = "0306_02.01.00"` | Lineage 导入的 [`kona.dtsi` @ `02b8e7d`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/02b8e7d03034e3f8835a413e808bd1aa6e5c7b45/arch/arm64/boot/dts/vendor/qcom/kona.dtsi) |
| MHI 挂在 `&pcie2_rp`，`esoc-0 = <&mdm0>`，`mhi,max-channels = <111>`；通道含 SAHARA、DIAG、EFS、QMI0/QMI1、IPCR、IP_HW0 | 同提交 [`19805/kona-mhi.dtsi`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/02b8e7d03034e3f8835a413e808bd1aa6e5c7b45/arch/arm64/boot/dts/vendor/19805/kona-mhi.dtsi) |
| QRTR 走 MHI `IPCR`，`qcom,net-id = <3>` | 同上 |
| PCIe2：`qcom,pcie@1c10000`，`GCC_PCIE_MDM_CLKREF_EN`，`perst` GPIO 85 | 同内核树 `19805/kona-pcie.dtsi`（后被 Lineage 清理提交改写路径，内容仍作硬件参考） |
| 8T modem 为独立 SDX55M，冷启动无固件，需 Sahara 装载 | [RidgeOS 记录](https://vsych.com/ridgeos-x55-modem/)；[kebab Linux modem 笔记](https://github.com/matsta10/oneplus-8t-kebab-linux/blob/main/docs/modem.md) |
| kebab DTS 有 `oplus_sim_detect`，`Hw,sim_det = "modem_det"` | [kebab `kona-mtp.dtsi`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/arch/arm64/boot/dts/vendor/oplus/kebab/kona-mtp.dtsi) |

因此：**不能**把 UniXNU 基带指南里的集成 modem 清单（MBA/MPSS、SMEM/SMP2P、
GLINK/QRTR、rmtfs）直接当成 kebab 启动顺序。指南原文也写了：经 PCIe/MHI 到达的
modem 需要对应的板级传输。见
[UniXNU baseband 指南](https://unixnu.com/porting/baseband)。

### 3.2 传输、IPA、rmtfs

| 项 | 公开资料结论 | 对本计划的含义 |
| --- | --- | --- |
| 控制面 | MHI 通道：SAHARA 装载，QMI0/QMI1，IPCR 承载 QRTR | 先证明 PCIe/MHI，再谈 QMI。 |
| GLINK | 上述 `kona.dtsi` 的 GLINK 边是 npu / lpass / dsps / cdsp / spss，**没有** modem GLINK 边 | 不要从 coachz 的 GLINK/QRTR 假设起步。 |
| IPA | 同 `kona.dtsi`：`qcom,ipa@1e00000`，`qcom,ipa-hw-ver = <17>`，注释为 **IPAv4.5**；并有 `qcom,ipa-mpm` 对接 MHI doorbell | **禁止**把 QcomBaseband 的 SC7180 IPA v4.2 表拷到 kebab。 |
| 数据面（Android） | MHI `IP_HW0` / `rmnet_mhi`；IPA 可做卸载 | 第一期数据可以先走 MHI 软件路径；IPA 是后续加速，不是 modem 启动前提。RidgeOS 记录在未上 IPA 时已能 ping。 |
| rmtfs | kebab Linux 笔记写明：共享内存 modem 才用 rmtfs；PCIe SDX55 用 QRTR 上的 TFTP，并自行托管 EFS | 不要先实现 rmtfs 再假装 modem 已起来。EFS 托管必须只读或写到主机导出目录，禁止写分区。 |
| BAM | 集成 MPSS 常见路径；本机公开 DTS 走 MHI | 标为未证实，不作为第一实现。 |

### 3.3 分区

[`docs/STORAGE-PLAN.md`](STORAGE-PLAN.md) 已规定：modem、persist 仍承担固件职责，
当前方案不搬 GPT。公开分区名只作只读发现清单，**本树没有枚举本机 GPT**：

- 固件：`modem_a` / `modem_b`（Lineage 固件更新列表含 `modem`）
- 备份 / NV 相关公开名：`persist`、`persist_bkp`、`mdm1m9kefs1/2/3`、`mdm1m9kefsc`、`mdmddr`、`mdm_oem_stanvbk`、`mdm_oem_dycnvbk`、`modemst1`、`modemst2`
- 公开讨论称部分 8T 上 `modemst1/2` 为空，IMEI 线索出现在 `persist`；这是社区观察，不是本机测量，也不是改写许可

开发步骤只允许在所有者明确授权后做**只读**列举与哈希。禁止把这些分区的内容提交
到 Git 或写进公开日志。

### 3.4 未知项（实施前必须补）

- 当前确认设备上 PCIe2 是否已由 ABL/UEFI 枚举，端点 ID 是否仍为公开记录的 `17cb:0306`。
- 本机 `modem_b` 与当前 `boot_b` 槽位是否匹配。
- 当前 DarwinBoot 使用的固件 FDT 是否仍含 `mpss_region`；若含，XNU 是否把它算进可用 DRAM。
- SIM 槽数量、热插拔 GPIO、eSIM 是否存在。公开 DTS 只证明有 `modem_det` 检测节点。
- 20H392 是否要求 Apple `.bbfw` 启动交换，即使 Qualcomm 固件已由 Sahara 装入。
- IPA v4.5 在 16 KiB 页、当前 SMMU 状态下能否安全初始化。在此之前数据面按 MHI 软件路径规划。

## 4. iOS / 20H392 软件路径

原版电话栈是 **CommCenter / CoreTelephony / AppleBaseband**，不是 Android RIL。

公开 iOS 资料里，CommCenter 使用 `AppleBasebandPCI` / `AppleBasebandPCIControl`
一类用户客户端；具体 kext 名、bundle id、selector、结构大小必须以钉死的 20H392
kernelcache 为准。显示迁移已经证明：20H392 的 `supportedFrameInfo` 是 3 参数，
不能照抄其他 OS 的 4 参数 ABI。基带同样禁止把 21H461 / 24A446 私有 vtable 套到
20H392。

### 4.1 必须预链接的供体（P0 回读后锁定）

P0 要从 20H392 kernelcache 列出并哈希至少这些家族（名称以回读为准，下表是检索
起点，不是已确认清单）：

- `AppleBasebandPCI`、`AppleBasebandPCIControl`、`AppleBasebandPCIKernelClient`
- `AppleBasebandPCIMAVControl`、`AppleBasebandPCIMAVPDP`（若 20H392 iPhone X 缓存里存在）
- `AppleBasebandICE*`（若存在；不得假设 kebab 走 ICE）
- `AppleBasebandSim`、音频相关 baseband kext（若 CommCenter 启动依赖）

当前 [`board.toml`](../board.toml) 的 prelink roots **没有**上述任何一项。未预链接
之前，不得声称原版基带栈已挂接。

### 4.2 20H392 与 QcomBaseband 21H461 的 ABI 风险

[`components.toml`](../components.toml) 与
[QcomBaseband README](https://github.com/UniXNU/QcomBaseband/blob/dd0199cf3300764ed52b23f4a47761f91fab21a2/README.md)
写明：

- 实现来自 Trogdor-ipadOS / coachz，跑在 **iPadOS 17 / 21H461**。
- 板级是 **SC7180 + IPA v4.2**，启动依赖 MBA/MPSS、GLINK/QRTR、rmtfs。
- 桥接层发布 `AppleBaseband`、`AppleBasebandPCIControl`、`AppleBasebandPCIInterface`、`AppleIPAppender`、`AppleBasebandPCIMAVPDPManager`。
- 数据接口 `pdp_ip0`–`pdp_ip3`。
- coachz 还改 CommCenter 以绕过缺失的 Apple postponement ticket。

对 kebab 20H392，这些都是风险，不是捷径：

1. UserClient selector、异步完成形状、通道属性必须按 20H392 重审。
2. `baseband-chipset = mav17` 来自 D22AP 产品表；coachz 参考用的是 mav16。kebab 真实芯片是 SDX55。产品属性、modem 身份、Apple 固件包必须分开记录，禁止为了让 UI 出现而改 IMEI。
3. coachz 的 CommCenter 补丁针对 21H461。20H392 是否同样拦截无 ticket 的数据上下文，P0 必须单独核对。即使需要兼容处理，也只能做哈希绑定的原版副本，不能改 System 卷上的原二进制来“看起来能上网”。
4. QcomBaseband 的 EFS 写目前可落在内存直到重启。kebab 计划默认更严：开发期 EFS 只读，写失败就失败。

### 4.3 板级驱动如何接到原版栈

推荐分层，实施时再写代码：

1. **板级 / SoC**：PCIe2、MHI、modem GPIO、只读固件来源、SMMU/DMA、崩溃 GPIO。
2. **传输**：Sahara 装载 → MHI mission mode → QRTR（net-id 3）→ QMI 服务出现/消失。
3. **iOS 桥**：按 20H392 ABI 发布原版 CommCenter 要打开的 `AppleBaseband*` 服务与通道（`pbl` / `sahara` / `qmux*` 等名称以 20H392 为准）。
4. **数据**：QMI WDS/WDA 之后，把真实 IP 包送到原版期望的 `pdp_ip*`；第一期可用 MHI `IP_HW0`，IPA v4.5 另开阶段。
5. **用户态**：保持原版 CommCenter、SIM、运营商匹配。不删 launchd 里的 CommCenter 作业来“避免崩溃循环”。

QcomBaseband 的 QMUX/QRTR 解析和 Apple 通道状态机可以作**协议参考**，但必须在
证明传输与 ABI 匹配之后才能复用。`platform/coachz/coachz_modem.c` 与 IPA v4.2
表不能作为 kebab 板级文件。

## 5. 官方 / 社区对照

| 来源 | 可借鉴 | 不可照搬 |
| --- | --- | --- |
| [UniXNU QcomBaseband @ `dd0199c`](https://github.com/UniXNU/QcomBaseband/tree/dd0199cf3300764ed52b23f4a47761f91fab21a2) | QMI/QRTR 桥、Apple 通道、失败要可见、固件与 EFS 不进 Git | 21H461 ABI、SC7180 IPA v4.2、coachz DMA、rmtfs/GLINK 启动顺序、CommCenter 补丁 |
| [UniXNU baseband 指南](https://unixnu.com/porting/baseband) | 分层、分阶段验收、PCIe/MHI 需要自己的板级传输 | 指南里的 MBA/MPSS/GLINK/rmtfs 默认步骤 |
| QcomSdx70Baseband（指南中的 SM8550 / X70 / iOS 27） | 无 | OS 与 modem 代际都不匹配 |
| [Lineage kebab 内核 DTS](https://github.com/LineageOS/android_kernel_oneplus_sm8250) | PCIe2、MHI 通道、GPIO、IPA v4.5、SIM detect | Android 驱动与 RIL |
| [Lineage kebab 固件更新](https://wiki.lineageos.org/devices/kebab/fw_update/variant1/) | `modem` 分区属于固件职责 | 本计划不刷 modem 分区 |
| [kebab Linux modem 笔记](https://github.com/matsta10/oneplus-8t-kebab-linux/blob/main/docs/modem.md) | Sahara、QRTR、TFTP/EFS 只读托管、禁止写分区 | 该笔记自己也写明 SIM/注册/数据/短信/通话未测 |
| [RidgeOS X55 记录](https://vsych.com/ridgeos-x55-modem/) | 外挂 SDX55M、QRTR/QMI/rmnet 顺序 | 对方用户态与 iOS 无关 |
| Android RIL / ModemManager | 无 | 不是 20H392 电话栈 |

社区 Android 能注册网络，只证明硬件路径存在，不证明 iOS 已接通。

## 6. 实施顺序

1. **现在**：只保留本计划。显示 / SpringBoard 仍是当前 P0。
2. **显示收尾之后**（或所有者明确改序）：才开始 P0 供体审计与只读发现。
3. 蜂窝与 Wi-Fi 相互独立，但 [`porting.toml`](../porting.toml) 仍把它们放在同一个未资格化的 `network` 区。Wi-Fi 计划由其他分支撰写，本计划不改那些文件。
4. 每一阶段分开记录：源码/主机测试、Mac 原生构建、boot_b 实机。前一层失败不得进入后一层。
5. 禁止从“modem 固件已装载”跳到“蜂窝可用”。

## 7. 分阶段计划

实机步骤一律：确认设备、只动 `boot_b`、单串口、先过原安全回归。不格式化、不重分区、不覆盖 userdata。不写 modem / persist / EFS / NV。

### P0 — 清点当前树、供体 kext、分区名、固件哈希、20H392 ABI

- **进入条件**：本计划已入库；显示主线允许抽出审计时间，或所有者改序。
- **文件**：只读 `board.toml`、`components.toml`、`porting.toml`、ADT 生成器、prelink roots；本地 20H392 kernelcache（不提交）。
- **主机**：列出 kernelcache 中全部 baseband kext 及依赖；记录 UserClient 名。缺供体则记 `NOT_RUN`，不编造清单。
- **Mac 原生**：本阶段可以不做新构建。
- **boot_b**：本阶段默认不上 modem 测试。
- **退出**：形成 20H392 基带 ABI 表。没有这张表，不得开始桥接实现。

### P1 — 只读发现 modem / 分区 / 资源

- **进入条件**：P0 ABI 表完成；所有者授权只读设备观察。
- **文件**：未来的只读采集脚本；本轮不新增。
- **主机**：GPT 名称与长度解析；拒绝把分区镜像写入仓库。
- **Mac 原生**：无。
- **boot_b / fastboot**：只读列举分区名与大小；只读记录 PCIe 是否枚举。哈希可以留在私有证据目录，公开记录只保留算法与“已采集”标志。
- **退出**：知道本机槽位、分区名、PCIe 是否可见。没有写入。

### P2 — modem 启动与崩溃 / 错误上报

- **进入条件**：P1 只读发现完成；PCIe2/MHI/GPIO 来源已对照本机或明确标未知。
- **文件（将来）**：板级 PCIe/MHI/Sahara；ADT 节点；失败关闭的固件边界检查。
- **主机**：固件长度/对齐/镜像边界；Sahara 状态机；截断与超长拒绝。
- **Mac 原生**：新驱动按 20H392 头文件编译进候选内核。
- **boot_b**：真实 Sahara 完成、MHI 进入 mission mode、ERRFATAL/status GPIO 或 MHI SFR 能上报真实失败。失败保留现场，不自动重试刷写。
- **退出**：modem 在跑。此时仍无电话 UI，无注册，无数据。

### P3 — QRTR / QMI 挂接；EFS 只读服务

- **进入条件**：P2 mission mode 证据成立。
- **文件（将来）**：QRTR、QMI CTL、只读 TFTP/EFS 服务。
- **主机**：QRTR/QMI 解析、畸形包拒绝、服务出现/消失。
- **Mac 原生**：传输与解析编进内核或明确的板级归档。
- **boot_b**：QRTR node 出现，NAS/WDS/UIM 等服务真实应答。EFS 请求被服务，但分区不被写。
- **退出**：控制面通。仍不算 CommCenter 已挂接。

### P4 — 原版 AppleBaseband / CommCenter 挂接

- **进入条件**：P0 ABI 表 + P3 QMI 服务。
- **文件（将来）**：20H392 桥、prelink roots、蜂窝 ADT/`/product`、Apple 固件打包记录。
- **主机**：通道状态机、队列上限、错误返回。
- **Mac 原生**：prelink 含所需 20H392 kext；符号与 selector 审计。
- **boot_b**：原版 CommCenter 打开真实用户客户端，完成启动交换，读到真实 modem 状态。CommCenter 进程在，但客户端 open 失败，记失败。
- **退出**：原版栈挂上真实 modem。还没有 SIM 资格。

### P5 — SIM、注册、信号；数据 / 短信 / 通话分成后续门

- **进入条件**：P4 挂接成功。无 SIM 则停在“无卡”真实状态，不伪造有卡。
- **P5a SIM**：真实插拔或在位检测；UIM 读到真实卡状态。公开日志脱敏。
- **P5b 注册**：NAS 注册与服务域是真实网络结果。状态栏信号是 P5b 的 UI 观察，不是 P4 的替代。
- **P5c 分组数据**：真实 PDP、地址、双向数据。`pdp_ip*` 存在不够。
- **P5d 短信**：真实收发各至少一次。
- **P5e 通话**：真实呼出或呼入。音频通路未资格化时，通话门保持未完成。
- 五个门分开记。一个通过不证明其余通过。

### P6 — 冷启动、飞行模式、错误恢复；禁止假成功

- **进入条件**：至少 P5b 已有一次真实注册，或明确记录无 SIM。
- **boot_b**：冷启动后重复 P2–P5 已通过的门；飞行模式开关后状态真实变化；modem 崩溃后上报并恢复，不关闭崩溃报告。
- **退出**：重复性成立。长稳与功耗另记。

## 8. 安全

- 只使用确认设备与 `boot_b`。
- 不格式化、不重分区、不覆盖 userdata。
- 不把 modem / persist / EFS / NV 当开发写入目标。
- 保留硬件 Root/nonce、既有 class bank/systembag、加密 Data、原版 MACF/ACL/Sandbox、原版 watchdog。
- 不把真实失败改成成功，不屏蔽日志，不跳过初始化，不重建密钥，不降保护类。
- 不伪造 IMEI、ICCID、IMSI、注册或信号。
- 不为了“看起来健康”关闭基带崩溃报告或删除 CommCenter 作业。
- 不提交 IPSW、modem 固件、EFS、NV、SIM 秘密或可刷镜像。
- 不触发已用尽的 PAS13/`PIPAGPU` 授权。

## 9. 验收

| 层 | 通过条件 | 不够格的现象 |
| --- | --- | --- |
| 主机 | 固件边界、Sahara/QMI/QRTR 解析、失败路径、畸形输入拒绝 | 只编译过、只跑了 coachz 自带模型 |
| Mac 原生 | 20H392 ABI、prelink 闭包、selector/结构审计 | 链上了 21H461 桥、或只看到 archive 产出 |
| 实机 modem | 真实启动与失败上报 | MHI 模块加载、日志变少 |
| 实机栈 | 原版 CommCenter 与真实 modem 对话 | CommCenter 存活、`AppleBaseband` 注册 |
| 实机业务 | SIM / 注册 / 数据 / 短信 / 通话分门 | 假信号格、假 `pdp_ip*`、Wi-Fi 能上网 |

[`porting.toml`](../porting.toml) 的 network 完成条件仍是：实机联网和双向数据。
在那之前，network 保持 `planned`。

## 10. 开放问题与阻塞

1. 20H392 基带 kext 与 UserClient ABI 尚未回读。
2. kebab 板级 modem 驱动不在树内。
3. QcomBaseband 钉的是 21H461 + SC7180 IPA v4.2 + coachz，与 kebab SDX55M + IPA v4.5 + MHI 不匹配。
4. 本机 GPT / PCIe 枚举 / 当前槽位 modem 分区尚未在本端口只读采集。
5. EFS/NV 策略：开发期只读；任何写分区都需要所有者单独授权。
6. SIM / eSIM 硬件未在本端口测量。
7. 第一期数据走 MHI `IP_HW0` 还是必须先上 IPA v4.5，要在 P2/P3 证据后决定。
8. 20H392 CommCenter 是否因缺少 Apple 激活票据而拒绝数据上下文，尚未核对。
9. 当前显示 / SpringBoard 收尾未完成；人工观察电话 UI 可能仍受显示状态限制。
10. 音频未资格化时，通话门不能验收。

## 11. 本轮明确未做

- 没有实现基带或 modem 驱动。
- 没有把 `QcomBaseband` 加入 `board.toml` 组件或 prelink。
- 没有构建、没有刷机、没有触碰手机。
- 没有读写 modem / persist / EFS / NV。
- 没有把蜂窝写成已工作。
