# A650 离线复核与 PR #12 评审


> **SFNC 后续**：producer（r520 `SFNC`+LE u64 `SET_METADATA`）、GopFramebuffer
> `native_adreno_surface_fence` 契约与 P33 接入步骤见
> [SFNC-DISPLAY-FENCE.md](SFNC-DISPLAY-FENCE.md)；目前仍未实现，P33 为 stub。

> **2026-12-31 20:45 更新**：M4 的编译开关与 `/chosen/hios-gpu-metal` 启动入口已接入实际 16K
> 构建路径（默认关闭；受控构建需 `UNIXNU_PIPA_GPU_ACCELERATOR=1`）。下方“开关尚未接入实际构建”
> 描述的是 Codex 复核时点的基线；新构建证据与未授权边界见文末新增节。设备未刷写。


2026-12-31，kebab / SM8250 / 20H392 / XNU 8796.141.3 / 16 KiB。
在 `orig-display-migration@8d89f94` 上对齐 [UniXNU-kebab@3aa4401](https://github.com/yecw/UniXNU-kebab/tree/3aa4401ce7a5c48d317adf5975ec95b2ba1e19a2)。
[PR #12 的计划](https://github.com/yecw/kebab-ios16-gpu/blob/05512692a976093a5c1c1dc8c9daa3f96cf681ed/docs/A650-ADVANCEMENT-PLAN.md#L149-L183)适合作为验收清单。A1 有新增主机证据，A5、A6 的开关尚未接入实际构建。本文未改变手机现状。

## 交给下一位开发者

1. **先核对编译和调用入口。** [board.toml](../board.toml#L30) → [归档脚本](../scripts/build-gpu-pipa-16k.py#L35-L62) → [GpuProbe.cpp](../package/gpu-pipa/GpuProbe.cpp#L2735-L2740)。编译命令设置 `PIPA_GPU_ACCELERATOR=0`。[读取 hios-gpu-metal 的代码](../package/GpuPowerProbe.cpp#L1212-L1241)在另一文件。旧内核 `f6daddb9…` 和本轮内核都链接了 `_native_gpu_probe`，归档只有 `GpuProbe.o` 这一个 probe，均未发现 `_sheng_gpu_power_probe` 或开关字符串。单改 ADT 不能完成 A5/A6。原版 IOAcceleratorES 的 3 个绑定不能证明服务已发布。先找同时匹配 20H392、16 KiB、当前 GOP 调用路径的注册参考，见[跨板差异](GPU-M4-20H392.md#注册参考复查)。
2. **A1/A7 分开检查查询和提交。** [r517 ABI](https://github.com/ye3912/NativeMetal-a650-ios16/blob/596766fde70eb65e483600d632f29d0da8ff5fda/rust/backend-xnu-adreno/src/abi.rs#L47-L74) 的 20 是 GET_SURFACE_GEN 查询。19 和 21 才是 manifest 提交。P33 [只报告低三位](../drivers/Adreno650/NativeAdrenoUserClient.cpp#L217-L223)，不会满足 [19/21 能力判断](https://github.com/ye3912/NativeMetal-a650-ios16/blob/596766fde70eb65e483600d632f29d0da8ff5fda/rust/backend-xnu-adreno/src/lib.rs#L970-L979)。另查[方法 5 的两种请求长度](GPU-M4-20H392.md#p33-提交和-iosurface-导入复核)。主机测试没有证明设备提交或等待完成。
3. **A8 还缺显示端同步。** [r517 前端](https://github.com/ye3912/NativeMetal-a650-ios16/blob/596766fde70eb65e483600d632f29d0da8ff5fda/objc/NativeAdrenoMetalV2/NativeAdrenoMetalV2.mm#L9893-L9962) 在成功提交后对符合条件的表面报告非零围栏，忽略报告返回值。[后端](https://github.com/ye3912/NativeMetal-a650-ios16/blob/596766fde70eb65e483600d632f29d0da8ff5fda/rust/backend-xnu-adreno/src/lib.rs#L2835-L2861) 使用 SFNC 加小端 u64。本仓[方法 9](../drivers/Adreno650/NativeAdrenoUserClient.cpp#L758-L768)存储元数据，[发布路径](../drivers/Adreno650/NativeAdrenoPublish.cpp#L648-L657)做诊断。未在 Adreno650、KebabGopDisplay 或 GopFramebuffer 找到解析 SFNC 并在显示前等待的路径。需按同板参考验证表面 ID、完成围栏与同一帧像素的关系。单独 GOP 非黑也可能来自 CPU。
4. **保持实机项目为 NOT_RUN。** 未重新核验现场，未写 Preboot、trust、userdata，未触发 PAS13。Metal 枚举、真实 IOSurface 导入与释放、提交与等待、GPU 像素和桌面合成都未验证。亮屏和触摸沿用 [origdisp27hold 历史记录](M2-CLEAN-QUALIFICATION.md#L173)，不外推到新内核。

## 本轮原生构建

- [开发入口](DEVELOPMENT.md) 使用 UniXNU `0ae58170`，15 个 yecw gitlink 及子模块 HEAD、URL 已核对，refer 输入与锁文件匹配。六份内嵌目录原样移至 `archive/native`。其中固定版 GopFramebuffer 带首四帧扫描，ArmSmmu4K 的 live/program 源与内嵌版也有差异。保留设备仓的板级显示、触摸、ADT、DarwinBoot、Adreno650 和分区值。没有验证分区几何。
- 预链接显式使用 `--page-size 16384`。500 项实际输入逐项匹配 8d89f94 前 500 项的顺序和摘要。保留 0641、0642，0643 只保留历史文件，未进入清单和回放。构建树 IOUserClient.cpp 与保留系统原检查的 UniXNU-kebab 离线构建一致。
- 35 个 A650 对象。原始 kernel.macho 为 63,668,224 字节，SHA-256 为 `b480cd1da02b8f165c986860cd5d254577917c6c81c0ecd5517104ad679ba64c`。未做 watchdog 后处理或 boot 打包，不能复用旧 adapted 摘要。

## 本轮主机验证

- `python3 -B scripts/tests/orig-iosurface/run-replay-checks.py --xnu "$XNU"` 通过 500 项回放。按 [P3.2](16K-P32-20261227.md#L279-L284) 指定 transformer，GOP 和缩放检查分别拒绝 6 和 9 个无效输入。
- [overlay 主机流程](GPU-M4-20H392.md#主机权限测试)复用已构建的 ASan/UBSan 测试程序，每次在新模拟目录运行。0641 的两个源文件与 dbf35ee 对应文件相同。原 gen1 588/589，唯一失败为权限用例引用缺失的独立动态库。fixture 591/591，改用自包含主程序路径的 gen1 589/589。未修改挂载实现，未给 r517 制作交付记录。
- 按[着色器步骤](GPU-M4-20H392.md#20h392-桌面着色器)用 r514 原版工具重跑。QuartzCore 7/7 组特化通过，冷写入和热命中各 138，仍有 4 个 imageblock 布局或阶段不支持。RenderBox 47 项通过，命中此清单 0 项。三份 JSON 均与来源仓结果逐字节一致。
- [r517 上游工作流](https://github.com/ye3912/NativeMetal-a650-ios16/blob/596766fde70eb65e483600d632f29d0da8ff5fda/.github/workflows/build-ios16-a650.yml#L50-L83)配套 Mesa `85fda3b36405`。按[主机用例](GPU-16K-20261231.md#L48-L60)加 `cargo test --locked --offline --lib -p nm-shader-store`，后端 25、规划器 51、schema 4、模拟 FFI 42、着色器存储 4，合计 126 项通过。
- r517 iOS 16.0 插件严格签名检查通过。主程序 16,629,648 字节，SHA-256 为 `33a30e2d20264a4e0ca6376035c5e46e9f96df0c1dd561288b9724e2aa9e5792`。对比 r514，`xcrun nm -um` 排序后 613 行与 `xcrun otool -L` 的 10 条依赖均相同。只核对导入差异，未验证真机加载或系统信任。

## PR #12 后续验证 · 注册入口与 SFNC

基线为已推送的 `8dc31f2`。离线候选沿用原板配置、组件提交、20H392 供体和 500 项补丁。仅在隔离副本按 [alioth 的归档配置](https://github.com/FFT-infra/UniXNU-alioth/blob/e4f9243be178bb6af46feef63e8b05019cefb65b/scripts/build-adreno650.py#L98-L102)，把现有 mode 12 的编译宏设为 `PIPA_GPU_ACCELERATOR=1`。使用[开发入口](DEVELOPMENT.md)执行 `unixnu defconfig` 和 `unixnu build kernel --kernelcache`，静态预链接使用 16384 字节页。500 项补丁摘要逐项一致，构建树的 `IOUserClient.cpp` 与基线逐字节相同。

### A1 · 注册编译与调用证据

- 候选 `kernel.macho` 为 63,668,224 字节，SHA-256 为 `07ad22d1ba985282e216dc213b17bf72dfe1d42f4125769e67f9fb708b39397c`。归档日志记录 35 个 A650 对象，此外还有一个原版类符号绑定对象。绑定覆盖 20H392 `IOAcceleratorES` 的三个导入。候选存在 `MetalPluginClassName` 和 mode 12 的注册成功分支字符串。基线和候选均无 `hios-gpu-metal` 字符串。
- [mode 12](../package/gpu-pipa/GpuProbe.cpp#L2738) 编入暂存类初始化、插件属性和 `attach/registerService` 调用。现有入口只由 [0619 的维护分支](../patches/xnu-8796-kebab/0619-kebab-pipa-gpu-probe.patch#L35)引用。对新旧 `libKebabLegacyDisplay.a` 执行 `xcrun nm -A`，均没有 `_native_gpu_probe` 引用。现有 GOP 入口仅做[未发布的类构造探测](../package/KebabGopDisplay.cpp#L478)。
- 同板 [leafpmpmp 0068](https://github.com/leafpmpmp/kebab-ios16/blob/dbf35eefbc933143295faf8ba0109952942bbc65/local-changes/0068-kebab-gpu-accel.patch#L197-L210) 对应 20H392 和 16 KiB，但以没有同名类和匹配的预链接 personality 为前提，[自行定义 IOGPU](https://github.com/leafpmpmp/kebab-ios16/blob/dbf35eefbc933143295faf8ba0109952942bbc65/local-changes/0068-kebab-gpu-accel.patch#L296-L307)。本分支已[预链接原版 IOGPUFamily](../board.toml#L47-L60)，[原版 IOGPU 为 704 字节](ACCELERATOR-ABI-20H392.md#L27-L34)。因此保留现有类绑定，排除 0068 的类注册路径。
- [instantnoodlep](https://github.com/ye3912/UniXNU-instantnoodlep/blob/122276e5fd7d86f001a509c25f482c5c50ba1db5/README.md#L5-L16) 符合 20H392 和 SM8250，使用 4 KiB 页。[pipa](https://github.com/DevEslam1/UniXNU-pipa-macos27/blob/a45eb59b566925bd4a76c9619e3f85cfb310290c/package/LegacyDisplayProbe.cpp#L715-L721) 在另一条显示生命周期调用 `native_gpu_probe`，所用 [OS profile](https://github.com/DevEslam1/UniXNU-pipa-macos27/blob/a45eb59b566925bd4a76c9619e3f85cfb310290c/board.toml#L25) 是 21H461。以上资料可用于对照，缺少直接适配本分支原版 GOP 生命周期的调用实现。

### A8 · SFNC 与显示等待

- 基线和候选的 `NativeLegacyDisplay.late.o` 都把 `native_adreno_surface_fence` 解析到 `KebabGopDisplay.o`。反汇编只有 `mov w0, #0` 和 `ret`，对应 [原有 CPU 显示桥接](../package/KebabGopDisplay.cpp#L357-L362)。该入口没有把 [方法 9 保存的 BO 元数据](../drivers/Adreno650/NativeAdrenoUserClient.cpp#L758-L768)用于显示等待。
- pipa 的固定版 [GopFramebuffer](https://github.com/UniXNU/GopFramebuffer/blob/06b3fbf5d403ccf80c6b7395333945b3e47aa37a/NativeLegacyDisplay.cpp#L1799-L1818) 有按表面键查询的接口。但 [SM8250 后端](https://github.com/DevEslam1/UniXNU-pipa-macos27/blob/a45eb59b566925bd4a76c9619e3f85cfb310290c/package/PipaDisplay.cpp#L1787-L1799)忽略表面键，只返回全局 submitted/retired 和 `kFenceReadyGlobal`。随附的 [GOP 补丁](https://github.com/DevEslam1/UniXNU-pipa-macos27/blob/a45eb59b566925bd4a76c9619e3f85cfb310290c/patches/gopframebuffer/0002-gpuwrote-use-backend-fence-for-scaled-frames.patch#L5-L28)把缩放帧也交给该查询，仍未消费 SFNC。
- 官方 [Adreno740](https://github.com/UniXNU/Adreno740/blob/9bf9160945029173f2c64a688f8caed8d74927c5/NativeAdrenoPublish.cpp#L1053-L1105) 确实按表面物理页和 ring 状态跟踪围栏，[GopFramebuffer 主线](https://github.com/UniXNU/GopFramebuffer/blob/9c23b508716d5aef18e2cbc319fcb7c8c1e00444/NativeLegacyDisplay.cpp#L2076-L2101) 也提供对应查询入口。该实现来自 SM8550/A740 的内核提交跟踪，未接收 r517 的 SFNC。
- 在本轮核对的 pipa 及其固定子模块、instantnoodlep、同板 kebab、FFT-infra/Adreno650、elish-XNU/Adreno650、yecw/Adreno650 和 tb371fc 中未找到 SFNC 消费端。已有的 [r517 发送端](https://github.com/ye3912/NativeMetal-a650-ios16/blob/596766fde70eb65e483600d632f29d0da8ff5fda/rust/backend-xnu-adreno/src/lib.rs#L2835-L2862)从导入 BO 取句柄，发送 12 字节标记和围栏值。仍缺把该 BO 对应到当前 GOP 呈现的表面并按同一围栏等待的参考实现。

### PR #12 状态

| 验收项 | 结果 |
| --- | --- |
| A1 主机及构建 | mode 12 的 20H392 / 16 KiB 编译和预链接通过 |
| A5/A6 受控启动与 Metal 枚举 | 仍缺匹配的启动调用，实机 `NOT_RUN` |
| A7 真实 IOSurface 导入及提交 | 源码对照沿用前文，实机 `NOT_RUN` |
| A8 写帧与像素 | 仍缺 SFNC 消费实现，实机 `NOT_RUN` |

隔离候选仅用于离线验证。仓库驱动、生产编译开关、原版权限检查和设备现场未改动。

## 同板历史、原版 GOP 和 r520 复核

### 注册入口

- [当前 GOP 桥接](../package/KebabGopDisplay.cpp#L465-L481)源自 Perseus。当前在 `NativeLegacyDisplay::start` 成功后绑定背光，另有未发布的对象探测。检查 `orig-display-migration` 的 GOP 桥接历史，未找到发布 mode 12 的版本。
- [Perseus 的对应位置](https://github.com/likeulike/perseus-ios16-port/blob/7f65466ba220311ade6572859ec2c953add3015d/package/PerseusGopDisplay.cpp#L771-L811)确有加速器注册，受 `gpu-metal` 控制，服务挂到 display provider。它使用 [20H392 / 4 KiB / A630](https://github.com/likeulike/perseus-ios16-port/blob/7f65466ba220311ade6572859ec2c953add3015d/README.md#L5-L17) 和专用 allocator，另含本分支不采用的进程权限扩展。不能作为 16 KiB A650 mode 12 原样移植的入口。
- GFander 的 [ios16](https://github.com/GFander/UniXNU-kebab/blob/d5c9c62db752f225a288b88959d3754edc94138a/package/LegacyDisplayProbe.cpp#L475-L480)、[A650 分支](https://github.com/GFander/UniXNU-kebab/blob/0995f6ee4ed2e94f862658768db18e88d1c57311/package/LegacyDisplayProbe.cpp#L475-L480)和 [0609 集成分支](https://github.com/GFander/UniXNU-kebab/blob/86c66de44bf348036cce02af763d415db544f8e0/package/LegacyDisplayProbe.cpp#L475-L480)都从旧版 `LegacyDisplayProbe` 进入 `sheng_gpu_power_probe`。该调用与 PR #12 当前 16 KiB 归档的 `native_gpu_probe` 不同，原版 GOP 的 mode 12 启动入口仍缺参考。

### 显示等待与插件

- 同板 [0070](https://github.com/leafpmpmp/kebab-ios16/blob/dbf35eefbc933143295faf8ba0109952942bbc65/local-changes/0070-kebab-gpu-surface.patch#L125-L143)在内核提交时给可写导入记录 fence，[0086](https://github.com/leafpmpmp/kebab-ios16/blob/dbf35eefbc933143295faf8ba0109952942bbc65/local-changes/0086-kebab-scaler-wait.patch#L43-L78)在软件缩放器复制前等待。两者依赖旧的 Kebab 客户端和显示栈，未消费 SFNC。对本分支已回放的 16 KiB 构建树执行 `git apply --check`，0068、0069、0070、0086 均缺上下文或目标文件，未应用补丁。
- 上游 [r520](https://github.com/ye3912/NativeMetal-a650-ios16/commit/d78967bdd2e8ef37e849aa0f0792bc8397b97bdb)在 [方法 9 发送端](https://github.com/ye3912/NativeMetal-a650-ios16/blob/d78967bdd2e8ef37e849aa0f0792bc8397b97bdb/rust/backend-xnu-adreno/src/lib.rs#L2850-L2876)保持 SFNC 格式。提交环容量有变，[插件仍只在内核声明能力后启用环](https://github.com/ye3912/NativeMetal-a650-ios16/blob/d78967bdd2e8ef37e849aa0f0792bc8397b97bdb/rust/backend-xnu-adreno/src/lib.rs#L789-L802)，[本分支未报告这一能力](../drivers/Adreno650/NativeAdrenoUserClient.cpp#L217-L223)。r520 未新增 XNU 或 GOP 消费端。
- 按[上游构建工作流](https://github.com/ye3912/NativeMetal-a650-ios16/blob/d78967bdd2e8ef37e849aa0f0792bc8397b97bdb/.github/workflows/build-ios16-a650.yml#L50-L83)复用固定 Mesa `85fda3b36405`。离线交叉构建和严格签名检查通过，主机测试 126/126。r520 与 r517 的 10 个依赖和 613 个导入清单逐字节相同。插件主程序为 16,629,648 字节，SHA-256 为 `724096683c231c3e2b76d079a99963f60b8d96397bf5f987147c7ad0668a51a8`。

PR #12 的 A5/A6 和 A8 缺口均保留。现有候选无法用来验收原版 GOP 注册及逐表面 SFNC 等待。未生成新的刷写镜像，设备未写入。

## P33 启动材料回读

按 [P3.2 封装记录](16K-P32-20261227.md#L47-L49)和 [prelink 目录核对](16K-P32-20261227.md#L431-L435)，只读比较 `origdisp27hold` 和 `m4-defaultoff`。前者是亮屏与触摸的人工验收点，后者是随后恢复默认关闭的历史镜像。

| 项 | origdisp27hold | m4-defaultoff |
| --- | --- | --- |
| Android v2 镜像字节数 | 74,199,040 | 74,199,040 |
| 镜像 SHA-256 | `f025dc791fe7f72ab3354a9f4141f7f5ee9189520a99a2ea6640106cda56f5ea` | `b74364396d3a123a5ec74aad88547181c5cfb70e1f61000e078edf99b2d0514e` |
| FAT 内核 SHA-256 | `1fc980bd99199b446a98cae051a4a6f0b05fd1045164c5d0109b2813a6b3bf06` | `3a4d3c2957fd7b1fb0c4878f17f9c70dd0c6bc76876fe7c95ef1418241f64565` |

- 用 Mu-Silicium `a4c986f` 的 BootShim 和原打包参数重编。两份镜像的 BootShim 与重编结果逐字节一致。Android v2 中的 FD、DTB 和零填充回读一致，FD 在 `0x300000` 处的 FAT 与历史输入一致。两份 FD 的 FAT 以外区域均与 P33 `check-ro-trace` 相同。
- 两份镜像的 FAT 内核各自匹配存档的 adapted 文件。它们的 ADT 逐字节相同，均含 `/arm-io/kebab-display` 的 `display-subsystem` 属性。这份 ADT 与早期 P33 的 `check-ro-trace` 版本不同。因此后续若复用已验收的显示输入，应以两份历史镜像实际内嵌的 ADT 为准。
- 两份原始信任缓存均与 P33 基线逐字节相同，ADT 中均无 M4 overlay 或 GPU 启动属性。两份 `args` 各 606 字节，去掉参考脚本每次刷新的 UTC 字段后完全一致，均保留 `pg=15`。这个参数仍需 0619 的维护入口被调用才生效，不能当作任何实机 GPU 运行证据。
- 在两份历史镜像、501 项原始内核、500 项固定组件内核、mode 12 预链接候选共五个内核中，核对 `IOGPUFamily`、`IOMobileGraphicsFamily` 和 `IOSurface` 的预链接目录和 `__TEXT_EXEC` 内容。每个组件在五份输入中的摘要一致，并匹配 20H392 供体记录。三者的代码段一致性不能替代加速器注册或 ABI 运行验证。
- 两份历史记录都出现 `NativeLegacyDisplay start ok`，默认关闭镜像还记录了 overlay 无 manifest。此次没有取得新的设备日志或新的实机显示、触摸、GPU 验收。

## 2026-12-31 20:45 · M4 启动入口接入（离线构建，设备未刷写）

基线为 Codex 的 `00cd67c`（500 项补丁、15 个固定组件、0641/0642、排除 0643）。本轮按其
“交给下一位开发者”第 1 条，把默认关闭的 M4 入口接入实际 16K 构建路径；不改变生产 ADT、
启动参数、权限检查或设备现场。

### 改动

1. [scripts/build-gpu-pipa-16k.py](../scripts/build-gpu-pipa-16k.py)：`GpuProbe.cpp` 的编译宏改为
   `UNIXNU_PIPA_GPU_ACCELERATOR`（缺省 `0`；受控 M4 候选设 `1`）。参考
   [alioth build-adreno650.py:98–102](https://github.com/FFT-infra/UniXNU-alioth/blob/e4f9243be178bb6af46feef63e8b05019cefb65b/scripts/build-adreno650.py#L98-L102)
   与 Codex 隔离候选 `07ad22d1…`。
2. [package/gpu-pipa/GpuProbe.cpp](../package/gpu-pipa/GpuProbe.cpp)：在 `#if PIPA_GPU_ACCELERATOR`
   下读取 `/chosen/hios-gpu-metal`；值为 `2` 时选择现有 mode 12 Metal stage，缺省/0 保持
   `pg`/`pipa-gpu` 启动参数与原默认关闭行为；导出 `native_gpu_metal_available()`，供板级桥接
   判断本内核是否编入加速器代码。
3. [package/KebabGopDisplay.cpp](../package/KebabGopDisplay.cpp)：显示 start 成功后读
   `/chosen/hios-gpu-metal`；仅当值 `>=2` 且 `native_gpu_metal_available()` 为真时调用现有
   `native_gpu_probe()`。默认构建显示 `ignored; this kernel was built without accelerator code`，
   不启动 GPU 链。调用模式参考 pipa/alioth 在 `LegacyDisplayProbe` 调用 `native_gpu_probe`
   （[pipa:715–721](https://github.com/DevEslam1/UniXNU-pipa-macos27/blob/a45eb59b566925bd4a76c9619e3f85cfb310290c/package/LegacyDisplayProbe.cpp#L715-L721)、
   [alioth:1272–1273](https://github.com/FFT-infra/UniXNU-alioth/blob/8540a2638aeb768567cc25f478572b7225be0a7d/package/LegacyDisplayProbe.cpp#L1272-L1273)）
   与现有 `0619` 的 `PIPAGPU` 维护入口；`/chosen/hios-gpu-metal` 语义沿用同板
   [0068:197–210](https://github.com/leafpmpmp/kebab-ios16/blob/dbf35eefbc933143295faf8ba0109952942bbc65/local-changes/0068-kebab-gpu-accel.patch#L197-L210)。
   这是对现有 GOP 生命周期的 P33 集成适配，不是同板 GOP 原样实现；同板原版 GOP 注册参考仍缺。

### 构建证据（主仓 `4c931d9` 实际构建，附隔离副本复核）

- 主仓实际构建（`-D kebab-ios16-gpu --out out-gpu`，500 项补丁，`out-gpu` 与隔离副本均
  回放相同补丁摘要）：
  - 默认关闭（`UNIXNU_PIPA_GPU_ACCELERATOR=0`）：raw `kernel.macho` 63,619,072 B，
    SHA-256 `d721d22a8b581be98d3b2302606b9599508ef42bb3c62bd65781ffed690e3c0e`；含
    `unavailable: this kernel has no IOAccelerator`，无 `MetalPluginClassName` /
    `NativeAdrenoMetalDevice`；`GpuProbe.o` 无 `hios-gpu-metal`。
  - 受控候选（`UNIXNU_PIPA_GPU_ACCELERATOR=1`）：raw `kernel.macho` 63,619,072 B，
    SHA-256 `88b313ecd4e62796c2823bfb0b57f06fb306fe79c43098225530f3729b2f58a1`；含
    `MetalPluginClassName`、`NativeAdrenoMetalDevice`、`hios-gpu-metal` 与新的 GOP 启动日志。
  - 两份内核均链接 `_native_gpu_probe` / `_native_gpu_metal_available`；`KebabGopDisplay.o`
    引用 `_native_gpu_probe`、`_native_gpu_metal_available` 与
    `SecureDTLookupEntry/GetProperty`。
- 隔离副本 `maintenance/codex-a650-pr12-20261231/candidate`（与主仓三文件逐字节一致）复核：
  accel0 raw 63,668,224 B `37f7e54b…`、accel1 raw 63,668,224 B `9f88d516…`；静态检查同上。
- 两次 checkout 的路径/文件布局不同，使对象与原始内核的字节数和摘要不同（如 `GpuProbe.o`
  593,376 与 593,424 B、`KebabGopDisplay.o` 239,816 与 239,976 B）；不要把 raw hash 跨构建
  路径比较。同一路径重新链接也会改变原始内核摘要；上述 hash 只标识这两次本机产物。
- 主仓与隔离副本构建树 `IOUserClient.cpp` 中 `NativeSandboxGrantProcess` 出现次数均为 0
  （0643 仍排除，原 Sandbox 判定保留；内核里的该字符串来自 `GpuProbe.cpp` 的 `metal()` 属性
  设置，不代表内核支持该属性）。未做 watchdog 后处理、未打包、未生成新刷写镜像。
- 构建日志与原始内核存档在 `maintenance/codex-a650-pr12-20261231/m4-entry/`；本轮没有重新
  打包 ADT/trust/boot。

### 当前设备与未授权边界

- 当前设备仍是 12:36 刷入的旧默认关闭镜像 `t12-a650-m4-defaultoff`（boot `b7436439…`，
  raw `f6daddb9…`），不是本轮新候选；该旧镜像自 12:36 启动至 20:41 仍 UI `state=2`、
  backboardd/aggregated 存活，watchdog 心跳约 `polls=28920`、无 panic（观察窗口；不替代新候选
  资格，也不外推到长期稳定）。本轮没有刷机、串口写命令或设备写入。
- **PAS13 / `PIPAGPU` 单次授权已用完**：受控候选在 `/chosen/hios-gpu-metal=2` 时进入 mode 12，
  而 mode 12 的 GPU 硬件链包含 mode 10/11 的 ZAP/PAS13 步骤；按工作区硬限制，禁止在未获
  用户当次明确授权时触发。当前也不得据此启动 M4 实机验收。
- 权限/插件侧仍未验证：0643 未进入 500 项清单，`metal()` 设置的 `NativeSandboxGrantProcess`
  在当前内核中不改变 Sandbox 判定；插件发现、客户端打开、真实 IOSurface 导入、方法 5 回退、
  围栏完成与 A8 SFNC 显示等待仍是 `NOT_RUN`/未实现。设备现场、Preboot、owner trust 与
  Data/SystemOS 未改动。

## 2026-12-31 20:50 · 离线 M4 入口候选打包与 watchdog/存储核对（未授权、未刷写）

在主仓 `4c931d9` 的 500 项补丁构建上，完成 watchdog owner 策略映射、存储 ABI 静态核对及离线
ADT/镜像打包；均未写设备、Preboot、owner trust 或发布 accelerator。

### 内核核对

- 用 `scripts/boot123-20261029/adapt-watchdog-sandbox-policy.py` 对两份 raw 内核做 21 字节
  只读平台类映射（原可执行字节、MACF 返回与其他策略不变）：
  - 默认关闭 raw `d721d22a…` → adapted `eff9aa8fd716c53f2a80fe8163b8b0cfb2e9718cfdc134726ea1d7948968ee3a`
  - 受控候选 raw `8c359c2b64c2a2b3f43c0b69cd16b08b6d3b05fff342f1a31a6d19116a5e4352` → adapted
    `2c37bd01c0f9dd48d2b0bae6ed30e6790eb4b90febd29b798d1e82739a7b178b`（此前一轮同源
    构建 raw 曾为 `88b313ec…`；原链接摘要会随轮次变化，本包以 `8c359c2b…` 为准）。
- `audit-storage-abi.py` 对两份 adapted 内核通过：固定 20H392 存储文字段、10 个绑定、22 个
  编译桥接槽位（结果 `storage-abi-accel0.json`/`storage-abi-accel1.json`）。

### 离线 ADT 与镜像（`maintenance/t12-a650-m4-entry-20261231/`）

- 基准 ADT 取当前设备历史镜像实际内嵌的 `maintenance/a650-gmu-test/kernel.macho.adt`
  （`a12d6f7e…`，与 `t12-a650-m4-defaultoff`/`origdisp27hold` FAT 内 ADT 一致；`/chosen` 无 GPU
  属性）。owner trust 3 模块 `e5fe8b99…`；overlay gen1 blob `469a0e4b…`；base 2 模块 trust
  `eb1475f6…`。ADT 解码核对：
  - `staging.adt` `1590d996…`：`hios-gpu-overlay`（704 B `e700bf10…`）+ `hios-gpu-overlay-stage`
    （64 B `c79a662e…`）+ `hios-gpu-metal=0`。
  - `normal-metal0.adt` `0006da58…`：overlay + `hios-gpu-metal=0`。
  - `normal-metal2.adt` `80161ba7…`：overlay + `hios-gpu-metal=2`。
- 打包（`mk-arg-boot.py`；M4 用 606 B/477 B 参数与原 2/3 模块信任，均通过 FAT 回读）：
  - 默认关闭基线（accel0 adapted + 原 ADT + base trust）：boot img
    `6987eb94079feb0a2b4f5429dbdca39c6316126ca533e6830fb89c3fe1ccf739`（74,199,040 B）。
  - staging 基础镜像 `9523eb0f…`；经 `kebab-boot-tail.py` 追加 gen1 blob 得
    `staging-tail.img` `98c1514ed443ba4047e5de2c7735f15397f811f3e053c647345ce0ca0528b79a`
    （79,056,896 B < 96 MiB；base 前缀与 offset `0x4800000` 处 blob 已逐字节核对）。
  - normal-metal0 img `54302929…`；normal-metal2 img `6cb05de2…`（均 74,199,040 B，
    owner trust 3 模块；normal-metal2 的 `/chosen` 值为 `2`）。
- 完整摘要与日志在 `maintenance/t12-a650-m4-entry-20261231/summary.json` 及
  `maintenance/t12-a650-m4entry-*/`。这些是离线准备物，未生成/未刷任何新镜像到设备。

### 未授权边界与适用限制

- 本批 gen1 overlay/owner trust 对应旧预构建插件（cdhash `0abd6e00…`）；Codex 的 r514/r520
  插件不匹配 gen1 owner 记录，因此候选只用于 M4 入口/基础设施验证，不代表 r520 插件资格。
- staging 启动会在 mode 6 写 Preboot；normal-metal2 的 `/chosen/hios-gpu-metal=2` 会进入
  mode 12（包含 GPU 硬件链与 PAS13/ZAP）。**禁止在未获用户当次明确授权时刷机/启动这些候选**；
  PAS13/`PIPAGPU` 旧单次授权已用完。
- 0643 仍未纳入，原 Sandbox 判定保留；插件发现、客户端权限、真实 IOSurface 导入、方法 5 回退、
  围栏与 A8 SFNC 等待仍未验证/未实现。当前设备仍是 12:36 的旧默认关闭镜像，未改动。

## 2026-12-31 20:55 · 离线核对闭环与 r520 候选准备（均未刷写）

### 上一轮交付的独立核对

对 `maintenance/t12-a650-m4-entry-20261231/` 的 gen1 离线包执行独立 `verify_offline.py`，58/58
通过（结果 `verify.json`）：四份 boot 镜像的 Android 镜像摘要/FAT 内 kernel、ADT、trustcache
逐字节匹配；ADT `/chosen` 属性正确（defaultoff 无 GPU 属性；staging 含 gen1 manifest/stage 且
metal=0；normal-metal2 的 metal=2）；trust 模块数（base 2 / owner 3）与原 Apple 2 模块不变；
staging-tail 前缀、`0x4800000` gen1 blob、零填充与尺寸全部一致；accel0/accel1 adapted 内核
字符串与存储 ABI 审计结果一致。至此上一轮中断的离线打包任务已完整核对，无剩余离线项。

### r520 插件离线候选（取代 gen1 旧插件候选）

按 Codex 产出的 r520 插件（`maintenance/codex-a650-entry-history/r520/NativeAdrenoMetal.bundle`，
可执行 16,629,648 B，SHA-256 `72409668…`，cdhash `e7348dd77c38f5a500a88bcc0f7a29bd74a92bca`）
准备下一代离线材料，输出于 `maintenance/t12-a650-m4-entry-r520-20261231/`：

- owner trust：`trust-append-module.py` 在 base 2 模块 `eb1475f6…` 后追加 owner 模块（1 条
  cdhash `e7348dd7…`），输出 `owner-trust-r520.bundle` `4f130782…`；原 Apple 2 模块逐字节不变。
- overlay generation 2：`kebab-gpu-overlay.py --generation 2 --publish --trust-bundle-record`；
  manifest 704 B `b314084b…`、stage 64 B `f423bdd9…`、blob 3,741,097 B `79261641…`（8 entries、
  16,632,712 B 文件、publish 标记、clients=backboardd/SpringBoard，沿用 gen1 参考 clients）。
- ADT/镜像：staging `59ca4bc7…`、normal-metal0 `ddb8cf78…`、normal-metal2 `e7fb3730…`；
  staging 基础 img `55a4ff0c…`、staging-tail `1a233c1a…`（79,241,216 B < 96 MiB，blob at
  `0x4800000`）、normal-metal0 img `c96eef3d…`、normal-metal2 img `ce1fcbd1…`（均 74,199,040 B，
  owner trust r520、606/477 B 参数）。独立 `verify_r520.py` 32/32 通过（`verify.json`）。
- r520 候选沿用已通过 watchdog 映射与存储 ABI 审计的 `2c37bd01…` adapted 内核。

### 仍未授权/未验证

- 全部候选未刷写、未写 Preboot/owner trust、未触发 PAS13/`PIPAGPU`；当前设备仍为 12:36 的旧
  defaultoff 镜像（至 20:49 UI `state=2`、无 panic）。
- r520 候选的 staging 会写 Preboot，normal-metal2 会进入 mode 12（含 GPU 硬件链与 PAS13/ZAP），
  均需用户当次明确授权；0643 仍排除（原 Sandbox 判定保留），插件发现/客户端权限/真实导入/
  提交/围栏/A8 SFNC 等待仍未实机验证。r520 候选也未运行 overlay host test（格式与 r514/r512
  相同，由参考工具生成并核对记录；gen1 先前为 589/589）。

## 2026-12-31 21:15 · 实机修复 XnuPrelink 布局；M4 staging + overlay + owner trust 验证

用户授权“有必要的时候可以直接刷机”后，对主仓 500 项补丁内核做了首次实机验证。首次启动
（`t12-a650-m4entry-defaultoff`，raw `d721d22a…`）失败：FWLOG 显示 Libm/corecrypto/
CoreAnalyticsFamily/AMFI/IOSurface/IOReportFamily 等全部报 “module start pointer is outside
of kext range”，随后 panic。证据保存在 `maintenance/t12-a650-m4entry-defaultoff/panic-fwlog.txt`。

### 根因与修复

- 新 `kits/XnuPrelink@117891a` 的 `emit_prelink.py` 计算 `__PRELINK_INFO` 位置时只取
  `native['segments']`，把它放在 0x79c0000（低于追加的 `__PRELINK_TEXT`/`__PLK_TEXT_EXEC`/
  `__PRELINK_DATA`）；而 XNU 非 fileset `arm_vm_init` 把 `__PRELINK_INFO` 末尾作为
  `vm_kernel_slid_top`，导致 `ml_static_slide()` 在启动时把组件段/节地址清零，kext 全部无法通过
  `OSKext::start` 的 range 检查。旧本地 emitter 明确注释并修复过这一点（`info_va` 取
  native+new segments 的最大末尾）。
- 仓库内以 host workaround 修复（`yecw/XnuPrelink` 子模块提交因本机无 gh-proxy 推送凭据未能
  推送，主仓 keep 子模块 pin 不变）：
  - `patches/hosts/xnu-prelink-info-placement.patch`（相对子模块的补丁记录）；
  - `scripts/apply-xnu-prelink-fix.py` + `board.toml` 的 `archives` 第三步，在 prelink 前把修复
    应用到构建树 `kits/XnuPrelink/emit_prelink.py`（幂等，已存在修复则 PASS）。
- 修复后 `__PRELINK_INFO` 回到 0xadf4000（`__PRELINK_DATA` 之上）；`--page-size 16384` 保持不变。

### 实机验证（固定后）

- 默认关闭候选（raw `23465922…` → adapted `2484cd80…`，boot img
  `58a6ab193b236096dbca2e8b30a37c19f1a68c2928dce05b4a0f87d5a166883a`）刷 boot_b：
  无 kext 报错；AMFI/IOSurface/IOGPUFamily 正常；`NativeLegacyDisplay start ok`；auto DCS
  `error=0` 且 `BACKLIGHT` 正常发布；`OVERLAY?` 无 manifest；`TRUST?` 2 个 base 模块；
  `UI?` `state=2 checkin-completed=1`；`GOPDISP: swap` 正常。
- 重跑 workaround 构建：accel0 raw `0e9d5f90…` → adapted `c2b3197a…`；accel1 raw
  `40d5bc32…` → adapted `b0008484…`（均 `__PRELINK_INFO` 0xadf4000）；`audit-storage-abi.py`
  通过（10 绑定/22 槽）。
- r520 离线包（`maintenance/t12-a650-m4r520-fixed-20261231/`，修复后内核 `b0008484…`）：
  - staging-tail `af66d3901ee0e638de49922a0302ed7022e4d5e1a9e923f25bfc5d5308285146`
    （79,241,216 B）；刷入后 mode 6：`KEBAB GPU OVERLAY STAGE: generation 2, 8 entries,
    16632712 bytes of files ... WRITTEN under /private/preboot/.hios-gpu-2`，every-boot check
    `PASS (8 names listed)`，按预期 panic；panic 控制台 `FASTBOOT` 返回 fastboot。
  - normal-metal0 `ddad11002a380ff7e4b4f0e1dcdada229f5b9c18a972114d0000b590bb2232c8`：刷入后
    `KEBAB GPU OVERLAY: generation 2, 8 entries, 16632712 bytes of files: mounted`
    （check 333,325 us）；`OVERLAY?` generation 2 mounted；`TRUST?` modules 3，module 2
    engineering loaded entry `e7348dd7…`（r520 插件 cdhash）；`UI?` state=2 checkin=1；GOP
    swaps 正常。`/chosen/hios-gpu-metal=0`，`native_gpu_probe` 未调用，PAS13/`PIPAGPU` 未触发。
  - 未刷 normal-metal2（`d075c600…`，metal=2 → mode 12/PAS13），保留待用户单独明确授权。
- 当前设备运行 normal-metal0 候选（overlay gen2 + owner trust r520 已加载，metal=0）；
  **发现回归**：overlay check 耗时约 333 ms 使 auto DCS 的 vblank 检查返回 `error=5`，
  `kebab_brightness_ready=0`，`BACKLIGHT` 未发布（面板仍处于固件亮度 399，GOP swap 与 UI
  state=2 正常）。未在本次内修复；后续需把 overlay 检查与 DCS 资格时序解耦或允许 DCS 重试，
  然后再评估 M4 激活。
- 旧的 gen1 离线镜像与未修复 prelink 的 r520 镜像均不可再用于启动；仅保留作历史记录。

### 21:25 · DCS/overlay 顺序修复与最终 normal0 验证

- 上一段记录的 `DSIPROBE error=5` 回归已修：先试让 auto DCS 等 overlay 完成，
  结果 PIO 只读到 2 条且 `error=5`（更差）；改为 **DCS 先、overlay 后**：
  - `KebabFramebuffer.cpp` 导出 `kebab_display_dcs_finished()`（读
    `kebab_dsi_probe_finished`）。
  - `kebab_gpu_overlay_prepare()` 在 manifest check/mount 前等待 DCS 完成（weak 引用、最多
    500×10 ms，显示不存在时照常继续）。
  - auto DCS 触发条件保持不变（恢复 0644 初版前的 `KebabGopDisplay` 逻辑）。
  - 补丁 0644 更新为 `KebabFramebuffer.cpp` + `kebab_gpu_overlay.c`；series 501 项。
- 实机（`t12-a650-m4r520dcsb-normal0`，raw `696bc079…` → adapted `9d7ea35b…`，boot img
  `a308275880a3ca29a2650ed5e739fb33e73aa4ff3b8efc6fbe1b331e05a2d8a4`）：
  - auto DCS 先运行：`DSIPROBE result error=0 count=9 ...`，`BACKLIGHT` 正常发布；
  - 随后 `GPU OVERLAY: generation 2, 8 entries, 16632712 bytes ... mounted`；
  - `OVERLAY?` mounted generation 2；`TRUST?` modules 3（owner engineering `e7348dd7…`）；
    `UI?` state=2 checkin-completed=1；无 panic；显示/BACKLIGHT 恢复健康；
  - `/chosen/hios-gpu-metal=0`，未触发 GPU/PAS13。
- 当前设备运行上述 normal0 候选（overlay gen2 + owner trust r520，metal=0）；最新
  normal-metal2 候选已备 `maintenance/t12-a650-m4r520dcsb-normal2/`（boot
  `6b605f76…`，metal=2），**仍未刷**——mode 12 含 GPU 硬件链与 PAS13/ZAP，需用户单独明确授权。
- 关于加速器注册：GOP 启动入口已在 `4c931d9` 接入（`KebabGopDisplay` 在
  `/chosen/hios-gpu-metal>=2` 且 `native_gpu_metal_available()` 为真时调用
  `native_gpu_probe()`；受控构建 `UNIXNU_PIPA_GPU_ACCELERATOR=1`）；当前缺的是实机
  授权/验证，不是调用入口。

## 2026-12-31 23:05–23:40 · M4 mode 12 实机：GPU bring-up / accelerator 注册成功；0643 权限与 &w4a 显示问题

用户“有需要直接刷机”后，实机刷入 normal-metal2 候选（metal=2，boot
`6b605f76…`，raw `696bc079…`/adapted `9d7ea35b…`）并进一步验证 0643 权限与 r520 插件。

### 1. normal-metal2：GOP 入口与加速器注册实机通过

- 启动日志：`KEBAB GOPDISP: /chosen/hios-gpu-metal=2 requests M4 GPU path; starting
  native_gpu_probe`；`GPUARG call 1 pipa-gpu=12 parsed=1 gMode=0`（DT 把 mode 12 覆盖生效）。
- `GPUDUMP`（`maintenance/t12-a650-m4r520dcsb-normal2/query-GPUDUMP.txt`）：
  - `row[0] GPU m12 gcc=ok cc=ok smmu=ok ...`、GCC/GPUCC/GMU/HFI/GX/GPUCTX/CP ok、`PUBLISH ok`；
  - `row[21] ZAP nozap ...`（本次未进入 zap）；
  - `row[24] METAL ok: accelerator registered (IOGPUFamily loaded, class size 136), Turnip options nocb`；
  - `row[25] LIVE ...`、`row[30] SUBT n7 ...`、`row[31] GPUPARSE arg=12 parsed=1 gMode=0`。
- 系统侧：DCS error=0/`BACKLIGHT` 发布；overlay gen2 mounted；TRUST 3 模块；UI state=2；
  `IOUC AGXDeviceUserClient failed MACF` 依次出现于 backboardd、mediaserverd、FitnessWidget、
  PosterBoard、chronod、CollectionsPoste 等（加速器已发布，进程能发现并尝试打开）。
- 因原版 MACF/Sandbox 不授予自定义 GPU user client，0643 未进 501 项主线，backboardd 打开被拒；
  GPU 注册/Metal 枚举路径在源码上已闭合，但权限仍阻塞插件使用。

### 2. 0643 权限候选：backboardd 可打开，但显示端拒绝 `&w4a`

- 参考 `UniXNU-main/patches/xnu-12377/zzw-native-adreno-sandbox-grant.patch` 做离线 grant 候选：
  raw `d79781b0…` → adapted `2d95183a…`（0643 仅在候选构建期间加入 series，主仓 series 仍 501 项）；
  boot `bebd4d14…`（`maintenance/t12-a650-m4r520dcsb-normal2-grant/`）。
- 实机：backboardd 不再报 MACF（FitnessWidget/chronod 等清单外进程仍被拒）；但 display:
  - `KEBAB GOPDISP: surface rejected 1080x2400 fmt=0x26773461 pl=1 str=1088 alloc=21299200 len=21299200`
    即 8 bytes/pixel 的 `&w4a`（XR10 wide-gamut）表面，`NativeLegacyDisplay` 只接受
    `BGRA`/`&BGA`/`RGhA`；随后 `swap rejected reason=4`、`verify_swap failed` 循环。
  - 伴随大量 `IOMemoryDescriptor physical with managed page` backtrace 刷屏（非致命）；UI 无法更新。
- 参考结论：
  - `refs/AdrenoMetal/NativeBridgeMetalFrontend.mm:4518-4546`（以及 gts7 补丁）在 RenderBox 调用下
    扣留 Apple3+ family，并扣留 `supportsExtendedXR10Formats`，避免 render server 选 64-bit XR10；
  - `refs/UniXNU-pipa-macos27/drivers/PipaHakiosMetal/plugin/PipaHakiosMetalPlugin.mm:2115-2116,2240`
    默认不启用 XR10（`PIPA_METAL_XR10` 才开），不广告 BGR10A2；
  - NativeMetal V2 r520 的 `NativeMetalXR10.h` 注释称 20H392 QuartzCore backboardd 即使在
    `supportsExtendedXR10Formats=NO` 时也会编译/请求 RGB10A8_2P_XR10（551），并对 backboardd
    把 XR10 别名到 FP16；`supportsBGR10A2=YES`。
- 两个插件实验（均不改内核，只改 r520 插件，重建 overlay/owner trust）：
  1. `r520_bgr10off`（`supportsBGR10A2=NO`，cdhash `750d95c7…`，overlay gen3 staged 成功）：
     实机仍出现 `&w4a`/swap rejected；IOMemoryDescriptor 刷屏较少。证明 BGR10A2 不是唯一触发。
  2. `r520_xr10off`（`supportsBGR10A2=NO` + `NativeMetalXR10.h` 对 backboardd 关闭 XR10 别名，
     cdhash `4e0fbba9…`，`maintenance/t12-a650-m4r520-xr10off/plugin-xr10off.patch`）：
     overlay gen4 已通过 staging 写入 `/private/preboot/.hios-gpu-4`（every-boot PASS，
     `staging4-live.log`），normal2 候选 `maintenance/t12-a650-m4r520xr4-normal2/`
     （boot `2861fc38…`）已打包；**尚未实机启动**——刷写时 USB fastboot 数据端点失效。
- 当前设备状态：boot_b 为 `staging-tail4`（gen4 staging boot）；Preboot 已存在 `.hios-gpu-2`
  （r520 原插件）、`.hios-gpu-3`（bgr10off）、`.hios-gpu-4`（xr10off）。设备停在 fastboot，
  USB 控制命令可枚举但 bulk 读写超时；`ResetDevice`/`USBDeviceReEnumerate` 后协议仍无响应，
  需要物理重插 USB 或长按电源复位后再刷。待刷：`t12-a650-m4r520xr4-normal2`（XR10-off）。
- 回退/已知可用候选：`t12-a650-m4r520dcsb-normal0`（overlay gen2/TRUST 3/UI state=2/metal=0，
  boot `a3082758…`）、`t12-a650-prelinkfix-defaultoff`（`58a6ab19…`）。注意 gen3/gen4 已写入
  Preboot，回退 normal0 前需恢复 gen2 文件或直接使用默认关闭镜像（无 overlay manifest）。

## 2027-01-01 00:10 · XR10-off 插件实机失败（backboardd 需要 XR10 管线）；已恢复 normal0

- 重新刷入 XR10-off normal-metal2（overlay gen4，boot `2861fc38…`，owner trust `8f1afb7a…`，
  plugin cdhash `4e0fbba9…`）后：
  - `OVERLAY?` generation 4 mounted；`TRUST?` module 2 entry `4e0fbba9…`；GPU m12 / `METAL ok` /
    `SUBT n3`；`IOMemoryDescriptor` 刷屏仅 304 行；overlay/staging 链路均正确。
  - 但 backboardd 在启动显示管线时退出：`KEBAB RUNTIME EXIT: name=backboardd pid=56 ...
    reason=13/0x4 desc=Metal failed to build render pipeline`，随后 “Too many corpses”、
    SpringBoard 被终止，UI state=0；即关闭 NativeMetalXR10.alias 后，20H392 QuartzCore 无条件
    请求的 XR10 render pipeline 无法构建，backboardd 崩溃。**不能简单关闭 XR10。**
- 因此 NativeMetal V2 的 XR10 alias（`usesFP16`）必须保留；真正待解决的是显示端 `&w4a` 表面：
  - `surface rejected 1080x2400 fmt=0x26773461 pl=1 str=1088 alloc=21299200 len=21299200`；
  - `NativeLegacyDisplay` 的 `native_legacy_surface_bounds` 要求 `stride >= width*4`（4320），
    而 &w4a 报告 stride=1088，且 `NativeMetalXR10.h` 的 `scanout()` 要求 `pitch/8 >= width`
    （1088/8=136 < 1080），说明它不是 8bpp 线性 FP16 布局，而是 Apple 压缩 XR10 布局；
  - 旧内置 KebabFramebuffer（`0395`/`0397`）实现的 `KPF_W40A`（0x77343061，8bpp 线性
    LE BGRA16 ten-bit，sRGB 表转换）是**另一个 FourCC**，不能直接套用到 `&w4a`（0x26773461）。
- 已恢复健康基线：刷 `t12-a650-m4r520dcsb-normal0`（boot `a3082758…`，overlay gen2/metal=0）：
  `OVERLAY?` gen2 mounted、`TRUST?` 3 模块（`e7348dd7…`）、`UI?` state=2；本次启动 DCS 为
  `error=5`（间歇，BACKLIGHT 未发布；此前同镜像 error=0），UI/进程正常。设备当前运行该 normal0。
- 下一步（未做）：需在保留 XR10 alias 的前提下，让 CA 产生显示端可消费的 XR10/RGhA 布局
  （参考 `NativeMetalXR10Board.h`/`NM_V2_XR10_PANEL_LAYOUT` 的 panel opt-in，或参考 pipa/
  AdrenoMetal 前端对 render server 的能力约束），或为压缩 &w4a 找到同板参考解码路径；不要再次
  关闭 NativeMetalXR10。

## 2027-01-01 00:50（P4）· QuartzCore BGRA text-fixup + 压缩 `&BGA` stride：M4 显示帧首次被接受

按 PR #13 计划与用户“授权”，在保留 XR10 alias 的前提下完成两条参考改动，并在实机
normal-metal2（grant 候选）上验证：

### 1. Native signed-text fixup（参考 `UniXNU-main/patches/xnu/native-text-fixup.patch`）

- 新增 `patches/xnu-8796-kebab/0645-kebab-native-text-fixup.patch`（主线 series 502 项），
  从 `/chosen/text-fixups` 读取 `<file>,<offset>,<original>,<replacement>`，在签名页校验
  通过后修改指令。
- 根据 QuartzCore 20H392 `CA::WindowServer::IOMFBDisplay::framebuffer_pixel_format`
  （VM 0x1882c5320；dyld subcache `dyld_shared_cache_arm64.03` 文件偏移 0x1539320）：
  - 先试强制返回 `RGhA`（0x52476841）：实机 text-fixup 生效，但 CA 提交的是压缩的
    `&RhA`（0x26526841，stride 1088，alloc 21299200），仍被 `NativeLegacyDisplay` 拒绝。
  - 改为强制返回 `BGRA`（0x42475241）：
    `20488a52e048a872c0035fd6`（`mov w0,#0x5241; movk w0,#0x4247,lsl #16; ret`）+
    `/product/artwork-display-gamut=sRGB`（`kebab-adt-product.py` 参考）。
    实机 `text-fixup: dyld_shared_cache_arm64.03+0x1539320 (12 bytes) applied`，CA 提交
    **`&BGA`**（0x26424741，pl=1，顶层 stride 1088，alloc 10649600）。
- 记录：`patches/hosts/quartzcore-20h392-bgra-text-fixup.json`。

### 2. GopFramebuffer 压缩 `&BGA` stride 处理（参考 pipa/gts7）

- `NativeLegacyDisplay` 原先用顶层 `native_legacy_surface_stride`（&BGA 为 1088）做
  `stride>=width*4` 校验而被拒；参考
  `refs/UniXNU-pipa-macos27/drivers/GopFramebuffer/NativeLegacyDisplay.cpp` 的
  `nativeSurfaceStride`（单平面 &BGA 的真实行步长）与 `refs/gts7xlwifi` 压缩格式
  stride 回退，在 `NativeLegacyDisplay.cpp` 中为 `&BGA`（planes<=1）使用 64 字节对齐的
  4 字节 BGRA 行步长（1080→4352）。
- 以 host workaround 形式提交：`scripts/apply-gopframebuffer-bga-stride.py`（board.toml
  首 archive 步骤）+ `patches/hosts/gopframebuffer-bga-stride.patch`；子模块 pin 未改，
  构建后 revert 子模块工作文件。

### 3. 实机结果（`t12-a650-m4-bgastride-normal2`）

- kernel raw `674c1e39…` → adapted `49d9c16a…`（0645 + 0644 + prelink workaround +
  GopFramebuffer workaround；**0643 grant 仅在本次离线候选临时加入**，主线仍不含 0643）；
  boot img `457c880d577b0e9e8b829ac669300cd8945d21a285da7bda069c4146a90e7cbe`；
  ADT `normal2-textfix-bgra.adt`（gen2 overlay、metal=2、sRGB、BGRA text-fixup），
  owner trust r520 `4f130782…`，overlay gen2（r520 插件 `e7348dd7…`）。
- 串口：`text-fixup: dyld_shared_cache_arm64.03+0x1539320 (12 bytes) applied`；
  DCS error=0/BACKLIGHT 发布；overlay gen2 mounted；
  - **无 `surface rejected` / `swap rejected`**；
  - `GOPDISP: swap #1 rc=0x0 bytes=10368000`、`retire #1`，随后 #2/#3 均通过；
  - backboardd pid 56、SpringBoard pid 26、launchd 存活；`UI?` state=2 checkin=1；
  - `GPUDUMP`：`GPU m12`、`METAL ok: accelerator registered`、`row[21] ZAP nozap`；
    `LIVE sub 157/157 t1 p0`、`row[30] SUBT n157 ... mt 206699 4692MB 288ms`（GPU 持续提交）；
  - MACF 仅 FitnessWidget（未列清单）被拒，backboardd 打开成功。
- **证据层说明**：以上是实机日志与 swap/GPU 提交证据；**画面像素正确性、颜色与触摸的人工
  确认仍为 PENDING**（&BGA 行步长按 64 对齐 4352 估算，如画面偏移/条纹/颜色异常需按实际
  plane stride 或对齐再调）。不把 `UI? state=2`、swap 接受或 `METAL ok` 单独写成 Metal 完成。
- 当前设备运行此候选；回退：normal0 `a3082758…`、defaultoff `58a6ab19…`。Preboot 现有
  gen2/3/4/5。人工确认后再按 PR #13 P6/P7/P8/P9 推进。

