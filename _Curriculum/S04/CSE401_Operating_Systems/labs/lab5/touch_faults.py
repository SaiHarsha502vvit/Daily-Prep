"""Predict, then run: how many page faults does touching a fresh 64 MiB mapping cause?"""
import mmap
from memlib import faults, status, PAGE

SIZE = 64 * 1024 * 1024
pages = SIZE // PAGE
print(f"prediction: {SIZE >> 20} MiB / {PAGE} B = {pages} pages -> about {pages} minor faults to write each page once")

m = mmap.mmap(-1, SIZE, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)     # anonymous, private
mn0, mj0 = faults(); s0 = status()
print(f"after mmap, nothing touched: VmSize {s0['VmSize']:>8} kB  VmRSS {s0['VmRSS']:>6} kB")

for off in range(0, SIZE, PAGE):          # READ one byte per page
    m[off]
mn1, mj1 = faults(); s1 = status()
print(f"after reading every page:    VmSize {s1['VmSize']:>8} kB  VmRSS {s1['VmRSS']:>6} kB  minor faults +{mn1 - mn0}  major +{mj1 - mj0}")

for off in range(0, SIZE, PAGE):          # WRITE one byte per page
    m[off] = 1
mn2, mj2 = faults(); s2 = status()
print(f"after writing every page:    VmSize {s2['VmSize']:>8} kB  VmRSS {s2['VmRSS']:>6} kB  minor faults +{mn2 - mn1}  major +{mj2 - mj1}")

for off in range(0, SIZE, PAGE):          # WRITE again
    m[off] = 2
mn3, _ = faults()
print(f"second write pass:                                       minor faults +{mn3 - mn2}")
