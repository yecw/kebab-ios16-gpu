# 20H392 原版 `IOAcceleratorES` ABI 与 staged AGXAccelerator 实机探针

日期：2026-12-30（Asia/Shanghai）。对象：kebab / SM8250 / 16 KiB XNU 8796.141.3 /
iOS 16.7.16 20H392。记录内容：在**原版显示栈已迁移**的 `orig-display-migration` 上，
从预链接的 20H392 `IOGPUFamily` 实测并核对 `IOAcceleratorES` ABI，再以
`NativeAdrenoAccelerator.cpp` 编译 staged `AGXAccelerator` 并在实机构造一个**未发布**
对象。不是 Metal/桌面加速资格，不发布服务、不执行 GPU 命令。

## 1. 结论

- 20H392 原版 `IOAcceleratorES` 为 **136 字节、168 项 vtable** 的 `IOService` 子类，
  相对 `IOService` 仅覆写 `[0,1,7]`（析构函数与 `getMetaClass`），无 operational override。
  与 iOS 17 参考的 136/168 形状一致，但地址/元数据必须按本机实测固定。
- 原版 `IOGPU` 实测为 **704 字节**（不是旧参考的 736），`super=IOAcceleratorES`；
  `IOGPUDeviceUserClient` 实测 304 字节。后续若发布原版 `IOGPU` provider，必须按
  704 重新审计，不能套用 736 的表。
- staged `AGXAccelerator` 已按 20H392 ABI 绑定并在实机构造成功：
  `postModLoad=0x0`、`instance_size=136`、`init=1`、`parentMatch=1`、`superMatch=1`、
  `instances=1`，对象未 attach/未 register（unpublished），随后释放；无 panic，
  显示/UI 回归仍正常。
- 仍未做：accelerator 的 attach/register/属性发布；Metal 插件用户态 bundle；
  原版 IOGPU provider；A650 BO 导入原版 IOSurface；Metal 发现/执行；M4 授权。

## 2. 实机运行类 ABI（`origdisp15abi2` / `origdisp16agx`）

日志：`maintenance/t12-a650-origdisp16agx/live.log`（`origdisp15abi2/live.log` 同样）。
预链接 20H392 组件加载后（`load IOSurface/IOMobileGraphicsFamily/IOGPUFamily=0x0`）：

| 类 | 元类地址（runtime） | size | super | 实例 |
| --- | --- | --- | --- | --- |
| `IOAcceleratorES` | `0xfffffe000adee448` | 136 | `IOService` (`0xfffffe0006e97468`, 136) | 0 |
| `IOGPU` | `0xfffffe000adee470` | **704** | `IOAcceleratorES` (136) | 0 |
| `IOAccelerator` | absent | - | - | - |
| `IOGPUDeviceUserClient` | `0xfffffe000adedfc0` | 304 | 216 | 0 |
| `IOSurfaceRoot` | `0xfffffe000ac566a0` | 1136 | `IOService` (136) | 1 |
| `IOMobileFramebuffer` | `0xfffffe000ac78fd8` | 144 | `IOService` (136) | 1 |
| `IOMobileFramebufferLegacy` | `0xfffffe000ac7d540` | 5728 | `IOMobileFramebuffer` (144) | 1 |
| `AppleM2ScalerCSCDriver` | `0xfffffe000ac741e8` | 1792 | `IOService` (136) | 0 |

说明：`AppleM2ScalerCSCDriver` 已预链接但实例数为 0；当前全帧 CPU GOP 呈现不依赖
scaler 实例，后续 scaler 决策（原版 provider 实例或明确 `MaxNumLayers=1`）仍需记录。

## 3. `IOAcceleratorES` ABI 推导（built prelinked kernel）

- 输入：`out-gpu/.../kernel/kernel.macho`（raw sha256
  `02f8cab2d266410ae9e18d4e4776220bb2a77f687b4b6acdfc1e405a55c15263`，候选
  `origdisp16agx`；预链接地址与 `origdisp15abi2` 相同）及 `kernel.json`。
- 方法：运行期 `OSMetaClass::getMetaClassWithName("IOAcceleratorES")` 取得真实元类地址；
  在 `IOGPUFamily` 的 `__TEXT_EXEC` 中定位 `getMetaClass`（ADRP+ADD 到 meta，RET）；
  在 `__PLK_DATA_CONST` 查找指向 getter 的 vtable，按地址点对齐验证 168 项与尾部 24 字节零；
  与 `IOService` 地址点逐项比较；再在 `__PLK_TEXT_EXEC` 定位构造/析构链和 GOT 导入。
- 结果（完整机器可读记录：`scripts/data/ioaccelerator-base-abi-20H392.json`）：
  - metaclass `0xfffffe000adee448`；vtable 地址点 `0xfffffe000a201e78`；168 项；
    与 `IOService`（`0xfffffe000644f028`+16）差异恰为 `[0,1,7]`；尾部 24B 零；
  - `v[0]`（non-deleting destructor thunk）= `0xfffffe0009d7d26c` → B
    `0xfffffe0009d88514` → GOT `0xfffffe000a1fda10` → 原版 `IOService::D2` `0xfffffe0006b9e694`；
  - `v[1]`（complete destructor）= `0xfffffe0009d7d270`；
  - `v[7]`（`getMetaClass`）= `0xfffffe0009d7d2b4`；
  - 两个相同 constructor alias：`0xfffffe0009d7d228`、`0xfffffe0009d7d248`，均经
    `0xfffffe0009d88508` → GOT `0xfffffe000a1fda08` → 原版 `IOService::C2`
    `0xfffffe0006b9e654`，随后写入 vptr `0xfffffe000a201e78`；
  - `original_iogpu_text_sha256` =
    `34aea2cba7f617ae031c37411027b34380c68bbe1e1a17d6abbf3bbabcc777cf`，与
    `metal-16k-20261230/receipts/20H392-target.json` 记录的 20H392 IOGPUFamily
    `text_exec` 一致。

参考方法：`metal-16k-20261230/scripts/audit-target-accelerator-base.py`（旧 4K/其它 OS
的元类运行时证据 + vtable 审计）与 `UniXNU-main/scripts/build-adreno740-accelerator.py`
（staged 构造与 `__mod_init_func` 剥离）；本文件的地址与 size 全部来自本机 20H392
预链接二进制和实机探针，不套用旧表。

## 4. 构建与 staged 链路

- ABI 头：`drivers/AdrenoMetal/OriginalAcceleratorABI.h`（136 字节 `IOService` 子类声明，
  `static_assert` 136）。
- `scripts/build-gpu-pipa-16k.py`：
  - 正常编译 A650 probe 归档后，额外编译 `drivers/Adreno650/NativeAdrenoAccelerator.cpp`；
  - 用 `scripts/data/ioaccelerator-base-abi-20H392.json` 绑定 `IOAcceleratorES` 的
    C2/D2/gMetaClass 到上述原版地址；
  - `llvm-objcopy --remove-section=__DATA,__mod_init_func --globalize-symbol=__GLOBAL__sub_I_NativeAdrenoAccelerator.cpp`
    生成 late object，加入 `libAdreno740.a`（不在 boot 自动初始化）；
  - 记录 `build/adreno740/accelerator-build-report.json`（ABI/source/late object sha256）。
- `package/KebabGopDisplay.cpp`：在 `NativeLegacyDisplay` 启动后先打印 20H392 类 ABI；
  仅当运行期 `IOAcceleratorES` 元类地址仍等于 `0xfffffe000adee448` 时才调用
  `preModLoad` → `native_adreno_accelerator_static_init()` → `postModLoad` → 构造一个
  对象并检查 `metaCast`/父类/大小，**不 attach、不 register**，随后 `release()`；地址
  不符则拒绝 staged init，避免对错地址调用原版构造函数。

## 5. 实机探针结果（`origdisp16agx`）

候选：`maintenance/t12-a650-origdisp16agx/boot-t12-a650-origdisp16agx.img`
（boot img sha256 `2b506a3e…`；adapted `91384873…`；raw `02f8cab2…`）。
`maintenance/t12-a650-origdisp16agx/live.log`：

```
KEBAB GOPDISP ABI: IOAcceleratorES meta=0xfffffe000adee448 size=136 super=0xfffffe0006e97468 super_size=136 instances=0
KEBAB GOPDISP ABI: IOGPU meta=0xfffffe000adee470 size=704 super=0xfffffe000adee448 super_size=136 instances=0
KEBAB GOPDISP ABI: IOAccelerator absent
...
KEBAB AGXPROBE: parent=0xfffffe000adee448 size=136 expected=136
KEBAB AGXPROBE: postModLoad=0x0 instance_size=136
KEBAB AGXPROBE: obj=0xfffffe1302134a40 vptr=0xfffffe00064a1f00 init=1 superMatch=1 parentMatch=1 instances=1
KEBAB AGXPROBE: unpublished (no provider/plane); releasing object
```

回归：`t=130s` swaps=21/retire=21，frames #14–#16 全屏 UI 内容（2.56M/2.59M 非黑像素，
bbox 0,0–1079,2399），5 blank；clients=7；无 panic/无 reject；watchdog 正常。

## 6. 边界与下一步

- **已证明**：20H392 `IOAcceleratorES` 形状与元数据；staged `AGXAccelerator` 的类注册、
  `init()`、父类匹配和未发布对象生命周期可在 16K kebab 真机执行，未破坏显示/UI。
- **未证明**：服务发布、attach、MetalPluginName 读取、插件加载、Metal 设备、GPU 提交、
  A650 BO 导入、桌面上 GPU 合成。`AGXAccelerator` 对象 `vptr=0xfffffe00064a1f00` 位于
  本机原生内核文本（不是原版 Apple accelerator）。
- **下一步**：
  1. 原版 `IOGPU` 704 字节 ABI 审计（构造/析构/vtable/必要回调）；决定是否发布原版
     IOGPU provider 或仅发布 staged accelerator。
  2. 确认 20H392 用户态 Metal 插件路线：当前 P33 rootfs/参考没有 iOS 16.7 的
     `NativeAdrenoMetal.bundle` 安装与信任配置；未满足前不应把 accelerator 发布进桌面，
     避免 CoreAnimation/Metal 对缺失插件做出不可控行为。
  3. 在获得 M4 组合实机验证授权与插件方案后，再做 attach/register/properties 的受控
     验证；随后 A650 对原版 IOSurface 的 GPU BO 导入与显示 fence。
  4. 保留真实 MACF/ACL/Sandbox/owner/watchdog；禁止 PAS13/`PIPAGPU`；不得把未发布对象
     探针或类注册写成 Metal 进度。

## 8. 后续整理与 20H392 Metal 插件候选（2026-12-30 20:4x）

- 上述类 ABI / AGX 构造探针已改为启动参数 `kebab-m3-probe` 门控（默认关闭）；
  `origdisp17m2final` 干净候选不触发类注册/对象构造，M2 正常启动不受影响。staged
  `NativeAdrenoAccelerator.late.o` 仍链接在 `libAdreno740.a`，只有显式调用
  `native_adreno_accelerator_static_init()` 才会注册类。
- 参考树存在已构建的 iOS16 A650 插件：
  `metal-16k-20261230/github-20H392/artifacts/NativeAdrenoMetal.bundle`
  （arm64, LC_BUILD_VERSION platform 2 / minos 16.0；二进制 sha256
  `261c13740007392a237fd3690d9703dd4d1e328aa7bca768fd656a995fe42832`；
  `gpu-build.json`: target `ios16-arm64`, chip `0x06050002`, native_metal_head
  `a62c1f8b…`; Info.plist `NSPrincipalClass=NativeAdrenoMetalDevice`）。
- 该 bundle **尚未接入 P33**，阻塞点：
  1. P33 `rootfs/` 仅含 `launchd` 与 README，没有 `NativeAdrenoMetal.bundle` 的安装/挂载物；
     参考中的 `gpu-addon=1` boot addon mount、`adrenoprobed`/launchd job 和 owner trust
     链未在 P33 建立；修改 rootfs/信任属于新一层集成与授权，不应在未验证前直接做。
  2. P33 `Adreno650` 用户态接口仍是旧 ABI（`NativeAdrenoABI.h`/`NativeAdrenoUserClient`），
     与 NativeMetal v2 所需的 ABI v2（如 SubmitManifest/GetSurfaceGen 等，此前 M3 记录）
     不一致；发布 accelerator 后，插件可能因 selector/ABI 不匹配而无法创建设备。
  3. 因此当前只保留“未发布对象构造”证据；在 M4 授权、ABI v2/插件安装与 trust 方案明确前，
     不 attach/register、不把插件装入桌面。
- M4 交付/trust 方案与授权清单见 `docs/M4-PLUGIN-DELIVERY-PLAN.md`。离线兼容性审计已单列：`docs/METAL-PLUGIN-COMPAT-20H392.md`（P33 驱动 transport/
  ABI v2/BO_IMPORT/Submit 回退与插件契约对照；插件交付/信任仍为阻塞）。下一步需要
  M4 组合授权与 rootfs/addon/trust 方案，再完成 IOGPU 704 ABI/provider 审计与 A650
  BO 导入。

## 7. 附：20H392 原版 `IOGPU` 704 字节类形状（初步）

- vtable 地址点 `0xfffffe000a202468`，**214 项**（基类 168 + 46 项扩展；尾部 24B 零）。
- 相对 `IOAcceleratorES` 的前 168 项在 `[0,1,7,14,81,82,86,87,111,141]` 不同：
  `[7]` 为 `getMetaClass`（`0xfffffe0009d7d370`）；`[0]/[1]` 是两个 `brk #1` 桩
  （`0xfffffe0009d7d368`/`0xfffffe0009d7d36c`）——`IOGPU` 未覆盖 non-deleting destructor，
  不能把 `IOAcceleratorES` 的析构绑定套到它上面。
- 可见 constructor 在 `0xfffffe0009d7d344`：调用经 GOT `0xfffffe000a1fda08` 的
  `IOService::C2`，写入 vptr `0xfffffe000a202468`。`IOGPU` 实例大小 704。
- 这仅是类形状记录，**未构造/发布 IOGPU 对象**；任何原版 IOGPU provider 探针需先解决
  704 字节字段与析构/生命周期，且仍不得在插件/授权缺失时进入桌面。
