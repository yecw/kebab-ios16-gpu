# 推进计划（基于 `orig-display-migration` @ `ff7bdb4`）

日期：2027-01-01（Asia/Shanghai）。对象：kebab / SM8250 / 16 KiB XNU 8796.141.3 /
iOS 16.7.16 20H392，分支 `orig-display-migration`，基线提交
`ff7bdb45fda4319b48494eeef0b0c99e52cf4c1a`
（`docs(gpu): XR10-off breaks backboardd pipelines; &w4a is non-linear XR10; restore normal0`）。

本文是**推进计划**，不是完成报告，也不是实机操作授权。本轮只把计划写入仓库：
不实现驱动，不刷机，不 staging Preboot，不改 owner trust，不发布 accelerator，
不修改 UniXNU-kebab。后续任何实机 GPU / Preboot / trust / 发布步骤仍须用户当次明确授权。

本计划取代基于 `8d89f94` 的旧计划
[PR #12](https://github.com/yecw/kebab-ios16-gpu/pull/12)
（`docs/A650-ADVANCEMENT-PLAN.md`，该文件未进入当前默认分支）。旧计划把设备写成
`t12-a650-m4-defaultoff`、把 M4 staging / trust / accelerator 发布写成尚未执行；
这些前提已被 `8d89f94..ff7bdb4` 的提交和实机记录覆盖。不要再按 PR #12 的 A0–A10
顺序执行。

当前事实来源（按时间，后者覆盖前者的“当前设备”描述）：

- [`STATUS.md`](STATUS.md) 顶部 2027-01-01 00:10 段
- [`../README.md`](../README.md) 顶部
- [`A650-OFFLINE-20H392.md`](A650-OFFLINE-20H392.md) 文末 23:05–23:40 与 2027-01-01 00:10 节
- [`CODEX-GPU-HANDOFF-20261231.md`](CODEX-GPU-HANDOFF-20261231.md) 文首 2027-01-01 00:10 补记
- [`SFNC-DISPLAY-FENCE.md`](SFNC-DISPLAY-FENCE.md)
- [`GPU-M4-20H392.md`](GPU-M4-20H392.md)、[`GPU-16K-20261231.md`](GPU-16K-20261231.md)

部分文档仍保留过期现场，执行前以 STATUS / README 顶部为准：

- `README.md` 第二段交接横幅仍写 `t12-a650-m4-defaultoff`
- `CODEX-GPU-HANDOFF-20261231.md` §1 / §8 仍写 `origdisp30dvals` / HEAD `264d21d`
- `M4-PLUGIN-DELIVERY-PLAN.md` 文首与 §6 仍写默认关闭、未 staging
- `SFNC-DISPLAY-FENCE.md` §5 仍写“缺的是 PAS13/metal2 实机授权与验证”；mode 12
  注册已有实机记录，SFNC 消费端仍未实现
- `HANDOFF-ORIG-DISPLAY-MIGRATION.md` 顶部仍写默认关闭移植
- `docs/README.md` 在本计划加入前仍把 0544 列为最新主线
- `patches/xnu/series` 对 `0644` 的注释仍写“overlay 先于 auto DCS”；补丁正文是
  **DCS 先、overlay 后**

## 1. 证据分层

后一层不能由前一层代替。未做的层记 `NOT_RUN`。

| 层 | 含义 | 不能据此声称 |
| --- | --- | --- |
| 源码 / 主机 | 补丁顺序、ABI 对照、overlay host test、插件交叉构建、坏输入拒绝 | 实机构造、Metal 发现、像素、桌面合成 |
| 原生构建 | 完整内核、series 回放、raw/adapted 哈希、离线 boot 布局、watchdog 映射 | 刷入后的硬件行为 |
| 实机 | 指定镜像、串口命令、原始缓冲、人工画面、时间窗口 | 把类构造、进程存活、`state=2`、服务注册、`METAL ok` 或日志变少写成功能完成 |

禁止把下列中间状态写成 A650 Metal、桌面 GPU 加速或显示可用：

- `GPUDUMP` 出现 `METAL ok: accelerator registered` 或 `PUBLISH ok`；
- `UI? state=2`、backboardd / SpringBoard 存活；
- overlay gen2/gen3/gen4 mounted、`TRUST?` 3 模块；
- 0643 grant 候选让 backboardd 打开 `AGXDeviceUserClient`；
- XR10-off 插件完成 overlay/TRUST/GPU 注册；
- GOP swap 计数增加、`NativeLegacyDisplay start ok`；
- overlay host test、Rust 主机测试、QuartzCore 着色器主机编译通过；
- 离线 metal0/metal2/staging 镜像已打包；
- 历史 0609 `A650_FIRST_RENDER=PASS`（迁移前旧线，不是当前分支 Metal 资格）；
- 用户在 `origdisp27hold` 确认的显示亮、触摸正常（历史人工点，不外推到当前内核）。

`METAL ok` 只证明该次启动上加速器完成了 register，并且日志写了
`IOGPUFamily loaded, class size 136`。它不证明插件被 Metal 发现、客户端提交、
IOSurface 导入、GPU 像素或桌面合成。

## 2. 相对 PR #12 的状态变化

`8d89f94` 之后默认分支前进到 `ff7bdb4`。主要变化：

| 项 | PR #12 时（`8d89f94`） | 现在（`ff7bdb4`） |
| --- | --- | --- |
| 仓库布局 | 内嵌 kits/drivers，501 项含 `0643` | 15 个固定子模块；series **501** 项：保留 `0641`/`0642`，**排除** `0643`，新增 `0644` |
| 16K 构建入口 | `GpuPowerProbe.cpp` 的 DT 开关未编入实际 16K 归档 | `4c931d9`：`GpuProbe.cpp` + `KebabGopDisplay.cpp` 读取 `/chosen/hios-gpu-metal`；默认构建 `UNIXNU_PIPA_GPU_ACCELERATOR=0` |
| 预链接 | 旧本地 emitter | `XnuPrelink@117891a` 曾把 `__PRELINK_INFO` 放到追加组件之下，首次 500 项内核 panic；仓库用 host workaround 修复，子模块 pin 未改 |
| 设备镜像 | `t12-a650-m4-defaultoff`，无 overlay，trust 2 模块 | 当前 **normal0** `a3082758…`：overlay gen2、trust 3 模块、`hios-gpu-metal=0` |
| Preboot | 未写 | 已有 `.hios-gpu-2`（r520）、`.hios-gpu-3`（BGR10A2=NO）、`.hios-gpu-4`（XR10-off） |
| M4 激活 | 未授权、未执行 | 用户“有必要的时候可以直接刷机”后已做 staging、owner trust、normal-metal2；**当前阻塞已从“未发布”变成显示格式与 XR10 管线** |
| 加速器 | staged 构造、未 register | normal-metal2 实机 `METAL ok` 注册；主线无 `0643` 时 backboardd 等进程 `failed MACF` |
| 显示 | M2 GOP CPU 呈现 | grant 候选上 CA 提交 `&w4a`（`0x26773461`），`NativeLegacyDisplay` 拒绝，`swap rejected reason=4` |
| XR10 | 未测 | 关闭 NativeMetalXR10 alias 后 backboardd `Metal failed to build render pipeline`，SpringBoard 被杀，`UI? state=0` |
| SFNC | 未实现 | 仍是 `package/KebabGopDisplay.cpp` 中返回 `false` 的 stub |
| 回退 | 默认关闭 `b7436439…` | 已知回退：normal0 `a3082758…`、prelink 修复后的 defaultoff `58a6ab19…` |

PR #12 的 A1 主机项有一部分已被后续复核覆盖（overlay 自包含 589/589、r520 主机
126/126、QuartzCore 7/7）。A5/A6 的“缺调用入口”已被 `4c931d9` 和 normal-metal2
实机注册覆盖。A7/A8 仍未资格。旧计划没有 `&w4a`、XR10 alias、0643 主线排除、
Preboot 多 generation 残留这些当前阻塞。

## 3. 当前已资格状态

### 3.1 仓库与设备

| 项 | 当前值 |
| --- | --- |
| 默认分支 | `orig-display-migration` |
| HEAD | `ff7bdb45fda4319b48494eeef0b0c99e52cf4c1a` |
| series | 501 项；`0643` 文件仍在树中，**不在** `patches/xnu/series` |
| 当前设备镜像 | `t12-a650-m4r520dcsb-normal0`，boot `a308275880a3ca29a2650ed5e739fb33e73aa4ff3b8efc6fbe1b331e05a2d8a4` |
| 该镜像内核 | raw `696bc079…`，adapted `9d7ea35b…` |
| 当前 DT | overlay gen2 + `hios-gpu-metal=0`；未触发 GPU/PAS13 |
| 当前 trust | 3 模块，owner engineering cdhash `e7348dd7…`（r520 原插件） |
| 显示 + 触摸人工确认 | 仍停在历史点 `origdisp27hold`；当前 normal0 没有新的人工目视/触摸收据 |
| 亮度滑块 | 用户要求暂缓；hold-zero 仍是临时保护 |
| 面板 120 Hz | 未测 |
| 蓝牙 | 按仓库规则延期到可用 SpringBoard 之后 |

2027-01-01 00:10 恢复 normal0 的这次启动：`OVERLAY?` gen2 mounted，`TRUST?` 3 模块，
`UI? state=2`；**本次** `DSIPROBE error=5`，`BACKLIGHT` 未发布。同一镜像在
2026-12-31 21:25 曾记录 `DSIPROBE error=0 count=9` 且 `BACKLIGHT` 发布。因此
`0644` 不能写成每次启动都稳定通过。`UI? state=2` 不是新的人工显示验收。

### 3.2 实机已记录（当前分支，按证据边界）

| 项 | 证据边界 |
| --- | --- |
| M2 原版显示栈 | 预链接原版 `IOSurface` + `IOMobileGraphicsFamily` + `IOGPUFamily`；`NativeLegacyDisplay` 走 GOP CPU 呈现。门槛见 [`M2-CLEAN-QUALIFICATION.md`](M2-CLEAN-QUALIFICATION.md)。 |
| GOP 像素（M2） | `origdisp19gopcap3` source 2 全屏 UI `nonblack=2591997`。这是 scanout 内存证据，随后 CA blank 可清空 GOP。 |
| 可见显示 + 触摸 | 用户在 `origdisp27hold` 确认。组合是 `0635` AppleARMBacklight 身份 + 临时 hold-zero。 |
| 预链接布局修复后默认关闭 | boot `58a6ab19…`：无 kext range 错误；`OVERLAY?` 无 manifest；`TRUST?` 2 模块；`UI? state=2`。 |
| r520 staging gen2 | staging-tail `af66d390…` 写入 `/private/preboot/.hios-gpu-2`，8 文件 16,632,712 B，every-boot check PASS；随后按维护路径 panic 回 fastboot。 |
| normal0 首次健康启动 | 21:25：DCS `error=0`、BACKLIGHT 发布、overlay gen2、TRUST 3、`UI? state=2`、metal=0。 |
| normal-metal2 注册 | boot `6b605f76…`：GOP 入口调用 `native_gpu_probe`；`GPUDUMP` 记录 GPU bring-up、`PUBLISH ok`、`METAL ok`。同次 `row[21] ZAP nozap`。DCS/BACKLIGHT/overlay/TRUST/`UI? state=2` 有记录。backboardd 等进程 `AGXDeviceUserClient failed MACF`。这不是 Metal 可用。 |
| 0643 grant 候选 | boot `bebd4d14…`：backboardd 不再报 MACF；显示拒绝 `&w4a` 1080×2400 stride=1088 alloc=21299200；`swap rejected reason=4`；`IOMemoryDescriptor` 刷屏；UI 无法更新。0643 只在候选构建期间加入，主线 series 仍排除它。 |
| BGR10A2=NO 插件 | cdhash `750d95c7…`，overlay gen3：实机仍出现 `&w4a`。BGR10A2 不是唯一触发。 |
| XR10-off 插件 | cdhash `4e0fbba9…`，overlay gen4，boot `2861fc38…`：overlay/TRUST/GPU 注册有记录；backboardd `Metal failed to build render pipeline` 崩溃循环；SpringBoard 被杀；`UI? state=0`。**不能关闭 NativeMetalXR10 alias。** |
| 恢复 normal0 | 见 §3.1。本次 DCS `error=5`。 |

`GPUDUMP` 的 `ZAP nozap` 必须原样保留。它说明该次 mode 12 启动没有走 ZAP 行，
不能改写成 PAS13 已认证，也不能改写成 ZAP 已加载。PAS13 / `PIPAGPU` 的历史单次
授权已用完；后续再触发仍须当次明确授权。

### 3.3 仅构建 / 仅离线

- 官方布局：15 个 yecw 子模块已固定；`kits/XnuPrelink` pin 仍为 `117891a`。
- 预链接修复：`scripts/apply-xnu-prelink-fix.py` + `board.toml` archives +
  `patches/hosts/xnu-prelink-info-placement.patch`。修复后 `__PRELINK_INFO` 回到
  `0xadf4000`。上游 XnuPrelink 推送仍待凭据。
- 默认关闭 16K 构建与受控 accel1 构建均已做过；raw 哈希随 checkout 路径变化，
  不能跨路径比较。
- r520 插件离线包、gen3/gen4 overlay、对应 owner trust 与 normal2 镜像在仓库外
  `maintenance/`。公开计划只记录已写入 STATUS 的摘要前缀。
- `GPUDUMP` 原文在仓库外 `maintenance/t12-a650-m4r520dcsb-normal2/query-GPUDUMP.txt`，
  不能当作 porting-record 的可核验 device 证据文件。

### 3.4 仅源码 / 主机

- overlay host test：gen1 自包含路径 589/589；fixture 591/591。r520 候选当时未重跑
  overlay host test。
- r517/r520 Rust 主机测试 126/126；r520 插件严格签名检查通过。这不是真机加载。
- QuartzCore 20H392 样本 7/7 组特化通过；仍有 4 个 imageblock 布局或阶段不支持。
- P33 方法表只报告低三位能力；方法 19/21 提交环、方法 5 的 3872→3104 回退，
  均未在插件实机运行中取得返回值。
- `NativeLegacyDisplay` 接受的 scanout 格式是 `BGRA`（`0x42475241`）、`&BGA`
  （`0x26424741`）和 `RGhA`（`0x52476841`）。`&w4a`（`0x26773461`）不在其中。
- `&w4a` 记录为 stride=1088、alloc=21299200。`stride >= width*4`（4320）不成立；
  `NativeMetalXR10.scanout` 的 `pitch/8 >= width` 也不成立（1088/8=136 < 1080）。
  因此它不是线性 8 bpp FP16。旧 `KebabFramebuffer` 的 `KPF_W40A`（`0x77343061`）
  是另一个 FourCC，不能直接套用。
- SFNC：r520 在 `SET_METADATA` 发送 `"SFNC"` + LE u64 fence；P33 方法 9 只保存
  元数据；`package/KebabGopDisplay.cpp` 中的 `native_adreno_surface_fence` 返回
  `false`。显示端没有按表面等待 GPU 围栏。
- 0643 会改变 IOKit Sandbox 判定。主线排除它是为了保留原检查。grant 候选证明
  放行 backboardd 之后，下一阻塞是 `&w4a`，不是“打开成功即 Metal 可用”。

### 3.5 历史基线（不等于当前 Metal 已完成）

`STATUS.md` 后半仍保留迁移前记录：0609 `A650_FIRST_RENDER=PASS`、16K P3.2 启动等。
这些属于旧线。0609 检查点写明 `A650_METAL_FIRST_EXECUTION=NOT_RUN`。
见 [`GPU-METAL-0609-CHECKPOINT.md`](GPU-METAL-0609-CHECKPOINT.md)。

## 4. 尚未完成

1. **显示端消费当前 CA 表面**：在保留 XR10 alias 的前提下，让 20H392 QuartzCore
   产生 `NativeLegacyDisplay` 能接受的布局，或找到同板参考来解码压缩 `&w4a`。
   关闭 XR10 已被实机否定。
2. **插件客户端权限**：主线无 0643 时 backboardd 打开加速器被 MACF 拒绝。任何
   放行方案都不得把真实 MACF/ACL/Sandbox 失败改写成成功；0643 是否进入主线须
   单独授权和审查。
3. **Metal 发现与传输实测**：`NativeAdrenoMetalDevice` 枚举、open `0x4147`、
   QUERY/GET_DEVICE_INFO ABI v2 与 A650 `0x06050002`、真实原版 IOSurface
   `BO_IMPORT`、方法 5 回退、`WAIT_FENCE`。注册成功不能代替这些项。
4. **SFNC 消费端**：契约已写在 [`SFNC-DISPLAY-FENCE.md`](SFNC-DISPLAY-FENCE.md)，
   代码仍是 stub。单独 GOP 非黑也可能来自 CPU。
5. **至少一帧 A650 写入原版 IOSurface / 显示链**，并有 GOP/帧扫描像素证据和用户
   对显示与触摸的确认。
6. **DCS / BACKLIGHT 间歇失败**：normal0 恢复启动出现 `error=5`。`0644` 的一次
   成功不能外推。
7. **Preboot 多 generation 残留**：`.hios-gpu-2/3/4` 都在。回退 normal0 使用 gen2；
   默认关闭镜像无 overlay manifest。清理或改挂载 generation 须授权。
8. **XnuPrelink 上游修复**：当前靠构建树 host workaround。
9. **显示收尾**：source 3 原版 IOSurface ID 抓帧仍返回 95；logical 1125×2436 未收口。
   亮度滑块暂缓。
10. **长期稳定**：`origdisp30dvals` 约 4.4 小时 panic，原因未保留。当前 normal0
    没有新的长跑记录。
11. **面板 120 Hz** 未测。
12. 原版 `IOGPU` 704B provider 生命周期仍未单独资格。

## 5. 授权边界

本计划 PR 本身不执行下列动作。后续开发在用户当次明确确认之前，只允许：

- 不写设备的源码/主机审计、overlay/格式/SFNC 对照、文档更新；
- 默认关闭或当前 normal0 路径的原生构建与离线布局核对；
- 保持当前 normal0 现场，或在失败后按已记录回退候选恢复；
- 只读核对 `OVERLAY?` / `TRUST?` / `UI?` / DCS，并写明它们不是人工验收。

下列动作必须先获得用户当次明确确认，缺一项就停：

1. 是否继续方案 A（Preboot GPU overlay），以及是否允许再写新的
   `/private/preboot/.hios-gpu-<generation>`。
2. 是否允许再次 staging、改 owner trust（新插件 cdhash）、刷 normal-metal2
   或 grant 候选。
3. 是否允许把 `0643` 纳入主线，或改用其他不削弱原 Sandbox 判定的参考方案。
4. 是否允许再次触发 mode 12 的 GPU 硬件链；PAS13 / `PIPAGPU` 须单独点名授权。
5. 失败现场保留与回退：normal0 `a3082758…` 或 defaultoff `58a6ab19…`；是否允许
   清理 Preboot 上的 gen3/gen4。
6. 是否允许为 `&w4a` / XR10 改插件能力、CA 布局或 `NativeLegacyDisplay` 解码。
   无同板或已记录参考时停下来问，不自研格式转换。

硬限制（全程有效）：

- 只刷已确认设备的 `boot_b`；不格式化、不重分区、不覆盖 userdata。
- 保留硬件 Root/nonce、既有 bank/systembag、加密 Data、原 MACF/ACL/Sandbox、原 watchdog。
- 不把 proprietary / 可刷写二进制、密钥、私人 Data 写入 git。
- 失败先保留现场，不提前回滚，不把真实失败改写成成功。
- 同一 Mac 构建树只运行一个构建；同一设备只允许一个串口所有者。
- 用户未重新指定前，不改当前显示/触摸组合，不把时间花在亮度滑块上。
- 不修改 UniXNU-kebab。

## 6. 有序里程碑

每个里程碑都要留下实际做到的那一层。未做的层写 `NOT_RUN`。后一里程碑不得把前一
里程碑的中间证据升级成 Metal 完成。

### P0 保持当前 normal0 基线并记账

结果：设备继续跑 `t12-a650-m4r520dcsb-normal0`；metal=0；不发布新的 accelerator
实验；把 DCS 间歇失败单独记录。

验收：

- 实机：`OVERLAY?` generation 2 mounted；`TRUST?` 3 模块且 owner `e7348dd7…`；
  `/chosen/hios-gpu-metal=0`；未触发 GPU/PAS13。
- 实机：记录本次 `DSIPROBE` 返回值与 `BACKLIGHT` 是否发布。`error=5` 记失败，
  不改写成通过。
- 实机：`UI?` 可记录 `state=2`，同时写明这不是新的人工目视/触摸验收。
- 源码：确认默认构建 `PIPA_GPU_ACCELERATOR=0`，metal=0 不调用 `native_gpu_probe()`。

未通过则先恢复已记录回退现场，不进入后续实机 GPU 步骤。

### P1 不写设备的源码与主机补齐

结果：在不改 trust、不 staging、不发布的前提下，把当前阻塞所需的主机证据补齐。

允许的工作：

- 对照 r520 `NativeMetalXR10.h` / `NativeMetalXR10Board.h`、AdrenoMetal 前端扣留
  XR10、pipa `PipaHakiosMetal` 默认关闭 XR10 的参考，列出**保留 alias** 时
  20H392 backboardd 可能选出的表面格式。标明哪些只是参考、哪些已有本机日志。
- 为 `&w4a` 做只读布局审计：FourCC、stride、alloc、planes、与 `BGRA`/`&BGA`/`RGhA`
  的差异。禁止把 `KPF_W40A` 当成同一格式。
- 重跑或补跑 overlay host test，覆盖当前 gen2 记录；不为通过测试去改插件内容。
- 为方法 19–21 缺失时回退到方法 5 写主机对照；标明这不是插件实机运行。
- 按 [`SFNC-DISPLAY-FENCE.md`](SFNC-DISPLAY-FENCE.md) 写主机测试设计：SFNC 解析、
  PA 三元组匹配、ring/epoch 回退。本里程碑可以只提交测试设计与失败用例，不把
  stub 改成真等待，除非后续实现里程碑已获授权。
- 审计 0643 与原版 Sandbox 判定的差异；主线继续排除 0643，除非 P3 明确授权纳入。
- 核对 `0644` 源码顺序（DCS 完成后再 overlay prepare）与 series 注释不一致处。

验收：

- 主机：测试命令、通过/失败计数、已知失败原因。
- 源码：格式表、未实测项清单、参考链接。
- 原生构建：若本里程碑改了默认关闭源码，必须重新完整构建并记录 raw/adapted 哈希。
- 实机：本里程碑不要求新的 GPU 启动。

### P2 显示、DCS 与长期稳定的并行观察（不阻塞 P1）

结果：把与“Metal 是否完成”无关、但会影响可用桌面判断的缺口单独记账。

- 亮度滑块继续暂缓。hold-zero 保持现状。
- 在 normal0 上只读观察 DCS / BACKLIGHT 是否再次 `error=5`。需要重刷才能复现时，
  先取得 P3 授权。
- source 3 抓帧、logical 1125×2436、CA 状态：可做只读核对。
- 若继续长跑，记录时长、watchdog、是否 panic、panic 原因是否保留。
- 120 Hz 保持未测。

验收：每项单独记录 `NOT_RUN` 或实测窗口。不把显示收尾完成写成 GPU 完成。

### P3 向用户请求当次授权

结果：用户对 §5 各项给出明确答复。未答复则停在 P0–P2。

验收：书面记录路线、Preboot generation、trust、0643、mode 12/PAS13、`&w4a` 改法、
回退与 Preboot 清理。2026-12-31 的“有必要的时候可以直接刷机”只覆盖当时已做的
操作，不自动授权本计划的下一步实机实验。

### P4 保留 XR10 alias，解决 `&w4a` 显示拒绝

前置：P1 的格式审计完成；P3 授权了对应的插件或显示改动。禁止再做 XR10-off。

结果：backboardd 在 Metal 路径上提交的表面能被当前 GOP/`NativeLegacyDisplay`
接受，或有同板参考证明的压缩 `&w4a` 解码路径把像素变成 scanout BGRA。

候选方向（只允许有参考的那一条，选定前停）：

1. 参考 NativeMetalXR10 的 panel opt-in / `NM_V2_XR10_PANEL_LAYOUT`，让 CA 产生
   显示端已接受的 `RGhA` 或线性布局，同时保持 XR10 alias 供 QuartzCore 建管线。
2. 参考 AdrenoMetal / gts7 / pipa 前端，对 render server 扣留会选出 `&w4a` 的能力，
   但必须先证明 20H392 backboardd 仍能建 XR10 管线。BGR10A2=NO 已经失败，不能重做
   同一实验当作新方案。
3. 若必须消费 `&w4a`，先找到同板或已记录的压缩 XR10 解码参考，再谈实现。没有参考
   就停。

验收：

- 源码/主机：选定参考、格式检查、拒绝路径测试。
- 原生构建：若改了内核或显示组件，记录完整构建哈希。插件改动记录新 cdhash，
  不得复用旧 owner trust。
- 实机（授权后）：不再出现 `surface rejected ... fmt=0x26773461` 与
  `swap rejected reason=4` 循环；backboardd 不因 `Metal failed to build render pipeline`
  退出；`UI?` 可记录，但人工显示/触摸仍须用户确认。
- 失败：保留 gen/trust/日志，回到 normal0。不关闭 XR10 alias。

本步通过只证明显示端不再拒绝当前表面，不证明 A650 已写出正确像素。

### P5 客户端权限（不放宽原检查，除非用户点名授权 0643）

前置：P3 对权限方案有明确答复。

结果：backboardd 能按记录的参考路径打开加速器 user client，同时其他进程的
MACF/Sandbox 拒绝保持真实。

验收：

- 主线默认：继续排除 0643；记录 `failed MACF` 为真实拒绝。
- 若授权 0643 候选：只放行清单内进程；FitnessWidget/chronod 等清单外拒绝须仍在。
- 打开成功不是 Metal 资格。随后必须进入 P6，不能停在“backboardd 不再报 MACF”。

### P6 驱动传输与真实 IOSurface 导入

前置：P4 显示不再拒绝表面；P5 客户端能打开；插件 overlay/trust 与当前 cdhash 匹配。

按 [`M4-PLUGIN-DELIVERY-PLAN.md`](M4-PLUGIN-DELIVERY-PLAN.md) §5 逐项实测：

1. Metal 枚举到 `NativeAdrenoMetalDevice`。
2. open type `0x4147`；tunnel/mailbox。
3. `QUERY` / `GET_DEVICE_INFO` 返回 ABI v2 与 A650 `0x06050002`。
4. `CREATE_QUEUE`、`GET_STATUS`。
5. `BO_IMPORT` 导入**真实原版 IOSurface**；`BO_MAP`。
6. `SUBMIT`：方法 5 回退；方法 19–21 不存在时的实际路径。
7. `WAIT_FENCE`。

验收：每项保存原始返回与缓冲摘要。主机对照、`METAL ok`、旧 0609 离屏像素都不能
代替本步。`BO_IMPORT` 失败则停在本步。

### P7 SFNC 消费与显示等待

前置：P6 的导入与提交/等待通过。实现前再核对
[`SFNC-DISPLAY-FENCE.md`](SFNC-DISPLAY-FENCE.md) 与固定 GopFramebuffer 的
`gpuWrote` 查询语义。

结果：`setMetadata` 识别 SFNC；`native_adreno_surface_fence` 按表面 PA 返回对应
围栏；显示端在呈现前等待，而不是继续走返回 `false` 的 stub。

验收：

- 主机：解析、匹配、ring、epoch 回退测试。
- 实机：GOP 路径观察到等待 `ring_done >= surf_target` 或记录的全局 fallback；
  无匹配时的行为与显示端约定一致。
- 未实现 SFNC 时，不得把 GOP 非黑写成 GPU 已同步完成。

### P8 至少一帧 A650 写入原版 IOSurface / 显示链

前置：P6 通过；若合成依赖显示等待，则 P7 也要通过。

结果：至少一帧经 A650 写入原版 IOSurface 或显示链，并有独立像素证据。

验收：

- 实机：GOP source 2 抓帧或帧扫描出现与该提交对应的非黑/可复核像素；保存 crc/bbox。
- 实机：说明 CoreAnimation 是走了新设备，还是仍走软件路径及原因。
- 实机：无 panic、无 watchdog 失联、无 SB ABORT；显示不因 `&w4a` 拒绝而停更。
- 人工：用户确认桌面仍可见、可触摸。抓帧非黑不能代替人工确认。
- `origdisp27hold` 的历史确认不能代替本步。

未同时满足像素证据与人工确认，不得写“A650 桌面加速可用”。

### P9 安全、卷、Preboot 与回退复核

结果：改动后三卷 userdata、Preboot、加密 Data 仍可挂载；Root/nonce、bank、
MACF/ACL/Sandbox、watchdog 语义未改；trust 原 Apple 2 模块不变；回退可恢复。

验收：原安全回归窗口、卷挂载、`OVERLAY?`/`TRUST?` 与当前 generation 一致、
回退到 normal0 或 defaultoff 后的启动记录。最终是否保留 M4 改动由用户确认。

### P10 后续（不纳入第一可用 Metal）

- 原版 `IOGPU` 704B provider 若后续决定需要，另立资格。
- GPU IRQ 投递：0609 线仍为 `NOT_RUN`。
- XnuPrelink 上游提交与去掉 host workaround。
- 亮度滑块、logical 画布、source 3、120 Hz、蓝牙：各自独立，不并入 P8。
- 相机、Wi-Fi、基带、音频等外设计划 PR 不改变本计划的 GPU 资格。
- `IOMemoryDescriptor physical with managed page` 刷屏：单独记账，不把它写成
  致命 panic，也不把它写成已修复。

## 7. 第一可用 A650 Metal 定义

同时满足才可称为当前分支上的第一可用 A650 Metal：

1. 用户当次授权的路线已执行，且 P9 安全/卷/Preboot/回退复核通过。
2. normal0 或默认关闭路径仍可恢复；失败记录完整。
3. XR10 alias 保持开启；backboardd 不再因缺 XR10 管线崩溃。
4. 显示端接受当前 CA 表面，或有资格化的 `&w4a` 解码；无 `swap rejected reason=4` 循环。
5. 插件被 Metal 发现，客户端按记录的权限路径打开，驱动传输与真实 IOSurface
   `BO_IMPORT` 实测通过。
6. 至少一帧 A650 写入显示链，并有 GOP/帧扫描像素证据。
7. 用户确认显示与触摸仍可用。
8. 记录中明确区分源码/主机、原生构建、实机三层；未测项保持 `NOT_RUN`。

在此之前，任何“`METAL ok`”“AGX 已注册”“UI state=2”“overlay 已挂载”
“grant 后 open 成功”“host test 通过”都只记为对应里程碑的局部证据。

## 8. 风险

- **把注册写成 Metal 完成。** `METAL ok`、`PUBLISH ok`、`state=2` 都不是像素或人工验收。
- **再次关闭 XR10。** 实机已证明 backboardd 需要 XR10 管线。
- **把 `&w4a` 当成线性 FP16 或 `KPF_W40A`。** FourCC、stride、scanout 条件都不符合。
- **把 0643 放进主线却不审查 Sandbox。** 仓库规则要求保留原 MACF/ACL/Sandbox。
- **Preboot 多 generation。** gen3/gen4 仍在；normal0 依赖 gen2。回退前必须核对待挂载
  generation 与 trust cdhash 是否匹配。
- **DCS 间歇 `error=5`。** 同镜像两次启动结果不同；BACKLIGHT 缺失时不要写成显示资格。
- **PAS13 / ZAP 记录含糊。** 本次 metal2 日志是 `ZAP nozap`；不得补写成已认证。
- **未授权写 Preboot/trust/发布。** 会改变可恢复现场。
- **旧计划与旧交接误导。** PR #12、handoff §1、M4 方案文首都落后于当前 HEAD。
- **旧线证据误用。** 0609 First Render、16K P3.2、0544 手势、`origdisp27hold` 都不能
  替代当前分支 GPU 资格。

## 9. 范围外

- 本计划本轮不实施代码，不刷机，不 staging，不改 trust，不发布 accelerator。
- 不修改 UniXNU-kebab。
- 不更新、不合并 PR #12；只在本文宣布它已被取代。
- 不把亮度滑块、120 Hz、蓝牙、相机纳入 A650 第一可用定义。
- 不交付 IPSW、专有二进制、可刷镜像、密钥或私人 Data。
- 不把历史 0609/16K 记录改写成当前 Metal 资格。
- 不在未授权时把 `hios-gpu-metal` 设为 1 或 2，不关闭 NativeMetalXR10。

## 10. 建议的下一步（仍待授权）

1. 保持设备 normal0 现场，完成 P0 记录，尤其是本次 DCS `error=5`。
2. 做 P1 主机/源码补齐：XR10 保留前提下的格式审计、`&w4a` 对照、SFNC 测试设计。
   不写设备。
3. 向用户请求 §5 当次授权。
4. 仅在授权后按 P4 → P5 → P6 → P7 → P8 → P9 推进；每步独立收据。
   当前第一阻塞是 **保留 XR10 alias 并让显示端消费 CA 表面**，然后才是权限、
   传输、SFNC 与像素验收。
