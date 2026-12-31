#!/usr/bin/env python3
"""Apply the compressed &BGA stride handling to GopFramebuffer's NativeLegacyDisplay.

Host workaround for the pinned GopFramebuffer submodule (the change is also
recorded in patches/hosts/gopframebuffer-bga-stride.patch).  Reference:
refs/UniXNU-pipa-macos27/drivers/GopFramebuffer/NativeLegacyDisplay.cpp
(nativeSurfaceStride: single-plane '&BGA' may carry true row stride on plane 0)
and refs/gts7xlwifi/drivers/GopFramebuffer/NativeLegacyDisplay.cpp (compressed
XR10 stride can be below width*4).  On 20H392, the render server's &BGA surface
reports top-level stride 1088 for width 1080 (allocation covers BGRA rows);
use the 64-byte aligned BGRA row stride for validation and copy.

Runs as the first kernel archive step so build-gop-legacy-display-16k.py sees
the patched source.  After a build, revert the GopFramebuffer submodule's
working file; do not commit the dirty gitlink.
"""
import os
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
device = Path(os.environ.get('UNIXNU_DEVICE') or root)
target = device / 'drivers' / 'GopFramebuffer' / 'NativeLegacyDisplay.cpp'
old = "static inline bool nativeScanoutFormat(uint32_t format,uint32_t planes) {return nativeBgra(format,planes) || nativeHalf(format,planes);}\n"
new = """static inline bool nativeScanoutFormat(uint32_t format,uint32_t planes) {return nativeBgra(format,planes) || nativeHalf(format,planes);}
// Reference: refs/UniXNU-pipa-macos27/drivers/GopFramebuffer/NativeLegacyDisplay.cpp nativeSurfaceStride
// ("single-plane '&BGA' may carry its true row stride on plane 0") and refs/gts7xlwifi
// NativeLegacyDisplay.cpp (compressed surfaces may report a width-unit top-level stride).
// The 20H392 render server presents &BGA with top-level stride 1088 for 1080 pixels,
// while the allocation (10649600) covers 4-byte BGRA rows; use the 64-byte aligned row.
static inline uint64_t nativeSurfaceStride(OSObject *surface,uint32_t width=0) {
    uint64_t stride=native_legacy_surface_stride(surface);
    const uint32_t format=native_legacy_surface_format(surface),planes=native_legacy_surface_planes(surface);
    if(format==0x26424741u && planes<=1u && width && stride<(uint64_t)width*4)
        stride=((uint64_t)width*4+63)&~uint64_t(63);
    return stride;
}
"""
repls = [
    ('        const uint64_t sourceStride=native_legacy_surface_stride(surface);\n', '        const uint64_t sourceStride=nativeSurfaceStride(surface,width);\n'),
    ('        uint64_t sourceStride=native_legacy_surface_stride(surface);\n', '        uint64_t sourceStride=nativeSurfaceStride(surface,width);\n'),
    ('''                    const uint32_t format=native_legacy_surface_format(surface),planes=native_legacy_surface_planes(surface);
                    if(native_legacy_surface_width(surface)>=width && native_legacy_surface_height(surface)>=height &&
                       nativeScanoutFormat(format,planes) &&
                       memory && memory->metaCast("IOMemoryDescriptor") &&
                       native_legacy_surface_bounds(width,height,native_legacy_surface_stride(surface),
                           native_legacy_surface_allocation(surface),memory->getLength())) {''',
     '''                    const uint32_t format=native_legacy_surface_format(surface),planes=native_legacy_surface_planes(surface);
                    const uint64_t stride=nativeSurfaceStride(surface,width);
                    if(native_legacy_surface_width(surface)>=width && native_legacy_surface_height(surface)>=height &&
                       nativeScanoutFormat(format,planes) &&
                       memory && memory->metaCast("IOMemoryDescriptor") &&
                       native_legacy_surface_bounds(width,height,stride,
                           native_legacy_surface_allocation(surface),memory->getLength())) {'''),
]
text = target.read_text()
if new in text:
    print('PASS: GopFramebuffer &BGA stride fix already present')
    sys.exit(0)
if old not in text:
    sys.exit(f'{target}: expected anchor not found; update the host workaround')
text = text.replace(old, new, 1)
for a, b in repls:
    if a not in text:
        sys.exit(f'{target}: expected replacement target missing: {a[:60]!r}')
    text = text.replace(a, b, 1)
target.write_text(text)
print('PASS: applied GopFramebuffer &BGA stride fix in the build source')
