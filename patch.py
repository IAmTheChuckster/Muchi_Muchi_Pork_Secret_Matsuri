#!/usr/bin/env python3
"""
Muchi Muchi Pork! Secret Matsuri (Cave CV1000) - patch build 111

Usage (GOD = your Xbox 360 Muchi Muchi Pork! Games-on-Demand package as a .zip or .7z, any name; required):
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip              -> writes matsuri_u4 next to the zip
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip --zip        -> also writes mmporkmat.zip (the set with u4, u2 and u23 replaced)
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip --mra        -> also writes "Muchi Muchi Pork! Secret Matsuri.mra" (MiSTer)
    python3 patch.py mmpork.zip --god GOD --pink pinkswts.zip -o OUT       -> writes the patched matsuri_u4 to OUT
    python3 patch.py u4 --god GOD --pink pinkswts.zip                      -> a loose original u4 works too (no --zip)

The MATSURI ARRANGE FEVER counter digits are cut from the GOD package, and the extra bosses of MATSURI and MATSURI ARRANGE (code, pictures and voices) from
your Pink Sweets romset, pinkswts.zip (required); nothing of either game is stored here. The bosses' pictures go into
u2 and their voices into u23, so MATSURI and MATSURI ARRANGE need matsuri_u2 and matsuri_u23 from --zip as well.

The original u4 must have CRC32 d06cfa42; the result is checked to be 46e49547.
Only the Python standard library is used.
"""
import argparse, base64, os, sys, zipfile, zlib

ORIG_CRC = 0xD06CFA42
PATCHED_CRC = 0x46E49547
U2_PATCHED_CRC = 0x76279654
U23_CRC, U24_CRC = 0x4A4B36DF, 0xCE83D07B
U23_PATCHED_CRC = 0x2474A2F0
U4_SIZE = 0x200000
OUT_NAME = "matsuri_u4"
SET_NAME = "mmporkmat.zip"
MRA_NAME = "Muchi Muchi Pork! Secret Matsuri.mra"

# Patch blocks: (offset in the u4 file as stored in the MAME set, bytes)
PATCHES = [
    (0x1C4, base64.b64decode("H4AAAA==")),
    (0x1F0000, base64.b64decode(
    "BdEG0gbTFmACIhBD+48EcgTQK0AJAAkAH4AAAAQMAMAAAJUMBAwowBnRM5IA4AIhEEL8jwRxENEt"
    "kgIhEEL8jwRxDtEO0g/TFmACIhBD+48Ecg3QC0AA5AbURmEYIQaJRmVGZhJiUDL3i/avYiEH0CtA"
    "CQAEDLzsfQwAcBCAAAB+DAAKAACAAn4MiAwGDNADBAwA+AACgCYB4APRAiED0QIhA9ArQAkASAys"
    "JE4MQKwGDHAQKNESYzNlKNIgYANiAcgDif9zEUMAiQDjI2ACyASJAXME4AczAIsE4zIhAOIl1jHX"
    "M2ACiAOJA4gBiQSIAosB4iHWLdcn0HIgHdAiIADiIRAzYASIKQIk0CIgAuAHMykCItAiIBnQYiAZ"
    "0GIgMDUCiQ/QC0Al5B7RE+IA4AIhEEL8jwRxCdoH0RJgAYgEiQWIBYkI0CtACQAH0CtACQAH0CtA"
    "CQAEDCT4SAw8H0gM/B4IDMCMBgwczwYMINcGDHDXBAwo+A4MuCcEDIjBBwxIhgcMGIgOCgAMFhAH"
    "BwBQAAACAQIBCAwwCwQMMPh+DPAJBAw0+A4MEDEEDLDBAAAAAAAAAAAE0RJgCCACiwPQK0AJAAsA"
    "AOAJAH4M8AkJDJBwQVVTYClABpEQMAGLK0UJAADgCwACJA0MAaAH5w/nhi+WL6YvIk9DaHNqQ1kS"
    "0AtACQCCYAggGomDUAggF4uYKQKLhVABcKkgBRgDYQhBDDEcMQrQDDEK0A/iIDoCiVBxUHEUcBgY"
    "CRgG0P5wCxgmT/Zq9mkLAPZoDQwgSQQMiMIEDGDCBAxcwiMHAAAEAAAABAAAAAAAAAAAAAAAAAAA"
    "AAMAAAADAAAAAAAAAAAAAAAAAAAAAQAAqPj4Dw8AAAEAEKj4+A8PAAABACCo+PgPDwAAAQAwqPj4"
    "Dw8AAAEAQKj4+A8PAAABAFCo+PgPDwAAAQBgqPj4Dw8AAAEAcKj4+A8PAAABAICo+PgPDwAAAQCQ"
    "qPj4Dw8AAAEAoKj4+A8PAAABALCo+PgPDwAAAQDAqPj4Dw8AAAEA0Kj4+A8PAAABAOCo+PgPDwAA"
    "AQDwqPj4Dw8AAAEAALj4+A8PAAABABC4+PgPDwAAAQAguPj4Dw8AAAEAMLj4+A8PAAABAEC4+PgP"
    "DwAAAQBQuPj4Dw8AAAEAYLj4+A8PAAABAHC4+PgPDwAAhi+WLyJPJdALQENogmAk0RggPYmCUAKI"
    "OouDWfp5AuAGOTWJH9H+cYtQEDAKiRsYMpAHCRoBiFAcMBvRGDAb0RwwCBiYKSOLGdABGBnQBi+P"
    "UCFAjVcINyFAC2AGL45QIUCMVgg2IUALYAYvdOAGLwDgBi+CZBDQC0AB5RR/CCAGiQ7REmEH4AQR"
    "MnEFkAEhJk/2aQsA9mhSA8DADQzgNwBAAAAEDDjEQwycqwQMPMQNDMQ4gACAAA0MMJpRDNxcIgcA"
    "AAEAAGz4+A8PAAABABBs+PgPDwAAAQAgbPj4Dw8AAAEAMGz4+A8PAAABAEBs+PgPDwAAAQBQbPj4"
    "Dw8AAAEAYGz4+A8PAAABAHBs+PgPDwAAAQCAbPj4Dw8AAAEAkGz4+A8PAAABAKBs+PgPDwAAAQCw"
    "bPj4Dw8AAAEAwGz4+A8PAAABANBs+PgPDwAAAQDgbPj4Dw8AAAEA8Gz4+A8PAAABAACc+PgPDwAA"
    "AQAAfPj4Dw8AAAEAEHz4+A8PAAABACB8+PgPDwAAAQAwfPj4Dw8AAAEAQHz4+A8PAAABAFB8+PgP"
    "DwAAAQBgfPj4Dw8AAAEAcHz4+A8PAAABAIB8+PgPDwAAAQCQfPj4Dw8AAAEAoHz4+A8PAAABALB8"
    "+PgPDwAAAQDAfPj4Dw8AAAEA0Hz4+A8PAAABAOB8+PgPDwAAAQDwfPj4Dw8AAAEAEJz4+A8PAAAB"
    "AACM+PgPDwAAAQAQjPj4Dw8AAAEAIIz4+A8PAAABADCM+PgPDwAAAQBAjPj4Dw8AAAEAUIz4+A8P"
    "AAABAGCM+PgPDwAAAQBwjPj4Dw8AAAEAgIz4+A8PAAABAJCM+PgPDwAAAQCgjPj4Dw8AAAEAsIz4"
    "+A8PAAABAMCM+PgPDwAAAQDQjPj4Dw8AAAEA4Iz4+A8PAAABAPCM+PgPDwAAAQAgnPj4Dw8AAAkA"
    "RVAC0T/JK0EFFAkACAyAchTREmMYxwNlE9IA5BPXMDQAiRPXIOAwNACLPuB7IAIiIOB7IAESI2YI"
    "dhDhVGB7IAImEEH6jwR2iHIBdENgBYjkiwjSAeACIgISBBIGEgsACBIJAAQMJPhIDDRFgIAAAICA"
    "AIBODDCtUkFBQ0VEICAgICAgICAgIEFIQVJBSEFSICAgICAgICAxVjAuKzEgICAgICAgICAgQU1T"
    "VFJVIEkgICAgICAgIEFNU1RSVSBJUkFBUkdOIEUI0AJgCCAAiQFxAXFo4AMxA4kRLATQK0AJAANh"
    "ESwD0CtACQAEDCj4CQw0CAkMUAggyBeLDdIiYigiDYlCYhmTOCIDixmQTAIoIgWJE5BNAhKQJQQH"
    "oAHjE2AQyADjAokBoAHjAOMC0itCCQAEDCj4Bwy+hQAgDgISAgoCEtAJoAkAEtAGoAkAEdADoAkA"
    "EdAAoAkAC9ESYRghAYsrQAkAhi+WL6YvIk9DaFNpA2oLSgkAg2QLSpNlJk/2avZpCwD2aAkABAwo"
    "+AgM4PgIDAD8CAzA/AgMIP8e0iJiKCIMizJiKCIGix7UQGIoIgKLHdIrQgkAHNIrQgkAGNZiYAgg"
    "+IsV1mJgAIgKifOvCQAA4BrSAiIa0gAiGtIAIuqvCQAB4AImMmUKoAF1AuACJgHgEtICIhLSACIS"
    "0gAiAOUL1P/hCOcK1nImCtALQFIkCtArQAkABAwo+AQMLPgEDDD4UQxMXAcM2GoHDPBqSAwcIEgM"
    "mPUHDLABBwz6ak4MPKxIDH8iUQzcbwzTMmM4IwaLDdMwYigiDosM0ytDCQAJ0zJjOCMHiwbTMmMB"
    "4iIzAokI0ytDCQAG0ytDCQAEDCj4BAws+AQMMPhRDExcCQzIZQkM4GUJDORlCwAJAITREVIA5ygi"
    "DYk44AcCGgOB0AwzMmAIIAWJEmAMYDFTADMAiwHnfdYSYWFQeCcGiwggAokE4DKgARYLAAkACCAE"
    "iQSIAoliYhAyKIkcYnTTIeAxZSA1BIkQQPqPDHMLAAkAFi82L2YvIk80hAxgDDBt0R0AbdQBJG3Q"
    "C0AJACZP9mb2Y/ZhCCABiwsACQASJjUWAOESFhMWFBYB4AEWYVABiAmLYlEgcaqSIjECi6iRAuIh"
    "Fh2gEhYCiAiLY1EBcRMWPOIiMRSLA+ISoCEWA4gGi2RRlJIiMQuJAXEJoBQWYlEh4iIxAokA4QsA"
    "ERbgcRIWAeALAAYWSNZmUAggOYkA4AYWhi+WL6Yvti8iT2NoStERYAYvStIiYiEhglAA62+REDAE"
    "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"
    "nAODYQxxEYUNZVglEYkQYP+IBokgMASJ/ogHiwLgIjAEixGE/4gGiTAwBIkMceqvCQCArwkAktoW"
    "GoSFAYgKi5Dao9ACZ6RQgDABiYQadRqlUHNmCDZTYWgxEUEDiYSFCCDmiQDhh9AOIRoBKUEJQRNk"
    "5LAJAANn4bAJAANm3rAJAANiQ2Mw4DgjAokMMwGgCQAg4yDhEDMBiygiAokMMgGgCQAg4gw2DDcz"
    "YWNjLuRzZXbWd9fSsAkAcdqmVwR3gmIA4XfWEiZ31mJgCCABif9wAiZp1HTbYOVcNUJgCCA4iUFQ"
    "IDA1i0TgTQMRQwCJAOOxYA1gBjMAizErYOAIQL0GbWY1CzY2Dotk1mJgsDAEiWTQAmAIIAaLsiZi"
    "1h7gOCMAiwDgAiZPhANmc2mUYP+IHIlgMPqLhYUNYAggAolCZggmE4kBcVbWYmAIIA6LDaCyJgDm"
    "YStg4AhAZQtP1mJgsDADiwDgAiZO1gImAntk4AwwDDQQRbCLGCEGi6ZQp1IAMgSJAOQ7oADlplAH"
    "GkPWYmmYKQGLQtZiaQDjAOIA5JgpF4mRYi1iYOAIQJ0DPWMoIg+JM2EIQQhBCEFA5SIxA4soMQF0"
    "EEX5i0gkAos4IwCJAeQy1mJgADkEiZgpAok21Q2gCQA01Q/gBjMIizHVM2AMMCYwA4ss1SIzAIks"
    "1SXWCOcg4BVEBYsI4RM0Ao0X4ENgD3BbIAImBHb4dBBH8Isn1wHgAicV2gHgAxomT/Zr9mr2afZo"
    "CwAJABLRQ2IeIhoBKUEJQQFBE2AIQBwwDDBDYggyE2QLACNgGdALIRImCyIhFgsjMhYLJEMWCyVU"
    "FgHgCwACJ0sMnHwEDKzlBAwA+AAAq6oAAM3MSAzYS04MwK1IDGhLSAxcSwQMmPgEDJz4BAyg+AQM"
    "AP2AIAAgQCAAgICAAAAggAAQcCAAgE4MuK2AgACAfQwAcAQM5NRIDMRXIk8H0AtACQAIIAaLBdES"
    "YRghAokE0QHiICEmTwsACQAHDMBsfgzwCU4MlKwJ0RJgCCAFiQjSImAKiAmJAOACIYYvDOCWL2No"
    "pi8E0StBBwULAADgBAyc5EgMmPUNDMx/AAAAAGTgAjQHi0NgfIgCixPQK0AC5AsAAeBGLyJPEdAL"
    "QAkA8VD5cAfhFjALiQNhDsccBAzQC0AJAPFQAcgt5AeLBqAu5PhwA+EWMASJ8VQYdAXQC0AJACZP"
    "CwAEfwkABgxAwAYM4MAGDIDBIiEjJSQjIyUG0RJgCCADiQXSImAKiAKJBNArQAkACwAA4AkABAyc"
    "5EgMmPUIDMCMIk8W0AtACQAIICOJFNESYRghH4kT0QHgAiGGL5YvEtgB6Qh4gYSTcAThFjAEiRDQ"
    "C0CTZADgACgBeQjgADnwiwrRAOAF6QAhEEn8jwZx9mn2aAHgJk8LAAkACQAJDDApfgzwCQQMnORO"
    "DFSsUQy5TwUM2P4KDCDfmAC0AAAAAAD/ABAO/w3///////8AAAAA//////////8AAAAA////////"
    "//8AAAAA//////////8AAAAA//////////8LDPASmAC0AAAAAAD/ABAO/wD///////8AAAAA////"
    "//////8AAAAA//////////8AAAAA//////////8AAAAA//////////8LDPCfmAC0AAAAAAABADAq"
    "/wD///////8AAAAA//////////8AAAAA//////////8AAAAA//////////8AAAAA//////////8L"
    "DDDTVAC0AAAAAAABAKQfMzL///////8DADAqIyIlJP////8FACAc/wX///////8AAAAA////////"
    "//8AAAAA//////////8MDLAcmAC0AAAAAAABADAq/wD///////8BASAc/wH///////8AAAAA////"
    "//////8AAAAA//////////8AAAAA//////////8MDLBnVAC0AAAAAAABAKQf/z7///////8DADAq"
    "/zD///////8FACAc/wD///////8AAAAA//////////8AAAAA//////////8MDKC5mAC0AAAAAAAB"
    "ABAO/zj///////8DADAq/xr///////8FADAq/wD///////8CKjAq/yr///////8AAAAA////////"
    "//8KDMD5mAC0AAEAAAABAAUM/wD///////8AAAAA//////////8AAAAA//////////8AAAAA////"
    "//////8AAAAA//////////8LDHAvmAC0AAEAAIABABIM/wD///////8AAAAA//////////8AAAAA"
    "//////////8AAAAA//////////8AAAAA//////////8LDFBLmAC0AAEAAAABAFAK/wD///////8A"
    "AAAA//////////8AAAAA//////////8AAAAA//////////8AAAAA//////////8LDFCAmAC3AAEA"
    "AAABAB4P/wD///////8AAAAA//////////8AAAAA//////////8AAAAA//////////8AAAAA////"
    "//////8LDJBomAC0AAEAAAABACYW/wD///////8AAAAA//////////8AAAAA//////////8AAAAA"
    "//////////8AAAAA//////////9+DNCRoAC4AAIAAAABARAO/wH///////8DARgV/wH///////8A"
    "AAAA//////////8AAAAA//////////8AAAAA//////////9/DPSLWAC4AAIAAAABAKQf/wD/////"
    "//8DACAc/wD///////8AAAAA//////////8AAAAA//////////8AAAAA//////////9/jCQ3oAC4"
    "AAIAAAABACAc/wD///////8DADAq/wD///////8AAAAA//////////8AAAAA//////////8AAAAA"
    "//////////9/jFAMoAC4AAIAAAABABAO/wD///////8DACAc/wD///////8FADAq/wD///////8A"
    "AAAA//////////8AAAAA//////////9+DMRSoAC4AAIAAAABABgV/wD///////8DACAc/wD/////"
    "//8AAAAA//////////8AAAAA//////////8AAAAA//////////9+jBzOoAC4AAIAAAABABAO/wD/"
    "//////8DACAc/wD///////8FADAq/wD///////8AAAAA//////////8AAAAA//////////9+jPT8"
    "oAC4AAIAAAABBDAq/wT///////8DBBAO/wT///////8B/iAcAQD/Av////8D/jAqAQD/Av////8A"
    "AAAA//////////8AAAAASFRTSVAgT1JFSlRDSSAAUwAAAAAAAAAAAAAAAHAgAIBOVUZPSUZJQ0xB"
    "QSBETkkgIFNPTgBUAAAAAAAAcCAAgEZBSUZJTFRBREVXIFRJLEhFIEROUk9FUwBEAABwIACAWUIg"
    "LFJPQSBUVU9ISVJFWiBEWUIAAAAAAAAAAHAgAIBBQ0VWIC5MQSBMSVJIR1NUVCAgT0hUAEUAAAAA"
    "cCAAgFJPR0lOSUxBRyBNQSBFTkEgRFRJAFMAAAAAAABwIACAU0FPU0lDVEFERUkgVE5MRUVMVENB"
    "VQBMAAAAAHAgAIBSUFBPUkVZVFIgTUVJQSBOSVdIVAAAAAAAAAAAcCAAgEhUSUUgUkVSUFNDRUlU"
    "RVZSIEdJVEgAUwAAAABwIACAT0hETFJFLlMAAAAAAAAAAAAAAAAAAAAAAAAAAHAgAIAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAcCAAgCAgICAgIEFIRVZGIE5VISEgISAgICAgIAAAAAAgcAAQ"
    "MDI2MjEvLzIwM1MgQ0VFUiBUQU1TVFJVIEkxQjExAAAAAAAAT04gVE9GIFJBU0VMAAAAAAYMTPwG"
    "DHAQBAwEzQYMnNIGDHAQBAyYwAYMRNAHDNB7BAxMxgYMBM8Ti07aE4sB0AYMCM+gYDPJK0AJAAYM"
    "DM8BiAKPBAy0wAkMKAgQfwFxEH8H0AkMLAgdYGiIK0AJAAkMSAgJAAkABAwExwcMyGoyYigiHdQr"
    "RAcMzGoQj/Nu824JAAcMQGtRDExcBAzcxwkMwGUM0zBiDNMrQwkMxGUoIguLCQALiwkM9GVRDExc"
    "BAyMyAcMhAEHDNB7BAzcyAYMqHoODKQJBAwI6wYMtHoNDFj2BAyI7AYM1Hk22AXmNtgA5gYMxHoO"
    "DCQLBAyo7AYM1Hk22AXmNtgE5gYMIHoo1BDmKNQP5gYMONAODKgPBAys7AcMqIVMARNgTAFz0wcM"
    "rIUgyQggK0MTYAcMeIcJAAkABAw0xw4MJCsIDOD4BAyAxw4MRCsIDAD8BAyGxw4MZCsIDMD8BAyM"
    "xw4MhCsIDCD/BAySxw4MxCsJDAAABAwU2gcMAINzYEDJc2Aq0AcMBIMIIEmJK0BzYAcMrIMJAAkA"
    "BAzI2QcMmEUHDPDdBAxw2QYMHPUHDEDPBAxk0gYMMA0FDGQXBAzMzQcM/EgHDPDdBAxw2QYMSCcG"
    "DNAWBAxQ1QgMwG2BVQF6AtUBeggMzG0JAAkABAzUwQ0MhEoJAAkAAdArQA0MjEoJAAkABAzwwQ0M"
    "1EgJAAkAAdArQA0M3EgJAAkABAzswQ0MxDgJAAkAAdArQA0MzDgJAAkABAx4ww0MxEkIDIByBAw8"
    "xg0MBKBcTHwMXExkDA0MCKBsfHwMbHxkDA0MaKAJAAkA+68j5A0MNFQJAAkAAdArQA0MOFQJAAkA"
    "/nQJAA0MPFQJAAkABAyg5A0MhKcJAAkAAdArQA0MiKcJAAkAZHQJAA0MjKcJAAkABAyg5AkMpFwJ"
    "DJBwBAy4wQkMtGZ45RjVeOUY0gkMuGYA4yaXC0IJAAkMvGbw5BfSCCAViQkMwGYA4AHmeOBfoQkM"
    "xGZeCZgpBwgJAAkMGGdRDCgLBAy4wQ0MKHVODDysBAyI+AYM3JoACEsGAAgnBwYMiL//4lTh/+JV"
    "4QcMeAgBelTjAXpV4wgMeBpU4zYxVeM2MQYMuL//4i3h/+Iu4QcMFAkBei3kAXou5AcMtPst4zYy"
    "LuM2MgcMFPwt4iY2LuImNg4MBCIHDKBxfgxcDQ4MLCIHDMBsBAw85A4M4CEJDDApBAw45Q0MUIEI"
    "DMCMBAwQ5Q0MwH+GLwzgAdArQA0MxH+WL2NoCQAJAA0MyH+mLwcFBAxo5AkMxFcHDKBsfgwwDQgM"
    "7CABH5OvAR+JUQgM8CA4UQkAEmEg4AgM9CAJAAkAAjEAiQgM+CAJAAkAA2GNrwgM/CAJAAkACQAJ"
    "AA0M3O4AADoBAADwGw0MVOwAAGoLAADgEA0MpOwAAHwBAAB4Cw0MqOwAAGQDAAD4DA0M4O4AAIoB"
    "AAC4FA0MxOwAACwCAADwDw0MzOwAACgCAAD4Dw0M6OwAAJgAAADECw0M5O4AAIoBAACwDg0MRO0A"
    "AAIDAABCDw0MSO0AAAwDAAD4EA0MTO0AACQDAAAsFg0M6O4AAIgBAABgEg0MjO0AAHoHAABIFA0M"
    "kO0AAOIAAACcDA0MmO0AAEYBAAB8CQ0M7O4AADoBAAA+Gw0MrO0AAOIDAADWFA0M9O4AAIoBAADG"
    "Dg0MAO8AADoCAADQEQ0M8O4AAIoBAABQGA0MEO8AANACAAC4Ew0MFO8AAAIDAAAuEw0MGO8AADYD"
    "AAD8Dw0M+O4AAIoBAAA4HQ0MhO////j/AAB8Dg0M4O////j/AAB4Dw0M5O////j/AADYFg0MEOwA"
    "AIICAACCBg0MKO0AAOoHAABcBA0MvOwAAD4CAADmBg0MCOwAAC4GAABKBw0MBOz///j/AACiCQAA"
    "AAA=")),
]


# MiSTer MRA (the matsuri_u4 CRC is filled in from PATCHED_CRC when written)
MRA_TEMPLATE = """<!--
  ikacore_CV1k MRA - Muchi Muchi Pork! Secret Matsuri (2026/12/30 B111).
  Converted from the community MRA (same set, zip names, CRCs and
  <about>) to the DDR3-direct delivery format, 2026-09-17.

  DELIVERY: the NAND and YMZ images do not stream over the ioctl/SPI
  lane.  Both roms carry an `address=` attribute, so Main_MiSTer
  assembles them and memcpys them straight into DDR3; the fabric sees
  only a download pulse for those two.  Only u4 streams, so the ioctl
  lane carries 4 MiB instead of the old 152 MiB.  Needs a Main_MiSTer
  that parses `address` (2021 or later).  Rationale and evidence:
  docs/mra_ddr3_direct_upload_plan.md.

  Rom order is deliberate - DDR3 first, index 0 LAST.  Index 0's download
  is what finally releases the CPU, so every image is in place before the
  core runs, and any spurious run in an inter-rom gap is wiped by the u4
  download's own reset hold.

    <rom index="1">  DDR3 0x34400000  u2  NAND dump incl. spare (132 MiB,
                                          exact size)
    <rom index="2">  DDR3 0x3C800000  u23 YMZ chip 0, zero-padded to the
                                          8 MiB slot
                     DDR3 0x3D000000  u24 YMZ chip 1, zero-padded to the
                                          8 MiB slot
    <rom index="0">  ioctl stream     u4  program NOR x2 (2 MiB file listed
                                          twice = the undecoded-A21 mirror
                                          the boot ROM expects)
-->
<misterromdescription>
    <about author="ika-musume" source="https://github.com/ika-musume/ikacore_CV1k"/>
    <name>Muchi Muchi Pork! Secret Matsuri (2026/12/30 B111)</name>
    <setname>mmporkmat</setname>
    <year>2026</year>
    <manufacturer>Cave</manufacturer>
    <category>Shooter</category>
    <rbf>ikacore_CV1k</rbf>

    <rom index="1" address="0x34400000" zip="mmporkmat.zip" md5="none">
        <part name="matsuri_u2" crc="76279654"/>
    </rom>

    <rom index="2" address="0x3C800000" zip="mmporkmat.zip" md5="none">
        <part name="matsuri_u23" crc="2474a2f0"/>
        <part repeat="0x400000">00</part>
        <part name="u24" crc="ce83d07b"/>
        <part repeat="0x400000">00</part>
    </rom>

    <nvram index="3" size="135680"/>

    <rom index="0" zip="mmporkmat.zip" md5="none">
        <part name="matsuri_u4" crc="46e49547"/>
        <part name="matsuri_u4" crc="46e49547"/>
    </rom>

    <buttons names="Rapid Shot,Lard Attack,Bombu,-,Start,Coin,Test,Service,Save State" default="A,B,X,-,Start,R,L,Select"/>
</misterromdescription>
"""


# --- god_glyphs: begin (copied into ../patch.py by update_patchers.py; Python standard library only) ---
# Builds the FEVER counter digits from the user's own Xbox 360 Muchi Muchi Pork! Games-on-Demand package
# (a .zip or .7z holding D51AAA66751AC42DD8A0 and D51AAA66751AC42DD8A0.data/DataNNNN, any folder, any name).
# Nothing of the game is stored in the patch: the digits are cut from the package at patch time.
#
# Steps: archive -> GOD data files (hash blocks skipped) -> XDVDFS disc image -> MPD100.bin (Cave archive,
# one stored entry: the graphics data) -> chunk 1610 (the 360 counter digits) -> decode (Cave LZSS + dictionary,
# the same format as the arcade NAND) -> 10 digits cut from fixed cells -> shrunk (integer area average,
# 1-bit transparency) -> big-endian ARGB1555 words, laid out as GLYPH_LAYOUT says, followed by a gold glow
# (halo) for each digit, drawn additively under it.
import struct, zipfile, lzma, re

GOD_ID = 'D51AAA66751AC42DD8A0'
GLYPH_SHEET = 1610
GLYPH_CELLS = {8: (2, 0), 9: (2, 64), 4: (82, 0), 5: (82, 64), 6: (82, 128), 7: (82, 192),
               0: (162, 0), 1: (162, 64), 2: (162, 128), 3: (162, 192)}
GLYPH_CW, GLYPH_CH = 76, 64                 # cell size in the sheet (native, rotated orientation)
GLYPH_SIZES = [(17, 14)]     # (w, h) of the counter digits (the layout allows more sizes; one is used)
GLYPH_STRIDE = 24     # each digit is stored (and uploaded) 24 px wide: the blitter upload width must be a multiple
                      # of 8 like all the game's own uploads (the MiSTer core froze on 17-23 px uploads)
GLYPH_FILE_OFF = 0x1F3800   # where the digits go in the u4 (right after the patch code's 14 KB)
GLOW_PAD = 3                # the glow reaches 3 px past the digit; glow images are (w+6) x (h+6),
GLOW_W, GLOW_H = GLYPH_SIZES[0][0] + 2 * GLOW_PAD, GLYPH_SIZES[0][1] + 2 * GLOW_PAD   # stored 24 px wide
# glow colour (5-bit R, G, B) by squared distance to the nearest digit pixel; further away = transparent
GLOW_LEVELS = {0: (20, 15, 3), 1: (18, 13, 3), 2: (15, 11, 2), 4: (11, 8, 2), 5: (9, 6, 1), 8: (6, 4, 1), 9: (4, 3, 1)}
BLK = 0x1000
PER_FILE = 203 * 204


def glyph_layout():
    """[(w, h, byte offset of digit 0)] per size; digit d of a size is at offset + d * GLYPH_STRIDE * h * 2
    (rows of GLYPH_STRIDE pixels, the columns past w transparent)."""
    out, off = [], 0
    for w, h in GLYPH_SIZES:
        out.append((w, h, off))
        off += 10 * GLYPH_STRIDE * h * 2
    return out, off


GLYPH_LAYOUT, GLOW_OFF = glyph_layout()        # glow images follow the digits: digit d at GLOW_OFF + d * 24 * GLOW_H * 2
GLYPH_BYTES = GLOW_OFF + 10 * GLYPH_STRIDE * GLOW_H * 2


def _glow(px, w, h):
    """Glow image (GLOW_W x GLOW_H, rows padded to GLYPH_STRIDE) around one digit (w x h pixels)."""
    pts = [(x, y) for y in range(h) for x in range(w) if px[y * w + x] & 0x8000]
    # only outside the digit: flood fill from the image border through non-digit pixels (holes stay dark)
    solid = set((x + GLOW_PAD, y + GLOW_PAD) for x, y in pts)
    outside, todo = set(), [(x, y) for x in range(GLOW_W) for y in (0, GLOW_H - 1)] +         [(x, y) for y in range(GLOW_H) for x in (0, GLOW_W - 1)]
    while todo:
        x, y = todo.pop()
        if (x, y) in outside or (x, y) in solid or not (0 <= x < GLOW_W and 0 <= y < GLOW_H):
            continue
        outside.add((x, y))
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    out = []
    for y in range(GLOW_H):
        for x in range(GLYPH_STRIDE):
            v = 0
            if (x, y) in outside:
                cx, cy = x - GLOW_PAD, y - GLOW_PAD
                d = min(((cx - a) ** 2 + (cy - b) ** 2 for a, b in pts), default=99)
                c = GLOW_LEVELS.get(d)
                if c:
                    v = 0x8000 | (c[0] << 10) | (c[1] << 5) | c[2]
            out.append(v)
    return out


class _Stream:
    """Forward-only reader over one archive member, reopened when a read goes backwards."""
    def __init__(self, opener):
        self.opener = opener
        self.fh = None
        self.pos = 0

    def read_at(self, off, n):
        if self.fh is None or off < self.pos:
            self.fh = self.opener()
            self.pos = 0
        while self.pos < off:
            k = len(self.fh.read(min(off - self.pos, 1 << 20)))
            if not k:
                raise ValueError('a GOD data file is shorter than expected')
            self.pos += k
        data = self.fh.read(n)
        self.pos += len(data)
        if len(data) != n:
            raise ValueError('a GOD data file is shorter than expected')
        return data


def _data_re():
    return re.compile(r'(^|/)' + GOD_ID + r'\.data/Data(\d{4})$', re.I)


class _ZipSource:
    def __init__(self, path):
        self.z = zipfile.ZipFile(path)
        names = [n.replace('\\', '/') for n in self.z.namelist()]
        real = dict(zip(names, self.z.namelist()))
        rx = _data_re()
        self.has_pkg = any(n.split('/')[-1].upper() == GOD_ID for n in names)
        self.datas = sorted((n for n in names if rx.search(n)), key=lambda n: int(rx.search(n).group(2)))
        self.streams = [_Stream(lambda m=real[n]: self.z.open(m)) for n in self.datas]


# ---- 7z (only what is needed to stream the data files out of an LZMA / LZMA2 archive) ----
class _SevenZip:
    def __init__(self, path):
        self.f = open(path, 'rb')
        sh = self.f.read(32)
        if sh[:6] != b"7z\xbc\xaf\x27\x1c":
            raise ValueError('not a 7z file')
        nh_off, nh_size = struct.unpack_from('<QQ', sh, 12)
        self.f.seek(32 + nh_off)
        self.b = self.f.read(nh_size)
        self.p = 0
        t = self._byte()
        if t == 0x17:
            s = self._streams()
            fo = s['folders'][0]
            self.f.seek(32 + s['packpos'])
            packed = self.f.read(s['packsizes'][0])
            self.b = self._decode_folder(fo, packed, fo['sizes'][-1])
            self.p = 0
            t = self._byte()
        if t != 1:
            raise ValueError("this 7z's header can't be read")
        self.main = None
        self.files = []
        while True:
            t = self._byte()
            if t == 0:
                break
            if t == 2:
                while self._byte():
                    self.p += self._num()
            elif t == 3:
                self._streams()
            elif t == 4:
                self.main = self._streams()
            elif t == 5:
                self._files()
            else:
                self.p += self._num()

    def _byte(self):
        v = self.b[self.p]
        self.p += 1
        return v

    def _num(self):
        first = self._byte()
        mask, v = 0x80, 0
        for i in range(8):
            if not first & mask:
                return v + ((first & (mask - 1)) << (8 * i))
            v |= self._byte() << (8 * i)
            mask >>= 1
        return v

    def _bits(self, n, all_check):
        if all_check and self._byte():
            return [True] * n
        out, cur = [], 0
        for i in range(n):
            if not i & 7:
                cur = self._byte()
            out.append(bool(cur & (0x80 >> (i & 7))))
        return out

    def _digests(self, n):
        d = self._bits(n, True)
        self.p += 4 * sum(d)
        return d

    def _streams(self):
        s = {'packpos': 0, 'packsizes': [], 'folders': [], 'subsizes': None}
        while True:
            t = self._byte()
            if t == 0:
                break
            if t == 6:
                s['packpos'] = self._num()
                n = self._num()
                while True:
                    k = self._byte()
                    if k == 0:
                        break
                    if k == 9:
                        s['packsizes'] = [self._num() for _ in range(n)]
                    elif k == 10:
                        self._digests(n)
                    else:
                        self.p += self._num()
            elif t == 7:
                if self._byte() != 11:
                    raise ValueError("this 7z's header can't be read")
                nf = self._num()
                if self._byte():
                    raise ValueError("this 7z's header can't be read")
                for _ in range(nf):
                    coders, tin, tout = [], 0, 0
                    for _ in range(self._num()):
                        fl = self._byte()
                        cid = self.b[self.p:self.p + (fl & 15)].hex()
                        self.p += fl & 15
                        ni = no = 1
                        if fl & 0x10:
                            ni, no = self._num(), self._num()
                        pr = b''
                        if fl & 0x20:
                            k = self._num()
                            pr = self.b[self.p:self.p + k]
                            self.p += k
                        coders.append((cid, pr))
                        tin += ni
                        tout += no
                    for _ in range(tout - 1):
                        self._num()
                        self._num()
                    npk = tin - (tout - 1)
                    if npk > 1:
                        for _ in range(npk):
                            self._num()
                    s['folders'].append({'coders': coders, 'tout': tout, 'sizes': [], 'nsub': 1, 'crc': False})
                while True:
                    k = self._byte()
                    if k == 0:
                        break
                    if k == 12:
                        for fo in s['folders']:
                            fo['sizes'] = [self._num() for _ in range(fo['tout'])]
                    elif k == 10:
                        for fo, d in zip(s['folders'], self._digests(nf)):
                            fo['crc'] = d
                    else:
                        self.p += self._num()
            elif t == 8:
                k = self._byte()
                if k == 13:
                    for fo in s['folders']:
                        fo['nsub'] = self._num()
                    k = self._byte()
                subs = []
                for fo in s['folders']:
                    if not fo['nsub']:
                        continue
                    tot, acc = fo['sizes'][-1], 0
                    for _ in range(fo['nsub'] - 1):
                        v = self._num() if k == 9 else 0
                        subs.append(v)
                        acc += v
                    subs.append(tot - acc)
                if k == 9:
                    k = self._byte()
                while k:
                    if k == 10:
                        self._digests(sum(0 if (fo['nsub'] == 1 and fo['crc']) else fo['nsub'] for fo in s['folders']))
                    else:
                        self.p += self._num()
                    k = self._byte()
                s['subsizes'] = subs
            else:
                raise ValueError("this 7z's header can't be read")
        if s['subsizes'] is None:
            s['subsizes'] = [fo['sizes'][-1] for fo in s['folders']]
        return s

    def _files(self):
        n = self._num()
        empty = [False] * n
        names = []
        while True:
            t = self._byte()
            if t == 0:
                break
            size = self._num()
            end = self.p + size
            if t == 14:
                empty = self._bits(n, False)
            elif t == 17:
                self._byte()
                raw = self.b[self.p:end]
                names = raw.decode('utf-16-le').split('\0')[:n]
            self.p = end
        self.files = [(names[i].replace('\\', '/') if i < len(names) else '', empty[i]) for i in range(n)]

    @staticmethod
    def _filters(coders):
        out = []
        for cid, pr in reversed(coders):
            if cid == '21':
                out.append({'id': lzma.FILTER_LZMA2, 'dict_size': _lzma2_dict(pr[0])})
            elif cid == '030101':
                d = pr[0]
                out.append({'id': lzma.FILTER_LZMA1, 'lc': d % 9, 'lp': (d // 9) % 5, 'pb': d // 45,
                            'dict_size': struct.unpack_from('<I', pr, 1)[0]})
            elif cid == '00':
                continue
            else:
                raise ValueError("this 7z uses a compression the patcher can't read; re-pack it with LZMA or LZMA2")
        return out

    def _decode_folder(self, fo, packed, size):
        d = lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=self._filters(fo['coders']))
        return d.decompress(packed, size)

    def opener(self, index):
        """Return a function that opens file `index` as a forward stream."""
        m = self.main
        # file -> (folder, offset in folder's output, size)
        fi = si = 0
        packpos = 32 + m['packpos']
        folder_pack = []
        for fo in m['folders']:
            folder_pack.append(packpos)
            packpos += m['packsizes'][len(folder_pack) - 1] if len(folder_pack) - 1 < len(m['packsizes']) else 0
        place, sub_left, off = {}, 0, 0
        for i, (name, isempty) in enumerate(self.files):
            if isempty:
                continue
            while sub_left == 0:
                sub_left = m['folders'][fi]['nsub']
                if sub_left == 0:
                    fi += 1
                else:
                    off = 0
                    cur_folder = fi
                    fi += 1
            place[i] = (cur_folder, off, m['subsizes'][si])
            off += m['subsizes'][si]
            si += 1
            sub_left -= 1
        folder, start, size = place[index]
        fo = m['folders'][folder]
        path, pk = self.f.name, folder_pack[folder]
        filters = self._filters(fo['coders'])

        class S:
            def __init__(s):
                s.fh = open(path, 'rb')
                s.fh.seek(pk)
                s.dec = lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=filters)
                s.buf = b''
                s.skip = start
                s.left = size

            def _more(s):
                while not s.buf:
                    if s.dec.eof:
                        return False
                    chunk = s.fh.read(1 << 20) if s.dec.needs_input else b''
                    s.buf = s.dec.decompress(chunk, 1 << 22)
                    if not s.buf and s.dec.needs_input and not chunk:
                        return False
                return True

            def read(s, n):
                out = bytearray()
                while s.skip and s._more():
                    k = min(s.skip, len(s.buf))
                    s.buf = s.buf[k:]
                    s.skip -= k
                n = min(n, s.left)
                while len(out) < n and s._more():
                    k = min(n - len(out), len(s.buf))
                    out += s.buf[:k]
                    s.buf = s.buf[k:]
                s.left -= len(out)
                return bytes(out)
        return S


def _lzma2_dict(b):
    if b >= 40:
        return 0xFFFFFFFF
    return (2 | (b & 1)) << (b // 2 + 11)


class _SevenZipSource:
    def __init__(self, path):
        sz = _SevenZip(path)
        rx = _data_re()
        self.has_pkg = any(n.split('/')[-1].upper() == GOD_ID and not e for n, e in sz.files)
        idx = [(i, n) for i, (n, e) in enumerate(sz.files) if not e and rx.search(n)]
        idx.sort(key=lambda t: int(rx.search(t[1]).group(2)))
        self.datas = [n for _, n in idx]
        self.streams = [_Stream(sz.opener(i)) for i, _ in idx]


def open_god(path):
    with open(path, 'rb') as f:
        sig = f.read(6)
    if sig[:4] == b"7z\xbc\xaf":
        src = _SevenZipSource(path)
    elif sig[:2] == b'PK':
        src = _ZipSource(path)
    else:
        raise ValueError(path + " isn't a .zip or .7z file")
    missing = []
    if not src.has_pkg:
        missing.append(GOD_ID)
    if not src.datas:
        missing.append(GOD_ID + '.data/DataNNNN')
    if missing:
        raise ValueError('not found in ' + path + ': ' + ' and '.join(missing) +
                         '. Is it the Muchi Muchi Pork! Xbox 360 GOD package?')
    return src


class _Disc:
    def __init__(self, src):
        self.src = src

    def read(self, off, size):
        out = bytearray()
        while size > 0:
            block, inner = divmod(off, BLK)
            f, b = divmod(block, PER_FILE)
            group, k = divmod(b, 204)
            n = min(size, BLK - inner)
            out += self.src.streams[f].read_at((1 + group * 205 + 1 + k) * BLK + inner, n)
            off += n
            size -= n
        return bytes(out)

    def find(self, name):
        if self.read(0x10000, 20) != b'MICROSOFT*XBOX*MEDIA':
            raise ValueError("that GOD package doesn't hold an Xbox disc image")
        sec, size = struct.unpack('<II', self.read(0x10014, 8))
        data = self.read(sec * 0x800, size)
        stack = [0]
        while stack:
            o = stack.pop()
            if o * 4 + 14 > len(data):
                continue
            l, r, s, sz, attr, nl = struct.unpack_from('<HHIIBB', data, o * 4)
            if l == 0xFFFF:
                continue
            if data[o * 4 + 14:o * 4 + 14 + nl].decode('latin-1').lower() == name.lower() and not attr & 0x10:
                return s, sz
            if l:
                stack.append(l)
            if r:
                stack.append(r)
        raise ValueError(name + " wasn't found in the GOD package. Is it Muchi Muchi Pork!?")


def decode_chunk(c):
    """Muchi Muchi Pork! graphics chunk (arcade NAND / 360 MPD100.bin) -> list of 16-bit words."""
    out_bytes, tokens, ndict, bits, ecmd = struct.unpack_from('>IIHHI', c, 0)
    dic = struct.unpack_from('>%dH' % ndict, c, 16)
    cmd = 16 + 2 * ndict
    flg = cmd + ecmd
    lit = flg + (tokens + 7) // 8
    idx = bytearray()
    for t in range(tokens):
        if (c[flg + (t >> 3)] >> (7 - (t & 7))) & 1:
            v = (c[cmd] << 8) | c[cmd + 1]
            cmd += 2
            d = v >> 5
            for _ in range((v & 31) + 3):
                idx.append(idx[-d])
        else:
            idx.append(c[lit])
            lit += 1
    n = out_bytes // 2
    if bits == 0:
        return list(struct.unpack_from('>%dH' % n, bytes(idx), 0))
    px, acc, nb, mask = [], 0, 0, (1 << bits) - 1
    for b in idx:
        acc = ((acc << 8) | b) & 0xFFFFFFFF
        nb += 8
        while nb >= bits and len(px) < n:
            nb -= bits
            px.append(dic[(acc >> nb) & mask])
    return px


def god_sheet(path, index=GLYPH_SHEET):
    """(width, height, ARGB1555 pixels) of one graphics sheet from the GOD package."""
    disc = _Disc(open_god(path))
    sec, size = disc.find('MPD100.bin')
    base = sec * 0x800
    hdr = disc.read(base, 0x24 + 0x114)
    if struct.unpack_from('>I', hdr, 0)[0] != 0xC0090117:
        raise ValueError('MPD100.bin is not a Cave archive')
    flags, usize, csize, off = struct.unpack_from('>IIII', hdr, 0x24)
    if flags != 0:
        raise ValueError('MPD100.bin is in an unexpected format')
    rom = base + off
    count = struct.unpack('>I', disc.read(rom, 4))[0]
    if index >= count:
        raise ValueError('MPD100.bin has too few graphics')
    _, o, n, _ = struct.unpack('>IIII', disc.read(rom + 4 + index * 16, 16))
    px = decode_chunk(disc.read(rom + 4 + count * 16 + o, n))
    w, h = px[6] + 1, px[7] + 1
    return w, h, px[8:8 + w * h]


def _shrink(cell, cw, ch, w, h):
    """Integer area average: target pixel (x, y) covers source columns [x*cw//w, ((x+1)*cw+w-1)//w) and the
    same for rows; opaque when at least half of those source pixels are, colour = mean of the opaque ones."""
    out = []
    for y in range(h):
        y0, y1 = y * ch // h, ((y + 1) * ch + h - 1) // h
        for x in range(w):
            x0, x1 = x * cw // w, ((x + 1) * cw + w - 1) // w
            r = g = b = cnt = 0
            for yy in range(y0, y1):
                row = yy * cw
                for xx in range(x0, x1):
                    v = cell[row + xx]
                    if v & 0x8000:
                        r += (v >> 10) & 31
                        g += (v >> 5) & 31
                        b += v & 31
                        cnt += 1
            tot = (y1 - y0) * (x1 - x0)
            if cnt * 2 >= tot and cnt:
                out.append(0x8000 | ((r // cnt) << 10) | ((g // cnt) << 5) | (b // cnt))
            else:
                out.append(0)
    return out


def build_glyphs(god_path):
    """Bytes for the glyph area of the patched u4 (big-endian words, GLYPH_LAYOUT order)."""
    sw, sh, px = god_sheet(god_path)
    if (sw, sh) != (240, 256):
        raise ValueError('graphic %d of MPD100.bin is not the counter digits' % GLYPH_SHEET)
    cells = []
    for d in range(10):
        cx, cy = GLYPH_CELLS[d]
        cell = []
        for yy in range(cy, cy + GLYPH_CH):
            for xx in range(cx, cx + GLYPH_CW):
                v = px[yy * sw + xx]
                if v == 0x83E0:            # green filler in the sheet
                    v = 0
                cell.append(v)
        cells.append(cell)
    out = bytearray()
    small = []
    for w, h, _ in GLYPH_LAYOUT:
        for d in range(10):
            px = _shrink(cells[d], GLYPH_CW, GLYPH_CH, w, h)
            if len(small) < 10:
                small.append(px)
            for y in range(h):
                out += struct.pack('>%dH' % GLYPH_STRIDE, *(px[y * w:(y + 1) * w] + [0] * (GLYPH_STRIDE - w)))
    w0, h0 = GLYPH_SIZES[0]
    for d in range(10):
        out += struct.pack('>%dH' % (GLYPH_STRIDE * GLOW_H), *_glow(small[d], w0, h0))
    assert len(out) == GLYPH_BYTES
    return bytes(out)
# --- god_glyphs: end ---


# --- pink_sweets: begin (src/pink_sweets.py) ---
"""Everything taken from Pink Sweets (pinkswts.zip) for the MATSURI bosses. Copied into patch.py as is; index.html has
the same thing in JavaScript.

Nothing of Pink Sweets is stored in this repository. The patchers unpack the program from the user's own pinkswts_u4,
let the game's own start-up routines build their sprite tables in a small SH-3 interpreter, and then follow a recipe
(made by boss_port.py): copy these ranges, then change these bytes. The artwork is cut from pinkswts_u2, packed the way
Muchi Muchi Pork stores its picture sheets and written into the blank part of its u2.
"""
import struct, zipfile, zlib

PS_U4_CRC = 0x5D812C9E
PS_SHEET_LEN = 131092
PS_SHEETS = ([48381632 + 131092 * i for i in range(20)] + [121662060, 121793152, 121006600, 121268784]    # u2 offsets: stage 1 robot, its round portrait
             + [51003472 + 131092 * i for i in range(27)] + [120744416]     # stage 2 tank, the person in its portrait
             + [63850488 + 131092 * i for i in range(20)] + [120613324] + [54542956 + 131092 * i for i in range(22)] + [120875508]     # stage 3 bosses, each with its person
             + [48381632 + 131092 * (n - 0x170) for n in [*range(0x1cc, 0x1e6), 0xf5, 0xf6, *range(0x12f, 0x133), *range(0x1b5, 0x1cc),
               *range(0x1fa, 0x21a), 0xd0, *range(0x11f, 0x12f),     # stage 4 bosses (with the first one's missiles), stage 5 boss, its missiles and five-part enemy
               *range(0x118, 0x11e),     # the blast of the second stage 4 boss's bombs
               *range(0x5d, 0x64),     # the players' shield: its rose
               0xae, 0xaf, *range(0xb0, 0xb6), *range(0x49, 0x4e), 1, 0xc5, 0xbf]])   # the tank's knives (last), the ring bullets, the shield's meter and its ball (five); before them what the bosses say, as text (Japanese AE-B1, English B2-B5), and their small portraits (on B1)
PS_SHEETS_CRC = 0xAED3501B
PS_TABLE_ROUTINES = [0x0C0A4710, 0x0C0A6B40, 0x0C094700, 0x0C0B73B0, 0x0C0AA6A0, 0x0C0B31F0, 0x0C0C73D0, 0x0C0AE830, 0x0C0DBD70, 0x0C0DAE60, 0x0C0BB770, 0x0C0DA250, 0x0C09A030]    # build the sprite tables: robot, tank, portraits, stage 3 bosses
U2_SIZE = 0x8400000
U2_ORIG_CRC = 0x1EE961B8
FIRST_SHEET = 0x64C
TEXT_SHEETS = 16
TALK_SHEET = FIRST_SHEET + len(PS_SHEETS) - TEXT_SHEETS    # what the bosses say, and the shield's ball: the last 16 sheets become one per stage and two (picture memory is tight)
TALK_SHEETS = 7
BALL_SHEET = TALK_SHEET + 5     # 16 frames of the full ball; 16 of the growing one, with the meter between them (empty at column 56, full at 64)
ROSE_SHEET = TALK_SHEET - 7
# the tank's knife: three pieces of 17 pictures, 16 x 16 (column, row on the second of these sheets)
KNIFE_CELLS = [(156, 16 * p) if d == 16 else (108 + 16 * p, 16 * d) for p in range(3) for d in range(17)]
# cut-outs: sheet (of the 8), row, column, rows, columns -> sheet (of the 5), row, column. Text: 12 columns (the screen is turned); portraits: 32
TALK_COPIES = [15, 160, 80, 96, 16, 1, 0, 108, 15, 0, 64, 160, 16, 1, 96, 108, 15, 160, 64, 16, 16, 1, 0, 156, 15, 96, 144, 160, 16, 1, 0, 124, 15, 0, 128, 96, 16, 1, 160, 124, 15, 96, 128, 16, 16, 1, 16, 156, 15, 32, 208, 224, 16, 1, 0, 140, 15, 0, 192, 32, 16, 1, 224, 140, 15, 32, 192, 16, 16, 1, 32, 156,     # the tank's knives
               14, 0, 152, 256, 16, 2, 0, 168, 14, 0, 184, 128, 16, 2, 0, 184,     # the second stage 3 boss's ring bullets (16 frames) and plasma balls (8)
               7, 0, 244, 256, 12, 0, 0, 0, 2, 0, 4, 256, 12, 0, 0, 12, 2, 0, 16, 256, 12, 0, 0, 24, 6, 0, 52, 256, 12, 0, 0, 36,
               6, 0, 16, 256, 12, 0, 0, 48, 3, 0, 244, 256, 12, 0, 0, 60, 2, 0, 40, 240, 12, 0, 0, 72, 2, 0, 52, 240, 12, 0, 0, 84,
               6, 0, 4, 208, 12, 0, 0, 96, 6, 0, 40, 128, 12, 0, 0, 108, 3, 0, 0, 32, 32, 0, 0, 224, 5, 0, 124, 256, 12, 1, 0, 0,
               1, 0, 112, 256, 12, 1, 0, 12, 5, 0, 112, 256, 12, 1, 0, 24, 1, 0, 124, 216, 12, 1, 0, 36, 1, 0, 136, 208, 12, 1, 0, 48,
               5, 0, 136, 192, 12, 1, 0, 60, 1, 0, 160, 184, 12, 1, 0, 72, 1, 0, 172, 152, 12, 1, 0, 84, 5, 0, 160, 152, 12, 1, 0, 96,
               5, 0, 172, 80, 12, 1, 152, 84, 3, 128, 0, 32, 32, 1, 0, 224, 0, 0, 184, 256, 12, 2, 0, 0, 1, 0, 4, 240, 12, 2, 0, 12,
               5, 0, 4, 240, 12, 2, 0, 24, 4, 0, 184, 200, 12, 2, 0, 36, 0, 0, 208, 192, 12, 2, 0, 48, 0, 0, 244, 160, 12, 2, 0, 60,
               2, 0, 244, 160, 12, 2, 0, 72, 0, 0, 196, 152, 12, 2, 0, 84, 0, 0, 232, 152, 12, 2, 0, 96, 2, 0, 232, 152, 12, 2, 0, 108,
               5, 0, 40, 144, 12, 2, 0, 120, 1, 0, 40, 136, 12, 2, 0, 132, 4, 0, 208, 128, 12, 2, 0, 144, 4, 0, 244, 128, 12, 2, 128, 144,
               1, 0, 52, 128, 12, 2, 0, 156, 5, 0, 52, 120, 12, 2, 136, 132, 4, 0, 232, 96, 12, 2, 160, 60, 4, 0, 196, 80, 12, 2, 160, 72,
               6, 0, 232, 80, 12, 2, 152, 84, 6, 0, 244, 48, 12, 2, 200, 36, 3, 32, 0, 32, 32, 2, 0, 224, 3, 160, 0, 32, 32, 2, 32, 224,
               1, 0, 244, 256, 12, 3, 0, 0, 4, 0, 40, 256, 12, 3, 0, 12, 0, 0, 88, 256, 12, 3, 0, 24, 1, 0, 232, 256, 12, 3, 0, 36,
               0, 0, 4, 256, 12, 3, 0, 48, 4, 0, 88, 248, 12, 3, 0, 60, 0, 0, 100, 232, 12, 3, 0, 72, 0, 0, 40, 208, 12, 3, 0, 84,
               4, 0, 112, 208, 12, 3, 0, 96, 0, 0, 112, 184, 12, 3, 0, 108, 0, 0, 28, 176, 12, 3, 0, 120, 0, 0, 148, 176, 12, 3, 0, 132,
               0, 0, 136, 168, 12, 3, 0, 144, 5, 0, 244, 152, 12, 3, 0, 156, 4, 0, 136, 152, 12, 3, 0, 168, 4, 0, 4, 152, 12, 3, 0, 180,
               4, 0, 28, 144, 12, 3, 0, 192, 5, 0, 232, 128, 12, 3, 0, 204, 4, 0, 100, 88, 12, 3, 168, 144, 4, 0, 148, 80, 12, 3, 176, 120,
               3, 96, 0, 32, 32, 3, 0, 224, 3, 64, 0, 32, 32, 3, 32, 224, 2, 0, 112, 248, 12, 4, 0, 0, 2, 0, 172, 224, 12, 4, 0, 12,
               2, 0, 124, 200, 12, 4, 0, 24, 6, 0, 136, 184, 12, 4, 0, 36, 2, 0, 160, 184, 12, 4, 0, 48, 6, 0, 160, 160, 12, 4, 0, 60,
               6, 0, 172, 160, 12, 4, 0, 72, 2, 0, 136, 152, 12, 4, 0, 84, 6, 0, 124, 136, 12, 4, 0, 96, 6, 0, 112, 128, 12, 4, 0, 108,
               0, 0, 124, 48, 12, 3, 152, 156, 4, 0, 124, 64, 12, 3, 152, 180, 0, 104, 124, 72, 12, 3, 152, 168, 4, 136, 124, 48, 12, 3, 200, 156,
               2, 120, 148, 64, 12, 4, 0, 120, 6, 128, 148, 51, 12, 4, 0, 132, 2, 0, 148, 72, 12, 4, 0, 144, 6, 0, 148, 64, 12, 4, 0, 156,
               6, 64, 148, 64, 12, 4, 0, 168, 2, 72, 148, 48, 12, 4, 0, 180,
               3, 192, 0, 32, 32, 4, 0, 224,
               11, 0, 152, 56, 56, 5, 4, 4, 11, 56, 152, 56, 56, 5, 68, 4, 11, 112, 152, 56, 56, 5, 132, 4, 11, 168, 152, 56, 56, 5, 196, 4, 11, 0, 96, 56, 56, 5, 4, 68, 11, 56, 96, 56, 56, 5, 68, 68, 11, 112, 96, 56, 56, 5, 132, 68, 11, 168, 96, 56, 56, 5, 196, 68,
               11, 0, 40, 56, 56, 5, 4, 132, 11, 56, 40, 56, 56, 5, 68, 132, 11, 112, 40, 56, 56, 5, 132, 132, 11, 168, 40, 56, 56, 5, 196, 132, 12, 0, 200, 56, 56, 5, 4, 196, 12, 56, 200, 56, 56, 5, 68, 196, 12, 112, 200, 56, 56, 5, 132, 196, 12, 168, 200, 56, 56, 5, 196, 196,
               8, 48, 168, 16, 16, 6, 24, 24, 8, 72, 232, 24, 24, 6, 84, 20, 8, 96, 208, 24, 24, 6, 148, 20, 8, 168, 208, 24, 24, 6, 212, 20, 8, 192, 184, 24, 24, 6, 20, 84, 8, 224, 128, 32, 32, 6, 80, 80, 8, 64, 96, 32, 32, 6, 144, 80, 8, 160, 64, 32, 32, 6, 208, 80,
               8, 0, 32, 32, 32, 6, 16, 144, 9, 120, 216, 40, 40, 6, 76, 140, 9, 80, 136, 40, 40, 6, 140, 140, 9, 200, 136, 40, 40, 6, 204, 140, 9, 160, 56, 40, 40, 6, 12, 204, 10, 192, 208, 48, 48, 6, 72, 200, 10, 96, 160, 48, 48, 6, 136, 200, 10, 144, 64, 48, 48, 6, 200, 200,
               13, 232, 200, 8, 8, 6, 0, 56, 13, 64, 56, 8, 8, 6, 8, 56, 13, 64, 48, 8, 8, 6, 16, 56, 13, 64, 40, 8, 8, 6, 24, 56, 13, 64, 32, 8, 8, 6, 32, 56, 13, 64, 24, 8, 8, 6, 40, 56, 13, 64, 16, 8, 8, 6, 48, 56, 13, 64, 8, 8, 8, 6, 56, 56, 13, 64, 0, 8, 8, 6, 64, 56, 13, 232, 192, 8, 8, 6, 72, 56, 13, 232, 200, 8, 8, 6, 0, 64, 13, 128, 56, 8, 8, 6, 8, 64, 13, 128, 48, 8, 8, 6, 16, 64, 13, 128, 40, 8, 8, 6, 24, 64, 13, 128, 32, 8, 8, 6, 32, 64, 13, 128, 24, 8, 8, 6, 40, 64, 13, 128, 16, 8, 8, 6, 48, 64, 13, 128, 8, 8, 8, 6, 56, 64, 13, 128, 0, 8, 8, 6, 64, 64, 13, 232, 192, 8, 8, 6, 72, 64]
SHEET_COUNT = len(PS_SHEETS) - TEXT_SHEETS + TALK_SHEETS
U2_BLOCK = 0x21000
U2_FIRST_BLOCK = 499
BLOB_ROM = 0x100000     # where the finished boss code is kept in u4


def s8(v): return v-256 if v&0x80 else v
def s32(v): return v-0x100000000 if v&0x80000000 else v
class Sh3:
    """just enough of an SH-3 (big endian) to run plain game routines on a memory image at 0C000000"""
    M=0xffffffff
    def __init__(s,mem): s.m=mem; s.n=0
    def rd(s,a,k):
        a=(a&0x1fffffff)-0x0c000000
        if a<0 or a+k>len(s.m): raise ValueError('read outside memory %x'%(a+0x0c000000))
        return int.from_bytes(s.m[a:a+k],'big')
    def wr(s,a,k,v):
        a=(a&0x1fffffff)-0x0c000000
        if a<0 or a+k>len(s.m): raise ValueError('write outside memory %x'%(a+0x0c000000))
        s.m[a:a+k]=(v&(1<<8*k)-1).to_bytes(k,'big')
    def call(s,f,args=(),limit=20000000):
        R=s.R=[0]*16; R[15]=0x0c7ff000; R[4:4+len(args)]=args; s.pr=0xdead0000; s.T=0; s.mach=s.macl=0; pc=f; lim=s.n+limit
        while pc!=0xdead0000:
            t=s.step(pc,s.rd(pc,2)); s.n+=1
            if t is None: pc+=2
            else:
                if t[1]: s.step(pc+2,s.rd(pc+2,2)); s.n+=1
                pc=t[0]&s.M
            if s.n>lim: raise ValueError('routine does not end')
        return R[0]
    def step(s,pc,w):
        R=s.R; M=s.M; h=w>>12; n=w>>8&15; m=w>>4&15; d=w&15; b=w&255; rd,wr=s.rd,s.wr
        x=lambda v,k: v if k==4 else (v|(M^((1<<8*k)-1)) if v>>(8*k-1)&1 else v)
        if h==0xe: R[n]=s8(b)&M
        elif h==0x7: R[n]=R[n]+s8(b)&M
        elif h==0xd: R[n]=rd((pc&~3)+4+b*4,4)
        elif h==0x9: R[n]=x(rd(pc+4+b*2,2),2)
        elif h==0x5: R[n]=rd(R[m]+d*4,4)
        elif h==0x1: wr(R[n]+d*4,4,R[m])
        elif h==0xa: return pc+4+((w&0xfff)-((w&0x800)<<1))*2,1
        elif h==0xb: s.pr=pc+4; return pc+4+((w&0xfff)-((w&0x800)<<1))*2,1
        elif h==0x6:
            if d<3: R[n]=x(rd(R[m],1<<d),1<<d)
            elif d==3: R[n]=R[m]
            elif d<7:
                k=1<<d-4; v=x(rd(R[m],k),k); R[m]=R[m]+k&M; R[n]=v
            elif d==7: R[n]=~R[m]&M
            elif d==8: v=R[m]; R[n]=v&0xffff0000|(v&255)<<8|v>>8&255
            elif d==9: v=R[m]; R[n]=(v<<16|v>>16)&M
            elif d==10: v=-R[m]-s.T; R[n]=v&M; s.T=int(v<0)
            elif d==11: R[n]=-R[m]&M
            elif d==12: R[n]=R[m]&255
            elif d==13: R[n]=R[m]&0xffff
            elif d==14: R[n]=x(R[m]&255,1)
            else: R[n]=x(R[m]&0xffff,2)
        elif h==0x2:
            if d<3: wr(R[n],1<<d,R[m])
            elif 4<=d<7: k=1<<d-4; v=R[m]; R[n]=R[n]-k&M; wr(R[n],k,v)
            elif d==8: s.T=int(not R[n]&R[m])
            elif d==9: R[n]&=R[m]
            elif d==10: R[n]^=R[m]
            elif d==11: R[n]|=R[m]
            elif d==14: s.macl=(R[n]&0xffff)*(R[m]&0xffff)
            elif d==15: s.macl=s32(x(R[n]&0xffff,2))*s32(x(R[m]&0xffff,2))&M
            else: s.bad(pc,w)
        elif h==0x3:
            a,c=R[n],R[m]
            if d==0: s.T=int(a==c)
            elif d==2: s.T=int(a>=c)
            elif d==3: s.T=int(s32(a)>=s32(c))
            elif d==6: s.T=int(a>c)
            elif d==7: s.T=int(s32(a)>s32(c))
            elif d==8: R[n]=a-c&M
            elif d==10: v=a-c-s.T; R[n]=v&M; s.T=int(v<0)
            elif d==12: R[n]=a+c&M
            elif d==14: v=a+c+s.T; R[n]=v&M; s.T=int(v>M)
            elif d in(5,13):
                v=a*c if d==5 else s32(a)*s32(c); s.mach=v>>32&M; s.macl=v&M
            else: s.bad(pc,w)
        elif h==0x8:
            if n==0: wr(R[m]+d,1,R[0])
            elif n==1: wr(R[m]+d*2,2,R[0])
            elif n==4: R[0]=x(rd(R[m]+d,1),1)
            elif n==5: R[0]=x(rd(R[m]+d*2,2),2)
            elif n==8: s.T=int(R[0]==s8(b)&M)
            elif n in(9,11,13,15):
                if s.T==(1 if n in(9,13) else 0): return pc+4+s8(b)*2,int(n>=13)
            else: s.bad(pc,w)
        elif h==0xc:
            if n==7: R[0]=(pc&~3)+4+b*4
            elif n==8: s.T=int(not R[0]&b)
            elif n==9: R[0]&=b
            elif n==10: R[0]^=b
            elif n==11: R[0]|=b
            else: s.bad(pc,w)
        elif h==0:
            if d in(4,5,6): wr(R[n]+R[0]&M,1<<d-4,R[m])
            elif d in(12,13,14): k=1<<d-12; R[n]=x(rd(R[m]+R[0]&M,k),k)
            elif d==7: s.macl=R[n]*R[m]&M
            elif w==0x000b: return s.pr,1
            elif w==0x0009: pass
            elif w==0x0008: s.T=0
            elif w==0x0018: s.T=1
            elif b==0x23: return pc+4+R[n],1
            elif b==0x03: s.pr=pc+4; return pc+4+R[n],1
            elif b==0x0a: R[n]=s.mach
            elif b==0x1a: R[n]=s.macl
            elif b==0x2a: R[n]=s.pr
            elif b==0x29: R[n]=s.T
            else: s.bad(pc,w)
        elif h==0x4:
            v=R[n]
            if b==0x0b: s.pr=pc+4; return v,1
            elif b==0x2b: return v,1
            elif b==0x10: R[n]=v-1&M; s.T=int(R[n]==0)
            elif b==0x11: s.T=int(s32(v)>=0)
            elif b==0x15: s.T=int(s32(v)>0)
            elif b in(0x00,0x20): s.T=v>>31; R[n]=v<<1&M
            elif b==0x01: s.T=v&1; R[n]=v>>1
            elif b==0x21: s.T=v&1; R[n]=s32(v)>>1&M
            elif b==0x04: s.T=v>>31; R[n]=(v<<1|v>>31)&M
            elif b==0x05: s.T=v&1; R[n]=v>>1|(v&1)<<31
            elif b==0x24: t=v>>31; R[n]=(v<<1|s.T)&M; s.T=t
            elif b==0x25: t=v&1; R[n]=v>>1|s.T<<31; s.T=t
            elif b==0x08: R[n]=v<<2&M
            elif b==0x18: R[n]=v<<8&M
            elif b==0x28: R[n]=v<<16&M
            elif b==0x09: R[n]=v>>2
            elif b==0x19: R[n]=v>>8
            elif b==0x29: R[n]=v>>16
            elif b==0x22: R[n]=v-4&M; wr(R[n],4,s.pr)
            elif b==0x26: s.pr=rd(v,4); R[n]=v+4&M
            elif b==0x02: R[n]=v-4&M; wr(R[n],4,s.mach)
            elif b==0x12: R[n]=v-4&M; wr(R[n],4,s.macl)
            elif b==0x06: s.mach=rd(v,4); R[n]=v+4&M
            elif b==0x16: s.macl=rd(v,4); R[n]=v+4&M
            elif b==0x0a: s.mach=v
            elif b==0x1a: s.macl=v
            elif b==0x2a: s.pr=v
            elif d in(12,13):
                c=R[m]; k=c&31
                if not c&0x80000000: R[n]=v<<k&M
                elif k: R[n]=(s32(v) if d==12 else v)>>32-k&M
                else: R[n]=M if d==12 and v>>31 else 0
            else: s.bad(pc,w)
        else: s.bad(pc,w)
    def bad(s,pc,w): raise ValueError('instruction %04x at %x is not supported'%(w,pc))


def swap16(b):
    o = bytearray(len(b))
    o[0::2] = b[1::2]
    o[1::2] = b[0::2]
    return o


def unpack_program(rom):
    """Cave's program compression: at 51000 u32 size, u32 tokens, u32 offset of the literal stream; flag bytes at +12."""
    s = 0x51000
    size, n, off = struct.unpack_from('>3I', rom, s)
    f, q, out, v = s + 12, s + off, bytearray(), 0
    for i in range(n):
        if not i & 7:
            v = rom[f]
            f += 1
        if v & 0x80:
            w = rom[q] << 8 | rom[q + 1]
            q += 2
            p = len(out) - (w >> 5)
            for k in range((w & 31) + 3):
                out.append(out[p + k])
        else:
            out.append(rom[q])
            q += 1
        v <<= 1
    assert len(out) == size, 'the Pink Sweets program did not unpack'
    return out


def ps_image(u4):
    """Main RAM (0C000000-0C7FFFFF) as Pink Sweets has it after its tables are built."""
    if zlib.crc32(u4) != PS_U4_CRC:
        raise ValueError('not the pinkswts_u4 this patch needs')
    rom = swap16(u4)
    mem = bytearray(0x800000)
    mem[:0x51000] = rom[:0x51000]
    prog = unpack_program(rom)
    mem[0x51000:0x51000 + len(prog)] = prog
    for f in PS_TABLE_ROUTINES:
        Sh3(mem).call(f)
    return mem


def build_blob(mem, recipe):
    """recipe: u32 size, u16 copies, u16 changes; copies are u32 to, u32 from, u32 length; changes u32 to, u16 length, bytes."""
    size, nc, nf = struct.unpack_from('>IHH', recipe, 0)
    p, out = 8, bytearray(size)
    for _ in range(nc):
        to, a, n = struct.unpack_from('>3I', recipe, p)
        out[to:to + n] = mem[a:a + n]
        p += 12
    for _ in range(nf):
        to, n = struct.unpack_from('>IH', recipe, p)
        out[to:to + n] = recipe[p + 6:p + 6 + n]
        p += 6 + n
    return bytes(out)


def pack_sheet(b):
    """One picture sheet the way this game stores it (LZSS, 16-bit pixels)."""
    n, i, t = len(b), 0, 0
    flags, cmd, lit = bytearray(), bytearray(), bytearray()
    last, prev = {}, [-1] * n
    while i < n:
        best = dist = 0
        e = min(34, n - i)
        p = last.get(b[i:i + 3], -1) if i + 3 <= n else -1
        tries = 24
        while p >= 0 and tries and i - p <= 2047:
            if best == 0 or b[p + best] == b[i + best]:
                m = 3
                while m < e and b[p + m] == b[i + m]:
                    m += 1
                if m > best:
                    best, dist = m, i - p
                    if m == e:
                        break
            p = prev[p]
            tries -= 1
        if not t & 7:
            flags.append(0)
        if best:
            flags[-1] |= 0x80 >> (t & 7)
            w = dist << 5 | best - 3
            cmd.append(w >> 8)
            cmd.append(w & 255)
        else:
            lit.append(b[i])
            best = 1
        for k in range(i, min(i + best, n - 2)):
            key = b[k:k + 3]
            prev[k] = last.get(key, -1)
            last[key] = k
        i += best
        t += 1
    return struct.pack('>IIHHI', n, t, 0, 0, len(cmd)) + cmd + flags + lit


def cut_sheets(u2):
    s = [bytes(u2[o:o + PS_SHEET_LEN]) for o in PS_SHEETS]
    c = 0
    for x in s:
        c = zlib.crc32(x, c)
    if c != PS_SHEETS_CRC:
        raise ValueError('the Pink Sweets artwork is not the expected one')
    text, s = s[-TEXT_SHEETS:], s[:-TEXT_SHEETS]
    new = [bytearray(text[0][:16] + bytes(PS_SHEET_LEN - 20) + text[0][-4:]) for _ in range(TALK_SHEETS)]
    for i in range(0, len(TALK_COPIES), 8):
        a, y, x, h, w, b, v, u = TALK_COPIES[i:i + 8]
        for r in range(h):
            f, t = 16 + 512 * (y + r) + 2 * x, 16 + 512 * (v + r) + 2 * u
            new[b][t:t + 2 * w] = text[a][f:f + 2 * w]
    return s + [bytes(x) for x in new]


def read_pink(path):
    """pinkswts.zip -> (memory image, sheets)"""
    with zipfile.ZipFile(path) as z:
        u4 = [i for i in z.infolist() if i.CRC == PS_U4_CRC and i.file_size == 0x200000]
        if not u4:
            raise ValueError('it has no pinkswts_u4 with CRC %08x (is it the parent set, pinkswts?)' % PS_U4_CRC)
        mem = ps_image(z.read(u4[0]))
        for i in z.infolist():
            if i.file_size == U2_SIZE:
                try:
                    return mem, cut_sheets(z.read(i))
                except ValueError:
                    pass
    raise ValueError("its u2 doesn't hold the Pink Sweets boss pictures")


def patch_u2(u2, sheets):
    """Add the sheets to Muchi Muchi Pork's u2 (into blank blocks) and to its sheet table."""
    raw = bytearray(u2)
    assert struct.unpack_from('>I', raw, 4)[0] == FIRST_SHEET, 'unexpected sheet table'
    p = U2_FIRST_BLOCK * U2_BLOCK
    for i, s in enumerate(sheets):
        c = pack_sheet(s)
        assert raw[p:p + len(c)] == b'\xff' * len(c), 'u2 is not blank where the sheets go'
        struct.pack_into('>4I', raw, 0x840 + 16 * (FIRST_SHEET + i), p // U2_BLOCK, p % U2_BLOCK, len(c), 0x4000000)
        raw[p:p + len(c)] = c
        p += len(c)
    struct.pack_into('>I', raw, 4, FIRST_SHEET + len(sheets))
    return bytes(raw)


# Boss voices. The room for them comes from sounds nothing plays and from the timing lists of repeating tracks: the list
# only has to start the track, and the game starts it again by its own timer.
# The bosses' voices: (Pink Sweets sound, sound number here, milliseconds, volume). Four per boss: destroyed, changes phase,
# starts to fight, arrives (what they say when the time runs out had to make room for the attacks' lines). The numbers here belong to sounds that nothing in this game plays.
VOICES = [
    (0x6D, 0xB6, 7152, 0x35), (0x6E, 0x14, 4320, 0x3f), (0x6F, 0x28, 2936, 0x3d), (0x70, 0x29, 3320, 0x3e),     # stage 1
    (0x83, 0xB7, 5304, 0x2f), (0x84, 0x30, 4080, 0x36), (0x85, 0x32, 4088, 0x3d), (0x86, 0x39, 3012, 0x36),     # stage 2
    (0x77, 0xB8, 3760, 0x3d), (0x78, 0x50, 3906, 0x56), (0x79, 0x51, 4344, 0x71), (0x7A, 0x52, 5676, 0x52),     # stage 3 first
    (0x72, 0xB9, 4704, 0x3a), (0x73, 0x62, 5192, 0x4c), (0x74, 0x63, 3228, 0x3b), (0x75, 0x65, 2428, 0x3a),     # stage 3 second
    (0x60, 0xBA, 6974, 0x50), (0x61, 0x6A, 5334, 0x5c), (0x62, 0xBC, 3782, 0x5c), (0x63, 0xBF, 4560, 0x42),     # stage 4 first
    (0x7C, 0xBB, 6224, 0x44), (0x7D, 0xC3, 5048, 0x4c), (0x7E, 0xC4, 4910, 0x59), (0x7F, 0xC5, 4092, 0x46),     # stage 4 second
    (0x66, 0xBD, 7480, 0x35), (0x67, 0xE0, 3708, 0x6e), (0x69, 0xF7, 3960, 0x47), (0x6A, 0xF8, 5848, 0x65),     # stage 5
    (0x81, 0x03, 1666, 0x2d),     # stage 4 second: her bomber attack, per bomb
    (0x82, 0x49, 1116, 0x3b),     # stage 4 second: announces it
    (0x68, 0x2E, 1766, 0x49),     # stage 5: the big beam
    (0x6C, 0x01, 1866, 0x3a),     # stage 5: before the finishing blow
    (0x65, 0x00, 2466, 0x3a),     # stage 5: the bomber attack (the game never plays sound 0: 0C088CC0 returns)
]
# Music lists that may lose most of their waits (each is a part that repeats; the recording goes on repeating by itself):
# stage 1-4, stage 5's last part, stage boss, last boss, mid-boss, name entry and ending. NOT 1A (the next part follows it) or 12 (once).
SHORT_LISTS = [0x01, 0x03, 0x05, 0x06, 0x07, 0x09, 0x11, 0x14, 0x16, 0x18, 0x1B, 0x1C]
LIST_WAITS = 200
PS_SOUND_CRCS = (0x4B82D250, 0xE93F0627)    # Pink Sweets' u23 and u24


def _sound(u23, u24):
    d = bytearray(u23 + u24)
    d[0::2], d[1::2] = d[1::2], d[0::2]
    return d


def read_voices(path):
    """pinkswts.zip -> {sound number: (format bits, data)}"""
    with zipfile.ZipFile(path) as z:
        n = [next((i for i in z.infolist() if i.CRC == c and i.file_size == 0x400000), None) for c in PS_SOUND_CRCS]
        if None in n:
            raise ValueError('it has no u23 and u24 with CRC %08x and %08x (is it the parent set, pinkswts?)' % PS_SOUND_CRCS)
        d = _sound(z.read(n[0]), z.read(n[1]))
    t = struct.unpack_from('>256I', d, 0)
    ends = sorted({x & 0xFFFFFF for x in t} | {len(d)})
    out = {}
    for ps, *_ in VOICES:
        a = t[ps] & 0xFFFFFF
        out[ps] = (t[ps] & 0xFF000000, bytes(d[a:next(e for e in ends if e > a)]))
    return out


def patch_sound(u23, u24, voices):
    """Pack u23's sounds together without the unused ones and the music's waits, then add the voices. u24 stays as it is."""
    d = _sound(u23, u24)
    t = list(struct.unpack_from('>512I', d, 0))         # 256 sounds, 256 lists: flags, address
    ends = sorted({x & 0xFFFFFF for x in t}) + [len(d)]
    gone = {t[v[1]] & 0xFFFFFF for v in VOICES} - {x & 0xFFFFFF for i, x in enumerate(t) if i not in {v[1] for v in VOICES}}
    cut = {t[256 + n] & 0xFFFFFF for n in SHORT_LISTS}
    p, new, out = ends[0], {}, bytearray()
    for a, e in zip(ends, ends[1:]):
        if e > len(u23): break          # the first sound that reaches into u24
        b = bytes(d[a:e])
        if a in gone: continue
        if a in cut:
            q = b.index(b'\x0e') + 2 * LIST_WAITS       # the commands that start the track, then the waits
            assert not b[q:].strip(b'\x0e\0')[:1].strip(b'\x43') and b.rstrip(b'\0').endswith(b'\x43\0\x0f'), 'unexpected music list'
            b = b[:q] + b'\x0f\0'       # end without stopping the track
        new[a] = p + len(out); out += b
    for i, x in enumerate(t): t[i] = x & 0xFF000000 | new.get(x & 0xFFFFFF, x & 0xFFFFFF)
    for v in VOICES:
        flags, b = voices[v[0]]
        out += bytes(-(p + len(out)) % 4)
        t[v[1]] = flags | p + len(out); out += b
    assert p + len(out) <= a, 'no room for the voices'
    d[p:a] = out + b'\xff' * (a - p - len(out))
    struct.pack_into('>512I', d, 0, *t)
    d[0::2], d[1::2] = d[1::2], d[0::2]
    return bytes(d[:len(u23)]), bytes(d[len(u23):])
# --- pink_sweets: end ---


# How the bosses' code is put together from the user's own Pink Sweets (see build_blob)
BOSS_RECIPE = base64.b64decode(
    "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"
    "ADIloAAAVSAABK3wABKmcAAAAwAABLDwADVNIAAAK3AABNxgAGMQYAAACRAABOVwAA9ksAAABBAABOmAAA9pAAAAAJAABRoQAA9v"
    "4AAABiAABOoQABKseAAAADgABSAwADWFAAAAAbAABSHgABCSYAAAAeAABSxYABEL0gAAABIABSxqABEL5AAAABIABSx8ABEL9gAA"
    "ABIABSyOABEMCAAAABIABSygABEMGgAAABIABSyyABEMLAAAABIABSzEABEMPgAAABIABSzWABEMUAAAABIABSzoABEMYgAAABIA"
    "BSz6ABEMdAAAABIABS0MABEMhgAAABIABS0eABEMmAAAABIABS0wABEMqgAAABIABS1CABEMvAAAABIABS1UABEMzgAAABIABS1m"
    "ABEM4AAAABIABS14AC+IFAAAAAoABS2CAC+IHgAAAAoABS2MABEOKAAAAAoABrRAAAYqgAAAADAABmtwAAanQAAAAiAABe0AAAa7"
    "wAAAAWAABqeQAAa+kAAAAgAABy/gAAbCkAAAAWAABqvgAAbIMAAAAQAABpzQAAbKMAAAACAABrRwAAbKkAAAADAABe5gAAbK4AAA"
    "AGAABrDwAAbMUAAAAJAABq7QAAbX0AAAAMAABrGAAAbckAAAAJAABrSgAAbgkAAAADAABrIQAAbg8AAAAJAABqrQAAbicAAAARAA"
    "BiJAAAeVEAAAAGAABpyAAAhUcAAAAFAABrBQAAhWcAAAAKAABqzgAAhXQAAAAQAABq3gAAhY4AAAAPAABptAAAhaIAAAAUAABrOg"
    "AAhxoAAAAFAABrPwAAhykAAAAFAABrKgAAhzUAAAAIAABxVAAAh0MAAABpAAByrQAAh64AAAAwAABy3QAAh+EAAAAhAABrMgAAiA"
    "YAAAAIAABhTQAAmZsAAAB7AABq+QAAmhoAAAAMAABsIgAAu3cAAAUyAABqmQAAyBAAAAAUAABzFAAAyEkAAAAGAAByYAAA2iUAAA"
    "BNAABhyAAA2uYAAABcAABxvQAA9GQAAAALAABaWgADMC0AAARbAABe7AADUkYAAAIYAABiKgABIH4AAAGuAABj2AADVf0AAAGMAA"
    "BlZAADCT0AAADkAABm2QADVNIAAACsQABnhgAGMQYAAACRAABoFwADVX5AAAB+wABmSAAA9v4AAABiAABpzwABCPQAAABQAABhBA"
    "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"
    "jH7UVAAABkwAPAwRYe4MfhNygBWloAAAYwAMfhQADA47wAwOO2AMfhGcjH792Ax/jeAMfvrQjH789Ix+/PqMfv4IjH7+CAAABpAA"
    "DAx/iuAMf40IjH8DyAAABqwDTgx+DPIMfnlYDH4QzAx+DPIMfgzyDH4M8gx+DPIAAAAABpUGlgaXBpgGmQaaBpsGnAadBp4Gnwag"
    "BqEGogajBqQGpQamBqcGqAapBqoOlQ6WDpgOnA6dDp4Onw6gDqEOog6jAAAAAAAJDH4M8gx/EDAMfhE0DH4M8gx+DPIMfgzyDH4M"
    "8gAAAAAG3wbgBuEG4g7fDuAO4Q7iBswGzQbOBs8G0AbRBtIG0wbUBtUG1gbXBtgG2QbaBtsG3AbdBt4OzA7ODs8O0A7RDtIO0w7U"
    "DtUO1g7XDtgO2Q7aDtsO3A7dBxQHFQcWBxcHGAcZAAAAAAx+DPIMf43gDH77Rgx+DPIMfgzyDH4M8gx+DPIAAAAAAAD/DABVAAD/"
    "OAAuAAD/CwAA/wQAKAAAAFUCAAAA/wsAAP8EADwAAP8WAAD/BQAAAAD/BgAA/wB//wAA/zcAAwAA/zcABgAA/zcADwAA/zcAKAAA"
    "/zcAKwAA/zcALAAA/zcALgAA/zcAMgAA/zcAMwAA/zcANgAA/zcAPgAA/zcAQQAA/zcAQwAA/wwAVQAA/zgALgAA/wsAAP8EAPAA"
    "AABVAwAAAP8LAAD/BAA8AAD/FgAA/wUAAAAA/wYAAP8Af/8AAP83ADsAAP83ACoAAP83ADYAAP83AEsAAP8MAAsAAP8MAFUAAP84"
    "AC4AAP8MAFQAAP8LAAD/BAA8AAAAVQIAAAD/CwAA/wt//wAA/wQAPAAAAFQCAAAA/wsAAP8EADwAAP8WAAD/BQAAAAD/BgAA/wB/"
    "/wAA/zcAKQAA/zcAKwAA/zcALAAA/zcAPQAA/wwACwAA/wwACgAA/wwAVQAA/zgALgAA/wwAUgAA/wsAAP8EAFoAAABVAgAAAP8L"
    "AAD/C3//AAD/BABaAAAAUgIAAAD/CwAA/wQAWgAA/xYAAP8RHCAAAP8FAAAAAP8GAAD/AH//AAD/NwAnAAD/NwApAAD/NwAyAAD/"
    "NwA1AAD/NwA5AAD/NwBOAAD/DABSAAD/CwAA/zcAVAAA/zcAFQAA/wwAVQAA/wwAAQAA/zgALgAA/yQAEwAA/yQAFgAA/wQAeAAA"
    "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"
    "mAx+YdwMfmIgDH5iZAx+YqgMfmKoDH5iqAx+YqgMfmKoDH5iqAx+YqgMfmKoDH5iqAx+YqgMfmKoDH5iqAx+YqgMfmKoDH5iqAx+"
    "YqgMfmKoAABcsQADfmrQAABcwQADfmrgAABc0QADfm1EAABc4QADfnCUAABc8QADfnEcAABdAQADfnLEAABdEQADfnNMAABdIQAD"
    "fnjMAABdMQADfnlUAABdQQADfnncAABdUQADfnc0AABdYQADfne8AABdcQADfnhEAABdgQADfnsEAABdkQADfnzYAABfGQADfoKS"
    "AABfJQADfoZEAABfMQADfoaYAABfPQADfoc8AABfvQAPflMiDH5UXgx+gzAMfoPUAABg0QAHfmqsDH5VOAAAYOEAB35qvgx+VYwA"
    "AGNFAQd+avAMflW4DH5rAgx+VbgMfmsUDH5VuAx+ayYMflW4DH5rOAx+VbgMfmtKDH5VuAx+a1wMflW4DH5rbgx+VbgMfmuADH5V"
    "uAx+a5IMflW4DH5rpAx+VbgMfmu2DH5VuAx+a8gMflW4DH5r2gx+VbgMfmvsDH5VuAx+a/4MflW4DH5sEAx+VbgMfmwiDH5VuAx+"
    "bDQMflW4DH5sRgx+VbgMfmxYDH5VuAx+bGoMflW4DH5sfAx+VbgMfmyODH5VuAx+bKAMflW4DH5ssgx+VbgMfmzEDH5VuAx+bNYM"
    "flW4DH5s6Ax+VbgMfmz6DH5VuAx+bQwMflW4DH5tHgx+VbgMfm0wDH5VuAAAZpUAf35uVAx+VdwMfm5mDH5WIAx+bngMflZkDH5u"
    "igx+VqgMfm6cDH5W7Ax+bq4MflcwDH5uwAx+V3QMfm7SDH5XuAx+buQMflf8DH5u9gx+WEAMfm8IDH5YhAx+bxoMfljIDH5vLAx+"
    "WQwMfm8+DH5ZUAx+b1AMflmUDH5vYgx+WdgAAGcdAH9+b3QMflocDH5vhgx+WhwMfm+YDH5aHAx+b6oMflocDH5vvAx+WhwMfm/O"
    "DH5aHAx+b+AMflocDH5v8gx+WhwMfnAEDH5aHAx+cBYMflocDH5wKAx+WhwMfnA6DH5aHAx+cEwMflocDH5wXgx+WhwMfnBwDH5a"
    "HAx+cIIMflocAABoxQB/fnGkDH5aYAx+cbYMflqEDH5xyAx+WqgMfnHaDH5azAx+cewMflrwDH5x/gx+WxQMfnIQDH5bOAx+ciIM"
    "fltcDH5yNAx+W4AMfnJGDH5bpAx+clgMflvIDH5yagx+W+wMfnJ8DH5cEAx+co4Mflw0DH5yoAx+XFgMfnKyDH5cfAAAaU0Af35x"
    "pAx+WmBMfnG2DH5ahEx+ccgMflqoTH5x2gx+WsxMfnHsDH5a8Ex+cf4MflsUTH5yEAx+WzhMfnIiDH5bXEx+cjQMfluATH5yRgx+"
    "W6RMfnJYDH5byEx+cmoMflvsTH5yfAx+XBBMfnKODH5cNEx+cqAMflxYTH5ysgx+XHwAAG01AH9+c9QMflygDH5z5gx+XOQMfnP4"
    "DH5dKAx+dAoMfl1sDH50HAx+XbAMfnQuDH5d9Ax+dEAMfl44DH50Ugx+XnwMfnRkDH5efAx+dHYMfl44DH50iAx+XfQMfnSaDH5d"
    "sAx+dKwMfl1sDH50vgx+XSgMfnTQDH5c5Ax+dOIMflygAABtvQB/fnT0DH5coAx+dQYMfl7ADH51GAx+XwQMfnUqDH5fSAx+dTwM"
    "fl+MDH51Tgx+X9AMfnVgDH5gJAx+dXIMfmBoDH51hAx+YKwMfnWWDH5hAAx+dagMfmFkDH51ugx+YZgMfnXMDH5h3Ax+dd4MfmIg"
    "DH518Ax+YmQMfnYCDH5iqAAAbkUAf352FAx+YqgMfnYmDH5iqAx+djgMfmKoDH52Sgx+YqgMfnZcDH5iqAx+dm4MfmKoDH52gAx+"
    "YqgMfnaSDH5iqAx+dqQMfmKoDH52tgx+YqgMfnbIDH5iqAx+dtoMfmKoDH527Ax+YqgMfnb+DH5iqAx+dxAMfmKoDH53Igx+YqgA"
    "AG7NAH9+c9QMflygTH5z5gx+XORMfnP4DH5dKEx+dAoMfl1sTH50HAx+XbBMfnQuDH5d9Ex+dEAMfl44TH50Ugx+XnxMfnRkDH5e"
    "fEx+dHYMfl44TH50iAx+XfRMfnSaDH5dsEx+dKwMfl1sTH50vgx+XShMfnTQDH5c5Ex+dOIMflygAABvVQB/fnT0DH5coEx+dQYM"
    "fl7ATH51GAx+XwRMfnUqDH5fSEx+dTwMfl+MTH51Tgx+X9BMfnVgDH5gJEx+dXIMfmBoTH51hAx+YKxMfnWWDH5hAEx+dagMfmFk"
    "TH51ugx+YZhMfnXMDH5h3Ex+dd4MfmIgTH518Ax+YmRMfnYCDH5iqAAAb90Af352FAx+YqhMfnYmDH5iqEx+djgMfmKoTH52Sgx+"
    "YqhMfnZcDH5iqEx+dm4MfmKoTH52gAx+YqhMfnaSDH5iqEx+dqQMfmKoTH52tgx+YqhMfnbIDH5iqEx+dtoMfmKoTH527Ax+YqhM"
    "fnb+DH5iqEx+dxAMfmKoTH53Igx+YqgAAHEFAH9+emQMflHwDH56bgx+UfAMfnp4DH5R8Ax+eoIMflHwDH56jAx+UfAMfnqWDH5R"
    "8Ax+eqAMflHwDH56qgx+UfAMfnq0DH5R8Ax+er4MflHwDH56yAx+UfAMfnrSDH5R8Ax+etwMflHwDH565gx+UfAMfnrwDH5R8Ax+"
    "evoMflHwAABy2QEHfnuMDH5R8Ax+e5YMflHwDH57oAx+UfAMfnuqDH5R8Ax+e7QMflHwDH57vgx+UfAMfnvIDH5R8Ax+e9IMflHw"
    "DH573Ax+UfAMfnvmDH5R8Ax+e/AMflHwDH57+gx+UfAMfnwEDH5R8Ax+fA4MflHwDH58GAx+UfAMfnwiDH5R8Ax+fCwMflHwDH58"
    "Ngx+UfAMfnxADH5R8Ax+fEoMflHwDH58VAx+UfAMfnxeDH5R8Ax+fGgMflHwDH58cgx+UfAMfnx8DH5R8Ax+fIYMflHwDH58kAx+"
    "UfAMfnyaDH5R8Ax+fKQMflHwDH58rgx+UfAMfny4DH5R8Ax+fMIMflHwDH58zAx+UfAAAHgRAG9+IfAMfiIADH4iwAx+I1AMfiSg"
    "DH4mAAx+JxAMfidQDH4nkAx+J8AMfifwDH6RBAx+J3AMfigwDH4dcAx+kQQMfijwDH4psAx+KnAMfiawDH4m4Ax+JTAMfiJADH4j"
    "4Ax+JHAMfiKADH4jAAx+JkAAAH6xAB9+LUAMfmawDH5U5Ax+O+AMfjNwDH4xoAx+MaAMflTcAACHAQLzC+AAAAvgAZAKYUMBBwga"
    "0AQ4DJAFAQcJGtADAAs5DADMAMgMfXAADEt8nGCSKAJhg3FEYpNyRGAhIQHRCdIK4wJgEiICUBcSBlAYEgeQBjEMkAVDEI/0MgwA"
    "CwAJAkwCuAAJDFELKAx+i3BQgBkAUIIZA1CDGQRQiBkHUIcZCFCLGQtQjBkMUI0ZDVCOGQ5QjxkPUIoZCWGDcUBik3JAYBIiAoUS"
    "cgQiAZAKAYxx1mEeQRGJAdEEYRCQAwkUAAsACQDEAMAACQxRXBgACwAJ0RCgAQAJ0RAvhi+WL6ZPImpDLxa/kAAJv6AACb/uAAnQ"
    "B0ALAAlh9kELZKO/tgAJsE4ACU8mavZp9gALaPYACQx+ChgMfjvgDH4zcNABQCsACQAJDH4tQC+GL5Yvpi+2TyLQE0AL5FUgCIkZ"
    "0RTgOSEB0RRgEdEUIQHQEEALAAm/vAAJ0BFACwAJIAiJCLAfAAnRCOAAIQLRByECoAHgAeAATyZr9mr2afYAC2j2AAkMBsBADFEJ"
    "DAx+k/QMfi1ADH6I8AxIUZYMfojiDH4xoC+GL5Yvpi+2TyLRGGoSKqiJIOAAIQLbFmSyvyVksuBVGQJQghkDUIMZBNASQAtkstAR"
    "QAtkspAVAY2QEQkWkBIBjZAOCRaQDpEOCRW/PnsEShCL4U8ma/Zq9mn2AAto9gCAAIQAkACSAQAACQx+k/gMfpP8DAgsAAwILUBP"
    "Ii9Gv74ACWTy0BNACwAJZPYgCIkZ0RHSEWMWIjFyAtYMYGJwASYCQAgwbCAykA8DBwMa0AszDOUz4AAjAkUQj/xzBEQQi+jgAU8m"
    "AAsACQDMAAkMfpP4DAghYAxMJOwMfotCDH1wAJAQBAcBGtAIMQxSEkIIQghQFDIMcUSFJyEBUCERAVAiAAsRAgDMAAkMfXAA4E40"
    "AIsK0Q5gEiAIixPgASECTyKwSWTiTybkTtEHYBQgCIkINACNAmAUr/gACWQD0BlAKwAJAAsACQAJDH6UTAx+k/QAAIpIAZYMCIzA"
    "LkxOcS1LTDwsSklBAAAvhi+WTyK+UgAJ4AwvBtAILwbgdC8GVYtWjOcA0ARAC+QAfwxPJmn2AAto9gAJDA2/oAwQLyDTEaAEAAnT"
    "EaABAAnTENAJMFzRCTAWiQrRCGESYGMwGNEHMBzRBzAWiQFDKwAJAAvgAAAJ/4AAAADAAAAMU+3g//gAAADgAAAMDSpADA0rQAwN"
    "RPBPIi+GL5Yvpi+20CrUK0ALAAnRK+ABIQLQKkAL5ADQKkAL5C4gCIk90ChAC+QEIAiJONsn2SfqBGS24XgEFwga0Cc4DGCWKALg"
    "LhgBYJYYAmCWGAPQI0ALAAnQHWACYYNxZCECYJYYCxgNYJYYDBgOYJYYD2GDcUDgByEAcQgYGeAAIQIRAeB/cRAhAHEGYJYhAUoQ"
    "i9DRCOABIQDQDtQPQAsACWv2avZp9mj2TyYAC+ABAAkMCG/QDFFcOEAAAAAMUQkMDAX+2AwGwiAMCA4wDEwk7Ax+lcwMfgoAAAA1"
    "tgxStkgMCAwwwAAAAAAAAAEAAAABAPAAAACgAACL5wAJQMAAAAAAAAABAACL/gAO//8AAAAAwAAAAAAAAAMAAIwYAAkCBwAAAAAA"
    "AMAAAIw8AgRPIi+GL5YvpmpD4XgEFwga0Fw4DFCCiAGLUlCDiAGLT9ASQAsACVCNGAvRV2ASQClAGEAYUY4wHBgMYYNxdGAQYoNy"
    "SIgAiROIAYkfiAKJGIgDiR5gInDwIgISASAIiybRASEAoCkACQxRXDgMfgoEYCJwECICEgGTgDAwiRSgFgAJhBHIAYkPoBEACeMB"
    "oAEACeMChBNwAYATiB6LB+AAgBOEESA7gBFgEHABIQBq9mn2aPZPJgALAAngAK/3KALQMkALZKNAEYv34XgAFwka0Cw5DFCbGAtQ"
    "nBgMYYNxSGKTckhgIiECUCERAXEsci1jg3M+UIIgCIk2iAGLG2AQIAiLCGAgyAGJ0ZA4Y4NzPCMBr8kACWAwYAzlEDBWiwRw8CMA"
    "gDGvwgAJYCDl/iBZIgCvwgAJYBAgCIsEYCDIAokQr7EACYgBiwxgMHAQIwBgDJUVMFKLBWAg5f0gWSIAr6IACa+jAAlQg3AD4Q8g"
    "GRgD0AdAC2Sjr5kACQEAAgQAwAAJDFK2SAxT7eAMCA1QDAgM4GRTZWPmSmfyUPFPIi8G0ANACwAJfwRPJgALAAkMDQqgBkwGTQZO"
    "Bk8GUAZRBlIGUwZUBlUGVgZXBlgGWQZaBlsGXAZdBl4GXw5MDk0OTg5PDlAOUQ5SDlMOVA5VDlYOVw5YDlkOWg5bDlwOXQ5eDl8A"
    "AI5QAAQMfpigAACOYAAEDH6ZIAAAjoAABAx+mTAAAI6gAJgMfpk4DH5R8Ax+mUoMflHwDH6ZXAx+UfAMfpluDH5R8Ax+mYAMflHw"
    "DH6Zkgx+UfAMfpmkDH5R8Ax+mbYMflHwDH6ZyAx+UfAMfpnaDH5R8Ax+mewMflHwDH6Z/gx+UfAMfpoQDH5R8Ax+miIMflHwDH6a"
    "NAx+UfAMfppGDH5R8Ax+mlgMflHwDH6aYgx+UfAMfppsDH5R8AAAkFkAAQQAAJBjAAEEAACQbQABAwAAkHgACgZgBmEGYgZjByEA"
    "AJF1AAN+43AAAJKtABd9cAAMf4VQBAAAAAx/MJwACAAADAaTcAAAk40AB31wAAwGk3AAAJjlAAMcMygAAJkVAAJ/dwAAmU0AAn93"
    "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"
    "MZYAAwAADH7nwAAA2UEAB37oUAx9cAAAANlRAAt+9bAMfufADH+N3AAA2okAB37oUAx9cAAAANqZABN+5AAMftwwDH7oAAx+55AM"
    "fufAAADcaQArfuQADH7cMAx+6AAMf0CoDH7j0Ax/QKoMfuOgDH+P5AAFAAAMfXAADH7oUAAA3J0AB38/mAx+9bAAAN3VAAd+6FAM"
    "fXAAAADd5QADfz+YAADfPQAbfuQADH7cMAx+55AMfvVQDH1wAAx+49AMfuOgAADfZQADf4/SAADhTQAHfuhQDH1wAAAA4V0AA37n"
    "wAAA4WkAB37j0Ax+46AAAOMxABN+41AMfuMwDH7oUAx9cAAMfueQAADjWQAHfuPQDH7joAAA5OEAI31wAAx+5AAMftwwDH7jUAx+"
    "4zAMfvVQDH7j0Ax+46AMDUPQAADlDQADfuhQAADuRQADf3ccAADuVQADf0EMAADuZQADf0EcAADudQADf0EsAADuhQADf0E8AADu"
    "lQADf0FMAADupQADf0H8AADutQADf0MkAADuxQADf0RMAADu1QADf0TUAADu5QADf1DEAADu9QADf1EMAADvBQADf0ysAADvFQAD"
    "f0z0AADvJQADf018AADvNQADf04EAADvRQADf06MAADvVQADf08UAADvZQADf0+cAADvdQADf3BAAADvhQADf3DIAADvlQADf3Rs"
    "AADvpQADf3V8AADvtQADf3T0AADvxQADf3ZMAADv1QADf2CEAADv5QADf1/8AADv9QADf190AADwBQADf17sAADwFQADf15kAADw"
    "JQADf13cAADwNQADf11UAADwRQADf1zMAADwVQADf2EMAADwZQADf2GUAADwdQADf2IcAADwhQADf2KkAADwlQADf2MsAADwpQAD"
    "f2O0AADwtQADf2Q8AADwxQADf2TEAADw1QADf2VMAADw5QADf23MAADw9QADf21EAADxBQADf2y8AADxFQADf2w0AADxJQADf2us"
    "AADxNQADf2skAADxRQADf2qcAADxVQADf2oUAADxZQADf2XUAADxdQADf2ZcAADxhQADf2bkAADxlQADf2dsAADxpQADf2f0AADx"
    "tQADf2h8AADxxQADf2kEAADx1QADf2mMAADx5QADf1HkAADx9QADf3ekAAD2XQAHf0DYDH8yqAAA9m0AB39A4gx/MrwAAPZ9AAd/"
    "QOwMfzLQAAD2jQAHf0D2DH8y5AAA9p0AB39BAAx/MvgAAPdNAH9/QVwMfzDQDH9BZgx/MNAMf0FwDH8w0Ax/QXoMfzDQDH9BhAx/"
    "MNAMf0GODH8w0Ax/QZgMfzDQDH9Bogx/MNAMf0GsDH8w0Ax/QbYMfzDQDH9BwAx/MNAMf0HKDH8w0Ax/QdQMfzDQDH9B3gx/MNAM"
    "f0HoDH8w0Ax/QfIMfzDQAAD4dQB/f0KEDH8w0Ax/Qo4MfzDQDH9CmAx/MNAMf0KiDH8w0Ax/QqwMfzDQDH9Ctgx/MNAMf0LADH8w"
    "0Ax/QsoMfzDQDH9C1Ax/MNAMf0LeDH8w0Ax/QugMfzDQDH9C8gx/MNAMf0L8DH8w0Ax/QwYMfzDQDH9DEAx/MNAMf0MaDH8w0AAA"
    "+Z0Af39DrAx/MwwMf0O2DH8zDAx/Q8AMfzMMDH9Dygx/MwwMf0PUDH8zDAx/Q94MfzMMDH9D6Ax/MwwMf0PyDH8zDAx/Q/wMfzMM"
    "DH9EBgx/MwwMf0QQDH8zDAx/RBoMfzMMDH9EJAx/MwwMf0QuDH8zDAx/RDgMfzMMDH9EQgx/MwwAAPolAH9/Q6wMfzMMTH9Dtgx/"
    "MwxMf0PADH8zDEx/Q8oMfzMMTH9D1Ax/MwxMf0PeDH8zDEx/Q+gMfzMMTH9D8gx/MwxMf0P8DH8zDEx/RAYMfzMMTH9EEAx/MwxM"
    "f0QaDH8zDEx/RCQMfzMMTH9ELgx/MwxMf0Q4DH8zDEx/REIMfzMMAAEB/QA/f0VcDH8w0Ax/RW4MfzDQDH9FgAx/MNAMf0WSDH8w"
    "0Ax/RaQMfzDQDH9Ftgx/MNAMf0XIDH8w0Ax/RdoMfzDQAAECRQB/f0XsDH8zSAx/Rf4MfzNIDH9GEAx/M0gMf0YiDH8zSAx/RjQM"
    "fzNIDH9GRgx/M0gMf0ZYDH8zSAx/RmoMfzNIDH9GfAx/M0gMf0aODH8zSAx/RqAMfzNIDH9Gsgx/M0gMf0bEDH8zSAx/RtYMfzNI"
    "DH9G6Ax/M0gMf0b6DH8zSAABAs0Af39HDAx/M0gMf0ceDH8zSAx/RzAMfzNIDH9HQgx/M0gMf0dUDH8zSAx/R2YMfzNIDH9HeAx/"
    "M0gMf0eKDH8zSAx/R5wMfzNIDH9Hrgx/M0gMf0fADH8zSAx/R9IMfzNIDH9H5Ax/M0gMf0f2DH8zSAx/SAgMfzNIDH9IGgx/M0gA"
    "AQNVAH9/SCwMfzNIDH9IPgx/M0gMf0hQDH8zSAx/SGIMfzNIDH9IdAx/M0gMf0iGDH8zSAx/SJgMfzNIDH9Iqgx/M0gMf0i8DH8z"
    "SAx/SM4MfzNIDH9I4Ax/M0gMf0jyDH8zSAx/SQQMfzNIDH9JFgx/M0gMf0koDH8zSAx/SToMfzNIAAED3QB/f0lMDH8zSAx/SV4M"
    "fzNIDH9JcAx/M0gMf0mCDH8zSAx/SZQMfzNIDH9Jpgx/M0gMf0m4DH8zSAx/ScoMfzNIDH9J3Ax/M0gMf0nuDH8zSAx/SgAMfzNI"
    "DH9KEgx/M0gMf0okDH8zSAx/SjYMfzNIDH9KSAx/M0gMf0paDH8zSAABBGUAf39KbAx/M0gMf0p+DH8zSAx/SpAMfzNIDH9Kogx/"
    "M0gMf0q0DH8zSAx/SsYMfzNIDH9K2Ax/M0gMf0rqDH8zSAx/SvwMfzNIDH9LDgx/M0gMf0sgDH8zSAx/SzIMfzNIDH9LRAx/M0gM"
    "f0tWDH8zSAx/S2gMfzNIDH9Legx/M0gAAQTtAH9/S4wMfzNIDH9Lngx/M0gMf0uwDH8zSAx/S8IMfzNIDH9L1Ax/M0gMf0vmDH8z"
    "SAx/S/gMfzNIDH9MCgx/M0gMf0wcDH8zSAx/TC4MfzNIDH9MQAx/M0gMf0xSDH8zSAx/TGQMfzNIDH9Mdgx/M0gMf0yIDH8zSAx/"
    "TJoMfzNIAAEGFQA/f1AkDH8w0Ax/UC4MfzDQDH9QOAx/MNAMf1BCDH8w0Ax/UEwMfzDQDH9QVgx/MNAMf1BgDH8w0Ax/UGoMfzDQ"
    "AAEGXQA/f1B0DH8w0Ax/UH4MfzDQDH9QiAx/MNAMf1CSDH8w0Ax/UJwMfzDQDH9Qpgx/MNAMf1CwDH8w0Ax/ULoMfzDQAAEHNQA/"
    "f1FUDH8zNAx/UWYMfzM0DH9ReAx/MzQMf1GKDH8zNAx/UZwMfzM0DH9Rrgx/MzQMf1HADH8zNAx/UdIMfzM0AAESHQB/f1IsDH8z"
    "IAx/UjYMfzMgDH9SQAx/MyAMf1JKDH8zIAx/UlQMfzMgDH9SXgx/MyAMf1JoDH8zIAx/UnIMfzMgDH9SfAx/MyAMf1KGDH8zIAx/"
    "UpAMfzMgDH9Smgx/MyAMf1KkDH8zIAx/Uq4MfzMgDH9SuAx/MyAMf1LCDH8zIAABEqUAf39SzAx/MyAMf1LWDH8zIAx/UuAMfzMg"
    "DH9S6gx/MyAMf1L0DH8zIAx/Uv4MfzMgDH9TCAx/MyAMf1MSDH8zIAx/UxwMfzMgDH9TJgx/MyAMf1MwDH8zIAx/UzoMfzMgDH9T"
    "RAx/MyAMf1NODH8zIAx/U1gMfzMgDH9TYgx/MyAAARMtAH9/U2wMfzMgDH9Tdgx/MyAMf1OADH8zIAx/U4oMfzMgDH9TlAx/MyAM"
    "f1OeDH8zIAx/U6gMfzMgDH9Tsgx/MyAMf1O8DH8zIAx/U8YMfzMgDH9T0Ax/MyAMf1PaDH8zIAx/U+QMfzMgDH9T7gx/MyAMf1P4"
    "DH8zIAx/VAIMfzMgAAETtQB/f1QMDH8zIAx/VBYMfzMgDH9UIAx/MyAMf1QqDH8zIAx/VDQMfzMgDH9UPgx/MyAMf1RIDH8zIAx/"
    "VFIMfzMgDH9UXAx/MyAMf1RmDH8zIAx/VHAMfzMgDH9Uegx/MyAMf1SEDH8zIAx/VI4MfzMgDH9UmAx/MyAMf1SiDH8zIAABFD0A"
    "f39UrAx/MyAMf1S2DH8zIAx/VMAMfzMgDH9Uygx/MyAMf1TUDH8zIAx/VN4MfzMgDH9U6Ax/MyAMf1TyDH8zIAx/VPwMfzMgDH9V"
    "Bgx/MyAMf1UQDH8zIAx/VRoMfzMgDH9VJAx/MyAMf1UuDH8zIAx/VTgMfzMgDH9VQgx/MyAAARTFAH9/VUwMfzMgDH9VVgx/MyAM"
    "f1VgDH8zIAx/VWoMfzMgDH9VdAx/MyAMf1V+DH8zIAx/VYgMfzMgDH9Vkgx/MyAMf1WcDH8zIAx/VaYMfzMgDH9VsAx/MyAMf1W6"
    "DH8zIAx/VcQMfzMgDH9Vzgx/MyAMf1XYDH8zIAx/VeIMfzMgAAEVTQB/f1XsDH8zIAx/VfYMfzMgDH9WAAx/MyAMf1YKDH8zIAx/"
    "VhQMfzMgDH9WHgx/MyAMf1YoDH8zIAx/VjIMfzMgDH9WPAx/MyAMf1ZGDH8zIAx/VlAMfzMgDH9WWgx/MyAMf1ZkDH8zIAx/Vm4M"
    "fzMgDH9WeAx/MyAMf1aCDH8zIAABFdUAf39WjAx/MyAMf1aWDH8zIAx/VqAMfzMgDH9Wqgx/MyAMf1a0DH8zIAx/Vr4MfzMgDH9W"
    "yAx/MyAMf1bSDH8zIAx/VtwMfzMgDH9W5gx/MyAMf1bwDH8zIAx/VvoMfzMgDH9XBAx/MyAMf1cODH8zIAx/VxgMfzMgDH9XIgx/"
    "MyAAARZdAH9/VywMfzMgDH9XNgx/MyAMf1dADH8zIAx/V0oMfzMgDH9XVAx/MyAMf1deDH8zIAx/V2gMfzMgDH9Xcgx/MyAMf1d8"
    "DH8zIAx/V4YMfzMgDH9XkAx/MyAMf1eaDH8zIAx/V6QMfzMgDH9Xrgx/MyAMf1e4DH8zIAx/V8IMfzMgAAEW5QB/f1fMDH8zIAx/"
    "V9YMfzMgDH9X4Ax/MyAMf1fqDH8zIAx/V/QMfzMgDH9X/gx/MyAMf1gIDH8zIAx/WBIMfzMgDH9YHAx/MyAMf1gmDH8zIAx/WDAM"
    "fzMgDH9YOgx/MyAMf1hEDH8zIAx/WE4MfzMgDH9YWAx/MyAMf1hiDH8zIAABF20Af39YbAx/MyAMf1h2DH8zIAx/WIAMfzMgDH9Y"
    "igx/MyAMf1iUDH8zIAx/WJ4MfzMgDH9YqAx/MyAMf1iyDH8zIAx/WLwMfzMgDH9Yxgx/MyAMf1jQDH8zIAx/WNoMfzMgDH9Y5Ax/"
    "MyAMf1juDH8zIAx/WPgMfzMgDH9ZAgx/MyAAARf1AH9/WQwMfzMgDH9ZFgx/MyAMf1kgDH8zIAx/WSoMfzMgDH9ZNAx/MyAMf1k+"
    "DH8zIAx/WUgMfzMgDH9ZUgx/MyAMf1lcDH8zIAx/WWYMfzMgDH9ZcAx/MyAMf1l6DH8zIAx/WYQMfzMgDH9Zjgx/MyAMf1mYDH8z"
    "IAx/WaIMfzMgAAEYfQB/f1msDH8zIAx/WbYMfzMgDH9ZwAx/MyAMf1nKDH8zIAx/WdQMfzMgDH9Z3gx/MyAMf1noDH8zIAx/WfIM"
    "fzMgDH9Z/Ax/MyAMf1oGDH8zIAx/WhAMfzMgDH9aGgx/MyAMf1okDH8zIAx/Wi4MfzMgDH9aOAx/MyAMf1pCDH8zIAABGQUAf39a"
    "TAx/MyAMf1pWDH8zIAx/WmAMfzMgDH9aagx/MyAMf1p0DH8zIAx/Wn4MfzMgDH9aiAx/MyAMf1qSDH8zIAx/WpwMfzMgDH9apgx/"
    "MyAMf1qwDH8zIAx/WroMfzMgDH9axAx/MyAMf1rODH8zIAx/WtgMfzMgDH9a4gx/MyAAARmNAH9/WuwMfzMgDH9a9gx/MyAMf1sA"
    "DH8zIAx/WwoMfzMgDH9bFAx/MyAMf1seDH8zIAx/WygMfzMgDH9bMgx/MyAMf1s8DH8zIAx/W0YMfzMgDH9bUAx/MyAMf1taDH8z"
    "IAx/W2QMfzMgDH9bbgx/MyAMf1t4DH8zIAx/W4IMfzMgAAEaFQB/f1uMDH8zIAx/W5YMfzMgDH9boAx/MyAMf1uqDH8zIAx/W7QM"
    "fzMgDH9bvgx/MyAMf1vIDH8zIAx/W9IMfzMgDH9b3Ax/MyAMf1vmDH8zIAx/W/AMfzMgDH9b+gx/MyAMf1wEDH8zIAx/XA4MfzMg"
    "DH9cGAx/MyAMf1wiDH8zIAABGp0Af39cLAx/MyAMf1w2DH8zIAx/XEAMfzMgDH9cSgx/MyAMf1xUDH8zIAx/XF4MfzMgDH9caAx/"
    "MyAMf1xyDH8zIAx/XHwMfzMgDH9chgx/MyAMf1yQDH8zIAx/XJoMfzMgDH9cpAx/MyAMf1yuDH8zIAx/XLgMfzMgDH9cwgx/MyAA"
    "ARslAH9/UiwMfzMgTH9SNgx/MyBMf1JADH8zIEx/UkoMfzMgTH9SVAx/MyBMf1JeDH8zIEx/UmgMfzMgTH9Scgx/MyBMf1J8DH8z"
    "IEx/UoYMfzMgTH9SkAx/MyBMf1KaDH8zIEx/UqQMfzMgTH9Srgx/MyBMf1K4DH8zIEx/UsIMfzMgAAEbrQB/f1LMDH8zIEx/UtYM"
    "fzMgTH9S4Ax/MyBMf1LqDH8zIEx/UvQMfzMgTH9S/gx/MyBMf1MIDH8zIEx/UxIMfzMgTH9THAx/MyBMf1MmDH8zIEx/UzAMfzMg"
    "TH9TOgx/MyBMf1NEDH8zIEx/U04MfzMgTH9TWAx/MyBMf1NiDH8zIAABHDUAf39TbAx/MyBMf1N2DH8zIEx/U4AMfzMgTH9Tigx/"
    "MyBMf1OUDH8zIEx/U54MfzMgTH9TqAx/MyBMf1OyDH8zIEx/U7wMfzMgTH9Txgx/MyBMf1PQDH8zIEx/U9oMfzMgTH9T5Ax/MyBM"
    "f1PuDH8zIEx/U/gMfzMgTH9UAgx/MyAAARy9AH9/VAwMfzMgTH9UFgx/MyBMf1QgDH8zIEx/VCoMfzMgTH9UNAx/MyBMf1Q+DH8z"
    "IEx/VEgMfzMgTH9UUgx/MyBMf1RcDH8zIEx/VGYMfzMgTH9UcAx/MyBMf1R6DH8zIEx/VIQMfzMgTH9Ujgx/MyBMf1SYDH8zIEx/"
    "VKIMfzMgAAEdRQB/f1SsDH8zIEx/VLYMfzMgTH9UwAx/MyBMf1TKDH8zIEx/VNQMfzMgTH9U3gx/MyBMf1ToDH8zIEx/VPIMfzMg"
    "TH9U/Ax/MyBMf1UGDH8zIEx/VRAMfzMgTH9VGgx/MyBMf1UkDH8zIEx/VS4MfzMgTH9VOAx/MyBMf1VCDH8zIAABHc0Af39VTAx/"
    "MyBMf1VWDH8zIEx/VWAMfzMgTH9Vagx/MyBMf1V0DH8zIEx/VX4MfzMgTH9ViAx/MyBMf1WSDH8zIEx/VZwMfzMgTH9Vpgx/MyBM"
    "f1WwDH8zIEx/VboMfzMgTH9VxAx/MyBMf1XODH8zIEx/VdgMfzMgTH9V4gx/MyAAAR5VAH9/VewMfzMgTH9V9gx/MyBMf1YADH8z"
    "IEx/VgoMfzMgTH9WFAx/MyBMf1YeDH8zIEx/VigMfzMgTH9WMgx/MyBMf1Y8DH8zIEx/VkYMfzMgTH9WUAx/MyBMf1ZaDH8zIEx/"
    "VmQMfzMgTH9Wbgx/MyBMf1Z4DH8zIEx/VoIMfzMgAAEe3QB/f1aMDH8zIEx/VpYMfzMgTH9WoAx/MyBMf1aqDH8zIEx/VrQMfzMg"
    "TH9Wvgx/MyBMf1bIDH8zIEx/VtIMfzMgTH9W3Ax/MyBMf1bmDH8zIEx/VvAMfzMgTH9W+gx/MyBMf1cEDH8zIEx/Vw4MfzMgTH9X"
    "GAx/MyBMf1ciDH8zIAABH2UAf39XLAx/MyBMf1c2DH8zIEx/V0AMfzMgTH9XSgx/MyBMf1dUDH8zIEx/V14MfzMgTH9XaAx/MyBM"
    "f1dyDH8zIEx/V3wMfzMgTH9Xhgx/MyBMf1eQDH8zIEx/V5oMfzMgTH9XpAx/MyBMf1euDH8zIEx/V7gMfzMgTH9Xwgx/MyAAAR/t"
    "AH9/V8wMfzMgTH9X1gx/MyBMf1fgDH8zIEx/V+oMfzMgTH9X9Ax/MyBMf1f+DH8zIEx/WAgMfzMgTH9YEgx/MyBMf1gcDH8zIEx/"
    "WCYMfzMgTH9YMAx/MyBMf1g6DH8zIEx/WEQMfzMgTH9YTgx/MyBMf1hYDH8zIEx/WGIMfzMgAAEgdQB/f1hsDH8zIEx/WHYMfzMg"
    "TH9YgAx/MyBMf1iKDH8zIEx/WJQMfzMgTH9Yngx/MyBMf1ioDH8zIEx/WLIMfzMgTH9YvAx/MyBMf1jGDH8zIEx/WNAMfzMgTH9Y"
    "2gx/MyBMf1jkDH8zIEx/WO4MfzMgTH9Y+Ax/MyBMf1kCDH8zIAABIP0Af39ZDAx/MyBMf1kWDH8zIEx/WSAMfzMgTH9ZKgx/MyBM"
    "f1k0DH8zIEx/WT4MfzMgTH9ZSAx/MyBMf1lSDH8zIEx/WVwMfzMgTH9ZZgx/MyBMf1lwDH8zIEx/WXoMfzMgTH9ZhAx/MyBMf1mO"
    "DH8zIEx/WZgMfzMgTH9Zogx/MyAAASGFAH9/WawMfzMgTH9Ztgx/MyBMf1nADH8zIEx/WcoMfzMgTH9Z1Ax/MyBMf1neDH8zIEx/"
    "WegMfzMgTH9Z8gx/MyBMf1n8DH8zIEx/WgYMfzMgTH9aEAx/MyBMf1oaDH8zIEx/WiQMfzMgTH9aLgx/MyBMf1o4DH8zIEx/WkIM"
    "fzMgAAEiDQB/f1pMDH8zIEx/WlYMfzMgTH9aYAx/MyBMf1pqDH8zIEx/WnQMfzMgTH9afgx/MyBMf1qIDH8zIEx/WpIMfzMgTH9a"
    "nAx/MyBMf1qmDH8zIEx/WrAMfzMgTH9augx/MyBMf1rEDH8zIEx/Ws4MfzMgTH9a2Ax/MyBMf1riDH8zIAABIpUAf39a7Ax/MyBM"
    "f1r2DH8zIEx/WwAMfzMgTH9bCgx/MyBMf1sUDH8zIEx/Wx4MfzMgTH9bKAx/MyBMf1syDH8zIEx/WzwMfzMgTH9bRgx/MyBMf1tQ"
    "DH8zIEx/W1oMfzMgTH9bZAx/MyBMf1tuDH8zIEx/W3gMfzMgTH9bggx/MyAAASMdAH9/W4wMfzMgTH9blgx/MyBMf1ugDH8zIEx/"
    "W6oMfzMgTH9btAx/MyBMf1u+DH8zIEx/W8gMfzMgTH9b0gx/MyBMf1vcDH8zIEx/W+YMfzMgTH9b8Ax/MyBMf1v6DH8zIEx/XAQM"
    "fzMgTH9cDgx/MyBMf1wYDH8zIEx/XCIMfzMgAAElkQB/f25UDH8w0Ax/bl4MfzDQDH9uaAx/MNAMf25yDH8w0Ax/bnwMfzDQDH9u"
    "hgx/MNAMf26QDH8w0Ax/bpoMfzDQDH9upAx/MNAMf26uDH8w0Ax/brgMfzDQDH9uwgx/MNAMf27MDH8w0Ax/btYMfzDQDH9u4Ax/"
    "MNAMf27qDH8w0AABJhkB/39u9Ax/MNAMf27+DH8w0Ax/bwgMfzDQDH9vEgx/MNAMf28cDH8w0Ax/byYMfzDQDH9vMAx/MNAMf286"
    "DH8w0Ax/b0QMfzDQDH9vTgx/MNAMf29YDH8w0Ax/b2IMfzDQDH9vbAx/MNAMf292DH8w0Ax/b4AMfzDQDH9vigx/MNAMf2+UDH8w"
    "0Ax/b54MfzDQDH9vqAx/MNAMf2+yDH8w0Ax/b7wMfzDQDH9vxgx/MNAMf2/QDH8w0Ax/b9oMfzDQDH9v5Ax/MNAMf2/uDH8w0Ax/"
    "b/gMfzDQDH9wAgx/MNAMf3AMDH8w0Ax/cBYMfzDQDH9wIAx/MNAMf3AqDH8w0Ax/cDQMfzDQTH9wKgx/MNBMf3AgDH8w0Ex/cBYM"
    "fzDQTH9wDAx/MNBMf3ACDH8w0Ex/b/gMfzDQTH9v7gx/MNBMf2/kDH8w0Ex/b9oMfzDQTH9v0Ax/MNBMf2/GDH8w0Ex/b7wMfzDQ"
    "TH9vsgx/MNBMf2+oDH8w0Ex/b54MfzDQTH9vlAx/MNBMf2+KDH8w0Ex/b4AMfzDQTH9vdgx/MNBMf29sDH8w0Ex/b2IMfzDQTH9v"
    "WAx/MNBMf29ODH8w0Ex/b0QMfzDQTH9vOgx/MNBMf28wDH8w0Ex/byYMfzDQTH9vHAx/MNBMf28SDH8w0Ex/bwgMfzDQTH9u/gx/"
    "MNAAASm9AH9/ctAMfzDQTH9y2gx/MNBMf3LkDH8w0Ex/cu4MfzDQTH9y+Ax/MNBMf3MCDH8w0Ex/cwwMfzDQTH9zFgx/MNBMf3Mg"
    "DH8w0Ex/cyoMfzDQTH9zNAx/MNBMf3M+DH8w0Ex/c0gMfzDQTH9zUgx/MNBMf3NcDH8w0Ex/c2YMfzDQAAEqRQB/f3LQDH8w0Ax/"
    "ctoMfzDQDH9y5Ax/MNAMf3LuDH8w0Ax/cvgMfzDQDH9zAgx/MNAMf3MMDH8w0Ax/cxYMfzDQDH9zIAx/MNAMf3MqDH8w0Ax/czQM"
    "fzDQDH9zPgx/MNAMf3NIDH8w0Ax/c1IMfzDQDH9zXAx/MNAMf3NmDH8w0AABKs0Ax39zcAx/MNBMf3N6DH8w0Ex/c4QMfzDQTH9z"
    "jgx/MNBMf3OYDH8w0Ex/c6IMfzDQTH9zrAx/MNBMf3O2DH8w0Ex/c8AMfzDQTH9zygx/MNBMf3PUDH8w0Ex/c94MfzDQTH9z6Ax/"
    "MNBMf3PyDH8w0Ex/c/wMfzDQTH90Bgx/MNBMf3QQDH8w0Ex/dBoMfzDQTH90JAx/MNBMf3QuDH8w0Ex/dDgMfzDQTH90Qgx/MNBM"
    "f3RMDH8w0Ex/dFYMfzDQTH90YAx/MNAAASudAMd/c3AMfzDQDH9zegx/MNAMf3OEDH8w0Ax/c44MfzDQDH9zmAx/MNAMf3OiDH8w"
    "0Ax/c6wMfzDQDH9ztgx/MNAMf3PADH8w0Ax/c8oMfzDQDH9z1Ax/MNAMf3PeDH8w0Ax/c+gMfzDQDH9z8gx/MNAMf3P8DH8w0Ax/"
    "dAYMfzDQDH90EAx/MNAMf3QaDH8w0Ax/dCQMfzDQDH90Lgx/MNAMf3Q4DH8w0Ax/dEIMfzDQDH90TAx/MNAMf3RWDH8w0Ax/dGAM"
    "fzDQAAEsbQB/fzNcDH8w0Ax/M34MfzDQDH8zoAx/MNAMfzPCDH8w0Ax/M+QMfzDQDH80Bgx/MNAMfzQoDH8w0Ax/NEoMfzDQDH80"
    "bAx/MNAMfzSODH8w0Ax/NLAMfzDQDH800gx/MNAMfzT0DH8w0Ax/NRYMfzDQDH81OAx/MNAMfzVaDH8w0AABLPUAB381fAx/MNAA"
    "ATEhAG9+6qAMfuqwDH7rcAx+7AAMfu1QDH7usAx+78AMfvAADH7wQAx+8HAMfvCgDH+K5Ax+8CAMfvDgDH7moAx/iuQMfvGgDH7y"
    "YAx+8yAMfu9gDH7vkAx+7eAMfurwDH7skAx+7SAMfuswDH7rsAx+7vAAATfBABt+9fAMfzj0DH8yRAx/CEAMfv5gDH78UAx+/FAA"
    "AUAxAx8L4AAAC+ABkAphQwEHCBrQBDgMkAUBBwka0AMACzkMAMwAyAx9cAAMS3ycYJIoAmGDcURik3JEYCEhAZAVAZyQFAgU0QrS"
    "C+MCYBIiAlAXEgZQGBIHkAYxDJAFQxCP9DIMAAsACQJMArgAqACwAAkMUQsoDH+FUFCAGQBQghkDUIMZBFCIGQdQhxkIUIsZC1CM"
    "GQxQjRkNUI4ZDlCPGQ9QihkJYYNxQGKTckBgEiIChRJyBCIBkBIBjHEAYR5BEYkB0QphEJALCRSQCgGNkAkJFZAIAYyQBwkUAAsA"
    "CQDEAMAAmgCSALAAqAAJDFFcGNEGYBLSBhIDYyNzXBMDcVBgEHJMIgBzTAALIwAMS3m0DH+CwNEQoAEACdEQL4Yvli+mTyJqQy8W"
    "v24ACb9+AAm/3gAJ0AdACwAJYfZBC2Sjv5oACbBOAAlPJmr2afYAC2j2AAkMfgoYDH8IQAx+/mDQAUArAAkACQx+9fAvhi+WL6Yv"
    "tk8i0BNAC+RVIAiJGdEU4FQhAdEUYBHRFCEB0BBACwAJv6wACdARQAsACSAIiQiwHwAJ0QjgACEC0QchAqAB4AHgAE8ma/Zq9mn2"
    "AAto9gAJDAbAQAxRCQwMf44ADH718Ax/grAMSFGWDH+Cogx+/FAvhi+WL6Yvtk8i0RpqEiqoiSPgACEC2xhksr8DZLLgVRkCUIIZ"
    "A1CDGQTQFEALZLLQE0ALZLKQGAGNkBQJFpAVAY2QEQkWkBGREQkVkBDhAQgUvx97BEoQi95PJmv2avZp9gALaPYAgACEAJAAkgEA"
    "AMsACQx/jgQMf44IDAgsAAwILUBPIi9Gv7oACWTy0BNACwAJZPYgCIkZ0RHSEWMWIjFyAtYMYGJwASYCQAgwbCAykA8DBwMa0Asz"
    "DOUz4AAjAkUQj/xzBEQQi+jgAU8mAAsACQDMAAkMf44EDAghYAxMJOwMf4UCDH1wAJAQBAcBGtAIMQxSEkIIQghQFDIMcUSFJyEB"
    "UCERAVAiAAsRAgDMAAkMfXAA0QdgFCAIiQg0AI0CYBSv+AAJZAPQLEArAAkACwAJAAkMf46oAAFD9AK+DAiMwC5MTnEtS0w8LEpJ"
    "QQAAL4Yvlk8ivhQACeAMLwbQDi8G4HQvBlWLVoznANAKQAvkAH8MTyZp9gALaPZPIi9G0ARACwAJv+Nk9k8mAAsACQAJDH7+YAwN"
    "v6AMEC8gL4Yvli+mL7Yvxi/WL+ZPIl34XPloQ2lTamNrc27FL9Zkg2WTZqPQJEALZ7N/BCAIiTfRImESLxZgxUAYYA8vBmDFQBhg"
    "Dy8G0B1V8UALZLMvBtAcVfFAC2SzYfYxCEEILxbQF2XTQAtks2H2MBxS8hIO0BRV8UALZLMvBtAQVfFAC2SzYfYxDEEILxbQDWXT"
    "QAtks2H2MBxS8hIPfwxOEIu9TyZu9m32bPZr9mr2afZo9gAL4AEACQwNQ9AMY/z4DAaSUAwGkfDTIaAkAAnTJKAhAAnTIKAeAAnT"
    "IKAbAAlgQ4gCi/lPIlDxLwa/9QAJfwQgCIkH0QXSBeMDYBYQIUMQi/vgAU8mAAsACQxj/PgMDTjE0w/QCTBc0QkwFokK0QhhEmBj"
    "MBjRBzAc0QcwFokBQysACQAL4AAACf+AAAAAwAAADFPt4P/4AAAA4AAADA0rQAwNRPAMDTSwDA0+UAx/jwRPIi+GL5Yvpi+20CrU"
    "K0ALAAnRK+ABIQLQKkAL5ADQKkAL5C4gCIk90ChAC+QEIAiJONsn2SfqBGS24XgEFwga0Cc4DGCWKALgLhgBYJYYAmCWGAPQI0AL"
    "AAnQHWACYYNxZCECYJYYCxgNYJYYDBgOYJYYD2GDcUDgByEAcQgYGeAAIQIRAeB/cRAhAHEGYJYhAUoQi9DRCOABIQDQDtQPQAsA"
    "CWv2avZp9mj2TyYAC+ABAAkMCG/QDFFcOEAAAAAMUQkMDAX+2AwGwiAMCA4wDEwk7Ax/kVAMfgoAAAAvtwxStkgMCAwwwAAAAAAA"
    "AAEAAAABAPAAAACgAAFGuwAJQMAAAAAAAAABAAFG0gAO//8AAAAAwAAAAAAAAAMAAUbsAAkCBwAAAAAAAMAAAUcQAZRPIi+GL5Yv"
    "pmpD4XgEFwga0Fw4DFCCiAGLUlCDiAGLT9ASQAsACVCNGAvRV2ASQClAGEAYUY4wHBgMYYNxdGAQYoNySIgAiROIAYkfiAKJGIgD"
    "iR5gInDwIgISASAIiybRASEAoCkACQxRXDgMfgoEYCJwECICEgGTgDAwiRSgFgAJhBHIAYkPoBEACeMBoAEACeMChBNwAYATiB6L"
    "B+AAgBOEESA7gBFgEHABIQBq9mn2aPZPJgALAAngAK/3KALQMkALZKNAEYv34XgAFwka0Cw5DFCbGAtQnBgMYYNxSGKTckhgIiEC"
    "UCERAXEsci1jg3M+UIIgCIk2iAGLG2AQIAiLCGAgyAGJ0ZA4Y4NzPCMBr8kACWAwYAzlEDBWiwRw8CMAgDGvwgAJYCDl/iBZIgCv"
    "wgAJYBAgCIsEYCDIAokQr7EACYgBiwxgMHAQIwBgDJUVMFKLBWAg5f0gWSIAr6IACa+jAAlQg3AD4Q8gGRgD0AdAC2Sjr5kACQEA"
    "AgQAwAAJDFK2SAxT7eAMCA1QDAgM4AABSLAAYgZkBmUGZgZnBmgGaQZqBmsGbAZtBm4GbwZwBnEGcgZzBnQGdQZ2BncGeAZ5BnoG"
    "ewZ8Bn0GfhZnFmgWaRZqFmsWbBZtFm4OZA5xDnIOcw50DnUOdg53DngOeQ56DnsOfA59AAFJIAAEDH+UIAABSTAABAx/lKAAAUlQ"
    "AAQMf5SwAAFJcACYDH+UuAx/MNAMf5TKDH8w0Ax/lNwMfzDQDH+U7gx/MNAMf5UADH8w0Ax/lRIMfzDQDH+VJAx/MNAMf5U2DH8w"
    "0Ax/lUgMfzDQDH+VWgx/MNAMf5VsDH8w0Ax/lX4MfzDQDH+VkAx/MNAMf5WiDH8w0Ax/lbQMfzDQDH+Vxgx/MNAMf5XYDH8w0Ax/"
    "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"
    "6oAAAbqNAAN+7PgAAbqdAAN+2PgAAbqtAAN+9JQAAbq9AAN+9NQAAbrNAAN+9RQAAbrdAAN+9VQAAbrtAAN+9ZQAAbr9AAN+9dQA"
    "AbsNAAN+9hQAAbsdAAN+58AAAbstAAN+9uQAAbs9AAN++PAAAbtNAAN++XgAAbtdAAN+/WgAAbttAAN+/fAAAbt9AAN+/ngAAbuN"
    "AAN+/6AAAbudAAN/A9AAAbutAAN/BFgAAbu9AAN/BOAAAbvNAAN/BWgAAbvdAAN/BfAAAbvtAAN/BngAAbv9AAN/BwAAAbwNAAN/"
    "CHQAAbwdAAN/EgQAAbwtAAN/EowAAbw9AAN/ExQAAbxNAAN/FIQAAbxdAAN/FRQAAbxtAAN/FMwAAbx9AAN/FVwAAbyNAAN/FkQA"
    "AbydAAN+2TwAAbytAAN+2UgAAby9AAN+2ZwAAbzNAAN+2agAAbzdAAN/GLgAAbztAAN/GUAAAbz9AAN/G5gAAb0NAAN/H0AAAb0d"
    "AAN/H8gAAb0tAAN/IFAAAb09AAN/IWgAAb1NAAN/IlAAAcPxAQd+5owMfs+8DH7mngx+z7wMfuawDH7PvAx+5sIMfs+8DH7m1Ax+"
    "z7wMfubmDH7PvAx+5vgMfs+8DH7nCgx+z7wMfuccDH7PvAx+5y4Mfs+8DH7nQAx+z7wMfudSDH7PvAx+52QMfs+8DH7ndgx+z7wM"
    "fueIDH7PvAx+55oMfs+8DH7nrAx+z7xMfueaDH7PvEx+54gMfs+8TH7ndgx+z7xMfudkDH7PvEx+51IMfs+8TH7nQAx+z7xMfucu"
    "DH7PvEx+5xwMfs+8TH7nCgx+z7xMfub4DH7PvEx+5uYMfs+8TH7m1Ax+z7xMfubCDH7PvEx+5rAMfs+8TH7mngx+z7xMfuaMDH7P"
    "vAABxrEAv37o0Ax+zTAMfujiDH7NMAx+6PQMfs0wDH7pBgx+zTAMfukYDH7NMAx+6SoMfs0wDH7pPAx+zTAMfulODH7NMAx+6WAM"
    "fs0wDH7pcgx+zTAMfumEDH7NMAx+6ZYMfs0wDH7pqAx+zTAMfum6DH7NMAx+6cwMfs0wDH7p3gx+zTAMfunwDH7NMAx+6gIMfs0w"
    "DH7qFAx+zTAMfuomDH7NMAx+6jgMfs0wDH7qSgx+zTAMfupcDH7NMAx+6m4Mfs0wAAHJKQC3futIDH7twAx+61oMfu3kDH7rbAx+"
    "7ggMfut+DH7uLAx+65AMfu5QDH7rogx+7nQMfuu0DH7umAx+68YMfu68DH7r2Ax+7uAMfuvqDH7vBAx+6/wMfu8oDH7sDgx+70wM"
    "fuwgDH7vcAx+7DIMfu+UDH7sRAx+77gMfuxWDH7v3Ax+7GgMfvAADH7segx+8CQMfuyMDH7wSAx+7J4MfvBsDH7ssAx+8JAMfuzC"
    "DH7wtAx+7NQMfvDYAAHQxQA3fvEgDH7NMAx+8TIMfs0wDH7xRAx+zTAMfvFWDH7NMAx+8WgMfs0wDH7xegx+zTAMfvGMDH7NMAAB"
    "0QUAN37xngx+zTAMfvGwDH7NMAx+8cIMfs0wDH7x1Ax+zTAMfvHmDH7NMAx+8fgMfs0wDH7yCgx+zTAAAdFFADd+8hwMfs0wDH7y"
    "Lgx+zTAMfvJADH7NMAx+8lIMfs0wDH7yZAx+zTAMfvJ2DH7NMAx+8ogMfs0wAAHRhQA3fvKaDH7NMAx+8qwMfs0wDH7yvgx+zTAM"
    "fvLQDH7NMAx+8uIMfs0wDH7y9Ax+zTAMfvMGDH7NMAAB0cUAN37zGAx+zTAMfvMqDH7NMAx+8zwMfs0wDH7zTgx+zTAMfvNgDH7N"
    "MAx+83IMfs0wDH7zhAx+zTAAAdIFADd+85YMfs0wDH7zqAx+zTAMfvO6DH7NMAx+88wMfs0wDH7z3gx+zTAMfvPwDH7NMAx+9AIM"
    "fs0wAAHSRQA3fvQUDH7NMAx+9CYMfs0wDH70OAx+zTAMfvRKDH7NMAx+9FwMfs0wDH70bgx+zTAMfvSADH7NMAAB0xUAP372VAx+"
    "z9AMfvZmDH7P0Ax+9ngMfs/QDH72igx+z9AMfvacDH7P0Ax+9q4Mfs/QDH72wAx+z9AMfvbSDH7P0AAB1SEAf373LAx+z/QMfvc+"
    "DH7P9Ax+91AMfs/0DH73Ygx+z/QMfvd0DH7P9Ax+94YMfs/0DH73mAx+z/QMfveqDH7P9Ax+97wMfs/0DH73zgx+z/QMfvfgDH7P"
    "9Ax+9/IMfs/0DH74BAx+z/QMfvgWDH7P9Ax++CgMfs/0DH74Ogx+z/QAAdWpAId++EwMfs/0DH74Xgx+z/QMfvhwDH7P9Ax++IIM"
    "fs/0DH74lAx+z/QMfvimDH7P9Ax++LgMfs/0DH74ygx+z/QMfvjcDH7P9Ex++MoMfs/0TH74uAx+z/RMfvimDH7P9Ex++JQMfs/0"
    "TH74ggx+z/RMfvhwDH7P9Ex++F4Mfs/0TH74TAx+z/QAAdmZAH9++ggMftAIDH76Ggx+0AgMfvosDH7QCAx++j4MftAIDH76UAx+"
    "0AgMfvpiDH7QCAx++nQMftAIDH76hgx+0AgMfvqYDH7QCAx++qoMftAIDH76vAx+0AgMfvrODH7QCAx++uAMftAIDH768gx+0AgM"
    "fvsEDH7QCAx++xYMftAIAAHaIQB/fvsoDH7QRAx++zoMftBEDH77TAx+0EQMfvteDH7QRAx++3AMftBEDH77ggx+0EQMfvuUDH7Q"
    "RAx++6YMftBEDH77uAx+0EQMfvvKDH7QRAx++9wMftBEDH777gx+0EQMfvwADH7QRAx+/BIMftBEDH78JAx+0EQMfvw2DH7QRAAB"
    "2qkAf378SAx+0IAMfvxaDH7QgAx+/GwMftCADH78fgx+0IAMfvyQDH7QgAx+/KIMftCADH78tAx+0IAMfvzGDH7QgAx+/NgMftCA"
    "DH786gx+0IAMfvz8DH7QgAx+/Q4MftCADH79IAx+0IAMfv0yDH7QgAx+/UQMftCADH79Vgx+0IAAAdvRAH9+/wAMfs0wDH7/Cgx+"
    "zTAMfv8UDH7NMAx+/x4Mfs0wDH7/KAx+zTAMfv8yDH7NMAx+/zwMfs0wDH7/Rgx+zTAMfv9QDH7NMAx+/1oMfs0wDH7/ZAx+zTAM"
    "fv9uDH7NMAx+/3gMfs0wDH7/ggx+zTAMfv+MDH7NMAx+/5YMfs0wAAHgAQB/fwAoDH7QvAx/ADoMftC8DH8ATAx+0LwMfwBeDH7Q"
    "vAx/AHAMftC8DH8Aggx+0LwMfwCUDH7QvAx/AKYMftC8DH8AuAx+0LwMfwDKDH7QvAx/ANwMftC8DH8A7gx+0LwMfwEADH7QvAx/"
    "ARIMftC8DH8BJAx+0LwMfwE2DH7QvAAB4IkAf38BSAx+0LwMfwFaDH7Q4Ax/AWwMftEEDH8Bfgx+0SgMfwGQDH7RTAx/AaIMftFw"
    "DH8BtAx+0ZQMfwHGDH7RuAx/AdgMftHcDH8B6gx+0gAMfwH8DH7SJAx/Ag4MftJIDH8CIAx+0mwMfwIyDH7SkAx/AkQMftK0DH8C"
    "Vgx+0tgAAeERAH9/AmgMftL8DH8Cegx+0vwMfwKMDH7S/Ax/Ap4MftL8DH8CsAx+0vwMfwLCDH7S/Ax/AtQMftL8DH8C5gx+0vwM"
    "fwL4DH7S/Ax/AwoMftL8DH8DHAx+0vwMfwMuDH7S/Ax/A0AMftL8DH8DUgx+0vwMfwNkDH7S/Ax/A3YMftL8AAHhmQB/fwAoDH7Q"
    "vEx/ADoMftC8TH8ATAx+0LxMfwBeDH7QvEx/AHAMftC8TH8Aggx+0LxMfwCUDH7QvEx/AKYMftC8TH8AuAx+0LxMfwDKDH7QvEx/"
    "ANwMftC8TH8A7gx+0LxMfwEADH7QvEx/ARIMftC8TH8BJAx+0LxMfwE2DH7QvAAB4iEAf38BSAx+0LxMfwFaDH7Q4Ex/AWwMftEE"
    "TH8Bfgx+0ShMfwGQDH7RTEx/AaIMftFwTH8BtAx+0ZRMfwHGDH7RuEx/AdgMftHcTH8B6gx+0gBMfwH8DH7SJEx/Ag4MftJITH8C"
    "IAx+0mxMfwIyDH7SkEx/AkQMftK0TH8CVgx+0tgAAeKpAH9/AmgMftL8TH8Cegx+0vxMfwKMDH7S/Ex/Ap4MftL8TH8CsAx+0vxM"
    "fwLCDH7S/Ex/AtQMftL8TH8C5gx+0vxMfwL4DH7S/Ex/AwoMftL8TH8DHAx+0vxMfwMuDH7S/Ex/A0AMftL8TH8DUgx+0vxMfwNk"
    "DH7S/Ex/A3YMftL8AAHjMQAffwOIDH7S/Ax/A5oMftL8DH8DrAx+0vwMfwO+DH7S/AAB5KUB/38HKAx/CnwMfwcyDH8KoAx/BzwM"
    "fwrEDH8HRgx/CugMfwdQDH8LDAx/B1oMfwswDH8HZAx/C1QMfwduDH8LeAx/B3gMfwucDH8Hggx/C8AMfweMDH8L5Ax/B5YMfwwI"
    "DH8HoAx/DCwMfweqDH8MUAx/B7QMfwx0DH8Hvgx/DJgMfwfIDH8MvAx/B9IMfwzgDH8H3Ax/DQQMfwfmDH8NKAx/B/AMfw1MDH8H"
    "+gx/DXAMfwgEDH8NlAx/CA4Mfw24DH8IGAx/DdwMfwgiDH8OAAx/CCwMfw4kDH8INgx/DkgMfwhADH8ObAx/CEoMfw6QDH8IVAx/"
    "DrQMfwheDH8O2Ax/CGgMfw78TH8IXgx/DthMfwhUDH8OtEx/CEoMfw6QTH8IQAx/DmxMfwg2DH8OSEx/CCwMfw4kTH8IIgx/DgBM"
    "fwgYDH8N3Ex/CA4Mfw24TH8IBAx/DZRMfwf6DH8NcEx/B/AMfw1MTH8H5gx/DShMfwfcDH8NBEx/B9IMfwzgTH8HyAx/DLxMfwe+"
    "DH8MmEx/B7QMfwx0TH8Hqgx/DFBMfwegDH8MLEx/B5YMfwwITH8HjAx/C+RMfweCDH8LwEx/B3gMfwucTH8Hbgx/C3hMfwdkDH8L"
    "VEx/B1oMfwswTH8HUAx/CwxMfwdGDH8K6Ex/BzwMfwrETH8HMgx/CqAAAe41AH9/DyAMftMwDH8PMgx+0zAMfw9EDH7TMAx/D1YM"
    "ftMwDH8PaAx+0zAMfw96DH7TMAx/D4wMftMwDH8Pngx+0zAMfw+wDH7TMAx/D8IMftMwDH8P1Ax+0zAMfw/mDH7TMAx/D/gMftMw"
    "DH8QCgx+0zAMfxAcDH7TMAx/EC4MftMwAAHuvQB/fxBADH7TMAx/EFIMftNkDH8QZAx+05gMfxB2DH7TzAx/EIgMftQADH8Qmgx+"
    "1DQMfxCsDH7UaAx/EL4MftScDH8Q0Ax+1NAMfxDiDH7VBAx/EPQMftU4DH8RBgx+1WwMfxEYDH7VoAx/ESoMftXUDH8RPAx+1ggM"
    "fxFODH7WPAAB70UAR38RYAx+1nAMfxFyDH7WpAx/EYQMftbYDH8Rlgx+1wwMfxGoDH7XQAx/EboMftd0DH8RzAx+16gMfxHeDH7X"
    "3Ax/EfAMftgQAAHwtQA/fxNkDH7YRAx/E3YMfthEDH8TiAx+2EQMfxOaDH7YRAx/E6wMfthEDH8Tvgx+2EQMfxPQDH7YRAx/E+IM"
    "fthEAAHw/QA/fxP0DH7YRAx/FAYMfthEDH8UGAx+2EQMfxQqDH7YRAx/FDwMfthEDH8UTgx+2EQMfxRgDH7YRAx/FHIMfthEAAHx"
    "RQA/fxNkDH7YREx/E3YMfthETH8TiAx+2ERMfxOaDH7YREx/E6wMfthETH8Tvgx+2ERMfxPQDH7YREx/E+IMfthEAAHxjQA/fxP0"
    "DH7YREx/FAYMfthETH8UGAx+2ERMfxQqDH7YREx/FDwMfthETH8UTgx+2ERMfxRgDH7YREx/FHIMfthEAAHydQB/fxWkDH7NMAx/"
    "Fa4Mfs0wDH8VuAx+zTAMfxXCDH7NMAx/FcwMfs0wDH8V1gx+zTAMfxXgDH7NMAx/FeoMfs0wDH8V9Ax+zTAMfxX+DH7NMAx/FggM"
    "fs0wDH8WEgx+zTAMfxYcDH7NMAx/FiYMfs0wDH8WMAx+zTAMfxY6DH7NMAAB9OkAf38WzAx+2FgMfxbWDH7YWAx/FuAMfthYDH8W"
    "6gx+2FgMfxb0DH7YWAx/Fv4MfthYDH8XCAx+2FgMfxcSDH7YWAx/FxwMfthYDH8XJgx+2FgMfxcwDH7YWAx/FzoMfthYDH8XRAx+"
    "2FgMfxdODH7YWAx/F1gMfthYDH8XYgx+2FgAAfVxAf9/F2wMfthYDH8Xdgx+2FgMfxeADH7YWAx/F4oMfthYDH8XlAx+2FgMfxee"
    "DH7YWAx/F6gMfthYDH8Xsgx+2FgMfxe8DH7YWAx/F8YMfthYDH8X0Ax+2FgMfxfaDH7YWAx/F+QMfthYDH8X7gx+2FgMfxf4DH7Y"
    "WAx/GAIMfthYDH8YDAx+2FgMfxgWDH7YWAx/GCAMfthYDH8YKgx+2FgMfxg0DH7YWAx/GD4MfthYDH8YSAx+2FgMfxhSDH7YWAx/"
    "GFwMfthYDH8YZgx+2FgMfxhwDH7YWAx/GHoMfthYDH8YhAx+2FgMfxiODH7YWAx/GJgMfthYDH8Yogx+2FgMfxisDH7YWEx/GKIM"
    "fthYTH8YmAx+2FhMfxiODH7YWEx/GIQMfthYTH8Yegx+2FhMfxhwDH7YWEx/GGYMfthYTH8YXAx+2FhMfxhSDH7YWEx/GEgMfthY"
    "TH8YPgx+2FhMfxg0DH7YWEx/GCoMfthYTH8YIAx+2FhMfxgWDH7YWEx/GAwMfthYTH8YAgx+2FhMfxf4DH7YWEx/F+4MfthYTH8X"
    "5Ax+2FhMfxfaDH7YWEx/F9AMfthYTH8Xxgx+2FhMfxe8DH7YWEx/F7IMfthYTH8XqAx+2FhMfxeeDH7YWEx/F5QMfthYTH8Xigx+"
    "2FhMfxeADH7YWEx/F3YMfthYAAH3yQA/fxtIDH7NMAx/G1IMfs0wDH8bXAx+zTAMfxtmDH7NMAx/G3AMfs0wDH8begx+zTAMfxuE"
    "DH7NMAx/G44Mfs0wAAH7cQB/fxvgDH7YbAx/G/IMfthsDH8cBAx+2GwMfxwWDH7YbAx/HCgMfthsDH8cOgx+2GwMfxxMDH7YbAx/"
    "HF4MfthsDH8ccAx+2GwMfxyCDH7YbAx/HJQMfthsDH8cpgx+2GwMfxy4DH7YbAx/HMoMfthsDH8c3Ax+2GwMfxzuDH7YbAAB+/kA"
    "f38dAAx+2GwMfx0SDH7YbAx/HSQMfthsDH8dNgx+2GwMfx1IDH7YbAx/HVoMfthsDH8dbAx+2GwMfx1+DH7YbAx/HZAMfthsDH8d"
    "ogx+2GwMfx20DH7YbAx/HcYMfthsDH8d2Ax+2GwMfx3qDH7YbAx/HfwMfthsDH8eDgx+2GwAAfyBAH9/HiAMfthsDH8eMgx+2GwM"
    "fx5EDH7YbAx/HlYMfthsDH8eaAx+2GwMfx56DH7YbAx/HowMfthsDH8engx+2GwMfx6wDH7YbAx/HsIMfthsDH8e1Ax+2GwMfx7m"
    "DH7YbAx/HvgMfthsDH8fCgx+2GwMfx8cDH7YbAx/Hy4MfthsAAH9mQA/fyDYDH7YgAx/IOoMftiADH8g/Ax+2IAMfyEODH7YgAx/"
    "ISAMftiADH8hMgx+2IAMfyFEDH7YgAx/IVYMftiAAAH+gQB/fyGwDH7NMAx/IboMfs0wDH8hxAx+zTAMfyHODH7NMAx/IdgMfs0w"
    "DH8h4gx+zTAMfyHsDH7NMAx/IfYMfs0wDH8iAAx+zTAMfyIKDH7NMAx/IhQMfs0wDH8iHgx+zTAMfyIoDH7NMAx/IjIMfs0wDH8i"
    "PAx+zTAMfyJGDH7NMAACAzAAcIx+fnCMfn6AjH5/QIx+f9CMfoEgjH6CgIx+g5CMfoPQjH6EEIx+hECMfoRwjH82JIx+g/CMfoSw"
    "jH55oIx/NiSMfoVwjH6GMIx+hvCMfoMwjH6DYIx+gbCMfn7AjH6AYIx+gPCMfn8AjH5/gIx+gsAAAgnQACCMfooADH7eLAx+zyCM"
    "fqTQjH6WkIx+lLCMfpSwDH7PGAACElEDRwvgAAAL4AGQCmFDAQcIGtAEOAyQBQEHCRrQAwALOQwAzADIDH1wAAxLfJxgkigCYYNx"
    "RGKTckRgISEB0Q8xrJAaApxjECEgMjiQFgOMMywINNEL0gvjAmASIgJQFxIGUBgSB5AGMQyQBUMQj/QyDAALAAkCTAK4AKgAsAx+"
    "CQAMUQsoDH8wkFCAGQBQghkDUIMZBFCIGQdQhxkIUIsZC1CMGQxQjRkNUI4ZDlCPGQ9QihkJYYNxQGKTckBgEiIChRJyBCIBkBIB"
    "jHHWYR5BEYkB0QphEJALCRSQCgGNkAkJFZAIAYyQBwkUAAsACQDEAMAAmgCSALAAqAAJDFFcGAALAAnRFKABAAnRFC+GL5Yvpk8i"
    "akMvFr92AAm/hgAJv+4ACdALQAsACWH2QQtko5AMAYzSBjKsIhC/pQAJsFEACU8mavZp9gALaPYAsAAJDH4JAAx+ChiMfqTQjH6W"
    "kNABQCsACQAJjH6KAC+GL5Yvpi+2TyLQE0AL5FUgCIkZ0RTgLCEB0RRgEdEUIQHQEEALAAm/tAAJ0BFACwAJIAiJCLAfAAnRCOAA"
    "IQLRByECoAHgAeAATyZr9mr2afYAC2j2AAkMBsBADFEJDIx/OWiMfooADH8t4AxIUZYMfy3SjH6UsC+GL5Yvpi+2TyLRHGoSKqiJ"
    "JeAAIQLbGmSyvwNksuBVGQJQghkDUIMZBNAWQAtkstAVQAtkspAaAY2QFgkWkBcBjZATCRaQE5ETCRWQEgGM0glgsgIUvyV7BEoQ"
    "i9xPJmv2avZp9gALaPYAgACEAJAAkgEAALAACQx+CQCMfzlsjH85cAwILAAMCC1ATyIvRr+2AAlk8tATQAsACWT2IAiJGdER0hFj"
    "FiIxcgLWDGBicAEmAkAIMGwgMpAPAwcDGtALMwzlM+AAIwJFEI/8cwREEIvo4AFPJgALAAkAzAAJjH85bAwIIWAMTCTsDH8wMgx9"
    "cACQEAQHARrQCDEMUhJCCEIIUBQyDHFEhSchAVAhEQFQIgALEQIAzAAJDH1wAOBONACLCtEOYBIgCIsT4AEhAk8isINk4k8m5E7R"
    "B2AUIAiJCDQAjQJgFK/4AAlkA9A2QCsACQALAAkACYx/OjSMfzloAAIWYAGqDAiMwC5MTnEtS0w8LEpJQQAAL4Yvlk8ive4ACeAM"
    "LwbQCC8G4HQvBlWLVoznANAEQAvkAH8MTyZp9gALaPYACQwNv6AMEC8g0xqgFwAJ0xqgFAAJL4Yvli9GTyLQBkALAAlU8b3IAAng"
    "ACgCKQJPJmT2afYAC2j2DAhU4NAIMFzRCDAWiQrRCGESYGMwGNEHMBzRBzAWiQFDKwAJAAvgAP+AAAAAwAAADFPt4P/4AAAA4AAA"
    "DA0qQAwNK0BPIi+GL5Yvpi+20CjUKUALAAnRKeABIQLQKEAL5C4gCIk90CdAC+QEIAiJONsl2SbqBGS24XgEFwga0CY4DGCWKALg"
    "LhgBYJYYAmCWGAPQIkALAAnQG2ACYYNxZCECYJYYCxgNYJYYDBgOYJYYD2GDcUDgByEAcQgYGeAAIQIRAeB/cRAhAHEGYJYhAUoQ"
    "i9DRB+ABIQDQDdQNQAsACWv2avZp9mj2TyYAC+ABDAhv0AxRXDhAAAAADFEJDAwGwiAMCA4wDEwk7Ix/O8gMfgoAAAA9uAxStkgM"
    "CAwwwAAAAAAAAAEAAAABAPAAAACgAAIYEwAJQMAAAAAAAAABAAIYKgAO//8AAAAAwAAAAAAAAAMAAhhEAAkCBwAAAAAAAMAAAhho"
    "AehPIi+GL5YvpmpD4XgEFwga0Fw4DFCCiAGLUlCDiAGLT9ASQAsACVCNGAvRV2ASQClAGEAYUY4wHBgMYYNxdGAQYoNySIgAiROI"
    "AYkfiAKJGIgDiR5gInDwIgISASAIiybRASEAoCkACQxRXDgMfgoEYCJwECICEgGTgDAwiRSgFgAJhBHIAYkPoBEACeMBoAEACeMC"
    "hBNwAYATiB6LB+AAgBOEESA7gBFgEHABIQBq9mn2aPZPJgALAAngAK/3KALQMkALZKNAEYv34XgAFwka0Cw5DFCbGAtQnBgMYYNx"
    "SGKTckhgIiECUCERAXEsci1jg3M+UIIgCIk2iAGLG2AQIAiLCGAgyAGJ0ZA4Y4NzPCMBr8kACWAwYAzlEDBWiwRw8CMAgDGvwgAJ"
    "YCDl/iBZIgCvwgAJYBAgCIsEYCDIAokQr7EACYgBiwxgMHAQIwBgDJUVMFKLBWAg5f0gWSIAr6IACa+jAAlQg3AD4Q8gGRgD0AdA"
    "C2Sjr5kACQEAAgQAwAAJDFK2SAxT7eAMCA1QDAgM4AAAAAAGgAaBBoIGgwaEBoUGhgaHBogGiQaKBosGjAaNBo4GjwaQBpEGkgaT"
    "DoAOgQ6CDoMOhA6FDoYOhw6IDokOig6LDowOjQ6ODo8OkA6RDpIOkwACGmAABAx/PoAAAhpwAAMMfz8AAhqQAAQMfz8QAAIasACY"
    "DH8/GAx+zTAMfz8qDH7NMAx/PzwMfs0wDH8/Tgx+zTAMfz9gDH7NMAx/P3IMfs0wDH8/hAx+zTAMfz+WDH7NMAx/P6gMfs0wDH8/"
    "ugx+zTAMfz/MDH7NMAx/P94Mfs0wDH8/8Ax+zTAMf0ACDH7NMAx/QBQMfs0wDH9AJgx+zTAMf0A4DH7NMAx/QEIMfs0wDH9ATAx+"
    "zTAAAhxpAAEEAAIccwABBAACHH0AAQMAAhyIAAwGYAZhBmIGlAarByMAAh2EAASMfhnQAAIevQAXfXAADH8FwAQAAAAMfnAMAAgA"
    "AAwGk3AAAh+dAAd9cAAMBpNwAAIjVQADHDMoAAIjhQADfvfoAAIjvQADfvfoAAIkYQAXHDMoQcZObQx/BcAEAAAADH1wAAx+cEQA"
    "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"
    "Al8xAB99cACMfhpgjH4bsAx+g7iMfxAwjH4ugIx+FAAMfwXAAAJhAQATfXAAjH4hwAAwAACMfhowjH4aAAACYRwAB4x+IGCMfiEA"
    "AmKYABSMfiHADH1wAAAwAACMfhowjH4aAAACYrQADIx+IJAAIAAAjH4t4AACYtEAAw0qQAACZCAACIx+ISAMfXAAAAJlTAAQjH4h"
    "IAx9cACMfhowjH4aAAACZWQABIx+INAAAmb4ACeMfi3gDH1wAAx+g/YMfoP0jH4aMIx+GgAABAAADApTgIx+LkCMfiEAAmjUABCM"
    "fiEgDH1wAIx+GjCMfhoAAAJo7AADjH4hAAJqbAAIjH4hIAx9cAAAAmp8ABCMfi6ADH6EPIx+IJCMfw5cAAJsHAAIjH4hIAx9cAAA"
    "AmwsAAiMfi6ADH6EPAACbJkAA31wAAACbikAP31wAAx+hFyMfiCQjH4t4Ix+GmCMfhuwjH4ugAAEAACMfxAkAAUAAAx+/2YMfwCI"
    "jH8QhAADAACMfxEEDH5xCAACb30AH31wAIx+ISCMfi3gjH4aYIx+G7AAAwAADH5yjox/EKIAAnDEACSMfi3gjH4aYIx+G7AMfXAA"
    "AAQAAIx/ECqMfi6ADH6EMIx/DlwAAnIYAAyMfiEgDH1wAIx+LoAAAnPYAByMfiEgDH1wAIx+GyCMfhQwjH4g0Ix+LeAMDWCAAAJ1"
    "fQAffXAAjH4gYIx+LeAAFAAAjH8QGIx+GjAABAAAjH4aAAACdwwAGIx+IJAMfXAAjH4ugIx+ISCMfiBgDH1wPgACd1wABIx+brAA"
    "An0RAH9+1VAMfnOYDH7VWgx+c5gMftVkDH5zmAx+1W4MfnOYDH7VeAx+c5gMftWCDH5zmAx+1YwMfnOYDH7Vlgx+c5hMftWWDH5z"
    "mEx+1YwMfnOYTH7Vggx+c5hMftV4DH5zmEx+1W4MfnOYTH7VZAx+c5hMftVaDH5zmEx+1VAMfnOYAAKCuQADfoSgAAKCyQADfoVQ"
    "AAKC2QADfob4AAKC6QADfoncAAKC+QADfogsAAKDCQADfo5sAAKDGQADfpbcAAKDKQADfp1wAAKDOQADfrPAAAKDSQADfrfIAAKD"
    "WQADfrvQAAKDaQADfr/YAAKDeQADfsdAAAKDiQADfsjIAAKDmQADfspkAAKDqQADfsp0AAKDuQADfsqEAAKDyQADfsqUAAKD2QAD"
    "fpBAAAKD6QADfoq0AAKD+QADfoucAAKECQADfozEAAKEGQADfsq4AAKEKQADfsrIAAKEOQADfsrYAAKESQADfsroAAKEWQADfs1k"
    "AAKEaQADfs2UAAKEeQADfs3EAAKEiQADfs7kAAKEmQADftAEAAKEqQADfs4kAAKEuQADfs9EAAKEyQADftBMAAKE2QADfs6EAAKE"
    "6QADfs+kAAKE+QADftCUAAKFCQADftc4AAKFGQADfteAAAKFKQADftWgAAKFOQADftfIAAKFSQADftYoAAKFWQADftnQAAKFaQAD"
    "ftawAAKFeQADfnOwAAKFiQADftwgAAKFmQADftyoAAKOAQAHfoSMDH5zPAACjrEAf36EsAx+cEAMfoS6DH5wQAx+hMQMfnBADH6E"
    "zgx+cEAMfoTYDH5wQAx+hOIMfnBADH6E7Ax+cEAMfoT2DH5wQAx+hQAMfnBADH6FCgx+cEAMfoUUDH5wQAx+hR4MfnBADH6FKAx+"
    "cEAMfoUyDH5wQAx+hTwMfnBADH6FRgx+cEAAApBZAH9+hdgMfnNgDH6F6gx+c2AMfoX8DH5zYAx+hg4MfnNgDH6GIAx+c2AMfoYy"
    "DH5zYAx+hkQMfnNgDH6GVgx+c2AMfoZoDH5zYAx+hnoMfnNgDH6GjAx+c2AMfoaeDH5zYAx+hrAMfnNgDH6Gwgx+c2AMfobUDH5z"
    "YAx+huYMfnNgAAKRjQEHfoeADH5zhAx+h4oMfnOEDH6HlAx+c4QMfoeeDH5zhAx+h6gMfnOEDH6Hsgx+c4QMfoe8DH5zhAx+h8YM"
    "fnOEDH6H0Ax+c4QMfofaDH5zhAx+h+QMfnOEDH6H7gx+c4QMfof4DH5zhAx+iAIMfnOEDH6IDAx+c4QMfogWDH5zhAx+iCAMfnOE"
    "TH6IFgx+c4RMfogMDH5zhEx+iAIMfnOETH6H+Ax+c4RMfofuDH5zhEx+h+QMfnOETH6H2gx+c4RMfofQDH5zhEx+h8YMfnOETH6H"
    "vAx+c4RMfoeyDH5zhEx+h6gMfnOETH6Hngx+c4RMfoeUDH5zhEx+h4oMfnOETH6HgAx+c4QAApM9AH9+iTwMfnBADH6JRgx+cEAM"
    "folQDH5wQAx+iVoMfnBADH6JZAx+cEAMfoluDH5wQAx+iXgMfnBADH6Jggx+cEAMfomMDH5wQAx+iZYMfnBADH6JoAx+cEAMfomq"
    "DH5wQAx+ibQMfnBADH6Jvgx+cEAMfonIDH5wQAx+idIMfnBAAAKUFQA/fopkDH5wQAx+im4MfnBADH6KeAx+cEAMfoqCDH5wQAx+"
    "iowMfnBADH6Klgx+cEAMfoqgDH5wQAx+iqoMfnBAAAKU/QB/for8DH5wQAx+iwYMfnBADH6LEAx+cEAMfosaDH5wQAx+iyQMfnBA"
    "DH6LLgx+cEAMfos4DH5wQAx+i0IMfnBADH6LTAx+cEAMfotWDH5wQAx+i2AMfnBADH6Lagx+cEAMfot0DH5wQAx+i34MfnBADH6L"
    "iAx+cEAMfouSDH5wQAACliUAf36MJAx+cEAMfowuDH5wQAx+jDgMfnBADH6MQgx+cEAMfoxMDH5wQAx+jFYMfnBADH6MYAx+cEAM"
    "foxqDH5wQAx+jHQMfnBADH6Mfgx+cEAMfoyIDH5wQAx+jJIMfnBADH6MnAx+cEAMfoymDH5wQAx+jLAMfnBADH6Mugx+cEAAApfN"
    "AH9+jUwMfnBADH6NXgx+cEAMfo1wDH5wQAx+jYIMfnBADH6NlAx+cEAMfo2mDH5wQAx+jbgMfnBADH6Nygx+cEAMfo3cDH5wQAx+"
    "je4MfnBADH6OAAx+cEAMfo4SDH5wQAx+jiQMfnBADH6ONgx+cEAMfo5IDH5wQAx+jloMfnBAAAKZoQH/fo70DH7veAx+jv4Mfu+c"
    "DH6PCAx+78AMfo8SDH7v5Ax+jxwMfvAIDH6PJgx+8CwMfo8wDH7wUAx+jzoMfvB0DH6PRAx+8JgMfo9ODH7wvAx+j1gMfvDgDH6P"
    "Ygx+8QQMfo9sDH7xKAx+j3YMfvFMDH6PgAx+8XAMfo+KDH7xlAx+j5QMfvG4DH6Pngx+8dwMfo+oDH7yAAx+j7IMfvIkDH6PvAx+"
    "8kgMfo/GDH7ybAx+j9AMfvKQDH6P2gx+8rQMfo/kDH7y2Ax+j+4MfvL8DH6P+Ax+8yAMfpACDH7zRAx+kAwMfvNoDH6QFgx+84wM"
    "fpAgDH7zsAx+kCoMfvPUDH6QNAx+8/hMfpAqDH7z1Ex+kCAMfvOwTH6QFgx+84xMfpAMDH7zaEx+kAIMfvNETH6P+Ax+8yBMfo/u"
    "DH7y/Ex+j+QMfvLYTH6P2gx+8rRMfo/QDH7ykEx+j8YMfvJsTH6PvAx+8khMfo+yDH7yJEx+j6gMfvIATH6Pngx+8dxMfo+UDH7x"
    "uEx+j4oMfvGUTH6PgAx+8XBMfo92DH7xTEx+j2wMfvEoTH6PYgx+8QRMfo9YDH7w4Ex+j04MfvC8TH6PRAx+8JhMfo86DH7wdEx+"
    "jzAMfvBQTH6PJgx+8CxMfo8cDH7wCEx+jxIMfu/kTH6PCAx+78BMfo7+DH7vnAACoD0D/36SSAx+cEAMfpJaDH5wQAx+kmwMfnBA"
    "DH6Sfgx+cEAMfpKQDH5wQAx+kqIMfnBADH6StAx+cEAMfpLGDH5wQAx+ktgMfnBADH6S6gx+cEAMfpL8DH5wQAx+kw4MfnBADH6T"
    "IAx+cEAMfpMyDH5wQAx+k0QMfnBADH6TVgx+cEAMfpNoDH5wQAx+k3oMfnBADH6TjAx+cEAMfpOeDH5wQAx+k7AMfnBADH6Twgx+"
    "cEAMfpPUDH5wQAx+k+YMfnBADH6T+Ax+cEAMfpQKDH5wQAx+lBwMfnBADH6ULgx+cEAMfpRADH5wQAx+lFIMfnBADH6UZAx+cEAM"
    "fpR2DH5wQAx+lIgMfnBADH6Umgx+cEAMfpSsDH5wQAx+lL4MfnBADH6U0Ax+cEAMfpTiDH5wQAx+lPQMfnBADH6VBgx+cEAMfpUY"
    "DH5wQAx+lSoMfnBADH6VPAx+cEAMfpVODH5wQAx+lWAMfnBADH6Vcgx+cEAMfpWEDH5wQAx+lZYMfnBADH6VqAx+cEAMfpW6DH5w"
    "QAx+lcwMfnBADH6V3gx+cEAMfpXwDH5wQAx+lgIMfnBADH6WFAx+cEAMfpYmDH5wQAx+ljgMfnBADH6WSgx+cEAMfpZcDH5wQAx+"
    "lm4MfnBADH6WgAx+cEAMfpaSDH5wQAx+lqQMfnBADH6Wtgx+cEAMfpbIDH5wQEx+lrYMfnBATH6WpAx+cEBMfpaSDH5wQEx+loAM"
    "fnBATH6Wbgx+cEBMfpZcDH5wQEx+lkoMfnBATH6WOAx+cEBMfpYmDH5wQEx+lhQMfnBATH6WAgx+cEBMfpXwDH5wQEx+ld4MfnBA"
    "TH6VzAx+cEBMfpW6DH5wQEx+lagMfnBATH6Vlgx+cEBMfpWEDH5wQEx+lXIMfnBATH6VYAx+cEBMfpVODH5wQEx+lTwMfnBATH6V"
    "Kgx+cEBMfpUYDH5wQEx+lQYMfnBATH6U9Ax+cEBMfpTiDH5wQEx+lNAMfnBATH6Uvgx+cEBMfpSsDH5wQEx+lJoMfnBATH6UiAx+"
    "cEBMfpR2DH5wQEx+lGQMfnBATH6UUgx+cEBMfpRADH5wQEx+lC4MfnBATH6UHAx+cEBMfpQKDH5wQEx+k/gMfnBATH6T5gx+cEBM"
    "fpPUDH5wQEx+k8IMfnBATH6TsAx+cEBMfpOeDH5wQEx+k4wMfnBATH6Tegx+cEBMfpNoDH5wQEx+k1YMfnBATH6TRAx+cEBMfpMy"
    "DH5wQEx+kyAMfnBATH6TDgx+cEBMfpL8DH5wQEx+kuoMfnBATH6S2Ax+cEBMfpLGDH5wQEx+krQMfnBATH6Sogx+cEBMfpKQDH5w"
    "QEx+kn4MfnBATH6SbAx+cEBMfpJaDH5wQAACptED/36a5Ax+3TAMfpruDH7dVAx+mvgMft14DH6bAgx+3ZwMfpsMDH7dwAx+mxYM"
    "ft3kDH6bIAx+3ggMfpsqDH7eLAx+mzQMft5QDH6bPgx+3nQMfptIDH7emAx+m1IMft68DH6bXAx+3uAMfptmDH7fBAx+m3AMft8o"
    "DH6begx+30wMfpuEDH7fcAx+m44Mft+UDH6bmAx+37gMfpuiDH7f3Ax+m6wMfuAADH6btgx+4CQMfpvADH7gSAx+m8oMfuBsDH6b"
    "1Ax+4JAMfpveDH7gtAx+m+gMfuDYDH6b8gx+4PwMfpv8DH7hIAx+nAYMfuFEDH6cEAx+4WgMfpwaDH7hjAx+nCQMfuGwDH6cLgx+"
    "4dQMfpw4DH7h+Ax+nEIMfuIcDH6cTAx+4kAMfpxWDH7iZAx+nGAMfuKIDH6cagx+4qwMfpx0DH7i0Ax+nH4MfuL0DH6ciAx+4xgM"
    "fpySDH7jPAx+nJwMfuNgDH6cpgx+44QMfpywDH7jqAx+nLoMfuPMDH6cxAx+4/AMfpzODH7kFAx+nNgMfuQ4DH6c4gx+5FwMfpzs"
    "DH7kgAx+nPYMfuSkDH6dAAx+5MgMfp0KDH7k7Ax+nRQMfuUQDH6dHgx+5TQMfp0oDH7lWAx+nTIMfuV8DH6dPAx+5aAMfp1GDH7l"
    "xAx+nVAMfuXoDH6dWgx+5gwMfp1kDH7mMEx+nVoMfuYMTH6dUAx+5ehMfp1GDH7lxEx+nTwMfuWgTH6dMgx+5XxMfp0oDH7lWEx+"
    "nR4MfuU0TH6dFAx+5RBMfp0KDH7k7Ex+nQAMfuTITH6c9gx+5KRMfpzsDH7kgEx+nOIMfuRcTH6c2Ax+5DhMfpzODH7kFEx+nMQM"
    "fuPwTH6cugx+48xMfpywDH7jqEx+nKYMfuOETH6cnAx+42BMfpySDH7jPEx+nIgMfuMYTH6cfgx+4vRMfpx0DH7i0Ex+nGoMfuKs"
    "TH6cYAx+4ohMfpxWDH7iZEx+nEwMfuJATH6cQgx+4hxMfpw4DH7h+Ex+nC4MfuHUTH6cJAx+4bBMfpwaDH7hjEx+nBAMfuFoTH6c"
    "Bgx+4URMfpv8DH7hIEx+m/IMfuD8TH6b6Ax+4NhMfpveDH7gtEx+m9QMfuCQTH6bygx+4GxMfpvADH7gSEx+m7YMfuAkTH6brAx+"
    "4ABMfpuiDH7f3Ex+m5gMft+4TH6bjgx+35RMfpuEDH7fcEx+m3oMft9MTH6bcAx+3yhMfptmDH7fBEx+m1wMft7gTH6bUgx+3rxM"
    "fptIDH7emEx+mz4Mft50TH6bNAx+3lBMfpsqDH7eLEx+myAMft4ITH6bFgx+3eRMfpsMDH7dwEx+mwIMft2cTH6a+Ax+3XhMfpru"
    "DH7dVAACvSED/36heAx+5lQMfqGKDH7meAx+oZwMfuacDH6hrgx+5sAMfqHADH7m5Ax+odIMfucIDH6h5Ax+5ywMfqH2DH7nUAx+"
    "oggMfud0DH6iGgx+55gMfqIsDH7nvAx+oj4MfufgDH6iUAx+6AQMfqJiDH7oKAx+onQMfuhMDH6ihgx+6HAMfqKYDH7olAx+oqoM"
    "fui4DH6ivAx+6NwMfqLODH7pAAx+ouAMfukkDH6i8gx+6UgMfqMEDH7pbAx+oxYMfumQDH6jKAx+6bQMfqM6DH7p2Ax+o0wMfun8"
    "DH6jXgx+6iAMfqNwDH7qRAx+o4IMfupoDH6jlAx+6owMfqOmDH7qsAx+o7gMfurUDH6jygx+6vgMfqPcDH7rHAx+o+4MfutADH6k"
    "AAx+62QMfqQSDH7riAx+pCQMfuusDH6kNgx+69AMfqRIDH7r9Ax+pFoMfuwYDH6kbAx+7DwMfqR+DH7sYAx+pJAMfuyEDH6kogx+"
    "7KgMfqS0DH7szAx+pMYMfuzwDH6k2Ax+7RQMfqTqDH7tOAx+pPwMfu1cDH6lDgx+7YAMfqUgDH7tpAx+pTIMfu3IDH6lRAx+7ewM"
    "fqVWDH7uEAx+pWgMfu40DH6legx+7lgMfqWMDH7ufAx+pZ4Mfu6gDH6lsAx+7sQMfqXCDH7u6Ax+pdQMfu8MDH6l5gx+7zAMfqX4"
    "DH7vVEx+peYMfu8wTH6l1Ax+7wxMfqXCDH7u6Ex+pbAMfu7ETH6lngx+7qBMfqWMDH7ufEx+pXoMfu5YTH6laAx+7jRMfqVWDH7u"
    "EEx+pUQMfu3sTH6lMgx+7chMfqUgDH7tpEx+pQ4Mfu2ATH6k/Ax+7VxMfqTqDH7tOEx+pNgMfu0UTH6kxgx+7PBMfqS0DH7szEx+"
    "pKIMfuyoTH6kkAx+7IRMfqR+DH7sYEx+pGwMfuw8TH6kWgx+7BhMfqRIDH7r9Ex+pDYMfuvQTH6kJAx+66xMfqQSDH7riEx+pAAM"
    "futkTH6j7gx+60BMfqPcDH7rHEx+o8oMfur4TH6juAx+6tRMfqOmDH7qsEx+o5QMfuqMTH6jggx+6mhMfqNwDH7qREx+o14Mfuog"
    "TH6jTAx+6fxMfqM6DH7p2Ex+oygMfum0TH6jFgx+6ZBMfqMEDH7pbEx+ovIMfulITH6i4Ax+6SRMfqLODH7pAEx+orwMfujcTH6i"
    "qgx+6LhMfqKYDH7olEx+ooYMfuhwTH6idAx+6ExMfqJiDH7oKEx+olAMfugETH6iPgx+5+BMfqIsDH7nvEx+ohoMfueYTH6iCAx+"
    "53RMfqH2DH7nUEx+oeQMfucsTH6h0gx+5whMfqHADH7m5Ex+oa4MfubATH6hnAx+5pxMfqGKDH7meAACwSkD/36mCgx+5lQMfqYc"
    "DH7meAx+pi4MfuacDH6mQAx+5sAMfqZSDH7m5Ax+pmQMfucIDH6mdgx+5ywMfqaIDH7nUAx+ppoMfud0DH6mrAx+55gMfqa+DH7n"
    "vAx+ptAMfufgDH6m4gx+6AQMfqb0DH7oKAx+pwYMfuhMDH6nGAx+6HAMfqcqDH7olAx+pzwMfui4DH6nTgx+6NwMfqdgDH7pAAx+"
    "p3IMfukkDH6nhAx+6UgMfqeWDH7pbAx+p6gMfumQDH6nugx+6bQMfqfMDH7p2Ax+p94Mfun8DH6n8Ax+6iAMfqgCDH7qRAx+qBQM"
    "fupoDH6oJgx+6owMfqg4DH7qsAx+qEoMfurUDH6oXAx+6vgMfqhuDH7rHAx+qIAMfutADH6okgx+62QMfqikDH7riAx+qLYMfuus"
    "DH6oyAx+69AMfqjaDH7r9Ax+qOwMfuwYDH6o/gx+7DwMfqkQDH7sYAx+qSIMfuyEDH6pNAx+7KgMfqlGDH7szAx+qVgMfuzwDH6p"
    "agx+7RQMfql8DH7tOAx+qY4Mfu1cDH6poAx+7YAMfqmyDH7tpAx+qcQMfu3IDH6p1gx+7ewMfqnoDH7uEAx+qfoMfu40DH6qDAx+"
    "7lgMfqoeDH7ufAx+qjAMfu6gDH6qQgx+7sQMfqpUDH7u6Ax+qmYMfu8MDH6qeAx+7zAMfqqKDH7vVEx+qngMfu8wTH6qZgx+7wxM"
    "fqpUDH7u6Ex+qkIMfu7ETH6qMAx+7qBMfqoeDH7ufEx+qgwMfu5YTH6p+gx+7jRMfqnoDH7uEEx+qdYMfu3sTH6pxAx+7chMfqmy"
    "DH7tpEx+qaAMfu2ATH6pjgx+7VxMfql8DH7tOEx+qWoMfu0UTH6pWAx+7PBMfqlGDH7szEx+qTQMfuyoTH6pIgx+7IRMfqkQDH7s"
    "YEx+qP4Mfuw8TH6o7Ax+7BhMfqjaDH7r9Ex+qMgMfuvQTH6otgx+66xMfqikDH7riEx+qJIMfutkTH6ogAx+60BMfqhuDH7rHEx+"
    "qFwMfur4TH6oSgx+6tRMfqg4DH7qsEx+qCYMfuqMTH6oFAx+6mhMfqgCDH7qREx+p/AMfuogTH6n3gx+6fxMfqfMDH7p2Ex+p7oM"
    "fum0TH6nqAx+6ZBMfqeWDH7pbEx+p4QMfulITH6ncgx+6SRMfqdgDH7pAEx+p04MfujcTH6nPAx+6LhMfqcqDH7olEx+pxgMfuhw"
    "TH6nBgx+6ExMfqb0DH7oKEx+puIMfugETH6m0Ax+5+BMfqa+DH7nvEx+pqwMfueYTH6mmgx+53RMfqaIDH7nUEx+pnYMfucsTH6m"
    "ZAx+5whMfqZSDH7m5Ex+pkAMfubATH6mLgx+5pxMfqYcDH7meAACxTED/36qnAx+5lQMfqquDH7meAx+qsAMfuacDH6q0gx+5sAM"
    "fqrkDH7m5Ax+qvYMfucIDH6rCAx+5ywMfqsaDH7nUAx+qywMfud0DH6rPgx+55gMfqtQDH7nvAx+q2IMfufgDH6rdAx+6AQMfquG"
    "DH7oKAx+q5gMfuhMDH6rqgx+6HAMfqu8DH7olAx+q84Mfui4DH6r4Ax+6NwMfqvyDH7pAAx+rAQMfukkDH6sFgx+6UgMfqwoDH7p"
    "bAx+rDoMfumQDH6sTAx+6bQMfqxeDH7p2Ax+rHAMfun8DH6sggx+6iAMfqyUDH7qRAx+rKYMfupoDH6suAx+6owMfqzKDH7qsAx+"
    "rNwMfurUDH6s7gx+6vgMfq0ADH7rHAx+rRIMfutADH6tJAx+62QMfq02DH7riAx+rUgMfuusDH6tWgx+69AMfq1sDH7r9Ax+rX4M"
    "fuwYDH6tkAx+7DwMfq2iDH7sYAx+rbQMfuyEDH6txgx+7KgMfq3YDH7szAx+reoMfuzwDH6t/Ax+7RQMfq4ODH7tOAx+riAMfu1c"
    "DH6uMgx+7YAMfq5EDH7tpAx+rlYMfu3IDH6uaAx+7ewMfq56DH7uEAx+rowMfu40DH6ungx+7lgMfq6wDH7ufAx+rsIMfu6gDH6u"
    "1Ax+7sQMfq7mDH7u6Ax+rvgMfu8MDH6vCgx+7zAMfq8cDH7vVEx+rwoMfu8wTH6u+Ax+7wxMfq7mDH7u6Ex+rtQMfu7ETH6uwgx+"
    "7qBMfq6wDH7ufEx+rp4Mfu5YTH6ujAx+7jRMfq56DH7uEEx+rmgMfu3sTH6uVgx+7chMfq5EDH7tpEx+rjIMfu2ATH6uIAx+7VxM"
    "fq4ODH7tOEx+rfwMfu0UTH6t6gx+7PBMfq3YDH7szEx+rcYMfuyoTH6ttAx+7IRMfq2iDH7sYEx+rZAMfuw8TH6tfgx+7BhMfq1s"
    "DH7r9Ex+rVoMfuvQTH6tSAx+66xMfq02DH7riEx+rSQMfutkTH6tEgx+60BMfq0ADH7rHEx+rO4Mfur4TH6s3Ax+6tRMfqzKDH7q"
    "sEx+rLgMfuqMTH6spgx+6mhMfqyUDH7qREx+rIIMfuogTH6scAx+6fxMfqxeDH7p2Ex+rEwMfum0TH6sOgx+6ZBMfqwoDH7pbEx+"
    "rBYMfulITH6sBAx+6SRMfqvyDH7pAEx+q+AMfujcTH6rzgx+6LhMfqu8DH7olEx+q6oMfuhwTH6rmAx+6ExMfquGDH7oKEx+q3QM"
    "fugETH6rYgx+5+BMfqtQDH7nvEx+qz4MfueYTH6rLAx+53RMfqsaDH7nUEx+qwgMfucsTH6q9gx+5whMfqrkDH7m5Ex+qtIMfubA"
    "TH6qwAx+5pxMfqquDH7meAACyTkD/36vLgx+5lQMfq9ADH7meAx+r1IMfuacDH6vZAx+5sAMfq92DH7m5Ax+r4gMfucIDH6vmgx+"
    "5ywMfq+sDH7nUAx+r74Mfud0DH6v0Ax+55gMfq/iDH7nvAx+r/QMfufgDH6wBgx+6AQMfrAYDH7oKAx+sCoMfuhMDH6wPAx+6HAM"
    "frBODH7olAx+sGAMfui4DH6wcgx+6NwMfrCEDH7pAAx+sJYMfukkDH6wqAx+6UgMfrC6DH7pbAx+sMwMfumQDH6w3gx+6bQMfrDw"
    "DH7p2Ax+sQIMfun8DH6xFAx+6iAMfrEmDH7qRAx+sTgMfupoDH6xSgx+6owMfrFcDH7qsAx+sW4MfurUDH6xgAx+6vgMfrGSDH7r"
    "HAx+saQMfutADH6xtgx+62QMfrHIDH7riAx+sdoMfuusDH6x7Ax+69AMfrH+DH7r9Ax+shAMfuwYDH6yIgx+7DwMfrI0DH7sYAx+"
    "skYMfuyEDH6yWAx+7KgMfrJqDH7szAx+snwMfuzwDH6yjgx+7RQMfrKgDH7tOAx+srIMfu1cDH6yxAx+7YAMfrLWDH7tpAx+sugM"
    "fu3IDH6y+gx+7ewMfrMMDH7uEAx+sx4Mfu40DH6zMAx+7lgMfrNCDH7ufAx+s1QMfu6gDH6zZgx+7sQMfrN4DH7u6Ax+s4oMfu8M"
    "DH6znAx+7zAMfrOuDH7vVEx+s5wMfu8wTH6zigx+7wxMfrN4DH7u6Ex+s2YMfu7ETH6zVAx+7qBMfrNCDH7ufEx+szAMfu5YTH6z"
    "Hgx+7jRMfrMMDH7uEEx+svoMfu3sTH6y6Ax+7chMfrLWDH7tpEx+ssQMfu2ATH6ysgx+7VxMfrKgDH7tOEx+so4Mfu0UTH6yfAx+"
    "7PBMfrJqDH7szEx+slgMfuyoTH6yRgx+7IRMfrI0DH7sYEx+siIMfuw8TH6yEAx+7BhMfrH+DH7r9Ex+sewMfuvQTH6x2gx+66xM"
    "frHIDH7riEx+sbYMfutkTH6xpAx+60BMfrGSDH7rHEx+sYAMfur4TH6xbgx+6tRMfrFcDH7qsEx+sUoMfuqMTH6xOAx+6mhMfrEm"
    "DH7qREx+sRQMfuogTH6xAgx+6fxMfrDwDH7p2Ex+sN4Mfum0TH6wzAx+6ZBMfrC6DH7pbEx+sKgMfulITH6wlgx+6SRMfrCEDH7p"
    "AEx+sHIMfujcTH6wYAx+6LhMfrBODH7olEx+sDwMfuhwTH6wKgx+6ExMfrAYDH7oKEx+sAYMfugETH6v9Ax+5+BMfq/iDH7nvEx+"
    "r9AMfueYTH6vvgx+53RMfq+sDH7nUEx+r5oMfucsTH6viAx+5whMfq92DH7m5Ex+r2QMfubATH6vUgx+5pxMfq9ADH7meAAC0KEB"
    "f37D4Ax+9BwMfsPyDH70MAx+xAQMfvREDH7EFgx+9FgMfsQoDH70bAx+xDoMfvSADH7ETAx+9JQMfsReDH70qAx+xHAMfvS8DH7E"
    "ggx+9NAMfsSUDH705Ax+xKYMfvT4DH7EuAx+9QwMfsTKDH71IAx+xNwMfvU0DH7E7gx+9UgMfsUADH71XAx+xRIMfvVwDH7FJAx+"
    "9YQMfsU2DH71mAx+xUgMfvWsDH7FWgx+9cAMfsVsDH711Ax+xX4MfvXoDH7FkAx+9fwMfsWiDH72EAx+xbQMfvYkDH7Fxgx+9jgM"
    "fsXYDH72TAx+xeoMfvZgDH7F/Ax+9nQMfsYODH72iAx+xiAMfvacDH7GMgx+9rAMfsZEDH72xAx+xlYMfvbYDH7GaAx+9uwMfsZ6"
    "DH73AAx+xowMfvcUDH7Gngx+9ygMfsawDH73PAx+xsIMfvdQDH7G1Ax+92QMfsbmDH73eAx+xvgMfveMDH7HCgx+96AMfsccDH73"
    "tAx+xy4MfvfIAALSKQF/fsPgDH70HEx+w/IMfvQwTH7EBAx+9ERMfsQWDH70WEx+xCgMfvRsTH7EOgx+9IBMfsRMDH70lEx+xF4M"
    "fvSoTH7EcAx+9LxMfsSCDH700Ex+xJQMfvTkTH7Epgx+9PhMfsS4DH71DEx+xMoMfvUgTH7E3Ax+9TRMfsTuDH71SEx+xQAMfvVc"
    "TH7FEgx+9XBMfsUkDH71hEx+xTYMfvWYTH7FSAx+9axMfsVaDH71wEx+xWwMfvXUTH7Ffgx+9ehMfsWQDH71/Ex+xaIMfvYQTH7F"
    "tAx+9iRMfsXGDH72OEx+xdgMfvZMTH7F6gx+9mBMfsX8DH72dEx+xg4MfvaITH7GIAx+9pxMfsYyDH72sEx+xkQMfvbETH7GVgx+"
    "9thMfsZoDH727Ex+xnoMfvcATH7GjAx+9xRMfsaeDH73KEx+xrAMfvc8TH7Gwgx+91BMfsbUDH73ZEx+xuYMfvd4TH7G+Ax+94xM"
    "fscKDH73oEx+xxwMfve0TH7HLgx+98gAAtPFAAd+ylAMfnBAAALT1QAHfspQDH5wQAAC0+UAB37KWgx+cEAAAtP1AAd+yloMfnBA"
    "AALUGQAHfsqkDH5wQAAC1CkAB37KpAx+cEAAAtQ5AAd+yq4MfnBAAALUSQAHfsquDH5wQAAC1sUAJ37K+Ax+c5wMfssCDH5znAx+"
    "ywwMfnOcDH7LFgx+c5wMfssgDH5znAAC1vUAJ37K+Ax+c5xMfssCDH5znEx+ywwMfnOcTH7LFgx+c5xMfssgDH5znAAC1yUAV37L"
    "Kgx+c5wMfss0DH5znAx+yz4MfnOcDH7LSAx+c5wMfstSDH5znAx+y1wMfnOcDH7LZgx+c5wMfstwDH5znAx+y3oMfnOcDH7LhAx+"
    "c5wMfsuODH5znAAC14UAV37LmAx+c5wMfsuiDH5znAx+y6wMfnOcDH7Ltgx+c5wMfsvADH5znAx+y8oMfnOcDH7L1Ax+c5wMfsve"
    "DH5znAx+y+gMfnOcDH7L8gx+c5wMfsv8DH5znAAC1+UAV37MBgx+c5wMfswQDH5znAx+zBoMfnOcDH7MJAx+c5wMfswuDH5znAx+"
    "zDgMfnOcDH7MQgx+c5wMfsxMDH5znAx+zFYMfnOcDH7MYAx+c5wMfsxqDH5znAAC2EUAV37LKgx+c5xMfss0DH5znEx+yz4MfnOc"
    "TH7LSAx+c5xMfstSDH5znEx+y1wMfnOcTH7LZgx+c5xMfstwDH5znEx+y3oMfnOcTH7LhAx+c5xMfsuODH5znAAC2KUAV37LmAx+"
    "c5xMfsuiDH5znEx+y6wMfnOcTH7Ltgx+c5xMfsvADH5znEx+y8oMfnOcTH7L1Ax+c5xMfsveDH5znEx+y+gMfnOcTH7L8gx+c5xM"
    "fsv8DH5znAAC2QUAV37MBgx+c5xMfswQDH5znEx+zBoMfnOcTH7MJAx+c5xMfswuDH5znEx+zDgMfnOcTH7MQgx+c5xMfsxMDH5z"
    "nEx+zFYMfnOcTH7MYAx+c5xMfsxqDH5znAAC2WUAP37MdAx+cEAMfsx+DH5wQAx+zIgMfnBADH7Mkgx+cEAMfsycDH5wQAx+zKYM"
    "fnBADH7MsAx+cEAMfsy6DH5wQAAC2a0AP37MxAx+cEAMfszODH5wQAx+zNgMfnBADH7M4gx+cEAMfszsDH5wQAx+zPYMfnBADH7N"
    "AAx+cEAMfs0KDH5wQAAC2fUAP37NFAx+cEAMfs0eDH5wQAx+zSgMfnBADH7NMgx+cEAMfs08DH5wQAx+zUYMfnBADH7NUAx+cEAM"
    "fs1aDH5wQAAC3wEAf37RfAx+c5gMftGGDH5zmAx+0ZAMfnOYDH7Rmgx+c5gMftGkDH5zmAx+0a4MfnOYDH7RuAx+c5gMftHCDH5z"
    "mAx+0cwMfnOYDH7R1gx+c5gMftHgDH5zmAx+0eoMfnOYDH7R9Ax+c5gMftH+DH5zmAx+0ggMfnOYDH7SEgx+c5gAAt+JAH9+02YM"
    "fnOYDH7TcAx+c5gMftN6DH5zmAx+04QMfnOYDH7Tjgx+c5gMftOYDH5zmAx+06IMfnOYDH7TrAx+c5gMftO2DH5zmAx+08AMfnOY"
    "DH7Tygx+c5gMftPUDH5zmAx+094MfnOYDH7T6Ax+c5gMftPyDH5zmAx+0/wMfnOYAALgEQB/ftSwDH5zmAx+1LoMfnOYDH7UxAx+"
    "c5gMftTODH5zmAx+1NgMfnOYDH7U4gx+c5gMftTsDH5zmAx+1PYMfnOYDH7VAAx+c5gMftUKDH5zmAx+1RQMfnOYDH7VHgx+c5gM"
    "ftUoDH5zmAx+1TIMfnOYDH7VPAx+c5gMftVGDH5zmAAC4JkAP37Q3Ax+c5gMftDmDH5zmAx+0PAMfnOYDH7Q+gx+c5gMftEEDH5z"
    "mAx+0Q4MfnOYDH7RGAx+c5gMftEiDH5zmAAC4OEAP37RLAx+c5gMftE2DH5zmAx+0UAMfnOYDH7RSgx+c5gMftFUDH5zmAx+0V4M"
    "fnOYDH7RaAx+c5gMftFyDH5zmAAC4SkB/37SHAx+c5gMftImDH5zmAx+0jAMfnOYDH7SOgx+c5gMftJEDH5zmAx+0k4MfnOYDH7S"
    "WAx+c5gMftJiDH5zmAx+0mwMfnOYDH7Sdgx+c5gMftKADH5zmAx+0ooMfnOYDH7SlAx+c5gMftKeDH5zmAx+0qgMfnOYDH7Ssgx+"
    "c5gMftK8DH5zmAx+0sYMfnOYDH7S0Ax+c5gMftLaDH5zmAx+0uQMfnOYDH7S7gx+c5gMftL4DH5zmAx+0wIMfnOYDH7TDAx+c5gM"
    "ftMWDH5zmAx+0yAMfnOYDH7TKgx+c5gMftM0DH5zmAx+0z4MfnOYDH7TSAx+c5gMftNSDH5zmAx+01wMfnOYTH7TUgx+c5hMftNI"
    "DH5zmEx+0z4MfnOYTH7TNAx+c5hMftMqDH5zmEx+0yAMfnOYTH7TFgx+c5hMftMMDH5zmEx+0wIMfnOYTH7S+Ax+c5hMftLuDH5z"
    "mEx+0uQMfnOYTH7S2gx+c5hMftLQDH5zmEx+0sYMfnOYTH7SvAx+c5hMftKyDH5zmEx+0qgMfnOYTH7Sngx+c5hMftKUDH5zmEx+"
    "0ooMfnOYTH7SgAx+c5hMftJ2DH5zmEx+0mwMfnOYTH7SYgx+c5hMftJYDH5zmEx+0k4MfnOYTH7SRAx+c5hMftI6DH5zmEx+0jAM"
    "fnOYTH7SJgx+c5gAAuMxAQd+1AYMfnOYDH7UEAx+c5gMftQaDH5zmAx+1CQMfnOYDH7ULgx+c5gMftQ4DH5zmAx+1EIMfnOYDH7U"
    "TAx+c5gMftRWDH5zmAx+1GAMfnOYDH7Uagx+c5gMftR0DH5zmAx+1H4MfnOYDH7UiAx+c5gMftSSDH5zmAx+1JwMfnOYDH7Upgx+"
    "c5hMftScDH5zmEx+1JIMfnOYTH7UiAx+c5hMftR+DH5zmEx+1HQMfnOYTH7Uagx+c5hMftRgDH5zmEx+1FYMfnOYTH7UTAx+c5hM"
    "ftRCDH5zmEx+1DgMfnOYTH7ULgx+c5hMftQkDH5zmEx+1BoMfnOYTH7UEAx+c5hMftQGDH5zmAAC5YEAf37a4Ax+cEAMftrqDH5w"
    "QAx+2vQMfnBADH7a/gx+cEAMftsIDH5wQAx+2xIMfnBADH7bHAx+cEAMftsmDH5wQAx+2zAMfnBADH7bOgx+cEAMfttEDH5wQAx+"
    "204MfnBADH7bWAx+cEAMfttiDH5wQAx+22wMfnBADH7bdgx+cEAAAuYJAH9+24AMfnBADH7bigx+cEAMftuUDH5wQAx+254MfnBA"
    "DH7bqAx+cEAMftuyDH5wQAx+27wMfnBADH7bxgx+cEAMftvQDH5wQAx+29oMfnBADH7b5Ax+cEAMftvuDH5wQAx+2/gMfnBADH7c"
    "Agx+cEAMftwMDH5wQAx+3BYMfnBAAAMFYABwjH4jMIx+I0CMfiQAjH4kkIx+JeCMfidAjH4oUIx+KJCMfijQjH4pAIx+KTCMfwtU"
    "jH4osIx+KXCMfh9wjH8LVIx+KjCMfirwjH4rsIx+J/CMfiggjH4mcIx+I4CMfiUgjH4lsIx+I8CMfiRAjH4ngAADDAAAIIx+LwAM"
    "fnlYDH5y9ox+RhCMfjuAjH45gIx+OYAMfnLwAAMUsQNPC+AAAAvgAZAKYUMBBwga0AQ4DJAFAQcJGtADAAs5DADMAMgMfXAADEt8"
    "nGCSKAJhg3FEYpNyRGAhIQFQgogFiQLhKDATiwOQFQGckBQIFNEK0gvjAmASIgJQFxIGUBgSB5AGMQyQBUMQj/QyDAALAAkCTAK4"
    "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"
    "ZKOvmQAJAQACBADAAAkMUrZIDFPt4AwIDVAMCAzgAAAAAAaVBpYGlwaYBpkGmgabBpwGnQaeBp8GoAahBqIGowakBqUGpganBqgG"
    "qQaqDpUOlg6YDpwOnQ6eDp8OoA6hDqIOowADHfAABAx/FOAAAx4AAAQMfxVgAAMeIAAEDH8VcAADHkAAmAx/FXgMfnBADH8Vigx+"
    "cEAMfxWcDH5wQAx/Fa4MfnBADH8VwAx+cEAMfxXSDH5wQAx/FeQMfnBADH8V9gx+cEAMfxYIDH5wQAx/FhoMfnBADH8WLAx+cEAM"
    "fxY+DH5wQAx/FlAMfnBADH8WYgx+cEAMfxZ0DH5wQAx/FoYMfnBADH8WmAx+cEAMfxaiDH5wQAx/FqwMfnBAAAMf+QABBQADIAMA"
    "AQUAAyANAAEDAAMgGAAMBmAGYQZiBpQGqwcjAAM6kQAHfi2MDH4teAADOq0AB34tsAx+LawAAzrhAH9+LdwMfi3IAAAAAAx+6HAM"
    "fi2sDH7oegx+LawMfuiYDH4trAx+6KwMfi2sDH7otgx+LawMfujADH4trAx+6MoMfi2sAAAAAAx+6IQMfi2sDH7ojgx+LawMfuii"
    "DH4trEx+6KwMfi2sTH7otgx+LaxMfujADH4trEx+6MoMfi2sAAM9PQATfvNUAA0AAAx+F3AADQAADH4afAADPjUAE34asAAJAAAM"
    "fhzwABEAAAx+ITAAA0ANAAN+LaAAA0AdAAN+LbwAA0AtAAN+LfAAA0A9AAN+4+QAA0BNAAN+5gQAA0BdAAN+5PQAA0BtAAN+8CQA"
    "A0B9AAN+8KwAA0CNAAN+8TQAA0CdAAN+8bwAA0CtAAN+8kQAA0C9AAN+8swAA0DNAAN++fQAA0DdAAN++nwAA0DtAAN++wQAA0D9"
    "AAN++4wAA0ENAAN+/BQAA0EdAAN+/JwAA0EtAAN/DxAAA0E9AAN+/hQAA0FNAAN+/pwAA0FdAAN/ACQAA0FtAAN/AKwAA0F9AAN/"
    "AjAAA0GNAAN/ArgAA0GdAAN+6hQAA0GtAAN+6uQAA0G9AAN+LfwAA0HNAAN+LjgAA0HdAAN+67QAA0HtAAN/BrwAA0H9AAN/B0QA"
    "A0INAAN/IqwAA0IdAAN/FpQAA0ItAAN/GKQAA0I9AAN/GrQAA0JNAAN/HMQAA0JdAAN/HtQAA0JtAAN/IYQAA0J9AAN/JHQAA0XN"
    "AAd+QZYMfkJsAANKMQBvfmVgDH5lcAx+ZjAMfmbADH5oEAx+aXAMfmqADH5qwAx+awAMfmswDH5rYAx+UaQMfmrgDH5roAx+gbAM"
    "flGkDH5sYAx+bSAMfm3gDH5qIAx+alAMfmigDH5lsAx+Z1AMfmfgDH5l8Ax+ZnAMfmmwAANRVQAbfkRQDH5D+AAAAAAMfkRaDH5E"
    "HAAAAAAMfkXsAANRfQADfkWkAANRjQADfki0AANRnQADfkm8AANRrQADfkRkAANRvQADfkRwAANSlQA/fkUEDH4UUAx+RQ4MfhRQ"
    "DH5FGAx+FFAMfkUiDH4UUAx+RSwMfhRQDH5FNgx+FFAMfkVADH4UUAx+RUoMfhRQAANS3QA/fkVUDH4UUAx+RV4MfhRQDH5FaAx+"
    "FFAMfkVyDH4UUAx+RXwMfhRQDH5Fhgx+FFAMfkWQDH4UUAx+RZoMfhRQAANVpQD/fkY0DH4UUAx+Rj4MfhRQDH5GSAx+FFAMfkZS"
    "DH4UUAx+RlwMfhRQDH5GZgx+FFAMfkZwDH4UUAx+RnoMfhRQDH5GhAx+FFAMfkaODH4UUAx+RpgMfhRQDH5Gogx+FFAMfkasDH4U"
    "UAx+RrYMfhRQDH5GwAx+FFAMfkbKDH4UUAx+RtQMfhRQDH5G3gx+FFAMfkboDH4UUAx+RvIMfhRQDH5G/Ax+FFAMfkcGDH4UUAx+"
    "RxAMfhRQDH5HGgx+FFAMfkckDH4UUAx+Ry4MfhRQDH5HOAx+FFAMfkdCDH4UUAx+R0wMfhRQDH5HVgx+FFAMfkdgDH4UUAx+R2oM"
    "fhRQAANWrQD/fkd0DH4UUAx+R34MfhRQDH5HiAx+FFAMfkeSDH4UUAx+R5wMfhRQDH5Hpgx+FFAMfkewDH4UUAx+R7oMfhRQDH5H"
    "xAx+FFAMfkfODH4UUAx+R9gMfhRQDH5H4gx+FFAMfkfsDH4UUAx+R/YMfhRQDH5IAAx+FFAMfkgKDH4UUAx+SBQMfhRQDH5IHgx+"
    "FFAMfkgoDH4UUAx+SDIMfhRQDH5IPAx+FFAMfkhGDH4UUAx+SFAMfhRQDH5IWgx+FFAMfkhkDH4UUAx+SG4MfhRQDH5IeAx+FFAM"
    "fkiCDH4UUAx+SIwMfhRQDH5Ilgx+FFAMfkigDH4UUAx+SKoMfhRQAANX0QAffpnwDH4zHAx+FxAMfrEQDH6mwAx+pMAMfqTADH4X"
    "CAADWOEAA35WNAADWeEAA35WNAADXBEAE35kQAx+RHwMfkPqDH5e4Ax+ezAAA1wtAAN+Q+AAA1zQAGgGrAatBq4GrwawBrEGsgaz"
    "BrQGtQa2BrcGuAa5BroGuwa8Br0Gvga/BsAGwQbCBsMGxAbFDqwOrQ6uDq8OsA6xDrIOsw60DrUOtg63DrsOvA69Dr4Ovw7ADsEO"
    "wgbGBscGyAbJBsoGywADXUAADAbGBscGyAbJBsoGywADXpEDwwvgAAAL4AGQCmFDAQcIGtAEOAyQBQEHCRrQAwALOQwAzADIDH1w"
    "AAxLfJxgkigCYYNxRGKTckRgISEB0Q8xrJAaApxjECEgMjiQFgOMMywINNEL0gvjAmASIgJQFxIGUBgSB5AGMQyQBUMQj/QyDAAL"
    "AAkCTAK4AKgAsAx+CQAMUQsoDH6FQFCAGQBQghkDUIMZBFCIGQdQhxkIUIsZC1CMGQxQjRkNUI4ZDlCPGQ9QihkJUIGITIsGUIJw"
    "KBkDUIogCIkAGQlhg3FAYpNyQGASIgKFEnIEIgGQFwGMcdZhHkERiQHRDGEQkBAJFNEKYRBxKtIJIhCQCgGNkAkJFZAIAYyQBwkU"
    "AAsACQDEAMAAmgCSALAAqAxRXBgMfk/AAAsACdEdoAEACdEdL4Yvli+mTyJqQy8Wv2YACb92AAm/7gAJ0BRACwAJYfZQgYhMiwjQ"
    "DjEAiQLRDqADAAnRDKAAAAlBC2SjkAwBjNIGMqwiEL+JAAmwYwAJTyZq9mn2AAto9gCwAAkMfgkADH6xEAx+XuAMfnswDH4KGAx+"
    "sRAMfqbATyLQBEALAAnQA0ALAAlPJgALAAkMfpnwDH5kQC+GL5Yvpi+2TyLQFEAL5FUgCIkc0RbgKiEB0RZgEdEWIQHQEUALAAnQ"
    "EEALAAm/lwAJ0BJACwAJIAiJCLAgAAnRB+AAIQLRByECoAHgAeAATyZr9mr2afYAC2j2DAbAQAxRCQwMflVkDH6Z8Ax+ZEAMfk9w"
    "DEhRlgx+T2IMfqTAL4Yvli+mL7ZPItEkahIqqIk04AAhAtsiZLK+1WSy4FUZAlCCGQNQgxkEUIGITIsGUIJwKBkDUIogCIkAGQnQ"
    "GUALZLJQgYhMiwHQExkK0BZAC2SykBoBjZAWCRaQFwGNkBMJFpATkRMJFZASAYzSCWCyAhS+6HsEShCLzU8ma/Zq9mn2AAto9gCA"
    "AIQAkACSAQAAsAx+CQAMflBODH5VaAx+VWwMCCwADAgtQE8iL0a/pgAJZPLQE0ALAAlk9iAIiRnREdIRYxYiMXIC1gxgYnABJgJA"
    "CDBsIDKQDwMHAxrQCzMM5TPgACMCRRCP/HMERBCL6OABTyYACwAJAMwACQx+VWgMCCFgDEwk7Ax+T4IMfXAAkBAEBwEa0AgxDFIS"
    "QghCCFAUMgxxRIUnIQFQIREBUCIACxECAMwACQx9cADgTjQAiwrRDmASIAiLE+ABIQJPIrBgZOJPJuRO0QdgFCAIiQg0AI0CYBSv"
    "+AAJZAPQI0ArAAkACwAJAAkMflXkDH5VZAADYtABpgwIjMAuTE5xLUtMPCxKSUFKPkhASz0AAC+GL5ZPIr3TAAngDC8G0AgvBuB0"
    "LwZVi1aM5wDQA0AL5AB/DE8mafYAC2j2DA2/oAwQLyDTGaAVAAkACS+GL5YvRk8i0AZACwAJVPG9sAAJ4AAoAikCTyZk9mn2AAto"
    "9gwIVODQCDBc0QgwFokK0QhhEmBjMBjRBzAc0QcwFokBQysACQAL4AD/gAAAAMAAAAxT7eD/+AAAAOAAAAwNKkBPIi+GL5Yvpi+2"
    "0CjUKUALAAnRKeABIQLQKEAL5C4gCIk90CdAC+QEIAiJONsl2SbqBGS24XgEFwga0CY4DGCWKALgLhgBYJYYAmCWGAPQIkALAAnQ"
    "G2ACYYNxZCECYJYYCxgNYJYYDBgOYJYYD2GDcUDgByEAcQgYGeAAIQIRAeB/cRAhAHEGYJYhAUoQi9DRB+ABIQDQDdQNQAsACWv2"
    "avZp9mj2TyYAC+ABDAhv0AxRXDhAAAAADFEJDAwGwiAMCA4wDEwk7Ax+V3QMfgoAAABQugxStkgMCAwwwAAAAAAAAAEAAAABAPAA"
    "AACgAANkfwAJQMAAAAAAAAABAANklgAO//8AAAAAwAAAAAAAAAMAA2SwAAkCBwAAAAAAAMAAA2TUAbRPIi+GL5YvpmpD4XgEFwga"
    "0Fw4DFCCiAGLUlCDiAGLT9ASQAsACVCNGAvRV2ASQClAGEAYUY4wHBgMYYNxdGAQYoNySIgAiROIAYkfiAKJGIgDiR5gInDwIgIS"
    "ASAIiybRASEAoCkACQxRXDgMfgoEYCJwECICEgGTgDAwiRSgFgAJhBHIAYkPoBEACeMBoAEACeMChBNwAYATiB6LB+AAgBOEESA7"
    "gBFgEHABIQBq9mn2aPZPJgALAAngAK/3KALQMkALZKNAEYv34XgAFwka0Cw5DFCbGAtQnBgMYYNxSGKTckhgIiECUCERAXEsci1j"
    "g3M+UIIgCIk2iAGLG2AQIAiLCGAgyAGJ0ZA4Y4NzPCMBr8kACWAwYAzlEDBWiwRw8CMAgDGvwgAJYCDl/iBZIgCvwgAJYBAgCIsE"
    "YCDIAokQr7EACYgBiwxgMHAQIwBgDJUVMFKLBWAg5f0gWSIAr6IACa+jAAlQg3AD4Q8gGRgD0AdAC2Sjr5kACQEAAgQAwAAJDFK2"
    "SAxT7eAMCA1QDAgM4GRTZWPmSmfyUPFPIi8G0ANACwAJfwRPJgALAAkMDQqgAANroQAnDaeEDH5UjAx+T4IMfXAADH59QMAAAAAM"
    "flT0DH1wYMAAQAAMflUgAANsBQADfXAAAANtrQAjfXAADH52wAx+gSAMfoDwADAAAAx+VSAMDX/ADA2CwAx+gLAAA299AAN+guAA"
    "A2+JAANT7eAAA2+ZABd+T8AMfnYgDH1wAAx+gLAMfoCADH6FQAADcPYALpNwDH6BIAABAAAMfoDwDH6C4AwHfpAMB33ADAfTUAwH"
    "0yAMfXAADH55wAx+gAAAA3HhABd+RjQMfnTADH5FBAx+fDAMfki0DH5FpAADckEAA31wAAADcpEAB35P0Ax9cAAAA3LNAAd+T9AM"
    "fXAAAANzEQAHfXAADH5P0AADc00AB35P0Ax9cAAAA3OhAAt+T9AMfXAADH6DTAADdCUAE31wAAx+T9AMfoMADGQPQAx+guAAA3S1"
    "ABN9cAAMfk/QDH5PsAx+guAMfoMAAAN07QAHfk/QDH5VIAADdXEAD31wAAx+T9AMfoMADH6C4AADdk0AD31wAAx+T9AMfoMADH6C"
    "4AADdpUAB35P0Ax9cAAAA3cBAAt+T9AMfXAADH6CUAADdzkAA31wAAADd2kAA31wAAADd6EAB31wAAx+T9AAA3fNAAN9cAAAA3fl"
    "AANT7hUAA3gVAAN9cAAAA3hFAAN9cAAAA3iBAAt+T9AMfXBYDFFcOAADeTkAF35P0Ax+goAMfXAADH6BIAx+gPAMDX/AAAN5+QAX"
    "fk/QDH6CgAx9cAAMfoEgDH6A8AwNgsAAA3q5ABd+T9AMfoKADH1wAAx+gSAMfoDwDA2CkAADe3kAF35P0Ax+goAMfXAADH6BIAx+"
    "gPAMDYKQAAN7vQADfXAAAAN8KQAHfoJQDH1wAAADfRkAF31wAAwGk3AMfoLgAAEAAAx+fKQMfnHwAAN9gQAHfXAADA4TIAADfr0A"
    "F31wAAx+hUAEAAAADH4UHAAIAAAMBpNwAAN/nQAHfXAADAaTcAADg6EAA31wAAADhEEAA31wAAADhhEAA34UUAADhqEAA34UUAAD"
    "h7EAA31wAAADiBEAC36CgAx+ROgMfl0gAAOIqQALfXAADA1/wAwNgsAAA4kZAAN+FFAAA4l5AAN+FFAAA4rBAAt9cAAMfkWgDH5P"
    "QgADi0UAD31wAAx+hUAEAAAADH4UHAADi+EAA34UUAADjG0AA34UUAADjN0ADw3O/gx+PUAMfXAADH5P0AADjSUAA31wAAADjWUA"
    "A31wAAADjZ0AA31wAAADjdkAA31wAAADjgUAA345KAADjj0AA345KAADjokAC31wAAx+T2IMfoKAAAOO4QAHfk/QDH1wAAADjzUA"
    "A31wAAADj2UAA36CgAADj5UAAxwzKAADj80AA353YAADl6AAAwx+iwADl7AABAx+i4AAA5fQAAQMfouQAAOX8ACYDH6LmAx+FFAM"
    "fouqDH4UUAx+i7wMfhRQDH6Lzgx+FFAMfovgDH4UUAx+i/IMfhRQDH6MBAx+FFAMfowWDH4UUAx+jCgMfhRQDH6MOgx+FFAMfoxM"
    "DH4UUAx+jF4MfhRQDH6McAx+FFAMfoyCDH4UUAx+jJQMfhRQDH6Mpgx+FFAMfoy4DH4UUAx+jMIMfhRQDH6MzAx+FFAAA5mpAAEE"
    "AAOZswABBAADmb0AAQMAA5nIAAwGYAZhBmIGfwaUByQAA5qgADQMfi2gAAGGoAAAJxAAAAEsDH4tvAABhqAAACcQAAABLAx+LfAA"
    "AYagAAAnEAAAASwMfuPkAAOa4AAEDH7mBAADmvAABAx+5PQAA5sAAGQMfvAkAAAnEAAAJxAAAABkDH7wrAAAJxAAACcQAAAAZAx+"
    "8TQAACcQAAAnEAAAAGQMfvG8AAAnEAAAJxAAAABkDH7yRAAAJxAAACcQAAAAZAx+8swAACcQAAAnEAAAAGQMfvn0AAObcAAEDH76"
    "fAADm4AABAx++wQAA5uQAAQMfvuMAAOboAAEDH78FAADm7AABAx+/JwAA5vAAAQMfw8QAAOb0AAEDH7+FAADm+AABAx+/pwAA5vw"
    "AAQMfwAkAAOcAAAEDH8ArAADnBAABAx/AjAAA5wgAAQMfwK4AAOcMAAEDH7qFAADnEAABAx+6uQAA5xQAAQMfi38AAOcYAAEDH4u"
    "OAADnHAABAx+67QAA5yAAAQMfwa8AAOckAAEDH8HRAADnKAABAx/IqwAA5ywAAQMfxaUAAOcwAAEDH8YpAADnNAABAx/GrQAA5zg"
    "AAQMfxzEAAOc8AAEDH8e1AADnQAABAx/IYQAA50QAAQMfyR0AAOdIAAEDH5F7AADnS8ABQUMfkWkAAOdPwAFBQx+SLQAA51PAAUF"
    "DH5JvAADnV8ABQUMfkRkAAOdbwAFBQx+RHAAA51/AAEFAAOo5QBXfyIMDH50wAx+fDAMfyKsDH4udAx+csAMfuCEDH54oAx+2eAM"
    "fuPkDH7isgx+5PQMfnvQDH7htgx+5gQMfuAgDH4vPAx+gSAMfoDw//gAAAx+L04MfuZ8AAOrKQBLfnwwDH7qFAx+5nwMfurkDH7n"
    "dgx+67QMfujUDH4vzAx+csAMfuzEDH570Ax+MEwMfvAkDH4wZAx+84QMfhdwDH7zVAx+MIQMfvaUAAOtaQBPfnvQDH4xRAx++fQM"
    "fvaUDH79JAx+dMAMfnwwDH4ncAx+/hQMfv6cDH79xAx+MVwMfnLADH8DSAx/BrwMfiw4DH5+cAx/CUwMfwRoDH8HRAADrcEAC36B"
    "IAx+gPAMfjHjAAOvtQBbfv7kDH58MAx/ACQMfieUDH8ArAx+/4QMfinUDH4yBgx+dMAMfwE0DH5/AAx/AjAMfin4DH4sFAx/ArgM"
    "fwHUDH4yHgx+csAMfw3wDH570Ax/DxAMfjI+DH6CsAADsYEAK38QIAx/FpQMfnkwDH4y9gx+dMAMfyDkDH58MAx/IYQMfjMCDH8j"
    "NAx/JHQAA7NtAEN+T3AMDaeEDH5UjAx+T4IMfXAA4LCBBAx+fUABwAAADH6BUAx+VPQABAAADH41oMAAAQAMU+4UDFPuFQwNVDQM"
    "foCAAAOz6QADfXAAAAO03QAffmUQDH43gAx+VpgMfgocDA2CwAx9cAAMDYKQDA1/wAADtT0AA31wAAADtqUAE31wAAx+gSAMfoDw"
    "DH4KEAx+UaAAA7bBAAN+CgwAA7ipABt9cAAMfm7QAAD//wx+b0AMfgoIDH6AAAx+bqAAA7mdAAd9cAAMflGgAAO7SQAXfXAADH4K"
    "FAxT7hUMU+4UDH5RpAx+UaAAA7uNAAN9cAAAA7vhAAd9cAAMfje6AAO8iQALfXAADH43+gx+ODoAA73hAAt9cAAAHAAADH5VIAAD"
    "vjUAA31wAAADvskABn1wAAx+qAADwD0AE31wAAx+UaAMDVVwDA1V8Ax+gAAAA8GVAC9+f4AMfoAADH6CgAx+gSAMfoJQDH6A8Ax+"
    "OJz/+gAADA2BYAx+VSAMfnYgDH1wAAADwxUAC31wAAAcAAAMflUgAAPDKQACfqYAA8TNAAd+diAMfXAAAAPE3QADfnBAAAPE6QAb"
    "fk9QDH443AwNK0AMfnbAALAAAAx+r7AMfoCAAAPGmQASfn3gDH5woAx+gLAMfXAADH52AAPGuQAHfq+wDH6AAAADx8EAD36AsAx+"
    "VSAMfnbADH1wAAADx90AAn6vAAPJdQATfXAADH6AAAwNVXAMDVXwDH6AsAADyqEAB352IAx9cAAAA8q1AA9+gAAMfoCwDH5VIAx+"
    "gIAAA8wRAAd+diAMfXAAAAPMJQAHfoAADH6AsAADzR0AB352IAx9cAAAA80xAAd+gAAMfoCAAAPOPQAHfnYgDH1wAAADzk0AF36u"
    "cACwAAAMfoAADH6AsAx+VSAMfoCAAAPPsQAHfnYgDH1wAAADz8EAD36ucACwAAAMfoAADH6AsAAD0PEAB352IAx9cAAAA9EBABt+"
    "rnAAsAAADH6AAAx+cEAAAwAADH560Ax+gIAAA9JlAAd+diAMfXAAAAPSeQADfoAAAAPT3QAXfXAA/+AAAAx+glAMfjigDH6AsAx+"
    "gAAAA9WlAAZ9cAAMfnYAA9W1ACd+gIAMfoBADH5wQAAYAAAMfoEgDH6A8AAFAAAMfhSADApUoAx+gLAAA9aBAAd+diAMfXAAAAPY"
    "LQADfXAAAAPYOQAGfoAADH52AAPYSQALfoCADA1boAx+gLAAA9klAAt+gAAMfnYgDH1wAAAD2wUAA31wAAAD2xEABn6AAAx+dgAD"
    "2yEAH36AgAx+gPAAEAAADH5wQAx+OKQMfjimAAQAAAx+ViwAA9wJABN9cAAMfoCwDH6AQAx+feAMfnCgAAPdXQAHfnnADH1wAAAD"
    "3XEAC36AgAx+gLAMflUgAAPesQAHfnnADH1wAAAD3sUAB36AAAx+gLAAA+BNAAd+ecAMfXAAAAPgYQAXfoAADH6AsAx+gIAMfnYg"
    "DH6BIAx+gPAAA+I5AB9+gAAMfoCwDH1wAAx+diAMfoEgDH6A8AAIAAAMfoIAAAPjwQArfn3gDH5woAx+ggAMfnBAABwAAAx+gPAM"
    "fll4DH45EAAEAAAMfnYgDH1wAAAD4/kAA36AAAAD5Z0AB352IAx9cAAAA+WxAB9+gAAMfjkIDH6AsAx+gSAAHwAADH6A8P/4AAAM"
    "foCAAAPmmQAHfnYgDH1wAAAD5rUAB36AsAx+gSAAA/DVAQd+4IQMftngDH7glgx+2kQMfuCoDH7aqAx+4LoMftsMDH7gzAx+23AM"
    "fuDeDH7b1Ax+4PAMftw4DH7hAgx+3JwMfuEUDH7dAAx+4SYMft1kDH7hOAx+3cgMfuFKDH7eLAx+4VwMft6QDH7hbgx+3vQMfuGA"
    "DH7fWAx+4ZIMft+8DH7hpAx+4CBMfuGSDH7fvEx+4YAMft9YTH7hbgx+3vRMfuFcDH7ekEx+4UoMft4sTH7hOAx+3chMfuEmDH7d"
    "ZEx+4RQMft0ATH7hAgx+3JxMfuDwDH7cOEx+4N4MftvUTH7gzAx+23BMfuC6DH7bDEx+4KgMftqoTH7glgx+2kRMfuCEDH7Z4AAD"
    "8eUBB37isgx+2eAMfuLEDH7aRAx+4tYMftqoDH7i6Ax+2wwMfuL6DH7bcAx+4wwMftvUDH7jHgx+3DgMfuMwDH7cnAx+40IMft0A"
    "DH7jVAx+3WQMfuNmDH7dyAx+43gMft4sDH7jigx+3pAMfuOcDH7e9Ax+464Mft9YDH7jwAx+37wMfuPSDH7gIEx+48AMft+8TH7j"
    "rgx+31hMfuOcDH7e9Ex+44oMft6QTH7jeAx+3ixMfuNmDH7dyEx+41QMft1kTH7jQgx+3QBMfuMwDH7cnEx+4x4Mftw4TH7jDAx+"
    "29RMfuL6DH7bcEx+4ugMftsMTH7i1gx+2qhMfuLEDH7aREx+4rIMftngAAPy9QBvfuG2DH7gIAx+4cgMfuAgDH7h2gx+4CAMfuHs"
    "DH7gIAx+4f4MfuAgDH7iEAx+4CAMfuIiDH7gIAx+4jQMfuAgDH7iRgx+4CAMfuJYDH7gIAx+4moMfuAgDH7ifAx+4CAMfuKODH7g"
    "IAx+4qAMfuAgAAP3BQDHfuZ8DH4UUAx+5oYMfhRQDH7mkAx+FFAMfuaaDH4UUAx+5qQMfhRQDH7mrgx+FFAMfua4DH4UUAx+5sIM"
    "fhRQDH7mzAx+FFAMfubWDH4UUAx+5uAMfhRQDH7m6gx+FFAMfub0DH4UUAx+5v4MfhRQDH7nCAx+FFAMfucSDH4UUAx+5xwMfhRQ"
    "DH7nJgx+FFAMfucwDH4UUAx+5zoMfhRQDH7nRAx+FFAMfudODH4UUAx+51gMfhRQDH7nYgx+FFAMfudsDH4UUAAD99UAx37ndgx+"
    "FFAMfueADH4UUAx+54oMfhRQDH7nlAx+FFAMfueeDH4UUAx+56gMfhRQDH7nsgx+FFAMfue8DH4UUAx+58YMfhRQDH7n0Ax+FFAM"
    "fufaDH4UUAx+5+QMfhRQDH7n7gx+FFAMfuf4DH4UUAx+6AIMfhRQDH7oDAx+FFAMfugWDH4UUAx+6CAMfhRQDH7oKgx+FFAMfug0"
    "DH4UUAx+6D4MfhRQDH7oSAx+FFAMfuhSDH4UUAx+6FwMfhRQDH7oZgx+FFAAA/ilAP9+6NQMfhRQDH7o3gx+FFAMfujoDH4UUAx+"
    "6PIMfhRQDH7o/Ax+FFAMfukGDH4UUAx+6RAMfhRQDH7pGgx+FFAMfukkDH4UUAx+6S4MfhRQDH7pOAx+FFAMfulCDH4UUAx+6UwM"
    "fhRQDH7pVgx+FFAMfulgDH4UUAx+6WoMfhRQDH7pdAx+FFAMful+DH4UUAx+6YgMfhRQDH7pkgx+FFAMfumcDH4UUAx+6aYMfhRQ"
    "DH7psAx+FFAMfum6DH4UUAx+6cQMfhRQDH7pzgx+FFAMfunYDH4UUAx+6eIMfhRQDH7p7Ax+FFAMfun2DH4UUAx+6gAMfhRQDH7q"
    "Cgx+FFAAA/0VAH9+7MQMfvNUDH7s1gx+84gMfuzoDH7zvAx+7PoMfvPwDH7tDAx+9CQMfu0eDH70WAx+7TAMfvSMDH7tQgx+9MAM"
    "fu1UDH709Ax+7WYMfvUoDH7teAx+9VwMfu2KDH71kAx+7ZwMfvXEDH7trgx+9fgMfu3ADH72LAx+7dIMfvZgAAP9nQB/fu3kDH4X"
    "cAx+7fYMfhekDH7uCAx+F9gMfu4aDH4YDAx+7iwMfhhADH7uPgx+GHQMfu5QDH4YqAx+7mIMfhjcDH7udAx+GRAMfu6GDH4ZRAx+"
    "7pgMfhl4DH7uqgx+GawMfu68DH4Z4Ax+7s4MfhoUDH7u4Ax+GkgMfu7yDH4afAAD/iUAf37vBAx+GnwMfu8WDH4afAx+7ygMfhp8"
    "DH7vOgx+GnwMfu9MDH4afAx+714Mfhp8DH7vcAx+GnwMfu+CDH4afAx+75QMfhp8DH7vpgx+GnwMfu+4DH4afAx+78oMfhp8DH7v"
    "3Ax+GnwMfu/uDH4afAx+8AAMfhp8DH7wEgx+GnwAA/6tAH9+7MQMfvNUTH7s1gx+84hMfuzoDH7zvEx+7PoMfvPwTH7tDAx+9CRM"
    "fu0eDH70WEx+7TAMfvSMTH7tQgx+9MBMfu1UDH709Ex+7WYMfvUoTH7teAx+9VxMfu2KDH71kEx+7ZwMfvXETH7trgx+9fhMfu3A"
    "DH72LEx+7dIMfvZgAAP/NQB/fu3kDH4XcEx+7fYMfhekTH7uCAx+F9hMfu4aDH4YDEx+7iwMfhhATH7uPgx+GHRMfu5QDH4YqEx+"
    "7mIMfhjcTH7udAx+GRBMfu6GDH4ZREx+7pgMfhl4TH7uqgx+GaxMfu68DH4Z4Ex+7s4MfhoUTH7u4Ax+GkhMfu7yDH4afAAD/70A"
    "f37vBAx+GnxMfu8WDH4afEx+7ygMfhp8TH7vOgx+GnxMfu9MDH4afEx+714Mfhp8TH7vcAx+GnxMfu+CDH4afEx+75QMfhp8TH7v"
    "pgx+GnxMfu+4DH4afEx+78oMfhp8TH7v3Ax+GnxMfu/uDH4afEx+8AAMfhp8TH7wEgx+GnwABAblAH9+9pQMfhqwDH72pgx+GtQM"
    "fva4DH4a+Ax+9soMfhscDH723Ax+G0AMfvbuDH4bZAx+9wAMfhuIDH73Egx+G6wMfvckDH4b0Ax+9zYMfhv0DH73SAx+HBgMfvda"
    "DH4cPAx+92wMfhxgDH73fgx+HIQMfveQDH4cqAx+96IMfhzMAAQHbQB/fve0DH4c8Ax+98YMfh00DH732Ax+HXgMfvfqDH4dvAx+"
    "9/wMfh4ADH74Dgx+HkQMfvggDH4eiAx++DIMfh7MDH74RAx+HxAMfvhWDH4fVAx++GgMfh+YDH74egx+H9wMfviMDH4gIAx++J4M"
    "fiBkDH74sAx+IKgMfvjCDH4g7AAEB/UAf3741Ax+ITAMfvjmDH4hlAx++PgMfiH4DH75Cgx+IlwMfvkcDH4iwAx++S4MfiMkDH75"
    "QAx+I4gMfvlSDH4j7Ax++WQMfiRQDH75dgx+JLQMfvmIDH4lGAx++ZoMfiV8DH75rAx+JeAMfvm+DH4mRAx++dAMfiaoDH754gx+"
    "JwwABAh9AH9+9pQMfhqwTH72pgx+GtRMfva4DH4a+Ex+9soMfhscTH723Ax+G0BMfvbuDH4bZEx+9wAMfhuITH73Egx+G6xMfvck"
    "DH4b0Ex+9zYMfhv0TH73SAx+HBhMfvdaDH4cPEx+92wMfhxgTH73fgx+HIRMfveQDH4cqEx+96IMfhzMAAQJBQB/fve0DH4c8Ex+"
    "98YMfh00TH732Ax+HXhMfvfqDH4dvEx+9/wMfh4ATH74Dgx+HkRMfvggDH4eiEx++DIMfh7MTH74RAx+HxBMfvhWDH4fVEx++GgM"
    "fh+YTH74egx+H9xMfviMDH4gIEx++J4MfiBkTH74sAx+IKhMfvjCDH4g7AAECY0Af3741Ax+ITBMfvjmDH4hlEx++PgMfiH4TH75"
    "Cgx+IlxMfvkcDH4iwEx++S4MfiMkTH75QAx+I4hMfvlSDH4j7Ex++WQMfiRQTH75dgx+JLRMfvmIDH4lGEx++ZoMfiV8TH75rAx+"
    "JeBMfvm+DH4mREx++dAMfiaoTH754gx+JwwABAsFAH9+/SQMfidwDH79Lgx+J3AMfv04DH4ncAx+/UIMfidwDH79TAx+J3AMfv1W"
    "DH4ncAx+/WAMfidwDH79agx+J3AMfv10DH4ncAx+/X4MfidwDH79iAx+J3AMfv2SDH4ncAx+/ZwMfidwDH79pgx+J3AMfv2wDH4n"
    "cAx+/boMfidwAAQLjQA/fv3EDH4ncAx+/c4MfidwDH792Ax+J3AMfv3iDH4ncAx+/ewMfidwDH799gx+J3AMfv4ADH4ncAx+/goM"
    "fidwAAQNFQB/fv7kDH4nlAx+/u4Mfie4DH7++Ax+J9wMfv8CDH4oAAx+/wwMfigkDH7/Fgx+KEgMfv8gDH4obAx+/yoMfiiQDH7/"
    "NAx+KLQMfv8+DH4o2Ax+/0gMfij8DH7/Ugx+KSAMfv9cDH4pRAx+/2YMfiloDH7/cAx+KYwMfv96DH4psAAEDZ0Af37/hAx+KdQM"
    "fv+ODH4p1Ax+/5gMfinUDH7/ogx+KdQMfv+sDH4p1Ax+/7YMfinUDH7/wAx+KdQMfv/KDH4p1Ax+/9QMfinUDH7/3gx+KdQMfv/o"
    "DH4p1Ax+//IMfinUDH7//Ax+KdQMfwAGDH4p1Ax/ABAMfinUDH8AGgx+KdQABA8hAH9/ATQMfin4DH8BPgx+KhwMfwFIDH4qQAx/"
    "AVIMfipkDH8BXAx+KogMfwFmDH4qrAx/AXAMfirQDH8Begx+KvQMfwGEDH4rGAx/AY4Mfis8DH8BmAx+K2AMfwGiDH4rhAx/AawM"
    "fiuoDH8Btgx+K8wMfwHADH4r8Ax/AcoMfiwUAAQPqQCHfwHUDH4sFAx/Ad4MfiwUDH8B6Ax+LBQMfwHyDH4sFAx/AfwMfiwUDH8C"
    "Bgx+LBQMfwIQDH4sFAx/AhoMfiwUDH8CJAx+LBRMfwIaDH4sFEx/AhAMfiwUTH8CBgx+LBRMfwH8DH4sFEx/AfIMfiwUTH8B6Ax+"
    "LBRMfwHeDH4sFEx/AdQMfiwUAAQTrQB/fwNIDH4sOAx/A1oMfixMDH8DbAx+LGAMfwN+DH4sdAx/A5AMfiyIDH8Dogx+LJwMfwO0"
    "DH4ssAx/A8YMfizEDH8D2Ax+LNgMfwPqDH4s7Ax/A/wMfi0ADH8EDgx+LRQMfwQgDH4tKAx/BDIMfi08DH8ERAx+LVAMfwRWDH4t"
    "ZAAEFDUB/38EaAx/CUwMfwR6DH8JcAx/BIwMfwmUDH8Engx/CbgMfwSwDH8J3Ax/BMIMfwoADH8E1Ax/CiQMfwTmDH8KSAx/BPgM"
    "fwpsDH8FCgx/CpAMfwUcDH8KtAx/BS4MfwrYDH8FQAx/CvwMfwVSDH8LIAx/BWQMfwtEDH8Fdgx/C2gMfwWIDH8LjAx/BZoMfwuw"
    "DH8FrAx/C9QMfwW+DH8L+Ax/BdAMfwwcDH8F4gx/DEAMfwX0DH8MZAx/BgYMfwyIDH8GGAx/DKwMfwYqDH8M0Ax/BjwMfwz0DH8G"
    "Tgx/DRgMfwZgDH8NPAx/BnIMfw1gDH8GhAx/DYQMfwaWDH8NqAx/BqgMfw3MTH8Glgx/DahMfwaEDH8NhEx/BnIMfw1gTH8GYAx/"
    "DTxMfwZODH8NGEx/BjwMfwz0TH8GKgx/DNBMfwYYDH8MrEx/BgYMfwyITH8F9Ax/DGRMfwXiDH8MQEx/BdAMfwwcTH8Fvgx/C/hM"
    "fwWsDH8L1Ex/BZoMfwuwTH8FiAx/C4xMfwV2DH8LaEx/BWQMfwtETH8FUgx/CyBMfwVADH8K/Ex/BS4MfwrYTH8FHAx/CrRMfwUK"
    "DH8KkEx/BPgMfwpsTH8E5gx/CkhMfwTUDH8KJEx/BMIMfwoATH8EsAx/CdxMfwSeDH8JuEx/BIwMfwmUTH8Eegx/CXAABBwBAH9/"
    "DfAMfhRQDH8OAgx+FFAMfw4UDH4UUAx/DiYMfhRQDH8OOAx+FFAMfw5KDH4UUAx/DlwMfhRQDH8Obgx+FFAMfw6ADH4UUAx/DpIM"
    "fhRQDH8OpAx+FFAMfw62DH4UUAx/DsgMfhRQDH8O2gx+FFAMfw7sDH4UUAx/Dv4MfhRQAAQjhQIHfxAgDH4UUAx/ECoMfhRQDH8Q"
    "NAx+FFAMfxA+DH4UUAx/EEgMfhRQDH8QUgx+FFAMfxBcDH4UUAx/EGYMfhRQDH8QcAx+FFAMfxB6DH4UUAx/EIQMfhRQDH8Qjgx+"
    "FFAMfxCYDH4UUAx/EKIMfhRQDH8QrAx+FFAMfxC2DH4UUAx/EMAMfhRQDH8Qygx+FFAMfxDUDH4UUAx/EN4MfhRQDH8Q6Ax+FFAM"
    "fxDyDH4UUAx/EPwMfhRQDH8RBgx+FFAMfxEQDH4UUAx/ERoMfhRQDH8RJAx+FFAMfxEuDH4UUAx/ETgMfhRQDH8RQgx+FFAMfxFM"
    "DH4UUAx/EVYMfhRQDH8RYAx+FFBMfxFWDH4UUEx/EUwMfhRQTH8RQgx+FFBMfxE4DH4UUEx/ES4MfhRQTH8RJAx+FFBMfxEaDH4U"
    "UEx/ERAMfhRQTH8RBgx+FFBMfxD8DH4UUEx/EPIMfhRQTH8Q6Ax+FFBMfxDeDH4UUEx/ENQMfhRQTH8Qygx+FFBMfxDADH4UUEx/"
    "ELYMfhRQTH8QrAx+FFBMfxCiDH4UUEx/EJgMfhRQTH8Qjgx+FFBMfxCEDH4UUEx/EHoMfhRQTH8QcAx+FFBMfxBmDH4UUEx/EFwM"
    "fhRQTH8QUgx+FFBMfxBIDH4UUEx/ED4MfhRQTH8QNAx+FFBMfxAqDH4UUEx/ECAMfhRQAAQllQIHfxFqDH4UUAx/EXQMfhRQDH8R"
    "fgx+FFAMfxGIDH4UUAx/EZIMfhRQDH8RnAx+FFAMfxGmDH4UUAx/EbAMfhRQDH8Rugx+FFAMfxHEDH4UUAx/Ec4MfhRQDH8R2Ax+"
    "FFAMfxHiDH4UUAx/EewMfhRQDH8R9gx+FFAMfxIADH4UUAx/EgoMfhRQDH8SFAx+FFAMfxIeDH4UUAx/EigMfhRQDH8SMgx+FFAM"
    "fxI8DH4UUAx/EkYMfhRQDH8SUAx+FFAMfxJaDH4UUAx/EmQMfhRQDH8Sbgx+FFAMfxJ4DH4UUAx/EoIMfhRQDH8SjAx+FFAMfxKW"
    "DH4UUAx/EqAMfhRQDH8Sqgx+FFBMfxKgDH4UUEx/EpYMfhRQTH8SjAx+FFBMfxKCDH4UUEx/EngMfhRQTH8Sbgx+FFBMfxJkDH4U"
    "UEx/EloMfhRQTH8SUAx+FFBMfxJGDH4UUEx/EjwMfhRQTH8SMgx+FFBMfxIoDH4UUEx/Eh4MfhRQTH8SFAx+FFBMfxIKDH4UUEx/"
    "EgAMfhRQTH8R9gx+FFBMfxHsDH4UUEx/EeIMfhRQTH8R2Ax+FFBMfxHODH4UUEx/EcQMfhRQTH8Rugx+FFBMfxGwDH4UUEx/EaYM"
    "fhRQTH8RnAx+FFBMfxGSDH4UUEx/EYgMfhRQTH8Rfgx+FFBMfxF0DH4UUEx/EWoMfhRQAAQnpQIHfxK0DH4UUAx/Er4MfhRQDH8S"
    "yAx+FFAMfxLSDH4UUAx/EtwMfhRQDH8S5gx+FFAMfxLwDH4UUAx/EvoMfhRQDH8TBAx+FFAMfxMODH4UUAx/ExgMfhRQDH8TIgx+"
    "FFAMfxMsDH4UUAx/EzYMfhRQDH8TQAx+FFAMfxNKDH4UUAx/E1QMfhRQDH8TXgx+FFAMfxNoDH4UUAx/E3IMfhRQDH8TfAx+FFAM"
    "fxOGDH4UUAx/E5AMfhRQDH8Tmgx+FFAMfxOkDH4UUAx/E64MfhRQDH8TuAx+FFAMfxPCDH4UUAx/E8wMfhRQDH8T1gx+FFAMfxPg"
    "DH4UUAx/E+oMfhRQDH8T9Ax+FFBMfxPqDH4UUEx/E+AMfhRQTH8T1gx+FFBMfxPMDH4UUEx/E8IMfhRQTH8TuAx+FFBMfxOuDH4U"
    "UEx/E6QMfhRQTH8Tmgx+FFBMfxOQDH4UUEx/E4YMfhRQTH8TfAx+FFBMfxNyDH4UUEx/E2gMfhRQTH8TXgx+FFBMfxNUDH4UUEx/"
    "E0oMfhRQTH8TQAx+FFBMfxM2DH4UUEx/EywMfhRQTH8TIgx+FFBMfxMYDH4UUEx/Ew4MfhRQTH8TBAx+FFBMfxL6DH4UUEx/EvAM"
    "fhRQTH8S5gx+FFBMfxLcDH4UUEx/EtIMfhRQTH8SyAx+FFBMfxK+DH4UUEx/ErQMfhRQAAQptQIHfxP+DH4UUAx/FAgMfhRQDH8U"
    "Egx+FFAMfxQcDH4UUAx/FCYMfhRQDH8UMAx+FFAMfxQ6DH4UUAx/FEQMfhRQDH8UTgx+FFAMfxRYDH4UUAx/FGIMfhRQDH8UbAx+"
    "FFAMfxR2DH4UUAx/FIAMfhRQDH8Uigx+FFAMfxSUDH4UUAx/FJ4MfhRQDH8UqAx+FFAMfxSyDH4UUAx/FLwMfhRQDH8Uxgx+FFAM"
    "fxTQDH4UUAx/FNoMfhRQDH8U5Ax+FFAMfxTuDH4UUAx/FPgMfhRQDH8VAgx+FFAMfxUMDH4UUAx/FRYMfhRQDH8VIAx+FFAMfxUq"
    "DH4UUAx/FTQMfhRQDH8VPgx+FFBMfxU0DH4UUEx/FSoMfhRQTH8VIAx+FFBMfxUWDH4UUEx/FQwMfhRQTH8VAgx+FFBMfxT4DH4U"
    "UEx/FO4MfhRQTH8U5Ax+FFBMfxTaDH4UUEx/FNAMfhRQTH8Uxgx+FFBMfxS8DH4UUEx/FLIMfhRQTH8UqAx+FFBMfxSeDH4UUEx/"
    "FJQMfhRQTH8Uigx+FFBMfxSADH4UUEx/FHYMfhRQTH8UbAx+FFBMfxRiDH4UUEx/FFgMfhRQTH8UTgx+FFBMfxREDH4UUEx/FDoM"
    "fhRQTH8UMAx+FFBMfxQmDH4UUEx/FBwMfhRQTH8UEgx+FFBMfxQIDH4UUEx/E/4MfhRQAAQrxQIHfxVIDH4UUAx/FVIMfhRQDH8V"
    "XAx+FFAMfxVmDH4UUAx/FXAMfhRQDH8Vegx+FFAMfxWEDH4UUAx/FY4MfhRQDH8VmAx+FFAMfxWiDH4UUAx/FawMfhRQDH8Vtgx+"
    "FFAMfxXADH4UUAx/FcoMfhRQDH8V1Ax+FFAMfxXeDH4UUAx/FegMfhRQDH8V8gx+FFAMfxX8DH4UUAx/FgYMfhRQDH8WEAx+FFAM"
    "fxYaDH4UUAx/FiQMfhRQDH8WLgx+FFAMfxY4DH4UUAx/FkIMfhRQDH8WTAx+FFAMfxZWDH4UUAx/FmAMfhRQDH8Wagx+FFAMfxZ0"
    "DH4UUAx/Fn4MfhRQDH8WiAx+FFBMfxZ+DH4UUEx/FnQMfhRQTH8Wagx+FFBMfxZgDH4UUEx/FlYMfhRQTH8WTAx+FFBMfxZCDH4U"
    "UEx/FjgMfhRQTH8WLgx+FFBMfxYkDH4UUEx/FhoMfhRQTH8WEAx+FFBMfxYGDH4UUEx/FfwMfhRQTH8V8gx+FFBMfxXoDH4UUEx/"
    "Fd4MfhRQTH8V1Ax+FFBMfxXKDH4UUEx/FcAMfhRQTH8Vtgx+FFBMfxWsDH4UUEx/FaIMfhRQTH8VmAx+FFBMfxWODH4UUEx/FYQM"
    "fhRQTH8Vegx+FFBMfxVwDH4UUEx/FWYMfhRQTH8VXAx+FFBMfxVSDH4UUEx/FUgMfhRQAAQudQB/fyDkDH4UUAx/IO4MfhRQDH8g"
    "+Ax+FFAMfyECDH4UUAx/IQwMfhRQDH8hFgx+FFAMfyEgDH4UUAx/ISoMfhRQDH8hNAx+FFAMfyE+DH4UUAx/IUgMfhRQDH8hUgx+"
    "FFAMfyFcDH4UUAx/IWYMfhRQDH8hcAx+FFAMfyF6DH4UUAAEL50Af38iDAx+FFAMfyIWDH4UUAx/IiAMfhRQDH8iKgx+FFAMfyI0"
    "DH4UUAx/Ij4MfhRQDH8iSAx+FFAMfyJSDH4UUAx/IlwMfhRQDH8iZgx+FFAMfyJwDH4UUAx/InoMfhRQDH8ihAx+FFAMfyKODH4U"
    "UAx/IpgMfhRQDH8iogx+FFAABDFlAP9/IzQMfhRQDH8jPgx+FFAMfyNIDH4UUAx/I1IMfhRQDH8jXAx+FFAMfyNmDH4UUAx/I3AM"
    "fhRQDH8jegx+FFAMfyOEDH4UUAx/I44MfhRQDH8jmAx+FFAMfyOiDH4UUAx/I6wMfhRQDH8jtgx+FFAMfyPADH4UUAx/I8oMfhRQ"
    "DH8j1Ax+FFAMfyPeDH4UUAx/I+gMfhRQDH8j8gx+FFAMfyP8DH4UUAx/JAYMfhRQDH8kEAx+FFAMfyQaDH4UUAx/JCQMfhRQDH8k"
    "Lgx+FFAMfyQ4DH4UUAx/JEIMfhRQDH8kTAx+FFAMfyRWDH4UUAx/JGAMfhRQDH8kagx+FFAABDYhAAt+F2gMfheMDH4XZAAET5kA"
    "K35/tAAAAAUMfoJIAAAABQx+hNwAAAAJDH6E3AAAAAkMfoTcAAAACQx+hNwABFJ9AAN+OqQABFKNAAN+PAwABFKdAAN+PbQABFKt"
    "AAN+OyQABFK9AAN+ikgABFLNAAN+itAABFLdAAN+jXgABFLtAAN+OrQABFL9AAN+OsQABFMNAAN+QTAABFMdAAN+RMgABFMtAAN+"
    "RVAABFM9AAN+RdgABFNNAAN+RoAABFNdAAN+X0gABFNtAAN+WigABFN9AAN+WrgABFONAAN+UzgABFOdAAN+VEAABFOtAAN+VUgA"
    "BFO9AAN+VlAABFPNAAN+T5gABFPdAAN+UKAABFPtAAN+UagABFP9AAN+UnAABFQNAAN+YQQABFQdAAN+YZQABFQtAAN+c4QABFQ9"
    "AAN+dYwABFRNAAN+d5QABFRdAAN+eZwABFRtAAN+e6QABFR9AAN+fawABFSNAAN+P1wABFSdAAN+vfAABFkVAAd+OmwMfhdoAARZ"
    "JQAHfjp+DH4XjAAEWTUAB346kAx+F2QABFmVAD9+OtQMfhRQDH463gx+FFAMfjroDH4UUAx+OvIMfhRQDH46/Ax+FFAMfjsGDH4U"
    "UAx+OxAMfhRQDH47Ggx+FFAABFp9AH9+O2wMfhRQDH47dgx+FFAMfjuADH4UUAx+O4oMfhRQDH47lAx+FFAMfjueDH4UUAx+O6gM"
    "fhRQDH47sgx+FFAMfju8DH4UUAx+O8YMfhRQDH470Ax+FFAMfjvaDH4UUAx+O+QMfhRQDH477gx+FFAMfjv4DH4UUAx+PAIMfhRQ"
    "AARcJQB/fjyUDH4UUAx+PJ4MfhRQDH48qAx+FFAMfjyyDH4UUAx+PLwMfhRQDH48xgx+FFAMfjzQDH4UUAx+PNoMfhRQDH485Ax+"
    "FFAMfjzuDH4UUAx+PPgMfhRQDH49Agx+FFAMfj0MDH4UUAx+PRYMfhRQDH49IAx+FFAMfj0qDH4UUAAEXc0Af34+PAx+FFAMfj5G"
    "DH4UUAx+PlAMfhRQDH4+Wgx+FFAMfj5kDH4UUAx+Pm4MfhRQDH4+eAx+FFAMfj6CDH4UUAx+PowMfhRQDH4+lgx+FFAMfj6gDH4U"
    "UAx+PqoMfhRQDH4+tAx+FFAMfj6+DH4UUAx+PsgMfhRQDH4+0gx+FFAABF+hAQd+P+QMfhe8DH4/7gx+F7wMfj/4DH4XvAx+QAIM"
    "fhe8DH5ADAx+F7wMfkAWDH4XvAx+QCAMfhe8DH5AKgx+F7wMfkA0DH4XvAx+QD4Mfhe8DH5ASAx+F7wMfkBSDH4XvAx+QFwMfhe8"
    "DH5AZgx+F7wMfkBwDH4XvAx+QHoMfhe8DH5AhAx+F7wMfkCODH4XvAx+QJgMfhe8DH5Aogx+F7wMfkCsDH4XvAx+QLYMfhe8DH5A"
    "wAx+F7wMfkDKDH4XvAx+QNQMfhe8DH5A3gx+F7wMfkDoDH4XvAx+QPIMfhe8DH5A/Ax+F7wMfkEGDH4XvAx+QRAMfhe8DH5BGgx+"
    "F7wMfkEkDH4XvAAEYzkAf35CQAx+KnAMfkJSDH4qhAx+QmQMfiqYDH5Cdgx+KqwMfkKIDH4qwAx+QpoMfirUDH5CrAx+KugMfkK+"
    "DH4q/Ax+QtAMfisQDH5C4gx+KyQMfkL0DH4rOAx+QwYMfitMDH5DGAx+K2AMfkMqDH4rdAx+QzwMfiuIDH5DTgx+K5wABGPBAH9+"
    "QkAMfipwTH5CUgx+KoRMfkJkDH4qmEx+QnYMfiqsTH5CiAx+KsBMfkKaDH4q1Ex+QqwMfiroTH5Cvgx+KvxMfkLQDH4rEEx+QuIM"
    "fiskTH5C9Ax+KzhMfkMGDH4rTEx+QxgMfitgTH5DKgx+K3RMfkM8DH4riEx+Q04MfiucAARkSQCffkNgDH4rsAx+Q3IMfivUDH5D"
    "hAx+K/gMfkOWDH4sHAx+Q6gMfixADH5Dugx+LGQMfkPMDH4siAx+Q94MfiysDH5D8Ax+LNAMfkQCDH4s9Ax+RBQMfi0YDH5EJgx+"
    "LTwMfkQ4DH4tYAx+REoMfi2EDH5EXAx+LagMfkRuDH4tzAx+RIAMfi3wDH5Ekgx+LhQMfkSkDH4uOAx+RLYMfi5cAARk8QCffkNg"
    "DH4rsEx+Q3IMfivUTH5DhAx+K/hMfkOWDH4sHEx+Q6gMfixATH5Dugx+LGRMfkPMDH4siEx+Q94MfiysTH5D8Ax+LNBMfkQCDH4s"
    "9Ex+RBQMfi0YTH5EJgx+LTxMfkQ4DH4tYEx+REoMfi2ETH5EXAx+LahMfkRuDH4tzEx+RIAMfi3wTH5Ekgx+LhRMfkSkDH4uOEx+"
    "RLYMfi5cAARuCQD/fkuoDH4fkAx+S7oMfh+0DH5LzAx+H9gMfkveDH4f/Ax+S/AMfiAgDH5MAgx+IEQMfkwUDH4gaAx+TCYMfiCM"
    "DH5MOAx+ILAMfkxKDH4g1Ax+TFwMfiD4DH5Mbgx+IRwMfkyADH4hQAx+TJIMfiFkDH5MpAx+IYgMfky2DH4hrAx+TMgMfiHQDH5M"
    "2gx+IfQMfkzsDH4iGAx+TP4MfiI8DH5NEAx+ImAMfk0iDH4ihAx+TTQMfiKoDH5NRgx+IswMfk1YDH4i8Ax+TWoMfiMUDH5NfAx+"
    "IzgMfk2ODH4jXAx+TaAMfiOADH5Nsgx+I6QMfk3EDH4jyAx+TdYMfiPsAARvEQD/fkuoDH4fkEx+S7oMfh+0TH5LzAx+H9hMfkve"
    "DH4f/Ex+S/AMfiAgTH5MAgx+IERMfkwUDH4gaEx+TCYMfiCMTH5MOAx+ILBMfkxKDH4g1Ex+TFwMfiD4TH5Mbgx+IRxMfkyADH4h"
    "QEx+TJIMfiFkTH5MpAx+IYhMfky2DH4hrEx+TMgMfiHQTH5M2gx+IfRMfkzsDH4iGEx+TP4MfiI8TH5NEAx+ImBMfk0iDH4ihEx+"
    "TTQMfiKoTH5NRgx+IsxMfk1YDH4i8Ex+TWoMfiMUTH5NfAx+IzhMfk2ODH4jXEx+TaAMfiOATH5Nsgx+I6RMfk3EDH4jyEx+TdYM"
    "fiPsAARwGQC/fk3oDH4kEAx+TfoMfiRUDH5ODAx+JJgMfk4eDH4k3Ax+TjAMfiUgDH5OQgx+JWQMfk5UDH4lqAx+TmYMfiXsDH5O"
    "eAx+JjAMfk6KDH4mdAx+TpwMfia4DH5Orgx+JvwMfk7ADH4nQAx+TtIMfieEDH5O5Ax+J8gMfk72DH4oDAx+TwgMfihQDH5PGgx+"
    "KJQMfk8sDH4o2Ax+Tz4MfikcDH5PUAx+KWAMfk9iDH4ppAx+T3QMfinoDH5Phgx+KiwABHDhAL9+TegMfiQQTH5N+gx+JFRMfk4M"
    "DH4kmEx+Th4MfiTcTH5OMAx+JSBMfk5CDH4lZEx+TlQMfiWoTH5OZgx+JexMfk54DH4mMEx+TooMfiZ0TH5OnAx+JrhMfk6uDH4m"
    "/Ex+TsAMfidATH5O0gx+J4RMfk7kDH4nyEx+TvYMfigMTH5PCAx+KFBMfk8aDH4olEx+TywMfijYTH5PPgx+KRxMfk9QDH4pYEx+"
    "T2IMfimkTH5PdAx+KehMfk+GDH4qLAAEcakA/35HKAx+V1gMfkc6DH5XbAx+R0wMfleADH5HXgx+V5QMfkdwDH5XqAx+R4IMfle8"
    "DH5HlAx+V9AMfkemDH5X5Ax+R7gMflf4DH5Hygx+WAwMfkfcDH5YIAx+R+4Mflg0DH5IAAx+WEgMfkgSDH5YXAx+SCQMflhwDH5I"
    "Ngx+WIQMfkhIDH5YmAx+SFoMflisDH5IbAx+WMAMfkh+DH5Y1Ax+SJAMfljoDH5Iogx+WPwMfki0DH5ZEAx+SMYMflkkDH5I2Ax+"
    "WTgMfkjqDH5ZTAx+SPwMfllgDH5JDgx+WXQMfkkgDH5ZiAx+STIMflmcDH5JRAx+WbAMfklWDH5ZxAAEcrEA/35HKAx+V1hMfkc6"
    "DH5XbEx+R0wMfleATH5HXgx+V5RMfkdwDH5XqEx+R4IMfle8TH5HlAx+V9BMfkemDH5X5Ex+R7gMflf4TH5Hygx+WAxMfkfcDH5Y"
    "IEx+R+4Mflg0TH5IAAx+WEhMfkgSDH5YXEx+SCQMflhwTH5INgx+WIRMfkhIDH5YmEx+SFoMflisTH5IbAx+WMBMfkh+DH5Y1Ex+"
    "SJAMfljoTH5Iogx+WPxMfki0DH5ZEEx+SMYMflkkTH5I2Ax+WThMfkjqDH5ZTEx+SPwMfllgTH5JDgx+WXRMfkkgDH5ZiEx+STIM"
    "flmcTH5JRAx+WbBMfklWDH5ZxAAEc7kA/35JaAx+GRAMfkl6DH4ZRAx+SYwMfhl4DH5Jngx+GawMfkmwDH4Z4Ax+ScIMfhoUDH5J"
    "1Ax+GkgMfknmDH4afAx+SfgMfhqwDH5KCgx+GuQMfkocDH4bGAx+Si4MfhtMDH5KQAx+G4AMfkpSDH4btAx+SmQMfhvoDH5Kdgx+"
    "HBwMfkqIDH4cUAx+SpoMfhyEDH5KrAx+HLgMfkq+DH4c7Ax+StAMfh0gDH5K4gx+HVQMfkr0DH4diAx+SwYMfh28DH5LGAx+HfAM"
    "fksqDH4eJAx+SzwMfh5YDH5LTgx+HowMfktgDH4ewAx+S3IMfh70DH5LhAx+HygMfkuWDH4fXAAEdMEA/35JaAx+GRBMfkl6DH4Z"
    "REx+SYwMfhl4TH5Jngx+GaxMfkmwDH4Z4Ex+ScIMfhoUTH5J1Ax+GkhMfknmDH4afEx+SfgMfhqwTH5KCgx+GuRMfkocDH4bGEx+"
    "Si4MfhtMTH5KQAx+G4BMfkpSDH4btEx+SmQMfhvoTH5Kdgx+HBxMfkqIDH4cUEx+SpoMfhyETH5KrAx+HLhMfkq+DH4c7Ex+StAM"
    "fh0gTH5K4gx+HVRMfkr0DH4diEx+SwYMfh28TH5LGAx+HfBMfksqDH4eJEx+SzwMfh5YTH5LTgx+HoxMfktgDH4ewEx+S3IMfh70"
    "TH5LhAx+HyhMfkuWDH4fXAAEeJkAP35Z2Ax+FFAMflniDH4UUAx+WewMfhRQDH5Z9gx+FFAMfloADH4UUAx+WgoMfhRQDH5aFAx+"
    "FFAMfloeDH4UUAAEeSkAP35Z2Ax+FFBMflniDH4UUEx+WewMfhRQTH5Z9gx+FFBMfloADH4UUEx+WgoMfhRQTH5aFAx+FFBMfloe"
    "DH4UUAAEfbkAf35eqAx+F9AMfl6yDH4X5Ax+XrwMfhf4DH5exgx+GAwMfl7QDH4YIAx+XtoMfhg0DH5e5Ax+GEgMfl7uDH4YXAx+"
    "XvgMfhhwDH5fAgx+GIQMfl8MDH4YmAx+XxYMfhisDH5fIAx+GMAMfl8qDH4Y1Ax+XzQMfhjoDH5fPgx+GPwABH91AId+X9AMfmIk"
    "DH5f4gx+YlgMfl/0DH5ijAx+YAYMfmLADH5gGAx+YvQMfmAqDH5jKAx+YDwMfmNcDH5gTgx+Y5AMfmBgDH5jxAx+YHIMfmP4DH5g"
    "hAx+ZCwMfmCWDH5kYAx+YKgMfmSUDH5gugx+ZMgMfmDMDH5k/Ax+YN4MfmUwDH5g8Ax+ZWQABIAFAId+X9AMfmIkTH5f4gx+YlhM"
    "fl/0DH5ijEx+YAYMfmLATH5gGAx+YvRMfmAqDH5jKEx+YDwMfmNcTH5gTgx+Y5BMfmBgDH5jxEx+YHIMfmP4TH5ghAx+ZCxMfmCW"
    "DH5kYEx+YKgMfmSUTH5gugx+ZMhMfmDMDH5k/Ex+YN4MfmUwTH5g8Ax+ZWQABJH1Af9+ZZgMfn+0DH5lqgx+f8gMfmW8DH5/3Ax+"
    "Zc4Mfn/wDH5l4Ax+gAQMfmXyDH6AGAx+ZgQMfoAsDH5mFgx+gEAMfmYoDH6AVAx+ZjoMfoBoDH5mTAx+gHwMfmZeDH6AkAx+ZnAM"
    "foCkDH5mggx+gLgMfmaUDH6AzAx+ZqYMfoDgDH5muAx+gPQMfmbKDH6BCAx+ZtwMfoEcDH5m7gx+gTAMfmcADH6BRAx+ZxIMfoFY"
    "DH5nJAx+gWwMfmc2DH6BgAx+Z0gMfoGUDH5nWgx+gagMfmdsDH6BvAx+Z34MfoHQDH5nkAx+geQMfmeiDH6B+Ax+Z7QMfoIMDH5n"
    "xgx+giAMfmfYDH6CNEx+Z8YMfoIgTH5ntAx+ggxMfmeiDH6B+Ex+Z5AMfoHkTH5nfgx+gdBMfmdsDH6BvEx+Z1oMfoGoTH5nSAx+"
    "gZRMfmc2DH6BgEx+ZyQMfoFsTH5nEgx+gVhMfmcADH6BREx+Zu4MfoEwTH5m3Ax+gRxMfmbKDH6BCEx+ZrgMfoD0TH5mpgx+gOBM"
    "fmaUDH6AzEx+ZoIMfoC4TH5mcAx+gKRMfmZeDH6AkEx+ZkwMfoB8TH5mOgx+gGhMfmYoDH6AVEx+ZhYMfoBATH5mBAx+gCxMfmXy"
    "DH6AGEx+ZeAMfoAETH5lzgx+f/BMfmW8DH5/3Ex+ZaoMfn/IAAST/QH/fmfqDH6CSAx+Z/wMfoJcDH5oDgx+gnAMfmggDH6ChAx+"
    "aDIMfoKYDH5oRAx+gqwMfmhWDH6CwAx+aGgMfoLUDH5oegx+gugMfmiMDH6C/Ax+aJ4MfoMQDH5osAx+gyQMfmjCDH6DOAx+aNQM"
    "foNMDH5o5gx+g2AMfmj4DH6DdAx+aQoMfoOIDH5pHAx+g5wMfmkuDH6DsAx+aUAMfoPEDH5pUgx+g9gMfmlkDH6D7Ax+aXYMfoQA"
    "DH5piAx+hBQMfmmaDH6EKAx+aawMfoQ8DH5pvgx+hFAMfmnQDH6EZAx+aeIMfoR4DH5p9Ax+hIwMfmoGDH6EoAx+ahgMfoS0DH5q"
    "Kgx+hMhMfmoYDH6EtEx+agYMfoSgTH5p9Ax+hIxMfmniDH6EeEx+adAMfoRkTH5pvgx+hFBMfmmsDH6EPEx+aZoMfoQoTH5piAx+"
    "hBRMfml2DH6EAEx+aWQMfoPsTH5pUgx+g9hMfmlADH6DxEx+aS4MfoOwTH5pHAx+g5xMfmkKDH6DiEx+aPgMfoN0TH5o5gx+g2BM"
    "fmjUDH6DTEx+aMIMfoM4TH5osAx+gyRMfmieDH6DEEx+aIwMfoL8TH5oegx+guhMfmhoDH6C1Ex+aFYMfoLATH5oRAx+gqxMfmgy"
    "DH6CmEx+aCAMfoKETH5oDgx+gnBMfmf8DH6CXAAElgUB/35qPAx+hNwMfmpODH6FAAx+amAMfoUkDH5qcgx+hUgMfmqEDH6FbAx+"
    "apYMfoWQDH5qqAx+hbQMfmq6DH6F2Ax+aswMfoX8DH5q3gx+hiAMfmrwDH6GRAx+awIMfoZoDH5rFAx+howMfmsmDH6GsAx+azgM"
    "fobUDH5rSgx+hvgMfmtcDH6HHAx+a24MfodADH5rgAx+h2QMfmuSDH6HiAx+a6QMfoesDH5rtgx+h9AMfmvIDH6H9Ax+a9oMfogY"
    "DH5r7Ax+iDwMfmv+DH6IYAx+bBAMfoiEDH5sIgx+iKgMfmw0DH6IzAx+bEYMfojwDH5sWAx+iRQMfmxqDH6JOAx+bHwMfolcTH5s"
    "agx+iThMfmxYDH6JFEx+bEYMfojwTH5sNAx+iMxMfmwiDH6IqEx+bBAMfoiETH5r/gx+iGBMfmvsDH6IPEx+a9oMfogYTH5ryAx+"
    "h/RMfmu2DH6H0Ex+a6QMfoesTH5rkgx+h4hMfmuADH6HZEx+a24MfodATH5rXAx+hxxMfmtKDH6G+Ex+azgMfobUTH5rJgx+hrBM"
    "fmsUDH6GjEx+awIMfoZoTH5q8Ax+hkRMfmreDH6GIEx+aswMfoX8TH5qugx+hdhMfmqoDH6FtEx+apYMfoWQTH5qhAx+hWxMfmpy"
    "DH6FSEx+amAMfoUkTH5qTgx+hQAABJgNAf9+bI4MfoTcDH5soAx+hQAMfmyyDH6FJAx+bMQMfoVIDH5s1gx+hWwMfmzoDH6FkAx+"
    "bPoMfoW0DH5tDAx+hdgMfm0eDH6F/Ax+bTAMfoYgDH5tQgx+hkQMfm1UDH6GaAx+bWYMfoaMDH5teAx+hrAMfm2KDH6G1Ax+bZwM"
    "fob4DH5trgx+hxwMfm3ADH6HQAx+bdIMfodkDH5t5Ax+h4gMfm32DH6HrAx+bggMfofQDH5uGgx+h/QMfm4sDH6IGAx+bj4Mfog8"
    "DH5uUAx+iGAMfm5iDH6IhAx+bnQMfoioDH5uhgx+iMwMfm6YDH6I8Ax+bqoMfokUDH5uvAx+iTgMfm7ODH6JXEx+brwMfok4TH5u"
    "qgx+iRRMfm6YDH6I8Ex+boYMfojMTH5udAx+iKhMfm5iDH6IhEx+blAMfohgTH5uPgx+iDxMfm4sDH6IGEx+bhoMfof0TH5uCAx+"
    "h9BMfm32DH6HrEx+beQMfoeITH5t0gx+h2RMfm3ADH6HQEx+ba4MfoccTH5tnAx+hvhMfm2KDH6G1Ex+bXgMfoawTH5tZgx+hoxM"
    "fm1UDH6GaEx+bUIMfoZETH5tMAx+hiBMfm0eDH6F/Ex+bQwMfoXYTH5s+gx+hbRMfmzoDH6FkEx+bNYMfoVsTH5sxAx+hUhMfmyy"
    "DH6FJEx+bKAMfoUAAASaFQH/fm7gDH6E3Ax+bvIMfoUADH5vBAx+hSQMfm8WDH6FSAx+bygMfoVsDH5vOgx+hZAMfm9MDH6FtAx+"
    "b14MfoXYDH5vcAx+hfwMfm+CDH6GIAx+b5QMfoZEDH5vpgx+hmgMfm+4DH6GjAx+b8oMfoawDH5v3Ax+htQMfm/uDH6G+Ax+cAAM"
    "foccDH5wEgx+h0AMfnAkDH6HZAx+cDYMfoeIDH5wSAx+h6wMfnBaDH6H0Ax+cGwMfof0DH5wfgx+iBgMfnCQDH6IPAx+cKIMfohg"
    "DH5wtAx+iIQMfnDGDH6IqAx+cNgMfojMDH5w6gx+iPAMfnD8DH6JFAx+cQ4Mfok4DH5xIAx+iVxMfnEODH6JOEx+cPwMfokUTH5w"
    "6gx+iPBMfnDYDH6IzEx+cMYMfoioTH5wtAx+iIRMfnCiDH6IYEx+cJAMfog8TH5wfgx+iBhMfnBsDH6H9Ex+cFoMfofQTH5wSAx+"
    "h6xMfnA2DH6HiEx+cCQMfodkTH5wEgx+h0BMfnAADH6HHEx+b+4Mfob4TH5v3Ax+htRMfm/KDH6GsEx+b7gMfoaMTH5vpgx+hmhM"
    "fm+UDH6GREx+b4IMfoYgTH5vcAx+hfxMfm9eDH6F2Ex+b0wMfoW0TH5vOgx+hZBMfm8oDH6FbEx+bxYMfoVITH5vBAx+hSRMfm7y"
    "DH6FAAAEnB0B/35xMgx+hNwMfnFEDH6FAAx+cVYMfoUkDH5xaAx+hUgMfnF6DH6FbAx+cYwMfoWQDH5xngx+hbQMfnGwDH6F2Ax+"
    "ccIMfoX8DH5x1Ax+hiAMfnHmDH6GRAx+cfgMfoZoDH5yCgx+howMfnIcDH6GsAx+ci4MfobUDH5yQAx+hvgMfnJSDH6HHAx+cmQM"
    "fodADH5ydgx+h2QMfnKIDH6HiAx+cpoMfoesDH5yrAx+h9AMfnK+DH6H9Ax+ctAMfogYDH5y4gx+iDwMfnL0DH6IYAx+cwYMfoiE"
    "DH5zGAx+iKgMfnMqDH6IzAx+czwMfojwDH5zTgx+iRQMfnNgDH6JOAx+c3IMfolcTH5zYAx+iThMfnNODH6JFEx+czwMfojwTH5z"
    "Kgx+iMxMfnMYDH6IqEx+cwYMfoiETH5y9Ax+iGBMfnLiDH6IPEx+ctAMfogYTH5yvgx+h/RMfnKsDH6H0Ex+cpoMfoesTH5yiAx+"
    "h4hMfnJ2DH6HZEx+cmQMfodATH5yUgx+hxxMfnJADH6G+Ex+ci4MfobUTH5yHAx+hrBMfnIKDH6GjEx+cfgMfoZoTH5x5gx+hkRM"
    "fnHUDH6GIEx+ccIMfoX8TH5xsAx+hdhMfnGeDH6FtEx+cYwMfoWQTH5xegx+hWxMfnFoDH6FSEx+cVYMfoUkTH5xRAx+hQAABKi5"
    "AH9+iYAMfhRQDH6Jigx+FFAMfomUDH4UUAx+iZ4MfhRQDH6JqAx+FFAMfomyDH4UUAx+ibwMfhRQDH6Jxgx+FFAMfonQDH4UUAx+"
    "idoMfhRQDH6J5Ax+FFAMfonuDH4UUAx+ifgMfhRQDH6KAgx+FFAMfooMDH4UUAx+ihYMfhRQAASpQQAffoogDH4UUAx+iioMfhRQ"
    "DH6KNAx+FFAMfoo+DH4UUAAEq+kB/36K+Ax+FFAMfosCDH4UUAx+iwwMfhRQDH6LFgx+FFAMfosgDH4UUAx+iyoMfhRQDH6LNAx+"
    "FFAMfos+DH4UUAx+i0gMfhRQDH6LUgx+FFAMfotcDH4UUAx+i2YMfhRQDH6LcAx+FFAMfot6DH4UUAx+i4QMfhRQDH6Ljgx+FFAM"
    "fouYDH4UUAx+i6IMfhRQDH6LrAx+FFAMfou2DH4UUAx+i8AMfhRQDH6Lygx+FFAMfovUDH4UUAx+i94MfhRQDH6L6Ax+FFAMfovy"
    "DH4UUAx+i/wMfhRQDH6MBgx+FFAMfowQDH4UUAx+jBoMfhRQDH6MJAx+FFAMfowuDH4UUAx+jDgMfhRQDH6MQgx+FFAMfoxMDH4U"
    "UAx+jFYMfhRQDH6MYAx+FFAMfoxqDH4UUAx+jHQMfhRQDH6Mfgx+FFAMfoyIDH4UUAx+jJIMfhRQDH6MnAx+FFAMfoymDH4UUAx+"
    "jLAMfhRQDH6Mugx+FFAMfozEDH4UUAx+jM4MfhRQDH6M2Ax+FFAMfoziDH4UUAx+jOwMfhRQDH6M9gx+FFAMfo0ADH4UUAx+jQoM"
    "fhRQDH6NFAx+FFAMfo0eDH4UUAx+jSgMfhRQDH6NMgx+FFAMfo08DH4UUAx+jUYMfhRQDH6NUAx+FFAMfo1aDH4UUAx+jWQMfhRQ"
    "DH6Nbgx+FFAABK/FAAN+vfAABK/VAAN+vngABK/lAAN+vwAABK/1AAN+v4gABLAFAAN+wBAABLAVAAN+wJgABLAlAAN+wSAABLA1"
    "AAN+wagABLBFAAN+wjAABLBVAAN+wrgABLBlAAN+w0AABLB1AAN+w8gABLCFAAN+xFAABLCVAAN+xNgABLClAAN+xWAABLC1AAN+"
    "xegABLDFAAN+xnAABLDVAAN+o6gABMIZAX9+nUYMfqUwDH6daAx+pbQMfp2KDH6mOAx+nawMfqa8DH6dzgx+p0AMfp3wDH6nxAx+"
    "nhIMfqhIDH6eNAx+qMwMfp5WDH6pUAx+nngMfqnUDH6emgx+qlgMfp68DH6q3Ax+nt4MfqtgDH6fAAx+q+QMfp8iDH6saAx+n0QM"
    "fqzsDH6fZgx+rXAMfp+IDH6t9Ax+n6oMfq54DH6fzAx+rvwMfp/uDH6vgAx+oBAMfrAEDH6gMgx+sIgMfqBUDH6xDAx+oHYMfrGQ"
    "DH6gmAx+shQMfqC6DH6ymAx+oNwMfrMcDH6g/gx+s6AMfqEgDH60JAx+oUIMfrSoDH6hZAx+tSwMfqGGDH61sAx+oagMfrY0DH6h"
    "ygx+trgMfqHsDH63PAx+og4MfrfADH6iMAx+uEQMfqJSDH64yAx+onQMfrlMDH6ilgx+udAMfqK4DH66VAx+otoMfrrYDH6i/Ax+"
    "u1wMfqMeDH674Ax+o0AMfrxkDH6jYgx+vOgMfqOEDH69bAAE3GEAf36ShAx+j6wMfpKWDH6PrAx+kqgMfo+sDH6Sugx+j6wMfpLM"
    "DH6PrAx+kt4Mfo+sDH6S8Ax+j6wMfpMCDH6PrAx+kxQMfo+sTH6TAgx+j6xMfpLwDH6PrEx+kt4Mfo+sTH6SzAx+j6xMfpK6DH6P"
    "rEx+kqgMfo+sTH6Slgx+j6wABNzpAH9+kyYMfo/ADH6TOAx+j8AMfpNKDH6PwAx+k1wMfo/ADH6Tbgx+j8AMfpOADH6PwAx+k5IM"
    "fo/ADH6TpAx+j8AMfpO2DH6PwEx+k6QMfo/ATH6Tkgx+j8BMfpOADH6PwEx+k24Mfo/ATH6TXAx+j8BMfpNKDH6PwEx+kzgMfo/A"
    "AATdcQB/fpPIDH6P1Ax+k9oMfo/UDH6T7Ax+j9QMfpP+DH6P1Ax+lBAMfo/UDH6UIgx+j9QMfpQ0DH6P1Ax+lEYMfo/UDH6UWAx+"
    "j9RMfpRGDH6P1Ex+lDQMfo/UTH6UIgx+j9RMfpQQDH6P1Ex+k/4Mfo/UTH6T7Ax+j9RMfpPaDH6P1AAE3fkAf36Uagx+j+gMfpR8"
    "DH6P6Ax+lI4Mfo/oDH6UoAx+j+gMfpSyDH6P6Ax+lMQMfo/oDH6U1gx+j+gMfpToDH6P6Ax+lPoMfo/oTH6U6Ax+j+hMfpTWDH6P"
    "6Ex+lMQMfo/oTH6Usgx+j+hMfpSgDH6P6Ex+lI4Mfo/oTH6UfAx+j+gABN6BAH9+lQwMfo/8DH6VHgx+j/wMfpUwDH6P/Ax+lUIM"
    "fo/8DH6VVAx+j/wMfpVmDH6P/Ax+lXgMfo/8DH6Vigx+j/wMfpWcDH6P/Ex+lYoMfo/8TH6VeAx+j/xMfpVmDH6P/Ex+lVQMfo/8"
    "TH6VQgx+j/xMfpUwDH6P/Ex+lR4Mfo/8AATfCQB/fpWuDH6QEAx+lcAMfpAQDH6V0gx+kBAMfpXkDH6QEAx+lfYMfpAQDH6WCAx+"
    "kBAMfpYaDH6QEAx+liwMfpAQDH6WPgx+kBBMfpYsDH6QEEx+lhoMfpAQTH6WCAx+kBBMfpX2DH6QEEx+leQMfpAQTH6V0gx+kBBM"
    "fpXADH6QEAAE35EAf36WUAx+kCQMfpZiDH6QJAx+lnQMfpAkDH6Whgx+kCQMfpaYDH6QJAx+lqoMfpAkDH6WvAx+kCQMfpbODH6Q"
    "JAx+luAMfpAkTH6Wzgx+kCRMfpa8DH6QJEx+lqoMfpAkTH6WmAx+kCRMfpaGDH6QJEx+lnQMfpAkTH6WYgx+kCQABOAZAH9+lvIM"
    "fpA4DH6XBAx+kDgMfpcWDH6QOAx+lygMfpA4DH6XOgx+kDgMfpdMDH6QOAx+l14MfpA4DH6XcAx+kDgMfpeCDH6QOEx+l3AMfpA4"
    "TH6XXgx+kDhMfpdMDH6QOEx+lzoMfpA4TH6XKAx+kDhMfpcWDH6QOEx+lwQMfpA4AATgoQB/fpeUDH6QTAx+l6YMfpBMDH6XuAx+"
    "kEwMfpfKDH6QTAx+l9wMfpBMDH6X7gx+kEwMfpgADH6QTAx+mBIMfpBMDH6YJAx+kExMfpgSDH6QTEx+mAAMfpBMTH6X7gx+kExM"
    "fpfcDH6QTEx+l8oMfpBMTH6XuAx+kExMfpemDH6QTAAE4SkAf36YNgx+kGAMfphIDH6QYAx+mFoMfpBgDH6YbAx+kGAMfph+DH6Q"
    "YAx+mJAMfpBgDH6Yogx+kGAMfpi0DH6QYAx+mMYMfpBgTH6YtAx+kGBMfpiiDH6QYEx+mJAMfpBgTH6Yfgx+kGBMfphsDH6QYEx+"
    "mFoMfpBgTH6YSAx+kGAABOGxAH9+mNgMfpB0DH6Y6gx+kHQMfpj8DH6QdAx+mQ4MfpB0DH6ZIAx+kHQMfpkyDH6QdAx+mUQMfpB0"
    "DH6ZVgx+kHQMfploDH6QdEx+mVYMfpB0TH6ZRAx+kHRMfpkyDH6QdEx+mSAMfpB0TH6ZDgx+kHRMfpj8DH6QdEx+mOoMfpB0AATi"
    "OQB/fpl6DH6QiAx+mYwMfpCIDH6Zngx+kIgMfpmwDH6QiAx+mcIMfpCIDH6Z1Ax+kIgMfpnmDH6QiAx+mfgMfpCIDH6aCgx+kIhM"
    "fpn4DH6QiEx+meYMfpCITH6Z1Ax+kIhMfpnCDH6QiEx+mbAMfpCITH6Zngx+kIhMfpmMDH6QiAAE4sEAf36aHAx+kJwMfpouDH6Q"
    "nAx+mkAMfpCcDH6aUgx+kJwMfppkDH6QnAx+mnYMfpCcDH6aiAx+kJwMfpqaDH6QnAx+mqwMfpCcTH6amgx+kJxMfpqIDH6QnEx+"
    "mnYMfpCcTH6aZAx+kJxMfppSDH6QnEx+mkAMfpCcTH6aLgx+kJwABONJAH9+mr4MfpCwDH6a0Ax+kLAMfpriDH6QsAx+mvQMfpCw"
    "DH6bBgx+kLAMfpsYDH6QsAx+myoMfpCwDH6bPAx+kLAMfptODH6QsEx+mzwMfpCwTH6bKgx+kLBMfpsYDH6QsEx+mwYMfpCwTH6a"
    "9Ax+kLBMfpriDH6QsEx+mtAMfpCwAATj0QB/fptgDH6QxAx+m3IMfpDEDH6bhAx+kMQMfpuWDH6QxAx+m6gMfpDEDH6bugx+kMQM"
    "fpvMDH6QxAx+m94MfpDEDH6b8Ax+kMRMfpveDH6QxEx+m8wMfpDETH6bugx+kMRMfpuoDH6QxEx+m5YMfpDETH6bhAx+kMRMfpty"
    "DH6QxAAE5FkAf36cAgx+kNgMfpwUDH6Q2Ax+nCYMfpDYDH6cOAx+kNgMfpxKDH6Q2Ax+nFwMfpDYDH6cbgx+kNgMfpyADH6Q2Ax+"
    "nJIMfpDYTH6cgAx+kNhMfpxuDH6Q2Ex+nFwMfpDYTH6cSgx+kNhMfpw4DH6Q2Ex+nCYMfpDYTH6cFAx+kNgABOThAH9+nKQMfpDs"
    "DH6ctgx+kOwMfpzIDH6Q7Ax+nNoMfpDsDH6c7Ax+kOwMfpz+DH6Q7Ax+nRAMfpDsDH6dIgx+kOwMfp00DH6Q7Ex+nSIMfpDsTH6d"
    "EAx+kOxMfpz+DH6Q7Ex+nOwMfpDsTH6c2gx+kOxMfpzIDH6Q7Ex+nLYMfpDsAATpkABwjH7YwIx+2NCMftmQjH7aIIx+23CMftzQ"
    "jH7d4Ix+3iCMft5gjH7ekIx+3sCMfsz0jH7eQIx+4yCMfvoQjH7M9Ix+4+CMfuSgjH7lYIx+3YCMft2wjH7cAIx+2RCMftqwjH7b"
    "QIx+2VCMftnQjH7dEAAE6jEAA38C4AAE6vAAZAbfBuAG4QbiDt8O4A7hDuIGzAbNBs4GzwbQBtEG0gbTBtQG1QbWBtcG2AbZBtoG"
    "2wbcBt0G3g7MDs4Ozw7QDtEO0g7TDtQO1Q7WDtcO2A7ZDtoO2w7cDt0HFAcVBxYHFwcYBxkABOthBD8L4AAAC+ABkAphQwEHCBrQ"
    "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"
    "AIx++SCMfvjwDA2CwAAFA7kAF37McIx++yAMfXAAjH75IIx++PAMDYKQAAUEeQAXfsxwjH77IAx9cACMfvkgjH748AwNgpAABQTd"
    "ABN/AcCMfu0gjH71YAx/AuAMfsusAAUFuQAvDaeEjH7QKAx+zCIMfXAAjH720MCwAASMftCQjH75IIx++PCMftC8AMBAwAwNmjAA"
    "BQaYACCMfvsgDH7L8Ax9cAAMfv86DA00sAACgAAMDbKAjH7QvAAFBzkAB31wAIx++4AABQdJAANT7eAABQdUAASMfviAAAUIjQAX"
    "fXAADH8HkAQAAAAMfhQcAAgAAAwGk3AABQltAAd9cAAMBpNwAAUJ6AAIjH768Ax9cAAABQrZABd9cAAMBpNwjH77gAABAACMfvY0"
    "jH7qQAAFC0EAB31wAAwOEyAABQuFAAN9cAAABQ+RABccMyhBxk5tDH8HkAQAAAAMfXAADH4UVAAFECUAD31wAAx/B5AEAAAADH4U"
    "HAAFENEAA31wAAAFEXEAA31wAAAFE8EAA31wAAAFFCkAA34UUAAFFIkAA34UUAAFFdEAC31wAAx+/9AMfsviAAUWYQADfhRQAAUW"
    "3QAPDc7+DH7LIAx9cAAMfsxwAAUXHQADfXAAAAUXWQADfXAAAAUXhQADfscIAAUXvQADfscIAAUYDQALfXAADH8HkAwGk3AABRhp"
    "AAt9cAAMfswCjH77IAAFGMEAB37McAx9cAAABRkVAAN9cAAABRlVAAN9cAAABRmEAASMfvsgAAUZtQADHDMoAAUZ7AAEjH7zEAAF"
    "IVEAf38BwAx+y6wMfwHSDH7LrAx/AeQMfsusDH8B9gx+y6wMfwIIDH7LrAx/AhoMfsusDH8CLAx+y6wMfwI+DH7LrAx/AlAMfsus"
    "DH8CYgx+y6wMfwJ0DH7LrAx/AoYMfsusDH8CmAx+y6wMfwKqDH7LrAx/ArwMfsusDH8Czgx+y6wABSHgABSMfuYgDH7LwAx+y6aM"
    "fuhQjH7ngAAFIf0AA37LoAAFIyAAIIx/P7AMfjQMDH4XCIx/WlCMf03QjH9L4Ix/S+AMfhcAAAUjpQAOfpFUDH6Pjox+3wCMfuIA"
    "BSO9AAN+j4QABStwAAQMfw1QAAUrgAAEDH8N0AAFK6AABAx/DeAABSvAAJgMfw3oDH4UUAx/DfoMfhRQDH8ODAx+FFAMfw4eDH4U"
    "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"
    "kYwMfhSqDH6RjAx+FLwMfpGMDH4Uzgx+kYwMfhTgDH6RjAx+FPIMfpGMDH4VBAx+kYwMfhUWDH6RjAx+FSgMfpGMAAWopQCHfhU6"
    "DH6RwAx+FUwMfpIEDH4VXgx+kkgMfhVwDH6SjAx+FYIMfpLQDH4VlAx+kxQMfhWmDH6TWAx+FbgMfpOcDH4Vygx+k+AMfhXcDH6U"
    "JAx+Fe4MfpRoDH4WAAx+lKwMfhYSDH6U8Ax+FiQMfpU0DH4WNgx+lXgMfhZIDH6VvAx+FloMfpYAAAWrdQD/fheUDH5akAx+F6YM"
    "flqQDH4XuAx+WpAMfhfKDH5akAx+F9wMflqQDH4X7gx+WpAMfhgADH5akAx+GBIMflqQDH4YJAx+WpAMfhg2DH5akAx+GEgMflqQ"
    "DH4YWgx+WpAMfhhsDH5akAx+GH4MflqQDH4YkAx+WpAMfhiiDH5akAx+GLQMflqQDH4Yxgx+WpAMfhjYDH5akAx+GOoMflqQDH4Y"
    "/Ax+WpAMfhkODH5akAx+GSAMflqQDH4ZMgx+WpAMfhlEDH5akAx+GVYMflqQDH4ZaAx+WpAMfhl6DH5akAx+GYwMflqQDH4Zngx+"
    "WpAMfhmwDH5akAx+GcIMflqQAAWxRQD/fht+DH6YNAx+G5AMfpg0DH4bogx+mDQMfhu0DH6YNAx+G8YMfpg0DH4b2Ax+mDQMfhvq"
    "DH6YNAx+G/wMfpg0DH4cDgx+mDQMfhwgDH6YNAx+HDIMfpg0DH4cRAx+mDQMfhxWDH6YNAx+HGgMfpg0DH4cegx+mDQMfhyMDH6Y"
    "NAx+HJ4Mfpg0TH4cjAx+mDRMfhx6DH6YNEx+HGgMfpg0TH4cVgx+mDRMfhxEDH6YNEx+HDIMfpg0TH4cIAx+mDRMfhwODH6YNEx+"
    "G/wMfpg0TH4b6gx+mDRMfhvYDH6YNEx+G8YMfpg0TH4btAx+mDRMfhuiDH6YNEx+G5AMfpg0AAWyTQEHfhywDH6YNAx+HMIMfpg0"
    "DH4c1Ax+mDQMfhzmDH6YNAx+HPgMfpg0DH4dCgx+mDQMfh0cDH6YNAx+HS4Mfpg0DH4dQAx+mDQMfh1SDH6YNAx+HWQMfpg0DH4d"
    "dgx+mDQMfh2IDH6YNAx+HZoMfpg0DH4drAx+mDQMfh2+DH6YNAx+HdAMfpg0TH4dvgx+mDRMfh2sDH6YNEx+HZoMfpg0TH4diAx+"
    "mDRMfh12DH6YNEx+HWQMfpg0TH4dUgx+mDRMfh1ADH6YNEx+HS4Mfpg0TH4dHAx+mDRMfh0KDH6YNEx+HPgMfpg0TH4c5gx+mDRM"
    "fhzUDH6YNEx+HMIMfpg0TH4csAx+mDQABbNdAD9+HeIMflqQDH4d9Ax+WpAMfh4GDH5akAx+HhgMflqQDH4eKgx+WpAMfh48DH5a"
    "kAx+Hk4MflqQDH4eYAx+WpAABbOlAP9+HnIMflqQDH4ehAx+WpAMfh6WDH5akAx+HqgMflqQDH4eugx+WpAMfh7MDH5akAx+Ht4M"
    "flqQDH4e8Ax+WpAMfh8CDH5akAx+HxQMflqQDH4fJgx+WpAMfh84DH5akAx+H0oMflqQDH4fXAx+WpAMfh9uDH5akAx+H4AMflqQ"
    "DH4fkgx+WpBMfh+ADH5akEx+H24MflqQTH4fXAx+WpBMfh9KDH5akEx+HzgMflqQTH4fJgx+WpBMfh8UDH5akEx+HwIMflqQTH4e"
    "8Ax+WpBMfh7eDH5akEx+HswMflqQTH4eugx+WpBMfh6oDH5akEx+HpYMflqQTH4ehAx+WpAABbXhAP9+IwwMflqQDH4jHgx+WpAM"
    "fiMwDH5akAx+I0IMflqQDH4jVAx+WpAMfiNmDH5akAx+I3gMflqQDH4jigx+WpAMfiOcDH5akAx+I64MflqQDH4jwAx+WpAMfiPS"
    "DH5akAx+I+QMflqQDH4j9gx+WpAMfiQIDH5akAx+JBoMflqQDH4kLAx+WpBMfiQaDH5akEx+JAgMflqQTH4j9gx+WpBMfiPkDH5a"
    "kEx+I9IMflqQTH4jwAx+WpBMfiOuDH5akEx+I5wMflqQTH4jigx+WpBMfiN4DH5akEx+I2YMflqQTH4jVAx+WpBMfiNCDH5akEx+"
    "IzAMflqQTH4jHgx+WpAABbc5AD9+JUgMfphIDH4lUgx+mEgMfiVcDH6YSAx+JWYMfphIDH4lcAx+mEgMfiV6DH6YSAx+JYQMfphI"
    "DH4ljgx+mEgABbihAH9+JeAMflqQDH4l8gx+WpAMfiYEDH5akAx+JhYMflqQDH4mKAx+WpAMfiY6DH5akAx+JkwMflqQDH4mXgx+"
    "WpAMfiZwDH5akAx+JoIMflqQDH4mlAx+WpAMfiamDH5akAx+JrgMflqQDH4mygx+WpAMfibcDH5akAx+Ju4MflqQAAW5KQB/fiXg"
    "DH5akEx+JfIMflqQTH4mBAx+WpBMfiYWDH5akEx+JigMflqQTH4mOgx+WpBMfiZMDH5akEx+Jl4MflqQTH4mcAx+WpBMfiaCDH5a"
    "kEx+JpQMflqQTH4mpgx+WpBMfia4DH5akEx+JsoMflqQTH4m3Ax+WpBMfibuDH5akAAFvaEAf34oEAx+mKAMfigiDH6bBAx+KDQM"
    "fptIDH4oRgx+m4wMfihYDH6b0Ax+KGoMfpwUDH4ofAx+nFgMfiiODH6cnAx+KKAMfpzgDH4osgx+nSQMfijEDH6daAx+KNYMfp2s"
    "DH4o6Ax+nfAMfij6DH6eJAx+KQwMfp5YDH4pHgx+nlgABb4pAH9+KTAMfpigDH4pQgx+mOQMfilUDH6ZKAx+KWYMfplsDH4peAx+"
    "mbAMfimKDH6Z9Ax+KZwMfpo4DH4prgx+mnwMfinADH6awAx+KdIMfpp8DH4p5Ax+mjgMfin2DH6Z9Ax+KggMfpmwDH4qGgx+mWwM"
    "fiosDH6ZKAx+Kj4MfpjkAAW+sQB/fipQDH5bNAx+KmIMfls0DH4qdAx+WzQMfiqGDH5bNAx+KpgMfls0DH4qqgx+WzQMfiq8DH5b"
    "NAx+Ks4Mfls0DH4q4Ax+WzQMfiryDH5bNAx+KwQMfls0DH4rFgx+WzQMfisoDH5bNAx+KzoMfls0DH4rTAx+WzQMfiteDH5bNAAF"
    "vzkAf34oEAx+mKBMfigiDH6bBEx+KDQMfptITH4oRgx+m4xMfihYDH6b0Ex+KGoMfpwUTH4ofAx+nFhMfiiODH6cnEx+KKAMfpzg"
    "TH4osgx+nSRMfijEDH6daEx+KNYMfp2sTH4o6Ax+nfBMfij6DH6eJEx+KQwMfp5YTH4pHgx+nlgABb/BAH9+KTAMfpigTH4pQgx+"
    "mORMfilUDH6ZKEx+KWYMfplsTH4peAx+mbBMfimKDH6Z9Ex+KZwMfpo4TH4prgx+mnxMfinADH6awEx+KdIMfpp8TH4p5Ax+mjhM"
    "fin2DH6Z9Ex+KggMfpmwTH4qGgx+mWxMfiosDH6ZKEx+Kj4MfpjkAAXASQB/fipQDH5bNEx+KmIMfls0TH4qdAx+WzRMfiqGDH5b"
    "NEx+KpgMfls0TH4qqgx+WzRMfiq8DH5bNEx+Ks4Mfls0TH4q4Ax+WzRMfiryDH5bNEx+KwQMfls0TH4rFgx+WzRMfisoDH5bNEx+"
    "KzoMfls0TH4rTAx+WzRMfiteDH5bNAAFwNEAP34rcAx+mGwMfiuCDH6YbAx+K5QMfphsDH4rpgx+mGwMfiu4DH6YbAx+K8oMfphs"
    "DH4r3Ax+mGwMfivuDH6YbAAFwRkAP34rcAx+mGxMfiuCDH6YbEx+K5QMfphsTH4rpgx+mGxMfiu4DH6YbEx+K8oMfphsTH4r3Ax+"
    "mGxMfivuDH6YbAAFwfEAP34vwAx+mCAMfi/SDH6YIAx+L+QMfpggDH4v9gx+mCAMfjAIDH6YIAx+MBoMfpggDH4wLAx+mCAMfjA+"
    "DH6YIAAFwjkAP34vwAx+mCBMfi/SDH6YIEx+L+QMfpggTH4v9gx+mCBMfjAIDH6YIEx+MBoMfpggTH4wLAx+mCBMfjA+DH6YIAAF"
    "wxEAP34w4Ax+lkQMfjDyDH6WRAx+MQQMfpZEDH4xFgx+lkQMfjEoDH6WRAx+MToMfpZEDH4xTAx+lkQMfjFeDH6WRAAFxa0B/34x"
    "uAx+lmgMfjHKDH6WaAx+MdwMfpZoDH4x7gx+lmgMfjIADH6WaAx+MhIMfpZoDH4yJAx+lmgMfjI2DH6WaAx+MkgMfpZoDH4yWgx+"
    "lmgMfjJsDH6WaAx+Mn4MfpZoDH4ykAx+lmgMfjKiDH6WaAx+MrQMfpZoDH4yxgx+lmgMfjLYDH6WaAx+MuoMfpZoDH4y/Ax+lmgM"
    "fjMODH6WaAx+MyAMfpZoDH4zMgx+lmgMfjNEDH6WaAx+M1YMfpZoDH4zaAx+lmgMfjN6DH6WaAx+M4wMfpZoDH4zngx+lmgMfjOw"
    "DH6WaAx+M8IMfpZoDH4z1Ax+lmgMfjPmDH6WaAx+M/gMfpZoTH4z5gx+lmhMfjPUDH6WaEx+M8IMfpZoTH4zsAx+lmhMfjOeDH6W"
    "aEx+M4wMfpZoTH4zegx+lmhMfjNoDH6WaEx+M1YMfpZoTH4zRAx+lmhMfjMyDH6WaEx+MyAMfpZoTH4zDgx+lmhMfjL8DH6WaEx+"
    "MuoMfpZoTH4y2Ax+lmhMfjLGDH6WaEx+MrQMfpZoTH4yogx+lmhMfjKQDH6WaEx+Mn4MfpZoTH4ybAx+lmhMfjJaDH6WaEx+MkgM"
    "fpZoTH4yNgx+lmhMfjIkDH6WaEx+MhIMfpZoTH4yAAx+lmhMfjHuDH6WaEx+MdwMfpZoTH4xygx+lmgABcw1Af9+NhQMfj6kDH42"
    "Jgx+PsgMfjY4DH4+7Ax+NkoMfj8QDH42XAx+PzQMfjZuDH4/WAx+NoAMfj98DH42kgx+P6AMfjakDH4/xAx+NrYMfj/oDH42yAx+"
    "QAwMfjbaDH5AMAx+NuwMfkBUDH42/gx+QHgMfjcQDH5AnAx+NyIMfkDADH43NAx+QOQMfjdGDH5BCAx+N1gMfkEsDH43agx+QVAM"
    "fjd8DH5BdAx+N44MfkGYDH43oAx+QbwMfjeyDH5B4Ax+N8QMfkIEDH431gx+QigMfjfoDH5CTAx+N/oMfkJwDH44DAx+QpQMfjge"
    "DH5CuAx+ODAMfkLcDH44Qgx+QwAMfjhUDH5DJAx+OGYMfkNIDH44eAx+Q2wMfjiKDH5DkAx+OJwMfkO0DH44rgx+Q9gMfjjADH5D"
    "/Ax+ONIMfkQgDH445Ax+REQMfjj2DH5EaAx+OQgMfkSMDH45Ggx+RLAMfjksDH5E1Ax+OT4MfkT4DH45UAx+RRwMfjliDH5FQAx+"
    "OXQMfkVkDH45hgx+RYgMfjmYDH5FrAx+OaoMfkXQDH45vAx+RfQMfjnODH5GGAx+OeAMfkY8DH458gx+RmAMfjoEDH5GhAx+OhYM"
    "fkaoDH46KAx+RswMfjo6DH5G8Ax+OkwMfkcUDH46Xgx+RzgMfjpwDH5HXAx+OoIMfkeAAAXOPQH/fjYUDH4+pEx+NiYMfj7ITH42"
    "OAx+PuxMfjZKDH4/EEx+NlwMfj80TH42bgx+P1hMfjaADH4/fEx+NpIMfj+gTH42pAx+P8RMfja2DH4/6Ex+NsgMfkAMTH422gx+"
    "QDBMfjbsDH5AVEx+Nv4MfkB4TH43EAx+QJxMfjciDH5AwEx+NzQMfkDkTH43Rgx+QQhMfjdYDH5BLEx+N2oMfkFQTH43fAx+QXRM"
    "fjeODH5BmEx+N6AMfkG8TH43sgx+QeBMfjfEDH5CBEx+N9YMfkIoTH436Ax+QkxMfjf6DH5CcEx+OAwMfkKUTH44Hgx+QrhMfjgw"
    "DH5C3Ex+OEIMfkMATH44VAx+QyRMfjhmDH5DSEx+OHgMfkNsTH44igx+Q5BMfjicDH5DtEx+OK4MfkPYTH44wAx+Q/xMfjjSDH5E"
    "IEx+OOQMfkRETH449gx+RGhMfjkIDH5EjEx+ORoMfkSwTH45LAx+RNRMfjk+DH5E+Ex+OVAMfkUcTH45Ygx+RUBMfjl0DH5FZEx+"
    "OYYMfkWITH45mAx+RaxMfjmqDH5F0Ex+ObwMfkX0TH45zgx+RhhMfjngDH5GPEx+OfIMfkZgTH46BAx+RoRMfjoWDH5GqEx+OigM"
    "fkbMTH46Ogx+RvBMfjpMDH5HFEx+Ol4Mfkc4TH46cAx+R1xMfjqCDH5HgAAF2ZUAP35HpAx+WpAMfkeuDH5akAx+R7gMflqQDH5H"
    "wgx+WpAMfkfMDH5akAx+R9YMflqQDH5H4Ax+WpAMfkfqDH5akAAF2d0AP35HpAx+WpBMfkeuDH5akEx+R7gMflqQTH5Hwgx+WpBM"
    "fkfMDH5akEx+R9YMflqQTH5H4Ax+WpBMfkfqDH5akAAF3HkB/35IhAx+lnwMfkiWDH6WfAx+SKgMfpZ8DH5Iugx+lnwMfkjMDH6W"
    "fAx+SN4MfpZ8DH5I8Ax+lnwMfkkCDH6WfAx+SRQMfpZ8DH5JJgx+lnwMfkk4DH6WfAx+SUoMfpZ8DH5JXAx+lnwMfkluDH6WfAx+"
    "SYAMfpZ8DH5Jkgx+lnwMfkmkDH6WfAx+SbYMfpZ8DH5JyAx+lnwMfknaDH6WfAx+SewMfpZ8DH5J/gx+lnwMfkoQDH6WfAx+SiIM"
    "fpZ8DH5KNAx+lnwMfkpGDH6WfAx+SlgMfpZ8DH5Kagx+lnwMfkp8DH6WfAx+So4MfpZ8DH5KoAx+lnwMfkqyDH6WfAx+SsQMfpZ8"
    "TH5Ksgx+lnxMfkqgDH6WfEx+So4MfpZ8TH5KfAx+lnxMfkpqDH6WfEx+SlgMfpZ8TH5KRgx+lnxMfko0DH6WfEx+SiIMfpZ8TH5K"
    "EAx+lnxMfkn+DH6WfEx+SewMfpZ8TH5J2gx+lnxMfknIDH6WfEx+SbYMfpZ8TH5JpAx+lnxMfkmSDH6WfEx+SYAMfpZ8TH5Jbgx+"
    "lnxMfklcDH6WfEx+SUoMfpZ8TH5JOAx+lnxMfkkmDH6WfEx+SRQMfpZ8TH5JAgx+lnxMfkjwDH6WfEx+SN4MfpZ8TH5IzAx+lnxM"
    "fki6DH6WfEx+SKgMfpZ8TH5Ilgx+lnwABd+hAH9+TOAMflqQDH5M8gx+WpAMfk0EDH5akAx+TRYMflqQDH5NKAx+WpAMfk06DH5a"
    "kAx+TUwMflqQDH5NXgx+WpAMfk1wDH5akAx+TYIMflqQDH5NlAx+WpAMfk2mDH5akAx+TbgMflqQDH5Nygx+WpAMfk3cDH5akAx+"
    "Te4MflqQAAXgKQB/fkzgDH5akEx+TPIMflqQTH5NBAx+WpBMfk0WDH5akEx+TSgMflqQTH5NOgx+WpBMfk1MDH5akEx+TV4MflqQ"
    "TH5NcAx+WpBMfk2CDH5akEx+TZQMflqQTH5Npgx+WpBMfk24DH5akEx+TcoMflqQTH5N3Ax+WpBMfk3uDH5akAAF4dEAf35PEAx+"
    "WpAMfk8iDH5akAx+TzQMflqQDH5PRgx+WpAMfk9YDH5akAx+T2oMflqQDH5PfAx+WpAMfk+ODH5akAx+T6AMflqQDH5Psgx+WpAM"
    "fk/EDH5akAx+T9YMflqQDH5P6Ax+WpAMfk/6DH5akAx+UAwMflqQDH5QHgx+WpAABePBAJ9+ULgMfpaQDH5Qygx+lqQMflDcDH6W"
    "uAx+UO4MfpbMDH5RAAx+luAMflESDH6W9Ax+USQMfpcIDH5RNgx+lxwMflFIDH6XMAx+UVoMfpdEDH5RbAx+l1gMflF+DH6XbAx+"
    "UZAMfpeADH5Rogx+l5QMflG0DH6XqAx+UcYMfpe8DH5R2Ax+l9AMflHqDH6X5Ax+UfwMfpf4DH5SDgx+mAwABeRpAJ9+ULgMfpaQ"
    "TH5Qygx+lqRMflDcDH6WuEx+UO4MfpbMTH5RAAx+luBMflESDH6W9Ex+USQMfpcITH5RNgx+lxxMflFIDH6XMEx+UVoMfpdETH5R"
    "bAx+l1hMflF+DH6XbEx+UZAMfpeATH5Rogx+l5RMflG0DH6XqEx+UcYMfpe8TH5R2Ax+l9BMflHqDH6X5Ex+UfwMfpf4TH5SDgx+"
    "mAwABed1AId+U3AMflqQDH5Tggx+WpAMflOUDH5akAx+U6YMflqQDH5TuAx+WpAMflPKDH5akAx+U9wMflqQDH5T7gx+WpAMflQA"
    "DH5akAx+VBIMflqQDH5UJAx+WpAMflQ2DH5akAx+VEgMflqQDH5UWgx+WpAMflRsDH5akAx+VH4MflqQDH5UkAx+WpAABegFAId+"
    "U3AMflqQTH5Tggx+WpBMflOUDH5akEx+U6YMflqQTH5TuAx+WpBMflPKDH5akEx+U9wMflqQTH5T7gx+WpBMflQADH5akEx+VBIM"
    "flqQTH5UJAx+WpBMflQ2DH5akEx+VEgMflqQTH5UWgx+WpBMflRsDH5akEx+VH4MflqQTH5UkAx+WpAABeiVAP9+VKIMflqQDH5U"
    "tAx+WpAMflTGDH5akAx+VNgMflqQDH5U6gx+WpAMflT8DH5akAx+VQ4MflqQDH5VIAx+WpAMflUyDH5akAx+VUQMflqQDH5VVgx+"
    "WpAMflVoDH5akAx+VXoMflqQDH5VjAx+WpAMflWeDH5akAx+VbAMflqQDH5Vwgx+WpBMflWwDH5akEx+VZ4MflqQTH5VjAx+WpBM"
    "flV6DH5akEx+VWgMflqQTH5VVgx+WpBMflVEDH5akEx+VTIMflqQTH5VIAx+WpBMflUODH5akEx+VPwMflqQTH5U6gx+WpBMflTY"
    "DH5akEx+VMYMflqQTH5UtAx+WpAABeq9AH9+V/wMflqQDH5YBgx+WpAMflgQDH5akAx+WBoMflqQDH5YJAx+WpAMflguDH5akAx+"
    "WDgMflqQDH5YQgx+WpAMflhMDH5akAx+WFYMflqQDH5YYAx+WpAMflhqDH5akAx+WHQMflqQDH5Yfgx+WpAMfliIDH5akAx+WJIM"
    "flqQAAXrYQBvf4PwDH+EAAx/hMAMf4VQDH+GoAx/iAAMf4kQDH+JUAx/iZAMf4nADH+J8Ix++6QMf4lwDH+ZMIx/CuCMfvukDH+Z"
    "8Ax/mrAMf5twDH+IsAx/iOAMf4cwDH+EQAx/heAMf4ZwDH+EgAx/hQAMf4hAAAXsdQADfmMkAAXshQADfmUsAAXslQADfmc0AAXs"
    "pQADfmk8AAXstQADfmtEAAXuhQADfxBYAAXuvQADfxBYAAX0xQH/fl0oDH5tTAx+XToMfm2ADH5dTAx+bbQMfl1eDH5t6Ax+XXAM"
    "fm4cDH5dggx+blAMfl2UDH5uhAx+XaYMfm64DH5duAx+buwMfl3KDH5vIAx+XdwMfm9UDH5d7gx+b4gMfl4ADH5vvAx+XhIMfm/w"
    "DH5eJAx+cCQMfl42DH5wWAx+XkgMfnCMjH5eNgx+cFiMfl4kDH5wJIx+XhIMfm/wjH5eAAx+b7yMfl3uDH5viIx+XdwMfm9UjH5d"
    "ygx+byCMfl24DH5u7Ix+XaYMfm64jH5dlAx+boSMfl2CDH5uUIx+XXAMfm4cjH5dXgx+beiMfl1MDH5ttIx+XToMfm2AzH5dKAx+"
    "bUzMfl06DH5tgMx+XUwMfm20zH5dXgx+bejMfl1wDH5uHMx+XYIMfm5QzH5dlAx+boTMfl2mDH5uuMx+XbgMfm7szH5dygx+byDM"
    "fl3cDH5vVMx+Xe4Mfm+IzH5eAAx+b7zMfl4SDH5v8Mx+XiQMfnAkzH5eNgx+cFjMfl5IDH5wjEx+XjYMfnBYTH5eJAx+cCRMfl4S"
    "DH5v8Ex+XgAMfm+8TH5d7gx+b4hMfl3cDH5vVEx+XcoMfm8gTH5duAx+buxMfl2mDH5uuEx+XZQMfm6ETH5dggx+blBMfl1wDH5u"
    "HEx+XV4Mfm3oTH5dTAx+bbRMfl06DH5tgAAF9s0B/35eWgx+bUwMfl5sDH5tgAx+Xn4Mfm20DH5ekAx+begMfl6iDH5uHAx+XrQM"
    "fm5QDH5exgx+boQMfl7YDH5uuAx+XuoMfm7sDH5e/Ax+byAMfl8ODH5vVAx+XyAMfm+IDH5fMgx+b7wMfl9EDH5v8Ax+X1YMfnAk"
    "DH5faAx+cFgMfl96DH5wjIx+X2gMfnBYjH5fVgx+cCSMfl9EDH5v8Ix+XzIMfm+8jH5fIAx+b4iMfl8ODH5vVIx+XvwMfm8gjH5e"
    "6gx+buyMfl7YDH5uuIx+XsYMfm6EjH5etAx+blCMfl6iDH5uHIx+XpAMfm3ojH5efgx+bbSMfl5sDH5tgMx+XloMfm1MzH5ebAx+"
    "bYDMfl5+DH5ttMx+XpAMfm3ozH5eogx+bhzMfl60DH5uUMx+XsYMfm6EzH5e2Ax+brjMfl7qDH5u7Mx+XvwMfm8gzH5fDgx+b1TM"
    "fl8gDH5viMx+XzIMfm+8zH5fRAx+b/DMfl9WDH5wJMx+X2gMfnBYzH5fegx+cIxMfl9oDH5wWEx+X1YMfnAkTH5fRAx+b/BMfl8y"
    "DH5vvEx+XyAMfm+ITH5fDgx+b1RMfl78DH5vIEx+XuoMfm7sTH5e2Ax+brhMfl7GDH5uhEx+XrQMfm5QTH5eogx+bhxMfl6QDH5t"
    "6Ex+Xn4Mfm20TH5ebAx+bYAABfjVAf9+X4wMfm1MDH5fngx+bYAMfl+wDH5ttAx+X8IMfm3oDH5f1Ax+bhwMfl/mDH5uUAx+X/gM"
    "fm6EDH5gCgx+brgMfmAcDH5u7Ax+YC4Mfm8gDH5gQAx+b1QMfmBSDH5viAx+YGQMfm+8DH5gdgx+b/AMfmCIDH5wJAx+YJoMfnBY"
    "DH5grAx+cIyMfmCaDH5wWIx+YIgMfnAkjH5gdgx+b/CMfmBkDH5vvIx+YFIMfm+IjH5gQAx+b1SMfmAuDH5vIIx+YBwMfm7sjH5g"
    "Cgx+briMfl/4DH5uhIx+X+YMfm5QjH5f1Ax+bhyMfl/CDH5t6Ix+X7AMfm20jH5fngx+bYDMfl+MDH5tTMx+X54Mfm2AzH5fsAx+"
    "bbTMfl/CDH5t6Mx+X9QMfm4czH5f5gx+blDMfl/4DH5uhMx+YAoMfm64zH5gHAx+buzMfmAuDH5vIMx+YEAMfm9UzH5gUgx+b4jM"
    "fmBkDH5vvMx+YHYMfm/wzH5giAx+cCTMfmCaDH5wWMx+YKwMfnCMTH5gmgx+cFhMfmCIDH5wJEx+YHYMfm/wTH5gZAx+b7xMfmBS"
    "DH5viEx+YEAMfm9UTH5gLgx+byBMfmAcDH5u7Ex+YAoMfm64TH5f+Ax+boRMfl/mDH5uUEx+X9QMfm4cTH5fwgx+behMfl+wDH5t"
    "tEx+X54Mfm2AAAX63QH/fmC+DH5tTAx+YNAMfm2ADH5g4gx+bbQMfmD0DH5t6Ax+YQYMfm4cDH5hGAx+blAMfmEqDH5uhAx+YTwM"
    "fm64DH5hTgx+buwMfmFgDH5vIAx+YXIMfm9UDH5hhAx+b4gMfmGWDH5vvAx+YagMfm/wDH5hugx+cCQMfmHMDH5wWAx+Yd4MfnCM"
    "jH5hzAx+cFiMfmG6DH5wJIx+YagMfm/wjH5hlgx+b7yMfmGEDH5viIx+YXIMfm9UjH5hYAx+byCMfmFODH5u7Ix+YTwMfm64jH5h"
    "Kgx+boSMfmEYDH5uUIx+YQYMfm4cjH5g9Ax+beiMfmDiDH5ttIx+YNAMfm2AzH5gvgx+bUzMfmDQDH5tgMx+YOIMfm20zH5g9Ax+"
    "bejMfmEGDH5uHMx+YRgMfm5QzH5hKgx+boTMfmE8DH5uuMx+YU4Mfm7szH5hYAx+byDMfmFyDH5vVMx+YYQMfm+IzH5hlgx+b7zM"
    "fmGoDH5v8Mx+YboMfnAkzH5hzAx+cFjMfmHeDH5wjEx+YcwMfnBYTH5hugx+cCRMfmGoDH5v8Ex+YZYMfm+8TH5hhAx+b4hMfmFy"
    "DH5vVEx+YWAMfm8gTH5hTgx+buxMfmE8DH5uuEx+YSoMfm6ETH5hGAx+blBMfmEGDH5uHEx+YPQMfm3oTH5g4gx+bbRMfmDQDH5t"
    "gAAF/OUB/35h8Ax+bUwMfmICDH5tgAx+YhQMfm20DH5iJgx+begMfmI4DH5uHAx+YkoMfm5QDH5iXAx+boQMfmJuDH5uuAx+YoAM"
    "fm7sDH5ikgx+byAMfmKkDH5vVAx+YrYMfm+IDH5iyAx+b7wMfmLaDH5v8Ax+YuwMfnAkDH5i/gx+cFgMfmMQDH5wjIx+Yv4MfnBY"
    "jH5i7Ax+cCSMfmLaDH5v8Ix+YsgMfm+8jH5itgx+b4iMfmKkDH5vVIx+YpIMfm8gjH5igAx+buyMfmJuDH5uuIx+YlwMfm6EjH5i"
    "Sgx+blCMfmI4DH5uHIx+YiYMfm3ojH5iFAx+bbSMfmICDH5tgMx+YfAMfm1MzH5iAgx+bYDMfmIUDH5ttMx+YiYMfm3ozH5iOAx+"
    "bhzMfmJKDH5uUMx+YlwMfm6EzH5ibgx+brjMfmKADH5u7Mx+YpIMfm8gzH5ipAx+b1TMfmK2DH5viMx+YsgMfm+8zH5i2gx+b/DM"
    "fmLsDH5wJMx+Yv4MfnBYzH5jEAx+cIxMfmL+DH5wWEx+YuwMfnAkTH5i2gx+b/BMfmLIDH5vvEx+YrYMfm+ITH5ipAx+b1RMfmKS"
    "DH5vIEx+YoAMfm7sTH5ibgx+brhMfmJcDH5uhEx+YkoMfm5QTH5iOAx+bhxMfmImDH5t6Ex+YhQMfm20TH5iAgx+bYAABhNVAAN+"
    "xTgABhNlAAN+yoAABhN1AAN+z8gABhOFAAN+0NAABhOVAAN+0dgABhXVAB8Np4SMfv+wDH1wAAx+2RIMfoIIwAABAIx/HrCMfwAY"
    "AAYWNQADfXAAAAYX9AAcjH8JoAx9cACMfyGADH6CjIx/G0CMfyKgDH5c8AAGGBkAEn5cwIx/ItAMfoKEjH8GtIx/CwAGGiwAGIx/"
    "IYCMfv+wDH7ZEuCwAACMfx6wjH8AGAAGGlEAK31wACAAAACMfxtwjH8ARP9///+MfxtAjH8ioIx/ItAMflzwDH5cwIx/BuAABhsk"
    "ACCMfxtADH1wAIx/ItCMfwbEDH5c8AAgAAAMflzAjH8KQAAGHC0AT37EqIx/FfAAAIAFjH8dMAx+xTgMfoFYDH7FgAx/nkCMfx2Q"
    "AACAAQx+yoAMfoFsDH7OiAAAgAIMfs/IDH6BgAx+0NAMfn7YDH7R2Ax+gBgABh3pADd++UCMfxXwDH7b9Ix/GcAMfubADH737Ax+"
    "79KMfxfwDH+foAx+9jQMfqvgDH75YAx+XPAMflzAAAYftQAffXAAjH8hgAx+XPAMflzA/2AAAIx/CzAAuAAADFPt4AAGH9wAB4x/"
    "G3CMfxsABiCwACyMfxtAjH8hgAx/naAMfXAAIAAAAIx/G3CMfwBEDH5bUAx+1ugABAAAjH8FfAAGIekAJw2nhIx+/7AMftkSDH1w"
    "AMCwAQSMfx6wjH8AGAx+XPAMflzAjH8ARAAGIjkAB31wAIx/AgwABiKJAAt9cAAMfoMijH8i0AAGMC0BN36YoAx+mwQMfptIDH6b"
    "jAx+m9AMfpwUDH6cWAx+nJwMfpzgDH6dJAx+nWgMfp2sDH6d8Ax+niQMfp5YDH6eWAx+mKAMfpjkDH6ZKAx+mWwMfpmwDH6Z9Ax+"
    "mjgMfpp8DH6awAx+mnwMfpo4DH6Z9Ax+mbAMfplsDH6ZKAx+mOQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQMfls0DH5bNAx+WzQM"
    "fls0DH5bNAx+WzQMfls0DH5bNAx+WzQMfls0DH4a3Ax+mDQMfhruDH6YNAx+GwAMfpg0DH4bEgx+mDQMfhskDH6YNAx+GzYMfpg0"
    "DH4bSAx+mDQMfhtaDH6YNAx+G2wMfpg0DH4bWgx+mDQMfhtIDH6YNAx+GzYMfpg0DH4bJAx+mDQMfhsSDH6YNAx+GwAMfpg0AAY1"
    "WQADfhZsAAY1aQADfha0AAY1eQADfhcEAAY1iQADfp9MAAY1mQADfh+kAAY1qQADfiCsAAY1uQADfiG8AAY1yQADfiIEAAY12QAD"
    "fiRAAAY16QADfhnUAAY1+QADfkf0AAY2CQADfkg8AAY2GQADficAAAY2KQADfieIAAY2OQADfiWYAAY2SQADfiyIAAY2WQADfiwA"
    "AAY2aQADfi0QAAY2eQADfi8wAAY2iQADfi4gAAY2mQADfi2YAAY2qQADfi6oAAY2uQADfi94AAY2yQADfjBQAAY22QADfjCYAAY2"
    "6QADfjFwAAY2+QADfjQMAAY3CQADfkrYAAY3GQADfjqUAAY3KQADfjycAAY3OQADfk4AAAY3SQADfk6IAAY3WQADflIgAAY3aQAD"
    "flLIAAY3eQADflAwAAY3iQADflXUAAY3mQADflZkAAY3qQADflb0AAY3uQADflkcAAZW2QA/fsSoDH6BWAx+xLoMfoFYDH7EzAx+"
    "gVgMfsTeDH6BWAx+xPAMfoFYDH7FAgx+gVgMfsUUDH6BWAx+xSYMfoFYAAZcIQP/fsWADH6BbAx+xYoMfoFsDH7FlAx+gWwMfsWe"
    "DH6BbAx+xagMfoFsDH7Fsgx+gWwMfsW8DH6BbAx+xcYMfoFsDH7F0Ax+gWwMfsXaDH6BbAx+xeQMfoFsDH7F7gx+gWwMfsX4DH6B"
    "bAx+xgIMfoFsDH7GDAx+gWwMfsYWDH6BbAx+xiAMfoFsDH7GKgx+gWwMfsY0DH6BbAx+xj4MfoFsDH7GSAx+gWwMfsZSDH6BbAx+"
    "xlwMfoFsDH7GZgx+gWwMfsZwDH6BbAx+xnoMfoFsDH7GhAx+gWwMfsaODH6BbAx+xpgMfoFsDH7Gogx+gWwMfsasDH6BbAx+xrYM"
    "foFsDH7GwAx+gWwMfsbKDH6BbAx+xtQMfoFsDH7G3gx+gWwMfsboDH6BbAx+xvIMfoFsDH7G/Ax+gWwMfscGDH6BbAx+xxAMfoFs"
    "DH7HGgx+gWwMfsckDH6BbAx+xy4MfoFsDH7HOAx+gWwMfsdCDH6BbAx+x0wMfoFsDH7HVgx+gWwMfsdgDH6BbAx+x2oMfoFsDH7H"
    "dAx+gWwMfsd+DH6BbAx+x4gMfoFsDH7Hkgx+gWwMfsecDH6BbAx+x6YMfoFsDH7HsAx+gWwMfse6DH6BbAx+x8QMfoFsDH7Hzgx+"
    "gWwMfsfYDH6BbAx+x+IMfoFsDH7H7Ax+gWwMfsf2DH6BbAx+yAAMfoFsDH7ICgx+gWwMfsgUDH6BbAx+yB4MfoFsDH7IKAx+gWwM"
    "fsgyDH6BbAx+yDwMfoFsDH7IRgx+gWwMfshQDH6BbAx+yFoMfoFsDH7IZAx+gWwMfshuDH6BbAx+yHgMfoFsDH7Iggx+gWwMfsiM"
    "DH6BbAx+yJYMfoFsDH7IoAx+gWwMfsiqDH6BbAx+yLQMfoFsDH7Ivgx+gWwMfsjIDH6BbAx+yNIMfoFsDH7I3Ax+gWwMfsjmDH6B"
    "bAx+yPAMfoFsDH7I+gx+gWwMfskEDH6BbAx+yQ4MfoFsDH7JGAx+gWwMfskiDH6BbAx+ySwMfoFsDH7JNgx+gWwMfslADH6BbAx+"
    "yUoMfoFsDH7JVAx+gWwMfsleDH6BbAx+yWgMfoFsDH7Jcgx+gWwMfsl8DH6BbAx+yYYMfoFsDH7JkAx+gWwMfsmaDH6BbAx+yaQM"
    "foFsDH7Jrgx+gWwMfsm4DH6BbAx+ycIMfoFsDH7JzAx+gWwMfsnWDH6BbAx+yeAMfoFsDH7J6gx+gWwMfsn0DH6BbAx+yf4MfoFs"
    "DH7KCAx+gWwMfsoSDH6BbAx+yhwMfoFsDH7KJgx+gWwMfsowDH6BbAx+yjoMfoFsDH7KRAx+gWwMfspODH6BbAx+ylgMfoFsDH7K"
    "Ygx+gWwMfspsDH6BbAx+ynYMfoFsAAZhaQD/fs6IDH6BgAx+zpIMfoGADH7OnAx+gYAMfs6mDH6BgAx+zrAMfoGADH7Ougx+gYAM"
    "fs7EDH6BgAx+zs4MfoGADH7O2Ax+gYAMfs7iDH6BgAx+zuwMfoGADH7O9gx+gYAMfs8ADH6BgAx+zwoMfoGADH7PFAx+gYAMfs8e"
    "DH6BgAx+zygMfoGADH7PMgx+gYAMfs88DH6BgAx+z0YMfoGADH7PUAx+gYAMfs9aDH6BgAx+z2QMfoGADH7Pbgx+gYAMfs94DH6B"
    "gAx+z4IMfoGADH7PjAx+gYAMfs+WDH6BgAx+z6AMfoGADH7Pqgx+gYAMfs+0DH6BgAx+z74MfoGAAAZicQD/fn7YDH5akAx+fuIM"
    "flqQDH5+7Ax+WpAMfn72DH5akAx+fwAMflqQDH5/Cgx+WpAMfn8UDH5akAx+fx4MflqQDH5/KAx+WpAMfn8yDH5akAx+fzwMflqQ"
    "DH5/Rgx+WpAMfn9QDH5akAx+f1oMflqQDH5/ZAx+WpAMfn9uDH5akAx+f3gMflqQDH5/ggx+WpAMfn+MDH5akAx+f5YMflqQDH5/"
    "oAx+WpAMfn+qDH5akAx+f7QMflqQDH5/vgx+WpAMfn/IDH5akAx+f9IMflqQDH5/3Ax+WpAMfn/mDH5akAx+f/AMflqQDH5/+gx+"
    "WpAMfoAEDH5akAx+gA4MflqQAAZjeQD/foAYDH5akAx+gCIMflqQDH6ALAx+WpAMfoA2DH5akAx+gEAMflqQDH6ASgx+WpAMfoBU"
    "DH5akAx+gF4MflqQDH6AaAx+WpAMfoByDH5akAx+gHwMflqQDH6Ahgx+WpAMfoCQDH5akAx+gJoMflqQDH6ApAx+WpAMfoCuDH5a"
    "kAx+gLgMflqQDH6Awgx+WpAMfoDMDH5akAx+gNYMflqQDH6A4Ax+WpAMfoDqDH5akAx+gPQMflqQDH6A/gx+WpAMfoEIDH5akAx+"
    "gRIMflqQDH6BHAx+WpAMfoEmDH5akAx+gTAMflqQDH6BOgx+WpAMfoFEDH5akAx+gU4MflqQAAZsnQAXfXAADH8qEAQAAAAMflpc"
    "AAgAAAwGk3AABm19AAd9cAAMBpNwAAZ4YQB/ftv0DH737Ax+3AYMfvfsDH7cGAx+9+wMftwqDH737Ax+3DwMfvfsDH7cTgx+9+wM"
    "ftxgDH737Ax+3HIMfvfsDH7chAx+9+xMftxyDH737Ex+3GAMfvfsTH7cTgx+9+xMftw8DH737Ex+3CoMfvfsTH7cGAx+9+xMftwG"
    "DH737AAGeOkAf37clgx++AAMftyoDH74AAx+3LoMfvgADH7czAx++AAMftzeDH74AAx+3PAMfvgADH7dAgx++AAMft0UDH74AAx+"
    "3SYMfvgATH7dFAx++ABMft0CDH74AEx+3PAMfvgATH7c3gx++ABMftzMDH74AEx+3LoMfvgATH7cqAx++AAABnlxAH9+3TgMfvgU"
    "DH7dSgx++BQMft1cDH74FAx+3W4MfvgUDH7dgAx++BQMft2SDH74FAx+3aQMfvgUDH7dtgx++BQMft3IDH74FEx+3bYMfvgUTH7d"
    "pAx++BRMft2SDH74FEx+3YAMfvgUTH7dbgx++BRMft1cDH74FEx+3UoMfvgUAAZ5+QB/ft3aDH74KAx+3ewMfvgoDH7d/gx++CgM"
    "ft4QDH74KAx+3iIMfvgoDH7eNAx++CgMft5GDH74KAx+3lgMfvgoDH7eagx++ChMft5YDH74KEx+3kYMfvgoTH7eNAx++ChMft4i"
    "DH74KEx+3hAMfvgoTH7d/gx++ChMft3sDH74KAAGeoEAf37efAx++DwMft6ODH74PAx+3qAMfvg8DH7esgx++DwMft7EDH74PAx+"
    "3tYMfvg8DH7e6Ax++DwMft76DH74PAx+3wwMfvg8TH7e+gx++DxMft7oDH74PEx+3tYMfvg8TH7exAx++DxMft6yDH74PEx+3qAM"
    "fvg8TH7ejgx++DwABnsJAH9+3x4MfvhQDH7fMAx++FAMft9CDH74UAx+31QMfvhQDH7fZgx++FAMft94DH74UAx+34oMfvhQDH7f"
    "nAx++FAMft+uDH74UEx+35wMfvhQTH7figx++FBMft94DH74UEx+32YMfvhQTH7fVAx++FBMft9CDH74UEx+3zAMfvhQAAZ7kQB/"
    "ft/ADH74ZAx+39IMfvhkDH7f5Ax++GQMft/2DH74ZAx+4AgMfvhkDH7gGgx++GQMfuAsDH74ZAx+4D4MfvhkDH7gUAx++GRMfuA+"
    "DH74ZEx+4CwMfvhkTH7gGgx++GRMfuAIDH74ZEx+3/YMfvhkTH7f5Ax++GRMft/SDH74ZAAGfBkAf37gYgx++HgMfuB0DH74eAx+"
    "4IYMfvh4DH7gmAx++HgMfuCqDH74eAx+4LwMfvh4DH7gzgx++HgMfuDgDH74eAx+4PIMfvh4TH7g4Ax++HhMfuDODH74eEx+4LwM"
    "fvh4TH7gqgx++HhMfuCYDH74eEx+4IYMfvh4TH7gdAx++HgABnyhAH9+4QQMfviMDH7hFgx++IwMfuEoDH74jAx+4ToMfviMDH7h"
    "TAx++IwMfuFeDH74jAx+4XAMfviMDH7hggx++IwMfuGUDH74jEx+4YIMfviMTH7hcAx++IxMfuFeDH74jEx+4UwMfviMTH7hOgx+"
    "+IxMfuEoDH74jEx+4RYMfviMAAZ9KQB/fuGmDH74oAx+4bgMfvigDH7hygx++KAMfuHcDH74oAx+4e4MfvigDH7iAAx++KAMfuIS"
    "DH74oAx+4iQMfvigDH7iNgx++KBMfuIkDH74oEx+4hIMfvigTH7iAAx++KBMfuHuDH74oEx+4dwMfvigTH7hygx++KBMfuG4DH74"
    "oAAGfbEAf37iSAx++LQMfuJaDH74tAx+4mwMfvi0DH7ifgx++LQMfuKQDH74tAx+4qIMfvi0DH7itAx++LQMfuLGDH74tAx+4tgM"
    "fvi0TH7ixgx++LRMfuK0DH74tEx+4qIMfvi0TH7ikAx++LRMfuJ+DH74tEx+4mwMfvi0TH7iWgx++LQABn45AH9+4uoMfvjIDH7i"
    "/Ax++MgMfuMODH74yAx+4yAMfvjIDH7jMgx++MgMfuNEDH74yAx+41YMfvjIDH7jaAx++MgMfuN6DH74yEx+42gMfvjITH7jVgx+"
    "+MhMfuNEDH74yEx+4zIMfvjITH7jIAx++MhMfuMODH74yEx+4vwMfvjIAAZ+wQB/fuOMDH743Ax+454MfvjcDH7jsAx++NwMfuPC"
    "DH743Ax+49QMfvjcDH7j5gx++NwMfuP4DH743Ax+5AoMfvjcDH7kHAx++NxMfuQKDH743Ex+4/gMfvjcTH7j5gx++NxMfuPUDH74"
    "3Ex+48IMfvjcTH7jsAx++NxMfuOeDH743AAGf0kAf37kLgx++PAMfuRADH748Ax+5FIMfvjwDH7kZAx++PAMfuR2DH748Ax+5IgM"
    "fvjwDH7kmgx++PAMfuSsDH748Ax+5L4MfvjwTH7krAx++PBMfuSaDH748Ex+5IgMfvjwTH7kdgx++PBMfuRkDH748Ex+5FIMfvjw"
    "TH7kQAx++PAABn/RAH9+5NAMfvkEDH7k4gx++QQMfuT0DH75BAx+5QYMfvkEDH7lGAx++QQMfuUqDH75BAx+5TwMfvkEDH7lTgx+"
    "+QQMfuVgDH75BEx+5U4MfvkETH7lPAx++QRMfuUqDH75BEx+5RgMfvkETH7lBgx++QRMfuT0DH75BEx+5OIMfvkEAAaAWQB/fuVy"
    "DH75GAx+5YQMfvkYDH7llgx++RgMfuWoDH75GAx+5boMfvkYDH7lzAx++RgMfuXeDH75GAx+5fAMfvkYDH7mAgx++RhMfuXwDH75"
    "GEx+5d4MfvkYTH7lzAx++RhMfuW6DH75GEx+5agMfvkYTH7llgx++RhMfuWEDH75GAAGgOEAf37mFAx++SwMfuYmDH75LAx+5jgM"
    "fvksDH7mSgx++SwMfuZcDH75LAx+5m4MfvksDH7mgAx++SwMfuaSDH75LAx+5qQMfvksTH7mkgx++SxMfuaADH75LEx+5m4Mfvks"
    "TH7mXAx++SxMfuZKDH75LEx+5jgMfvksTH7mJgx++SwABofVAX9+79IMfqvgDH7v9Ax+rGQMfvAWDH6s6Ax+8DgMfq1sDH7wWgx+"
    "rfAMfvB8DH6udAx+8J4Mfq74DH7wwAx+r3wMfvDiDH6wAAx+8QQMfrCEDH7xJgx+sQgMfvFIDH6xjAx+8WoMfrIQDH7xjAx+spQM"
    "fvGuDH6zGAx+8dAMfrOcDH7x8gx+tCAMfvIUDH60pAx+8jYMfrUoDH7yWAx+tawMfvJ6DH62MAx+8pwMfra0DH7yvgx+tzgMfvLg"
    "DH63vAx+8wIMfrhADH7zJAx+uMQMfvNGDH65SAx+82gMfrnMDH7zigx+ulAMfvOsDH661Ax+884MfrtYDH7z8Ax+u9wMfvQSDH68"
    "YAx+9DQMfrzkDH70Vgx+vWgMfvR4DH697Ax+9JoMfr5wDH70vAx+vvQMfvTeDH6/eAx+9QAMfr/8DH71Igx+wIAMfvVEDH7BBAx+"
    "9WYMfsGIDH71iAx+wgwMfvWqDH7CkAx+9cwMfsMUDH717gx+w5gMfvYQDH7EHAAGizUAA37mwAAGi0UAA37nSAAGi1UAA37n0AAG"
    "i2UAA37oWAAGi3UAA37o4AAGi4UAA37paAAGi5UAA37p8AAGi6UAA37qeAAGi7UAA37rAAAGi8UAA37riAAGi9UAA37sEAAGi+UA"
    "A37smAAGi/UAA37tIAAGjAUAA37tqAAGjBUAA37uMAAGjCUAA37uuAAGjDUAA37vQAAGjEUAA372NAAGjHAAwgbjBuQG5QbmBucG"
    "6AbpBuoG6wbsBu0G7gbvBvAG8QbyBvMG9Ab1BvYG9wb4BvkG+gb7BvwG/Qb+Bv8HAAcBBwIG4gcDBwgHBAcFBwYHBwcJBwoHCwcQ"
    "BwwHDQcOBw8HEQcSBxMG3wbgBuEHFAcVBxYHFwcYBxkO4w7kDuUO5g7nDugO6Q7qDusO7A7tDu4O7w7wDvEO8g7zDvQO9Q72DvcO"
    "+A75DvoO+w78Dv0O/g7/DwAPAQ8CDwcPDw7fDuAO4Q7iAAaNQQUvC+AAAAvgAZAKYUMBBwga0AQ4DJAFAQcJGtADAAs5DADMAMgM"
    "fXAADEt8nGCSKAJhg3FEYpNyRGAhIQHRDzGskBoCnGMQISAyOJAWA4wzLAg00QvSC+MCYBIiAlAXEgZQGBIHkAYxDJAFQxCP9DIM"
    "AAsACQJMArgAqACwDH4JAAxRCygMfyoQUIAZAFCCGQNQgxkEUIgZB1CHGQhQixkLUIwZDFCNGQ1QjhkOUI8ZD1CKGQlQgYgEiwZQ"
    "gnAnGQNQiiAIiQAZCVCBiBmLBlCCcCwZA1CKIAiJABkJUIGIGosGUIJwMRkDUIogCIkAGQlQgYgriwZQgnA2GQNQiiAIiQAZCWGD"
    "cUBik3JAYBIiAoUScgQiAZASAYxx1mEeQRGJAdEKYRCQCwkUkAoBjZAJCRWQCAGMkAcJFAALAAkAxADAAJoAkgCwAKgACQxRXBgA"
    "CwAJ0TagAQAJ0TYvhi+WL6ZPImpDLxa/TgAJv14ACb/uAAnQLUALAAm0iQAJYfZQgYgEiwjQIDEAiQLRIKAnAAnRHqAkAAlQgYgZ"
    "iwjQGjEAiQLRHKAbAAnRGqAYAAlQgYgaiwjQFDEAiQLRGKAPAAnRFqAMAAlQgYgriwjQDjEAiQLRFKADAAnREqAAAAlBC2SjkAwB"
    "jNIGMqwiEL9LAAmwgwAJTyZq9mn2AAto9gCwAAkMfgkADH9L4Ax/l2CMfyIADH6EYIx/HjAMfoRgjH8eMAx+jIAMfpBwDH4KGAx/"
    "S+AMfz0wTyLQB0ALAAnQBkALAAnQBkALAAnQBUALAAlPJgALAAkMfzCADH+UYAx+ibAMforgL4Yvli+mL7ZPItAXQAvkVSAIiSLR"
    "G+AkIQHRG2AR0RshAdAUQAsACdATQAsACdATQAsACdASQAsACb9VAAnQFEALAAkgCIkIsCQACdEH4AAhAtEHIQKgAeAB4ABPJmv2"
    "avZp9gALaPYMBsBADFEJDIx/ANAMfzCADH+UYAx+ibAMforgDH7ZAAxIUZYMfoMiDH87MC+GL5Yvpi+2TyLRPmoSKqiJYeAAIQLb"
    "PGSyvndksuBVGQJQghkDUIMZBFCBiASLBlCCcCcZA1CKIAiJABkJUIGIGYsGUIJwLBkDUIogCIkAGQlQgYgaiwZQgnAxGQNQiiAI"
    "iQAZCVCBiCuLBlCCcDYZA1CKIAiJABkJ0CRAC2SyUIGIBIsB0BsZClCBiBmLAdAZGQpQgYgaiwHQGBkKUIGIK4sB0BYZCtAZQAtk"
    "spAaAY2QFgkWkBcBjZATCRaQE5ETCRWQEgGM0glgsgIUvl17BEoQi6BPJmv2avZp9gALaPYAgACEAJAAkgEAALAACQx+CQAMfxRe"
    "DH8Ubgx/FI4MfxSujH8A1Ix/ANgMCCwADAgtQE8iL0a/cgAJZPLQE0ALAAlk9iAIiRnREdIRYxYiMXIC1gxgYnABJgJACDBsIDKQ"
    "DwMHAxrQCzMM5TPgACMCRRCP/HMERBCL6OABTyYACwAJAMwACYx/ANQMCCFgDEwk7Ax+2RIMfXAAkBAEBwEa0AgxDFISQghCCFAU"
    "MgxxRIUnIQFQIREBUCIACxECAMwACQx9cADgTjQAiwrRIGASIAiLN+ABIQJPIrC6ZOJPJuROkAU0AIsIlAPQAkArAAkAZToAAAkM"
    "fgowkAU0AIsIlAPQAkArAAkAbDoBAAkMfgowkAU0AIsIlAPQAkArAAkAaEkuAAkMfgow0QdgFCAIiQg0AI0CYBSv+AAJZAPQPkAr"
    "AAkACwAJAAmMfwG8jH8A0AAGk1gBsgwIjMAuTE5xLUtMPCxKSUFKPkhASz0AAC+GL5ZPIrznAAngDC8G0AgvBuB0LwZVi1aM5wDQ"
    "A0AL5AB/DE8mafYAC2j2DA2/oAwQLyDTGaAVAAkACS+GL5YvRk8i0AZACwAJVPG8xAAJ4AAoAikCTyZk9mn2AAto9gwIVODQCDBc"
    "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"
    "f4w0DH5akAx/jEYMflqQDH+MWAx+WpAMf4xqDH5akAx/jHwMflqQDH+Mjgx+WpAMf4ygDH5akAx/jLIMflqQDH+MxAx+WpAMf4zW"
    "DH5akAx/jOgMflqQDH+M8gx+WpAMf4z8DH5akAAHHokAAQUABx6TAAEFAAcenQABAwAHHqgADAZgBmEGYgZ/BqsHJQAHH4AAZAx+"
    "FmwAAYagAAAnEAAAAZAMfha0AAGGoAAAJxAAAAGQDH4XBAABhqAAACcQAAABkAx+n0wAAYagAAAnEAAAAMgMfh+kAAGGoAAAJxAA"
    "AADIDH4grAABhqAAACcQAAAAyAx+IbwABx/wAAQMfiIEAAcgAAAEDH4kQAAHIBAABAx+GdQAByAgAAQMfkf0AAcgMAAEDH5IPAAH"
    "IEAAAwx+JwAHIFAABAx+J4gAByBgAAQMfiWYAAcgcAAEDH4siAAHIIAAAwx+LAAHIJAABAx+LRAAByCgAAQMfi8wAAcgsAAEDH4u"
    "IAAHIMAABAx+LZgAByDQAAQMfi6oAAcg4AAEDH4veAAHIPAABAx+MFAAByEAAAQMfjCYAAchEAAEDH4xcAAHISAABAx+NAwAByEw"
    "AAQMfkrYAAchQAAEDH46lAAHIVAABAx+PJwAByFgAAMMfk4AByFwAAQMfk6IAAchgAAEDH5SIAAHIZAABAx+UsgAByGgAAQMflAw"
    "AAchsAAEDH5V1AAHIcAABAx+VmQAByHQAAQMflb0AAch4AAEDH5ZHAAHIfAAZAx+YyQAAABkAAAAZAAAAAEMfmUsAAAAZAAAAGQA"
    "AAABDH5nNAAAAGQAAABkAAAAAQx+aTwAAABkAAAAZAAAAAEMfmtEAAAAZAAAAGQAAAABDH7FOAAAJxAAAAPoAAAAAwx+yoAAByJg"
    "AAQMfs/IAAcicAAEDH7Q0AAHIoAABAx+0dgAByKQABQMfsU4AAAnEAAAA+gAAAADDH7KgAAHIrAABAx+z8gAByLAAAQMftDQAAci"
    "0AAEDH7R2AAHIuABFAx+5sAAABOIAAAB9AAAAAUMfudIAAATiAAAAfQAAAAFDH7n0AAAE4gAAAH0AAAABQx+6FgAABOIAAAB9AAA"
    "AAUMfujgAAATiAAAAfQAAAAFDH7paAAAE4gAAAH0AAAABQx+6fAAABOIAAAB9AAAAAUMfup4AAATiAAAAfQAAAAFDH7rAAAAE4gA"
    "AAH0AAAABQx+64gAABOIAAAB9AAAAAUMfuwQAAATiAAAAfQAAAAFDH7smAAAE4gAAAH0AAAABQx+7SAAABOIAAAB9AAAAAUMfu2o"
    "AAATiAAAAfQAAAAFDH7uMAAAE4gAAAH0AAAABQx+7rgAABOIAAAB9AAAAAUMfu9AAAATiAAAAfQAAAAFDH72NAAHJwEAE35dKAx+"
    "W2CMfyMADH5jJAx+bUwABycdAAd+XPAMflzAAAcooAADjH8LAAcorQADU+3gAAcouQA/DaeEjH8G8Ix/ByQMftmQjH8bsMCwAACM"
    "fyJQDH5c8Ax+XMCMfyLQDH7ZoIx/B1QAQMBADA2aMIx/AESMfyKgAAcqjQAafXAAjH8fUAx/KhAMBpNwjH8ckAx+XPCMfwsAByqx"
    "AAd+XMAMU+3gAAcqwAAMjH8i0AAMAACMfweIAAcreQAXfvrAjH8i0Ax9cAAMflzwDH5cwAwNf8AAByw5ABd++sCMfyLQDH1wAAx+"
    "XPAMflzADA2CwAAHLPkAF376wIx/ItAMfXAADH5c8Ax+XMAMDYKQAActuQAXfvrAjH8i0Ax9cAAMflzwDH5cwAwNgpAABy44AAiM"
    "fyKgDH1wAAAHLykAF31wAAwGk3CMfwswAAEAAAx/ikQMftsgAAcvkQAHfXAADA4TIAAHL9UAA31wAAAHMZkAA35akA==")


def find_u4(zf):
    for name in zf.namelist():
        if os.path.basename(name).lower() in ("u4", OUT_NAME):
            return name
    return None


def apply_patch(data, glyphs, boss):
    if len(data) != U4_SIZE:
        raise ValueError("u4 is %d bytes, expected %d" % (len(data), U4_SIZE))
    crc = zlib.crc32(data) & 0xFFFFFFFF
    if crc == PATCHED_CRC:
        raise ValueError("this u4 is already patched (CRC %08x)" % crc)
    if crc != ORIG_CRC:
        raise ValueError("u4 CRC is %08x, expected the original %08x" % (crc, ORIG_CRC))
    out = bytearray(data)
    for off, blob in PATCHES:
        out[off:off + len(blob)] = blob
    sw = bytearray(len(glyphs))
    sw[0::2] = glyphs[1::2]
    sw[1::2] = glyphs[0::2]
    out[GLYPH_FILE_OFF:GLYPH_FILE_OFF + len(sw)] = sw
    out[BLOB_ROM:BLOB_ROM + len(boss)] = swap16(boss)
    out = bytes(out)
    crc = zlib.crc32(out) & 0xFFFFFFFF
    if crc != PATCHED_CRC:
        raise ValueError("patched CRC is %08x, expected %08x" % (crc, PATCHED_CRC))
    return out


def mra_text():
    import re
    t = re.sub(r'(<part name="matsuri_u4" crc=")[0-9a-fA-F]{8}', lambda m: m.group(1) + "%08x" % PATCHED_CRC, MRA_TEMPLATE)
    t = re.sub(r'(<part name="matsuri_u2" crc=")[0-9a-fA-F]{8}', lambda m: m.group(1) + "%08x" % U2_PATCHED_CRC, t)
    return re.sub(r'(<part name="matsuri_u23" crc=")[0-9a-fA-F]{8}', lambda m: m.group(1) + "%08x" % U23_PATCHED_CRC, t)


def main():
    ap = argparse.ArgumentParser(description="Patch Muchi Muchi Pork u4 into matsuri_u4 (Secret Matsuri, build 111)")
    ap.add_argument("input", help="mmpork.zip or a loose original u4 file")
    ap.add_argument("-o", "--output", help="where to write matsuri_u4")
    ap.add_argument("--zip", action="store_true", help="also write mmporkmat.zip (input must be a zip)")
    ap.add_argument("--mra", action="store_true", help="also write the MiSTer .mra")
    ap.add_argument("--god", required=True, help="your Xbox 360 Muchi Muchi Pork! GOD package (.zip or .7z) "
                    "holding D51AAA66751AC42DD8A0 and D51AAA66751AC42DD8A0.data")
    ap.add_argument("--pink", required=True, help="your Pink Sweets romset, pinkswts.zip (the extra bosses)")
    a = ap.parse_args()
    try:
        glyphs = build_glyphs(a.god)
    except (OSError, ValueError, KeyError, IndexError, struct.error, lzma.LZMAError, zipfile.BadZipFile) as e:
        sys.exit("error: GOD package: %s" % e)
    print("GOD package OK: FEVER counter digits read")
    try:
        mem, sheets = read_pink(a.pink)
        boss = build_blob(mem, BOSS_RECIPE)
        voices = read_voices(a.pink)
    except (OSError, ValueError, AssertionError, IndexError, struct.error, zipfile.BadZipFile) as e:
        sys.exit("error: Pink Sweets: %s" % e)
    print("Pink Sweets OK: bosses read")

    is_zip = zipfile.is_zipfile(a.input)
    if is_zip:
        with zipfile.ZipFile(a.input) as zf:
            name = find_u4(zf)
            if not name:
                sys.exit("error: no u4 inside %s" % a.input)
            data = zf.read(name)
    else:
        with open(a.input, "rb") as f:
            data = f.read()

    try:
        patched = apply_patch(data, glyphs, boss)
    except ValueError as e:
        sys.exit("error: %s" % e)

    folder = os.path.dirname(os.path.abspath(a.input))
    out = a.output or os.path.join(folder, OUT_NAME)
    with open(out, "wb") as f:
        f.write(patched)
    print("original u4 CRC %08x OK" % ORIG_CRC)
    print("wrote %s (CRC %08x)" % (out, PATCHED_CRC))

    if a.zip:
        if not is_zip:
            sys.exit("error: --zip needs mmpork.zip as input")
        zout = os.path.join(folder, SET_NAME)
        with zipfile.ZipFile(a.input) as zi, zipfile.ZipFile(zout, "w", zipfile.ZIP_DEFLATED) as zo:
            u2 = next((i for i in zi.infolist() if i.CRC == U2_ORIG_CRC and i.file_size == U2_SIZE), None)
            if u2 is None:
                sys.exit("error: no original u2 (CRC %08x) inside %s; it is needed for --zip" % (U2_ORIG_CRC, a.input))
            new_u2 = patch_u2(zi.read(u2), sheets)
            if zlib.crc32(new_u2) != U2_PATCHED_CRC:
                sys.exit("error: patched u2 CRC is %08x, expected %08x" % (zlib.crc32(new_u2), U2_PATCHED_CRC))
            u23, u24 = (next((i for i in zi.infolist() if i.CRC == c and i.file_size == 0x400000), None) for c in (U23_CRC, U24_CRC))
            if u23 is None or u24 is None:
                sys.exit("error: no original u23 and u24 (CRC %08x, %08x) inside %s; they are needed for --zip" % (U23_CRC, U24_CRC, a.input))
            new_u23, same_u24 = patch_sound(zi.read(u23), zi.read(u24), voices)
            if zlib.crc32(new_u23) != U23_PATCHED_CRC or zlib.crc32(same_u24) != U24_CRC:
                sys.exit("error: patched u23 CRC is %08x, expected %08x" % (zlib.crc32(new_u23), U23_PATCHED_CRC))
            for info in zi.infolist():
                if info.filename == name:
                    zo.writestr(OUT_NAME, patched)
                elif info is u2:
                    zo.writestr("matsuri_u2", new_u2)
                elif info is u23:
                    zo.writestr("matsuri_u23", new_u23)
                else:
                    zo.writestr(info.filename, zi.read(info.filename))
        print("wrote %s (%s; matsuri_u2 with the new pictures, CRC %08x; matsuri_u23 with the voices, CRC %08x)" % (zout, OUT_NAME, U2_PATCHED_CRC, U23_PATCHED_CRC))
        print("MAME: delete nvram/<set>/nand once, or MAME keeps using the old u2.")
    if a.mra:
        mout = os.path.join(folder, MRA_NAME)
        with open(mout, "w", newline="\n") as f:
            f.write(mra_text())
        print("wrote %s" % mout)
    print("Back up your original u4 before flashing real hardware.")


if __name__ == "__main__":
    main()
