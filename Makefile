# Makes the five Lisa Office System install diskettes from the CHM source, in
# the izlisa emulator. `make` runs every step that is out of date:
#
#   fetch     prepares every external input, before anything is built:
#             checks that lisa-source.zip is there, clones izlisa and
#             alexthecat123's repository and builds izlisa, downloads Apple's
#             diskettes; the targets below all start with it
#   workshop  builds the Workshop 3.0 from its diskettes 1-6 (disk 1 with the
#             large-disk ProFile driver) on a blank 65,488-block ProFile
#   setup     creates the build disk: the patched source, Alex's exec files
#             and ours, and ChangeSeg, ALERT, the small fonts and the bad
#             page message from Apple's diskettes, written on a copy of the
#             Workshop disk
#   build     builds everything the diskettes hold. That's the longer step
#   pack      packs the code of the programs and libraries (PACKSEG)
#   text      puts the message files of messages/us (or MESSAGES) on
#             the disk and makes the phrase and button files from them: a
#             change of text reruns only this step and those after
#   test      creates the diskette images with the build results, with the
#             parameter memory settings of scripts/host/mkpram.py, installs
#             from them on a blank 5 MB ProFile and tests that it runs in the
#             emulator: out/disks/us/installed-us-5MB.image (PROFILE_MB=10 for
#             a 10 MB one, installed-us-10MB.image)
#   disks     gives those diskettes the Desktop's catalog, which the
#             Workshop's File Manager doesn't make, with the Desktop's
#             Repair on the test install: out/disks/us/LOS1-us.dc42 to
#             LOS5-us.dc42
#             (default)
#
# The same in Spanish, with the message files of messages/es:
#   all_es    text_es, disks_es and test_es: out/disks/es/
#
#   all_languages  all for every folder of messages/: out/disks/NAME/
#
# The applications with diskettes of their own (LisaWrite, LisaGraph,
# LisaCalc, LisaDraw, LisaList, LisaProject, LisaTerminal), and LisaGuide:
#   appsource adds their sources, and the 7 files they need that the source
#             lacks from Apple's LisaCalc and LisaWrite diskettes, to a copy
#             of the build disk
#   apps      compiles, links and packs them, makes their phrase files, and
#             builds InstallTool
#   guide     the same for LisaGuide, on that disk, where apps has made room
#   apptext   puts their message files of messages/us (or MESSAGES) on a copy
#             of that disk and makes their phrase files again
#   appdisks  a diskette for each, initialized by the Office System and the
#             tool installed on it with InstallTool:
#             out/disks/us/apps/NAME-us.dc42; and LisaGuide's, named guide,
#             with its lessons from Apple's LisaGuide 3.0 diskette:
#             out/disks/us/apps/LisaGuide-us.dc42
#   apptest   installs the seven from their diskettes on the Office System of
#             the test step, as a user does:
#             out/disks/us/apps/installed-apps-us-5MB.image (or PROFILE_MB),
#             and checks that LisaGuide starts from its diskette
#   apptest_es  the same with messages/es: out/disks/es/apps/
#   apptest_languages  apptest for every folder of messages/
#
#   all_versions  all_languages and apptest_languages, without and with
#             PATCHES=yes
#   zip       out/LisaOfficeSystem.zip: the diskettes and the installs with
#             the applications of us, without and with patches, and of the
#             other languages with patches; in folders us, us-patched,
#             es-patched...; with a README.txt, the licence and SHA256SUMS
#
# Other targets:
#   help      lists the targets
#   clean     removes out/, everything made
#   distclean also removes what was fetched: fetched/
#
# Each step writes one file (out/disks/NAME/.made for the five diskettes), so make
# sees what is out of date. Each step starts from what the step before left
# in out/checkpoints and is checked (scripts/host/checkimage.py and
# checkdisk.py) before its output is kept, so a run that stopped early leaves
# nothing behind that looks finished.
#
# MESSAGES=NAME takes the message files (alerts, menus, button labels) from
# messages/NAME instead of messages/us, Apple's own; a file messages/NAME
# lacks comes from messages/us. The text, disks and test steps of each, and
# the applications' from apptext on, have their own files
# (out/checkpoints/text-NAME.image, out/disks/NAME/), so the languages don't
# replace each other: the _es targets are make MESSAGES=es.
#
# make -j runs the steps that don't need each other at the same time, each
# emulator in its own folder of out/work: the languages, the applications
# while the Office System is packed, the builds with and without patches.
# make -j24 all_versions builds everything, in about 17 minutes.
#
# PROFILE_MB=10 makes the test installs on a 10 MB ProFile instead of 5 MB.
# The diskettes are made with the 5 MB one, which is also made if needed.
#
# PATCHES=yes applies the patches of patches/source after Alex's and merges
# the extra texts of patches/messages/NAME (or us) into the message files.
# Everything after the Workshop install then goes to out/patched/
# (out/patched/disks/NAME/, and -patched in the names of the diskettes and
# installs, as in LOS1-es-patched.dc42), so the build without patches is
# never changed.

# Works with GNU make 3.81, the one macOS has: a recipe that needs one shell
# for several commands (a cd) joins them with ; and \, and -e and pipefail
# come with SHELL. Steps that don't need each other run at the same time
# with make -j: each works in a folder of its own
SHELL := /bin/bash -eo pipefail
.DELETE_ON_ERROR:
.SUFFIXES:

# The emulator and Alex's scripts, from GitHub at the commits used here
IZLISA_REPO   := https://github.com/ivanizag/izlisa.git
IZLISA_COMMIT := 18d2ca04a70f80d87d779916486e8af2cb90735a
ALEX_REPO     := https://github.com/alexthecat123/LisaSourceCompilation.git
ALEX_COMMIT   := e56247a93ba87b6228395266c8c404379c0da6f2
# Apple's diskettes, downloaded into fetched/originals and checked against
# SHA256SUMS
MIRROR ?= https://bitsavers.mirrorservice.org/bits/Apple/Lisa
OFFICE_ARCHIVE := Lisa_Office_System_3.1.7z

R    := $(CURDIR)
P    := $(R)/scripts/izlisa
T    := $(R)/scripts/host
X    := $(R)/scripts/exec
O    := $(R)/fetched/originals
IZLISA := $(R)/fetched/repositories/izlisa
ALEX := $(R)/fetched/repositories/LisaSourceCompilation
OUT  := $(R)/out
EMU  := $(OUT)/bin/izlisa-headless
UN7Z := $(OUT)/bin/un7z
W    := $(OUT)/work
# the boot ROM, fetched once by izlisa into out/work
ROM  := $(W)/lisa_boot_rom_h.bin
# PATCHES=yes applies the patches of patches/source to the source and merges
# the extra texts of patches/messages into the message files: everything
# after the Workshop install goes to out/patched/ in place of out/
PATCHES ?=
PATCHED := $(filter yes,$(PATCHES))
V    := $(if $(PATCHED),$(OUT)/patched,$(OUT))
C    := $(V)/checkpoints
D    := $(V)/disks
WORKSHOP := $(OUT)/checkpoints/workshop.image

WS1 := $(O)/688-0036_Pascal_Workshop_3.0_1.dc42
WS2_6 := $(foreach n,2 3 4 5 6,$(O)/688-00$(shell echo $$((35+$(n))))_Pascal_Workshop_3.0_$(n).dc42)
# Workshop disk 1 with the large-disk ProFile driver
WS1P := $(W)/$(basename $(notdir $(WS1))).patched.dc42
WS7 := $(O)/688-0042_Pascal_Workshop_3.0_7.dc42
WS9 := $(O)/688-0044_Pascal_Workshop_3.0_9.dc42
OS1 := $(O)/682-0096-B_Office_System_3.1_1.dc42
OS4 := $(O)/682-0099-B_Office_System_3.1_4.dc42
# The files the build needs from Apple's diskettes, DISKETTE:NAME:LISANAME
COPIES := $(WS7):ChangeSeg.Obj:ChangeSeg.Obj $(WS9):ALERT:ALERT \
  $(OS1):FONT.HEUR:APIN/FONT.HEUR $(OS1):font.lib:APIN/FONT.LIB \
  $(OS4):SYSTEM.BADPAGEMSG.LOTUS:system.BadPageMsg.lotus
# The build disk's size: a multiple of 16, or the driver's interleave puts
# some of the last pages past the end of the disk, and under 65,536, the
# most the boot loader can read
BUILD_BLOCKS := 65488
# The message files the text step puts over the sources of the alerts, menus
# and button labels, paths as in Lisa_Source, in UTF-8
# (scripts/host/stagetext.py turns them into the Lisa's characters)
MESSAGES ?= us
# The size of the ProFile of the test installs, 5 or 10 MB
PROFILE_MB ?= 5
MSG := $(R)/messages/$(MESSAGES)
# A file that messages/$(MESSAGES) doesn't have comes from messages/us. The
# files of the applications with diskettes of their own and LisaGuide's are
# for the apptext step, the others for the text step
MSG_ALL := $(shell find $(MSG) $(R)/messages/us -type f 2>/dev/null)
APP_MSG_FILES := $(foreach d,APLW APBG APLC APLD APLL APLP APLT,\
  $(filter $(MSG)/APPS/$(d)/% $(R)/messages/us/APPS/$(d)/%,$(MSG_ALL))) \
  $(filter $(MSG)/LISA_OS/GUIDE_APIM/% $(R)/messages/us/LISA_OS/GUIDE_APIM/%,$(MSG_ALL))
MSG_FILES := $(filter-out $(APP_MSG_FILES),$(MSG_ALL))
TEXT_EXEC := $(X)/text/LOS-TEXT.TEXT
APPTEXT_EXEC := $(X)/apptext/LOS-APPTEXT.TEXT
# With patches, the text steps take the message files from out/patched/messages,
# where scripts/host/mergeextras.py merges the extra texts into them
PATCH_FILES := $(if $(PATCHED),$(sort $(wildcard $(R)/patches/source/*.diff)))
EXTRA_FILES := $(if $(PATCHED),$(shell find $(R)/patches/messages/$(MESSAGES) \
  $(R)/patches/messages/us -type f 2>/dev/null))
MERGED := $(V)/messages/$(MESSAGES)
STAGE_MSG := $(if $(PATCHED),$(MERGED),$(MSG))
MERGED_MADE := $(if $(PATCHED),$(MERGED)/.made)

SRC   := $(V)/source/.patched
IZLISA_PIN := $(IZLISA)/.git/pinned-$(IZLISA_COMMIT)
ALEX_PIN   := $(ALEX)/.git/pinned-$(ALEX_COMMIT)
ALEX_FILES := $(shell find $(ALEX)/src -type f 2>/dev/null)
EXEC_FILES := $(wildcard $(X)/*.TEXT)
VOLTOOLS   := $(T)/lisavol.py $(T)/dc42vol.py $(T)/checkimage.py
# The applications with diskettes of their own: the files they need that
# the source doesn't have, from Apple's LisaCalc 3.0 and LisaWrite 3.1
# diskettes, DISK:NAME:LISANAME
LC1 := $(O)/682-0088-A_LisaCalc_3.0.dc42
LW1 := $(O)/682-0093-B_LisaWrite1_3.1.dc42
# LisaGuide's lessons, from Apple's LisaGuide 3.0 diskette: the source has only
# the program. The appdisks step writes them, as the build disk has room for
# them only once the apps step has deleted the OS sources
GD1 := $(O)/682-0102-A_LisaGuide_3.0.dc42
GUIDE_DATA := FlrMenus.text LDir.text LGCSCRIPT.TEXT LGCScriptMap LGCScriptWords \
  SIMINS1.jrnl SIMMOVE.jrnl SimArrow.jrnl SimButt.jrnl SimClip.jrnl SimCopy.jrnl \
  SimCut.jrnl SimDoc.jrnl SimDupD.jrnl SimElev.jrnl SimFile.jrnl SimFold.jrnl \
  SimIns2.jrnl SimM1.jrnl SimM2.jrnl SimM3.jrnl SimM4.jrnl SimMenu.jrnl \
  SimMovSiz.jrnl SimMoveT.jrnl SimO1.jrnl SimO2.jrnl SimO3.jrnl SimOpe.jrnl \
  SimPad.jrnl SimPut.jrnl SimRen.jrnl SimRen2.jrnl SimRep.jrnl SimShad.jrnl \
  SimSize.jrnl SimSpa.jrnl SimSpa2.jrnl SimWB1.jrnl SimWB2.jrnl SimWord.jrnl
APP_COPIES := $(LC1):{T3}CircleBox:APLC/CIRCLEBOX $(LC1):{T3}FindBox:APLC/FINDBOX \
  $(LC1):{T3}funchints:APLC/FUNCHINTS $(LC1):{T3}PrintBox:APLC/PRINTBOX \
  $(LC1):{T3}StatusBox:APLC/STATUSBOX $(LC1):{T3}tables:APLC/TABLES \
  $(LW1):{T1}search.lotus:APLW/SEARCH.LOTUS
APP_EXEC_FILES := $(wildcard $(X)/apps/*.TEXT)
# what the apps step makes: the programs packed, InstallTool and the phrase files
APP_OUTPUTS := APLW/LISAWRITE_PACKED.OBJ APBG/LISAGRAPH_PACKED.OBJ \
  APLC/LISACALC_PACKED.OBJ APLD/LISADRAW_PACKED.OBJ APLL/LISALIST_PACKED.OBJ \
  APLP/LISAPROJECT_PACKED.OBJ APLT/LISATERMINAL_PACKED.OBJ INSTALLTOOL.OBJ '{T1}PHRASE' '{T2}PHRASE' \
  '{T3}PHRASE' '{T4}PHRASE' '{T5}LMPHRASE' '{T5}DBCPHRASE' '{T8}PHRASE' \
  '{T10}PHRASE'
GUIDE_EXEC_FILES := $(wildcard $(X)/guide/*.TEXT)
APPDISK_EXEC := $(wildcard $(X)/appdisks/*.TEXT)
# with patches, InstallTool asks for the pad's name: scripts/host/padnames.py
# adds it to the exec files
APPDISK_DIR := $(if $(PATCHED),$(V)/appdisks-$(MESSAGES),$(X)/appdisks)
APPDISK_MADE := $(if $(PATCHED),$(APPDISK_DIR)/.made)
# the app diskettes, by tool number and name; and with LisaGuide's, which
# InstallTool doesn't install, and the File Manager formats
APP_DISKS := 1:LisaWrite 2:LisaGraph 3:LisaCalc 4:LisaDraw 5:LisaList \
  8:LisaProject 10:LisaTerminal
ALL_DISKS := $(APP_DISKS) 7:LisaGuide
# LisaGuide's lessons and simulated Desktop in the language of
# messages/$(MESSAGES)/LISA_OS/GUIDE_APIM, and its demonstrations, made by
# scripts/host/lisaguide.py
# from Apple's: these files of the diskette come from there
GUIDE_MSG := $(MSG)/LISA_OS/GUIDE_APIM
GUIDE_TEXT := $(V)/guide-$(MESSAGES)
GUIDE_BUILT := FlrMenus.text LGCSCRIPT.TEXT LGCScriptMap LGCScriptWords \
  $(filter %.jrnl,$(GUIDE_DATA))
GUIDE_COPIES := $(foreach f,$(GUIDE_DATA),$(GD1):{T7}$(f):APIM/{T7}$(f)$(if \
  $(filter $(f),$(GUIDE_BUILT)),:$(GUIDE_TEXT)/$(f)))
# the text, disks and test results of the messages used, and those of the
# applications
TEXT  := $(C)/text-$(MESSAGES).image
DD    := $(D)/$(MESSAGES)
DISKS := $(DD)/.made
# the Office System diskettes as the Workshop makes them, before the
# Desktop's catalog: the test installs from them
RAW   := $(V)/losdisks/$(MESSAGES)
RAWDISKS := $(RAW)/.made
APPTEXT := $(C)/apptext-$(MESSAGES).image
AD    := $(DD)/apps
# In the names of the diskettes and installs: the language, and -patched
TAG   := $(MESSAGES)$(if $(PATCHED),-patched)
# the install the diskettes steps boot, to repair the Office System
# diskettes and initialize the applications': the 5 MB one, whatever
# PROFILE_MB, so a 10 MB install doesn't make the diskettes again
OFFICE := $(DD)/installed-$(TAG)-5MB.image

# script FILE: a scripts/izlisa/ emulator script as one -script argument
script = "$$(tr '\n' ' ' < $(P)/$(1))"
# izlisa, and izlisa with the build disk b.image
LISA = $(EMU) -rom $(ROM)
RUN = $(LISA) -pram "" -ram 2048 -profile b.image -frames 14000
# the folder a step works in, named after what it makes, emptied first:
# out/work/patched_checkpoints_build.image
wd = $(W)/$(subst /,_,$(patsubst $(OUT)/%,%,$@))
newwd = rm -rf $(wd); mkdir -p $(wd)
CHECK = python3 $(T)/checkimage.py

LANGUAGES := $(notdir $(wildcard $(R)/messages/*))
LANG_ALL := $(addprefix all-,$(LANGUAGES))
LANG_APPTEST := $(addprefix apptest-,$(LANGUAGES))

.PHONY: all test fetch disks text pack build setup workshop clean distclean help \
  apps appsource guide apptext appdisks apptest \
  all_es test_es disks_es text_es apptest_es appdisks_es apptext_es \
  all_languages apptest_languages all_versions zip $(LANG_ALL) $(LANG_APPTEST)
all test: fetch $(DD)/installed-$(TAG)-$(PROFILE_MB)MB.image $(DISKS)
disks: fetch $(DISKS)
text: fetch $(TEXT)
# all_es is all with MESSAGES=es, and so on
all_es test_es disks_es text_es apptest_es appdisks_es apptext_es:
	$(MAKE) --no-print-directory MESSAGES=es $(@:_es=)
# all_languages is all for each folder of messages/, apptest_languages apptest.
# The steps they share are made first, then a make for each language, at the
# same time with make -j
all_languages: $(LANG_ALL)
apptest_languages: $(LANG_APPTEST)
$(LANG_ALL): fetch $(C)/pack.image
	$(MAKE) --no-print-directory MESSAGES=$(@:all-%=%) all
$(LANG_APPTEST): apptest-%: all-% $(C)/guide.image
	$(MAKE) --no-print-directory MESSAGES=$* apptest
# all_versions: all_languages and apptest_languages, without and with patches,
# at the same time once the Workshop disk they share is made
# zip: the outputs worth sharing, in out/LisaOfficeSystem.zip. us without
# patches, and every language with them; a folder each, its files linked
# in out/zip for zip to store. With them, doc/zip's README.txt (with the
# commit, the date and izlisa's commit), the source's licence
# agreement and SHA256SUMS
ZIP := $(OUT)/LisaOfficeSystem.zip
zip: fetch $(WORKSHOP) | $(ROM)
	$(MAKE) --no-print-directory PATCHES= MESSAGES=us all apptest & a=$$!; \
	$(MAKE) --no-print-directory PATCHES=yes all_languages apptest_languages & b=$$!; \
	s=0; wait $$a || s=1; wait $$b || s=1; exit $$s
	rm -rf $(OUT)/zip $(ZIP)
	for v in us:$(OUT)/disks/us $(foreach l,$(LANGUAGES),$(l)-patched:$(OUT)/patched/disks/$(l)); do \
	  d=$(OUT)/zip/$${v%%:*}; mkdir -p $$d/apps; \
	  for f in $${v#*:}/*.dc42 $${v#*:}/installed-*-$(PROFILE_MB)MB.image; do ln -s $$f $$d/; done; \
	  for f in $${v#*:}/apps/*.dc42 $${v#*:}/apps/installed-*-$(PROFILE_MB)MB.image; do ln -s $$f $$d/apps/; done; \
	done
	python3 $(T)/zipdocs.py $(OUT)/zip $(R)/doc/zip \
	  "$(OUT)/source/Lisa_Source/Apple Academic License Agreement.txt" $(IZLISA_COMMIT)
	cd $(OUT)/zip && zip -q -r -X $(ZIP) .
	rm -rf $(OUT)/zip
	@echo $(ZIP)

all_versions: fetch $(WORKSHOP) | $(ROM)
	$(MAKE) --no-print-directory PATCHES= all_languages apptest_languages & a=$$!; \
	$(MAKE) --no-print-directory PATCHES=yes all_languages apptest_languages & b=$$!; \
	s=0; wait $$a || s=1; wait $$b || s=1; exit $$s
apptest: fetch $(AD)/installed-apps-$(TAG)-$(PROFILE_MB)MB.image
appdisks: fetch $(AD)/.made
apptext: fetch $(APPTEXT)
apps: fetch $(C)/apps.image
guide: fetch $(C)/guide.image
appsource: fetch $(C)/appsource.image
pack: fetch $(C)/pack.image
build: fetch $(C)/build.image
setup: fetch $(C)/setup.image
workshop: fetch $(WORKSHOP)
fetch: $(R)/lisa-source.zip $(IZLISA_PIN) $(ALEX_PIN) $(EMU) \
  $(WS1) $(WS2_6) $(WS7) $(WS9) $(OS1) $(OS4) $(LC1) $(LW1) $(GD1)
help:
	@sed -n '1,/^$$/s/^# \{0,1\}//p' $(R)/Makefile
clean:
	rm -rf $(OUT)
distclean: clean
	rm -rf $(R)/fetched

$(sort $(W) $(C) $(OUT)/checkpoints $(DD) $(RAW) $(O)):
	mkdir -p $@

$(ROM): | $(EMU) $(W)
	cd $(W) && $(EMU) -frames 1 > /dev/null

# ---- inputs

# the CHM source release can't be fetched: it is downloaded by hand, after
# accepting its license
$(R)/lisa-source.zip:
	@echo "lisa-source.zip is missing: download it from" >&2
	@echo "https://info.computerhistory.org/apple-lisa-code and place it in $(R)" >&2
	@exit 1

# pin REPO COMMIT DIR: DIR a clone of REPO with COMMIT checked out (git only
# touches the files that change, so make sees what a new commit changes)
define pin
[ -d $(3)/.git ] || git clone -q $(1) $(3)
git -C $(3) cat-file -e $(2)^{commit} 2>/dev/null || git -C $(3) fetch -q origin
git -C $(3) checkout -q $(2)
touch $@
endef

$(IZLISA_PIN):
	$(call pin,$(IZLISA_REPO),$(IZLISA_COMMIT),$(IZLISA))

$(ALEX_PIN):
	$(call pin,$(ALEX_REPO),$(ALEX_COMMIT),$(ALEX))

$(EMU): $(IZLISA_PIN)
	cd $(IZLISA) && go build -o $@ ./frontend/headless

$(UN7Z): $(T)/un7z/main.go $(T)/un7z/go.mod $(T)/un7z/go.sum
	cd $(T)/un7z && go build -o $@ .

# keep a fetched file FILE.part as FILE if SHA256SUMS has its hash
keep = [ "$$(shasum -a 256 < $@.part | cut -d' ' -f1)" = \
  "$$(grep ' $(notdir $@)$$' $(R)/SHA256SUMS | cut -d' ' -f1)" ] && mv $@.part $@

$(O)/688-%.dc42: | $(O)
	curl -fsS -o $@.part $(MIRROR)/workshop_3.0/$(notdir $@)
	$(keep)

$(O)/$(OFFICE_ARCHIVE): | $(O)
	curl -fsS -o $@.part $(MIRROR)/office_3.x/$(notdir $@)
	$(keep)

# the Office System diskettes come in one archive; as secondary files, it and
# un7z are made only when a diskette is missing, and never deleted
.SECONDARY: $(O)/$(OFFICE_ARCHIVE) $(UN7Z)
$(O)/682-%.dc42: $(O)/$(OFFICE_ARCHIVE) | $(UN7Z)
	$(UN7Z) $< $(notdir $@) > $@.part
	$(keep)

# the CHM source, unzipped and patched with Alex's patch_files.py
$(ALEX)/scripts/patch_files.py $(ALEX_FILES): | $(ALEX_PIN) ;

$(SRC): $(R)/lisa-source.zip $(ALEX)/scripts/patch_files.py $(T)/toolnumbers.py \
  $(PATCH_FILES)
	rm -rf $(V)/source
	mkdir -p $(V)/source
	unzip -q $< -d $(V)/source -x '__MACOSX/*'
	python3 -I $(ALEX)/scripts/patch_files.py $(V)/source/Lisa_Source/ | tail -1
	python3 $(T)/toolnumbers.py $(V)/source/Lisa_Source/
	for p in $(PATCH_FILES); do patch -s -p1 -d $(V)/source/Lisa_Source < $$p; done
	touch $@

# ---- steps

$(WS1P): $(WS1) $(T)/patchcdprofile.py $(T)/blankdc42.py $(VOLTOOLS) | $(W)
	python3 $(T)/patchcdprofile.py $< $@

$(WORKSHOP): $(WS1P) $(WS2_6) $(P)/workshop.script $(VOLTOOLS) | $(ROM) $(OUT)/checkpoints
	$(newwd); cd $(wd); \
	cp $(WS1P) w1.dc42; \
	n=2; for f in $(WS2_6); do cp $$f w$$n.dc42; n=$$((n+1)); done; \
	head -c $$(($(BUILD_BLOCKS)*532)) /dev/zero > b.image; \
	$(LISA) -pram "" -profile b.image -frames 3000 \
	  -script $(call script,workshop.script) \
	  w1.dc42 w2.dc42 w3.dc42 w4.dc42 w5.dc42 w6.dc42 w1.dc42 | tail -1; \
	rm -f w?.dc42; \
	$(CHECK) b.image --min 50 Code.Obj Assembler.Obj Linker.Obj system.os; \
	mv b.image $@

$(C)/setup.image: $(WORKSHOP) $(SRC) $(ALEX_FILES) $(EXEC_FILES) \
  $(WS7) $(WS9) $(OS1) $(OS4) $(T)/stage.py $(T)/sourcelist.py \
  $(T)/mkbuilddisk.py $(T)/checkdisk.py $(VOLTOOLS) | $(C)
	rm -rf $(V)/stage
	python3 $(T)/stage.py $(V)/stage $(V)/source/Lisa_Source \
	  $(ALEX)/src $(X)
	python3 $(T)/mkbuilddisk.py $< $(V)/stage $@.tmp $(COPIES)
	python3 $(T)/checkdisk.py $< $@.tmp $(V)/stage $(COPIES)
	mv $@.tmp $@

$(C)/build.image: $(C)/setup.image $(P)/build.script | $(ROM)
	$(newwd); cd $(wd); \
	cp $(C)/setup.image b.image; \
	$(RUN) -script $(call script,build.script) -png build.png | tail -1; \
	$(CHECK) b.image --new $(C)/setup.image 400 LCORBGLIB.OBJ; \
	mv b.image $(C)/build.image

# the sources of the applications and InstallTool, their files from Apple's
# diskettes and our exec files, written by the host on a copy of the build disk,
# with LOS/FREE, which deletes the OS sources and objects to make room
$(C)/appsource.image: $(C)/build.image $(SRC) $(APP_EXEC_FILES) $(LC1) $(LW1) \
  $(T)/stageapps.py $(T)/mkdelete.py $(T)/sourcelist.py $(T)/mkbuilddisk.py \
  $(T)/checkdisk.py $(VOLTOOLS)
	python3 $(T)/stageapps.py $(V)/appstage $(V)/source/Lisa_Source \
	  $(X)/apps
	python3 $(T)/mkdelete.py $< $(V)/appstage/exec/LOS-FREE.TEXT \
	  SOURCE/ OBJECT/
	python3 $(T)/mkbuilddisk.py $< $(V)/appstage $@.tmp $(APP_COPIES)
	python3 $(T)/checkdisk.py $< $@.tmp $(V)/appstage $(APP_COPIES)
	mv $@.tmp $@

# LisaGuide compiled, linked and packed, and its phrase files, on the apps
# disk, where the OS sources are deleted, as the build disk has no room for
# its sources
$(C)/guide.image: $(C)/apps.image $(SRC) $(GUIDE_EXEC_FILES) $(P)/guide.script \
  $(T)/stageapps.py $(T)/sourcelist.py $(T)/mkbuilddisk.py $(T)/checkdisk.py \
  $(VOLTOOLS) | $(ROM)
	python3 $(T)/stageapps.py $(V)/guidestage $(V)/source/Lisa_Source \
	  $(X)/guide APIM/
	$(newwd)
	python3 $(T)/mkbuilddisk.py $< $(V)/guidestage $(wd)/b.image
	python3 $(T)/checkdisk.py $< $(wd)/b.image $(V)/guidestage
	cd $(wd); \
	cp b.image before.image; \
	$(RUN) -script $(call script,guide.script) -png guide.png | tail -1; \
	$(CHECK) b.image --new before.image 3 APIM/LISAGUIDE.SHELL_PACKED.OBJ \
	  '{T7}FLRALERTPHRASE' '{T7}IMALERTPHRASE'; \
	rm before.image; \
	mv b.image $@

# the applications compiled and linked, InstallTool and their phrase files
$(C)/apps.image: $(C)/appsource.image $(P)/apps.script | $(ROM)
	$(newwd); cd $(wd); \
	cp $(C)/appsource.image b.image; \
	$(RUN) -script $(call script,apps.script) -png apps.png | tail -1; \
	$(CHECK) b.image --new $(C)/appsource.image 20 $(APP_OUTPUTS); \
	mv b.image $(C)/apps.image

ifneq ($(PATCHED),)
# with patches: the message files of messages/$(MESSAGES), those it lacks from
# messages/us, with the extra texts of patches/messages merged in
$(MERGED)/.made: $(MSG_ALL) $(EXTRA_FILES) $(T)/mergeextras.py
	[ -d $(MSG) ] || { echo "no message folder $(MSG)"; exit 1; }
	python3 $(T)/mergeextras.py $(MSG) $(R)/messages/us \
	  $(R)/patches/messages/$(MESSAGES) $(R)/patches/messages/us $(MERGED)
	touch $@

# with patches: the exec files of the diskettes with the pads' names
$(APPDISK_DIR)/.made: $(MERGED)/.made $(APPDISK_EXEC) $(T)/padnames.py \
  $(T)/stagetext.py
	rm -rf $(APPDISK_DIR)
	python3 $(T)/padnames.py $(MERGED) $(X)/appdisks $(APPDISK_DIR)
	touch $@
endif

# the message files of the applications of messages/$(MESSAGES) written by the
# host as MSG/..., and LOS/APPTEXT run: it copies them over the sources and
# makes the phrase files again. A change of their text reruns only this step
# and those after
$(APPTEXT): $(C)/guide.image $(APP_MSG_FILES) $(MERGED_MADE) $(APPTEXT_EXEC) \
  $(P)/apptext.script $(T)/stagetext.py $(T)/checktext.py $(T)/sourcelist.py \
  $(T)/mkbuilddisk.py $(T)/checkdisk.py $(VOLTOOLS) | $(ROM)
	[ -d $(MSG) ] || { echo "no message folder $(MSG)"; exit 1; }
	python3 $(T)/stagetext.py $(STAGE_MSG) $(R)/messages/us $(APPTEXT_EXEC) \
	  $(V)/apptext-$(MESSAGES)
	$(newwd)
	python3 $(T)/mkbuilddisk.py $< $(V)/apptext-$(MESSAGES) $(wd)/b.image
	python3 $(T)/checkdisk.py $< $(wd)/b.image $(V)/apptext-$(MESSAGES)
	cd $(wd); \
	cp b.image before-text.image; \
	$(RUN) -script $(call script,apptext.script) -png apptext.png | tail -1; \
	python3 $(T)/checktext.py before-text.image b.image $(APPTEXT_EXEC); \
	rm before-text.image; \
	mv b.image $@

# a diskette for each application, its tool installed on it with InstallTool:
# out/disks/NAME/apps/TOOL.dc42. InstallTool needs the catalog of the Office
# System on the diskette, so the Office System installed by the test step,
# in the same language, initializes them first, as it does a blank diskette,
# naming them AOS 3.0 as Apple's. The host writes the exec files that fill
# them, and LisaGuide's lessons, on a copy of the apptext disk
$(GUIDE_TEXT)/.made: $(GD1) $(filter $(GUIDE_MSG)/%,$(MSG_ALL)) $(T)/lisaguide.py $(T)/lisajournal.py \
  $(VOLTOOLS)
	python3 $(T)/lisaguide.py build $(GD1) $(GUIDE_MSG) $(GUIDE_TEXT)
	touch $@

$(AD)/.made: $(APPTEXT) $(OFFICE) $(APPDISK_EXEC) $(APPDISK_MADE) $(GD1) \
  $(GUIDE_TEXT)/.made \
  $(P)/appblanks.script $(P)/appdisks.script \
  $(T)/blankdc42.py $(T)/mkbuilddisk.py $(T)/checkdisk.py $(VOLTOOLS) \
  | $(ROM)
	mkdir -p $(AD)
	$(newwd)
	python3 $(T)/mkbuilddisk.py $< $(APPDISK_DIR) $(wd)/b.image $(GUIDE_COPIES)
	python3 $(T)/checkdisk.py $< $(wd)/b.image $(APPDISK_DIR) $(GUIDE_COPIES)
	cd $(wd); \
	for p in $(ALL_DISKS); do python3 $(T)/blankdc42.py app$${p%%:*}.dc42; done; \
	cp $(OFFICE) office.image; \
	$(LISA) -pram "" -profile office.image -frames 1 \
	  -script $(call script,appblanks.script) | tail -1; \
	rm -f office.image; \
	for p in $(APP_DISKS); do $(CHECK) app$${p%%:*}.dc42 "{!CATALOG}"; done; \
	python3 $(T)/blankdc42.py blank1.dc42; \
	$(RUN) -script $(call script,appdisks.script) -png appdisks.png | tail -1; \
	for p in $(APP_DISKS); do n=$${p%%:*}; \
	  $(CHECK) app$$n.dc42 "{T$$n}OBJ" "{!CATALOG}"; done; \
	$(CHECK) app7.dc42 LISAGUIDE.SHELL '{T7}FLRALERTPHRASE' '{T7}IMALERTPHRASE' \
	  '{T7}TOPICSMENU.TEXT' '{T7}TUTORMENUS.TEXT' '{T7}LGCSCRIPT.TEXT' '{T7}SIMWORD.JRNL'; \
	for p in $(ALL_DISKS); do mv app$${p%%:*}.dc42 $(AD)/$${p#*:}-$(TAG).dc42; done; \
	rm -f blank1.dc42 b.image; \
	touch $@

# the seven tools installed from their diskettes on a copy of the Office
# System the test step installed, in the same language, as a user does:
# each diskette's window
# opened, its stationery pad and its tool dragged to the Disk, the diskette
# ejected; then the Disk opened and the Lisa switched off. Then, on a copy,
# the Lisa switched on with LisaGuide's diskette in, which starts LisaGuide:
# it makes its catalog, BOOT{!TFCATALOG}, on the diskette
$(AD)/installed-apps-$(TAG)-%MB.image: $(AD)/.made $(DD)/installed-$(TAG)-%MB.image \
  $(P)/apptest.script $(P)/guidetest.script | $(ROM)
	$(newwd); cd $(wd); \
	for p in $(APP_DISKS); do cp $(AD)/$${p#*:}-$(TAG).dc42 $${p#*:}.dc42; done; \
	cp $(DD)/installed-$(TAG)-$*MB.image installed.image; \
	$(LISA) -pram "" -profile installed.image -frames 1 \
	  -script $(call script,apptest.script) -png apptest-off.png | tail -1; \
	for p in $(APP_DISKS); do rm -f $${p#*:}.dc42; done; \
	$(CHECK) installed.image --new $(DD)/installed-$(TAG)-$*MB.image 14 \
	  '{T1}OBJ' '{T2}OBJ' '{T3}OBJ' '{T4}OBJ' '{T5}OBJ' '{T8}OBJ' '{T10}OBJ'; \
	cp installed.image guide.image; \
	cp $(AD)/LisaGuide-$(TAG).dc42 LisaGuide.dc42; \
	$(LISA) -pram "" -profile guide.image -frames 1 \
	  -script $(call script,guidetest.script) -png guidetest.png | tail -1; \
	$(CHECK) LisaGuide.dc42 'BOOT{!TFCATALOG}'; \
	rm -f guide.image LisaGuide.dc42; \
	mv installed.image $@

# PACKSEG packs the code of the programs and libraries, as ALEX/PACK/OFFICE
$(C)/pack.image: $(C)/build.image $(P)/pack.script | $(ROM)
	$(newwd); cd $(wd); \
	cp $(C)/build.image b.image; \
	$(RUN) -script $(call script,pack.script) -png pack.png | tail -1; \
	$(CHECK) b.image --new $(C)/build.image 24 APIN/SYSTEM.OS_PACKED \
	  APIN/LISADESK_PACKED.OBJ APIN/CALC_PACKED.OBJ; \
	mv b.image $(C)/pack.image

# the message files of messages/$(MESSAGES) written by the host as MSG/...,
# and LOS/TEXT run: it copies them over the sources and makes the phrase and
# button files again. A change of text reruns only this step and those after.
$(TEXT): $(C)/pack.image $(MSG_FILES) $(MERGED_MADE) $(TEXT_EXEC) $(P)/text.script \
  $(T)/stagetext.py $(T)/checktext.py $(T)/sourcelist.py $(T)/mkbuilddisk.py \
  $(T)/checkdisk.py \
  $(VOLTOOLS) | $(ROM)
	[ -d $(MSG) ] || { echo "no message folder $(MSG)"; exit 1; }
	python3 $(T)/stagetext.py $(STAGE_MSG) $(R)/messages/us $(TEXT_EXEC) \
	  $(V)/text-$(MESSAGES)
	$(newwd)
	python3 $(T)/mkbuilddisk.py $< $(V)/text-$(MESSAGES) $(wd)/b.image
	python3 $(T)/checkdisk.py $< $(wd)/b.image $(V)/text-$(MESSAGES)
	cd $(wd); \
	cp b.image before-text.image; \
	$(RUN) -script $(call script,text.script) -png text.png | tail -1; \
	python3 $(T)/checktext.py before-text.image b.image $(TEXT_EXEC); \
	rm before-text.image; \
	mv b.image $@

$(RAWDISKS): $(TEXT) $(P)/disks.script $(T)/blankdc42.py $(T)/mkpram.py | $(ROM) $(RAW)
	$(newwd); cd $(wd); \
	cp $(TEXT) b.image; \
	for n in 1 2 3 4 5; do python3 $(T)/blankdc42.py new$$n.dc42; done; \
	python3 $(T)/blankdc42.py blank1.dc42; \
	python3 $(T)/mkpram.py pram.bin; \
	$(LISA) -pram pram.bin -ram 2048 -profile b.image -frames 14000 -script $(call script,disks.script) -png disks.png | tail -1; \
	$(CHECK) new1.dc42 --min 20 SYSTEM.OS SYSTEM.SHELL SYSTEM.BT_PROFILE; \
	$(CHECK) new2.dc42 --min 6 LCORBGLIB.OBJ SYS1LIB.OBJ; \
	$(CHECK) new3.dc42 --min 5 SYS2LIB.OBJ TKLIB.OBJ; \
	$(CHECK) new4.dc42 --min 27 SYSTEM.DMALERTSPHRASE 'shell.Office System'; \
	$(CHECK) new5.dc42 --min 5 FONT.LIB; \
	for n in 1 2 3 4 5; do mv new$$n.dc42 $(RAW)/LOS$$n.dc42; done; \
	rm -f blank1.dc42 b.image pram.bin; \
	touch $@

# a ProFile of 5 MB is 9,728 blocks of 532 bytes, one of 10 MB twice that
$(DD)/installed-$(TAG)-%MB.image: $(RAWDISKS) $(P)/test.script | $(ROM) $(DD)
	$(newwd); cd $(wd); \
	for n in 1 2 3 4 5; do cp $(RAW)/LOS$$n.dc42 inst$$n.dc42; done; \
	head -c $$(($* * 9728 / 5 * 532)) /dev/zero > installed.image; \
	$(LISA) -pram "" -profile installed.image -frames 600 \
	  -floppyboot -after 9000 -script $(call script,test.script) \
	  inst1.dc42 inst2.dc42 inst3.dc42 inst4.dc42 inst5.dc42 inst1.dc42 | tail -1; \
	rm -f inst?.dc42; \
	$(CHECK) installed.image --min 50 system.os 'shell.Office System'; \
	cp installed.image before-boot.image; \
	$(LISA) -pram "" -profile installed.image -frames 1 \
	  -script "idle=1800,100000 png=test-desktop.png power idle=1800,100000" \
	  -png test-off.png | tail -1; \
	$(CHECK) installed.image --new before-boot.image 1; \
	rm -f before-boot.image; \
	mv installed.image $@

# the Office System diskettes with the Desktop's catalog, as Apple's have it:
# the File Manager makes them without, so a running Desktop finds them "not
# in the standard format". The installed Office System shows the alert for
# LOS1, scripts/host/loscatalog.py finds its Repair button and writes the
# steps that repair each diskette, rename it after its volume and eject it
$(DISKS): $(RAWDISKS) $(OFFICE) \
  $(T)/loscatalog.py | $(ROM) $(DD)
	$(newwd); cd $(wd); \
	for n in 1 2 3 4 5; do cp $(RAW)/LOS$$n.dc42 LOS$$n.dc42; done; \
	cp $(RAW)/LOS1.dc42 probe.dc42; \
	cp $(OFFICE) probe.image; \
	$(LISA) -pram "" -profile probe.image -frames 1 \
	  -script "idle=1800,100000 disk=probe.dc42 3000 idle=1800,30000 png=alert.png" | tail -1; \
	python3 $(T)/loscatalog.py alert.png LOS1.dc42 LOS2.dc42 LOS3.dc42 LOS4.dc42 LOS5.dc42 > catalog.script; \
	cp $(OFFICE) catalog.image; \
	$(LISA) -pram "" -profile catalog.image -frames 1 \
	  -script "$$(cat catalog.script)" -png catalog.png | tail -1; \
	for n in 1 2 3 4 5; do \
	  $(CHECK) LOS$$n.dc42 --new $(RAW)/LOS$$n.dc42 3 '{!CATALOG}' '{!CATALOG}$$R' '{!SaveDesktop}' || exit 1; \
	done; \
	for n in 1 2 3 4 5; do mv LOS$$n.dc42 $(DD)/LOS$$n-$(TAG).dc42; done; \
	rm -f probe.dc42 probe.image catalog.image; \
	touch $@
