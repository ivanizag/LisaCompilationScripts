# Lisa Compilation Scripts

This repository builds the Lisa Office System installer diskettes from source, using Alex Anderson's method in the izlisa emulator.

Thanks to alexthecat123 for his research on how to build the Lisa source and for sharing his scripts, see 
[LisaSourceCompilation](https://github.com/alexthecat123/LisaSourceCompilation). And to the Computer History Museum for making the source code available.

This repo follows alexthecat123's method using the [izlisa](https://github.com/ivanizag/izlisa) emulator in headless mode.

![The Spanish build with the seven applications on a ProFile, and the Clock showing 23/12/2026](doc/es-patched.png)

The Spanish version (`make PATCHES=yes MESSAGES=es all apptest`), with the seven applications installed on a ProFile and the Clock in 2026.

## Use

First download `lisa-source.zip` from
https://info.computerhistory.org/apple-lisa-code  and accept the licence. That's the only step that has to be done manually.

Then run `make`. The result will be the five Lisa Office System install diskettes in `out/disks/us/LOS1-us.dc42` to `LOS5-us.dc42`, and a test install on a blank 5 MB ProFile image in `out/disks/us/installed-us-5MB.image`. `make PROFILE_MB=10` makes it on a 10 MB ProFile instead, `installed-us-10MB.image`. The names of the diskettes and installs carry the language (`MESSAGES`) and, for a build with patches, `-patched`: `LOS1-es-patched.dc42`, `installed-es-patched-5MB.image`.

`make -j` runs the steps that don't need each other at the same time, each emulator in a folder of its own under `out/work`: the languages, the applications while the Office System is packed, and the builds with and without patches. `make -j24 all_versions` builds everything: every language, with the applications, without and with patches.

## Build steps

The build needs GNU `make` (3.81, the one macOS has, or later), `bash`, `git`, `go`, `curl`, `unzip`, `patch`, `shasum` and `python3`. I may work on a docker based build eventually.

The full build does all these steps:
- `make fetch`: prepares every external input, before anything is built: checks that
            lisa-source.zip is there, clones izlisa and alexthecat123's repository
            and builds izlisa, downloads Apple's diskettes; the targets
            below all start with it
- `make workshop`: builds the Workshop 3.0 from its diskettes 1-6 (disk 1 with the
            large-disk ProFile driver) on a blank 65,488-block ProFile
- `make setup`: creates the build disk: the patched source, Alex's exec files
            and ours, and ChangeSeg, ALERT, the small fonts and the bad
            page message from Apple's diskettes, written on a copy of the
            Workshop disk
- `make build`: builds everything the diskettes hold. That's the longer step
- `make pack`: packs the code of the programs and libraries (PACKSEG)
- `make text`: puts the message files of messages/us (or MESSAGES) on
            the disk and makes the phrase and button files from them: a
            change of text reruns only this step and those after
- `make test`: creates the diskette images with the build results, with the parameter memory
            settings of scripts/host/mkpram.py, installs from them on a blank 5 MB ProFile
            and tests that it runs in the emulator: out/disks/us/installed-us-5MB.image
            (installed-us-10MB.image with PROFILE_MB=10)
- `make disks`: gives those diskettes the Desktop's catalog, booting the test install:
            out/disks/us/LOS1-us.dc42 to LOS5-us.dc42. The Workshop's File Manager makes
            them without it ({!CATALOG}, {!CATALOG}$R and {!SaveDesktop}), which is enough
            to start the Lisa and install, but a running Desktop finds them "not in the
            standard Lisa Office System format". The Desktop's own Repair writes it, as
            Apple's diskettes have it, and each is renamed after its volume, Office System
            1 3.0...: scripts/host/loscatalog.py finds the Repair button on the screen, for
            any language, and writes the steps.

The same in Spanish, with the message files of messages/es:
- `make all_es`: runs `text_es`, `disks_es` and `test_es`, into `out/disks/es/`. The steps
            before `text` are shared with the English build, so only those three run.
- `make all_languages`: runs `all` for every folder of messages/, into `out/disks/NAME/`.
- `make all_versions`: runs `all_languages` and `apptest_languages`, without and with
            `PATCHES=yes`.
- `make zip`: builds what it needs and puts in `out/LisaOfficeSystem.zip` the diskettes and
            the 5 MB installs (with and without the applications) of `us`, without and
            with patches, and of the other languages with patches, in the folders `us`,
            `us-patched`, `es-patched`. With them: a README.txt for whoever uses the
            images (doc/zip/README.txt, with the commit and date of the build),
            the source's licence agreement and SHA256SUMS.

A language folder doesn't need every file: a message file it lacks is taken from
messages/us. The folders now: `us`, Apple's English text, and `es`, a complete
Spanish (Spain) translation, best with `PATCHES=yes`, whose extras complete it (the
pads' names, dates with four-digit years).

The applications with diskettes of their own (LisaWrite, LisaGraph, LisaCalc, LisaDraw,
LisaList, LisaProject and LisaTerminal), and LisaGuide, the tutorial. They build on the
build disk, and `make apptest` runs all their steps:
- `make appsource`: adds their sources to a copy of the build disk, with the 7 files they
            need that the source lacks (LisaCalc's pictures and tables, LisaWrite's
            search file), from Apple's LisaCalc 3.0 and LisaWrite 3.1 diskettes
- `make apps`: compiles, links and packs them, makes their phrase files, and builds
            InstallTool
- `make guide`: the same for LisaGuide, on that disk, where `apps` has deleted the OS
            sources to make room for LisaGuide's
- `make apptext`: puts the applications' message files of messages/us (or MESSAGES)
            on a copy of that disk and makes their phrase files again
- `make appdisks`: a diskette for each, initialized by the Office System and the tool
            installed on it with InstallTool: out/disks/us/apps/NAME-us.dc42; and
            LisaGuide's, out/disks/us/apps/LisaGuide-us.dc42, formatted by the File
            Manager and named guide, the name the Environments window looks for
- `make apptest`: installs the seven from their diskettes on the Office System of the
            test step, as a user does: out/disks/us/apps/installed-apps-us-5MB.image
            (or PROFILE_MB); then checks that LisaGuide starts when the Lisa is switched
            on with its diskette in

As with the Office System, `make apptest_es` makes them with messages/es, into
`out/disks/es/apps/`, and `make apptest_languages` with every folder of messages/. Only
`apptext` and the steps after it run for each language. A few files from Apple's diskettes
stay in English: LisaCalc's pictures (CIRCLEBOX, FINDBOX, FUNCHINTS, PRINTBOX, STATUSBOX)
and its formula keywords (TABLES), and LisaWrite's SEARCH.LOTUS.

LisaGuide's lessons aren't in the source, only its program: they come from Apple's
LisaGuide 3.0 diskette, as a compressed script ({T7}LGCSCRIPT.TEXT) with its word list
and map, the 42 recorded demonstrations and the lesson list. scripts/host/lisaguide.py
turns the script's texts into messages/LANG/LISA_OS/GUIDE_APIM/lessons.txt
(`lisaguide.py extract`), and back into the script with a new word list and map
(`lisaguide.py build`, run by `appdisks`). Without a translation it gives Apple's files
unchanged. Next to lessons.txt, a language has:
- names.txt: the names the lessons' commands use for icons, documents, menu items, the
  texts the exercises look for in the sample documents (From:, PARTIAL DRAFT...) and
  the buttons, as "English = Translation". They must match what the user sees, as the
  lessons find the menu items and names by their text.
- apim-T7FlrMenus, apim-t7TopcsMenu and apim-t7TutorMenus: the simulated Desktop's
  menus, and the Topics and Tutor menus.
- apim-IMAlert and apim-t7FLRALERT: LisaGuide's alerts and the simulated Desktop's.
- demos.txt: what changes in the recorded demonstrations. They replay Apple's mouse and
  keyboard on the English Desktop, so in a translation they would click where the
  English menu titles and words are, and type English names. demos.txt says how far the
  presses on each menu title move, which other clicks move and by how much, and the
  names to type instead; scripts/host/lisajournal.py rewrites the demonstrations from
  it. Without it they are Apple's.

A translated text should take no more lines than Apple's, as the lesson's window and
buttons are laid out around it, and its lines no more than 60 characters, the width of
the narrow window beside the simulated Desktop: the laid-out texts aren't wrapped. The
Lisa's fonts have no capital Á, Í, Ó or Ú: LisaGuide shows a box for them, so the
Spanish texts write those capitals without the accent. The new word list leaves out the offsets
whose codes start with * or <: LisaGuide would read (*... as a comment and (<... as a
different kind of argument, miss the label in it, and run to the end of the script.

The applications keep Apple's tool numbers (LisaWrite 1, LisaGraph 2, LisaCalc 3,
LisaDraw 4, LisaList 5, LisaProject 8, LisaTerminal 10), so they get their icons from
the Office System: scripts/host/toolnumbers.py undoes the renumbering of Alex's patches.
LisaWrite has no spelling checker, as Apple didn't release its dictionary.

LisaList as built fails when the columns of a list are changed: after Add/Remove Columns,
Show Modified List gives "The LisaList tool is having technical difficulties", in every
language and even with no change made, and the list stays as it was. It isn't a CPU fault:
LisaList stops itself, its fatal error procedure (MMFatalErr in APLL/LMMAT7) calling Halt
when one of its checks fails. Its phrase files are the same as Apple's, and Apple's
LisaList 3.0 works on this Office System, so the difference is in the program as compiled
and linked here. Not fixed: finding the failing check needs LisaList built with MMDebug,
which prints it on the alternate console, or a linker map to follow the stack at the Halt.

### Patches

Any of the targets with `PATCHES=yes` (for example `make PATCHES=yes MESSAGES=es all
apptest`) changes the code, for text it doesn't translate otherwise:
- the patches of `patches/source/` are applied to the source after Alex's;
- the extra texts that the patched code reads, in `patches/messages/NAME/` (or
  `patches/messages/us/`), are merged into the message files by entry number, an
  entry replacing the one with its number (`scripts/host/mergeextras.py`); an extras
  file that starts with `; whole file` replaces the whole message file, for the dialog
  files, which are not in numbered entries.

Everything after the Workshop install goes to `out/patched/` (its checkpoints and its
diskettes in `out/patched/disks/NAME/`, named with `-patched`), so the build without
patches, in `out/`, is
never changed by them. The patches now:
- `installtool-pad-name.diff`: InstallTool asks for the name of the stationery pad, which
  the diskette scripts give from the Desktop Manager's entry 751
  (`scripts/host/padnames.py`), so the pads can be "Hoja de LisaWrite" and not
  "LisaWrite Paper".
- `desktop-pad-name.diff`: the Desktop Manager puts the tool's name where entry 751 has a
  `#` (the Spanish extra text is `Hoja de #`) for the pads it makes; without a `#` the word
  follows the name, as before.
- `clock-2020-2035.diff`: the clock keeps the year in 4 bits, which meant 1980 to 1995;
  they mean 2020 to 2035 in the clock driver (LIBHW/TIMERS), the OS's checks
  (OS/clock), and the setting of the date in the shell (OS/nwshell) and the Clock
  (APCL/CLOCK). As 1980 was, 2020 is the year of an unset clock. The time stamps of
  files already reach 2036. The extras give the Clock's message for a wrong year the
  new range, 21 to 35.
- `lisacalc-2000s.diff`: in LisaCalc and LisaGraph, a date typed with a two-digit year
  is in 2000 to 2099, not 1900 to 1999, and a date of 2000 to 2099 shows its year in
  two digits, as one of the 1900s did.
- `lisaproject-2000s.diff`: LisaProject's dates are in 2000 to 2099, not 1900 to 1999:
  two-digit years in dates and in the calendar's years (the extras give its dialog
  "20" for "19"), and a new project's calendar is 2024, not 1984.
- `year-four-digits.diff`: a `4` after the separator of the date format (entry 11 of
  the Desktop Manager's messages, 110 of the Clock's), as in `dmy0/4`, shows the year
  in four digits in the Desktop Manager and the Clock; the Clock still edits its last
  two. The extras in `patches/messages` set it for us (`mdy0/4`) and es (`dmy0/4`).

Other targets are:
- `make help` lists the targets; each step below is one.
- `make clean` removes `out/`, everything made.
- `make distclean` also removes what was fetched: `fetched/`.


## What is used:

- the Lisa source code from the Computer History Museum, downloaded from https://info.computerhistory.org/apple-lisa-code
- alexthecat123's [LisaSourceCompilation](https://github.com/alexthecat123/LisaSourceCompilation) on a pinned commit.
- my emulator [izlisa](https://github.com/ivanizag/izlisa) also on a pinned commit, built headless.
- Apple's diskettes come from a [Bitsavers](https://bitsavers.org/pdf/apple/lisa/) mirror.

