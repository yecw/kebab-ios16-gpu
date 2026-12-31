# 一加 8T 相机功能计划

本文只做计划。不实现驱动，不创建仓库，不修改设备仓、对齐仓或其他仓库。计划中不收录专有固件内容、密钥或私人数据。相机尚未实现，也未经实机验收。

证据分四层，后一层不能由前一层代替：

| 层 | 含义 | 不能据此声称 |
| --- | --- | --- |
| 源码证据 | 仓库文件、公开设备树、官方目录、公开内核驱动 | 本机已上电或已出图 |
| 主机测试 | 解析器、寄存器模型、坏输入拒绝、行为变异 | 硬件事务或像素 |
| 原生构建 | 对应编译单元、链接、预链接、镜像回读 | 实机采集 |
| 实机证据 | 指定镜像、命令、原始缓冲、人工画面、冷启动 | 把注册、日志变少或进程存活写成相机可用 |

## 1. 当前状态

### 1.1 本机仓库

活动设备仓是 `/agent/repos/kebab-ios16-gpu`，分支 `orig-display-migration`。对齐仓是 `/agent/repos/unixnu-kebab`。

源码核对结果：

- 两仓都没有相机、CSI、CCI、IFE/VFE、ICP 驱动，也没有相机补丁、相机 ADT 节点或 `porting.toml` 的 camera 区域。
- `/agent/repos/kebab-ios16-gpu/scripts/make-kebab-adt.py` 与 `/agent/repos/unixnu-kebab/dts/kebab.dts` 不含相机节点。`dts/kebab.dts` 自己写明它不是生产 ADT。
- `/agent/repos/kebab-ios16-gpu/components.toml` 与 `/agent/repos/unixnu-kebab/components.toml` 没有相机组件。
- `/agent/repos/unixnu-kebab/proprietary-files.txt` 只记录 20H392 kernelcache 与 A650 GPU 固件身份，没有相机固件条目。
- `/agent/repos/kebab-ios16-gpu/drivers/DarwinBoot/DarwinBootPkg/Driver/LoaderInputs.h` 识别保留内存名 `camera_region` / `camera-region`。这是加载器对保留区的处理，不是相机驱动。`/agent/repos/kebab-ios16-gpu/drivers/DarwinBoot/Test/test-loader-inputs.py` 里的 `camera_region@9b300000` 是合成夹具，不能当成本机保留区地址。
- `/agent/repos/kebab-ios16-gpu/configs/d22ap-product.json` 的 `camera` 节点是 iPhone 10,3 供体产品身份，不是 kebab 模组。
- `/agent/repos/kebab-ios16-gpu/docs/TOUCH-PHYSICAL-20261031.md` 只把“前置摄像头在上方”当作握持方向，没有采集证据。

`/agent/repos/kebab-ios16-gpu/docs/STATUS.md` 与 `/agent/repos/kebab-ios16-gpu/docs/DEVELOPMENT.md` 要求把源码/主机、实际构建、实机分开记录。`/agent/repos/kebab-ios16-gpu/HANDOFF-ORIG-DISPLAY-MIGRATION.md` 与 `/agent/repos/kebab-ios16-gpu/README.md` 是当前显示迁移事实来源。`/agent/repos/unixnu-kebab/docs/STATUS.md` 写明该仓本轮只做离线验证。

### 1.2 官方 UniXNU

[组件目录说明](https://unixnu.com/reference/components) 与官方 `components.toml`（2026-12-30 读取）列出 ArmCpu、GopFramebuffer、Adreno740、QcomIris、QcaBluetooth 等，没有相机、CSI 或 ISP 组件。官方移植目录有视频编解码页，没有独立相机适配页。

公开设备页：

- [kebab](https://unixnu.com/devices/kebab) 与 [kebab-stevedang67889](https://unixnu.com/devices/kebab-stevedang67889) 没有相机区域。
- 同为 SM8250 的 [alioth](https://unixnu.com/devices/alioth) 把 camera 标为 `planned`，并写明尚无板级组件、ADT 节点或 OS 服务。
- [enuma](https://unixnu.com/zh/devices/enuma) 记录了 SM8250-AC、iPadOS 17.7.11、4 KiB 页上的 OV8856 RAW10 与 CMIO 注册。Camera.app 内建绑定仍未完成。该记录不能移植为本机 16 KiB / 20H392 资格。
- [starlte](https://unixnu.com/devices/starlte) 的前置相机属于 HakiOS / Exynos，不是 UniXNU 组件，也不能当成本机证据。

结论：官方目录和本机两仓都还没有可选用的相机组件。

### 1.3 当前 bring-up 位置

相机现在不能开工实机步骤。它排在显示收尾、GPU 接入和存储可用之后，也排在“可用 SpringBoard”之后。蓝牙按既有决定延期到可用 SpringBoard 之后；相机与蓝牙同属后期外设，但相机还额外依赖预览显示、帧缓冲和可写 Data。

当前活动分支已记录的实机事实（显示迁移交接，2026-12-30）：

- 原版 `IOSurface`、`IOMobileGraphicsFamily`、`IOGPUFamily` 已预链接。
- `NativeLegacyDisplay` 经 GOP CPU 拷贝完成 25 次 swap / retirement。
- `SpringBoard`、`backboardd`、`aggregated` 进程存活。
- 前 4 个非黑帧是启动 logo/进度；后段帧与人工桌面确认仍待做。
- A650 尚未接到原版显示；Metal / GPU 合成未验收。
- 亮度控制在 `KebabFramebuffer` 停用后未恢复。

这些事实说明显示栈正在收尾，不能写成可用桌面，更不能写成相机可用。进程存活和 swap 计数都不是相机证据。

相机变得有用之前，必须已经分别成立：

1. **可用 SpringBoard**：人工确认锁屏/桌面可见，触摸可打开应用并返回。仅有进程列表不够。
2. **显示预览路径**：至少有一条能把相机帧送到面板的路径。当前 GOP CPU 呈现可以做第一版预览；GPU 合成不是第一帧 RAW 的前置，但是流畅预览和 Camera 应用体验的前置。
3. **GPU / IOSurface**：原版 IOSurface 必须能创建、映射并保持相机缓冲寿命。GPU 用于预览缩放和颜色转换时，须另有实机证据。
4. **存储**：System、Preboot、加密 Data 可挂载；拍照结果能写入 Data，冷启动后仍在。没有可写 Data，采集即使成功也不能形成可用相机。
5. **电源与恢复**：相机电源轨、时钟、SMMU 失败时不得破坏显示、存储、watchdog 或加密 Data。刷写仍只动已确认设备的 `boot_b`。

主机侧盘点、解析器和寄存器模型可以在上述门槛之前做。任何 CCI 读写、传感器上电、CSI 采集都必须等门槛满足，并另获当次实机授权。

## 2. 硬件

下列地址与连线来自公开材料，属于源码证据。本机尚未用 live DT、寄存器回读或传感器 ID 复核。实施前必须用本机原厂 DT/DTBO 再对一次。

### 2.1 板级模组

公开 LineageOS 内核 `kona-camera-sensor.dtsi`（kebab overlay 引入）给出五路模组：

| 位置 | 传感器 | cell-index | CSI PHY | CCI | MCLK | 附属 |
| --- | --- | --- | --- | --- | --- | --- |
| 后置主摄 | IMX586 | 0 | csiphy0 | CCI0 master 0 | MCLK0，GPIO94，19.2 MHz | 执行器、EEPROM、OIS（LC898124）、闪光灯 |
| 后置超广角 | IMX481 | 1 | csiphy1 | CCI0 master 1 | MCLK1，GPIO95 | EEPROM、闪光灯源 |
| 后置微距 | GC02M1B | 4 | csiphy2 | CCI0 master 1 | MCLK2 | EEPROM |
| 后置景深/微距类 | GC5035 | 3 | csiphy3 | CCI1 master 0 | MCLK3，GPIO97 | EEPROM |
| 前置 | IMX471 | 2 | csiphy4 | CCI1 master 1 | MCLK4，GPIO98 | EEPROM |

补充：

- 主摄供电在该 DTSI 中记为 pm8008 与 pm8150a/pm8150 轨，复位 GPIO78。
- 闪光灯节点挂在 `pm8150l_flash0/1` 与 torch。
- 公开 `proprietary-files.txt` 列出 `com.qti_kebab.sensor.{imx586,imx481,imx471,gc5035,gc02m1b}.so`。这只证明 Android 侧模组名单，不是 iOS 驱动。
- 同系列工厂表里的 GC8054、OV02B10 未装在 kebab 上，计划不把它们列入本机传感器。
- 零售规格中的 4800 万主摄、1600 万超广角、1600 万前置，只作对照；验收以本机读出的传感器 ID 为准。

### 2.2 SoC 相机子系统

SM8250 / kona 相机块在公开 `sm8250.dtsi` 与 vendor `kona-camera.dtsi` 中一致指向 Titan / Spectra 480 前级：

| 块 | 公开地址或标识 | 作用 |
| --- | --- | --- |
| CAMCC | `0x0ad00000` / 64 KiB | 相机时钟与 GDSC，电源域 MMCX |
| CCI0 | `0x0ac4f000`，SPI 460 | 传感器 I2C 主控 0 |
| CCI1 | `0x0ac50000`，SPI 271 | 传感器 I2C 主控 1 |
| CPAS / CAMNOC | `0x0ac40000`、`0x0ac42000`，SPI 459 | 相机互连与带宽 |
| CSIPHY0–5 | `0x0ac6a000` 起，各 8 KiB 或 4 KiB 窗 | MIPI CSI-2 接收 |
| CSID0 | `0x0acb5200`，SPI 464 | 解码，对接 IFE0 |
| IFE/VFE0 | `0x0acb4000` / 0xd000，SPI 465 | Titan 480 前级，RDI 写 RAW |
| IFE/VFE1 | `0x0acc3000` / 0xd000，SPI 467 | 第二路完整 IFE |
| IFE Lite | `0x0acd9000`、`0x0acdb200` | 精简前级 |
| ICP | A5 `0x0ac00000` 一带；BPS + IPE | 离线 ISP，依赖固件 |
| 相机 SMMU | apps SMMU SID `0x800/0x801/0x840/0x841/0xc00/0xc01/0xc40/0xc41`，标志 `0x400` | 4 KiB 页表，与本机 16 KiB CPU 页并存 |

电源域至少包括 `TITAN_TOP_GDSC`、`IFE_0_GDSC`、`IFE_1_GDSC`。时钟包括 GCC 相机 AHB/AXI 与 CAMCC 的 CSIPHY、IFE、CCI、MCLK。

主线 Linux `qcom,sm8250-camss` 走 CSIPHY → CSID → VFE RDI，把 RAW 写入内存，不加载 ICP 固件。完整 Spectra 画质路径是 IFE 吐 RAW，再由 ICP 固件驱动 BPS/IPE。第一阶段采用 RDI RAW，不把 ICP 固件当作首帧前置。

### 2.3 保留内存

公开材料里至少有两处“camera memory”，都不能直接写进本机 ADT：

- 主线 `sm8250.dtsi` 的 `camera_mem@86200000` 是 SoC 示例保留区。
- DarwinBoot 测试夹具使用 `camera_region@9b300000`。

本机真实 `camera_region` 必须以原厂 DT/DTBO 或已测量启动树为准，并核对是否与 GOP、GPU 低地址 DMA、其他 PIL 保留区重叠。DarwinBoot 已能识别该节点名，只说明加载器可能把它排除出可用内存，不说明相机硬件已交接。

### 2.4 页大小

本机是 16 KiB CPU 页和 4 KiB SMMU。相机 DMA 必须走 4 KiB SMMU 上下文，缓冲的 CPU 映射按 16 KiB 对齐。不能把 enuma 的 4 KiB CPU 页相机路径直接搬过来。官方 16K 路线使用 `ArmSmmu4K`，不新增 16K SMMU 组件。

## 3. 缺失项

相对可用相机，当前全部缺失：

- 本机 DT/DTBO 相机清单与保留区测量。
- 相机固件来源、长度、摘要和加载责任人记录。公开计划只保留“需要记录”这一条，不写入文件内容。
- CAMCC、GDSC、RPMh/PMIC 相机轨、GPIO、MCLK 的单一所有者。现有触摸/显示电源白名单不能直接放宽给相机。
- CCI 控制器驱动与传感器 ID 读取。
- CSIPHY / CSID / IFE RDI 驱动，以及 4 KiB 相机 SMMU 映射。
- RAW 到可预览格式的处理。第一版用主机可复核的软件去马赛克；ICP/BPS/IPE 另立后期。
- 原版 IOSurface 相机缓冲与显示预览。
- 20H392 `mediaserverd` / Camera 应用的设备发布与绑定。enuma 在 21H461 上仍卡在 Camera.app 内建绑定，说明注册成功不等于应用可用。
- 拍照写入加密 Data、方向、权限提示、前后摄切换。
- `porting.toml` 的 camera 区域。现在不要补写，以免把未实施工作标成已有记录。

## 4. 有序里程碑

每个里程碑都要留下源码、主机、原生构建、实机四层中实际做到的那一层。未做的层写 `NOT_RUN`。失败保留现场，不自动重试会改变电源或 SMMU 所有权的步骤。

### M0 前置门槛

结果：书面确认可用 SpringBoard、显示可预览、IOSurface 缓冲可用、加密 Data 可写。

验收：

- 实机：人工确认桌面、点击、返回；记录当前 `boot_b` 镜像摘要。
- 实机：Data 可写，且不重建密钥、不格式化 userdata。
- 源码：列出仍未完成的 GPU/Metal、亮度、后段帧扫描，并写明它们是否阻塞本里程碑。

未通过则只允许做 M1 主机盘点。

### M1 硬件与固件盘点

结果：一份只含公开标识、地址、供电、GPIO、SMMU SID、保留区测量值的清单；固件只记来源与摘要。

验收：

- 源码：公开 kebab 传感器 DTSI、kona CAMSS、本机 ADT 生成器对照表。
- 主机：解析本机 DT/DTBO，输出节点、供电、GPIO、CSI PHY、CCI master；拒绝缺字段和地址冲突。
- 实机：只读导出当前保留区与相机节点，不写寄存器。
- 固件：在本地私有清单记录文件名、长度、SHA-256、来源分区。公开文档只写“已记录/未取得”。

### M2 电源、时钟、SMMU 所有权

结果：相机电源域和 4 KiB SMMU 流有唯一所有者，失败可下电，不影响显示和存储。

验收：

- 主机：电源顺序、重复上电、错误轨、SMMU 重叠的拒绝测试。
- 原生构建：相机相关编译单元进入内核或独立组件，并完成链接回读。
- 实机：只读回读 CAMCC/GDSC 初始状态；一次受控上电后回读时钟与电源，再下电。串口与 watchdog 保持原样。

### M3 CCI 传感器身份

结果：后置主摄 IMX586 与前置 IMX471 各自返回匹配的芯片 ID，随后恢复掉电。

验收：

- 主机：CCI 事务编码、NACK、超时、错误 slave 地址测试。
- 实机：上电、读 ID、下电；保存原始 CCI 回读。读到 ID 只证明总线和模组身份，不证明出图。
- 超广角、微距、景深放到 M8，不阻塞主摄。

### M4 单帧 RAW

结果：指定传感器经对应 CSIPHY、CSID、IFE RDI 写出一帧 RAW，宽、高、stride、格式与缓冲摘要可独立复核。

验收：

- 主机：RDI 写主配置、错误 IOVA、短帧、SMMU fault 注入。
- 实机：一帧完整缓冲；检查非全 0、非全固定填充、几何与传感器模式一致。保存原始缓冲摘要。日志里的完成中断不能代替像素。
- 本阶段允许没有预览。没有合格 RAW 帧，不得进入预览。

### M5 连续采集与屏幕预览

结果：同一传感器连续出帧，去马赛克后的画面出现在已验收的显示路径上。

验收：

- 主机：帧队列寿命、丢帧、停止流后的缓冲回收。
- 实机：连续帧计数、错误计数、SMMU fault 为 0；人工确认预览内容随镜头变化。截图或 GOP 回读需能看出真实场景，不能用测试图案代替，除非该步明确是 PHY 测试图案里程碑。
- 第一版预览允许 CPU 处理加现有 GOP 呈现。GPU 预览另记，不与本步绑死。

### M6 原版 Camera 应用绑定

结果：20H392 Camera 应用打开本机设备并显示预览。

验收：

- 源码：核对 20H392 的采集设备发布路径，不照搬 21H461 或 iPadOS 接口。
- 实机：应用打开、预览可见、关闭后设备释放。服务注册、`mediaserverd` 存活、CMIO 枚举都只算中间证据。
- 若应用能打开但画面是黑的，记失败，回到 M5。

### M7 拍照写入 Data

结果：拍摄一张照片，文件落在加密 Data，冷启动后仍能打开，方向与前后摄标记正确。

验收：

- 实机：拍照、文件存在、重启后仍在；原 Root/nonce、bank、加密 Data、MACF/ACL/Sandbox、watchdog 回归仍通过。
- 不把相册缩略图或文件名存在当成图像内容合格。需打开图像并确认不是空图或花屏。

### M8 其余模组与闪光灯

结果：超广角、微距、景深、前置在主摄路径稳定后分别完成 ID 与单帧；闪光灯单独做一次受控点亮与熄灭。

验收：每路传感器单独记录 ID、CSI PHY、一帧 RAW。闪光灯记录电流路径与熄灭回读，避免与手电筒用户态混淆。OIS 与自动对焦放在主摄静帧之后，不阻塞 M4–M7。

### M9 画质与录像（后期）

结果：在静帧可用后，再评估软件 3A 或 ICP/BPS/IPE，以及录像。

验收：另写资格，不在本计划的第一可用相机范围内提前宣称。ICP 固件加载必须走独立 PAS/SMMU 所有权，并遵守与 GPU ZAP 相同的“不确定返回不重试”纪律。

## 5. 风险

- **把中间状态写成完成。** 传感器 ID、服务注册、Camera 进程存活、单次中断，都不是出图。
- **电源与总线冲突。** 相机轨与 pm8008、pm8150 系列、触摸、显示共用 PMIC。错误投票可能让已工作的触控或屏幕掉电。
- **SMMU 与页大小。** 16 KiB CPU 映射和 4 KiB 相机 IOVA 若混用，会出现能编译、实机花屏或踩踏其他 DMA 的情况。
- **保留区错误。** 用测试夹具地址或主线示例地址，可能覆盖 GOP、GPU 或其他 PIL 内存。
- **20H392 用户态 ABI。** enuma 的 21H461 CMIO 路径和 starlte 的 HakiOS 注入都不能直接当本机接口。
- **专有 ISP。** ICP/BPS/IPE 依赖本机固件与调校数据。第一阶段绕开它们，是为了先证明传感器和 CSI；画质不会因此自动达到原厂 Android 水平。
- **隐私。** 实机预览和照片含现场画面，只留在本地资格目录，不进公开仓库。
- **与当前 GPU 纪律冲突。** 相机实机步骤不得重开已关闭的 PAS13/PIPAGPU 路径，也不得为相机去改 GPU 冻结内存。
- **多传感器并发。** kebab 有五路模组。第一可用目标是后置主摄加前置预览，不把五路同时流当作第一验收。

## 6. 范围外

- 本计划不实施代码，不改设备仓，不创建组件仓，不提交推送。
- 不把蓝牙、Wi-Fi、音频、基带、GNSS 纳入相机里程碑。蓝牙继续等到可用 SpringBoard 之后再单独立项。
- 不把 GPU First Render、Metal、120 Hz、亮度滑块当作相机计划的交付物；它们只作为前置或并行主线。
- 不交付专有固件、密钥、原厂镜像或私人照片。
- 不承诺原厂 Android 的夜景、多帧 HDR、OIS 录像或 Camera2 全部模式。
- 不把 enuma、alioth、starlte 的相机记录改写成本机资格。
- 不在 `porting.toml` 里提前把 camera 标成 `implemented` 或 `device-verified`。

## 7. 建议的第一可用定义

第一可用相机同时满足：

1. 可用 SpringBoard 与可写加密 Data 已在同一代镜像上成立。
2. 后置主摄完成 CCI 身份、一帧 RAW、连续预览。
3. 原版 Camera 应用能打开该设备并看到实时画面。
4. 至少一张照片写入 Data，冷启动后仍可打开。
5. 前置摄像头至少完成身份与预览；其余模组可以仍为未验收。

在此之前，任何“相机服务已注册”或“读到了传感器 ID”都只记为对应里程碑的局部证据。
