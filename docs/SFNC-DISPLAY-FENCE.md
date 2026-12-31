# SFNC 显示围栏：producer / consumer 契约与 P33 接入设计（2026-12-31）

状态：仅完成参考与契约核对，**未实现**；P33 的 `native_adreno_surface_fence` 仍是返回 `false`
的 stub（`package/KebabGopDisplay.cpp:384`）。本文记录后续实现所需的最小接口与风险，避免把
“未找到同板消费端”误当成可照搬的现成实现。

## 1. Producer：r517/r520 插件（`SET_METADATA`）

参考：`NativeMetal-a650-ios16` r520 `rust/backend-xnu-adreno/src/lib.rs:2849-2877`。

- 对导入的扫描表面/companion BO，在提交后发送 `SET_METADATA`：
  `handle = ios_handle`，`bytes = 12`，`text[0..4] = "SFNC"`，`text[4..12] = LE u64 fence`。
- `note_surface_fence` 只对 `is_imported` 的 BO 生效；fence 为 0 时跳过；失败返回
  `InvalidBoHandle`。
- P33 当前 `NativeAdrenoUserClient::setMetadata()`（`drivers/Adreno650/NativeAdrenoUserClient.cpp:758-768`）
  只把 `text` 存进 `Entry::metadata`，并在 `runCore` 中作为诊断文本记录
  （`NativeAdrenoPublish.cpp:648-657`），没有解析 SFNC 或与显示查询关联。

## 2. Consumer：GopFramebuffer（`native_adreno_surface_fence`）

参考：`drivers/GopFramebuffer/NativeLegacyDisplay.cpp:293-303,889-930`（当前子模块
`90cbace`）。

- 显示发送帧时，`gpuWrote(request, slot)` 对当前 direct slot 的物理页调用 weak hook：
  `native_adreno_surface_fence(slot->physical, slot->midPhysical, slot->lastPhysical, &sfi)`；
  `slot` 由 IOSurface memory 逐页展开得到 `first/mid/last PA`。
- `NativeAdrenoSurfaceFenceInfo`：`global_submitted`、`global_retired`、`ring_done[2]`、
  `surf_target[2]`、`recovery_epoch`、`detail_state`、`flags`。
- `known` 非真时本次查询不算完成；`known` 后首次查询捕获 `fenceTarget = sfi.global_submitted`、
  `e1SurfTarget/epoch/flags`；`globalDone = retired >= fenceTarget`。
  - `flags & 1`：保守走 `globalDone`（pipa 式全局等待）；
  - `flags & 2/4`：仅用于统计；`flags & 6` 为 0 表示 per-ring 等待；
  - 否则 `surfDone = (surf_target[0]==0 || ring_done[0]>=surf_target[0]) &&
    (surf_target[1]==0 || ring_done[1]>=surf_target[1])`；
  - `recovery_epoch` 变化时回退 `globalDone`。
- 当前 P33 的 `native_adreno_surface_fence` 是 `mov w0,#0; ret` stub，因此显示端并未等待
  SFNC 围栏；pipa 后端使用全局完成计数，官方 Adreno740 使用内核提交记录跟踪逐表面围栏。

## 3. P33 现有可复用状态

- `NativeAdrenoUserClient::Entry` 持有 `NativeAdrenoMemory memory`、`metadata`、`handle` 等；
  `NativeAdrenoMemory::spans()/spanCount()` 提供物理 span（`NativeAdrenoMemory.h:13,66-69,150-151`）。
- `NativeAdrenoSubmit::fenceProgress(&submitted,&retired,rings)` 返回 CP 的
  `ring_done[0..1]`、全局 issued/prefix（`NativeAdrenoSubmit.cpp:314-327`）；
  `native_adreno_fences_detail()` 已在驱动锁下封装它（`NativeAdrenoPublish.cpp:1301-1318`）。
- 提交/重启用 `NativeAdrenoRing` 的 fence 编号；`NativeAdrenoSubmit` 维护 jobs_ 的
  `{fence, ring}` 与可选 preemption ring；目前 P33 M4/M3 路径未启用 preemption。
- `native_adreno_surface_fence` 的 strong 定义在 `KebabGopDisplay.cpp`（stub）；若要在
  Adreno650 实现，需要移除该 stub 或让 stub 转发到一个新驱动导出函数，避免重复符号。

## 4. 建议的最小实现（待用户确认/实机授权后做）

1. **记录 SFNC**：在 `setMetadata` 解析 `bytes>=12 && text[0..4]=="SFNC"`，取出 LE u64 fence；
   由 `Entry::memory` 计算该 BO 的 first/mid/last 物理页（与 GopFramebuffer 的 `directSlot`
   展开规则一致），写入一个有界、并发安全的 SFNC 记录表（含 handle、fence、PA 三元组、
   记录序号/epoch）；BO 释放/重映射/复用时清除。
2. **ring 归属与 epoch**：P33 当前默认单 ring；若启用 preemption，需要从
   `NativeAdrenoSubmit` 的 job 记录按 fence 查 ring（可加只读查询函数），并把 GPU restart
   计数作为 `recovery_epoch`，变化时让显示端走全局 fallback。未启用 preemption 时
   `surf_target[0]=fence, surf_target[1]=0`。
3. **实现查询**：新增驱动导出 `native_adreno_surface_fence(first_pa,mid_pa,last_pa,info)`：
   - 持锁读取 `fenceProgress` 的 `submitted/retired/ring_done[2]`；
   - 按物理页三元组匹配最新 SFNC 记录；匹配到则填 `surf_target[0/1]`、`flags=0`、
     `recovery_epoch`；匹配不到时返回 false 或填全局计数并置 `flags=1`（需与显示端一致）；
   - `KebabGopDisplay.cpp` 的 stub 转发到该函数。
4. **验证**：主机测试覆盖 SFNC 解析/PA 匹配/ring 选择/epoch 回退；实机需先有
   `metal=2`（mode 12）与插件权限/提交路径，观察 `GOPDISP` 是否等待 `ring_done>=surf_target`、
   非黑帧时序与 `native_legacy_e1_stats`；当前因 PAS13/metal2 未授权，设备验证为 NOT_RUN。
5. **参考边界**：r517/r520 producer、GopFramebuffer consumer 与 P33 fenceProgress 均已有
   出处；官方 Adreno740 的 per-surface 提交记录跟踪在外部仓库，需再取具体实现核对
   `surf_target/epoch/flags` 语义后再落代码，避免把本设计当成同板已验证实现。

## 5. 结论

- “当前 GOP 启动路径缺调用入口”已由 `4c931d9` 关闭：`KebabGopDisplay` 在
  `/chosen/hios-gpu-metal>=2 && native_gpu_metal_available()` 时调用 `native_gpu_probe()`
  （mode 12），受控 accel1 构建已含注册代码；缺的是 PAS13/metal2 实机授权与验证。
- SFNC 消费端仍缺实现；本文件给出可直接落代码的契约与步骤，但需先确认参考细节与实机授权。
