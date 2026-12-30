# kebab 喇叭与麦克风功能计划

日期：2026-12-30（Asia/Shanghai）。对象仓库：`yecw/kebab-ios16-gpu`，基线分支 `orig-display-migration`，核对 HEAD `ac19788000534d6ae8686fbc83a27172eaa452cb`。

本文件是实施计划，不是资格收据。本轮只写计划：未实现音频驱动，未做 Mac 原生构建，未刷机，未碰手机。喇叭播放和麦克风采集当前都未资格化。

当前 `orig-display-migration` 仍在收尾原版显示 / SpringBoard。计划可以现在写完。驱动实现、ADT 音频节点、预链接音频 kext、固件装载和 `boot_b` 验收，都排在当前显示 / SpringBoard 收尾之后，除非所有者另行改口。音量进度条是相关 UI 路径，验收标准见 [PR #4](https://github.com/yecw/kebab-ios16-gpu/pull/4) 上的 `docs/VOLUME-HUD-PLAN.md`（分支 `cursor/plan-volume-hud-f2da`）。该计划不在当前 `orig-display-migration` 树内，本文件不复制其正文。可见 HUD 不能代替喇叭出声，也不能代替麦克风录音。

---

## 1. 目标与非目标

### 1.1 目标

让原版 iOS 16.7.16 / 20H392 在 kebab 上真正完成两件独立的事：

1. **喇叭播放门**：原版音频栈把 PCM 送到本机扬声器，人耳能听到可辨认的声音。
2. **麦克风采集门**：原版音频栈从本机麦克风采到真实样本；样本随现场声音变化，不是静音、全零或循环假波形。

两道门分开验收。喇叭出声不能证明麦克风可用。麦克风有波形不能证明喇叭可用。`coreaudiod` 存活、`IOAudioEngine` / `IOAudio2Device` 注册、音量 HUD 出现，都只是旁证。

完成定义以第 9 节为准。

### 1.2 非目标

- 蓝牙音频（A2DP / HFP / LE Audio）。蓝牙计划在其他分支，本任务不改那些分支。
- 完整蜂窝通话、听筒通话路由、调制解调器语音图。
- 把音量进度条当作音频验收。HUD 计划只作交叉引用。
- USB-C 数字耳机、3.5 mm 耳机（本机公开规格无 3.5 mm 孔）、HDMI / DisplayPort 音频。这些可在喇叭 / 麦克风通过后另立项。
- Dolby Atmos、音效库、Always-On 语音触发、助听器均衡。`configs/d22ap-product.json` 里的 `audio` 产品属性来自供体身份，不是 kebab 硬件资格。
- 发布假音频设备，或在没有真实硬件路径时让驱动对播放 / 录音返回成功。
- 把 iOS 17 / 21H461 / iOS 27 `24A446` / sheng / SM8550 的私有虚表、`audiomxd` 路径或 CS35L43 功放接到 20H392。
- 本轮实现驱动、提交音频固件 blob、改 `boot_b`。

---

## 2. 当前代码盘点

以下结论来自 fetch 之后的 `orig-display-migration` @ `ac19788000534d6ae8686fbc83a27172eaa452cb`。没有把“计划里写了路径”当成驱动已经存在。

### 2.1 树内实际有什么

| 项 | 当前事实 | 证据类 |
| --- | --- | --- |
| 基线 | `orig-display-migration` @ `ac19788000534d6ae8686fbc83a27172eaa452cb` | Git |
| 音频源文件 | 基线树 glob `*audio*` 无匹配。`patches/xnu-8796-kebab/*audio*` 无匹配。本计划文件是随后新增的文档，不是驱动 | 源码 |
| `porting.toml` `audio` | 基线为 `status = "planned"`，`components = []`，`paths` 含 `README.md` 与 `patches/xnu-8796-kebab/*audio*`。configuration 写明“当前组件清单未选择音频驱动”。completion 要求“通过实机播放与录音验证”。findings 写明“现有记录未验收音频”。本计划提交只把计划路径补进记录，状态仍为 planned | 源码 |
| `board.toml` 预链接根 | APFS、AMFI、zlib、`AppleARMWatchdogTimer`、sandbox、FairPlayIOKit、IOTextEncryptionFamily、IOHIDFamily、IOHIDEventDriver、IOSurface、IOGPUFamily、IOMobileGraphicsFamily。**没有** `IOAudio2Family`、`AppleAOPAudio`、`AppleEmbeddedAudio` 或其他音频 kext | 源码 |
| `components.toml` | 无 kebab 音频驱动。收录的是 sheng / SM8550 / 21H461 或 24A446 组件目录，当前 `board.toml` 未 include 音频组件 | 源码 |
| ADT | `scripts/make-kebab-adt.py` 发布 SPMI 与 `kebab-geni13`（触摸 SE13）。无 LPASS、ADSP、SoundWire、WCD、TFA、MI2S、麦克风节点 | 源码 |
| 固件打包 | `firmware/` 只有 DarwinBoot 日志 / RPMh 探针。无 ADSP、ACDB、`tfa98xx.cnt` | 源码 |
| `package/` | 显示、GPU、按键、触摸、电源观察。无音频引擎或 codec 驱动 | 源码 |
| 供体 kernelcache | `board.toml` 钉死 SHA-256 `2ec297bac95bcba01046fd0148e97e7e5885c05a6c18827f39f534ba375c1221`。本 Ubuntu 环境没有该 Mach-O，本轮未回读 20H392 音频 kext 清单 | 缺口 |
| 产品身份 | `configs/d22ap-product.json` 含供体 `audio` 节点（`wireless-splitter`、`supports-always-listening`）。这是 iPhone 身份数据，不是本机 codec | 源码 |
| 显示 / SpringBoard | README / 交接声称原版显示栈已跑通、SpringBoard 进程存活；后段帧与人工可用桌面仍待确认。`docs/STATUS.md` 顶部仍是 16K P3.2 历史叙述。无论哪边，都不构成音频开工许可 | 文档 |

`porting.toml` 的 `*audio*` glob 目前匹配不到任何补丁。这与“尚未选择音频驱动”一致，不能改写成驱动已实现。

### 2.2 历史记录证明了什么、没有证明什么

| 记录 | 已证明 | 没有证明 |
| --- | --- | --- |
| 4K [0429/0430](HID-INPUT-AND-DATA-IDENTITY-20261031.md) | 真实音量上 / 下按下与释放进入原版 HID | GUI 消费、喇叭播放、麦克风采集 |
| 16K [t12keys0615](CHECKPOINT-16K-t12keys0615-20261205.md) 与 [16K-BRING-UP-20261203.md](16K-BRING-UP-20261203.md) | 音量 HID 曾 PASS；同时记录音量条无参考修法、无 `coreaudiod`、HID≠GUI | 当前 orig-display 上的 HID、HUD、`coreaudiod` 或音频硬件 |
| [ROADMAP.md](ROADMAP.md) | 2026-10-29 写明启动链没有 GPU / 网络 / 音频端到端证据 | 当前 16K 音频资格 |

历史收据保持原文。不得把 4K HID 或 t12keys0615 的“无 coreaudiod”自动继承为当前 16K 实机结论；当前分支也还没有新的音频实机记录。P0 必须重新盘点。

### 2.3 明确缺失的部件

实施前至少缺这些，缺一项就不能声称喇叭或麦克风可用：

1. 钉死的 20H392 音频 kext / 用户态守护进程清单（本环境无 kernelcache）。
2. 板级音频驱动，匹配 20H392 ABI，向原版栈发布真实播放和采集端点。
3. ADT / 资源：LPASS、ADSP 内存、SoundWire 或 MI2S、I2C SE15、codec / 功放复位 GPIO、时钟与供电。
4. ADSP / LPASS 固件装载路径（若 P0 证明播放或采集必须经过 ADSP）。
5. 本机 ACDB / 拓扑 / TFA 容器的合法来源与哈希（只记录哈希，不把 blob 提交进 Git）。
6. 预链接根中的原版音频家族（仅在 Mac 回读供体后决定加哪些，禁止从 21H461 / 24A446 profile 照抄）。
7. 主机测试：codec 身份解析、PCM 边界、失败路径。
8. 实机：人耳可闻的喇叭声，以及随现场声音变化的麦克风样本。

---

## 3. 硬件路径

本仓库没有 kebab 音频原理图，也没有本机 codec 探测记录。下列硬件事实来自公开 Lineage / 厂商设备树和规格页，**全部未经本机实测**。寄存器图不在此编写。未知项保持未知。

### 3.1 公开资料给出的板级拓扑

Lineage kebab 音频 overlay（`kona-audio-overlay.dtsi`）同时保留了 kona MTP 的 WSA 节点，以及 OnePlus 自己的 NXP 扬声器节点。实际扬声器选择写在 overlay 末尾，不能只看 WSA 节点是否存在。

| 部件 | 公开资料中的身份 | 来源 | 本机状态 |
| --- | --- | --- | --- |
| 编解码器 | `qcom,wcd938x-codec`，`qcom,split-codec = <1>` | [kebab kona-audio-overlay.dtsi](https://github.com/LineageOS/android_kernel_oneplus_sm8250/blob/lineage-23.2/arch/arm64/boot/dts/vendor/oplus/kebab/kona-audio-overlay.dtsi) | 未测 |
| SoundWire RX 从设备 | `wcd938x-rx-slave`，`reg = <0x0D 0x01170224>`，挂在 `rx-macro@3200000` / `swrm-io-base 0x3210000`，IRQ `GIC_SPI 298` | 同上 | 未测 |
| SoundWire TX 从设备 | `wcd938x-tx-slave`，`reg = <0x0D 0x01170223>`，挂在 `tx-macro@3220000` / `swrm-io-base 0x3230000`，IRQ `GIC_SPI 297` 与 PDC 109 | 同上 | 未测 |
| WSA 宏 / WSA881x | overlay 仍列出 `wsa-macro@3240000` 与四个 `wsa881x` 节点；同一文件把 `qcom,wsa-max-devs = <0>`，`wsa_spkr_en1/2` 为 `disabled` | 同上 | 节点存在不等于扬声器走 WSA。P1 必须读芯片 ID，禁止按 WSA 路径直接上电功放 |
| 扬声器功放 | `oplus,speaker-vendor = "nxp"`；`tfa98xx@34` 与 `tfa98xx@35`；供电名 `tfa9874_vdd-supply = <&pm8150_s4>`；复位 GPIO TLMM 91 / 99；`oplus,speaker-i2s-id = <2>`（TERT MI2S） | 同上 | 未测。芯片丝印是 TFA9874 还是同族其他型号，要以 I2C 读到的器件 ID 为准 |
| 功放 I2C 总线 | `qupv3_se15_i2c`，公开 `kona-qupv3.dtsi` 为 `i2c@884000`，`reg = <0x884000 0x4000>`，IRQ `GIC_SPI 583`，时钟 `GCC_QUPV3_WRAP2_S1_CLK` | [19805 kona-qupv3.dtsi](https://review.lineageos.org/c/LineageOS/android_kernel_oneplus_sm8250/+/466965/4/arch/arm64/boot/dts/vendor/19805/kona-qupv3.dtsi) | 未测。本仓库现有 GENI 只覆盖触摸 SE13（`0xa94000`），没有 SE15 |
| 同总线其他器件 | `kona.dtsi` 把 USB Type-C 音频开关 `fsa4480@42` 放在 SE15；kebab `kona-mtp.dtsi` 另有无线充 `halo,hl6111r@25` | [oplus kona.dtsi](https://review.lineageos.org/c/LineageOS/android_kernel_oneplus_sm8250/+/466965/8/arch/arm64/boot/dts/vendor/oplus/kona.dtsi)、[Lineage 466965 设备树补丁](https://review.lineageos.org/c/LineageOS/android_kernel_oneplus_sm8250/+/466965) | 未测。P1 扫总线时不要把 FSA4480 或无线充当成 codec |
| 数字麦时钟 / 数据脚 | `cdc_dmic01/23/45` pinctrl，`qcom,lpi-gpios` | kebab audio overlay | 未测。物理开孔位置未知 |
| 模拟 / 数字麦路由 | overlay 写 `AMIC2` / `MIC BIAS2`；注释把 main mic 标为 BIAS1 的 `DMIC1`/`DMIC2`，sec mic 标为 BIAS3 的 `DMIC3`/`DMIC4`，anc mic 标为 BIAS4 的 `DMIC5`/`DMIC6` | 同上 | 未测。PhoneDB 写 3 个麦克风，与 DTS 通道数不是同一件事。哪一路是本计划采集门的主麦，待实测 |
| Codec 供电 | `cdc-vdd-rxtx` / `vddio` / `buck` 指向 `S4A` 1.8 V；`cdc-vdd-mic-bias` 指向 `BOB` 3.3–3.6 V；micbias1/3/4 = 1800 mV，micbias2 = 2700 mV | kebab audio overlay | 未测。S4A / BOB 在本移植上的实际 RPMH 资源名未知 |
| LPASS 时钟 | WSA/VA/TX 参考钟 19.2 MHz；RX 参考钟 22.5792 MHz。clock id：WSA `0x309`/`0x30A`，VA `0x30B`/`0x310`，TX `0x30C`/`0x30D`，RX `0x30E`/`0x30F` | kebab audio overlay | 未测 |
| LPASS / ADSP | 声卡依赖 `audio_apr`、`q6core`、`lpi_tlmm`、`bolero`；`qcom,model = "kona-mtp-snd-card"` | kebab audio overlay | 未测。本移植尚未启动 ADSP |
| ADSP 保留内存 | DarwinBoot 加载器测试夹具含 `adspslpi_region@9ea00000`，大小 `0x4680000` | `drivers/DarwinBoot/Test/test-loader-inputs.py` | 这是测试用 FDT 片段，不是本机 ADSP 已运行的证据。P0 要用本机 FDT / 内存图复核 |
| 扬声器数量 | OnePlus 规格写 Dual Stereo Speakers；PhoneDB 写 stereo | [OnePlus 8T specs](https://www.oneplus.com/global/8t/specs)、[PhoneDB KB2003](https://phonedb.net/index.php?c=oneplus_8t_5g_standard_edition_global_dual_sim_td-lte_128gb_kb2003__bbk_kebab&id=18119&m=device) | 未测。听筒与 `tfa98xx@34` / `@35` 的分工本机未证实 |
| 耳机孔 | 规格为 USB Type-C，无 3.5 mm | OnePlus / PhoneDB | 与 overlay 中 `usbc-audio-supported`、FSA4480 一致。本计划不验收 USB-C 耳机 |
| SLIMbus | 上述 kebab overlay 对 WCD938x 走 SoundWire，不是 SLIMbus | kebab audio overlay | 仍要在 P0 确认本机没有第二条模拟音频总线 |

### 3.2 建议的硬件分层（实施时按实测修正）

公开资料支持下面这条分层，实施时以本机读数为准：

```
应用 / AVFoundation
  -> 20H392 原版用户态音频守护进程（名称待 Mac 回读）
    -> 20H392 原版 IOAudio 家族（待 Mac 回读）
      -> kebab 板级驱动
        -> ADSP/LPASS 前端（APR 或该代实际 IPC；协议名待源码确认）
          -> Bolero TX/RX/VA/WSA macros + SoundWire
            -> WCD938x：耳机通路本阶段不用；采集走 TX/DMIC/AMIC
          -> TERT MI2S
            -> NXP TFA98xx @ SE15 0x34/0x35 -> 本机扬声器
```

WCD938x 的 RX 通路在 overlay 里接到 HPH / EAR / LINE。本机无 3.5 mm 孔，喇叭公开路径走 TFA + TERT MI2S。P1 若读到的功放 ID 与 TFA 不符，停止并改计划，不要改去驱动 WSA 或 sheng 的 CS35L43。

### 3.3 固件 / ACDB / 拓扑

公开 Lineage 清单（blob 本身不入库）：

- kebab 设备仓：[proprietary-files.txt](https://github.com/LineageOS/android_device_oneplus_kebab/blob/lineage-23.2/proprietary-files.txt) 列出  
  `odm/etc/acdbdata/{Audio_Parameter_Version.txt,Bluetooth_cal.acdb,General_cal.acdb,Global_cal.acdb,Handset_cal.acdb,Hdmi_cal.acdb,Headset_cal.acdb,Speaker_cal.acdb}`  
  以及 `odm/firmware/tfa98xx.cnt`。该清单注明 blob 来自 KB2005。`porting.toml` 音频输入写的是 KB2000。SKU 差异待 P0 核对，不在本计划里假定完全相同。
- SM8250 公共仓：[proprietary-files.txt](https://github.com/LineageOS/android_device_oneplus_sm8250-common/blob/lineage-23.2/proprietary-files.txt) 列出 `vendor/etc/acdbdata/adsp_avs_config.acdb`、`adsprpcd`、`libadsprpc` 和一批 ADSP 动态模块。
- 上述清单**没有**给出 `adsp.mdt` 文件名。SM8250 的 ADSP 镜像通常在独立 DSP 分区，不在 vendor/firmware。P0 必须从本机分区表或公开刷机包记录实际镜像名、长度和哈希。本计划不编造哈希。
- 本仓库 GPU 路径已经对 GMU / ZAP 固件做过“只记录长度与摘要、不提交原件”的做法。音频固件沿用同一纪律。

 mixer 路径公开文件在 [Lineage kebab mixer_paths 更新](https://github.com/LineageOS/android_device_oneplus_kebab/commit/407967d6c09db3f885ffa832be162fab8f864b3b)。它只作 Android 路由参考，不能直接变成 iOS 拓扑。

---

## 4. iOS / 20H392 软件路径

### 4.1 本环境未能回读的供体事实

本 Ubuntu 环境没有 `kernelcache20H392.macho`，也没有 20H392 根文件系统。因此下面这些必须在 Mac 上对钉死供体核对，核对前不得写成已证实：

1. 20H392 kernelcache 里实际存在的音频 kext：至少查  
   `com.apple.iokit.IOAudio2Family`、`com.apple.iokit.IOAudioFamily`、  
   `com.apple.driver.AppleAOPAudio`、`com.apple.driver.AppleEmbeddedAudio`、  
   `com.apple.driver.AppleAudioClockLibs`、`com.apple.driver.AppleIISController`、  
   `com.apple.driver.IOAudioCodecs`。
2. 每个候选 kext 的 `__TEXT` 哈希、类名、实例大小、虚表槽数、PAC 判别值。
3. 用户态守护进程是 `coreaudiod` 还是其他名字；历史 t12keys0615 只记录了“无 coreaudiod”，没有给出 20H392 的 launchd 标签。
4. `AVSystemController`、`mediaserverd`、AudioToolbox 与内核音频服务的匹配名。
5. 原版栈期望的端点属性：输入 / 输出流、采样率、格式、Built-In Speaker / Microphone 名称。
6. Sandbox 是否允许 `coreaudiod`（或实际守护进程）打开该 IOKit 类。不得为通过测试放宽 Sandbox。

公开旁证（**不是** 20H392 回读）：

- iPadOS 17.7.11 21H461 profile 的预链接根含 `AppleAudioClockLibs`、`AppleIISController`、`IOAudio2Family`。该记录保存在本仓库 [0479 FairPlay 上游审阅](qualification/0479/fairplay-upstream-review-20261101.json)。21H461 不是本移植供体，禁止把这份 roots 抄进 `board.toml`。
- 公开 kext 列表（其他 SoC / 其他版本）出现过 `IOAudio2Family`、`AppleAOPAudio`、`AppleEmbeddedAudio`。见 [htool 列表](https://gist.github.com/networkextension/6afcd183ce29595648c303dd5f3cbb2b)。AppleAOP 是苹果 Always-On Processor，kebab 上是高通 ADSP，不能把 `AppleAOPAudio` 当成现成板级驱动。
- [The Apple Wiki: IOAudio2Device](https://theapplewiki.com/wiki/Dev:IOAudio2Device) 描述了 CoreAudio 与 `IOAudio2Device` 用户客户端的选择子和共享缓冲。页面自己声明可能不完全准确，且未标明 20H392。只能当 P0 核对提纲。

### 4.2 板级驱动应如何接到原版栈

目标是原版用户态继续走原版路径，不替换 `coreaudiod`，不注入自制 HAL 冒充内置设备。

P0 锁定 ABI 之后，板级驱动只做这些事：

1. 在硬件身份、时钟、供电都真实成功之后，才发布原版家族能匹配的音频 nub。
2. 按 20H392 的实例大小和虚表实现启动、停止、格式、采样率、共享缓冲和状态时间戳。未知布局保持失败。
3. 播放：从原版输出缓冲读取 PCM，送到已经资格化的硬件路径。缓冲欠载时输出真实静音或真实错误，不得用预录正弦波填缓冲。
4. 采集：把真实 ADC / DMIC 样本写入原版输入缓冲。硬件失败时返回错误，不得填零后报成功。
5. 音量控制若由原版栈下发，映射到已经资格化的数字 / 模拟增益，并保留上限。首次 bring-up 使用保守增益。

禁止：

- 复制 24A446 `NativeIOA2Audio` 的 197 个 PAC 槽、`audiomxd` 假设或 `IOAudio2Bindings.S`。
- 复制 21H461 / sheng 私有虚表。
- 为了让守护进程启动而跳过 codec 初始化，或把失败改写成成功。

### 4.3 20H392 ABI 风险

显示迁移已经证明：20H392 的调用约定可以和 21H461 / 24A446 参考不一致。`supportedFrameInfo` 在 20H392 上是 3 参数，按其他 OS 写成 4 参数会清掉 client vptr。音频虚表、用户客户端选择子、共享内存类型必须按 20H392 供体重新审计。公开 Wiki 的选择子表不能代替这次审计。

16 KiB 页也会影响共享音频缓冲的映射长度和对齐。P3 的主机测试要覆盖 16 KiB 边界，不能沿用 4 KiB 假设。

### 4.4 与音量键 / HUD 的关系

音量键走 PM8150 GPIO6 / GPIO7 和原版 HID，见历史 0429/0430 与 `docs/BRING-UP-STATE.md` 按键章节。那是输入路径。

HUD 计划（PR #4）处理“按键后是否出现原版进度条”。它把“可见 HUD 是否依赖音量控制会话 / `coreaudiod`”列为开放问题。

本计划的验收是喇叭出声和麦克风采样。即使 HUD 已经可见，只要喇叭无声，播放门仍失败。即使喇叭已能出声，只要录音样本不随现场声音变化，采集门仍失败。反过来，音频会话缺失可能导致 HUD 不出现，那是 HUD 计划的问题，不在本计划里用自制进度条解决。

---

## 5. 官方 / 社区对照

| 来源 | 能参考什么 | 不能当成什么 |
| --- | --- | --- |
| [UniXNU 音频适配](https://unixnu.com/zh/porting/audio) | 先完成内存、中断、DMA；硬件传输与 OS 前端分开；验收要看真实采集 / 播放 | 该页写的是 iOS 27 `24A446` `NativeIOA2Audio` + `audiomxd`，以及 macOS 27.3 SM8550 ADSP / CS35L43。不能接到 20H392 / SM8250 / kebab |
| [NativeIOA2Audio](https://github.com/breezeczz/NativeIOA2Audio) | 说明纯内核 `IOAudio2Device` 前端与板级 DSP 后端可以分开 | 目标 ABI 是 24A446，硬件是 SM8550。禁止复制其绑定和 PAC 修补脚本到本树 |
| UniXNU sheng 音频 | SM8550 上 WCD938x SoundWire 采集、ADSP/GPR 的分层方法 | sheng 功放是 CS35L43，codec 复位 / 供电脚也不同。禁止把 sheng 音频路径抄到 kebab |
| 本仓库 t12keys0615 | 历史 16K 上没有 `coreaudiod`，HID 不是 GUI | 不是当前 orig-display 的新测量 |
| Lineage kebab / SM8250 | 硬件参考：WCD938x、TFA、SE15、TERT MI2S、ACDB、`tfa98xx.cnt` | Android ASoC / HAL 不能在 iOS 上直接运行，也不能把 Android 路由表当成 iOS 已播放 |
| 主线 Linux `sound/soc/codecs/wcd938x.c`、`lpass-sc8280xp` 一类 | SoundWire / LPASS 的公开协议描述 | 主线节点与 OnePlus 下游 overlay 可能不一致，且主线通常不包含 TFA + ACDB 全图。P0 要对照，不单源采信 |

GFander / 本仓库现有 kebab 笔记没有可用的喇叭或麦克风验收。

---

## 6. 顺序

1. **现在**：只保留本计划。不实现驱动，不预链接音频 kext，不刷机。
2. **当前主线**：继续原版显示 / SpringBoard 收尾。音频不是当前显示 P0。
3. **显示门之后**：物理可用的原版界面成立，或所有者明确改口，再开始 P0 的 Mac 供体回读和随后的硬件阶段。
4. **HUD 计划**：相关但分开。HUD 可以在没有喇叭的情况下单独调查；本计划不把 HUD 当作音频里程碑。
5. **蓝牙 / Wi-Fi / 基带计划**：其他分支的工作。本计划不依赖它们，也不改那些分支。蓝牙音频仍不在本目标内。

实施时保持一名构建者占用共享 Mac 树，一名串行设备所有者。实机只动已确认设备的 `boot_b`。

---

## 7. 分阶段计划

每一阶段都分开记录：源码 / 主机测试、Mac 原生构建、`boot_b` 实机。前一阶段的旁证不能自动记成后一阶段通过。禁止从“读到 codec ID”跳到“音频可用”。

### P0 盘点当前树、供体 kext、板级资源和固件哈希

**进入条件**：本计划已合并或所有者同意按本计划做只读盘点。不需要先刷机。

**工作**：

- 再核对本树仍然没有音频驱动、ADT 节点和预链接根。
- 在 Mac 上打开钉死的 20H392 kernelcache（SHA-256 见 `board.toml`），列出第 4.1 节的 kext、用户态守护进程和 Sandbox 规则。缺供体则记录 NOT_RUN，不编造清单。
- 用本机 FDT / 分区表核对 ADSP 内存、DSP 镜像名、SE15、TERT MI2S 脚、TFA 复位 GPIO。
- 若能合法读取本机或公开包中的 `tfa98xx.cnt`、ACDB、ADSP 镜像，只记录长度和 SHA-256。不把 blob 提交进 Git。

**主机测试**：无生产驱动。可写只读清单脚本，输入是供体 Mach-O 与公开设备树文本。

**Mac 原生**：本阶段不编音频驱动。

**boot_b**：本阶段默认不上机。若只读需要看当前用户态是否已有音频守护进程，必须另获设备窗口，且只观察、不写硬件。

**退出**：形成带哈希的盘点记录。喇叭 / 麦克风仍为未资格化。

### P1 电源 / 时钟 / 总线 / codec 身份，不声称播放

**进入条件**：P0 供体 ABI 与本机资源表已记录；显示主线不再占用同一设备窗口，或所有者改口。

**工作**：

- 按有来源的时钟和供电，只读或最小写入地打开 SE15。
- 读取 `0x34` / `0x35` 的器件 ID，确认是否为 TFA 族及具体型号。
- 在 LPASS / SoundWire 时钟允许的前提下，读取 WCD938x 身份。读不到就失败，不改去扫其他地址凑数。
- 记录 WSA 节点是否真的在总线上。`wsa-max-devs = 0` 时不要给 WSA 功放上电。

**主机测试**：I2C / SoundWire 身份解析；错误 ID、短读、NACK 必须失败。

**Mac 原生**：若本阶段引入内核探测代码，核对该编译单元进入 native，且未链接 24A446 绑定。

**boot_b**：串口记录原始 ID 与失败码。串口有 ID 不是播放。

**退出**：身份表。禁止在本阶段打开功放输出级。

### P2 ADSP / LPASS 固件启动（若需要）

**进入条件**：P1 身份成立。P0 证明播放或采集必须经过 ADSP；若后续证据表明某条最小路径不需要 ADSP，必须先改计划并说明来源，不能默默跳过。

**工作**：

- 按本机内存图保留 ADSP 区域，装载与本机匹配的 ADSP 镜像。
- 完成该代实际需要的鉴权 / 就绪握手。协议名以 P0 源码为准，不预设必须是 SM8550 的 GPR / AudioReach。
- 失败时保持 ADSP 未就绪，不发布音频设备。

**主机测试**：镜像头解析、长度、哈希不匹配拒绝、重复启动拒绝。

**Mac 原生**：固件装载路径编进 native；预链接仍可不加音频家族。

**boot_b**：记录 ADSP 就绪的真实回读。就绪不是 PCM，更不是出声。

**退出**：ADSP / LPASS 前端可查询。仍无喇叭 / 麦克风资格。

### P3 原版音频引擎附着

**进入条件**：P2 完成，或书面证明本阶段所需前端已就绪。20H392 音频家族 ABI 已锁定。

**工作**：

- 按 P0 清单把需要的原版音频 kext 加入预链接根。
- 板级驱动在硬件未就绪时拒绝启动；就绪后发布原版栈能匹配的设备。
- 观察原版守护进程是否打开该设备。守护进程存活只记为附着旁证。

**主机测试**：虚表 / 选择子 / 缓冲长度；16 KiB 对齐；硬件失败时启动返回错误。

**Mac 原生**：20H392 ABI 审计、预链接、原组件哈希不变。

**boot_b**：`ioreg` 或等价只读列表可出现设备。无声、无采集样本时，P4 / P5 仍为 NOT_RUN。

**退出**：原版引擎附着。喇叭和麦克风门都还没过。

### P4 喇叭播放：人耳可闻

**进入条件**：P3 附着成功。功放增益限制已写入驱动，默认低增益。

**工作**：

- 用原版路径播放已知内容（系统提示音或所有者提供的本地音频）。
- 由在场的人确认扬声器发出可辨认声音，并记录左右 / 听筒是否误路由。
- 同时保存串口：DMA / I2S 周期计数可以作旁证，不能代替人耳。

**主机测试**：PCM 帧边界、欠载、停止后不再送数。

**Mac 原生**：本阶段镜像的 ABI / 预链接复核。

**boot_b**：人耳验收。`coreaudiod` 存活、HUD 出现、示波器以外的日志都不能单独通过。若现场无人，记 NOT_RUN_OWNER_AWAY，不得写成 PASS。

**退出**：喇叭门 PASS 或真实 FAIL。麦克风门仍独立。

### P5 麦克风采集：样本随真实声音变化

**进入条件**：P3 附着成功。P4 可以尚未通过；两门独立。

**工作**：

- 用原版录音路径采集两段：安静环境，以及对着本机说话或播放外部参考声。
- 保存样本摘要（长度、峰值、与安静段的差异）。原始录音默认不入库。
- 样本必须随输入变化。全零、全固定值、与输入无关的循环缓冲，记 FAIL。

**主机测试**：采集缓冲边界、停止后不再写样本、失败时不报成功。

**Mac 原生**：同 P4。

**boot_b**：人工或离线比较两段样本。守护进程存活不够。

**退出**：麦克风门 PASS 或真实 FAIL。

### P6 路由、音量、冷启动、错误恢复，禁止假成功

**进入条件**：P4 与 P5 都已分别通过。

**工作**：

- 冷启动后再次通过喇叭门和麦克风门。
- 原版音量变化应改变可听响度；音量键 HID 仍不是本门的充分条件。
- 拔掉不存在的耳机、停止 ADSP、I2C NACK、欠载，都必须表现为真实失败或真实静音，不得改写成成功。
- 确认没有第二条假设备在无硬件时报告内置喇叭 / 麦克风。
- 回归：Root/nonce、bank/systembag、加密 Data、MACF/ACL/Sandbox、原 watchdog。

**主机测试**：错误注入与恢复；重复 start/stop。

**Mac 原生**：最终镜像身份。

**boot_b**：冷启动复测 + 安全回归。单次出声不够。

**退出**：本计划目标完成。USB-C 耳机、通话、蓝牙音频仍不在范围内。

---

## 8. 安全

- 只写已确认设备的 `boot_b`。不格式化、不重新分区、不覆盖 userdata。
- 保留硬件 Root/nonce、既有 class bank/systembag、加密 Data、原版 MACF/ACL/Sandbox、原版 watchdog。
- 不把真实失败改写成成功，不抑制日志，不跳过初始化，不重新生成密钥，不降低保护类。
- 匹配钉死的 20H392 ABI。不把 iOS 17 / 21H461 / 24A446 / sheng 私有虚表拷到 20H392。
- 首次 bring-up 不得以高增益驱动扬声器功放。先限幅，再谈响度。
- 不发布假音频设备。采集失败时不得用静音或全零样本假装成功，除非该次结果明确记为 FAIL。
- 不提交 IPSW、专有二进制、可刷固件、硬件密钥、keyblob、凭据、私人 Data 或音频固件 blob。
- 不触发已用完的 PAS13 / `PIPAGPU` 授权。
- 历史资格原文不改。

---

## 9. 验收

### 9.1 主机

- codec / 功放身份解析：合法 ID 通过，错误 ID、短读、NACK 拒绝。
- PCM 播放与采集缓冲：长度、对齐、16 KiB 页边界、欠载、重复 start/stop。
- 失败路径：硬件未就绪、ADSP 未就绪、增益越界，一律失败。
- 行为变异测试必须因行为错误而失败，不能把编译失败当成拒绝成功。

主机通过只证明解析和边界，不证明出声或录音。

### 9.2 Mac 原生

- 20H392 供体音频家族 ABI：实例大小、虚表、选择子、绑定。
- 预链接后原版组件哈希不变。
- 新驱动对象进入最终 native，而不是只通过单文件编译。
- 未链接 24A446 / 21H461 音频绑定。

原生构建通过不是实机资格。

### 9.3 实机

喇叭门：在 `boot_b` 上，人耳听到本机扬声器发出可辨认声音。

麦克风门：原版路径录到的样本非静音，并且随现场声音变化。

下面这些都不够：`coreaudiod` 存活、IOAudio 服务注册、`ioreg` 有节点、音量 HUD 出现、日志变少、进程未退出。

---

## 10. 开放问题与阻塞

1. **20H392 供体未在本环境回读。** 音频 kext、守护进程名、虚表、Sandbox 规则都待 Mac 核对。
2. **当前主线仍是显示 / SpringBoard。** 音频实施默认排在其后。
3. **本机音频硬件未测。** WCD938x、TFA 型号、TERT MI2S 脚、SE15 时钟、S4A/BOB 资源名，都还是公开资料。
4. **WSA 与 TFA 并存于 overlay。** 必须以器件 ID 和 `wsa-max-devs` 实测为准，禁止先给 WSA 上电。
5. **ADSP 镜像名与哈希未知。** Lineage 清单没有 `adsp.mdt`；需要本机 DSP 分区或合法包。
6. **ACDB / `tfa98xx.cnt` 哈希未知。** 只记录摘要，不入库。
7. **播放是否必须经过 ADSP。** 公开 Android 路径经过 Q6/APR。在 P0 用源码和本机拓扑确认之前，不假设可以绕过 ADSP 直接 bit-bang I2S。
8. **麦克风物理映射未知。** DTS 有 AMIC2 与多路 DMIC；PhoneDB 写 3 麦。哪一路是主麦、哪一路是降噪麦，待实测。
9. **听筒与主扬声器分工未知。** overlay 列出 `tfa98xx@34` 与 `@35`，没有在本仓库或本轮核对的公开文本里写明哪一颗驱动听筒。
10. **HUD 是否依赖音频会话。** 留给 PR #4；本计划不把它当成播放或采集验收。
11. **当前 orig-display 是否已有 `coreaudiod`。** 历史 t12keys0615 记录为无；本轮未上机复查。
12. **USB-C 音频开关 FSA4480。** 与功放同在 SE15，后续耳机路径要单独处理，避免 P1 误复位。

阻塞的关闭方式是补证据，不是把未知写成已知。
