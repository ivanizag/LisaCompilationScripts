Lisa Office System 3.1, built from Apple's source
=================================================

Disk images of the Lisa Office System and its applications, compiled from
Apple's Lisa source code, released by the Computer History Museum
(https://info.computerhistory.org/apple-lisa-code), following Alex
Anderson's method (https://github.com/alexthecat123/LisaSourceCompilation),
in the izlisa emulator (https://github.com/ivanizag/izlisa). Made by
https://github.com/ivanizag/LisaCompilationScripts.

Built from LisaCompilationScripts @COMMIT@, on @DATE@, with izlisa
@IZLISA@.


The folders
-----------

us              Apple's English text, as Apple's source has it.
us-patched      English, with the patches below.
LANG-patched    a translation, with the patches: es-patched is Spanish (Spain).

The patches are small changes to the source, made so the system is usable
today:
- the clock's year, kept in 4 bits, means 2020 to 2035 instead of 1980 to
  1995 (2020 being the year of an unset clock, as 1980 was);
- dates are shown with four-digit years, and LisaCalc and LisaProject read
  two-digit years as 20xx;
- the stationery pads' names can be translated ("Hoja de LisaWrite" in
  Spanish, where Apple's code always adds "Paper" after the name).

Each folder has:
LOS1 to LOS5 (.dc42)          the Office System's install diskettes
installed-*-5MB.image         the Office System installed on a 5 MB ProFile
apps/Lisa*.dc42               a diskette for each application: LisaWrite,
                              LisaGraph, LisaCalc, LisaDraw, LisaList,
                              LisaProject, LisaTerminal; and LisaGuide's
apps/installed-apps-*.image   the Office System with the seven applications
                              installed, on a 5 MB ProFile


Using them
----------

The .dc42 files are DiskCopy 4.2 images of 400K Lisa diskettes (Sony
3.5"), for an emulator or a floppy emulator on a real Lisa 2. The .image
files are raw images of a 5 MB ProFile, its 9,728 blocks of 532 bytes
(the 20-byte tag of each block, then its 512 bytes of data).

- izlisa takes both as they are: -profile for the .image files.
- LisaEm wants its ProFile images as DiskCopy files: convert a .image with
  its raw-to-dc42 tool first.
- On a real Lisa 2, a ProFile emulator takes the .image files. The 5 MB
  install has been tried on a real Lisa 2.

To install from the diskettes, start the Lisa from LOS1 with a ProFile
attached, and follow the installer, inserting the diskettes it asks for.
To add an application, insert its diskette, open it and drag its
stationery pad and its tool to the Disk. LisaGuide is not installed: start
the Lisa with its diskette in the drive (or choose the diskette in the
Startup From menu).


Known limits
------------

- LisaList can't change a list's columns: after Add/Remove Columns, Show
  Modified List fails with "technical difficulties" and the list stays as
  it was.
- LisaWrite has no spelling checker: Apple didn't release the dictionary.
- LisaCalc's formula language (if, date, .days, Infinity...) stays in
  English in every language, as it comes from a binary file of Apple's
  LisaCalc diskette.
- The Lisa's fonts have no capital Á, Í, Ó or Ú: the Spanish texts write
  those capitals without the accent.

SHA256SUMS has the checksum of every image.
