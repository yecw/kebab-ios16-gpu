# A650 离线复核与 PR #12 评审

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
