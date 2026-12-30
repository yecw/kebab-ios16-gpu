# kebab GNSS / QMI / SNS 功能计划

日期：2026-12-30（Asia/Shanghai）。基线：`orig-display-migration` @ `ac19788`。
本文件只写计划。**GNSS、QMI、SNS 均未资格化。** 本轮没有实现驱动，没有 Mac 构建，
没有刷机，没有碰手机，没有读写 modem / persist / EFS / NV，没有写传感器固件。

当前主线仍是原版显示 / SpringBoard 收尾，见
[`HANDOFF-ORIG-DISPLAY-MIGRATION.md`](../HANDOFF-ORIG-DISPLAY-MIGRATION.md)
与 [`README.md`](../README.md)。GNSS / QMI / SNS 实施排在显示 P0 之后，除非所有者另行改序。

相关计划（他人所有，只交叉引用，不复制其分支）：

- 基带 / 蜂窝：[PR #6](https://github.com/yecw/kebab-ios16-gpu/pull/6)，分支
  `cursor/plan-baseband-f2da`。modem 启动、PCIe2/MHI、QRTR over MHI IPCR、IPA v4.5
  以该计划为准。本计划不重写蜂窝门。
- Wi-Fi / 蓝牙 / 电池 / 音频计划由其他分支撰写。本计划不改那些文件。

## 1. 目标与非目标

### 目标

原版 iOS 16.7.16（20H392）的定位栈和传感器栈，以后能从 kebab 本机真实硬件收到
GNSS 与 SNS 数据。若硬件路径确实是 QMI/QRTR，就走本机真实传输，不另造一套假服务。

三个门必须分开记，一个通过不证明其余通过：

| 门 | 通过含义 | 不够格的现象 |
| --- | --- | --- |
| QMI 传输 | 真实 QRTR 节点出现，真实 QMI 服务公告与请求/应答 | 服务名注册、进程存活、假 QRTR 节点 |
| GNSS 定位 | 真实卫星观测或随移动变化的真实坐标 | `locationd` 存活、CoreLocation 等待日志、注入坐标 |
| SNS 采样 | 真实传感器样本随运动/遮挡/光照变化 | SNS IRQ、HID 节点出现、固定假样本 |

第一里程碑必须诚实：**先有真实传输，再有真实测量，最后才谈原版用户态消费。**

### 非目标

- 伪造定位、注入坐标、写死经纬度、用 Wi-Fi/蜂窝基站冒充 GNSS 定位资格。
- 把 `locationd` 存活、CoreLocation 迁移等待、QMI 服务注册或 SNS IRQ 写成 GNSS/传感器已工作。
- 重写 CoreLocation、locationd 或原版 HID/CoreMotion 用户态。
- 把 sheng / SM8550 / fuxi / 21H461 / iOS 17 私有 vtable 或传感器路径拷到 20H392 kebab。
- 写 modem / EFS / NV / persist，或把这些分区当开发暂存盘。
- 把历史 4K locationd 数据库 I/O 失败继承成当前 16K GNSS 资格，或把它写成已经解决。
- 本轮实现驱动、打包 GNSS/SLPI 固件、或改 GPT。

## 2. 当前代码清点

以下结论来自本轮对 `orig-display-migration` @ `ac19788` 的只读核对。树内**没有**
kebab GNSS 驱动，**没有** QMI/QRTR 客户端，**没有** SNS/SLPI 驱动，**没有**
对应 prelink。

### 2.1 树内已有、但不是 GNSS / QMI / SNS 资格

| 路径 | 实际内容 | 边界 |
| --- | --- | --- |
| [`components.toml`](../components.toml) `QcomBaseband` | 官方目录项。仓库 `https://github.com/UniXNU/QcomBaseband.git`，revision `dd0199cf3300764ed52b23f4a47761f91fab21a2`。功能写 QMUX/QRTR、IPA v4.2。`os_abi` 为 `ipados-17.7.11-21H461`。`verified_devices = []`。源文件是 `coachz_*`。 | 目录项，不是 kebab 20H392 资格，也不是已移植。没有 GNSS 或 SNS 组件。 |
| [`components.toml`](../components.toml) 其余项 | `Ath12kWifi` 写 “ath12k Wi-Fi transport with MHI and QRTR”。`QcomGeniSpi`、`ShengNovatekTouch` 是 SPI/触摸目录。 | 目录项不是已选 kebab 驱动。Wi-Fi QRTR 不是 modem/SLPI QRTR。 |
| [`board.toml`](../board.toml) `[components] include` | 只有 `XnuPrelink`、`DarwinBoot`。 | 未选中任何 GNSS/QMI/SNS/基带组件。 |
| [`board.toml`](../board.toml) prelink `roots` | APFS、AMFI、zlib、watchdog、sandbox、FairPlay、IOTextEncryption、HID、IOSurface、IOGPUFamily、IOMobileGraphicsFamily。 | 没有定位、CoreMotion、传感器或基带 kext。 |
| [`porting.toml`](../porting.toml) | 现有 area 为 configuration/firmware/cpu/memory/storage/display/input/gpu/network/audio/power/packaging/diagnostics。`network` 仍是 `planned`，findings 写未验收 Wi-Fi 或蜂窝。 | 没有 GNSS/SNS 资格。本轮不改 `porting.toml`，避免把计划写成已实现。 |
| [`scripts/make-kebab-adt.py`](../scripts/make-kebab-adt.py) | 生产 ADT：GIC、timer、UFS、`kebab-spmi`（PON/按键/RPMh）、`kebab-geni13` 触摸、可选 iPhone `/product`。 | 没有 PCIe、MHI、IPA、modem、SLPI、SSC、GNSS、传感器节点。 |
| [`drivers/`](../drivers/) | `KebabCPU`、`KebabEarlyConsole`、`DarwinBoot`、`GopFramebuffer`、`Adreno650`。 | 没有 GNSS、QMI、QRTR、MHI、SLPI、SNS 驱动。 |
| [`package/`](../package/) | 显示/GPU/触摸/SPMI 相关板级文件。 | 没有 GNSS/QMI/SNS 包。 |
| [`firmware/`](../firmware/) | 仅 KFLG 日志环与 RPMh 探针。 | 没有 modem、GNSS 或 SLPI 固件打包。 |
| [`feeds.toml`](../feeds.toml) / [`unixnu.lock`](../unixnu.lock) | 钉 XNU 8796、sm8250 SoC 源和主机工具。 | 没有 GNSS/QMI/SNS 组件 pin。 |
| [`drivers/DarwinBoot/DarwinBootPkg/Driver/LoaderInputs.h`](../drivers/DarwinBoot/DarwinBootPkg/Driver/LoaderInputs.h) `DarwinFdtUnusedPil` | 解析固件 FDT 的 `mpss_region` / `mpss_dsm_region` / `q6_mpss_dtb_region` 等保留内存。 | 内存窗口处理，不是 modem 或 GNSS 启动。 |
| [`drivers/DarwinBoot/Test/test-loader-inputs.py`](../drivers/DarwinBoot/Test/test-loader-inputs.py) | 测试夹具含 `adspslpi_region@9ea00000`。未使用 PIL 释放列表**不含**该区。 | 夹具证明加载器测试认识该保留名；不是 SLPI 已启动。 |
| SPMI / PON / 按键 / RTC / 只读 rail / 原版 watchdog | 现有板级路径，见 `patches/xnu-8796-kebab/0108`、`0176`、`0178`、`0275`、`0611` 等。 | 这些是当前已有平台能力，不是定位或传感器。 |
| [`patches/xnu-8796-kebab/0345-kebab-observe-fixed-original-locationd-receiver-waits.patch`](../patches/xnu-8796-kebab/0345-kebab-observe-fixed-original-locationd-receiver-waits.patch) 等 | 历史 locationd 观察补丁仍在 [`patches/xnu/series`](../patches/xnu/series)。 | 只读观察原版 locationd，不提供 GNSS。 |
| [`docs/LOCATION-DATABASE-IO-20261031.md`](LOCATION-DATABASE-IO-20261031.md)、[`docs/CORELOCATION-WAIT-20261031.md`](CORELOCATION-WAIT-20261031.md)、[`docs/MIGRATION-IPC-PORT-STATE-20261101.md`](MIGRATION-IPC-PORT-STATE-20261101.md)、[`docs/USERLAND-CRASHES-20261031.md`](USERLAND-CRASHES-20261031.md) | 历史 4K 用户态/存储/IPC 证据。 | 见 2.3。不是 Qualcomm GNSS。 |
| [`docs/CLASS-B-STORAGE-20261101.md`](CLASS-B-STORAGE-20261101.md) | 0466–0467 历史记录：B 类 journal 曾 EPERM，随后 B 类存储接通。 | 历史 4K 存储进展。不是当前 16K GNSS 资格，也不把 0462 的 EPERM 写成已在 16K 上复验解决。 |
| [`configs/d22ap-product.json`](../configs/d22ap-product.json) | iPhone X / D22AP 产品属性。 | 供体身份，不是 kebab GNSS/传感器证明。 |

当前树已有 SPMI、PON、keys、RTC、只读 rails、原版 watchdog。生产 ADT 入口是
`scripts/make-kebab-adt.py`。这些都不等于定位或传感器可用。

### 2.2 明确缺失

- kebab 板级 PCIe2 / MHI / modem 启动（GNSS 若由 modem 托管，这是前置；细节见基带计划）。
- modem QRTR（公开资料：MHI IPCR）与 SLPI QRTR（公开资料：GLINK `dsps` IPCRTR）两条传输。
- QMI 客户端、服务发现、失败关闭的解析。
- GNSS 引擎挂接与真实定位/卫星证据路径。
- SLPI/SSC PIL 启动、SNS 客户端、真实传感器样本路径。
- 20H392 `locationd` / CoreLocation / CoreMotion / HID 传感器 kext 与 ABI 审计。
- 定位/传感器 ADT 节点与 prelink roots。
- 主机 QMI/QRTR/SNS 解析与失败路径测试。
- 任何 boot_b GNSS、QMI 或 SNS 实机证据。

本轮工作区没有 20H392 kernelcache，因此**没有**回读供体 kext 清单、UserClient
selector 或实例大小。这些必须在 P0 用钉死的
`kernelcache_sha256 = 2ec297bac95bcba01046fd0148e97e7e5885c05a6c18827f39f534ba375c1221`
（见 [`board.toml`](../board.toml)）重新审计，不能用 21H461、sheng 或公开 iOS 17
表代替。

### 2.3 历史 locationd / CoreLocation 与 Qualcomm GNSS 分开

下列记录全部是历史 4K 用户态、存储或 IPC 证据，**不是**当前 16K GNSS 资格，
也**不得**写成已经解决：

- [`docs/USERLAND-CRASHES-20261031.md`](USERLAND-CRASHES-20261031.md)：当时 `locationd` SIGSEGV，地址 `0x68`，CoreFoundation RunLoop 相关。状态为待进一步诊断。
- [`docs/CORELOCATION-WAIT-20261031.md`](CORELOCATION-WAIT-20261031.md)：0460 上原版迁移调用方停在 `CLInternalPerformMigration`；`locationd` 进程存活，数据库初始化反复 `SQLITE_IOERR` 后 `sleep(5)`。进程存活不是定位完成。
- [`docs/LOCATION-DATABASE-IO-20261031.md`](LOCATION-DATABASE-IO-20261031.md)：0462 实机确认原版 locationd 写 `cache_encryptedB.db-journal` 返回 `EPERM`，对应 class 2；当时 B 类密钥后端不支持。文档明确：没有实现 B 类密钥，没有修复数据库重试。
- [`docs/MIGRATION-IPC-PORT-STATE-20261101.md`](MIGRATION-IPC-PORT-STATE-20261101.md)：0475 观察到迁移 wrapper 与 locationd 端口转交。这是 IPC 阻塞去向，不是 GNSS。
- 后来的 [`docs/CLASS-B-STORAGE-20261101.md`](CLASS-B-STORAGE-20261101.md) 记录 0466–0467 接通了 B 类存储。那是历史 4K 存储证据，不能继承为当前 16K 定位资格，也不能反过来把 0462 的失败从历史里删掉。

当前 16K 主线没有新的 locationd 数据库 I/O 资格，也没有 GNSS 测量。实施时若再碰到
locationd 存储失败，必须保留真实 `EPERM`/保护类，禁止降类或删库。

## 3. 硬件路径

只记录有来源的事实。本机 iOS 端口**尚未**实测这些节点。未知项单独标出。
不编造 QMI 消息 ID、SNS registry 内容或 GNSS/SLPI 固件哈希。

### 3.1 GNSS 源：modem 托管还是独立 GNSS

公开资料支持的工作假设是：**kebab 的 GNSS 由外挂 SDX55M modem 托管，没有在
kona SoC DTS 里找到独立 GNSS PIL 节点。** 本机尚未用 QRTR 公告或卫星观测证实。

| 事实 | 来源 |
| --- | --- |
| 官方规格列出 GPS (L1+L5)、GLONASS、Galileo (E1+E5a)、Beidou、A-GPS | [OnePlus 8T specs](https://www.oneplus.com/global/8t/specs) |
| kebab / SM8250 公开 DTS 把 modem 写成 `mdm0`，`compatible = "qcom,ext-sdx55m"` | Lineage 导入的 [`kona.dtsi`](https://review.lineageos.org/c/LineageOS/android_kernel_oneplus_sm8250/+/466965/4/arch/arm64/boot/dts/vendor/19811/kona.dtsi) |
| 本轮检索该 `kona.dtsi` 文本，没有独立 `gnss` / `gps` PIL 节点 | 同上导入文本 |
| Lineage `sm8250-common` 从 OnePlus 8T 抽取 QTI GNSS HAL、`gps.conf`、`izat.conf`、`libloc_api_v02.so` 等 Android 用户态 | [proprietary-files.txt](https://github.com/LineageOS/android_device_oneplus_sm8250-common/blob/lineage-23.0/proprietary-files.txt) |
| 同为 SM8250 + 外挂 SDX55M 的公开 Linux 记录把 GNSS 放在 modem 起来之后的 QMI 路径上 | [RidgeOS X55](https://vsych.com/ridgeos-x55-modem/)；[r8q MODEM-PLAN](https://github.com/omamobile/omamobile/blob/main/device/r8q/MODEM-PLAN.md)（后者是 S20 FE，不是 kebab 本机测量） |

因此：GNSS 实施默认依赖基带计划里的 modem 启动与 modem QRTR。在本机观察到
真实 GNSS/LOC 类服务并拿到卫星或坐标证据之前，不得把“modem 已起来”写成 GNSS。
独立 GNSS 芯片路径目前没有来源，标为未知，不作为第一实现。

GNSS 固件是否与 modem 镜像分离、XTRA/辅助数据从哪来，本树没有哈希，P0 只记录
来源与目标路径，不提交 blob，不编造哈希。

### 3.2 QMI / QRTR / MHI：两条传输，不要混用

公开 kebab / SM8250 资料给出至少两条 QRTR 边：

| 边 | 公开资料结论 | 对本计划的含义 |
| --- | --- | --- |
| Modem | MHI 挂在 `&pcie2_rp`；通道含 SAHARA、DIAG、EFS、QMI0/QMI1、IPCR、IP_HW0。`mhi_qrtr` 使用 `mhi,chan = "IPCR"`，`qcom,net-id = <3>` | GNSS/QMI 若由 modem 托管，先证明 PCIe2/MHI/mission mode，再观察 QRTR。见基带计划与 [Lineage `kona-mhi.dtsi`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/arch/arm64/boot/dts/vendor/qcom/kona-mhi.dtsi) |
| SLPI / SSC | `glink_slpi` 标签 `dsps`；`qcom,slpi_qrtr` 使用 `IPCRTR`，`qcom,net-id = <2>` | SNS 默认走这条 GLINK/SMEM 边，不是 modem MHI。见同一份导入 [`kona.dtsi`](https://review.lineageos.org/c/LineageOS/android_kernel_oneplus_sm8250/+/466965/4/arch/arm64/boot/dts/vendor/19811/kona.dtsi) |
| ADSP / CDSP / NPU | 同文件还有 `adsp_qrtr`、`cdsp_qrtr`、`npu_qrtr` | 不是本计划第一实现。不要把 SM8550 ADSP QSH 路径套过来。 |
| MHI `SLPI_0`–`SLPI_3` | `kona-mhi.dtsi` 有 modem 侧 SLPI offload 通道 | 这是 MHI offload，不是 AP 到 SLPI 的 SNS 控制面。是否需要，标未知。 |
| IPA | 基带计划记录 kona IPA 为 v4.5 | GNSS 控制面不依赖 IPA。不要把 QcomBaseband 的 SC7180 IPA v4.2 表拷来。 |
| Wi-Fi QRTR | QCA6390 走 PCIe0，与 modem/SLPI 不是同一条边 | Wi-Fi 计划另写。不能用 Wi-Fi QRTR 代替 GNSS 或 SNS。 |

QMI 服务号、实例号、消息 ID 必须以**本机真实 QRTR 公告**为准。社区文章或其他
设备上出现的 LOC/SNS 服务号只能当检索线索，不能写进 kebab 实现常量。

### 3.3 SLPI / SSC / SNS 与传感器清单

| 事实 | 来源 |
| --- | --- |
| `qcom,ssc@5c00000`，`compatible = "qcom,pil-tz-generic"`，`qcom,firmware-name = "slpi"`，`qcom,pas-id = <12>`，`memory-region = <&pil_slpi_mem>` | 导入 [`kona.dtsi`](https://review.lineageos.org/c/LineageOS/android_kernel_oneplus_sm8250/+/466965/4/arch/arm64/boot/dts/vendor/19811/kona.dtsi) |
| `pil_slpi_mem: pil_slpi_region@90600000` | 同上 |
| `ssc_sensors` 节点 `compatible = "qcom,msm-ssc-sensors"`，固件名同样是 `slpi` | 同上 |
| kebab `kona-mtp.dtsi` 包含 `kona-sensor.dtsi` | [kebab `kona-mtp.dtsi`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/arch/arm64/boot/dts/vendor/oplus/kebab/kona-mtp.dtsi) |
| Android 用户态有 `sensors.qti`、`sscrpcd`、`kona_default_sensors.json`、`sns_*.json` | [Lineage proprietary-files.txt](https://github.com/LineageOS/android_device_oneplus_sm8250-common/blob/lineage-23.0/proprietary-files.txt) |

kebab 公开传感器 DTS
[`kona-sensor.dtsi`](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/arch/arm64/boot/dts/vendor/oplus/kebab/kona-sensor.dtsi)
列出的是 **oplus 设备树描述**，不是本机实测清单：

| 节点 | DTS 写法 | 本机状态 |
| --- | --- | --- |
| `gsensor@0` | BMI260，加速度 | 未在本端口测量 |
| `msensor@0` / `@1` | AKM0991X 与 MMC5603，磁力计 | 双源描述；本机实际焊接未知 |
| `lsensor@0` / `psensor@0` | STK33502，光线/接近，bus 5，IRQ 136，屏下 ALS | 未测量 |
| `ssensor@0` / `sdsensor@0` | SX9324 SAR | 未测量；SAR 不是第一期 iOS 运动门 |
| `cctrsensor@0` | TCS3408 后置色温 | 未测量 |
| `bsensor@1` | BMP380 气压 | 未测量 |

Lineage 配置文件还出现 `bmi26x_0.json`、`kona_hdk_ak991x_0.json` 等名字。这些是
Android registry 文件名，**不是**已核对的 kebab SNS registry 内容。禁止编造
registry、SUID 或校准 blob。校准若在 `persist`，只允许以后只读发现，禁止写入。

SLPI 固件名公开写 `slpi`。具体 `slpi.mdt`/`slpi.b*` 哈希本树没有，P0 再盘点。
不把固件提交进 Git。

### 3.4 未知项（实施前必须补）

- 本机 modem 起来后，QRTR 是否真实公告 GNSS/LOC 类服务；服务号以现场为准。
- GNSS 天线、L1/L5 前端、是否必须户外才能看到卫星。室内无卫星记真实失败，不注入坐标。
- 当前 DarwinBoot 使用的固件 FDT 是否仍保留 `adspslpi_region` / `pil_slpi_region`；XNU 是否把它算进可用 DRAM。
- SLPI 是否已由 ABL/Android 留在运行态，还是 iOS 必须自己做 PAS 12 启动。
- 本机实际 IMU/磁力计/ALS 芯片是否与 DTS 双源描述一致。
- FastRPC / `sscrpcd` 是否为读 registry 或校准的必要前置。
- 20H392 原版栈期望的是 Apple 基带 GNSS 桥、独立 GPS 驱动，还是 HID 传感器路径。
- MHI SLPI offload 通道是否被 iOS 路径需要。

## 4. iOS / 20H392 软件路径

原版定位栈是 **locationd / CoreLocation**，不是 Android GNSS HAL。原版运动/环境
传感器通常走 **HID / CoreMotion** 一类路径，不是 Android `sensors.qti`。具体
kext 名、bundle id、selector、结构大小必须以钉死的 20H392 kernelcache 为准。

显示迁移已经证明：20H392 的 `supportedFrameInfo` 是 3 参数，不能照抄其他 OS 的
4 参数 ABI。GNSS/QMI/SNS 同样禁止把 21H461 / 24A446 / sheng / fuxi 私有 vtable
套到 20H392。

### 4.1 必须预链接的供体（P0 回读后锁定）

P0 要从 20H392 kernelcache 列出并哈希至少这些家族（名称以回读为准，下表是检索
起点，不是已确认清单）：

- 与定位相关的原版 kext / 用户客户端（若 20H392 iPhone X 缓存里存在）
- 与运动、指南针、光线、接近相关的 HID / CoreMotion 匹配名
- 若 GNSS 经原版基带栈暴露，则同时核对该栈的 20H392 ABI（与基带计划 P0 共享审计，不复制其实现）

当前 [`board.toml`](../board.toml) 的 prelink roots **没有**上述定位或传感器项。
未预链接之前，不得声称原版定位或传感器栈已挂接。

### 4.2 与基带计划、历史 locationd 失败的关系

- 基带计划描述外挂 flashless SDX55M、PCIe2+MHI、QRTR over MHI IPCR、IPA v4.5。
  QMI 经常走 QRTR。那是相关但分开的计划。GNSS 若确认由 modem 托管，则
  **基带 bring-up 的 modem mission mode 与 modem QRTR 是 GNSS/QMI 的前置**。
  SNS 走 SLPI GLINK，不自动依赖 modem；若现场证明 SNS 也要 modem 协助，再改序。
- 历史 locationd I/O 失败属于 Data 保护类与数据库，不是 GNSS 引擎。即使以后
  GNSS 有真实坐标，locationd 仍可能因存储/IPC 失败而不能完成初始化。两件事分开修、分开验收。
- 禁止为了让 locationd “看起来在跑”而降 B 类、删 journal、跳过迁移或注入坐标。

### 4.3 板级驱动如何接到原版栈

推荐分层，实施时再写代码：

1. **板级 / SoC**：modem 侧复用基带计划的 PCIe2/MHI；传感器侧是 SLPI PAS、保留内存、GLINK `dsps`、必要的只读校准来源。
2. **传输**：modem QRTR（net-id 3）与 SLPI QRTR（net-id 2）分开实现、分开观察。禁止假服务公告。
3. **测量**：GNSS 只接受真实卫星/坐标；SNS 只接受真实样本。失败保持失败。
4. **iOS 桥**：按 20H392 ABI 接到原版 locationd/CoreLocation 与原版 HID/CoreMotion。不改 System 卷上的原二进制。
5. **用户态**：保持原版 locationd、权限与隐私提示。不删 launchd 作业来“避免崩溃循环”。

## 5. 官方 / 社区对照

| 来源 | 可借鉴 | 不可照搬 |
| --- | --- | --- |
| [UniXNU QcomBaseband @ `dd0199c`](https://github.com/UniXNU/QcomBaseband/tree/dd0199cf3300764ed52b23f4a47761f91fab21a2) | QMI/QRTR 桥、失败要可见 | 21H461 ABI、SC7180 IPA v4.2、coachz 板级、无 GNSS/SNS 资格 |
| [UniXNU baseband 指南](https://unixnu.com/porting/baseband) | PCIe/MHI 需要自己的板级传输；sheng 无基带 | 指南默认 MBA/MPSS/GLINK/rmtfs 步骤；kebab modem 不是这条集成路径 |
| [UniXNU QcomSdx70Baseband](https://github.com/UniXNU/QcomSdx70Baseband) | 说明有的 UniXNU 基带组件会带 GNSS 回调 | SM8550 / SDX70 / 集成 MPSS / iOS 18/27。禁止把其中的 LOC 服务号或启动顺序拷到 kebab |
| [UniXNU QcomQshSensors](https://github.com/UniXNU/QcomQshSensors) | 说明 SM8550 传感器走 ADSP QSH | SM8550 ADSP，不是 kebab SLPI。禁止拷路径、registry pack 或 HID 匹配 |
| [UniXNU-sm8550-common](https://github.com/UniXNU/UniXNU-sm8550-common) | 无 | SM8550 平台套件 |
| [UniXNU-fuxi `fuxi_sensors.c`](https://github.com/Kerfand/UniXNU-fuxi/blob/HEAD/package/fuxi_sensors.c) | 无 | SM8550 / fuxi。其中出现的 SNS QRTR 服务号不得写入 kebab |
| [UniXNU-j716f](https://github.com/Denis0x00/UniXNU-j716f) | 同为 SM8250 家族，公开描述了 SLPI PIL + QRTR/QMI/SEE | 平板 j716f、21H461、BMI220，不是 kebab，也不是 20H392 |
| [Lineage kebab 内核 DTS](https://github.com/LineageOS/android_kernel_oneplus_sm8250) | modem、MHI、SLPI、GLINK、传感器 DTS | Android 驱动与 HAL |
| [Lineage sm8250-common 专有文件](https://github.com/LineageOS/android_device_oneplus_sm8250-common/blob/lineage-23.0/proprietary-files.txt) | 证明 Android 侧存在 GNSS HAL 与 SSC 传感器栈 | 用户态不是 iOS；不把 blob 提交进本仓库 |
| Android GNSS HAL / `sensors.qti` | 硬件路径参考 | 不是 20H392 定位/传感器栈 |

社区 Android 能定位或能读传感器，只证明硬件路径存在，不证明 iOS 已接通。
`components.toml` 里的 UniXNU 目录项同样不是已选 kebab 驱动。

本仓库 `components.toml` **没有** GNSS、QMI 或 SNS 专用组件。

## 6. 实施顺序

1. **现在**：只保留本计划。显示 / SpringBoard 仍是当前 P0。
2. **显示收尾之后**（或所有者明确改序）：才开始 P0 供体审计与只读发现。
3. **QMI/QRTR 传输先于 GNSS 定位。** 没有真实传输，不得做 GNSS 引擎验收。
4. **SNS 可以在硬件允许时独立排序**，因为它的公开路径是 SLPI GLINK，不是 modem MHI。本计划不声称 SNS 已经能独立工作。
5. **若 GNSS 确认由 modem 托管，基带 bring-up 是前置。** 在 modem 未进入真实 mission mode、modem QRTR 未出现之前，GNSS 门保持未开始。
6. 每一阶段分开记录：源码/主机测试、Mac 原生构建、boot_b 实机。前一层失败不得进入后一层。
7. 禁止从“locationd 在运行”跳到“GNSS 已工作”。禁止从“QMI 服务已注册”跳到“QMI 功能可用”。禁止从“SNS IRQ 出现”跳到“传感器有数据”。

## 7. 分阶段计划

实机步骤一律：确认设备、只动 `boot_b`、单串口、先过原安全回归。不格式化、不重分区、不覆盖 userdata。不写 modem / persist / EFS / NV。不写传感器固件分区。

### P0 — 清点当前 16K 树、供体 ABI、板级 GNSS/QMI/SNS 资源

- **进入条件**：本计划已入库；显示主线允许抽出审计时间，或所有者改序。
- **文件**：只读 `board.toml`、`components.toml`、`porting.toml`、ADT 生成器、prelink roots、DarwinBoot 保留内存解析；本地 20H392 kernelcache（不提交）。
- **主机**：列出 kernelcache 中定位/传感器相关 kext 及依赖；记录匹配名。缺供体则记 `NOT_RUN`，不编造清单。解析公开 DTS 只作对照，不把 DTS 常量直接写进驱动。
- **Mac 原生**：本阶段可以不做新构建。必须完成 20H392 ABI 表：kext 名、UserClient、结构大小、调用约定。
- **boot_b**：本阶段默认不上 GNSS/SNS 测试。若所有者授权只读观察，只记录 FDT 保留区名字与大小，不启动 modem/SLPI。
- **退出**：形成 20H392 定位/传感器 ABI 表，以及 modem QRTR 与 SLPI QRTR 的资源表。没有 ABI 表，不得开始桥接实现。

Mac P0 检查清单（供体不在本环境时全部记 `NOT_RUN`）：

1. 用钉死 SHA-256 的 20H392 kernelcache 列出定位、CoreLocation、CoreMotion、HID 传感器相关组件。
2. 核对这些组件的依赖闭包是否已能加入当前 prelink，而不破坏现有显示/存储/watchdog 根。
3. 记录原版用户客户端 selector 与结构大小；禁止用 21H461 表填空。
4. 确认 iPhone X 供体定位路径是基带 GNSS、独立 GPS 还是其他；kebab 硬件仍按第 3 节来源，不把供体芯片名写成 kebab 芯片。

### P1 — QMI/QRTR 传输观察，不发布假服务

- **进入条件**：P0 ABI 表完成。若观察 modem QRTR，还需要基带计划中 modem 已真实进入可公告服务的状态。SLPI QRTR 观察需要 SLPI 已真实运行，或明确记录尚未启动。
- **文件（将来）**：QRTR 传输、只读服务枚举、失败关闭的解析。本轮不新增。
- **主机**：QRTR/QMI 头解析、畸形包拒绝、服务出现/消失、超长与截断。
- **Mac 原生**：传输与解析编进内核或明确的板级归档。
- **boot_b**：真实 QRTR 节点出现；记录真实服务公告。没有公告就记失败。禁止为了让列表非空而注册假 QMI 服务。
- **退出**：至少一条目标传输上的真实服务观察成立。此时仍无 GNSS 定位，无 SNS 样本，无原版 locationd 消费。

P1 把 modem QRTR 与 SLPI QRTR 分成两个子门。一个出现不证明另一个出现。

### P2 — GNSS 引擎挂接与真实卫星 / 定位证据

- **进入条件**：P1 modem QRTR 子门通过；现场确认存在真实 GNSS/LOC 类服务。服务号以现场公告为准。
- **文件（将来）**：GNSS/QMI 客户端、会话状态机、失败可见的引擎启动。
- **主机**：会话状态、超时、错误 TLV、无卫星与引擎拒绝路径。
- **Mac 原生**：客户端按 20H392 头文件编译进候选内核。
- **boot_b**：真实引擎会话；出现真实卫星观测，或坐标随真实位移变化。室内无卫星、引擎拒绝、modem 崩溃都记真实失败。禁止注入坐标。
- **退出**：有一份封存的真实 GNSS 测量。此时仍不算原版地图/设置页已消费。

### P3 — 原版 locationd / CoreLocation 消费真实定位

- **进入条件**：P2 真实测量成立；P0 ABI 表仍有效。
- **文件（将来）**：20H392 桥、必要 prelink roots、定位相关 ADT。
- **主机**：桥接失败路径、权限拒绝、无定位时的真实错误。
- **Mac 原生**：prelink 含所需 20H392 组件；selector/结构审计。
- **boot_b**：原版 locationd/CoreLocation 读到与 P2 同类的真实测量。`locationd` 存活、迁移等待结束、设置页出现定位开关，都不算通过。若再次出现数据库 I/O `EPERM`，保留失败，不降保护类。
- **退出**：原版栈消费了真实 GNSS。隐私拒绝路径保持拒绝。

### P4 — SNS / SLPI 挂接与真实传感器样本

- **进入条件**：P0 完成。不自动等待 P2/P3；若 SLPI 启动失败，本阶段停在真实失败。
- **文件（将来）**：SLPI 启动或附着、SLPI QRTR、SNS 客户端、20H392 HID/CoreMotion 桥。
- **主机**：SNS/QMI 解析、样本边界、静止与运动夹具必须标明 synthetic；畸形包拒绝。
- **Mac 原生**：按 20H392 HID/传感器 ABI 编译。禁止套用 QcomQshSensors 或 fuxi HID 匹配。
- **boot_b**：真实 SLPI/SSC 运行证据；真实加速度或角速度样本随设备运动变化。需要时再分别验收磁力计、光线、接近。IRQ 计数、HID 节点出现、固定样本都不算通过。
- **退出**：至少一类真实运动传感器样本成立。其他传感器分门另记。

### P5 — 重启、失败、隐私/权限、冷启动

- **进入条件**：P3 或 P4 至少有一门曾真实通过；未通过的门保持未通过。
- **boot_b**：冷启动后重复已通过的门；关闭定位权限后原版栈真实拒绝；传感器在无需求时不伪造样本；modem 或 SLPI 崩溃后上报并恢复，不关闭崩溃报告。
- **退出**：重复性成立。长稳与功耗另记。失败保持失败。

## 8. 安全

- 只使用确认设备与 `boot_b`。
- 不格式化、不重分区、不覆盖 userdata。
- 不把 modem / persist / EFS / NV 当开发写入目标。不写传感器校准分区。
- 保留硬件 Root/nonce、既有 class bank/systembag、加密 Data、原版 MACF/ACL/Sandbox、原版 watchdog。
- 不把真实失败改成成功，不屏蔽日志，不跳过初始化，不重建密钥，不降保护类。
- 不伪造定位，不注入坐标，不伪造传感器样本。
- 不为了让 locationd 数据库 I/O 成功而把 B 类降成 C/D。
- 不提交 IPSW、modem/SLPI/GNSS 固件、EFS、NV、传感器 registry blob、密钥或可刷镜像。
- 不触发已用尽的 PAS13/`PIPAGPU` 授权。
- 公开日志不写精确轨迹；资格记录用“坐标变化/卫星计数/样本变化”，原始高精度轨迹留在私有证据目录。

## 9. 验收

| 层 | 通过条件 | 不够格的现象 |
| --- | --- | --- |
| 主机 | QRTR/QMI/SNS 解析、边界、失败路径、畸形输入拒绝 | 只编译过、只跑了其他设备的自带模型 |
| Mac 原生 | 20H392 ABI、prelink 闭包、selector/结构审计 | 链上了 21H461/sheng/fuxi 桥、或只看到 archive 产出 |
| 实机 QMI | 真实 QRTR 流量与真实服务应答 | 服务注册、假节点、日志变少 |
| 实机 GNSS | 真实卫星证据，或坐标随真实位移变化 | `locationd` 存活、CoreLocation 等待日志、注入坐标 |
| 实机 SNS | 真实样本随运动/遮挡/光照变化 | SNS IRQ、HID 节点出现、固定样本 |
| 实机原版栈 | 原版 locationd/CoreLocation 或原版传感器客户端消费上述真实数据 | 进程存活、权限页能打开 |

三层证据分开保存。主机测试通过不是实机通过。Mac 构建通过不是 GNSS 定位。

## 10. 开放问题与阻塞

1. 20H392 定位与传感器 kext、UserClient ABI 尚未回读。本环境没有钉死的 kernelcache。
2. kebab GNSS/QMI/SNS 驱动不在树内。
3. GNSS 是否完全由 SDX55M 托管，需本机 QRTR 公告与卫星证据确认。公开 DTS 没有独立 GNSS PIL 节点，但这不是本机测量。
4. 基带计划尚未实施；modem 未起来时，modem 托管 GNSS/QMI 不能开始。
5. SLPI 是否需要 iOS 自己做 PAS 12 启动，以及 `adspslpi_region` 是否仍被固件保留，尚未在本端口核对。
6. 本机实际传感器芯片与 DTS 双源描述是否一致，未知。
7. SNS registry / 校准来源与 `persist` 只读策略尚未盘点。禁止写 persist。
8. FastRPC 是否为 SNS 必要前置，未知。
9. 历史 4K locationd B 类 I/O 失败与后来的 B 类存储记录，都还没有在当前 16K 主线上重新资格化。
10. 当前显示 / SpringBoard 收尾未完成；人工观察定位或自动旋转可能仍受显示状态限制。
11. QCA6390 Wi-Fi 也使用 MHI/QRTR，但那是 PCIe0 边。实施时必须避免和 modem/SLPI QRTR 抢同一套未审计代码。

## 11. 本轮明确未做

- 没有实现 GNSS、QMI、QRTR、MHI、SLPI 或 SNS 驱动。
- 没有把任何 UniXNU 基带或传感器组件加入 `board.toml` 或 prelink。
- 没有构建、没有刷机、没有触碰手机。
- 没有读写 modem / persist / EFS / NV。
- 没有把定位、QMI 或传感器写成已工作。
- 没有改写历史 locationd / CoreLocation 证据。
