"""
The source files to put on the Lisa and their Lisa names, chosen exactly as
lisa_serial_transfer.py (alexthecat123/LisaSourceCompilation) chooses them,
and their contents converted as it converts them while sending.
"""

import os

# From lisa_serial_transfer.py
BAD_PATHS = ['DICT', 'LISA_OS/APIN', 'LISA_OS/BUILD', 'LISA_OS/FONTS',
             'LISA_OS/LIBHW', 'LISA_OS/Linkmaps 3.0',
             'LISA_OS/Linkmaps and Misc. 3.0', 'LISA_OS/OS exec files',
             'Lisa_Toolkit']
VALID_PATHS = ['BUILD/BUILD-COMP', 'BUILD/BUILD-ASSEMB', 'BUILD/BUILD-INSTALL']


def lisa_name(file_name):
    n = file_name.upper().replace('.UNIX.TXT', '').replace('.', '/') \
        .replace('-', '/')
    return n[:-5] + '.' + n[-4:]


def source_files(root):
    """(path, Lisa name) in the order os.walk gives them, as the script
    sends them."""
    out = []
    for dirpath, _dirs, files in os.walk(root):
        for file_name in files:
            low = file_name.lower()
            if not (low.endswith('.text.unix.txt') or low.endswith('.text')):
                continue
            full = os.path.abspath(os.path.join(dirpath, file_name))
            if any(b in full for b in BAD_PATHS) and \
                    not any(v in full for v in VALID_PATHS):
                continue
            out.append((full, lisa_name(file_name)))
    return out


def lisa_lines(raw):
    """The lines the Lisa ends up with, as send_single_file sends the bytes
    and ALEX/RECEIVE splits them: the bytes up to a $FF, CR LF and LF made
    CR, a CR added at the end, and the text cut at each CR."""
    cut = raw.find(b'\xff')
    if cut >= 0:
        raw = raw[:cut]
    raw = raw.replace(b'\r\n', b'\r').replace(b'\n', b'\r')
    raw += b'\r'
    lines = raw.split(b'\r')
    # The extra CR always added makes the last split empty; a file that
    # already ended in CR gets an empty last line, as RECEIVE writes one.
    assert lines[-1] == b''
    return lines[:-1]
