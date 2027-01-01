# 按 A740 查询契约做 kebab 自己的消费端（2027-01-01）

日期：2027-01-01（Asia/Shanghai）。对象：kebab / SM8250 / 16 KiB XNU 8796.141.3 /
iOS 16.7.16 20H392，分支 `orig-display-migration`，基线
`91130da8d553d0eee76f2f7e017df3525fd5482b`。

本文是**计划**，不是完成报告，也不是实机操作授权。本轮只写文档：不改驱动，不刷机，
不 staging Preboot，不改 owner trust，不发布 accelerator，不修改 UniXNU-kebab，
不连接设备。后续实机步骤须用户当次明确授权，并且只使用已确认设备和 `boot_b`。

不把 GOPDISP swap 接受、`UI? state=2`、进程存活、`METAL ok`、服务注册或日志变少
写成 Metal、显示或 GOP 资格。

对照：

- 当前实机基线：[STATUS.md](STATUS.md) 顶部 2027-01-01 00:50 段
- 较早的 SFNC 接入草稿：[SFNC-DISPLAY-FENCE.md](SFNC-DISPLAY-FENCE.md)
- 推进计划：[ADVANCEMENT-PLAN-20270101.md](ADVANCEMENT-PLAN-20270101.md)
- 打开中的对照 PR：[PR #14](https://github.com/yecw/kebab-ios16-gpu/pull/14)
  （SFNC / GOP 跨版本对照与 `&BGA`、`&w4a` 计划；本计划不改该 PR）
- 打开中的旧计划：[PR #12](https://github.com/yecw/kebab-ios16-gpu/pull/12)
  （保持打开；不要按它的 A0–A10 顺序执行）

## 0. 结论先写

按当前源码，kebab **可以**按 A740 的**查询契约**做自己的消费端。kebab **不能**
整段搬 A740。

A740 的契约是：显示或 CPU 读者按表面的 first / mid / last 物理地址查询，内核返回
`NativeAdrenoSurfaceFenceInfo`（全局 submitted / retired、`ring_done[2]`、
`surf_target[2]`、`recovery_epoch`、`flags`）。A740 自己在提交路径记录写目标，
**不读 SFNC**。kebab 当前方法 5 只提交 IB，没有 A740 的 SubmitManifest，也没有
scoped import 写模式。因此 kebab 的写目标来源必须自己做：提交路径补一份写清单，
或者把已有的 SFNC 映射到同一套物理地址。查询形状跟 A740 / GopFramebuffer 对齐。

只实现这份查询，仍然接不到当前 GOP live 路径。当前路径是 CPU 拷贝，拷贝前不调用
`gpuWrote`，也不调用 `native_adreno_surface_fence`。消费端必须在 CPU 拷贝读取表面
之前等待。现在不能先改 DPU：`startDirect()` 进不去，板级 DPU 钩子是空实现，而且
直出路径会在 GPU 仍在写表面时让显示管道直接取像素。

本轮证据层：源码对照成立。主机测试、原生构建、实机均为 **NOT_RUN**。

## 1. A740 查询契约（要对齐的形状）

参考钉死版本：`UniXNU/Adreno740` @ `9bf9160`。这是 A740 / SM8550 源码，不是 kebab
实机证明。

### 1.1 查询入口与返回结构

`NativeAdrenoSubmit.h` 的 `NativeAdrenoSurfaceFenceInfo`：

| 字段 | 含义 |
| --- | --- |
| `global_submitted` | 已发出的最新 fence |
| `global_retired` | 已完成前缀 |
| `ring_done[2]` | 两条 ring 上 CP 已写完的 fence |
| `surf_target[2]` | 仍可能写该表面的、各 ring 上最高 pending fence；0 表示该 ring 无目标 |
| `recovery_epoch` | `recover()` 与 `markPreemptDead()` 时加一；变化后消费端回退全局等待 |
| `detail_state` | 0 未发布，1 抢锁失败，2 成功，3 未知 |
| `flags` | bit0 保守回退；bit1 命中 ring0；bit2 命中 ring1；bit3 抢占开启 |

导出函数：

- `native_adreno_surface_fence(first_pa, mid_pa, last_pa, info)`：GopFramebuffer
  直出路径的单表面查询。`NativeAdrenoPublish.cpp` 约 2193 行。
- `native_adreno_surface_fences(...)`：DPU 多层查询，配合
  `NativeAdrenoScanoutSync.h` 的 `RecoveryDrain`。约 1053 行。
- `native_adreno_recovery_epoch()`：约 1029 行。

GopFramebuffer 消费这份结构，不读 SFNC。`gpuWrote()` 在首次 `known` 时捕获
`surf_target` 与 `recovery_epoch`；之后：

- `flags & 1`：走 `global_retired >=` 首次捕获的 `global_submitted`
- `recovery_epoch` 变化：同样回退全局
- 否则：`ring_done[i] >= surf_target[i]`（目标为 0 视为该 ring 已完成）

`known` 为假不算完成。查询失败不得当成 GPU 已经写完。

### 1.2 A740 怎样得到写目标

提交成功后，`NativeAdrenoSubmit.cpp` 约 1282–1302 行给该 job 填 `writes[]`：

1. scoped import 模式 2 / 3：对相应 handle 调用 `describeSurfaceTarget`，要求
   该映射是完整导入表面。
2. 否则：`collectWriteTargets` 只收集 manifest 里 **GPU WRITE**（`access & 2`）
   的条目。

`extractWriteTarget`（`NativeAdrenoVm.cpp` 约 1686 行）从 `spans()` 算出：

- `first_pa` = 第一段 span 的物理地址
- `last_pa` = 最后一段末页（按 4 KiB）
- `mid_pa` = `(byte_len / 2)` 对齐到 4 KiB 后落入的物理页
- `byte_len` = BO 字节数

`writes_complete` 为假，或查询的 `first_pa` 为 0 时，`surfaceFenceProgress`
（约 807–837 行）把该 pending job 当成可能写任何表面，并置 `flags` bit0。
写目标完整时，用 first / mid / last 任一命中来关联。

`recordSurfaceWrites` 更新的是表面世代 `surface_gen`。`GET_SURFACE_GEN` /
`surface_gen` **不是** `recovery_epoch`。对齐查询契约时不要把两者混用。

### 1.3 A740 明确不做的事

- `setMetadata` 处理 `UBW*`，文件中没有 `SFNC`。
- 不把方法 5 的 IB handle 列表当成写目标。注释写明：IB handle 标识命令存储，
  不推断资源依赖。
- 不把 A740 的 GMU、4 KiB CPU 查询、SM8550 一致性捷径带到 SM8250。

## 2. kebab 当前缺口（源码层）

基线 `91130da`。下列事实来自本仓源码，不是主机测试或实机。

### 2.1 提交路径没有写目标

- ABI 方法停在 18（`NativeAdrenoABI.h`）。没有方法 19 / 21，没有
  `SubmitManifest`。
- 方法 5 的 `NativeAdrenoAbiSubmitBuffer` 是 `{handle, iova, bytes}`，注释写明
  这是一帧的 IB。`NativeAdrenoSubmit::submit` 用这些 handle 做 IB 校验和
  `holdJob`，**不**把它们记成表面写目标。
- `Job` 有 `fence`、`ring`、`handles[]`，没有 `writes[]` / `writes_complete`。
- `BoMap` 保存映射权限。`ArmSmmu4KWrite` 只说明该 BO 可被 GPU 写，不说明这一次
  提交写了它。
- `NativeAdrenoVm::acquireImported()` 在完成后对**所有** GPU 可写导入映射做
  cache 维护。这是完成侧维护，不是按表面关联。

因此：不能把当前方法 5 的 IB 列表直接抄成 A740 的 `collectWriteTargets`。

### 2.2 SFNC 只被存储

r517 / r520 在提交后对导入 BO 发方法 9：12 字节 `"SFNC"` + LE u64 fence。
`note_surface_fence` 只对 `is_imported` 生效；fence 为 0 则跳过。

kebab `NativeAdrenoUserClient::setMetadata()`（约 758–768 行）只把 `text` 写入
`Entry::metadata`。没有解析 SFNC，没有把 handle 换成 PA，没有和 job fence 关联。

SFNC 是 producer 声明。它本身不是 A740 查询契约。要对齐契约，必须把 SFNC 的
handle 映射到与 `extractWriteTarget` 相同的 first / mid / last PA，并证明该
fence 就是写完这些页的那次提交。当前没有这份主机或实机证据。

### 2.3 完成序号有，按表面查询没有

- `NativeAdrenoSubmit::fenceProgress`（约 314–327 行）已返回 issued、完成前缀、
  `ring_done[2]`。
- `native_adreno_fences_detail` 已在驱动锁下封装它。这是全局完成序号，不是
  按 PA 的 `surf_target`。
- `package/KebabGopDisplay.cpp:384` 的 `native_adreno_surface_fence` 是返回
  `false` 的强符号 stub。Adreno650 若导出同名符号，必须先去掉或转发该 stub，
  避免重复定义。

### 2.4 恢复代次没有按契约导出

- `recover()` 成功后 `++stats_.restarts`（约 1039 行），没有 `recovery_epoch_`。
- `markPreemptDead()`（约 1043 行）只置 `preempt_dead_`，不加代次。
- `native_adreno_recovery[8]` 是诊断计数，不是查询契约里的 `recovery_epoch`。
- 没有 `native_adreno_recovery_epoch()` 导出。

A740 在 `recover()` 约 2046 行、`markPreemptDead()` 约 2055 行给
`recovery_epoch_` 加一。显示端靠这个值在 GPU 重启后放弃旧的 `surf_target`。

### 2.5 当前 GOP live 路径不等待

`KebabGopDisplay.cpp` 写明 CPU presentation，no GPU handoff / DPU scanout：

- `native_legacy_gpu_offer` 返回 false
- `native_ufs_dpu_map` 返回 0
- `native_ufs_dpu_state = 0`
- `native_adreno_surface_fence` 返回 false

钉死的 GopFramebuffer `90cbace`：

- `startDirect()` 要求 `dpu-scanout >= 2`，并且 `native_ufs_dpu_state` 高位为 1。
  默认 `dpu-scanout` 为 0。kebab 板级两个条件都不满足，`directOn` 为假。
- `gpuWrote()` 只在 `directOn` 的直出分支被调用（约 1625–1627 行）。
- CPU 拷贝路径在 `native_legacy_copy_pixels` 之前 `map` 表面并
  `flush_dcache64`，没有调用 `gpuWrote`，也没有调用 `surface_fence`。

所以：即便查询函数明天就返回正确的 `surf_target`，当前 CPU 拷贝仍然会在 GPU
写完之前读表面。

## 3. 为什么不能整段搬 A740

| A740 部件 | 为何不能整段搬到 kebab |
| --- | --- |
| 方法 19 / 21 SubmitManifest | kebab ABI 停在 18；r517 / r520 前端走方法 5 + SFNC |
| scoped import 模式 2 / 3 | kebab `BoMap` 没有这套 import mode |
| `collectWriteTargets` | 依赖已解析的 manifest GPU WRITE 列表 |
| GMU / A740 CP / SM8550 一致性 | 硬件与电源路径不同 |
| `native_adreno_surface_fences` + DPU `RecoveryDrain` | kebab 没有 DPU scanout 键，也没有 `native_adreno_scanout_leaves` |
| UBWC companion 元数据 | 当前 GOP 接受的是 `&BGA` 等，不是把 A740 UBWC 路径搬过来 |
| 4 KiB CPU 页假设 | kebab 是 16 KiB CPU 页；GPU SMMU 仍是 4 KiB 叶 |

可以带走的是查询契约：PA 三元组、`surf_target` / `ring_done`、`recovery_epoch`、
`flags` bit0 保守回退、查询失败不算完成。写目标的采集方式必须按 kebab 现有 ABI
重做。

## 4. kebab 自己的消费端：两条写目标来源

查询函数只认 PA。写目标必须落到与 GopFramebuffer `directSlot` 相同的
first / mid / last 物理页。页大小按 GPU 4 KiB 叶计算，不要用 16 KiB CPU 页去切
mid / last。

### 4.1 来源 A：提交路径记录写目标

这是更接近 A740 的做法，也是长期应对齐的来源。当前方法 5 **没有**写清单，所以
不能在不增加输入的情况下“从提交记录写目标”。

可选实现（均须另开实现 PR，本计划不改代码）：

1. **保持方法 5 不变，另加 kebab 自己的写清单方法。** 形状可以参考 A740 的
   GPU WRITE 条目，但方法号、结构体和前端必须按 20H392 / r520 实际能发出的
   调用设计。禁止为了“看起来像 A740”直接占用 19 / 21，除非先证明当前插件会
   发这些方法。当前源码没有这份证明。
2. **方法 5 仍只交 IB。** 内核在提交时无法知道表面写目标，`writes_complete`
   必须为假，查询只能走 `flags` bit0 全局回退。这能避免误等，但得不到按表面
   完成。不能把它写成已经按表面同步。

禁止的捷径：

- 把方法 5 的 IB handle 当成写目标
- 把当前 VM 里所有 `ArmSmmu4KWrite` 导入映射当成这一次提交的写目标
- 在 `writes_complete` 为假时仍填精确 `surf_target` 并清掉 bit0

无论选哪条，提交成功后 job 必须带上：

- `writes[k] = {first_pa, mid_pa, last_pa, byte_len}`
- `write_count`
- `writes_complete`
- 该 job 的 `fence` 与 `ring`

写清单不完整、span 提取失败、或超过上限时，`writes_complete = false`。

### 4.2 来源 B：把 SFNC 映射到同一物理地址

这是当前 ABI 下不必先改前端提交方法的来源。r520 已经在提交后发送 SFNC。

步骤：

1. 在 `setMetadata` 识别 `bytes >= 12` 且前 4 字节为 `SFNC`，取出 LE u64 fence。
2. 用该 handle 找到 `Entry::memory`。必须是导入映射，且 `spans()` 非空。
3. 用与 A740 `extractWriteTarget` 相同的规则算出 first / mid / last PA。
4. 写入有界记录表：handle、fence、PA 三元组、记录时的 `recovery_epoch`、
   对应 job 的 ring。
5. BO 释放、重映射、handle 复用时删除该记录。
6. 查询时用显示端或 CPU 拷贝端给出的 PA 三元组匹配记录，把该 fence 填进
   对应 ring 的 `surf_target`。

必须同时核对：

- SFNC 的 fence 能在 `jobs_` 里找到，或已经 `<= ring_done[ring]`（提交已完成）
- 该 job 的 ring 与记录一致
- SFNC fence 为 0、handle 不是导入 BO、span 提取失败：不写精确记录，查询走
  保守回退
- 同一 PA 上更新的 SFNC 覆盖旧记录；旧 fence 已完成的记录可以丢弃

来源 B 的风险：SFNC 是用户态声明。若插件把错误的 fence 或错误的 handle 写进
SFNC，查询会等错对象。主机测试要覆盖错 handle、过期 fence、fence 大于已发出
值。在主机测试证明“SFNC fence 等于写完该 PA 的提交”之前，不得把来源 B 写成
已关联。

### 4.3 两条来源如何共存

推荐顺序：

1. 先做来源 B 的主机模型和 PA 映射，因为 producer 已经存在。
2. 同时把查询契约、完成序号、恢复代次做成与来源无关的内核函数。
3. 若以后提交路径能提供写清单，用来源 A 作为权威写目标；SFNC 只作交叉检查。
   两者 PA 不一致时置 `flags` bit0，走全局等待。
4. 在来源 A 落地前，查询可以只靠来源 B；但 `writes_complete` 的等价条件必须
   写清楚：只有 SFNC 记录完整且 PA 提取成功时，才允许精确 `surf_target`。

不要先做来源 A 的 A740 方法号搬运，再回头补 kebab 前端。

## 5. 完成序号

查询函数在持有与 `native_adreno_fences_detail` 相同的驱动锁后：

1. 调用现有 `fenceProgress`，填 `global_submitted`、`global_retired`、
   `ring_done[2]`。失败则 `known = false`。
2. 填当前 `recovery_epoch`。
3. 遍历仍 active 且 fence 尚未被该 ring 完成的 job。
4. 用来源 A 的 `writes[]` 或来源 B 的 SFNC 记录，按 first / mid / last 任一
   命中，更新 `surf_target[ring]` 为该 ring 上最高匹配 fence。
5. 写目标不完整时置 `flags` bit0，并把该 pending job 视为可能写该表面。
6. 命中 ring0 / ring1 时分别置 bit1 / bit2。当前 kebab 默认单 ring 时，
   `surf_target[1]` 保持 0。

消费端完成条件与 GopFramebuffer `gpuWrote()` 相同：

- 精确路径：`surf_target[i] == 0` 或 `ring_done[i] >= surf_target[i]`
- 保守路径或 epoch 变化：`global_retired >=` 首次捕获的 `global_submitted`
- `known` 为假：继续等，不得开始 CPU 拷贝，不得当作直出完成

有符号比较必须沿用现有 fence 回绕写法 `(int32_t)(a - b) >= 0`。

单 ring 时不要伪造 ring1 进度。A740 在 `ring_count_ == 1` 时把 `r_ret[1]` 写成
`r_ret[0]`；kebab 若保持单 ring，查询结构仍留 `ring_done[1]` / `surf_target[1]`，
但完成判断不得依赖一条不存在的 ring。主机测试要写明当前默认 `ring_count_`。

## 6. 恢复代次

在 kebab `NativeAdrenoSubmit` 增加独立的 `recovery_epoch_`，初值 0：

- `recover()` 成功路径末尾加一。失败的 recover 不加，避免显示端看到一次并未
  发生的世代切换。若 recover 失败后驱动已 poisoned，查询应返回 `known = false`。
- `markPreemptDead()` 在首次进入 dead 时加一。重复调用不加。
- 用与 A740 相同的 acquire / release 原子读写，供查询与导出读取。

导出：

- 填进 `NativeAdrenoSurfaceFenceInfo.recovery_epoch`
- 提供 `native_adreno_recovery_epoch()`，语义与 A740 相同：GPU 未发布时返回 0

消费端：

- 首次 `known` 时捕获 epoch
- 之后若 epoch 变化，放弃旧 `surf_target`，改等全局 retired 越过当时的
  `global_submitted`
- GPU 重启会重放未完成 job，旧的按表面 fence 不再可信

不要把 `stats_.restarts`、`native_adreno_recovery[0]` 或 `surface_gen` 直接
当成 `recovery_epoch`。诊断计数可以并存，查询契约只认这一份代次。

## 7. CPU 拷贝前等待

当前 live 路径在 CPU 读表面之前没有等待点。消费端必须加在
`memory->map(...)` / `flush_dcache64` / `native_legacy_copy_pixels` **之前**。

建议顺序：

1. 从即将拷贝的 IOSurface memory 展开 first / mid / last PA，规则与
   GopFramebuffer `directSlot` 一致。
2. 调用 `native_adreno_surface_fence`。
3. `known` 为假，或完成条件未满足：本帧不拷贝，保留上一帧，稍后重试。不要在
   显示工作循环里无限阻塞。GopFramebuffer 直出路径已经是“未完成则留下一帧”。
4. 完成后再做 cache 维护和拷贝。
5. 查询函数不存在或仍是 stub 时，保持今天的 CPU 拷贝行为，并在日志里标明
   “未等待”。不要把 stub 返回 false 改成 true 来假装已经同步。

等待点放在 kebab 板级 `KebabGopDisplay` 还是 GopFramebuffer 子模块，实现 PR
再定。约束是：

- 必须发生在 CPU 读取该表面像素之前
- 必须使用第 1 节的查询契约，不能只等全局 `native_adreno_fences` 却声称按
  表面完成
- 全局等待可以作为 `flags` bit0 或 epoch 变化后的回退
- 只改 DPU `gpuWrote` 而不改 CPU 拷贝路径，当前屏幕路径仍然不等待

`native_legacy_gpu_offer` 继续返回 false，直到另有 GPU 接手 scanout 内存的
独立资格。本计划不打开 GPU offer。

半精度路径同样要在 CPU 转换前等待。当前 P4 主路径是 `&BGA` 的 8 位拷贝；半精度
不是本计划的资格范围。

## 8. 为什么现在不能先改 DPU

现在先改 DPU 解决不了当前 GOP 路径，还会引入更重的错误模式。

1. **直出根本进不去。** `startDirect()` 要 `dpu-scanout >= 2`，且
   `native_ufs_dpu_state >> 31`。kebab 把 `dpu-scanout` 留在默认 0，
   `native_ufs_dpu_map` 返回 0，`native_ufs_dpu_state` 为 0。先改 DPU 寄存器
   或强行把 state 高位置 1，会让显示管道去取一块尚未建立映射的表面。
2. **直出比 CPU 拷贝更依赖查询契约。** CPU 拷贝至少还经过一次 CPU 读。DPU
   直出时显示管道直接读 compositor 表面。若 `gpuWrote` 仍因 stub 得到
   `known = false`，GopFramebuffer 会留下一帧；若有人把 stub 改成返回成功却
   不填 `surf_target`，DPU 会扫到 GPU 仍在写的页。
3. **A740 的 DPU 交接还有第二套接口。** `native_adreno_surface_fences`、
   scanout leaves、`RecoveryDrain`、UBWC companion，都建立在 DPU 已经能提供
   scanout 键的前提上。kebab 没有这些键。
4. **当前已接受的 swap 走 CPU 拷贝。** STATUS 顶部记录
   `t12-a650-m4-bgastride-normal2` 的 GOPDISP swap #1–#3 `rc=0`。这只说明
   拷贝路径接受了帧。人工画面 / 颜色 / 触摸仍是 PENDING。先改 DPU 会离开这条
   已有观察路径，却补不上等待。
5. **板级注释已经写明现状。** `KebabGopDisplay.cpp`：display-only candidate
   uses CPU GOP copy (no GPU handoff)。在查询契约和 CPU 拷贝前等待落地之前，
   保持这句所描述的路径。

DPU 直出是后续独立阶段。进入该阶段的前提是：查询契约主机测试通过、CPU 拷贝前
等待已在主机模型里证明会挡住未完成表面、并且另有 SM8250 DPU 映射与
`dpu-scanout` 的源码方案。那些都不在本计划的第一步。

## 9. 主机测试

实现 PR 必须先有主机测试，再谈原生构建。测试跑真实的解析 / 匹配 / 完成判断
代码，使用软件替身提供 span、fence 和 epoch。不连接 GPU，不连接设备。

建议用例：

| 编号 | 用例 | 期望 |
| --- | --- | --- |
| H1 | 非 SFNC metadata | 不写表面记录 |
| H2 | SFNC 但 bytes < 12 或 fence 为 0 | 不写精确记录 |
| H3 | SFNC handle 不是导入 BO，或 `spanCount()==0` | 查询走 bit0 或 `known` 策略与设计一致，且不得报完成 |
| H4 | 导入 BO 的 first / mid / last 与 `extractWriteTarget` 规则一致 | 三元组逐字段相等 |
| H5 | 16 KiB CPU 页、4 KiB GPU 叶的多 span 表面 | mid / last 按 4 KiB 计算 |
| H6 | 查询 PA 命中 pending 记录 | `surf_target[ring]` 等于该 fence，对应 bit1 或 bit2 |
| H7 | 查询 PA 未命中任何 pending 写 | `surf_target` 为 0；若仍有 `writes_complete` 为假的 job，则 bit0 |
| H8 | `ring_done[ring] >= surf_target[ring]` | 精确路径完成 |
| H9 | `ring_done` 落后 | 未完成 |
| H10 | `recover()` 成功一次 | `recovery_epoch` 加一 |
| H11 | `recover()` 失败 | epoch 不变；poisoned 后查询 `known = false` |
| H12 | `markPreemptDead()` 首次 | epoch 加一；再次调用不加 |
| H13 | 消费端看到 epoch 变化 | 改走全局 retired 判断 |
| H14 | 查询时锁忙 | `known = false`，`detail_state = 1`，CPU 拷贝不得开始 |
| H15 | stub 仍返回 false | 等待逻辑不得把 false 当成完成 |
| H16 | CPU 拷贝模型：GPU 未完成 | 不调用 copy；完成后才 copy |
| H17 | BO 释放或重映射后旧 PA 再被查询 | 不得命中已释放记录 |
| H18 | SFNC fence 大于 `global_submitted` | 拒绝或保守回退，不得报完成 |
| H19 | 方法 5 仅含 IB handle | 不得把这些 handle 记成写目标 |
| H20 | 来源 A 与来源 B 的 PA 不一致 | bit0 全局回退 |

主机测试通过只证明模型与生产函数在替身上的行为。它不是原生构建，也不是实机
显示资格。

现有 `drivers/Adreno650/tests/test_submit.cpp` 已覆盖提交与 `fenceProgress` 的
一部分。新测试应新增独立文件，例如 `test_surface_fence.cpp`，避免把显示契约
塞进无关用例后难以看出失败原因。本轮不添加这些文件。

## 10. 分阶段顺序

每一步的完成标准只对应该步的证据层。前一步未完成，不进入后一步。

### 步骤 1（本计划的第一步）：不连设备的主机设计冻结

不改驱动，不连设备。产出一份实现前核对清单：

1. 冻结查询结构字段、flags 位、`known` 失败语义，逐项对照 A740
   `NativeAdrenoSurfaceFenceInfo` 与 GopFramebuffer `gpuWrote()`。
2. 冻结 PA 三元组规则：4 KiB 叶、first / mid / last、与 `directSlot` 展开
   一致。
3. 选定第一期写目标来源：当前 ABI 下先做来源 B（SFNC → PA）。同时书面记录
   来源 A 需要新的写清单输入，方法 5 的 IB 列表不能代替。
4. 列出 `KebabGopDisplay.cpp` stub 与 Adreno650 导出符号的冲突处理。
5. 列出 CPU 拷贝前的等待插入点，确认该点位于 `map` / copy 之前。
6. 列出 DPU 入口条件，确认本阶段不改 `dpu-scanout`、不改 `native_ufs_dpu_*`。
7. 把第 9 节 H1–H20 写成将要实现的主机测试名单。

步骤 1 完成只是设计冻结。它不是实现，也不是测试通过。

### 步骤 2：主机测试先行

按冻结的契约写失败用例，再写最小实现让 H1–H20 通过。仍然不连设备。

### 步骤 3：内核查询与恢复代次

在 Adreno650 实现记录、查询、`recovery_epoch`。去掉或转发 GOP stub。CPU 拷贝
路径仍可暂时保持“未等待”，但必须在日志中保持可区分。本步结束仍不是显示资格。

### 步骤 4：CPU 拷贝前等待

把第 7 节的等待接到当前 live 路径。主机模型先证明未完成时不拷贝。原生构建只
证明符号和链接。

### 步骤 5：实机观察（须当次授权）

仅在用户明确授权后，使用已确认设备和 `boot_b`。观察查询是否 `known`、拷贝是否
等到完成、epoch 变化后是否回退。人工画面 / 颜色 / 触摸仍须单独确认。swap
`rc=0`、进程存活、日志变少都不是资格。

### 步骤 6：以后才考虑 DPU

仅在步骤 4 的等待已被证明之后，另写 DPU 方案。本计划不授权改 DPU。

## 11. 证据层

| 主张 | 源码 | 主机测试 | 原生构建 | 实机 |
| --- | --- | --- | --- | --- |
| A740 按 PA 查询，返回完成序号与 `recovery_epoch`，不读 SFNC | 成立（`9bf9160`） | 本轮 NOT_RUN | 本轮 NOT_RUN | 不适用（非 kebab） |
| kebab 方法 5 只提交 IB，Job 无写目标 | 成立（`91130da`） | NOT_RUN | NOT_RUN | NOT_RUN |
| kebab `setMetadata` 只存储 SFNC | 成立 | NOT_RUN | NOT_RUN | NOT_RUN |
| kebab `recover` / `markPreemptDead` 不导出 `recovery_epoch` | 成立 | NOT_RUN | NOT_RUN | NOT_RUN |
| GOP stub 返回 false；CPU 拷贝前不调用查询 | 成立 | NOT_RUN | NOT_RUN | NOT_RUN |
| `startDirect` 在当前板级条件下进不去 | 成立 | NOT_RUN | NOT_RUN | NOT_RUN |
| 按本计划实现后，CPU 拷贝会等到表面完成 | 计划 | NOT_RUN | NOT_RUN | NOT_RUN |
| Metal 可用 | 不声称 | NOT_RUN | NOT_RUN | 不声称 |
| 显示 / GOP 可用 | 不声称 | NOT_RUN | NOT_RUN | 不声称 |

STATUS 顶部 swap 接受与人工确认 PENDING 保持原记录。本计划不更新那些实机结论。

## 12. 明确不做

- 不整段移植 A740 驱动、GMU、方法 19 / 21 或 UBWC DPU 路径
- 不在本轮改 `drivers/Adreno650`、`package/KebabGopDisplay.cpp`、GopFramebuffer
  子模块、`board.toml`、`porting.toml`
- 不先改 DPU，不把 `native_ufs_dpu_state` 高位置 1
- 不把 stub 改成返回 true
- 不连设备，不刷机，不 staging，不改 trust
- 不修改 PR #14，不关闭 PR #12
- 不把本计划写成 Metal、显示或 GOP 资格

## 13. 第一步（执行摘要）

**第一步：不连设备，冻结 A740 查询契约与 kebab 写目标来源。**

核对 A740 `surfaceFenceProgress` 的返回字段，核对 kebab 方法 5 只有 IB、SFNC
只被存储、`recovery_epoch` 尚未导出、CPU 拷贝前没有等待、`startDirect` 进不去。
第一期写目标用来源 B：把 SFNC 的导入 handle 映射到与 A740 相同的 first / mid /
last PA。来源 A 要等 kebab 自己的写清单，不能把 IB 列表当成写目标。列出 H1–H20
主机测试。不改 DPU。不实现驱动。不声称资格。
