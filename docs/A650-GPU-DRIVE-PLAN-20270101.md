# 把 A650 GPU 真正驱动起来（2027-01-01）

日期：2027-01-01（Asia/Shanghai）。对象：kebab / SM8250 / 16 KiB XNU 8796.141.3 /
iOS 16.7.16 20H392，分支 `orig-display-migration`，基线
`91130da8d553d0eee76f2f7e017df3525fd5482b`。

本文是**计划**，不是完成报告，也不是实机操作授权。本轮只写文档：不改驱动，不刷机，
不 staging Preboot，不改 owner trust，不发布 accelerator，不修改 UniXNU-kebab，
不连接设备。后续实机步骤须用户当次明确授权，并且只使用已确认设备和 `boot_b`。

`METAL ok`、swap 成功、提交计数、进程存活、`UI? state=2`、服务注册、日志变少，
都不算 A650 GPU 驱动可用。也不把这些写成 Metal、显示或 GOP 资格。

对照：

- 当前实机基线：[STATUS.md](STATUS.md) 顶部 2027-01-01 00:50 段
- 推进计划：[ADVANCEMENT-PLAN-20270101.md](ADVANCEMENT-PLAN-20270101.md)
  （基于 `ff7bdb4`；其中“当前第一阻塞是显示拒绝 `&w4a`”已被 `91130da` 的 P4
  记录覆盖。P6–P9 的验收项仍然有效）
- P1 格式审计：[XR10-DISPLAY-AUDIT-20270101.md](XR10-DISPLAY-AUDIT-20270101.md)
- SFNC 草稿：[SFNC-DISPLAY-FENCE.md](SFNC-DISPLAY-FENCE.md)
- 打开中的计划 PR，本计划不改它们：
  [PR #12](https://github.com/yecw/kebab-ios16-gpu/pull/12)、
  [PR #14](https://github.com/yecw/kebab-ios16-gpu/pull/14)、
  [PR #15](https://github.com/yecw/kebab-ios16-gpu/pull/15)

## 0. 结论先写

A650 已经做到：GPU 启动记录、加速器注册记录、候选镜像上的提交计数，以及 GOP
接受 `&BGA` 帧。要把 GPU 真正驱动起来，还缺四件事：

1. P6 传输逐项收据：Metal 枚举、open、QUERY、真实 IOSurface 导入、方法 5 提交、
   `WAIT_FENCE`。
2. 按表面完成的查询契约，以及 CPU 拷贝读取表面之前的等待。
3. 至少一帧由 A650 写入显示链的独立像素证据。
4. 用户对画面、颜色、触摸的人工确认。

顺序固定为：

1. 不连设备，固定缺口和查询契约。
2. 主机测试。
3. 实现查询与 CPU 拷贝前等待。
4. 原生构建。
5. 用户当次授权后的实机。

前一步没有留下对应证据层的记录，不进入后一步。现在不能先改 DPU。不能整段搬
A740。不能关闭 XR10 alias。不能把 0643 写进主线，除非用户点名授权。

本轮证据层：源码对照成立。主机测试、原生构建、实机复测均为 **NOT_RUN**。

## 1. 什么叫“真正驱动起来”

同时满足下面各项，才可以开始讨论当前分支上的 A650 GPU 可用。缺一项就停。

| 编号 | 条件 | 不能代替它的记录 |
| --- | --- | --- |
| D1 | 插件被 Metal 发现，客户端按记录的权限路径打开 | `METAL ok`、`PUBLISH ok` |
| D2 | `QUERY` / `GET_DEVICE_INFO` 返回 ABI v2 与 A650 `0x06050002` | 源码里有方法表 |
| D3 | 真实原版 IOSurface `BO_IMPORT` 与 `BO_MAP` 成功 | 提交计数增加 |
| D4 | 方法 5 `SUBMIT` 返回 fence，`WAIT_FENCE` 等到该 fence | `SUBT n157`、`LIVE sub 157/157` |
| D5 | 显示或 CPU 读者在读取表面前等到该表面完成 | swap `rc=0` |
| D6 | 至少一帧 A650 写入原版 IOSurface / 显示链，并有抓帧或帧扫描像素证据 | GOP 非黑、CPU 拷贝成功 |
| D7 | 用户确认画面、颜色、触摸 | `UI? state=2`、backboardd / SpringBoard 存活 |
| D8 | 安全、卷、Preboot、回退复核通过 | 单次启动没有 panic |

`docs/ADVANCEMENT-PLAN-20270101.md` §7 的第一可用定义与上表一致。本计划把它
落实成当前 `91130da` 之后的操作顺序。

## 2. 当前做到哪一层

基线 `91130da`。下列分层来自仓库记录和源码，不是本轮新测。

### 2.1 源码

- `drivers/Adreno650` 提供方法 1–18：`Query`、`BoAlloc`、`BoMap`、`BoImport`、
  `Submit`、`WaitFence`、`SetMetadata` 等。没有方法 19 / 21。
- 方法 5 只提交 IB。`Job` 记录 fence 和 ring，不记录表面写目标。
- `setMetadata`（`NativeAdrenoUserClient.cpp` 约 758–768 行）只保存 metadata。
  r520 会发 12 字节 `SFNC` + LE u64 fence。内核没有解析它。
- `fenceProgress` 已能给出全局 submitted / retired 和 `ring_done`。这是全局完成
  序号，不是按表面的 `surf_target`。
- `recover()` 增加 `stats_.restarts`。没有按查询契约导出的 `recovery_epoch`。
- `package/KebabGopDisplay.cpp`：CPU presentation；`native_legacy_gpu_offer`
  返回 false；`native_adreno_surface_fence` 返回 false；`native_ufs_dpu_map`
  返回 0；`native_ufs_dpu_state = 0`。
- GOP 在 `/chosen/hios-gpu-metal>=2` 且 `native_gpu_metal_available()` 为真时调用
  `native_gpu_probe()`。默认构建 `UNIXNU_PIPA_GPU_ACCELERATOR` 缺省为 0。
- 主线 series 含 0645，不含 0643。0643 只在 P4 候选构建期间临时加入。
- 钉死的 GopFramebuffer `90cbace`：`startDirect()` 要 `dpu-scanout>=2` 且
  `native_ufs_dpu_state` 高位为 1。CPU 拷贝路径在 `native_legacy_copy_pixels`
  之前不调用 `gpuWrote`。

### 2.2 主机测试

- 本轮未重跑 A650 主机测试。
- `docs/GPU-M4-20H392.md` 记录：`vm_alias`、`timer`、`preempt` 当时通过；
  `memory`、`smmu_memory`、`vm`、`ring`、`submit`、`userclient` 当时未编译通过。
  该记录属于当时版本，执行步骤 2 时必须重跑，不能沿用旧通过/失败结论。
- SFNC 解析、PA 映射、按表面完成、恢复代次、CPU 拷贝前等待：尚无主机测试。

### 2.3 原生构建

- P4 候选留下 kernel raw `674c1e39…`、adapted `49d9c16a…`、boot `457c880d…`
  （见 [A650-OFFLINE-20H392.md](A650-OFFLINE-20H392.md) 实机结果节）。
- 本轮未重新完整构建。构建哈希只证明当时那次产物，不证明驱动可用。

### 2.4 实机

STATUS 顶部候选 `t12-a650-m4-bgastride-normal2`（boot `457c880d…`）：

- 0645 text-fixup 已应用；DCS error=0；BACKLIGHT 发布；overlay gen2；TRUST 3。
- GOPDISP swap #1–#3 `rc=0`，无 reject。
- backboardd / SpringBoard 存活；`UI? state=2`。
- `GPUDUMP`：`METAL ok`、`LIVE sub 157/157`、`SUBT n157`、`ZAP nozap`。
- 0643 仅该候选临时加入。FitnessWidget 仍被 MACF 拒绝；backboardd 打开成功。
- 人工画面 / 颜色 / 触摸确认 **PENDING**。
- Preboot 现有 gen2/3/4/5。回退候选 normal0 `a3082758…`、defaultoff `58a6ab19…`。

这些是该次启动的日志与 swap / 提交计数。它们证明 GPU 链被触发过、显示端接受了
`&BGA` 帧。它们不证明 D1–D8。

`ZAP nozap` 原样保留。不得改写成 PAS13 已认证，也不得改写成 ZAP 已加载。

## 3. 还缺什么

按阻塞关系排列。

1. **缺口清单尚未按 `91130da` 冻结。** 推进计划仍写第一阻塞是 `&w4a` 拒绝。
   P4 之后 CA 走 `&BGA`，swap 已被接受。剩余阻塞是传输收据、表面等待、像素和
   人工确认。
2. **P6 没有逐项原始返回。** `SUBT n157` 不能代替 open、QUERY、`BO_IMPORT`、
   方法 5 fence、`WAIT_FENCE`。
3. **查询契约未实现。** 没有按 first / mid / last PA 返回 `surf_target`、
   `ring_done`、`recovery_epoch` 的函数。GOP stub 返回 false。
4. **CPU 拷贝前没有等待。** 当前 live 路径在 GPU 可能仍在写表面时就 map 并拷贝。
5. **没有 A650 写入显示链的独立像素证据。** swap 接受只说明拷贝路径收下了帧。
6. **人工确认 PENDING。** `&BGA` 行步长按 64 字节对齐估成 4352。画面若偏移、
   条纹或颜色异常，要按实际 plane stride 再查，不能先改 DPU。
7. **0643 未进主线。** 主线继续保留原 MACF / ACL / Sandbox。候选上的打开成功
   不能外推到主线。
8. **`&w4a` 仍应拒绝。** 保持 XR10 alias。没有解码参考之前，不消费 `0x26773461`。

## 4. 查询契约（步骤 1 要冻结的内容）

当前 GOP 读者需要的是查询形状，不是 A740 整份驱动。

查询输入：即将被 CPU 读取的表面的 first / mid / last 物理地址。页大小按 GPU
4 KiB 叶计算。

查询输出与 GopFramebuffer 已有结构对齐：

- `global_submitted` / `global_retired`
- `ring_done[2]`
- `surf_target[2]`
- `recovery_epoch`
- `detail_state`
- `flags`：bit0 保守回退；bit1 / bit2 命中 ring；bit3 抢占开启

完成条件：

- 精确路径：`surf_target[i]==0` 或 `ring_done[i] >= surf_target[i]`
- `flags` bit0 或 `recovery_epoch` 变化：回退到全局 retired 越过首次捕获的
  submitted
- `known` 为假：继续等，不得开始 CPU 拷贝

写目标来源，第一期用现有 ABI：

- **来源 B：** 把 SFNC 的导入 handle 映射到与表面展开相同的 first / mid / last
  PA，并把 SFNC fence 记成该 PA 的写 fence。
- **来源 A：** 提交路径记录写目标。当前方法 5 没有写清单，不能把 IB handle
  列表当成写目标。来源 A 要等 kebab 自己的写清单，不占用 A740 方法 19 / 21，
  除非先证明当前插件会发这些方法。

`recovery_epoch` 在 `recover()` 成功和首次 `markPreemptDead()` 时加一。
`stats_.restarts`、诊断计数、`surface_gen` 都不是这份代次。

CPU 拷贝前等待必须发生在 `memory->map` / `flush_dcache64` /
`native_legacy_copy_pixels` 之前。只实现 DPU `gpuWrote` 接不到当前 live 路径。

## 5. 有序步骤

每一步都分开写源码、主机测试、原生构建、实机。未做的层写 `NOT_RUN`。

### 步骤 1：不连设备，固定缺口和查询契约

这是本计划的第一步。不改驱动，不连设备，不刷机。

源码要固定的事实：

1. 以 STATUS 00:50 为当前实机记录。P4 已让 `&BGA` swap 被接受。人工确认仍
   PENDING。
2. 列出第 2 节的源码缺口：方法 5 只有 IB、SFNC 只被存储、无按表面查询、无
   `recovery_epoch`、CPU 拷贝前不等待、`startDirect` 进不去、主线无 0643。
3. 冻结第 4 节查询契约：字段、flags、`known` 失败语义、PA 三元组规则。
4. 选定第一期写目标来源 B。书面记录来源 A 需要新的写清单。
5. 列出 `KebabGopDisplay.cpp` stub 与 Adreno650 若导出同名符号的冲突处理。
6. 列出 CPU 拷贝前等待的插入点，确认它位于 map / copy 之前。
7. 确认本阶段不改 `dpu-scanout`，不改 `native_ufs_dpu_*`，不改 DPU。
8. 列出 P6 七项收据的采集方法，标明现有日志缺哪几项。
9. 列出步骤 2 要写的主机测试名单。

主机测试：本步只列名单，不把“列出名单”写成测试通过。

原生构建：本步不要求新构建。

实机：本步不连设备。已有 STATUS 记录保持原证据边界。

步骤 1 完成只是设计冻结。它不是实现，也不是资格。

### 步骤 2：主机测试

前置：步骤 1 的契约已冻结。仍然不连设备。

源码：测试跑将要实现的解析、匹配、完成判断代码；未实现前先写失败用例。

主机测试至少覆盖：

| 编号 | 用例 | 期望 |
| --- | --- | --- |
| H1 | 非 SFNC metadata | 不写表面记录 |
| H2 | SFNC bytes < 12 或 fence 为 0 | 不写精确记录 |
| H3 | handle 不是导入 BO，或没有 span | 不得报完成 |
| H4 | first / mid / last 与 4 KiB 叶规则一致 | 三元组逐字段相等 |
| H5 | 16 KiB CPU 页、多 span 表面 | mid / last 按 4 KiB 计算 |
| H6 | 查询 PA 命中 pending 记录 | `surf_target[ring]` 等于该 fence |
| H7 | 查询 PA 未命中 | 精确目标为 0；写目标不完整则 bit0 |
| H8 | `ring_done >= surf_target` | 精确路径完成 |
| H9 | `ring_done` 落后 | 未完成，拷贝不得开始 |
| H10 | `recover()` 成功 | `recovery_epoch` 加一 |
| H11 | `recover()` 失败 | epoch 不变；poisoned 后 `known=false` |
| H12 | 首次 `markPreemptDead()` | epoch 加一；再次调用不加 |
| H13 | 消费端看到 epoch 变化 | 改走全局 retired |
| H14 | 查询锁忙 | `known=false`，拷贝不得开始 |
| H15 | stub 仍返回 false | 不得把 false 当成完成 |
| H16 | GPU 未完成 | 不调用 copy |
| H17 | BO 释放或重映射 | 旧 PA 不得再命中 |
| H18 | SFNC fence 大于已发出值 | 拒绝或保守回退 |
| H19 | 方法 5 只有 IB handle | 不得把这些 handle 记成写目标 |
| H20 | 方法 5 提交后 `WAIT_FENCE` 模型 | 未完成返回未完成；完成后返回成功 |
| H21 | `BO_IMPORT` 拒绝非导入或坏几何 | 返回真实错误，不改写成成功 |

同时重跑现有 `drivers/Adreno650/tests/`。`GPU-M4-20H392.md` 里当时未编译通过的
用例必须重新记录：通过、失败、或仍未编译。编译失败不得写成拒绝成功。

原生构建：本步不要求完整内核构建。

实机：`NOT_RUN`。

主机测试通过只证明替身和生产函数在主机上的行为。

### 步骤 3：实现查询与 CPU 拷贝前等待

前置：步骤 2 的主机测试已经能跑，失败用例的期望已固定。本步开始改驱动，仍然
不连设备。

源码改动范围（实现 PR 再做，本计划 PR 不改）：

1. `setMetadata` 识别 SFNC，把导入 handle 映射到 PA 三元组。
2. 实现按 PA 查询，填第 4 节输出。
3. 增加并导出 `recovery_epoch`。
4. 去掉或转发 `KebabGopDisplay.cpp` 的 stub，避免重复符号。
5. 在 CPU 拷贝读取表面之前调用查询并等待。未完成则留下一帧，不在显示工作循环
   里无限阻塞。
6. stub 仍在或查询失败时，保持可区分的“未等待”记录。不得把 stub 改成返回 true。
7. `native_legacy_gpu_offer` 继续返回 false。
8. 不改 DPU，不把 `native_ufs_dpu_state` 高位置 1。
9. 不把 0643 纳入主线。
10. 不关闭 XR10 alias。不消费 `&w4a`。

主机测试：步骤 2 的用例必须在实现后通过。

原生构建：本步可以先做增量编译检查，完整资格放到步骤 4。

实机：`NOT_RUN`。实现完成不是驱动可用。

### 步骤 4：原生构建

前置：步骤 3 的主机测试通过。

源码：构建输入与 `board.toml`、series、子模块 pin 一致。0643 仍不进主线，除非
用户已点名授权。

主机测试：构建前后的主机测试结果都要记录。

原生构建必须留下：

- 完整内核构建命令与结果
- series 项数与 0645 仍在、0643 仍排除（或已获授权的例外）
- raw / adapted 哈希
- 预链接 `--page-size 16384`
- watchdog 映射是否已做
- 默认关闭构建与 metal2 候选构建分开记录
- GopFramebuffer `&BGA` stride host workaround 是否仍需要

构建成功、`Build Done`、对象文件存在，都不是实机资格。

实机：`NOT_RUN`。未授权不得刷入。

### 步骤 5：用户当次授权后的实机

前置：步骤 4 留下完整构建记录。用户对下面各项给出当次明确答复。未答复则停。

必须单独点名的授权：

1. 是否允许连接已确认设备，并且只写 `boot_b`。
2. 是否允许再刷 normal-metal2 或新的 grant 候选。
3. 是否允许再写 `/private/preboot/.hios-gpu-<generation>`。
4. 是否允许改 owner trust（新插件 cdhash）。
5. 是否允许再发布 accelerator，再触发 mode 12。PAS13 / `PIPAGPU` 须单独点名。
6. 是否允许把 0643 纳入主线。未授权则主线继续排除，候选上的打开成功不外推。
7. 失败后是否允许回到 normal0 `a3082758…` 或 defaultoff `58a6ab19…`。
8. 是否允许清理 Preboot 上的旧 generation。

实机顺序：

1. **只读确认当前候选。** 若设备仍跑 `457c880d…`，先记录画面、颜色、触摸是否
   已由用户确认。PENDING 保持 PENDING。这一步不自动授权重刷。
2. **P6 传输收据。** 逐项保存原始返回：Metal 枚举到 `NativeAdrenoMetalDevice`；
   open `0x4147`；`QUERY` / `GET_DEVICE_INFO`；`CREATE_QUEUE` / `GET_STATUS`；
   真实原版 IOSurface `BO_IMPORT` 与 `BO_MAP`；方法 5 `SUBMIT`；`WAIT_FENCE`。
   `BO_IMPORT` 失败则停。
3. **P7 等待观察。** 确认 CPU 拷贝前查询 `known`，并等到 `ring_done >= surf_target`
   或记录的全局回退。stub 仍返回 false 时，不得把 swap 成功写成已同步。
4. **P8 像素与人工确认。** GOP source 2 抓帧或帧扫描留下与该提交对应的像素证据，
   保存 crc / bbox。说明 CoreAnimation 走了新设备，还是仍走软件路径。用户确认
   画面、颜色、触摸。抓帧非黑不能代替人工确认。`origdisp27hold` 的历史确认不能
   代替本步。
5. **P9 安全复核。** 三卷 userdata、Preboot、加密 Data 仍可挂载。Root / nonce、
   class bank / systembag、MACF / ACL / Sandbox、watchdog 语义未改。回退可恢复。

源码：实机日志与当前源码版本、boot 哈希绑定。

主机测试：实机失败后回到主机复现，不在设备上改测试期望。

原生构建：实机所用镜像必须能对上步骤 4 的哈希。

实机：每项单独记录窗口、失败和未验证部分。`METAL ok`、swap 成功、提交计数、
进程存活继续只记为局部日志。

## 6. 证据层总表

| 主张 | 源码 | 主机测试 | 原生构建 | 实机 |
| --- | --- | --- | --- | --- |
| 方法 1–18、`BoImport`、方法 5、`WaitFence` 在源码中 | 成立（`91130da`） | 本轮 NOT_RUN | 本轮 NOT_RUN | 不代替 P6 收据 |
| `setMetadata` 只存储 SFNC；GOP stub 返回 false | 成立 | NOT_RUN | NOT_RUN | NOT_RUN |
| CPU 拷贝前不等待；`startDirect` 进不去 | 成立 | NOT_RUN | NOT_RUN | NOT_RUN |
| 主线无 0643；P4 候选曾临时加入 | 成立 | 不适用 | 候选构建记录 | 候选日志 |
| P4 swap #1–#3 `rc=0`、`SUBT n157`、`METAL ok` | 不适用 | 不适用 | 候选哈希已记录 | 已记录，不是驱动可用 |
| 人工画面 / 颜色 / 触摸 | 不适用 | 不适用 | 不适用 | PENDING |
| 查询契约与拷贝前等待已实现 | 计划 | NOT_RUN | NOT_RUN | NOT_RUN |
| P6 七项传输收据齐全 | 源码有方法 | NOT_RUN | NOT_RUN | NOT_RUN |
| A650 写入显示链且人工确认 | 计划 | NOT_RUN | NOT_RUN | NOT_RUN |
| Metal 可用 | 不声称 | NOT_RUN | NOT_RUN | 不声称 |
| 显示 / GOP 可用 | 不声称 | NOT_RUN | NOT_RUN | 不声称 |

## 7. 授权边界

本计划 PR 本身不执行下列动作。用户当次明确确认之前，只允许：

- 不写设备的源码核对、查询契约冻结、主机测试、文档更新；
- 默认关闭或已记录候选的原生构建与离线布局核对。

下列动作必须先获得用户当次明确确认：

- 连接设备、刷 `boot_b`、重刷候选；
- 再写 Preboot、改 owner trust、再发布 accelerator；
- 再触发 mode 12、PAS13、`PIPAGPU`；
- 把 0643 纳入主线；
- 实机采集 P6 收据、观察等待、抓帧；
- 人工确认画面、颜色、触摸；
- 清理 Preboot generation 或改变回退现场。

2026-12-31 的“有必要的时候可以直接刷机”和此后已做的 P4 启动，不自动授权本计划
的下一步实机实验。

保持：硬件 Root / nonce、既有 class bank / systembag、加密 Data、原版
MACF / ACL / Sandbox、原版 watchdog。不把真实失败改写成成功。

## 8. 明确不做

- 本轮不实现驱动，不改 `drivers/Adreno650`、`package/KebabGopDisplay.cpp`、
  GopFramebuffer 子模块、`board.toml`、`porting.toml`
- 不连设备，不刷机，不 staging，不改 trust，不发布 accelerator
- 不先改 DPU
- 不整段搬 A740
- 不关闭 XR10 alias，不把 `&w4a` 当成可显示格式
- 不修改 PR #12、#14、#15
- 不把 `METAL ok`、swap 成功、提交计数、进程存活写成驱动可用
- 不声称 Metal、显示或 GOP 已资格

## 9. 第一步（执行摘要）

**第一步：不连设备，固定缺口和查询契约。**

以 STATUS 00:50 和 `91130da` 源码为准，列出 P6 仍缺的逐项收据，冻结按 PA 查询
的返回字段、SFNC 到物理地址的映射、完成序号、恢复代次，以及 CPU 拷贝前等待的
插入点。列出步骤 2 的主机测试名单。不改驱动。不连设备。不声称资格。
