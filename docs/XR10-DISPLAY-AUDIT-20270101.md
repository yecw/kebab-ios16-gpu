# P1 审计：保留 XR10 alias 时的 CA 表面格式与 `&w4a` 对照（2027-01-01）

状态：**主机/源码审计与既有实机记录整理；未改驱动，未刷机（本次审计阶段）。** 基线为
`orig-display-migration` @ `a640a55`（合并 PR #13 后的计划基线；此前 `ff7bdb4`）。
本文件是 P1 的主机证据，不把任何日志或注册写成 Metal/显示完成。

## 1. 已确认的格式事实

`NativeLegacyDisplay::validateSwap` 只接受一个全帧、非平面、未变换的
`BGRA` / `&BGA` / `RGhA` 表面（`drivers/GopFramebuffer/NativeLegacyDisplay.cpp:1981-2043,
375-383`）。`NativeLegacyDisplay` 的 bounds 要求 `stride >= width*4`。

| FourCC | 值 | 观察 | 结论 |
| --- | --- | --- | --- |
| `BGRA` | 0x42475241 | 非 grant 时接受（`GOPDISP: swap #... bytes=10368000`） | 已接受 |
| `&BGA` | 0x26424741 | 代码接受（压缩 BGRA，1 plane） | 已接受路径 |
| `RGhA` | 0x52476841 | 代码接受（64-bit half float，1 plane） | 已接受路径 |
| `&w4a` | 0x26773461 | grant 后 CA 提交 `pl=1 str=1088 alloc=21299200 len=21299200`，`swap rejected reason=4` | **拒绝** |
| `&RhA` | 0x26526841 | QuartzCore `framebuffer_pixel_format` 可选（与 `&w4a` 同分支） | 未接受；未在实机见到 |
| `b3a8` | 0x62336138 | QuartzCore 扩展色分支默认；gts7 参考处理其 XR10 平面 | 未接受；m4 未见到 |
| `w40a` | 0x77343061 | 旧 KebabFramebuffer `KPF_W40A`（LE BGRA16 10-bit 线性） | **≠ `&w4a`**，不能套用 |

`&w4a` 不满足 `stride >= width*4`（1088 < 4320），也不满足
`NativeMetalXR10::scanout` 的 `pitch/8 >= width`（136 < 1080），因此**不是**线性 8bpp
FP16/RGhA 等价布局。没有在本地参考中找到 `&w4a`（0x26773461）解码器；旧
`0395`/`0397` 的 `KPF_W40A` 是另一 FourCC。

## 2. QuartzCore（20H392）帧缓冲格式选择（主机反汇编）

对象：`/tmp/kebab-dyld/System/Library/Frameworks/QuartzCore.framework/QuartzCore`
（从 20H392 SystemOS cryptex 的 dyld 共享缓存提取，主机临时产物，不入库；地址为镜像内
未加 KASLR 的 VM 地址）。符号与反汇编使用 `llvm-nm`/`llvm-objdump`。

### 2.1 `CA::WindowServer::IOMFBDisplay::framebuffer_pixel_format()` @ 0x1882c5320

- 默认返回值 `w20 = 0x52476841`（`RGhA`），在 0x1882c5384 返回。
- 若 `[display+0x220]` 的 **bit 3（supportsExtendedColors）为 0**，走 0x1882c541c：
  以 `BGRA`（0x42475241）、planes=0 调用 `[vtable+0x7a0]`（格式选择/fallback）。
  `-[CAWindowServerDisplay supportsExtendedColors]` @ 0x1884e6ffc 正是读
  `[display+0x220]` 的 bit 3。
- 若 bit 3 为 1，进入扩展色路径（0x1882c544c 起）：
  - 默认 `w20 = 0x62336138`（`b3a8`）；
  - 在 0x1882c54a4 读 `[display+0x9f2] & 0x400000`（bit 22），用 `csel` 在
    `0x26526841`（`&RhA`）与 `0x26773461`（`&w4a`）之间选择；
  - 之前还检查 `[display+0x240] & 0x1c00`、全局默认值等。
- 因此 CA 选 `&w4a` 是**显示端 extended-colour 状态 + bit 22** 的结果，不是
  `NativeMetal` 的 `supportsExtendedXR10Formats` 回答直接决定。

### 2.2 `supportsExtendedXR10Formats` 在 QuartzCore 的用途

全二进制仅两处调用：

- `CA::OGL::MetalContext::create_surface`（0x18830cc9c）：
  `supportsExtendedXR10Formats` 为真时把 0x226(550) 映射到 0x228(552) 等；
- `layer_private_check_pixel_format`（0x188371308 附近）。

它**不在** `framebuffer_pixel_format()` 中。这解释了为何仅修改插件的
`supportsBGR10A2`、`isRGB10A2GammaSupported`、`supportsFamily:Apple3/4`、
`supportsExtendedXR10Formats` 无法让 CA 放弃 `&w4a`。

### 2.3 bit 3 的写入点

`CA::WindowServer::IOMFBDisplay::update_framebuffer_locked()` 在 0x188533d00/0x188533d14
对 `[display+0x220]` 原子清/置 bit 3：依据 `[display+0x230]` 的 bits 55..59（范围
16..28，或特定值 13 且 `[display+0x9f2]` bit 37）决定。`[display+0x230]` 是模式
描述符；在 iOS 20H392 上其来源（原版 IOMobileFramebufferLegacy 的模式/颜色属性）
尚未完全定位。

### 2.4 为什么 macOS 的 `publishDisplayAttributes` 不能直接用于本机

`NativeLegacyDisplay::publishDisplayAttributes()` 整体位于
`#if defined(NATIVE_LEGACY_MACOS) && NATIVE_LEGACY_MACOS` 内
（`drivers/GopFramebuffer/NativeLegacyDisplay.cpp:2122-2318`，调用点 2110-2117）。
本机 iOS 16 构建 `NATIVE_LEGACY_MACOS=0`，该函数与 IOAV 属性**不参与**启动；
不能靠修改其中的 `DefaultColorSpaceIsSRGB` 来改变 20H392 的 bit 3。

## 3. 参考审计

- `refs/alioth/board.toml:1110-1115`：8-bit BGRA 路径应声明
  `artwork-display-gamut = "sRGB"`，OS profile 默认 P3 不适用于无宽色域面板；
  `refs/UniXNU-sheng/board.toml:127`、`refs/gts7xlwifi/board.toml:273` 同。
  `tools/kebab-adt-product.py` 文档说明：P3 会让 libMobileGestalt 回答 P3，打开
  CoreAnimation deep CIF10 / extended colour；它把 `artwork-display-gamut` 从 P3
  改为 sRGB。**注意**：本地 P3→sRGB 的单变量测试（见 §4）未改变 `&w4a`，说明
  本机 `&w4a` 还受显示/Mode 路径或其它标志影响，不能把 sRGB ADT 当成已解决。
- `refs/UniXNU-pipa-macos27/patches/nativemetal/0001-a650-pipa-support.patch:2416-2470`：
  A650 / `ca-fb-8bit` 下 `supportsBGR10A2=NO`、`isRGB10A2GammaSupported=NO`、
  `supportsExtendedXR10Formats=NO`、`supportsFamily` 拒绝 Apple3/Apple4；
  `refs/UniXNU-pipa-macos27/docs/LESSONS-LEARNED.md:66`：8-bit scanout 应扣留 XR10。
- `refs/AdrenoMetal/NativeBridgeMetalFrontend.mm:4518-4546`：RenderBox 调用下扣留
  Apple3+ family，并扣留 `supportsExtendedXR10Formats`。
- `refs/gts7xlwifi/board.toml:193-212`：12 条 QuartzCore 文本 fixup + sRGB/BGRA8 策略
  （RenderBox `RB::ColorMode::pixel_format` 取 BGRA8，关闭 CIF10/EDR/HDR）；
  文档 `UniXNU-main/docs/devices/gts7xlwifi.md:258` 记录“forcing sRGB BGRA8
  (text_fixups + gamut) removed the stripes”。这是 iOS 17 的参考，**不能直接当作
  20H392 的现成实现**；但说明仅靠 gamut 名称可能不够，需同时处理 CA/显示格式路径。
- `refs/gts7xlwifi` 与 `refs/e5` 的 XR10 解码针对 `b3a8` 平面（以及 e5 的 XR10 转换），
  不是压缩 `&w4a`；不能直接套用自研解码。

## 4. 计划前（ff7bdb4 后、PR #13 到达前）的实机记录

PR #13 提交前，用户当时要求“指定详细计划并推进”，在见到 PR #13 前做了如下实验；
此处如实记录，不当作 PR #13 授权后的 P4 结果。设备已恢复 normal0。

1. **A650 8-bit 能力插件 `r520_ca8bit`**
   - 补丁：`supportsBGR10A2=NO`、`isRGB10A2GammaSupported=NO`、
     `supportsFamily:Apple3/Apple4=NO`（参考 pipa patch §3）；保留 XR10 alias。
   - cdhash `2e5a4a4c2ddd53a5230eeec034f077195aa17bb8`，owner trust
     `84e36550275c0bf2d859ea1ed37c718da5e0e88b6a1e875b0a6238078a387463`，overlay
     gen5，staging 已写入 `/private/preboot/.hios-gpu-5`（every-boot PASS）。
   - normal-metal2 `f8a8bfa6…`（P3 ADT）：GPU m12/`METAL ok`/overlay gen5/TRUST
     `2e5a4a4c…` 正常；仍 `surface rejected &w4a`/`swap rejected reason=4`；
     backboardd 未因 pipeline 崩溃（XR10 alias 保留）；`IOMemoryDescriptor` 行 588；
     UI 未完成（state=1）。
2. **sRGB gamut ADT + `r520_ca8bit`**
   - 用 `tools/kebab-adt-product.py` 将 `normal-metal2` ADT 的
     `/product/artwork-display-gamut` 从 `P3` 改为 `sRGB`（ADT sha
     `b69a30464124867812012a1b1bffacc07d08187e0629a0b49ace3f097918dd37`），boot
     `a63b1839…`；实机仍 `&w4a`/swap rejected（overlay gen5/TRUST `2e5a4a4c…`，
     GPU m12/`METAL ok`）。结论：**仅 sRGB ADT 未消除本机 `&w4a`**。
3. **XR10-off 插件（更早，ff7bdb4 已记录）**：`4e0fbba9…` 导致 backboardd
   `Metal failed to build render pipeline` 崩溃，证明不能关闭 XR10 alias；不重复。
4. **当前设备/Preboot**：normal0 `a3082758…` 已恢复；P0 本次启动 DCS `error=0`、
   BACKLIGHT 发布、overlay gen2、TRUST 3（`e7348dd7…`）、`hios-gpu-metal=0`、
   `UI? state=2 checkin-completed=1`（非人工验收）。Preboot 现存
   `.hios-gpu-2/3/4/5`；`.hios-gpu-5` 为计划前写入，待 P3 决定清理/保留。

## 5. P1 其余审计项

- **0643 与原 Sandbox**：主线 `patches/xnu/series` 仍 501 项，不含 0643；0643 仅用于
  离线 grant 候选。0643 参考 `UniXNU-main/patches/xnu-12377/zzw-native-adreno-sandbox-grant.patch`，
  只对设置了 `NativeSandboxGrantProcess` 的服务放行；会改变原 IOKit Sandbox 判定。
  是否进主线须 P3 单独授权/审查；本轮无变更。
- **方法 5 回退**：P1 只确认设计需求（插件在方法 19–21 缺失时回退方法 5），未在主机
  新增测试；现状见 `docs/GPU-M4-20H392.md` 与方法 5 记录，标 NOT_RUN。
- **SFNC 主机测试设计**：见 `docs/SFNC-DISPLAY-FENCE.md` §4；P1 补测试矩阵：
  * 正例：`SFNC` + LE u64 解析、handle→PA 三元组、ring0 target、`ring_done>=target`；
  * 边界：fence=0、bytes<12、非 SFNC 文本、未导入 BO、PA 匹配失败、ring1/preemption、
    restart/epoch 变化回退全局；
  * 负例：stub 返回 false、过期 BO/PA 重用、越界/未对齐；当前**均未执行**（NOT_RUN）。
- **0644 注释**：已修正 `patches/xnu/series` 中 0644 注释为“DCS 先、overlay 后”，与
  补丁正文一致；未改代码行为。
- **overlay host test**：未在本次 P1 重跑；gen2 host test 与 r520 离线核对的既有
  记录来自此前提交（见 `docs/A650-OFFLINE-20H392.md`）。本次未改插件/overlay 内容
  用于通过测试。

## 6. 仍缺、需 P3 授权后按参考推进

1. 在 20H392 上定位 `[display+0x220]` bit 3 / `[display+0x9f2]` bit 22 的 iOS 来源：
   - 读 `IOMobileFramebufferLegacy` 原版 iOS 方法/属性（模式描述符 `[0x230]`）；
   - 查 `graphics-featureset-class`、`artwork-display-gamut`、`text_fixups` 在本机
     是否足以让 CA 走 RGhA/BGRA；若无同板/已记录参考，先停下问，不自研解码；
   - 现有 `refs/gts7xlwifi` text_fixups 是 21H461（iPadOS 17）的偏移，不能直接套到
     20H392；需要对应 20H392 的参考或用户授权后才可设计。
2. 如保留 XR10 且 CA 只能给 `&w4a`，必须先找到同板/已记录 `&w4a` 解码参考；目前
   未见。
3. 其它 P4+ 项（权限、传输/BO_IMPORT、SFNC、像素与人工验收、P9 回退）按 PR #13
   计划依次执行，均需 P3 当次授权。

## 7. P4 进展补记（2027-01-01 00:50）

- 已用 native-text-fixup（0645）直接控制 `framebuffer_pixel_format`：返回 RGhA→CA 提交 `&RhA`；
  返回 BGRA→CA 提交 `&BGA`（0x26424741，顶层 stride 1088，alloc 10649600）。
- GopFramebuffer 按 pipa/gts7 参考为压缩 `&BGA` 增加 64 字节对齐（1080→4352）的行步长处理；
  实机 swap #1–#3 被接受、GPU 持续提交（SUBT n157）、UI state=2；人工显示/颜色/触摸确认 PENDING。
  细节见 `A650-OFFLINE-20H392.md` 文末。
