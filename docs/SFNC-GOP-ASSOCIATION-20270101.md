# SFNC 与实际写入、完成序号、恢复世代的跨版本对照（2027-01-01）

日期：2027-01-01（Asia/Shanghai）。对象：kebab / SM8250 / 16 KiB XNU 8796.141.3 /
iOS 16.7.16 20H392，分支 `orig-display-migration`，基线提交
`91130da8d553d0eee76f2f7e017df3525fd5482b`
（`fix(display): P4 BGRA text-fixup + compressed &BGA stride; first accepted M4 swaps`）。

本文是**源码与已入库文档的对照**，不是完成报告，也不是实机操作授权。本轮只把对照和后续计划写入仓库：
不实现驱动，不刷机，不 staging Preboot，不改 owner trust，不发布 accelerator，
不修改 UniXNU-kebab。后续任何实机 GPU / Preboot / trust / 发布步骤仍须用户当次明确授权。

本文不把注册、进程存活、`UI? state=2`、`METAL ok`、swap 接受或日志行数写成 Metal、显示或 GOP 资格。

相关计划：[BGA-PLAN-20270101.md](BGA-PLAN-20270101.md)、
[W4A-PLAN-20270101.md](W4A-PLAN-20270101.md)。较早契约见
[SFNC-DISPLAY-FENCE.md](SFNC-DISPLAY-FENCE.md)；该文件写于 `94bb825`，其中
“PAS13/metal2 未授权”已被后续实机记录覆盖，消费端仍未实现这一句仍然成立。
[ADVANCEMENT-PLAN-20270101.md](ADVANCEMENT-PLAN-20270101.md) 基于 `ff7bdb4`，
当时把 `&w4a` 拒绝写成当前显示阻塞；`91130da` 的 P4 已改走 `&BGA`。
[PR #12](https://github.com/yecw/kebab-ios16-gpu/pull/12) 保持打开，本文不更新它。
`docs/CAMERA-PLAN.md` 不在当前默认分支上，只存在于未合并的
[PR #11](https://github.com/yecw/kebab-ios16-gpu/pull/11)。

## 1. 当前树里三个名字分别是什么

### 1.1 SFNC

SFNC 是 r517/r520 NativeMetal 插件在方法 9 `SET_METADATA` 上发送的 12 字节元数据，
不是 FourCC，也不是 GOP 像素格式。

- `handle` = 导入的 IOSurface BO。
- `bytes` = 12。
- `text[0..4]` = ASCII `SFNC`。
- `text[4..12]` = 小端 u64 GPU 写围栏。

出处（源码）：

- r520 `d78967b`：`objc/NativeAdrenoMetalV2/NativeAdrenoMetalV2.mm` 在
  `nm_v2_batch_commit_with_seeds` 成功且 `outFence != 0` 后，对每个 fence root 调用
  `nm_v2_resource_note_surface_fence`（约第 10008–10015 行）。
- 同提交 FFI：`rust/native-metal-v2-ffi/src/lib.rs` 的
  `nm_v2_resource_note_surface_fence` 转到 backend `note_surface_fence`。
- 同提交 backend：`rust/backend-xnu-adreno/src/lib.rs` 约第 2852–2877 行组装
  `SFNC` + LE u64，并 `call_tunnel(SET_METADATA)`。注释写明意图是让 DPU 等待该表面的
  真实写围栏。该函数只接受 `is_imported` 的 BO；fence 为 0 时直接返回。
- r517 `596766f`：同一前端调用（约第 9954–9961 行）和同一 backend 组装（约第 2837 行）。

kebab 当前树对这份元数据的处理（源码）：

- `drivers/Adreno650/NativeAdrenoUserClient.cpp:758-768` 的 `setMetadata` 只把
  `text` 拷进 `Entry::metadata`，并记下 `metadata_bytes`。
- `drivers/Adreno650/NativeAdrenoPublish.cpp:648-657` 的 `runCore` 把方法 9 的
  `text` 拷进诊断 `report` / `report2`。`SFNC` 开头既不是 `T ` 也不是 `W `，
  因此进入 `report`。这里没有解析围栏，也没有写入显示查询表。
- `package/KebabGopDisplay.cpp:384` 提供 strong stub：
  `bool native_adreno_surface_fence(...) { return false; }`。

### 1.2 `&BGA`

`&BGA` 是 FourCC `0x26424741`。GopFramebuffer 把它当作 Apple 无损压缩写法的
32 位 BGRA，单平面。`nativeBgra` 接受 `BGRA`（无平面）或 `&BGA`（`planes<=1`）。
注释写明：这里渲染该表面的 GPU 仍写普通行，拷贝按 BGRA 字节处理。

P4 之后的当前路径（源码 + 已入库实机日志，人工确认仍待做）：

- `patches/xnu/series` 含 0645，不含 0643。0645 用 `/chosen/text-fixups` 让
  20H392 QuartzCore `framebuffer_pixel_format` 返回 BGRA。
- 0643 只在离线 grant 候选里临时加入，主线仍排除。
- CA 提交 `&BGA`：顶层 stride 1088，alloc 10649600。
- 固定子模块 `yecw/GopFramebuffer@90cbace` 的 `nativeBgra` 接受 `&BGA`，但
  `native_legacy_surface_bounds` 仍要求 `stride >= width*4`。1088 < 4320，因此
  原 pin 会拒绝。
- `board.toml` 的第一个 archive 步骤是
  `scripts/apply-gopframebuffer-bga-stride.py`。该 host workaround 在
  `&BGA` 且顶层 stride 小于 `width*4` 时，改用 64 字节对齐的 4 字节行步长
  （1080 → 4352）。子模块 pin 未改。
- 已入库记录：候选 `t12-a650-m4-bgastride-normal2` 上 GOPDISP swap #1–#3
  `rc=0`，无 reject。人工画面、颜色、触摸确认 PENDING。这不是显示资格。

### 1.3 `&w4a`

`&w4a` 是 FourCC `0x26773461`。它不是 `&BGA`，也不是旧 KebabFramebuffer 的
`KPF_W40A`（`0x77343061`）。

较早 grant 候选上的已入库观察：

- CA 提交 `pl=1 str=1088 alloc=21299200`。
- `NativeLegacyDisplay` 拒绝，`swap rejected reason=4`。
- 1088 不满足 `stride >= width*4`（4320），也不满足
  `NativeMetalXR10::scanout` 的 `pitch/8 >= width`（136 < 1080）。
- 本地参考里没有找到 `0x26773461` 解码器。
- 20H392 QuartzCore 扩展色路径在 `&RhA` 与 `&w4a` 之间选择；bit 22 选 `&w4a`。
- 关闭 NativeMetalXR10 alias 后，backboardd 报
  `Metal failed to build render pipeline`。因此后续计划保持 XR10 alias。
- P4 用 0645 把 CA 导向 `&BGA`，同时保持 XR10 alias。
- 主机测试 `scripts/tests/iosurface-scaler/test-wide-core.py` 与
  `test-wide-present.py` 把 `0x26773461` 当作应拒绝的格式。

## 2. 当前设备记录（只引用已入库文字，本轮未重核现场）

`docs/STATUS.md` 顶部（2027-01-01 00:50）记录：

- 候选 `t12-a650-m4-bgastride-normal2`，boot `457c880d…`，kernel adapted
  `49d9c16a…`，ADT `78268140…`。
- overlay gen2 / TRUST 3。
- GOPDISP swap #1–#3 `rc=0`；backboardd / SpringBoard 存活；`UI? state=2`；
  `GPUDUMP` LIVE sub 157/157、`METAL ok`、ZAP nozap。
- 人工画面 / 颜色 / 触摸 PENDING。
- 回退仍是 normal0 `a3082758…` 与 defaultoff `58a6ab19…`。

用户任务里更早的 `t12-a650-m4r520dcsb-normal0`、overlay gen2 / TRUST 3 /
`metal=0` 已被 STATUS 顶部覆盖。`normal-metal2` 注册了 accelerator，这不是
Metal 资格。本轮没有连接设备，没有重读串口。

## 3. 三件必须分开的关联

用户要求的关联是把 SFNC 同时接到：

1. **实际写入**：这次 GPU 提交真正写过的表面页，通常用 first / mid / last 物理页表示。
2. **完成序号**：该写入对应的 ring 完成值，以及全局 submitted / retired。
3. **恢复世代**：GPU restart / hang 恢复之后，旧围栏目标作废，显示端改走保守全局等待。

`GET_SURFACE_GEN`（r520 ABI 方法 20）是另一套表面世代，用来判断 CPU 标签是否仍有效。
它不是 `recovery_epoch`。kebab `NativeAdrenoABI.h` 的方法停在 18，没有方法 19、20、21。

## 4. 跨版本检索结果

GitHub 对短词 `SFNC` 的代码搜索不可用，返回大量无关命中。下表来自按固定提交读取的文件。
证据层全部是**源码**。本轮没有跑主机测试、原生构建或实机。

| 参考 | 固定点 | 读到的文件 | SFNC | 实际写入 | 完成序号 | 恢复世代 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ye3912/NativeMetal-a650-ios16 r520 | `d78967b` | 前端 `.mm`、FFI、backend `lib.rs` | 有。提交成功后写 `SFNC`+fence | 无内核写目标表。producer 只把 fence 记到导入 BO | 有。fence 来自本次 `outFence` | 无。producer 不写 `recovery_epoch` | 只完成 producer：SFNC ↔ 本次提交围栏 |
| 同上 r517 | `596766f` | 同上 | 有 | 无 | 有，同 r520 | 无 | 同 r520，仍是 producer |
| UniXNU/Adreno740 | `9bf9160` | `NativeAdrenoSubmit.cpp` `surfaceFenceProgress`；`NativeAdrenoPublish.cpp` `native_adreno_surface_fence`；`NativeAdrenoUserClient.cpp` `setMetadata` | 无。`setMetadata` 处理 `UBW*`，文件中无 `SFNC` | 有。按 job 的 write PA 三元组匹配 first/mid/last | 有。填 `ring_done[2]`、`surf_target[2]`、全局 submitted/retired | 有。`recovery_epoch_` 在 `recover` 与 `markPreemptDead` 时加一 | 把实际写入、完成序号、恢复世代接到 PA 查询。不读 SFNC。这是 A740 / SM8550，不能直接搬到 kebab A650 |
| yecw/GopFramebuffer | `90cbace` | `NativeLegacyDisplay.cpp` | 无 | 消费 PA 三元组 | 消费 `ring_done` / `surf_target` / 全局 retired | 消费 `recovery_epoch` 变化后的全局回退 | 消费 `NativeAdrenoSurfaceFenceInfo`。不解析 SFNC |
| UniXNU/GopFramebuffer | `9c23b508` | 同上 | 无 | 同左 | 同左 | 同左 | 同 kebab pin 的消费契约 |
| UniXNU/GopFramebuffer（pipa 子模块） | `06b3fbf5` | 同上 | 无 | 同左 | 同左 | 同左 | 消费钩子存在，仍不读 SFNC |
| kebab 本仓 Adreno650 | `91130da` | UserClient / Publish / Submit | 只存储和诊断 | 无 write-target 表 | 有 `fenceProgress` 与 `native_adreno_fences_detail` | 有 hang 计数 `native_adreno_recovery[8]` 与 `recovery_info_[4]`，无 `recoveryEpoch()` 导出 | 完成序号的全局/分 ring 查询已有。SFNC、写目标、恢复世代导出都缺 |
| kebab `KebabGopDisplay.cpp` | `91130da` | stub | 无 | 查询直接返回 false | 不填 | 不填 | 显示端拿不到表面围栏 |
| yecw/Adreno650 | 默认分支当时文件 | `NativeAdrenoPublish.cpp` | 无 | 无 | 无 `surface_fence` | 无 | 与 kebab 一样没有消费端 |
| FFT-infra/Adreno650 | 默认分支当时文件 | `NativeAdrenoPublish.cpp` | 无 | 无 | 无 | 无 | 同上 |
| elish-XNU/Adreno650 | 默认分支当时文件 | `NativeAdrenoPublish.cpp` | 无 | 无 | 无 | 无 | 同上 |
| xVanTuring/Adreno650（pipa 子模块） | `01db67e0` | `NativeAdrenoPublish.cpp` | 无 | 无 | 无 | 无 | 同上 |
| DevEslam1/UniXNU-pipa-macos27 | `a45eb59` | `package/PipaDisplay.cpp` 的 `dpu6BackendQuerySurfaceFences` | 无 | 忽略表面键 | 返回全局 submitted/retired | 标 `kFenceReadyGlobal` | 全局完成计数，不是逐表面 SFNC |
| leafpmpmp/kebab-ios16 | `dbf35ee` | 0070 / 0086 | 无 | 旧栈记录可写 import 并在拷贝前等待 | 旧 `kebab_gpu_surface_ready` 围栏 | 无 SFNC 恢复世代 | 旧 Kebab 客户端/显示栈，不能接到当前原版 GOP |
| UniXNU/NativeMetal | 默认分支当时 `lib.rs` | backend | 无 | — | — | — | 官方 NativeMetal 这份 backend 没有 SFNC |
| ye3912/UniXNU-instantnoodlep | `main` | `package/GopFramebufferR20/NativeLegacyDisplay.cpp` | 无 | 无 `gpuWrote` / `surface_fence` | CPU 拷贝路径 | 无 | 较早 GOP 拷贝实现，没有表面围栏查询 |
| GFander/UniXNU-kebab | — | `drivers/Adreno650/NativeAdrenoPublish.cpp` | 404 | — | — | — | 该路径不存在，不能当参考 |

### 4.1 真正把三件事接到一起的参考

在已核对的树里，**没有任何一份 A650 实现**把 SFNC 元数据同时接到实际写入、完成序号和恢复世代。

最接近的两段是拆开的：

1. r517/r520 把 SFNC 接到本次提交的写围栏。这是用户态 producer。它没有内核写目标表，也没有 `recovery_epoch`。
2. Adreno740 的 `surfaceFenceProgress` 把 PA 写目标接到 ring 完成序号和 `recovery_epoch`。它不读 SFNC。GopFramebuffer 消费的是这份 PA 查询结果。

把这两段接起来，需要一份新的 A650 消费端。当前没有现成同板实现可以照搬。

### 4.2 不能当成该关联的参考

- pipa 的全局 fence 查询：忽略表面，只给全局完成。
- leafpmpmp 0070/0086：旧栈等待，没有 SFNC。
- yecw / FFT-infra / elish / xVanTuring 的 Adreno650 发布路径：没有 `native_adreno_surface_fence`。
- 官方 NativeMetal backend：没有 SFNC。
- kebab / 上述 A650 树的 `setMetadata`：最多存储字节。
- Adreno740 的 `GET_SURFACE_GEN`：表面世代，不是恢复世代。
- kebab 的 `native_adreno_recovery[8]`：hang 计数，没有导出给 GOP 的 `recovery_epoch`。

## 5. 这份关联能不能接到原版 GOP

结论先写：**按当前源码，还不能。** 原版 GOP 的消费钩子已经存在，但 kebab 现在走的是 CPU 拷贝呈现；CPU 拷贝路径不调用 `gpuWrote`。即便以后补上查询函数，也还缺 SFNC 解析、写目标或 PA 映射、恢复世代导出，以及 CPU 拷贝前的等待点。

### 5.1 原版 GOP 现在怎么呈现

证据层：源码。

- `package/KebabGopDisplay.cpp` 注释写明：CPU presentation，尚无 GPU handoff / DPU scanout。
- 同文件 `native_legacy_gpu_offer` 返回 false，因此 GPU 拷贝交接不会发生。
- 同文件 `native_ufs_dpu_map` 返回 0，`native_ufs_dpu_state = 0`。
- GopFramebuffer `90cbace` 的 `startDirect()` 要求 `dpu-scanout >= 2`，并且
  `native_ufs_dpu_map`、`native_ufs_dpu_state` 高位就绪。kebab 当前不满足，`directOn` 保持 false。
- `gpuWrote()` 只在 `directOn` 的 DPU 直出路径上被调用。CPU 拷贝路径在
  `native_legacy_copy_pixels` 之前读取表面，没有调用 `gpuWrote`，也没有调用
  `native_adreno_surface_fence`。
- kebab 板级文件没有链接 `native_adreno_fences_detail`。CPU 路径因此也不会退回全局围栏等待。

因此：当前原版 GOP 的 live 路径是“接受表面 → CPU 按行拷到 GOP”。swap 接受只说明格式和 bounds 通过，不说明 GPU 写完后才拷贝。

### 5.2 消费钩子本身

证据层：源码。

GopFramebuffer 在 DPU 直出路径上调用：

```text
native_adreno_surface_fence(first_pa, mid_pa, last_pa, &info)
```

`info` 需要：`global_submitted`、`global_retired`、`ring_done[2]`、`surf_target[2]`、
`recovery_epoch`、`detail_state`、`flags`。

`gpuWrote` 的行为：

- 符号已链接时，`useE1Query` 为真。
- stub 返回 false 时，`known` 为假，本次查询不算完成，函数返回 false 并继续等。
- 在 `useE1Query` 为真时，它不会改去调用 `native_adreno_fences_detail`。
- `recovery_epoch` 变化时，改走全局 `retired >= fenceTarget`。

kebab 的 strong stub 使该查询恒为 false。这只影响 DPU 直出。当前 kebab 没有进入该路径。

### 5.3 若要接到当前原版 GOP CPU 路径，缺什么

证据层：源码设计缺口。下列步骤都还没有实现，也没有主机测试。

1. 解析 SFNC：方法 9 在 `bytes==12` 且前 4 字节为 `SFNC` 时取出 LE u64 fence。
2. 把导入 BO 映射到与 GOP 相同的 first / mid / last 物理页。`Entry::memory.spans()` 已能给出物理 span。
3. 记录该表面最新 SFNC 围栏，并在 BO 释放、重映射、复用时清除。
4. 用现有 `fenceProgress` 填完成序号。单 ring 时 `surf_target[0]=fence`，`surf_target[1]=0`。
5. 增加恢复世代：至少在 `NativeAdrenoSubmit::recover` 成功路径上递增，并在查询里返回。`GET_SURFACE_GEN` 不能代替它。
6. 让 `KebabGopDisplay.cpp` 的 stub 转发到驱动导出，避免重复符号。
7. **在 CPU 拷贝读取表面之前等待该表面完成。** 只实现 DPU 用的 `gpuWrote` 钩子，接不到当前 GOP CPU 路径。
8. 主机测试覆盖：SFNC 解析、PA 匹配、未知表面、ring 选择、恢复世代变化后的全局回退、CPU 拷贝等待。

Adreno740 的做法是内核自己记录每次提交的写 PA，显示端按 PA 查询，不读 SFNC。r520 的做法是用户态把 fence 写进 SFNC。kebab 若走 SFNC，必须证明：同一帧的 SFNC fence 就是写完该表面像素的那次提交。当前没有这份实机或主机证据。

### 5.4 各层证据

| 主张 | 证据层 | 本轮结果 |
| --- | --- | --- |
| r517/r520 会在提交成功后写 SFNC | 源码 | 成立 |
| kebab `setMetadata` 只存储 SFNC 字节 | 源码 | 成立 |
| kebab GOP stub 返回 false | 源码 | 成立 |
| Adreno740 把 PA 写入接到完成序号和 `recovery_epoch`，且不读 SFNC | 源码 | 成立 |
| GopFramebuffer 消费 PA 查询，不读 SFNC | 源码 | 成立 |
| 当前 kebab GOP live 路径是 CPU 拷贝，不调用 `gpuWrote` | 源码 | 成立 |
| 该关联已经接到原版 GOP | — | 不成立 |
| SFNC 等待已在主机测试中通过 | 主机测试 | 未跑，NOT_RUN |
| SFNC 消费端已进入原生内核 | 原生构建 | 未构建，NOT_RUN |
| 实机上 GOP 在 GPU 写完后才拷贝 | 实机 | 未做，NOT_RUN |
| P4 swap 接受证明显示可用 | 实机日志 | 不成立。人工确认 PENDING |

## 6. 与两份格式计划的关系

- `&BGA` 计划处理当前已被 swap 接受、但像素/步长/人工确认仍未完成的路径。SFNC 等待是该路径上的后续同步项，排在步长与人工确认之后。
- `&w4a` 计划处理一旦 0645 失效或其它路径再次提交 `0x26773461` 时的拒绝。没有解码参考之前，不实现 `&w4a` 消费。
- 两份计划都保持 XR10 alias，都不关闭原版 MACF / ACL / Sandbox，都不改硬件 Root / nonce、class bank / systembag、加密 Data、原版 watchdog。
- 实机步骤只允许在用户当次授权后，使用已确认设备和 `boot_b`。本轮不执行这些步骤。

## 7. 本轮明确未做

- 没有改驱动、GopFramebuffer 子模块、`board.toml`、补丁或 `porting.toml`。
- 没有刷机、staging、改 trust、发布 accelerator、启动设备。
- 没有把 P4 的 swap 接受写成显示或 GOP 资格。
- 没有更新仍打开的 PR #12。
