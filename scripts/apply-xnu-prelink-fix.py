#!/usr/bin/env python3
"""Apply the __PRELINK_INFO placement fix to the build tree's XnuPrelink emitter.

Host workaround until the fix is published in yecw/XnuPrelink: XNU's non-fileset
arm_vm_init uses the end of __PRELINK_INFO as vm_kernel_slid_top, so the info
segment must stay above the appended prelink components (as the prior local
emitter did).  Runs as the last kernel archive step, before prelink.

Reference: scripts/p1-run/prelink-fix/emit_prelink.py (old comment: XNU
non-fileset arm_vm_init uses end of __PRELINK_INFO as vm_kernel_slid_top).
"""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
target = root / 'kits' / 'XnuPrelink' / 'emit_prelink.py'
old = "    info_va = align(max(s['va'] + s['size'] for s in native['segments'] if s['size']), page_size)\n"
new = """    # XNU's non-fileset arm_vm_init uses the end of __PRELINK_INFO as
    # vm_kernel_slid_top. Keep it above the appended components too, or
    # ml_static_slide() zeros their segment/section addresses at boot and
    # every kext fails with "module start pointer is outside of kext range".
    info_va = align(max(s['va'] + s['size'] for s in [*native['segments'], *new_segments] if s['size']), page_size)
"""
text = target.read_text()
if new in text and old not in text:
    print('PASS: XnuPrelink __PRELINK_INFO placement fix already present')
    sys.exit(0)
if old not in text:
    sys.exit(f'{target}: expected emitter line not found; update the host workaround')
target.write_text(text.replace(old, new, 1))
print('PASS: applied XnuPrelink __PRELINK_INFO placement fix in the build tree')
