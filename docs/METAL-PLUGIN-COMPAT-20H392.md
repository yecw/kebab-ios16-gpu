# 20H392 预构建 Metal 插件与 P33 Adreno650 驱动兼容性审计

日期：2026-12-30（Asia/Shanghai）。对象：kebab / SM8250 / 16 KiB XNU 8796.141.3 /
iOS 16.7.16 20H392。本文只做**离线兼容性审计**：没有安装插件、没有发布 accelerator、
没有修改 rootfs/Data/trustcache，也不构成 M4 资格。

## 1. 结论

P33 `Adreno650` 内核驱动的用户态 ABI/传输层与参考树中的 iOS16 `NativeAdrenoMetal.bundle`
**大概率兼容**（ABI version 2、tunnel/mailbox、BO import、Submit 回退路径均对得上）；
当前 M4 的主要阻塞不是驱动方法表，而是：

1. **插件交付与信任链**：P33 没有 `/private/var/ngpu/addons` + `gpu-addon=1` 的只读
   addon overlay、`adrenoprobed`/launchd job，也没有包含插件 cdhash 的 trustcache；
   参考实现依赖修改 Data seed / 独立 addon，并需要新的授权设计。
2. **accelerator 发布**：当前只有默认关闭的未发布对象探针；没有 attach/register/
   `MetalPluginName` 发布与 M4 组合验证授权。
3. **ABI 细节未实测**：P33 只有方法 1–18；插件优先尝试 19/20/21，预期回退到方法 5
   `Submit`，但没有在真机/插件运行中验证；`GET_SURFACE_GEN`、状态页、BO_IMPORT 等
   路径也需实机核对。
4. **原版 IOGPU/GPU 发现链**：原版 `IOGPU` 704 字节类尚未构造/provider 化；accelerator
   当前只在探针中构造过。

## 2. 参考插件产物

路径：`metal-16k-20261230/github-20H392/artifacts/NativeAdrenoMetal.bundle/`

- 可执行文件 `NativeAdrenoMetal`：Mach-O 64-bit bundle arm64，platform 2 (iOS)，
  minos 16.0；sha256
  `261c13740007392a237fd3690d9703dd4d1e328aa7bca768fd656a995fe42832`；
  CDHash `0abd6e00c8b1ea63727ed54c84674244215653f2`；adhoc 签名。
- Info.plist：`CFBundleIdentifier=org.blu-sharky.NativeAdrenoMetal`，
  `CFBundlePackageType=BNDL`，`NSPrincipalClass=NativeAdrenoMetalDevice`。
- `gpu-build.json`：target `ios16-arm64`，chip `0x06050002`，Mesa commit `85fda3b3…`，
  native_metal_head `a62c1f8b…`，pac=false。
- 信任元数据：`artifacts/trust.json`（cdhash 同上）、`codesign.txt`、`otool.txt`。
- 构建脚本：`src/NativeMetal-a650-ios16/tools/build_ios16_a650_bundle.py`。
- 当前 P33 `rootfs/` 只有早期静态 `launchd` 与 README；没有该 bundle 的安装物，也没有
  `gpu-addon`/`adrenoprobed` 机制。

## 3. P33 驱动与插件契约对照

| 契约 | 插件（NativeMetal v2） | P33 `Adreno650` 驱动 | 判断 |
| --- | --- | --- | --- |
| 用户态 ABI 版本 | 要求 `NativeAdrenoAbiVersion == 2`（`lib.rs`） | `NativeAdrenoABI.h`：`NativeAdrenoAbiVersion = 2` | 一致 |
| Accelerator open type | `IOServiceOpen(..., 0x4147)` | `NativeAdrenoPluginOpenType = 0x4147` | 一致 |
| Tunnel 传输 | 探测 selector 0..255，`{0x4e544e4c, 0xffffffff}` probe；任一 admitted selector 可承载方法 | `AGXDeviceUserClient::externalMethod` 识别 `NativeAdrenoTunnelMagic=0x4e544e4c`，probe `0xffffffff` 返回 success，支持任意 selector | 一致 |
| Mailbox 回退 | 若没有 selector 被 sandbox 允许，映射 `0xC0DE` 页，magic `'MAIL'` | `NativeAdrenoMailboxType=0xC0DE`，`NativeAdrenoMailboxMagic=0x4d41494c` | 一致 |
| 方法 1–18 | Query、GetDeviceInfo、BO alloc/import/map/cpu map/free、Submit、WaitFence、GetTimestamp、GetStatus、Metadata、Queue、SetPriority、Note | 全部在 `AGXDeviceUserClient` 方法表与 `NativeAdrenoUserClient::dispatch` 中 | 一致 |
| 方法 19/20/21 | 优先 `SubmitManifest`(19)/`SubmitManifestFlex`(21)，`GetSurfaceGen`（视 flags） | 未实现 19–21；无 `SUBMIT_MANIFEST*` flags | 预期回退到方法 5 `Submit`；**未实机验证** |
| Query flags | 检查 `SUBMIT_MANIFEST`、`SUBMIT_MANIFEST_FLEX`、`STATUS_PAGE` 等位；缺省时走非 manifest/无状态页路径 | 返回 `HostImport` + 可选 `OwnedCoherent`/`MemoryPressure`；不返回 manifest/status 位 | 预期触发插件 fallback；**未实机验证** |
| 状态页 | 仅当 `STATUS_PAGE` flag 存在时映射 `0x53544154` | 未实现状态页 | 预期走 GET_STATUS 轮询路径 |
| BO_IMPORT | `NativeAdrenoAbiBoImport {address, bytes}`（IOSurface 地址） | `NativeAdrenoUserClient::importBo` 已实现（`NativeAdrenoMemory::importTask`），含 import 诊断计数 | 方法存在；**真实 IOSurface/多段导入未实机验证** |
| 芯片识别 | 支持 `0x0605_0002` (A650)、A740、A750 | 板级/GPU 配置应报告 A650 `0x06050002` | 代码一致；实机值待发布时确认 |
| 签名/信任 | adhoc，cdhash `0abd6e00…` | P33 静态 trustcache 不包含插件；P33 无 addon trust 注入 | **阻塞** |
| 插件安装位置 | 期望在 `/System/Library/Extensions` 经 addon overlay 可见（或参考 `gpu-addon` 路径） | SystemOS 为原版 RO 卷；P33 无 addon mount | **阻塞** |

参考证据：
- `metal-16k-20261230/github-20H392/src/NativeMetal-a650-ios16/rust/backend-xnu-adreno/src/transport.rs:300-400`
- 同目录 `lib.rs:614-660`、`lib.rs:3480-3610`（Submit 回退）
- 同目录 `schema/rust/src/resource.rs:4-10`（A650 chip id）
- P33 `drivers/Adreno650/NativeAdrenoPublish.cpp:52-64, 970-1030`
- P33 `drivers/Adreno650/NativeAdrenoUserClient.cpp:217-224, 286-320`
- 参考 addon/trust 脚本（旧 20H392 out 树）：
  `scripts/make-gpu-addon.py`、`scripts/add-gpu-plugin-data.py`、
  `scripts/build-adreno-metal-plugin.py`、`github-20H392/artifacts/trust.json`。

## 4. 若要做 M4 实机验证，需先补齐的最小步骤

1. **用户决定/授权**：是否允许在保留三卷 userdata、Preboot/加密 Data 的前提下，
   引入插件 addon 安装路径（可能是独立只读 addon 或受控 Data 目录）以及对应 trust 条目；
   以及一次 M4 组合实机验证授权。
2. **插件交付方案**：
   - 方案 A（参考 sheng/pipa）：移植 kernel `gpu-addon` 挂载与 Data seed 安装机制；体量大，
     且涉及 Data seed/信任。
   - 方案 B（更小改动，待参考核对）：把插件放入现有可写受控位置并让 IOGPU 发现路径加载；
     需要确认原版 Metal 发现是否只认 `/System/Library/Extensions` 或可配置路径，目前没有
     证据，不能自创。
3. **信任**：把插件 cdhash `0abd6e00…` 纳入 DarwinBoot/trustcache 方案（参考
   `trust.json`/`add-gpu-plugin-data.py`），不得放宽 AMFI/CS/MACF。
4. **驱动侧**：在受控条件下增加 accelerator 发布开关（attach/register + `MetalPluginName`
   / `NativeSandboxGrantProcess` 等属性，参考 `GpuProbe.cpp` mode 12 与 `PublishMetal`），
   仅用于 M4 验证；默认关闭。
5. **实测项目**：QUERY/GET_DEVICE_INFO/BO_IMPORT/BO_MAP/SUBMIT/WAIT_FENCE、方法 19–21
   回退、Sandbox/selector 探测、Metal 发现、真实 IOSurface 导入、像素与桌面稳定性；
   保留失败原样记录，不以服务注册/进程存活代替功能验收。

在完成 1–3 之前，继续保留“未发布 AGXAccelerator 构造探针 + 默认关闭”的现状，不把插件
或 accelerator 放进正常桌面启动。
