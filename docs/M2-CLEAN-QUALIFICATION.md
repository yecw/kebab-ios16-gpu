# M2 原版显示栈收口与干净候选（2026-12-30 20:4x）

对象：kebab / SM8250 / 16 KiB XNU 8796.141.3 / iOS 16.7.16 20H392，分支
`orig-display-migration`。本文记录 M2 显示依赖的清理、干净候选实机证据与可选项
selftest 的已知问题；不是 M4 Metal 资格。

## 1. 清理与候选

- 临时 `0699-temp-paniclog-usb.patch` 已从 `patches/xnu/series` 移除并删除；series 现
  490 项（含 `0625`–`0632`）。`scripts/apply-orig-iosurface-patches.sh` 同步到 0632。
- `0632-kebab-orig-iosurface-selftest-open-close-only.patch`：修复 0627 自测对原版
  `IOSurfaceRootUserClient` 调用 legacy `externalMethod(13)` 的问题。20H392 的
  `IOSurfaceRootUserClient` 是 `IOUserClient2022`，legacy `externalMethod` 会 panic
  （参考 `refs/UniXNU-sheng/drivers/QcomIris/kernel/VtHost.cpp:229-232`）；0632 改为只做
  `IOCoreSurfaceRoot` 名字匹配、`newUserClient` 打开与 `clientClose` 关闭。
- `package/KebabGopDisplay.cpp`：ABI/AGX 探针改由启动参数 `kebab-m3-probe` 控制
  （默认关）；状态/帧/表面/客户端 vptr 详细日志由 `kebab-gop-dbg` 控制（默认关）；默认
  仅保留生命周期和有界 first-swap/retire/client 日志。
- `drivers/GopFramebuffer/NativeLegacyDisplay.cpp`：移除 P1 帧内容扫描探针。
- 最终干净候选：`maintenance/t12-a650-origdisp17m2final/boot-t12-a650-origdisp17m2final.img`
  - boot img sha256 `00966dc3013f34bda892b1ca76fd6ffce4c0bdb2e75c999f43532faf9725aacf`
  - raw kernel `0efec8f29b9215b55dd6139cdca96a082eee6083848ab24ae4f66a71f7a2317c`
  - adapted kernel `06c58f35679a59c26515e684c73de7f408a32759defd8a5059617a4297ce4105`
  - boot args 606B（未改原有三卷/加密 Data/owner/keys 参数，无 `kebab_driver_test`）
  - 构建日志 `build-origdisp-m2clean.log`、`build-origdisp-m2selftest2.log`

## 2. 干净候选实机结果（`origdisp17m2final/live.log`）

- 显示：`NativeLegacyDisplay start ok (1080x2400 @ 0x9c000000)`，`native backlight bind ok`；
  `swap #1..#3 rc=0x0 bytes=10368000`、`retire #1..#3`。
- 客户端：`IOMFB_FDR_Loader`、`backboardd`、`aggregated`、`CollectionsPoster` 等打开原版
  `IOMobileFramebuffer` 用户客户端；未出现 `KebabSurfaceRoot` 注册日志。
- 用户态：`UI?` 最终 `KEBAB UI-SB: fixed process pid=26 ...`，
  `KEBAB SHELL: original20H392 result=0 state=2 checkin-completed=1`；
  `KEBAB UI SCREEN: result=3 ...`（健康基线同样为 2/3）。
- 稳定性：watchdog `clients=1 polls=150 beats=16 enabled=1`；无 panic、无 SB ABORT。
  （前一轮同配置 `origdisp17m2` 在约 240s 时 SpringBoard 仍处于 checkin 中，随后也到达
  `state=2`；干净候选启动到桌面比带探针镜像慢，需按最终 UI 状态判断。）
- USB capture source 2/3：`@F1` 打开均返回 `kind=5 error=95`（`origdisp17m2/capture-test.log`）。
- 原版 IOSurface 属性、全屏 UI 帧像素证据见 `docs/IOSURFACE-MIGRATION.md` 的
  `origdisp14clean` 记录；本次干净候选保留相同代码路径与呈现方式。
- 安全/卷：日志中 AKS/AES/owner/keys 路径正常，三卷 userdata 可挂载；未改 MACF/ACL/
  Sandbox/owner/watchdog，未触发 PAS13/`PIPAGPU`。

## 3. 可选 selftest 结果与已知问题

`origdisp17m2st`（同 0632 内核，启动串 602B，含 `kebab_driver_test=1`，保留 touch 参数；
日志 `maintenance/t12-a650-origdisp17m2st/live3.log`、`live4.log`）：

```
KEBAB DRIVER TEST: IOCoreSurfaceRoot name/open/close PASS (open=0x0 close=0x0)
KEBAB DRIVER TEST: IOMobileFramebuffer published class=NativeLegacyDisplay; built-in selector 8 is not applied
KEBAB DRIVER TEST: UFS requires online 4K read-only media
KEBAB DRIVER TEST: SPMI typed PON/keys/RSC PASS
KEBAB DRIVER TEST: GENI typed transport/TCM state PASS
KEBAB DRIVER TEST: keys devfs PASS
KEBAB DRIVER TEST: read-only native contracts FAIL
```

- 0627 原版自测调用 legacy `externalMethod(13)` 不安全（见上）；0632 后 surface/display
  子项 PASS。
- storage 子项 FAIL 是运行时机问题：`kebab_driver_selftest()` 在 `bsd_init` 早期执行，
  此时 UFS/4K 只读媒体尚未 online；不是 selftest 的 surface 失败。
- **未解决**：完整 selftest 运行后，启动在后续阶段进入 panic/hang 状态（`UI?` 返回
  "command 0x29 refused while panicking"）；因 0699 已移除，未取得 paniclog，尚未定位
  是 storage/SPMI/GENI/keys/display 哪个子项造成。尝试过保留/去掉 touch 启动参数两种
  组合均复现，因此不是 touch 参数导致。
- 结论：`kebab_driver_test` 保持默认关闭，**不作为 M2 正常启动/M2 门槛的一部分**；
  后续需先加回临时 paniclog 或拆分启用子项定位后再决定是否启用/修复自测。

## 4. M2 门槛对照（显示依赖）

| M2 要求 | 当前证据 | 结论 |
| --- | --- | --- |
| 单一 `IOCoreSurfaceRoot` | 原版 root 工作；`KebabSurfaceRoot` personality 移除、未注册 | 通过 |
| 原版 IOSurface/Kernel 图形栈 | 原版 IOSurface+IOMobileGraphicsFamily+IOGPUFamily 预链接；真实原版 IOSurface 1080x2400 stride 4352 alloc 10444800 | 通过 |
| 内置 surface/framebuffer 退出活跃路径 | `KebabSurface.cpp`/`KebabSoftwareScaler.cpp` 不再编译；`KebabFramebuffer.cpp` 仅保留硬件辅助，内置呈现禁用；`KebabSurfaceRoot` 不发布 | 通过（旧 framebuffer 源码仍在树中作硬件辅助） |
| 保留触控/显示/内存/安全语义 | AKS/AES/owner/keys/watchdog/三卷 userdata 路径未改；touch 参数与驱动保留；未触发新认证 | 通过（未见回归） |
| 完整预链接与实机候选 | clean prelink 通过；`origdisp17m2final` 启动、显示、SpringBoard state=2、>240s 无 panic | 通过 |
| 后段帧与 UI | `origdisp14clean`/`origdisp16agx` 帧 #14–#16 全屏 UI 2.56M/2.59M 非黑像素、bbox 0,0–1079,2399；`origdisp17m2final` 同路径显示/SpringBoard checkin | 通过（自动像素证据 + checkin；未人工目视） |
| capture source 2/3 | 返回 95，不再把内置 ID 当 compositor 帧 | 通过 |

**M2 显示依赖判定：达到干净候选门槛**（仍非 M4/Metal 完成；selftest 可选项目前不可用）。

## 5. 未完成 / 下一步

1. A650 Metal 路线：20H392 插件/ABI/addon/trust 仍未接入。参考树存在
   `metal-16k-20261230/github-20H392/artifacts/NativeAdrenoMetal.bundle`（iOS16 arm64,
   minos 16.0, binary sha256 `261c1374…`, target A650v2 `0x06050002`），但 P33 当前：
   - 没有 `NativeAdrenoMetal.bundle` 的 rootfs/addon 安装物与 `gpu-addon`/信任链；
   - P33 `Adreno650` 用户态 ABI 与 NativeMetal v2 所需 ABI v2 不一致（此前 M3 已记录）；
   - 因此未发布 accelerator、未把插件装入桌面，M4 仍需受控授权。
2. 原版 `IOGPU` 704 字节 ABI 与 provider/生命周期；当前只记录了类形状（见
   `docs/ACCELERATOR-ABI-20H392.md` 第 7 节），不能套用旧 736 参考。
3. A650 对原版 IOSurface 的 GPU BO 导入与显示 fence；原版 IOSurface 像素抓帧。
4. selftest 后续 panic 根因、logical 1125×2436 与 BrightnessControl 发布（DCS
   qualification）、人工 UI 目视确认。

不引入 MiniIOSurface，不放宽 Sandbox/MACF/ACL，不伪造完成记录，不重放 PAS13/`PIPAGPU`。
