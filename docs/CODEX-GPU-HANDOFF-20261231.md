# P33 GPU / M4 交接给 Codex（2026-12-31）


> **2027-01-01 00:50 P4 突破**：0645 native-text-fixup 强制 20H392 QuartzCore 返回 BGRA +
> GopFramebuffer 压缩 `&BGA` stride 修复后，grant 候选实机首次接受显示 swap（#1–#3），
> backboardd/SpringBoard 存活、UI state=2、GPU 持续提交（SUBT n157）。人工画面/触摸确认待做。



> **2027-01-01 00:10 补记**：XR10-off 插件（`4e0fbba9…`，gen4）实机导致 backboardd
> `Metal failed to build render pipeline` 崩溃（20H392 QuartzCore 无条件需要 XR10 管线），已证实
> 不能关闭 NativeMetalXR10 alias。`&w4a`（0x26773461）stride=1088/alloc 21,299,200，非线性
> 8bpp FP16；旧 KebabFramebuffer 的 KPF_W40A（0x77343061）是不同 FourCC。已恢复 normal0
> `a3082758…`（overlay gen2/TRUST `e7348dd7…`/UI state=2；本次 DCS error=5）。下一步需在保留
> XR10 alias 前提下解决 &w4a 布局/显示消费，参考 NativeMetalXR10Board panel opt-in 或 pipa 前端。



> **2026-12-31 23:40 补记**：normal-metal2 实机已跑通 GOP→mode 12→GPU bring-up/CP/PUBLISH/
> `METAL ok` 加速器注册；0643 grant 候选（`bebd4d14…`）让 backboardd 打开成功，但显示端拒绝
> `&w4a`（fmt 0x26773461，XR10），swap rejected；参考 AdrenoMetal/gts7 扣留 XR10、PipaHakiosMetal
> 默认关闭 XR10。r520 插件 BGR10A2=NO 仍 &w4a；XR10-off（cdhash `4e0fbba9…`，gen4）已 staging
> 写入 Preboot，normal2 `2861fc38…` 待刷；刷写时 USB fastboot bulk 卡死，需物理重插/长按电源复位。
> 主仓 series 仍 501 项（0643 仅离线候选）。详见 A650-OFFLINE-20H392.md。



> **2026-12-31 21:25 补记**：0644 改为 DCS 先/overlay 后（`kebab_display_dcs_finished()` +
> overlay prepare 等待），修复 DSIPROBE error=5/BACKLIGHT 缺失；当前设备 `t12-a650-m4r520dcsb-normal0`
> （boot `a3082758…`）DCS error=0、BACKLIGHT 发布、overlay gen2 mounted、TRUST 3 模块、UI state=2。
> 最新 normal-metal2 `6b605f76…` 已备未刷（mode 12/PAS13 待明确授权）。GOP 加速器调用入口已在
> `4c931d9` 接入；SFNC 消费端仍待实现。



> **2026-12-31 21:15 补记**：首次实机启动发现并修复 `XnuPrelink` `__PRELINK_INFO` 布局回归
> （host workaround 已在 `scripts/apply-xnu-prelink-fix.py`/`board.toml`）；r520 staging 已把
> generation 2 写入 Preboot，normal-metal0 已实机验证 overlay gen2 + owner trust r520 +
> UI state=2（metal=0，未触发 PAS13）；normal-metal2（mode 12/PAS13）尚未授权/未刷；auto DCS
> 因 overlay check 延迟返回 error=5、BACKLIGHT 未发布，待修。当前设备为 normal-metal0 候选。



> **2026-12-31 20:55 补记**：gen1 离线包独立复核 58/58 通过；另按 r520 插件生成 owner trust
> `4f130782…` 与 overlay gen2（manifest `b314084b…`、blob `79261641…`），离线候选
> staging-tail `1a233c1a…`、normal-metal2 `ce1fcbd1…`（复核 32/32）。仍全部未授权、未刷写；
> 当前设备不变，权限/SFNC 与 PAS13 授权边界不变。



> **2026-12-31 20:50 补记**：离线 M4 候选已打包到 `maintenance/t12-a650-m4-entry-20261231/`
> （defaultoff `6987eb94…`、staging-tail `98c1514e…`、normal-metal2 `6cb05de2…`；watchdog
> 映射与存储 ABI 核对通过）。gen1 仅匹配旧插件 `0abd6e00…`，不匹配 r514/r520；全部未授权、
> 未刷写；staging 写 Preboot、normal-metal2 触发 mode 12/PAS13，需用户当次明确授权。



> **2026-12-31 20:45 交接后状态**：Codex 已完成官方布局迁移与 A650 离线复核（最新
> `00cd67c`，500 项补丁、15 个固定组件；详情见 `docs/A650-OFFLINE-20H392.md`）。Lead 已把
> 默认关闭的 `/chosen/hios-gpu-metal=2` 启动入口接入实际 16K 构建（受控构建需
> `UNIXNU_PIPA_GPU_ACCELERATOR=1`；默认 0 不启动 GPU 链）；离线 build 证据见该文档文末。
> 当前设备仍运行 12:36 的旧默认关闭镜像 `t12-a650-m4-defaultoff`，未刷入新候选；未触发
> PAS13、未写 Preboot/owner trust、未发布 accelerator。M4 激活须用户当次明确授权。


对象：kebab（一加 8T / KB2000 / SM8250，16 KiB XNU 8796.141.3，20H392）。
本文件是交给 Codex 的**任务交接与当前现场说明**，不是完成报告。开始前先读本文件、
工作区 `AGENTS.md`、`UniXNU-kebab-4k/docs/skill-unixnu.md` 以及本仓库
`docs/M4-PLUGIN-DELIVERY-PLAN.md`、`docs/ACCELERATOR-ABI-20H392.md`、
`docs/METAL-PLUGIN-COMPAT-20H392.md`、`docs/M2-CLEAN-QUALIFICATION.md`。

## 0. 一句话现状

- **显示可见 + 触摸正常已恢复并获用户实机确认**（`origdisp27hold`）。
- **亮度滑块暂缓**（用户 2026-12-31 明确：“亮度不是重点，优先搞 GPU”）。
- **当前主线：GPU / A650 Metal / M4**；M3 只有未发布 AGXAccelerator 探针，M4 尚未启动。
- **M4 授权状态：用户只说了“优先搞 GPU”；Preboot staging、owner trust 刷写、accelerator/
  插件发布的明确授权尚未确认**。先做不写设备/不改 trust 的默认关闭移植与离线验证；
  任何 Preboot 写入、trust 追加、accelerator/插件发布前，必须先向用户明确确认。

## 1. 仓库与设备现场

| 项 | 值 |
| --- | --- |
| 仓库 | `/Users/luminzhi/UniXNU/kebabwork/align16-20261227/p33-three-volumes-20261229/kebab-ios16-gpu` |
| 分支 / HEAD | `orig-display-migration` / `264d21d`（已推 GitHub `yecw/kebab-ios16-gpu`，工作区干净） |
| P33 根 | `/Users/luminzhi/UniXNU/kebabwork/align16-20261227/p33-three-volumes-20261229` |
| 设备 | serial `/dev/cu.usbmodem00011`；fastboot `8aef3ce7`；只刷 `boot_b` |
| 当前运行镜像 | `origdisp30dvals`（`maintenance/t12-a650-origdisp30dvals/`，0632–0640） |
| 当前状态 | 显示亮、触摸正常（用户确认于 `27hold`；`30dvals` 为同逻辑 + 诊断日志）；SpringBoard `state=2 checkin-completed=1`；backboardd pid=56 稳定；CA/GOP 正常刷新；无 panic |
| 干净回退候选 | `origdisp20vblank5`（0632–0634，无 AppleARMBacklight 身份/无 hold-zero；屏暗但系统稳定）；`origdisp17m2final` 更早干净基线 |

当前 `origdisp30dvals` 关键哈希：
- raw kernel `af9d9f8f232ec1e7d4dbc978a446e35a6721843b2bc8415af46321a340ec7517`
- adapted kernel `b6d151bebdc0472b9ed3e79c5a4fbcf6db6b054380a69290a87f8f770fa96375`
- boot img `9b8a69c4c8605d9c4ef1850478b98b255259f3fc9d7e43c292bc41e71e6a334c`
- boot args 606B（见 §6）

`origdisp27hold`（用户确认显示+触摸的候选）：
raw `2b448f48e38b7d55239bc5562fecf5cb42448ca91c8f08660eeda8eba54fb4a1`，
adapted `1fc980bd99199b446a98cae051a4a6f0b05fd1045164c5d0109b2813a6b3bf06`，
boot `f025dc791fe7f72ab3354a9f4141f7f5ee9189520a99a2ea6640106cda56f5ea`。

## 2. 显示/触摸为何现在可用（不要倒退）

用户要求“屏幕不亮、也没有进度条”后，本轮（2026-12-31 凌晨）定位并修复：

1. **屏幕不亮的根因**：`0635` 让 `KebabBacklightControl` 以 `AppleARMBacklight` 身份匹配后，
   CoreBrightness 在启动时发 `brightness-nits-cap=65536`、`brightness-nits=0`；服务把 0 写入
   DCS51，面板背光被关。同时缺 AppleARMBacklight 身份（`25plain`）会导致 backboardd 在
   swap #1 被 watchdog 杀、触摸失效。
2. **当前可用组合**（0632–0637）：保留 `0635` 身份（`impersonate=1 conforms=1`），并用临时
   **hold-zero**（`0637`）在 `kebab_brightness_applied>0` 时忽略初始 0 请求，保持自动 DCS
   确认过的初始亮度 399；backboardd/触摸链稳定。用户实测**显示亮、触摸正常**。
3. **亮度滑块暂缓**：滑块实际发送到本服务的是 `DisplayBrightness`（OSDictionary，
   `Brightness`/`Nits`/`NitsPhysical`/`DisplayType`）和 `DisplayBrightnessSliderPosition`；
   `0638`–`0640` 只做了诊断日志，没有处理这些键，所以滑块 UI 能动但物理亮度不变。
   **不要为此分心**；除非用户重新指定，否则不要动当前可用的显示/触摸行为。
4. **不要重犯**：
   - 不要在 `backlight-calibration-parameters` 只放 6 个键：20H392 CoreBrightness 会无空值检查地
     读取 `current-for-max-backlight`、`current-for-mid-backlight`、`hardware-max-current-limit`、
     `lMaxProduct`、`lMidProduct`、`lMinProduct`、`lMaxPanel`、`lMidPanel`、`lMinPanel`、
     `milliAmps2NitsScaleFactor` 等 10 个键；缺键会导致 backboardd SIGSEGV（`24cal`）。
   - 不要移除 AppleARMBacklight 身份而不提供替代：`25plain` 会让 backboardd watchdog 杀。
   - 不要把 hold-zero 当长期最终方案；它是当前可用性的临时保护，后续若要修亮度需处理
     `DisplayBrightness` 并允许正常关屏/亮度滑块。

## 3. GPU / M4 当前状态

- **M0** 完成；**M1** 部分通过；**M2** 原版显示栈已迁移（见 `M2-CLEAN-QUALIFICATION.md`）；
  **M3** 部分通过：20H392 `IOAcceleratorES` 136B/168 vtable、原版 `IOGPU` 704B、
  `IOGPUDeviceUserClient` 304B 实测；`NativeAdrenoAccelerator.cpp` staged 构造过**未发布**
  `AGXAccelerator`（`origdisp16agx`）；没有 attach/register/`MetalPluginName` 发布。
- **M4 尚未启动**；预构建 iOS16 `NativeAdrenoMetal.bundle`（A650v2，ABI v2，cdhash
  `0abd6e00c8b1ea63727ed54c84674244215653f2`）与 P33 Adreno650 驱动兼容性审计通过，
  主要阻塞是插件交付/信任链/加速器发布授权。
- 已完成的离线 M4 准备：
  1. 3 模块 owner trust bundle（原 Apple 2 模块逐字节不变 + owner 模块含插件 cdhash）：
     `../maintenance/t12-a650-m4prep/owner-trust-3mod.bundle`
     sha256 `e5fe8b99ce6bb6f447f9e0a264793d8392e8bd6985d2adb8bfe5c16fe72f0c5a`（**未刷写**）。
  2. Preboot overlay generation 1 离线记录：`../maintenance/t12-a650-m4prep/overlay-gen1/`
     （manifest 704B `e700bf10…`，stage 64B `c79a662e…`，blob 3,555,496B `469a0e4b…` @ boot_b
     `0x4800000`，archive sha `80c2eb8e…`，8 entries、file_bytes 16,247,928；未 staging/未刷写）。
  3. 参考 host test 已跑（ASan+UBSan）：真实 gen1 588/589（唯一失败是测试硬编码 Turnip dylib，
     本自包含插件无该文件）；同布局 fixture 591/591。日志在
     `../maintenance/t12-a650-m4prep/{overlay-gen1,overlay-fixture}/hosttest.log`。
  4. 旧 `kebab-ios16` 参考（0068/0071/0072、overlay/trust/boot-tail 工具、host tests）：
     `../metal-16k-20261230/github-20H392/src/kebab-ios16/`
     - `local-changes/0068-kebab-gpu-accel.patch`（454 行）
     - `local-changes/0071-kebab-trust-report.patch`（244 行）
     - `local-changes/0072-kebab-gpu-overlay.patch`（1692 行）
     - `tools/kebab-gpu-overlay.py`、`kebab-boot-tail.py`、`kebab-trust-bundle.py`、
       `host-tests/gpu-overlay/`
  5. 旧补丁对 P33 当前 tree 的 `patch --dry-run` 预检：
     - 0072：新文件 `bsd/dev/kebab_gpu_overlay.c`/`_format.h` 可直接落；`bsd/dev/kebab_ufs.c`、
       `bsd/kern/kern_exec.c` 可应用；**`bsd/conf/files`、`bsd/dev/kebab_usb.c`、
       `bsd/kern/kebab_apfs_probe.c` 有冲突**需手工移植。
     - 0071：`bsd/kern/kern_trustcache.c` 可应用；`bsd/dev/kebab_usb.c` 3 hunks 冲突。
     - 0068：尚未做 dry-run；与 P33 新 Adreno650/AGX 代码需整合（旧 `KebabNoAccelerator`/
       IOGPU 开关 vs P33 新代码）。
- **M4 方案（详见 `docs/M4-PLUGIN-DELIVERY-PLAN.md`）**：
  - 推荐 **方案 A**：同机 Preboot GPU overlay（0072 staging 写 `/private/preboot/.hios-gpu-<gen>`，
    正常启动只读 union 到 `/System/Library/Extensions`）+ 0071 trust 报告 + 0068 accelerator
    开关；不写 Data/SystemOS；boot 镜像 74,199,040 B / boot_b 96 MiB / overlay 偏移 0x4800000。
  - 方案 B：Data `/private/var/ngpu` addon（需写 Data，授权/备份更敏感）。
  - 方案 C：Data bindfs addon 视图（无 P33 参考，不建议）。
  - 方案 D：暂缓 M4。

## 4. 给 Codex 的任务顺序（建议）

### 阶段 1：离线/默认关闭的 M4 移植（当前授权范围内，优先）

目标：把 M4 所需内核/工具移植到 P33，默认关闭，构建通过、离线验证，不写 Preboot/trust，
不发布 accelerator/插件。

1. 完整阅读本文件与 §3 所列文档/旧补丁；核对 `AGENTS.md` 的参考优先、禁止自研、保留真实
   MACF/ACL/Sandbox/owner/watchdog、禁止 PAS13/`PIPAGPU`、不提交专有/可刷写二进制等硬约束。
2. 把 0072（overlay/staging/DT/USB/APFS 维护模式/boot_b tail 读取）、0071（trust 报告）、
   0068（accelerator 发布开关/`MetalPluginName`）移植到 P33：
   - 先处理三条冲突文件；确保所有新路径默认关闭，未加开关时与原启动行为一致；
   - 保持 0632–0640 的显示/触摸行为不回退；
   - 所有新增开关不要依赖自创方案，沿用旧 `hios-gpu-overlay`/`hios-gpu-metal` 参考语义。
3. 移植 boot payload 工具：`kebab-boot-tail.py` 对应的 tail/DT 开关注入；扩展
   `mk-arg-boot.py` 以替换 trustcache owner bundle（当前只替换 kernel/ADT；旧 P33 base
   payload 在 `maintenance/check-ro-trace/stage/EFI/UniXNU/Payloads/`）。
   **先用离线 boot 镜像验证布局/长度/SHA/DT 属性，不刷写。**
4. 复用旧 `kebab-gpu-overlay.py` 生成的新 generation/记录、owner trust bundle、host test，
   在 P33 移植后重跑离线/host 验证并记录。
5. 更新文档（本仓库 `docs/` + 必要时工作区 handoff），写明移植范围、构建/候选 sha、
   未授权/未写入项。

### 阶段 2：向用户请求 M4 实机授权（不要跳过）

在做以下动作前必须向用户明确确认：Preboot staging 写入、boot payload owner trust 追加、
受控 accelerator/插件发布、失败回退方式。M4 验收见 `docs/M4-PLUGIN-DELIVERY-PLAN.md §5`。
不要因为用户说“优先搞 GPU”就推定 Preboot/trust/发布已授权；当前用户尚未回答路线授权选择。

### 阶段 3：受控 M4 实机验证（授权后）

1. 备份/记录现有 boot_b、Preboot/trust 现场；只动 `boot_b`/受控 Preboot，不动 userdata/
   SystemOS/Data。
2. 用新工具生成带 overlay tail + DT 开关的候选 boot 镜像；staging overlay（维护模式）、
   追加 owner trust（原 Apple 2 模块逐字节不变）、受控启动。
3. 验证：插件 `/System/Library/Extensions/NativeAdrenoMetal.bundle` 被 Metal 发现；
   accelerator 注册/`MetalPluginName`/`MetalPluginClassName`；open `0x4147`、tunnel/mailbox、
   QUERY/GET_DEVICE_INFO（ABI v2 + A650 `0x06050002`）、BO_IMPORT（真实 IOSurface）、SUBMIT
   （方法 5 回退）、WAIT_FENCE；GOP 抓帧出现非黑/正确像素；SpringBoard/触摸/显示不回退；
   无 panic/watchdog/ABORT；三卷、Preboot、Data 可恢复。
4. 失败保持现场并回退（`origdisp20vblank5` 干净候选），记录原因。

### 若 M4 被阻塞/暂缓时的 M3 备选（无 trust/Preboot 写入）
- 原版 `IOGPU` 704B provider 构造/发布路径审计；A650 BO 导入原版 IOSurface；
  AGXAccelerator attach/register 的默认关闭探针；严格不发布/不改 trust。

## 5. 约束与授权边界（硬限制）

- 中文沟通。
- **先查参考再改**；无参考的方案必须停下询问，不得自研；尤其禁止改信任/校验/安全策略来
  “先让它过”；保留真实 MACF/ACL/Sandbox/owner/watchdog。
- **不写/不刷 userdata、SystemOS、加密 Data**；只刷 `boot_b`；Preboot 只在获明确授权后经
  维护 staging 写入，正常启动只读；保留回退。
- **M4 授权未确认**：用户只说了“亮度不是重点，优先搞 GPU”；Preboot staging、owner trust
  追加、受控 accelerator/插件发布必须先获得用户当次明确确认。
- **禁止 PAS13 / `PIPAGPU`**（历史单次授权已用完，不再触发）。
- 不把 proprietary/flashable 二进制提交进 git；离线产物放 `maintenance/`（仓库外）。
- 不打印/写入 `unique_chip_id`（在 `/Users/luminzhi/UniXNU/secrets/UNIXNU_UNIQUE_CHIP_ID`，
  构建只用环境变量）。
- 不要为亮度滑块继续花时间；当前显示+触摸可用，保持稳定。
- 设备刷写/构建前确认目标槽位与 SHA；不要刷错分区；失败不要提前回滚，先保日志/现场。

## 6. 构建 / 打包 / 刷机 / 串口命令

```sh
P33=/Users/luminzhi/UniXNU/kebabwork/align16-20261227/p33-three-volumes-20261229
cd /Users/luminzhi/UniXNU/UniXNU-main
export LC_ALL=C PATH="/opt/homebrew/bin:/opt/homebrew/opt/llvm/bin:$PATH" UNIXNU_NO_PRAM=1 JOBS=10
unset UNIXNU_XNU_COMMIT XNU_NATIVE_PAN
export UNIXNU_UNIQUE_CHIP_ID="$(cat /Users/luminzhi/UniXNU/secrets/UNIXNU_UNIQUE_CHIP_ID)"
python3 -B unixnu build kernel -D "$P33/kebab-ios16-gpu" --out "$P33/out-gpu" \
  --kernelcache /Users/luminzhi/UniXNU/kebabwork/ipsw16/kernelcache20H392.macho
```

- adapt：调用 `kebab-ios16-gpu/scripts/boot123-20261029/adapt-watchdog-sandbox-policy.py` 生成
  `maintenance/t12-a650-NAME/kernel-adapted.macho`（示例见 `maintenance/t12-a650-origdisp30dvals/`）。
- pack：`/opt/homebrew/bin/python3 mk-arg-boot.py --name t12-a650-NAME --kernel <adapted> --adt maintenance/a650-gmu-test/kernel.macho.adt --args "<606B args>"`。
- 606B clean args（见 §1 候选 pack.log；`pg=15`，含 `kebab_apfs_tool=12`、`ufsrw=1`、
  `kebab_apfs_probe=17`、`kebab_data_root=2`、`kebab_cryptex_media=1`、`kebab_boot_firmware=2`、
  `kebab_touch=1`、HID/keys 等；不要改 tool/owner/keys 语义）。
- 刷机：串口 `FASTBOOT\n` 等待约 18s → `fastboot devices`（`8aef3ce7`）→
  `fastboot flash boot_b <img>` → `fastboot reboot`（小镜像可自动 reboot）；**不要刷 userdata**。
- 串口日志：`/opt/homebrew/bin/python3 -u capture-live.py <log> <seconds>`（后台运行；结束
  `pkill -f "capture-live.py <log>"` 再交互）。串口命令：`UI?`、`PROC?`、`BBOARD?`、`PWR?`、
  `DRV?`、`DSIPROBE`、`DCLKTEST`、`FASTBOOT`；`@F1` capture 协议见
  `metal-16k.../tools/kebab-capture.py`（OPEN source 2 为 GOP；META/GET/COMMIT/CLOSE；注意
  request 号必须递增，否则 kernel 缓存会返回 error 71；source 2 全帧 10MB 在 115200 下很慢）。
- overlay 工具示例：
  `python3 .../tools/kebab-gpu-overlay.py --bundle <bundle> --clients <clients> --publish --generation <N> --trust-bundle-record <record.json> --out-dir <dir>`
- 旧 host test 构建（本机 macOS 需临时 gcc wrapper 补 errno 宏 + OpenSSL include；不改参考源码）：
  `PATH=/tmp/gccwrap:$PATH CPATH=/opt/homebrew/opt/openssl/include LIBRARY_PATH=/opt/homebrew/opt/openssl/lib bash build.sh <gen> <file_bytes>`。

## 7. 关键路径速查

- 任务/计划：`docs/M4-PLUGIN-DELIVERY-PLAN.md`、`docs/ACCELERATOR-ABI-20H392.md`、
  `docs/METAL-PLUGIN-COMPAT-20H392.md`、`docs/M2-CLEAN-QUALIFICATION.md`、
  `PLAN-METAL-16K.md`、`HANDOFF-ORIG-DISPLAY-MIGRATION.md`（P33 根还有
  `HANDOFF-16K-P33.md`、`PLAN-METAL-16K.md`）。
- 当前序列：`patches/xnu/series` 498 项（0625–0640；含临时 0637–0640 亮度诊断；
  `0699` 已移除）。
- 旧参考：`../metal-16k-20261230/github-20H392/src/kebab-ios16/`（0068/0071/0072、tools、
  host-tests、PLAN.md、build-records）；旧 P33 构建树脚本：
  `../out/kebab/ios-16.7.16-20H392/kebab/tree/scripts/`（`make-gpu-addon.py`、
  `add-gpu-plugin-data.py`、`make-owner-trust-bundle.py`、`trust-append-module.py`、
  `build-adreno-metal-plugin.py`）。
- 预构建插件：`../metal-16k-20261230/github-20H392/artifacts/NativeAdrenoMetal.bundle/`；
  iOS16 源码：`../metal-16k-20261230/github-20H392/src/NativeMetal-a650-ios16/`。
- 离线 M4 产物：`../maintenance/t12-a650-m4prep/`。
- 候选镜像与日志：`../maintenance/t12-a650-origdisp*/`；当前 `origdisp30dvals/`。
- 设备当前日志：`../maintenance/t12-a650-origdisp30dvals/{live.log,cc.log,slider.log}`。

## 7.1 2026-12-31 12:40 进展（Codex 环境阻塞后，lead 继续阶段 1）

- Codex CLI `0.169.0` 会话 `01a2c973-a2bc-73a1-8b23-77600092e8fb` 在本机启动后因缺少
  `/opt/homebrew/Caskroom/codex/0.169.0/bin/codex-code-mode-host` 无法执行命令，未修改任何
  文件/设备；随后由 lead 继续完成下述阶段 1 工作。
- **P33 默认关闭移植**（已构建，未 staging/未刷 Preboot/未改 owner trust/未发布 accelerator）：
  - `0641-kebab-m4-gpu-overlay-preboot.patch`：移植旧 0072 overlay/staging：
    新文件 `bsd/dev/kebab_gpu_overlay.c`、`_format.h`，`kebab_ufs_boot_b_read`，
    `kern_exec.c` 的 `kebab_gpu_overlay_prepare()`，mode 6 的 `kebab_gpu_overlay_stage()`
    （仅在 `/chosen/hios-gpu-overlay-stage` + `/chosen/hios-gpu-overlay` 存在时动作），
    `OVERLAY?` 只读报告。无 DT 属性时只打印 `KEBAB GPU OVERLAY: no manifest in the device
    tree, nothing mounted`，不挂载/不写。
  - `0642-kebab-m4-trust-report.patch`：移植 0071 `TRUST?` 外部 trustcache 模块报告
    （`kern_trustcache.c` + P33 USB 命令 ID 75）。
  - `0643-kebab-m4-native-sandbox-grant.patch`：移植参考
    `UniXNU-main/patches/xnu/zzw-native-adreno-sandbox-grant.patch` 的
    `NativeSandboxGrantProcess`（仅对显式设置该属性的服务、按进程名放行其 user client；
    默认不影响任何服务）。
  - `package/GpuPowerProbe.cpp`：加入 `/chosen/hios-gpu-metal` DT 开关（等价旧 0068 开关语义，
    但接 P33 现有 Adreno650/AGX 的 `publishMetal` 与 `sheng-gpu-power` M3 链，而不是旧
    `KebabNoAccelerator.cpp`）：
    - 缺省/0：完全保持当前默认关闭（`gpuPowerMode()==0`、`gpuMetalEnabled()==false`）；
    - 1：运行 M3 电源链（mode 9），不发布插件名；
    - 2：运行 M3 电源链并在成功后 `publishMetal()`（`MetalPluginName=NativeAdrenoMetal`、
      `MetalPluginClassName=NativeAdrenoMetalDevice`、`NativeSandboxGrantProcess=backboardd`）。
    - 旧 0068 的 `KebabNoAccelerator`/`ACCEL?` open 计数未移植：P33 已有 Adreno650
      `AGXAccelerator` 与 `GpuPowerProbe` metal rows，旧类会与新类重复；需要 open 计数时再按
      旧 `KebabGpuAccelOpens.h` 接入。
- **构建**（默认关闭，series 501 项，含 0632–0643）：
  - raw kernel `f6daddb92b7761712725da071a403b7b33762c4121d94f21545a72c1db0e5ba1`
  - adapted kernel `3a4d3c2957fd7b1fb0c4878f17f9c70dd0c6bc76876fe7c95ef1418241f64565`
- **离线 M4 产物**（`../maintenance/t12-a650-m4-stage1/`，未 staging/未刷写）：
  - staging ADT `1590d996…`（`hios-gpu-overlay` + `hios-gpu-overlay-stage` + `hios-gpu-metal=0`）
  - normal-metal0 ADT `0006da58…`（`hios-gpu-overlay` + `hios-gpu-metal=0`）
  - normal-metal2 ADT `80161ba7…`（`hios-gpu-overlay` + `hios-gpu-metal=2`）
  - owner trust 3 模块 `e5fe8b99…`（原 Apple 2 模块不变）
  - staging 基础 boot img `aa45542d…`；加 tail blob `dbb49a48…`（79,056,896 B < 96 MiB，
    blob at `0x4800000`，sha `469a0e4b…`）
  - normal-metal0 boot img `00ed3a46…`；normal-metal2 boot img `060ba791…`
  - 工具：`mk-arg-boot.py` 增加 `--trustcache`（diff 见
    `patches/hosts/mk-arg-boot-trustcache.patch`）；ADT chosen 注入用参考
    `tools/kebab-adt-chosen.py`；boot tail 用参考 `tools/kebab-boot-tail.py`。
- **默认关闭实机验证**（`origdisp30dvals` 长时 panic 后恢复现场）：
  - 现象：`origdisp30dvals` 在约 4.4 小时运行后（watchdog `polls=16020 beats=1604`）进入
    panic，FWLOG 环只保留正常 swap/watchdog 到 panic console 启动，panic 原因未保留；设备
    随后进入 fastboot（无串口），已知历史相似 userspace watchdog panic（约 2012 秒）但无法
    归因本次；不声称长期稳定。
  - 恢复：刷 `boot_b` 的 `t12-a650-m4-defaultoff`（仅 boot_b；ADT 为原 `a650-gmu-test`、
    trustcache 为原 2 模块 `eb1475f6…`、无 DT overlay/metal 属性）：
    - boot img `b74364396d3a123a5ec74aad88547181c5cfb70e1f61000e078edf99b2d0514e`
    - 启动日志：`KEBAB GPU OVERLAY: no manifest in the device tree, nothing mounted`；
      `OVERLAY?` 报告 no manifest；`TRUST?` 报告 base 2 模块 static loaded（module 0
      2760 entries、module 1 61 entries、control absent）；自动 DCS/背光发布正常；
      `UI?` SpringBoard `state=2 checkin-completed=1`，backboardd pid=56/aggregated 存活；
      boot 后 ~4 分钟无 panic。
  - 未写入 Preboot、未改 trust owner 模块、未发布 accelerator/插件；当前设备运行
    `t12-a650-m4-defaultoff`。

## 8. 交接状态

- [x] 显示可见 + 触摸正常（用户实机确认；当前 `origdisp30dvals` 运行中）
- [x] 亮度根因/滑块路径已定位；亮度按用户要求暂缓
- [x] M4 离线准备（owner trust 3 模块、overlay gen1、host test 588/589+591/591）
- [ ] M4 路线/Preboot/trust/accelerator 发布授权（用户尚未确认）
- [x] 0072/0071 移植、NativeSandboxGrant、P33 DT `hios-gpu-metal` 开关、boot-tail/DT/`mk-arg-boot --trustcache`（默认关闭，构建/离线/默认关闭实机验证；旧 0068 open 计数未移植）
- [ ] M4 受控实机验证（需用户明确授权 Preboot staging/owner trust/accelerator 发布）

> 交接原则：先保持当前可用的显示/触摸现场与三卷/Preboot/Data 可恢复；GPU 优先，但在
> 未获 Preboot/trust/发布授权前只做离线/默认关闭移植与文档。
