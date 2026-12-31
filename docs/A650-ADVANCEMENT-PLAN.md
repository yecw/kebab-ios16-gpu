# A650 推进计划（基于 `orig-display-migration` 当前资格）

日期：2026-12-31（Asia/Shanghai）。对象：kebab / SM8250 / 16 KiB XNU 8796.141.3 /
iOS 16.7.16 20H392，分支 `orig-display-migration`，基线提交
`8d89f9417201758663bd4cce21bbcad3327dce7d`。

本文是**推进计划**，不是完成报告，也不是实机操作授权。本轮只把计划写入仓库：
不实现驱动，不刷机，不 staging Preboot，不改 owner trust，不发布 accelerator，
不修改 UniXNU-kebab。M4 激活仍须用户当次明确授权。

当前事实来源：[`STATUS.md`](STATUS.md) 顶部 2026-12-31 12:40 段、
[`../README.md`](../README.md)、[`../HANDOFF-ORIG-DISPLAY-MIGRATION.md`](../HANDOFF-ORIG-DISPLAY-MIGRATION.md)、
[`M4-PLUGIN-DELIVERY-PLAN.md`](M4-PLUGIN-DELIVERY-PLAN.md) §6、
[`CODEX-GPU-HANDOFF-20261231.md`](CODEX-GPU-HANDOFF-20261231.md) §7.1、
[`METAL-PLUGIN-COMPAT-20H392.md`](METAL-PLUGIN-COMPAT-20H392.md)、
[`ACCELERATOR-ABI-20H392.md`](ACCELERATOR-ABI-20H392.md)。
`CODEX-GPU-HANDOFF-20261231.md` §1 与 `M4-PLUGIN-DELIVERY-PLAN.md` 文首仍写设备跑
`origdisp30dvals`，已被默认关闭恢复覆盖；以 STATUS 顶部与 README 顶部为准。

## 1. 证据分层

后一层不能由前一层代替。未做的层记 `NOT_RUN`。

| 层 | 含义 | 不能据此声称 |
| --- | --- | --- |
| 源码 / 主机 | 补丁顺序、ABI 对照、overlay host test、坏输入拒绝 | 实机构造、Metal 发现、像素 |
| 原生构建 | 完整内核、series 回放、raw/adapted 哈希、离线 boot 布局 | 刷入后的硬件行为 |
| 实机 | 指定镜像、串口命令、原始缓冲、人工画面、时间窗口 | 把类构造、进程存活、`state=2`、服务注册或日志变少写成功能完成 |

禁止把下列中间状态写成 A650 Metal 或桌面 GPU 加速已验收：

- staged `AGXAccelerator` 构造成功但未 attach/register；
- SpringBoard / backboardd 存活，`UI? state=2`；
- overlay host test 通过；
- 离线 metal0/metal2/staging 镜像已打包；
- 默认关闭启动走到 UI check-in 且短窗口无 panic；
- 历史 0609 `A650_FIRST_RENDER=PASS`（迁移前旧线，不是当前分支 Metal 资格）。

## 2. 当前已资格状态

### 2.1 仓库与设备

| 项 | 当前值 |
| --- | --- |
| 默认分支 | `orig-display-migration` |
| HEAD | `8d89f9417201758663bd4cce21bbcad3327dce7d`（`feat(m4): default-off Preboot GPU overlay, trust report and accelerator DT switch`） |
| series | 501 项，含 `0641` overlay/staging、`0642` `TRUST?`、`0643` `NativeSandboxGrantProcess` |
| 当前设备镜像 | `t12-a650-m4-defaultoff`（boot `b7436439…`，原 ADT、原 2 模块 trustcache、无 DT 开关） |
| 默认关闭内核 | raw `f6daddb9…`，adapted `3a4d3c29…` |
| 显示 + 触摸人工确认 | 停在 `origdisp27hold`：用户确认显示亮、触摸正常 |
| 亮度滑块 | 用户要求暂缓；hold-zero 是临时保护 |
| 面板 120 Hz | 未测 |
| 蓝牙 | 按仓库规则延期到可用 SpringBoard 之后 |

### 2.2 实机已资格（当前分支）

| 项 | 证据边界 |
| --- | --- |
| M2 原版显示栈 | 预链接原版 `IOSurface` + `IOMobileGraphicsFamily` + `IOGPUFamily`；`NativeLegacyDisplay` 走 GOP CPU 呈现。`origdisp17m2final` 上 SpringBoard `state=2 checkin-completed=1`，>240s 无 panic。门槛见 [`M2-CLEAN-QUALIFICATION.md`](M2-CLEAN-QUALIFICATION.md)。 |
| GOP 像素 | `origdisp19gopcap3` source 2：全屏 UI `nonblack=2591997 bbox=0,0-1079,2399`。随后 CA blank 帧清空空闲 GOP。这是 scanout 内存证据。 |
| DCS / 背光 | `origdisp20vblank5`：`DSIPROBE error=0 count=9 brightness=399/349/399`，发布 `KebabBacklightControl`。`origdisp22bkl2`：AppleARMBacklight 身份 `impersonate=1 conforms=1`，CoreBrightness 发出 0 nits 并应用到 DCS51。`DCLKTEST error=0 restored=1`。 |
| 可见显示 + 触摸 | 用户在 `origdisp27hold` 确认显示亮、触摸正常。组合是 `0635` AppleARMBacklight 身份 + 临时 hold-zero 保持初始 DCS 399。 |
| M4 默认关闭启动 | `origdisp30dvals` 约 4.4 小时后 panic（watchdog polls=16020，原因未保留，随后 fastboot）。恢复刷 `t12-a650-m4-defaultoff`。启动日志：`KEBAB GPU OVERLAY: no manifest in the device tree, nothing mounted`；`OVERLAY?` 无 manifest；`TRUST?` 2 个 base 模块；`UI?` state=2，backboardd pid=56；boot 后约 4 分钟无 panic。 |

`UI? state=2`、backboardd 存活、约 4 分钟无 panic，只证明该次默认关闭启动走到原版 UI
check-in 且短窗口未崩。仓库没有把这次默认关闭启动写成新的人工目视/触摸验收。
显示亮、触摸正常的人工确认仍停在 `origdisp27hold`。默认关闭恢复不能称为长期稳定。

### 2.3 仅构建 / 仅离线

- 默认关闭内核已构建：raw `f6daddb9…`、adapted `3a4d3c29…`，series 501。
- 离线 M4 产物在仓库外 `maintenance/t12-a650-m4-stage1/`：staging-tail img
  `dbb49a48…`、normal-metal0 `00ed3a46…`、normal-metal2 `060ba791…`、owner trust
  3 模块 `e5fe8b99…`。**未 staging、未写 Preboot、未改 trust、未发布 accelerator。**
- `mk-arg-boot.py --trustcache` 已加，diff 记在 `patches/hosts/mk-arg-boot-trustcache.patch`。
- `/chosen/hios-gpu-metal`：缺省/0 保持默认关闭；1 运行 M3 电源链但不发布插件名；
  2 运行 M3 链并 `publishMetal()`。当前实机 ADT 无该属性。

### 2.4 仅源码 / 主机

- 参考 overlay host test（ASan/UBSan）：真实 gen1 记录 **588/589**（唯一失败是测试硬编码
  Turnip dylib，自包含 iOS16 插件没有该文件）；同布局 fixture **591/591**。
- 预构建 `NativeAdrenoMetal.bundle`（adhoc CDHash `0abd6e00…`）与 P33 Adreno650 的
  ABI/传输审计是离线结论：大概率兼容。方法 19–21 回退到 Submit **未在插件运行中实测**。
  见 [`METAL-PLUGIN-COMPAT-20H392.md`](METAL-PLUGIN-COMPAT-20H392.md)。
- M3：20H392 `IOAcceleratorES` 136B/168 vtable、原版 `IOGPU` 704B、
  `IOGPUDeviceUserClient` 304B 已在实机测到类形状；`origdisp16agx` 上 staged
  `AGXAccelerator` **构造成功但未 attach/register**。这不是 Metal 资格。
  见 [`ACCELERATOR-ABI-20H392.md`](ACCELERATOR-ABI-20H392.md)。

### 2.5 历史基线（不等于当前 Metal 已完成）

`STATUS.md` 后半仍保留迁移前记录：0609 `A650_FIRST_RENDER=PASS`（旧 GPU 命令/ZAP/离屏
2D）、16K P3.2 启动等。这些属于旧线，不能当成当前 `orig-display-migration` 上的
Metal / 桌面 GPU 加速已验收。0609 检查点写明 `A650_METAL_FIRST_EXECUTION=NOT_RUN`、
`GPU_IRQ_DELIVERY=NOT_RUN`。见 [`GPU-METAL-0609-CHECKPOINT.md`](GPU-METAL-0609-CHECKPOINT.md)。

## 3. 尚未完成

1. **M4 激活未授权、未执行**：Preboot staging、owner trust 追加、`hios-gpu-metal=1/2`
   启动、accelerator/插件发布、Metal 发现与 A650 合成。用户只说优先 GPU；交接明确要求
   当次确认后才能写 Preboot/trust/发布。
2. **原版 `IOGPU` 704B provider 生命周期**、A650 对原版 IOSurface 的 GPU BO 导入与显示
   fence：未做。
3. **M3 mode 9 / `publishMetal` 硬件链**尚未在 M4 场景实机验证。
4. **方法 19–21 回退、真实 IOSurface `BO_IMPORT`、Sandbox/selector 探测**：未在插件运行中实测。
5. **显示收尾**：source 3 原版 IOSurface ID 抓帧仍返回 95；logical 1125×2436 未收口；
   `BACKLIGHT DISPLAY ready` / CA 状态仍待核对。亮度滑块暂缓。
6. **长期稳定**：`origdisp30dvals` 约 4.4 小时 panic，原因未保留；默认关闭恢复只观察了
   约 4 分钟。
7. **面板 120 Hz** 未测。
8. 旧 0068 的 `KebabNoAccelerator` / `ACCEL?` open 计数未移植；需要时再按旧
   `KebabGpuAccelOpens.h` 接入，不把缺计数写成发布失败或成功。

## 4. 授权边界

在用户当次明确确认之前，只允许：

- 默认关闭内核的源码/主机/原生构建与离线布局核对；
- 不写设备的 ABI / overlay / trust 结构审计；
- 保持当前 `t12-a650-m4-defaultoff` 现场，或在失败后按已记录回退候选恢复；
- 文档与计划更新。

下列动作必须先获得用户当次明确确认，缺一项就停：

1. 交付路线：方案 A（同机 Preboot GPU overlay，不写 Data/SystemOS）或其它已记录方案。
2. Preboot 维护 staging：写入 `/private/preboot/.hios-gpu-<generation>`，以及备份/回滚方式。
3. DarwinBoot payload 追加 owner trust 模块（插件 CDHash `0abd6e00…`）；原 Apple 2 模块
   必须逐字节不变；不放宽 AMFI/MACF/ACL/Sandbox。
4. 受控 M4 启动：打开 `/chosen/hios-gpu-overlay` 与 `/chosen/hios-gpu-metal`，发布
   `AGXAccelerator`（attach/register/`MetalPluginName`/`MetalPluginClassName`）并运行预构建插件。
5. 失败现场保留与回退：是否允许回到已记录干净镜像并保留日志。

硬限制（全程有效）：

- 只刷已确认设备的 `boot_b`；不格式化、不重分区、不覆盖 userdata。
- 保留硬件 Root/nonce、既有 bank/systembag、加密 Data、原 MACF/ACL/Sandbox、原 watchdog。
- 禁止再次触发 PAS13 / `PIPAGPU`。
- 不把 proprietary / 可刷写二进制、密钥、私人 Data 写入 git。
- 失败先保留现场，不提前回滚，不把真实失败改写成成功。
- 同一 Mac 构建树只运行一个构建；同一设备只允许一个串口所有者。
- 用户未重新指定前，不改当前可用的显示/触摸组合，不把时间花在亮度滑块上。

## 5. 有序里程碑

每个里程碑都要留下实际做到的那一层。未做的层写 `NOT_RUN`。后一里程碑不得把前一里程碑
的中间证据升级成 Metal 完成。

### A0 保持默认关闭基线

结果：当前设备继续跑默认关闭候选；显示/触摸不回退；M4 开关保持关闭。

验收：

- 实机：`OVERLAY?` 无 manifest；`TRUST?` 2 个 base 模块；无 DT `hios-gpu-metal`；
  启动日志含 `nothing mounted`。
- 实机：`UI?` 可记录 `state=2`，同时写明这不是新的人工目视/触摸验收。
- 源码：确认 `hios-gpu-metal` 缺省为 0，`publishMetal()` 不被默认启动调用。

未通过则先恢复默认关闭现场，不进入后续实机 GPU 步骤。

### A1 不写设备的源码与主机补齐

结果：在不改 trust、不 staging、不发布的前提下，把仍缺的主机证据补齐并记录。

允许的工作：

- 重跑 overlay host test，记录 588/589 与 591/591 的边界，不为通过测试去改插件内容。
- 为方法 19–21 缺失时回退到方法 5 `Submit` 写主机对照；标明这不是插件实机运行。
- 审计原版 `IOGPU` 704B 构造/析构/vtable/必要回调；决定后续是发布原版 IOGPU provider
  还是只发布 staged `AGXAccelerator`。类形状记录不等于 provider 已发布。
- 审计 A650 `BO_IMPORT` 对原版 IOSurface 地址/寿命/多段导入的契约；标明真实导入
  `NOT_RUN`。
- 核对离线 staging-tail / metal0 / metal2 / 3 模块 trust 的长度、SHA、DT 属性与
  boot_b `0x4800000` 布局；产物留在仓库外 `maintenance/`。

验收：

- 主机：测试命令、通过/失败计数、唯一已知失败原因。
- 源码：ABI 表与未实测项清单。
- 原生构建：若本里程碑改了默认关闭源码，必须重新完整构建并记录 raw/adapted 哈希；
  未改源码则沿用 `f6daddb9…` / `3a4d3c29…`。
- 实机：本里程碑不要求新的 GPU 启动。

### A2 显示与长期稳定的并行观察（不阻塞 A1）

结果：把与 GPU 无关、但会影响“可用桌面”判断的缺口单独记账。

- 亮度滑块继续暂缓。hold-zero 保持现状，不在本计划里改成最终方案。
- source 3 抓帧、logical 1125×2436、`BACKLIGHT DISPLAY ready` / CA 状态：可做只读核对，
  不把它们写成 Metal 前置，除非后续 A650 合成必须依赖其中一项。
- 默认关闭镜像若继续长跑，记录时长、watchdog、是否 panic、panic 原因是否保留。
  约 4 分钟无 panic 不能外推为长期稳定。`origdisp30dvals` 约 4.4 小时 panic 原因仍未知。
- 120 Hz 保持未测。软件 vsync=60 或定时器不能证明面板 120 Hz。

验收：每项单独记录 `NOT_RUN` 或实测窗口。不把显示收尾完成写成 GPU 完成。

### A3 向用户请求 M4 当次授权

结果：用户对 §4 五项给出明确答复。未答复则停在 A0–A2。

验收：书面记录路线、Preboot、trust、发布、回退五项的当次确认。
“优先搞 GPU”不等于这五项已授权。

### A4 授权后的 Preboot staging 与 trust 准备

前置：A3 全部确认。只动受控 Preboot 与 `boot_b` payload，不动 Data/SystemOS/userdata。

步骤：

1. 备份并记录现有 `boot_b`、Preboot、trust 现场与回退镜像。
2. 维护模式 staging：从 boot_b 尾段读取已核对的 generation 记录，校验 SHA-256/权限后
   写入 `/private/preboot/.hios-gpu-<generation>`。
3. 正常启动只读核对：`OVERLAY?` 报告 manifest/stage/cdhash；失败不挂载。
4. 仅在用户确认后，把 3 模块 owner trust 写入 boot payload；`TRUST?` 须显示原 2 个
   Apple 模块仍在，外加 owner 模块。原模块字节必须与刷前一致。

验收：

- 实机：staging 前后 Preboot 可挂载；Data/SystemOS 未改；`OVERLAY?`/`TRUST?` 原始输出。
- 本步仍不发布 accelerator，除非 A3 同时授权了发布且后续 A5/A6 的 DT 开关已按计划打开。
- 失败保留现场，按已确认回退方式恢复，不自动重试会改变 Preboot 或 trust 的写入。

### A5 `hios-gpu-metal=1`：M3 电源链，不发布插件名

前置：A4 的 overlay 只读挂载已按授权完成；用户允许受控启动。

结果：DT `hios-gpu-metal=1` 运行既有 M3 电源链（mode 9），**不**调用 `publishMetal()`。

验收：

- 实机：电源/GMU/CP 链按现有探针记录；显示/触摸不回退；无 panic、无 watchdog 失联。
- 实机：IORegistry 中仍无已发布的 Metal accelerator。类构造或电源行刷新不是发布。
- 失败：保留日志，关闭 DT 开关，回到默认关闭候选。不在失败启动上重复会改变 GPU
  所有权的步骤。PAS13/`PIPAGPU` 仍禁止。

本步通过只证明 M3 链能在 overlay 已挂载的启动上跑完，不证明 Metal。

### A6 `hios-gpu-metal=2`：受控发布 accelerator 与插件发现

前置：A5 通过；用户已授权发布。

结果：`publishMetal()` 设置 `MetalPluginName=NativeAdrenoMetal`、
`MetalPluginClassName=NativeAdrenoMetalDevice`、`NativeSandboxGrantProcess=backboardd`，
并 attach/register `AGXAccelerator`。插件经 overlay 出现在
`/System/Library/Extensions/NativeAdrenoMetal.bundle`。

验收（必须同时记录，缺一不可）：

- 实机：accelerator 已 register；`MetalPluginName` / `MetalPluginClassName` 可读。
- 实机：插件路径、manifest、cdhash 与 boot 日志一致；`TRUST?` 含插件 CDHash。
- 实机：Metal 设备枚举到 `NativeAdrenoMetalDevice`。服务注册或进程存活不够。
- 实机：显示/触摸不回退；无 panic、无 SB ABORT。
- 若插件因 ABI/信任/沙盒失败，原样记录返回值，不放宽 MACF/ACL/Sandbox/AMFI。

### A7 驱动传输与真实 IOSurface 导入

前置：A6 上插件已加载。

按 [`M4-PLUGIN-DELIVERY-PLAN.md`](M4-PLUGIN-DELIVERY-PLAN.md) §5 逐项实测：

1. open type `0x4147`；tunnel/mailbox。
2. `QUERY` / `GET_DEVICE_INFO` 返回 ABI v2 与 A650 `0x06050002`。
3. `CREATE_QUEUE`、`GET_STATUS`。
4. `BO_IMPORT` 导入**真实原版 IOSurface**；`BO_MAP`。
5. `SUBMIT`：方法 5 回退；方法 19–21 不存在时的实际路径。
6. `WAIT_FENCE`。

验收：每项保存原始返回与缓冲摘要。主机对照或旧 0609 离屏像素不能代替本步。
`BO_IMPORT` 失败则停在本步，不进入合成宣称。

### A8 至少一帧 A650 写入原版 IOSurface / 显示链

前置：A7 的导入与提交/等待通过。

结果：至少一帧经 A650 写入原版 IOSurface 或显示链，并有独立像素证据。

验收：

- 实机：GOP source 2 抓帧或帧扫描出现与该提交对应的非黑/可复核像素；保存 crc/bbox。
- 实机：说明 CoreAnimation 是走了新设备，还是仍走软件路径及原因。
- 实机：无 panic、无 watchdog 失联、无 SB ABORT；显示/触摸不回退。
- 人工：用户确认桌面仍可见、可触摸。抓帧非黑不能代替人工确认。

未同时满足像素证据与人工确认，不得写“A650 桌面加速可用”。

### A9 安全、卷与回退复核

结果：M4 改动后三卷 userdata、Preboot、加密 Data 仍可挂载；Root/nonce、bank、
MACF/ACL/Sandbox、watchdog 语义未改；trust 原模块不变；回退可恢复。

验收：原安全回归窗口、卷挂载、回退到默认关闭或已记录干净镜像后的启动记录。
最终是否保留 M4 改动由用户确认。

### A10 后续（不纳入第一可用 Metal）

- 原版 `IOGPU` 704B provider 若 A1 决定需要，另立资格。
- GPU IRQ 投递：0609 线仍为 `NOT_RUN`；当前分支若继续依赖轮询，须单独记录。
- 亮度滑块、logical 画布、source 3、120 Hz、蓝牙：各自独立，不并入 A8。
- 相机、Wi-Fi、基带、音频等外设计划 PR 不改变本计划的 GPU 资格。

## 6. 第一可用 A650 Metal 定义

同时满足才可称为当前分支上的第一可用 A650 Metal：

1. 用户当次授权的 M4 路线已执行，且 A9 安全/卷/回退复核通过。
2. 默认关闭路径仍可恢复；失败记录完整。
3. 插件被 Metal 发现，accelerator 已发布，驱动传输与真实 IOSurface `BO_IMPORT` 实测通过。
4. 至少一帧 A650 写入显示链，并有 GOP/帧扫描像素证据。
5. 用户确认显示与触摸仍可用。
6. 记录中明确区分源码/主机、原生构建、实机三层；未测项保持 `NOT_RUN`。

在此之前，任何“AGX 对象已构造”“UI state=2”“overlay 已打包”“host test 通过”
都只记为对应里程碑的局部证据。

## 7. 风险

- **把中间状态写成完成。** 类构造、check-in、短窗口无 panic、host test，都不是 Metal。
- **未授权写 Preboot/trust/发布。** 会改变可恢复现场；必须等当次确认。
- **显示/触摸回退。** 去掉 AppleARMBacklight 身份或 hold-zero 可能让已确认的可见路径失效。
- **长期 panic 原因未知。** 4.4 小时 panic 未保留原因；M4 启动前应保持可回退，长跑单独记账。
- **ABI 未实测。** 方法 19–21 回退、真实 IOSurface 导入、704B IOGPU 生命周期都可能在发布后才暴露。
- **旧线证据误用。** 0609 First Render、16K P3.2、0544 手势都不能替代当前分支 GPU 资格。
- **文档时效。** 部分交接文首仍写 `origdisp30dvals`；执行前以 STATUS/README 顶部与实机为准。

## 8. 范围外

- 本计划本轮不实施代码，不刷机，不 staging，不改 trust，不发布 accelerator。
- 不修改 UniXNU-kebab。
- 不把亮度滑块、120 Hz、蓝牙、相机纳入 A650 第一可用定义。
- 不交付 IPSW、专有二进制、可刷镜像、密钥或私人 Data。
- 不把历史 0609/16K 记录改写成当前 Metal 资格。
- 不在未授权时把 `hios-gpu-metal` 设为 1 或 2。

## 9. 建议的下一步（仍待授权）

1. 保持设备默认关闭现场，完成 A0 记录。
2. 做 A1 主机/源码补齐，不写设备。
3. 向用户请求 §4 五项当次授权。
4. 仅在授权后按 A4 → A5 → A6 → A7 → A8 → A9 推进；每步独立收据。
