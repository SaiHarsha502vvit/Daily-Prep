> [B1-ARCH syllabus](../README.md) · [Lesson 5](../lectures/L05_Address_Translation_And_IO.md)

# Lab 5. Trace an address across contexts

Allow 90 minutes. Use Python 3.10 or later. Work from `labs/`. The model uses byte addresses, a fixed page size and a table of present virtual pages in the chosen address space. Each table entry contains a physical frame number and a writable Boolean. All present entries support reading. Treat numbers as nonnegative, with power-of-two page sizes.

1. Translate virtual address `0x057A` with 256-byte pages when virtual page five maps to frame fourteen. Write the page and offset, then the combined physical address.
2. Copy the [starter](lab5/address_space.py). Implement `translate(address, page_size, page_table, write=False)`. Return `("ok", physical_address)` for permitted accesses. A page without a mapping returns `("absent", None)`. A write to a present read-only page returns `("protection", None)`.
3. Run `python lab5/check_lab.py PATH_TO_YOUR_COPY`. Expect four tests and `OK`. Compare the same virtual address on the two page tables in the fixture.
4. Add a page-boundary case at addresses `0x05FF` and `0x0600`, with no entry for page six. Predict where translation stops working. Explain one task the OS might perform after a genuine page fault.

**Assessment, 10 points.** Three for the translation trace, four for passing tests and three for the boundary case and hardware/OS explanation.

<details><summary>Reference and interpretation</summary>

Use `python lab5/check_lab.py lab5/reference/address_space.py` to run the [reference](lab5/reference/address_space.py). Address `0x057A` splits into page five and offset `0x7A`, then translates to `0x0E7A`. The last byte of the same page translates to `0x0EFF`. Page six has no mapping. A real exception handler may allocate a valid page on first access, load data, or report an access violation depending on why the mapping is absent.

</details>
