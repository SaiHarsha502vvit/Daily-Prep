"""Polling vs interrupts vs DMA: CPU time per request, derived from three parameters. Plain arithmetic.
The parameters are ROUGH ORDERS OF MAGNITUDE chosen to make the crossovers visible, not measurements.
Run: python3 io_model.py"""
INTERRUPT_US = 5.0        # one interrupt: entry, handler, wake the waiting thread, switch back (rough)
POLL_CHECK_US = 0.1       # one read of a device status register over the bus (rough)
PIO_NS_PER_BYTE = 1.0     # the CPU copying data word by word from the device (rough)
DMA_SETUP_US = 2.0        # build a descriptor, program the controller (rough)

print("1. waiting for a device that needs L microseconds: CPU time spent per request")
print(f"{'device latency L':>20} {'polling':>12} {'interrupt':>12}   winner")
for name, L in (("1 us device", 1), ("10 us device", 10), ("100 us device", 100), ("hard disk 10 ms", 10_000)):
    poll = L                      # the CPU spins for the whole wait
    intr = INTERRUPT_US           # the CPU is free (for other work) during the wait, then pays one interrupt
    print(f"{name:>20} {poll:10.1f}us {intr:10.1f}us   {'polling' if poll < intr else 'interrupt'}")
print(f"crossover at L = {INTERRUPT_US} us: wait shorter than the interrupt cost -> spin; longer -> sleep (the same rule as L04's spin-or-block)")

print()
print("2. moving N bytes: the CPU copies (programmed I/O) or the device writes memory itself (DMA); both pay one interrupt to learn the data are there")
print(f"{'N':>10} {'PIO CPU time':>14} {'DMA CPU time':>14}")
for n in (64, 512, 4096, 65536, 1 << 20):
    pio = n * PIO_NS_PER_BYTE / 1000 + INTERRUPT_US
    dma = DMA_SETUP_US + INTERRUPT_US
    print(f"{n:>10} {pio:12.1f}us {dma:12.1f}us")
print(f"DMA wins above N = {DMA_SETUP_US * 1000 / PIO_NS_PER_BYTE:.0f} bytes with these parameters (the interrupt cancels out; the copy is weighed against the setup)")

print()
print("3. interrupt storm: how many interrupts per second before interrupts alone eat one core?")
per_core = 1e6 / INTERRUPT_US
print(f"{per_core:,.0f} interrupts per second at {INTERRUPT_US} us each")
frame_bits = (64 + 20) * 8      # minimum Ethernet frame 64 B plus 8 B preamble and 12 B inter-frame gap
for gbps in (1, 10, 100):
    pps = gbps * 1e9 / frame_bits
    print(f"{gbps:>4} Gb/s of minimum-size frames = {pps / 1e6:6.2f} million packets/s -> one interrupt per packet would need {pps / per_core:7.1f} cores")
print("so fast network cards interrupt once, then the driver POLLS until the queue is empty (Linux calls this NAPI).")
