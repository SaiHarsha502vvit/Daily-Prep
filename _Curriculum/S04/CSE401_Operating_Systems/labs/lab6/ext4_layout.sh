#!/bin/bash
# Build a small ext4 image in a regular file (no root, nothing mounted) and read its on-disk layout.
# Needs e2fsprogs (mke2fs, dumpe2fs, debugfs): installed by default on Ubuntu. Run: bash ext4_layout.sh
set -e
d=$(mktemp -d /tmp/lab6_ext4.XXXXXX); cd "$d"
mkdir -p tree/etc tree/data
printf 'hello inode\n' > tree/etc/motd
ln tree/etc/motd tree/data/motd.link
head -c 20000 /dev/zero | tr '\0' 'x' > tree/data/blob.bin
mke2fs -q -t ext4 -F -b 4096 -d tree img.ext4 16M

echo "== superblock: the file system's own description"
dumpe2fs -h img.ext4 2>/dev/null | grep -E '^(Block count|Inode count|Inodes per group|Blocks per group|Inode size|Block size|Journal inode|Journal size|Filesystem features)'
echo "== group 0: where each structure starts (block numbers)"
dumpe2fs img.ext4 2>/dev/null | sed -n '/^Group 0:/,/^Group 1:/p' | grep -E '^Group 0|superblock|Group descriptors|bitmap at|Inode table at|free (blocks|inodes)' | sed 's/^ *//'
echo "== the root directory is a file: inode 2 and its entries (name -> inode number)"
debugfs -R 'ls -l /' img.ext4 2>/dev/null | sed 's/^ *//' | cut -c1-70
echo "== one regular file: its inode and where its data live"
debugfs -R 'stat /data/blob.bin' img.ext4 2>/dev/null | grep -E 'Inode:|Links|Size:|EXTENTS|^\(' | sed 's/^ *//'
echo "== the same inode reached by two names"
inum=$(debugfs -R 'stat /etc/motd' img.ext4 2>/dev/null | awk '/Inode:/{print $2; exit}')
debugfs -R "ncheck $inum" img.ext4 2>/dev/null | head -4
rm -rf "$d"
