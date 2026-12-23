#!/usr/bin/env python3
"""Writes the parameter memory the disks step starts the Lisa with, as a file
of izlisa's -pram.

The Lisa OS keeps a copy of the parameter memory in the volume header of every
disk it formats, and the installer copies the one of its diskette to the
ProFile it installs on. So the settings here end up on the five diskettes and
on a disk installed from them: a Lisa whose parameter memory is lost starts
with them.

The file is 80 bytes: 16 of the boot ROM's own area, left blank, then the 64 of
the system's area (the layout is in izlisa's pramInfo.go). The OS puts its own
time stamp in the copies it writes.

Usage: mkpram.py FILE
"""
import sys

STARTUP_DEVICE = 2      # the ProFile on the parallel port
CONTRAST = 5            # 0 to 15
DIMMED_CONTRAST = 15    # 0 to 15
BEEP_VOLUME = 1         # 0 to 7
MOUSE = True
MOUSE_SCALING = False
DOUBLE_CLICK_DELAY = 3  # 2 to 5
LONG_MEMORY_TEST = True
SCREEN_DIMS = 3         # after 5 minutes: 1, 2, 3, 4, 5, 6 are 1, 2, 5, 10, 15, 30
REPEAT_AFTER = 4        # tenths of a second
REPEAT_EVERY = 1        # tenths of a second
MEMORY_LEFT_OUT = 76    # Kb
TIME_STAMP = 0xF100

# the devices, packed as the OS keeps them (CDCONFIGASM's crak_pm): the slot
# minus one and the connector minus one, the device minus one, the driver
DEVICES = [
    bytes([0xAE, 0xF8, 35]),    # #11, the ProFile (driver 35) on the parallel port
]


def checksum(words):
    """The last word, so that the words added and rotated left come to 0"""
    total = 0
    for w in words:
        total = (total + w) & 0xFFFF
        total = ((total << 1) | (total >> 15)) & 0xFFFF
    return -total & 0xFFFF


def system_area():
    pm = bytearray(b'\xff' * 64)
    pm[0:2] = (4).to_bytes(2, 'big')    # the version of the layout
    pm[2:4] = TIME_STAMP.to_bytes(2, 'big')
    pm[4] = STARTUP_DEVICE << 4 | CONTRAST
    pm[5] = DIMMED_CONTRAST << 4 | BEEP_VOLUME
    pm[6] = MOUSE << 7 | LONG_MEMORY_TEST << 6 | MOUSE_SCALING << 5 | DOUBLE_CLICK_DELAY
    pm[7] = SCREEN_DIMS << 4 | REPEAT_AFTER
    pm[8] = REPEAT_EVERY << 4
    pm[9] = len(DEVICES)
    devices = b''.join(DEVICES)
    assert len(devices) <= 50, 'the devices do not fit'
    pm[10:10 + len(devices)] = devices
    pm[60:62] = MEMORY_LEFT_OUT.to_bytes(2, 'big')
    words = [int.from_bytes(pm[i:i + 2], 'big') for i in range(0, 62, 2)]
    pm[62:64] = checksum(words).to_bytes(2, 'big')
    return bytes(pm)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__.strip().splitlines()[-1])
    with open(sys.argv[1], 'wb') as f:
        f.write(b'\xff' * 16 + system_area())
