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
