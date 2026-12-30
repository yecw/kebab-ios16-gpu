# kebab Wi-Fi 功能计划

日期：2026-12-30（Asia/Shanghai）。基线：`orig-display-migration` @ `ac19788000534d6ae8686fbc83a27172eaa452cb`。

**Wi-Fi 尚未实现，也尚未资格化。** 本文件只根据当前代码和有来源的硬件资料写实施计划。本轮没有写驱动，没有构建，没有刷机，没有碰手机。

Setup 停在「选取Wi-Fi网络」、离线跳过网络、`wifid` 存活、或 `ioreg` 出现节点，都不算 Wi-Fi 可用。

蓝牙、基带、电池、音量 HUD 计划由其他分支负责。本文件只交叉引用共享的 QCA6390 电源事实，不改那些计划。

## 1. 目标与非目标

### 目标

在 OnePlus 8T / kebab / SM8250 上，让钉死的 iOS 16.7.16（20H392）原版 Wi-Fi 栈真正用上本机组合射频：

1. 按本机电源、时钟和总线把 QCA6390 WLAN 上电。
2. 加载与本机控制器版本匹配的固件和板级校准。
3. 发布本机真实 MAC，不编造地址。
4. 扫描到周围真实 SSID。
5. 关联到用户选择的真实网络。
6. 通过原版网络栈拿到真实 IP。
7. 完成双向数据传输。

验收必须同时具备主机测试、Mac 原生构建证据和确认设备上的 `boot_b` 实机证据。三层分开记录。

### 非目标

- 用蓝牙代替 Wi-Fi。
- 蜂窝网络、IMS、热点完整产品化、Wi-Fi Display。
- 伪造 SSID 列表、伪造关联成功、伪造 DHCP。
- 为了跳过 Setup 而假装 Wi-Fi 已工作。
- 把 iOS 17 / 21H461 / sheng 的私有虚表或 WCN7850 驱动拷到 20H392。
- 把 Broadcom `AppleBCMWLAN` 固件或 d22ap `wifi-chipset=4357` 当成 kebab 射频。
- 本轮实施驱动、打包固件 blob、改 userdata。

## 2. 当前代码盘点

以下结论来自 `ac19788` 工作树，不是历史口头状态。

### 2.1 已有、但不是 WLAN 驱动的材料

| 路径 | 当前内容 | 和 Wi-Fi 的关系 |
| --- | --- | --- |
| `porting.toml` `[[area]] id = "network"` | `status = "planned"`，`components = []`，`paths = ["README.md", "patches/xnu-8796-kebab/*wlan*"]`，`configuration = ["当前组件清单未选择无线驱动。"]`，`findings = ["现有记录未验收 Wi-Fi 或蜂窝网络。"]` | 记录仍把网络标为计划中。对 `patches/xnu-8796-kebab/` 做 `*wlan*` 查找，当前 **0** 个文件。 |
| `components.toml` | 有 `Ath12kWifi`（`drivers/Ath12kWifi`，硬件写 `ath12k PCI devices, qcc2072, qcn9274, and wcn7850`，ABI `nw_abi`）和 `QcaBluetooth`（WCN7850 UART，`verified_devices = ["sheng"]`） | 这是 UniXNU 目录项，**没有**被 kebab 选为当前 WLAN 驱动。`Ath12kWifi` 面向 WCN7850/ath12k，不能直接当 kebab QCA6390 方案。 |
| `feeds.toml` | 当前预链接 kit 指向 GFander 的 20H392 `scripts/p1-run/prelink-fix` | 没有 WLAN 组件选择。 |
| `board.toml` `[os_overrides."ios-16.7.16-20H392".kernel.prelink]` | roots 为 APFS、AMFI、压缩、watchdog、sandbox、FairPlay、IOTextEncryptionFamily、IOHIDFamily、IOHIDEventDriver、IOSurface、IOGPUFamily、IOMobileGraphicsFamily。`kernelcache_sha256 = "2ec297bac95bcba01046fd0148e97e7e5885c05a6c18827f39f534ba375c1221"` | **没有** `IO80211*`、`IONetworkingFamily` 或任何 WLAN kext。 |
| `README.md` | 当前预链接 32 个组件，写的是原版显示栈 | 当前首页没有 Wi-Fi 验收。 |
| `scripts/make-kebab-adt.py` | 发布 `kebab-spmi`、`kebab-geni13`、`chosen`、`kebab-ufs`、`gic`、`timer`、`ufshc` 等 | **没有** WLAN、PCIe、`mac-address-wifi0`、`wlan`、`marconi-wifi` 节点。 |
| `configs/d22ap-product.json` | `"wifi-chipset": "4357"` | 这是供体 iPhone X / d22ap 产品身份，不是 kebab 射频型号。 |
| `firmware/` | `KebabFwLog*`、`KebabRpmhProbeDxe*` | **没有** WLAN 固件。 |
| `drivers/` | `Adreno650`、`DarwinBoot`、`GopFramebuffer`、`KebabCPU`、`KebabEarlyConsole` | **没有** WLAN 或 PCIe 驱动目录。 |
| `patches/xnu-8796-kebab/` | 478 个板级补丁 | 文件名中没有 `wlan` / `wifi` / `pcie` / `cnss` / `ath11`。 |
| `docs/qualification/0424/bluetooth-19805-dtbo-profile.json` | 板型 19805 的 DTBO 抽出 `bt_qca6390`、GPIO21/124、共享电源 | 这是蓝牙 overlay 收据，不是 WLAN 资格。DTBO 哈希 `f320296be326aa80453856d3fd3eec1c1ed7e9a145511c68899823db4c8aba51`。 |

### 2.2 历史现场，不是当前 16K 资格

| 记录 | 当时事实 | 不能推出的结论 |
| --- | --- | --- |
| `docs/16K-BRING-UP-20261203.md` 2026-12-04 20:21 | Setup 卡在选 Wi-Fi；系统仍活；FairPlay 查 `mac-address-wifi0` / `wlan` / `marconi-wifi` 失败；当时没有 Wi-Fi bring-up；明确不做假 Wi-Fi | 不能把后来离线跳过 Setup 写成网络完成。 |
| `docs/qualification/0482/0482-fairplay-services-observations.json` | `mac-address-wifi0` 为 registry-property 失败；`wlan`、`marconi-wifi` 为 matching-service 失败 | 失败是真实缺口，不是可以改成成功的查询。 |
| `docs/qualification/0485/0485-shell-frame-ui-waits-symbolicated.json` | SpringBoard 栈里出现 `-[SBWiFiManager _runManagerCallbackThread]` 和 `WiFiKit` | 用户态 Wi-Fi 框架被加载，不等于射频工作。 |
| `docs/OFFLINE-SETUP-0536.md` | 离线初始化跳过网络页；文末写明 Wi-Fi/蜂窝仍未实现 | 进入桌面不是 Wi-Fi 里程碑。 |
| `docs/STATUS.md` | 0544/0536 段落写网络未验收；0485 历史表没有把网络标成通过；0526 附近记录 Setup 进入「选取Wi-Fi网络」 | 历史表保持原文。当前网络仍未资格化。 |
| 蓝牙文档 `docs/BLUETOOTH-*-20261031.md` 与 `docs/qualification/0398`、`0422`、`0424` | 4K 时代保存了 QCA6390 蓝牙侧 UART、固件只读、Command DB、板型 19805 | 这些收据不是 Wi-Fi 资格，也不是当前 `orig-display-migration` 16K 资格。 |

### 2.3 明确缺失

当前树缺少下面这些实施件。后续阶段按此补齐，本轮不创建驱动代码。

1. kebab QCA6390 WLAN 驱动，或任何已选中的板级无线组件。
2. SM8250 PCIe0 主机驱动、MHI、QRTR/QMI WLFW 通路。
3. WLAN 电源/时钟/GPIO 与蓝牙共享的 RPMh 票据聚合。
4. 生产 ADT 中的 PCIe/WLAN 节点，以及原版栈需要的 MAC / 接口属性。
5. `board.toml` 预链接根中的原版网络 family（具体 bundle id 必须在 Mac 上回读 20H392 供体后才能写死）。
6. 本机 WLAN 固件、BDF、校准、MAC 文件的只读清单和哈希。仓库不得提交这些 blob。
7. 主机测试：固件边界、MAC 解析、扫描/关联失败路径。
8. `boot_b` 上的真实扫描、关联、DHCP 和双向数据证据。

## 3. 硬件路径

只记录有来源的事实。本轮没有在 16K 实机上测量 PCIe 链路、固件下载或 RF。

### 3.1 芯片与总线

任务备忘里「kebab 通常是 WCN399x」与本仓库和公开板级资料不符。当前应采用的结论是：

- 组合芯片是 **QCA6390**（蓝牙文档称 Hastings），WLAN 与蓝牙同芯片。
- 本仓库 DTBO：`docs/qualification/0424/bluetooth-19805-dtbo-profile.json` 的 19805 条目含 `bt_qca6390`，`compatible = "qca,qca6390"`。
- Lineage 内核 `98a7970af93b7e01ee77156e7fa0eb7e059a57f0`：
  - `arch/arm64/boot/dts/vendor/qcom/kona.dtsi`：`wlan: qcom,cnss-qca6390@b0000000`，`compatible = "qcom,cnss-qca6390"`。
  - `arch/arm64/boot/dts/vendor/oplus/kebab/kona-mtp.dtsi`：覆盖 `&wlan` 的 DIG 电源，并声明 `bluetooth: bt_qca6390`。
- PCI ID 来自同提交 `drivers/net/wireless/cnss2/bus.h`：`QCA6390_VENDOR_ID 0x17CB`，`QCA6390_DEVICE_ID 0x1101`。
- WLAN 数据面走 **PCIe0**，不是 SNOC，也不是 WCN399x 的 UART/SDIO 老路径。`kona.dtsi` 中 `qcom,wlan-rc-num = <0>`，`&pcie0_rp` 下挂 `cnss_pci`。
- 蓝牙走 SE6 UART。见 `docs/BLUETOOTH-UART-20261031.md`。

不要把 sheng / WCN7850 / ath12k 的 PCIe 或固件布局套到 kebab。

### 3.2 电源、时钟、GPIO

来源优先级：本仓库 0424 DTBO 与蓝牙归档 > kebab/oplus 设备树 > 通用 `kona.dtsi`。通用 MTP 默认值如果被 kebab overlay 改掉，以 kebab overlay 为准。

| 资源 | 有来源的值 | 来源 | 本轮 16K 实测 |
| --- | --- | --- | --- |
| WLAN_EN | GPIO20 | `kona.dtsi` `wlan-en-gpio = <&tlmm 20 0>` | 未测 |
| BT_EN | GPIO21 | 0424 DTBO `qca,bt-reset-gpio` = `0x15`；kebab DTS | 蓝牙历史资料，非当前 Wi-Fi 资格 |
| SW_CTRL | GPIO124 | 0424 DTBO `0x7c`；kebab DTS | 同上 |
| oplus 从 WLAN 节点删除 BT_EN/SW_CTRL | `/delete-property/ qcom,bt-en-gpio` 与 `qcom,sw-ctrl-gpio` | `oplus/kona.dtsi` | 说明这两脚由蓝牙节点拥有，WLAN 驱动不能再抢 |
| AON | `pm8150_s6` 950000 µV | `kona.dtsi`；0424 蓝牙 AON 同 rail | Command DB `smpa6=0x40200` 是蓝牙阶段只读发现 |
| DIG，kebab | `pm8150_s6` 950000 µV | kebab `kona-mtp.dtsi` 覆盖 `&wlan` | 未测 |
| DIG，通用 kona MTP 默认 | `pm8009_s2` | `kona.dtsi` | **不要**用这个默认值做 kebab |
| 0424 DTBO 蓝牙 DIG | 19805 条目为 `pm8150_s6`；entry 0 仍写 `pm8009_s2` | 0424 JSON | 必须继续用实机板型 19805，不能合并四个 overlay |
| IO | `pm8150_s4` 1800000 µV | `kona.dtsi` | 未测 |
| RFA1 | `pm8150_s5`；oplus 把范围扩到 1900000–2040000 | `kona.dtsi` + `oplus/kona.dtsi` | 蓝牙 RFA1 同 rail |
| RFA2 | `pm8150a_s8` 1350000 µV | 同上 | 蓝牙 RFA2 同 rail |
| 天线开关 | `pm8150a_l5` 1800000 µV | `kona.dtsi` | 未测 |
| cmd_db | `smpf2` | `kona.dtsi` `qcom,cmd_db_name` | 0421/0422 查过 smpa5/smpa6/smpc8，**没有**本仓库的 smpf2 收据 |
| PCIe0 | `qcom,pcie@1c00000` | `kona-pcie.dtsi` | 本仓库无 PCIe 驱动，未测链路 |
| PCIe PARF/PHY | `0x01c00000` / `0x01c06000` 等 | 同上 | 未测 |
| PERST / WAKE | GPIO79 / GPIO81 | 同上 | 未测 |
| PCIe 时钟 | 含 `GCC_PCIE_0_*`、`GCC_PCIE_WIFI_CLKREF_EN` | 同上 | 未测 |
| PCIe 供电 | `pcie_0_gdsc`、`pm8150_l9`、`pm8150_l5`、`VDD_CX` | 同上 | 未测 |
| SMMU | SID `0x1c00` | 同上 | 未测 |
| `pil_wlan_fw_mem` | oplus 改为 `0x8e100000` / `0x100000`；通用 kona 默认 `0x86700000` | `oplus/kona.dtsi` vs `kona.dtsi` | 未测；实施时以 kebab/oplus 为准并再对 DTB |
| `cnss_wlan_mem` | oplus 把 size 改为 `0x1C00000`；通用 kona 默认 `0x1400000` | 同上 | 未测 |

`kona.dtsi` 还给出 `qcom,smmu-s1-enable`、`cnss-daemon-support`、`qcom,set-wlaon-pwr-ctrl`。这些是 Android cnss2 属性，iOS 驱动要自己实现等价的电源和 DMA 约束，不能把 Android 属性名直接当成 20H392 ABI。

### 3.3 固件、板级数据和 MAC

**本仓库当前没有任何 WLAN 固件文件，本轮也没有从手机读出哈希。** 下面只列公开参考里出现过的名字，P0 必须在本机 persist/vendor/firmware 上重新盘点。不得把参考名直接写成已确认的本机文件。

| 用途 | 公开参考中的名字 | 来源 | 本机状态 |
| --- | --- | --- | --- |
| 固件目录前缀 | `qca6390/` | Lineage `cnss2/pci.c` `QCA6390_PATH_PREFIX` | 未盘点 |
| M3 | `m3.bin`，可带 `qca6390/` 前缀 | 同上 `DEFAULT_M3_FILE_NAME` | 未盘点 |
| 主固件 | QCA6390 且 major version ≥ 2 时用 `amss20.bin`；默认名还有 `amss.bin` | 同上 `FW_V2_FILE_NAME` / `DEFAULT_FW_FILE_NAME` | 未盘点；必须先读本机 ROM/FW 版本 |
| BDF | `bdwlan.elf`，以及 `bdwlan.e%02x` 等 board-id 变体 | Lineage `cnss2/qmi.c`；kebab `proprietary-files.txt` 列出 `odm/etc/wifi/bdwlan.elf` | 未盘点 |
| 校准搜索路径 | persist `/mnt/vendor/persist/`，ODM `/odm/etc/wifi/` | 同 `qmi.c` 的 `OPLUS_FEATURE_WIFI_BDF` | 未盘点 |
| MAC | oplus `use-nv-mac`；mission 模式会等待固件 MAC ready | `oplus/kona.dtsi`；`cnss2/qmi.c` | 未读取 |
| MAC 文件 | Lineage `sm8250-common` `Android.bp` 把 `firmware/wlan/qca_cld/wlan_mac.bin` 链到 `/mnt/vendor/persist/qca6390/wlan_mac.bin` | [Android.bp](https://github.com/LineageOS/android_device_oneplus_sm8250-common/blob/lineage-21/Android.bp) | 本机 persist 未读；禁止发布 MAC 或 blob |
| 配置 | `WCNSS_qcom_cfg.ini` 链到 `/odm/vendor/etc/wifi/WCNSS_qcom_cfg.ini` | 同上；`sm8250-common` proprietary-files | Android 配置，不是 iOS 接口 |
| 蓝牙固件对照 | `htbtfw20.tlv`、`htnv20.bin` | `docs/BLUETOOTH-FIRMWARE-20261031.md` | 只属于蓝牙，不能拿来当 WLAN 固件 |

Linux `ath11k` 的 `ath11k/QCA6390/hw2.0/{amss.bin,board-2.bin,m3.bin}` 是另一套公开布局，**不能**自动当成 kebab Android 或 iOS 的文件名。

社区日志里出现过 kebab 加载 `qca6390/amss20.bin`，这只能作为 P0 盘点线索。本计划不把它写成已核对的本机哈希。

### 3.4 与蓝牙共享的资源

Wi-Fi 和蓝牙共用 QCA6390，因此也共用：

- `pm8150_s6`（AON，kebab 上 DIG 也走这条）
- `pm8150_s5`、`pm8150a_s8`
- GPIO21、GPIO124
- 上电时序：Lineage `bluetooth-power.c` 会考虑 WLAN reset；`docs/BLUETOOTH-LINEAGE-COMPARISON-20261031.md` 已记录这一点

约束：

- WLAN 实施不得破坏现有触摸电源白名单，也不得直接投票 TCS0。
- 共享 rail 必须做有所有权的聚合和真实 PMIC 回读。蓝牙延期期间，Wi-Fi 可以持有 WLAN 需要的票，但不能把共享 rail 关到让后续蓝牙无法恢复，也不能假装蓝牙已经可用。
- GPIO21/124 仍归蓝牙控制器生命周期。oplus 已从 WLAN 节点删掉这两脚。
- 0424 的 Command DB / SMEM / TCSR 收据可以当只读参考，必须在当前 16K 内核上重做，不能直接当成 Wi-Fi 已上电。

### 3.5 仍未知

- 本机当前槽的 WLAN 固件、BDF、`wlan_mac.bin` 是否存在，以及 SHA-256。
- 本机 QCA6390 ROM / MHI 版本是否满足 `amss20.bin` 分支。
- 16K 内核下 PCIe0 链路、SMMU、MHI 是否能建立。
- `smpf2` 在本机 Command DB 中的真实地址。
- 原版 20H392 到底匹配哪些 ADT 属性名。FairPlay 失败名只是线索。
- 冷启动后 ABL/UEFI 是否已把 PCIe0 或 QCA6390 留在未知状态。

## 4. iOS / 20H392 软件路径

### 4.1 供体栈：本环境未能回读

`board.toml` 钉死的 20H392 kernelcache SHA-256 是 `2ec297bac95bcba01046fd0148e97e7e5885c05a6c18827f39f534ba375c1221`。当前 Ubuntu 环境 **没有** 这份 kernelcache，也没有 IPSW。因此本计划 **不** 把下列名称写成已核对的 20H392 事实：

- `com.apple.iokit.IO80211Family` / `IO80211FamilyV2`
- `com.apple.driver.AppleBCMWLANCore`
- `com.apple.driver.AppleBCMWLANBusInterfacePCIe` 或 `...SDIO`
- `IONetworkingFamily`
- DriverKit `com.apple.DriverKit-AppleBCMWLAN`

公开资料只能说明方向，不能代替 Mac 回读：

- 供体产品身份是 iPhone X / d22ap，`configs/d22ap-product.json` 写 `wifi-chipset=4357`，即 Broadcom 4357。
- 历史 iOS kernelcache 常见 `IO80211Family` + `AppleBCMWLANCore`。见 [The iPhone Wiki Kernelcache](https://www.theiphonewiki.com/wiki/Kernelcache)。
- A11 的 iOS 16.7 20H392 kernelcache 仍是 prelinked FAT，不是后期 fileset。见 [ipsw-parser kernelcache](https://doronz88.github.io/ipsw_parser/internals/kernelcache/)。
- iOS 16 以后部分设备把 Broadcom 固件放到 DriverKit dext。见 [Orchard firmware recipes](https://github.com/OrchardLinux/orchard/blob/main/docs/firmware-recipes.md)。d22ap 20H392 是否如此，必须在 Mac 上查。

P0 在 Mac 上必须完成：

1. 核对供体 kernelcache 哈希与 `board.toml` 一致。
2. 列出全部 Wi-Fi 相关 kext/dext、Info.plist 匹配键、IOClass、依赖。
3. 反汇编或至少符号核对：`wifid`、`configd`、`Apple80211`、`WiFiKit`、`SBWiFiManager` 打开的服务名和用户客户端选择子。
4. 记录 20H392 的 `IO80211Controller` / `IO80211Interface` / Ethernet 接口发布方式、扫描结果格式、关联状态机。
5. 记录 FairPlay、MobileGestalt、`/chosen` 对 `mac-address-wifi0` 的真实消费者。
6. 确认哪些 20H392 入口是稳定 KPI，哪些是私有虚表。私有虚表只能按 20H392 供体测量，不能从 21H461 或 24A446 抄。

### 4.2 板级驱动应怎样接到原版栈

目标是原版用户态继续走自己的 Wi-Fi 栈。板级代码只提供 kebab 硬件后端。

建议分层，名称等 P0 锁定后再定：

1. **PCIe/MHI/QMI 传输**：把 QCA6390 从复位带到固件 ready。
2. **WLAN 核心**：固件命令、扫描、关联、密钥、数据帧。可以参考公开 cnss2/ath11k 的硬件顺序，但输出必须是 20H392 原版接口。
3. **IOKit 发布**：按 P0 测到的 20H392 匹配方式发布控制器和接口，提供真实 MAC、链路状态、扫描结果。
4. **BSD 网络**：走原版 `IONetworkingFamily` / 接口 attach / DHCP，不另写一套假 `en0`。

禁止：

- 为让 Setup 往下走而注册空 `wlan` 服务。
- 把 d22ap 的 `4357` 或 Broadcom 固件路径留在 kebab ADT 里冒充本机芯片。
- 把 `Ath12kWifi` 的 `nw_abi` 或 sheng 24A446 接口直接链进 20H392。
- 在内核里伪造扫描缓存。

FairPlay 当前查不到 `mac-address-wifi0`、`wlan`、`marconi-wifi`。P3 若发布这些名字，必须对应真实硬件身份；查不到时继续失败，不改 FairPlay 返回值。

### 4.3 20H392 ABI 风险

- 显示迁移已经证明：同一选择子在 20H392 和更新系统上的参数个数可以不同。Wi-Fi 用户客户端必须按 20H392 实测，不能按 iOS 17 头文件。
- 16 KiB 页会影响固件 DMA、MHI ring、IOMMU 映射。Linux 4 KiB 页代码不能原样搬。
- 原版 sandbox / MACF 会限制 `wifid` 打开的用户客户端。不能为了连通而放宽策略。
- 预链接目前没有网络 family。加入原版 kext 时要重新做 watchdog 映射和存储 ABI 审计，避免重演显示迁移里的重复类或错误 slide。
- 供体身份仍是 iPhone10,3 / D22AP。Wi-Fi 属性要满足原版消费者，同时不能靠改产品身份假装成另一台已激活的 iPhone。

## 5. 官方与社区对照

| 来源 | 能用什么 | 不能用什么 |
| --- | --- | --- |
| 本仓库蓝牙归档 | QCA6390 组合芯片、19805 电源、GPIO21/124、SE6、固件只读方法 | 把 UART 回环或固件读取写成 Wi-Fi 或蓝牙完成 |
| [UniXNU Ath12kWifi](https://github.com/UniXNU/Ath12kWifi) | 了解 UniXNU 如何把 ath12k 接到 Apple 栈 | 硬件是 WCN7850/ath12k，ABI 是 `nw_abi`，`components.toml` 未把它选给 kebab |
| [UniXNU QcaBluetooth](https://github.com/UniXNU/QcaBluetooth) | 了解另一台设备的 QCA UART 蓝牙接法 | 面向 WCN7850 / sheng / 24A446 |
| [UniXNU 移植指南](https://unixnu.com/zh/porting/) | 设备仓、组件、预链接流程 | 不提供 kebab QCA6390 的 20H392 驱动 |
| Lineage `android_kernel_oneplus_sm8250` @ `98a7970` | DTS、PCIe、cnss2、电源、GPIO、固件名线索 | Android cnss2/qcacld HAL 不能代替 iOS ABI |
| Lineage `android_device_oneplus_kebab` `proprietary-files.txt` | `odm/etc/wifi/bdwlan.elf` | 专有 blob 不进本仓库 |
| Lineage `android_device_oneplus_sm8250-common` | MAC 与 `WCNSS_qcom_cfg.ini` 符号链接、`cnss-daemon` | 用户态 Android 服务 |
| GFander `UniXNU-kebab` | 本仓历史来源 | 默认分支代码搜索未找到 `wlan`/`wifi`/`qca6390`/`Ath12k` 驱动。不能假设上游已有 kebab WLAN |

对照用 URL：

- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/98a7970af93b7e01ee77156e7fa0eb7e059a57f0/arch/arm64/boot/dts/vendor/qcom/kona.dtsi
- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/98a7970af93b7e01ee77156e7fa0eb7e059a57f0/arch/arm64/boot/dts/vendor/qcom/kona-pcie.dtsi
- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/98a7970af93b7e01ee77156e7fa0eb7e059a57f0/arch/arm64/boot/dts/vendor/oplus/kona.dtsi
- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/98a7970af93b7e01ee77156e7fa0eb7e059a57f0/arch/arm64/boot/dts/vendor/oplus/kebab/kona-mtp.dtsi
- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/98a7970af93b7e01ee77156e7fa0eb7e059a57f0/drivers/net/wireless/cnss2/pci.c
- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/98a7970af93b7e01ee77156e7fa0eb7e059a57f0/drivers/net/wireless/cnss2/qmi.c
- https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/98a7970af93b7e01ee77156e7fa0eb7e059a57f0/drivers/net/wireless/cnss2/bus.h
- https://github.com/LineageOS/android_device_oneplus_kebab/blob/lineage-21/proprietary-files.txt
- https://github.com/LineageOS/android_device_oneplus_sm8250-common/blob/lineage-21/proprietary-files.txt
- https://github.com/UniXNU/Ath12kWifi
- https://github.com/yecw/kebab-ios16-gpu

## 6. 实施顺序

1. **现在**：只保留本计划。当前主线仍是 `orig-display-migration` 的原版显示和可观察 SpringBoard。`HANDOFF-ORIG-DISPLAY-MIGRATION.md` 与首页写明显示收尾、GPU 接入、背光和桌面确认仍未完成。
2. **实施 Wi-Fi**：默认排在当前显示 / SpringBoard 收尾之后。若机主之后改优先级，以机主书面决定为准。
3. **离线 Setup**：0536 跳过网络只是历史桌面路径，不是 Wi-Fi 里程碑，也不能再靠改 Data 假装已经联网。
4. **蓝牙**：继续延期。Wi-Fi 实施时必须给共享电源留聚合接口，但不在本计划里宣布蓝牙完成。
5. 每一阶段都分开写：主机测试、Mac 原生构建、`boot_b` 实机。缺一层就停在那一层。

## 7. 分阶段计划

### P0 盘点当前 16K 树、供体 kext、板级资源和固件哈希

**进入条件：** 本计划已合并或机主同意按此执行；Mac 能读到钉死的 20H392 供体；有确认设备和只读能力。本阶段仍可不刷 Wi-Fi 镜像。

**工作：**

- 再核对本树仍然没有 WLAN 驱动、没有 `*wlan*` 补丁、`components.toml` 未选 kebab 无线组件。
- Mac 回读 20H392 kernelcache / System 中的 Wi-Fi kext、dext、守护进程和匹配键。
- 只读抽出本机 DTB/DTBO 的 WLAN/PCIe 节点，核对第 3 节表格。
- 只读列出本机 persist/vendor/odm/firmware 中的 WLAN 文件名、大小、SHA-256。哈希可进资格 JSON；blob 留在本地，不提交。
- 只读记录 MAC 文件是否存在、长度是否可解析。公开计划不写完整 MAC。
- 在当前 16K 内核上重做必要的 Command DB 只读查询，至少覆盖 WLAN 将用到的 `smpf2` 与共享 rail，不投票。

**主机测试：** 清单解析器拒绝缺文件、截断、哈希不符、MAC 长度错误。

**Mac 原生：** 无新驱动也可以；若只加工具，记录工具哈希。

**boot_b 验收：** 只读盘点日志。没有链路、没有扫描。手机保持可回到当前显示镜像。

**退出：** 形成「供体接口清单 + 本机资源清单 + 未知项」。缺供体就停，不编造 kext 列表。

### P1 电源、时钟、总线 bring-up，不声称扫描

**进入条件：** P0 清单完成；显示主线不再被 Wi-Fi 实验打断，或机主明确允许并行；共享 RPMh 投票方案已通过主机测试。

**工作：**

- 实现 PCIe0 时钟、复位、PERST/WAKE、SMMU。
- 按 19805/kebab overlay 给 WLAN 上电，聚合 `pm8150_s6/s5` 与 `pm8150a_s8`。
- 拉 GPIO20，枚举 PCIe，读到 `17cb:1101`。
- 失败返回真实错误，保留日志。

**主机测试：** 电源状态机、共享票计数、错误注入、禁止在未持有票时关 rail。

**Mac 原生：** 驱动能链进当前 16K 内核，预链接不破坏现有 32 组件和 watchdog 映射。

**boot_b 验收：** 串口看到真实上电、真实 PCI ID、失败可恢复。不得出现扫描结果。蓝牙若仍延期，记录共享 rail 状态，不测蓝牙扫描。

### P2 固件下载和 MAC 身份

**进入条件：** P1 在 `boot_b` 枚举到真实 QCA6390；P0 已固定本机固件哈希。

**工作：**

- 按本机 FW 版本选择固件，优先核对本机是否走 `amss20.bin` 分支。
- 下载 M3、主固件、匹配的 BDF。
- 按 `use-nv-mac` 取得真实 MAC。读失败就失败，不生成随机 MAC，不使用 d22ap 占位地址。
- 把 MAC 放进原版消费者需要的属性，属性名以 P0 为准。

**主机测试：** 固件边界、分段下载、版本不匹配拒绝、MAC 解析、全 0 / 组播地址拒绝。

**Mac 原生：** 固件加载对象布局、DMA 对齐按 16 KiB 页检查。

**boot_b 验收：** 固件 ready 和 MAC 与只读盘点一致。仍不声称 Settings 能扫描。

### P3 接到原版 IO80211 / 20H392 网络栈

**进入条件：** P2 固件 ready；P0 已锁定 20H392 发布接口。

**工作：**

- 按供体 ABI 发布控制器和接口。
- 需要时把原版网络 family 加进预链接，并重做 watchdog / 存储审计。
- 让原版 `wifid` 打开真实用户客户端。进程存活只作为观察，不当通过。

**主机测试：** 用户客户端选择子、错误长度、未关联时的状态。

**Mac 原生：** 20H392 虚表/选择子对照、预链接闭包、原版 kext 哈希不变。

**boot_b 验收：** 原版栈看见真实接口和真实 MAC。`ioreg` 有节点不够。Setup 或设置页若仍不能列出网络，本阶段不算完成。

### P4 设置里扫描、关联、DHCP、双向数据

**进入条件：** P3 原版栈已 attach；人工可观察原版 UI，或有等价的原版 `mobilewifitool`/`wifid` 证据加上屏幕确认。

**工作：**

- 扫描列出周围真实 SSID，并与另一台设备的扫描对照。
- 关联用户指定的真实网络，密码错误必须失败。
- DHCP 获得真实 IP、网关、DNS。
- 双向数据：至少一次真实 TCP 或 ICMP，并能从对端看到来自本机的流量。

**主机测试：** 扫描结果编码、关联失败、DHCP 超时。

**Mac 原生：** 无额外要求，沿用 P3 镜像资格。

**boot_b 验收：** 真实 SSID、真实关联、真实 IP、真实载荷。缺一项就失败。

### P5 冷启动、飞行模式/开关、错误恢复，禁止假成功

**进入条件：** P4 通过。

**工作：**

- 冷启动后仍能扫描和关联。
- Wi-Fi 开关、飞行模式与真实射频状态一致。
- 固件崩溃、关联失败、DHCP 失败走原版错误路径。
- 回归 Root/nonce、bank/systembag、加密 Data、MACF/ACL/Sandbox、watchdog。

**验收：** 上述动作都有实机记录。任何把失败改成成功的路径都拒绝合并。

## 8. 安全

- 只动确认设备的 `boot_b`。不格式化、不重新分区、不覆盖 userdata。
- 保留硬件 Root/nonce、既有 class bank/systembag、加密 Data、原版 MACF/ACL/Sandbox、原版 watchdog。
- 不跳过初始化，不屏蔽日志，不把真实失败改成成功，不降保护类，不重建密钥。
- 共享 WCN 电源必须聚合投票和回读，避免关掉仍被其他消费者需要的 rail，也不要为 Wi-Fi 去改触摸电源白名单。
- 不发布假 MAC，不假装关联成功，不提交固件 blob、persist 镜像、密钥或私人 Data。
- 同一 Mac 构建树只留一个构建者；同一设备只留一个串口主人。
- 不把 IPSW、专有二进制、可刷写固件打进 git。

## 9. 验收

| 层 | 通过条件 | 明确不够的现象 |
| --- | --- | --- |
| 主机 | 固件边界、MAC 解析、扫描/关联失败路径的生产代码测试；行为变异必须真失败 | 只编译过、只测替身却写成硬件通过 |
| Mac 原生 | 20H392 ABI 对照、预链接、原版组件哈希、镜像回读 | 只看到 Build Done |
| 实机 `boot_b` | 真实 SSID 列表、真实关联、真实 IP、真实双向载荷；冷启动可重复 | Setup 到达 Wi-Fi 页、`wifid` 存活、`ioreg` 有节点、日志变少、离线跳过网络 |

每阶段资格记录写明镜像哈希、设备槽位、时间窗口、失败项。历史 4K 蓝牙收据和 16K 显示收据继续保持原文，不改写成 Wi-Fi 证据。

## 10. 未决问题与阻塞

1. 当前主线仍是原版显示 / SpringBoard 收尾。Wi-Fi 实施默认让路。
2. 本环境没有 20H392 kernelcache，原版 Wi-Fi kext/dext 清单未锁定。
3. 本机 WLAN 固件、BDF、MAC 文件未做只读盘点。
4. 本仓库没有 PCIe、SMMU、MHI、QRTR 实现。
5. 共享 RPMh 投票在 4K 蓝牙阶段只做到只读发现，16K 上还没有 Wi-Fi 可用的电源后端。
6. `porting.toml` 的 `*wlan*` 路径目前匹配不到文件；在真正加入驱动前应保持 `planned`，不要改成 implemented。
7. FairPlay / MobileGestalt 需要哪些 Wi-Fi 属性，要等 P0 对照原版消费者。
8. 显示若仍不能稳定人工操作设置页，P4 的 UI 验收不能开始。
9. 蜂窝、官方 Apple 激活、完整 SEP 仍不在本计划内。没有 Wi-Fi 时，不能靠这些缺口的临时绕过宣布网络完成。

## 本轮边界

- 只新增/更新文档。
- 不实现驱动，不改 `components.toml` 去假装已选 WLAN。
- 不改 `porting.toml` 的 network 状态。
- 不碰手机，不跑设备测试。
