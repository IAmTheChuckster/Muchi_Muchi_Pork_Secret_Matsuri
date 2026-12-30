"""Converts the Pink Sweets bosses for MATSURI (stage 1: the robot b_bossa and the round portrait) to run inside
Muchi Muchi Pork, and makes the recipe the patchers follow (see pink_sweets.py). Used by build.py.

The boss's own routines are copied to RAM (AREA below) with their addresses changed. They work on private copies of the enemy
records in Pink Sweets' layout (SHADOW); the adapters below pass everything between those and this game's records.
"""
import struct, collections, re
from shasm import Asm
import pink_sweets

PRIO = 0x49     # drawing layer
B = 0x0c000000
# RAM: the only stretch the game leaves alone is between its drawing lists (allocated at start-up, up to 0C7D6000) and
# the stack (below 0C7FF000, about 8 KB used). Not free although they look it: 0C163284-0C183298 (the game turns
# pictures there before it uploads them) and 0C183298-0C1C32E8 (two more drawing lists).
SHADOW = 0x0c7d7000     # the bosses' private records, one per enemy slot (192 x CC)
FLAG = 0x0C7E09F0       # 1 while a MATSURI or ARRANGE game is on (set by the title menu)
RES = 0x0c7e0a00        # resident part: loader, stage script hooks and endings
AREA = 0x0c7e1400, 0x0c7edc00, 0x0c7fa000    # room for two bosses, end
TYPE = 0x55
ROWS = 0x0C0E3BC0 - 32 * 0x55     # this game's enemy table
# MAME keeps translated code by address, so no two bosses may have code at the same address (convert checks it).
# 'mirror' (0x80000000) runs a boss through another address mirror of the same RAM.
ORG3A, ORG3B = 0x0c7e6ff0, 0x0c7e1400
# A stage with two bosses: the first is enemy type 55, the second borrows a type this stage doesn't need ('etype'; its table
# row is put back when the next stage's script gets to a boss). Both sets of pictures are loaded during the regular boss;
# the second boss's code replaces the first's once that one and its portrait are gone.

# per boss: routines (table builder, spawn, destroyed, update), parts, sheet list, its own data ranges, enemy records it
# uses, sheet numbers here (first; portrait: ring, ring, cracked glass, person), the two sprites of its portrait
# 'hush': the music stops the moment its portrait shows (the last Pink Sweets boss of each stage)
# 'limits': (main part, phase, frames, main health parts) for the timer and health bar, 'clock': where that part counts them
BOSSES = [
    dict(name='stage 1 robot', hush=1, limits=[(1,1,3600,[1]),(1,3,5400,[1])], keep=[0x0c453ab0], voice=0xB6, org=AREA[0], type=0x39, roots=[0x0c0a4710, 0x0c0a4b70, 0x0c0a4d40, 0x0c0a55b0], parts=0x0c118810, sheets=0x0c117644,
         data=[[0x0c0f6d60, 0x0c0f6fe0], [0x0c117600, 0x0c118c00], [0x0c316790, 0x0c317ae0]], slots=11, first=0x64c, pic=[0x660, 0x661, 0x662, 0x663],
         person=[0x0c2f8800, 0x0c2f880a], layer=None, boom=None, mirror=0),
    dict(name='stage 2 tank', hush=1, knives=1, clock=0x58, limits=[(0,1,8100,[0]),(0,3,7200,[0])], keep=[0x0c453ab0], voice=0xB7, org=AREA[1], type=0x54, roots=[0x0c0a6b40, 0x0c0a71a0, 0x0c0a73b0, 0x0c0a7d90], parts=0x0c1191e4, sheets=0x0c118b34,
         data=[[0x0c0f6dc0, 0x0c0f6f00], [0x0c118b30, 0x0c1199c0], [0x0c317ae0, 0x0c31b1c0]], slots=31, first=0x664,
         pic=[0x660, 0x661, 0x662, 0x67f], person=[0x0c2f8814, 0x0c2f881e], layer=1, boom=0x0c0a81f8, mirror=0),
    dict(name='stage 3 first', limits=[(0,1,7200,[0]),(0,3,10800,[0])], voice=0xB8, org=ORG3A, type=0x2c, roots=[0x0c0b73b0, 0x0c0b7e60, 0x0c0b8040, 0x0c0b8e80], parts=0x0c11ffac, sheets=0x0c11f0a0,
         data=[[0x0c10cb80, 0x0c10cb90], [0x0c0f6d60, 0x0c0f6f00], [0x0c11f090, 0x0c120800], [0x0c32c670, 0x0c3302d0]], slots=0x28, first=0x680,
         pic=[0x660, 0x661, 0x662, 0x694, 0x6ab], laser=1, lasdelta=1, person=[0x0c2f8800, 0x0c2f880a], layer=None, boom=None, mirror=0x80000000),
    dict(name='stage 3 second', hush=1, rings=1, limits=[(0,1,3600,[0]),(0,3,7200,[0]),(0,5,10800,[0])], voice=0xB9, org=ORG3B, etype=0x54, type=0x02, roots=[0x0c0aa6a0, 0x0c0ab120, 0x0c0ab320, 0x0c0abdb0], parts=0x0c11a018, sheets=0x0c1199b6,
         data=[[0x0c0f6d60, 0x0c0f6fe0], [0x0c1199b0, 0x0c11ab40], [0x0c31b240, 0x0c3225a0]], slots=0x42, first=0x695,
         pic=[0x660, 0x661, 0x662, 0x694, 0x6ab], who=5, laser=1, lasparts=(5,0x28), killroot=1, person=[0x0c2f8800, 0x0c2f880a], layer=None, boom=None, mirror=0x80000000, waits=1),
    # stage 4: each launches an enemy of its own that this game doesn't have ('extra'), the missile pair and the bursting rocket
    dict(name='stage 4 first', limits=[(0,1,5400,[0]),(0,3,7200,[0])], voice=0xBA, org=AREA[0], gaps=[(0x0c7e51a0, 0x0c7e8e80), (0x0c7e99f0, 0x0c7edc00), (0x0c7f3080, 0x0c7f8ae0)], type=0x2a,
         roots=[0x0c0b31f0, 0x0c0b3cc0, 0x0c0b3ec0, 0x0c0b4910], parts=0x0c11ea9c, sheets=0x0c11ce90,
         data=[[0x0c0f6d60, 0x0c0f6fe0], [0x0c11ce80, 0x0c11f098], [0x0c327ac0, 0x0c32c670]], slots=0x15, first=0x6ac,
         pic=[0x660, 0x661, 0x662, 0x67f, 0x694], who=4, laser=1, lasdelta=1, person=[0x0c2f8800, 0x0c2f880a], layer=None, boom=None, mirror=0,
         extras=[dict(type=0x4c, roots=[0x0c0c73d0, 0x0c0c6e70, 0x0c0c7580], parts=0x0c1249dc, nparts=6, sheets=0x0c12494a,
                    data=[[0x0c124940, 0x0c124a60], [0x0c339d20, 0x0c33a300]], nums={0xf5: 0x6c6, 0xf6: 0x6c7, 0x12f: 0x6c8, 0x130: 0x6c9, 0x131: 0x6ca, 0x132: 0x6cb})]),
    dict(name='stage 4 second', hush=1, limits=[(0,1,3600,[0]),(0,3,7200,[0]),(0,5,10800,[0])], voice=0xBB, org=AREA[0], gaps=[(0x0c7eccf0, 0x0c7f0b60), (0x0c7f1540, 0x0c7f3640), (0x0c7f3fb0, 0x0c7fa000)], etype=0x52, type=0x27,
         roots=[0x0c0ae830, 0x0c0af460, 0x0c0af650, 0x0c0b02d0], parts=0x0c11c82c, sheets=0x0c11ab28,
         data=[[0x0c0f6d60, 0x0c0f6fe0], [0x0c11ab20, 0x0c11ce80], [0x0c3225a0, 0x0c327ac0],
               [0x0c12a670, 0x0c12a970], [0x0c354d20, 0x0c357890], [0x0c631060, 0x0c631970]], frames=[0x0c631060, 0x0c631970], slots=0x1c, first=0x6cc,     # the last three: the shell it holds and fires
         pic=[0x660, 0x661, 0x662, 0x67f, 0x694], who=5, laser=1, lasdelta=1, person=[0x0c2f8814, 0x0c2f881e], layer=None, boom=None, mirror=0x80000000,
         yells=[0x82, 0x81],      # sounds of its code that are spoken lines
         extras=[dict(type=0x1d, roots=[0x0c0dbd70, 0x0c0dbfa0, 0x0c0dbed0], parts=0x0c12ac98, nparts=1, sheets=0x0c12ac7e,
                    data=[[0x0c12ac78, 0x0c12acb0], [0x0c358500, 0x0c3586b0]], nums={}),
                 dict(type=0x2b, roots=[None, 0x0c0db000, 0x0c0db3f0], parts=0x0c12a844, nparts=18, sheets=0x0c12a67e, data=[], nums={n: 0x714+n-0x118 for n in range(0x118, 0x11e)})]),
    # stage 5: launches homing missiles (04) and a five-part enemy in two colours (19, 1A); its bombs are this game's own enemy 01
    dict(name='stage 5', limits=[(4,1,10800,[4]),(4,3,3600,[4]),(-2,1,7200,[0,1,2]),(-2,3,10800,[0,1,2])], voice=0xBD, org=AREA[0], gaps=[(0x0c7e5b60, 0x0c7e5d20), (0x0c7e8330, 0x0c7e9100), (0x0c7ed9d0, 0x0c7edc00), (0x0c7f3080, 0x0c7f8ae0), (0x0c7f9460, 0x0c7fa000),
         (0x8c7efba0, 0x8c7f0b50), (0x8c7f15f0, 0x8c7f3080)], type=0x24,     # (gaps in both mirrors: each block runs where it fits)
         roots=[0x0c0bb770, 0x0c0bc220, 0x0c0bc420, 0x0c0bd2d0], parts=0x0c121a98, sheets=0x0c1207e8, nums={0x1cb: 0x6e2},
         data=[[0x0c10cb80, 0x0c10cb90], [0x0c0f6d60, 0x0c0f6fe0], [0x0c0f73e0, 0x0c0f7600], [0x0c1207e0, 0x0c1222c0], [0x0c3302d0, 0x0c334880]], slots=0x30, first=0x6e3,
         pic=[0x660, 0x661, 0x662, 0x67f, 0x6ab], who=5, laser=1, lasdelta=1, person=[0x0c2f8814, 0x0c2f881e], layer=None, boom=None, mirror=0, adplen=0xe00, bigfirst=1, hush=1, yells=[0x65, 0x6c, 0x68], waitat=[0x0c0bce70], frames=[0x0c631060, 0x0c631970],
         extras=[dict(type=0x04, roots=[0x0c0da250, 0x0c0da550, 0x0c0871a0], parts=0x0c12a584, nparts=5, sheets=0x0c12a57e,
                      data=[[0x0c12a570, 0x0c12a5e0], [0x0c352460, 0x0c3545e0]], nums={0xd0: 0x703}),
                 dict(type=0x19, roots=[0x0c09a030, 0x0c099ae0, 0x0c09a1e0], parts=0x0c115594, nparts=5, sheets=0x0c115290,
                      data=[[0x0c115280, 0x0c115700], [0x0c3093d0, 0x0c30a210]], nums={n: 0x704+n-0x11f for n in range(0x11f, 0x12f)}),
                 dict(type=0x1a, roots=[None, 0x0c099ae0, 0x0c09a1e0], parts=0x0c115594, nparts=5, sheets=0x0c1152a4, data=[], nums={n: 0x704+n-0x11f for n in range(0x11f, 0x12f)}),
                 # the big bomb of the second stage 4 boss
                 dict(type=0x2b, roots=[0x0c0dae60, 0x0c0db000, 0x0c0db3f0], parts=0x0c12a844, nparts=18, sheets=0x0c12a67e,
                      data=[[0x0c12a670, 0x0c12a970], [0x0c354d20, 0x0c3557e4], [0x0c3557e4, 0x0c355fd0], [0x0c355fd0, 0x0c357890], [0x0c631060, 0x0c631970]],
                      nums={**{n: 0x6df+n-0x1c8 for n in range(0x1c8, 0x1cc)}, **{n: 0x714+n-0x118 for n in range(0x118, 0x11e)}})]),
]
LAST = 0x0c7e0900       # per enemy slot: the laser count last handed to the game ('lasdelta')


class Used(dict):
    """Labels of the adapters; remembers which ones were asked for."""
    def __init__(s, d): dict.__init__(s, d); s.used = set()
    def __getitem__(s, k): s.used.add(k); return dict.__getitem__(s, k)


def prune(src, used):
    """The adapters without the routines and constants that nothing reaches from the labels in `used`."""
    parts = re.split(r'^(?=[A-Za-z_]\w*:)', src, flags=re.M)
    name = [None] + [x[:x.index(':')] for x in parts[1:]]
    at = {k: i for i, k in enumerate(name)}
    todo, keep = [at[k] for k in used], {0}
    while todo:
        i = todo.pop()
        if i in keep: continue
        keep.add(i)
        text = re.sub(r';.*', '', parts[i][parts[i].index(':') + 1:])
        todo += [at[w] for w in re.findall(r'[A-Za-z_]\w*', text) if w in at]
        l = [x.strip() for x in text.split('\n') if x.strip() and not x.strip().startswith('.align')]
        ends = l and re.match(r'\.(long|word|byte)\b', l[-1]) or len(l) > 1 and re.match(r'(rts|bra|jmp|braf)\b', l[-2])
        if not ends and i + 1 < len(parts): todo.append(i + 1)      # runs on into the next one
    return ''.join(x if i in keep else ''.join(re.findall(r'^  \.align[^\n]*\n', x, re.M)[:1]) for i, x in enumerate(parts))


def convert_boss(D, c):
    """convert_boss_all without the adapters this boss doesn't use."""
    used = convert_boss_all(D, c, None)[1]['used']
    return convert_boss_all(D, c, used)


def convert_boss_all(D, c, only):
    """D: Pink Sweets main RAM from pink_sweets.ps_image. Returns (code and data at c['org'], info, ranges copied)."""
    class Mem:
        def u16(s,a): return struct.unpack_from('>H',D,a-B)[0]
        def u32(s,a): return struct.unpack_from('>I',D,a-B)[0]
    g=Mem()
    TAB={}
    def lits(f):
        # follow the control flow of one routine, collecting PC-relative longs and BSR targets
        st=[f]; vis=set(); L=[]; end=f
        while st:
            a=st.pop()
            while a not in vis and 0x0c000000<=a<0x0c1f0000:
                vis.add(a); w=g.u16(a); h=w>>12
                if h==0xd: 
                    p=(a&~3)+4+(w&255)*4; L.append((a,(g.u16(p)<<16)|g.u16(p+2)))
                if h==0xb: d=w&0xfff; d-=(d&0x800)*2; L.append((a,a+4+d*2))
                if (w>>8) in(0x89,0x8b,0x8d,0x8f):
                    d=w&255; d-=(d&128)*2; st.append(a+4+d*2)
                if h==0xa:
                    vis.add(a+2); w2=g.u16(a+2)
                    if w2>>12==0xd: p=((a+2)&~3)+4+(w2&255)*4; L.append((a+2,(g.u16(p)<<16)|g.u16(p+2)))
                    d=w&0xfff; d-=(d&0x800)*2; a=a+4+d*2; continue
                if w==0x000b or (w&0xf0ff)in(0x0023,0x402b):
                    vis.add(a+2)
                    if w!=0x000b:
                        # jump table: nearest MOVA before it, bound from the CMP/HI limit constant
                        m=next((b for b in range(a,a-40,-2) if g.u16(b)>>8==0xc7),None) if (w&0xf0ff)==0x0023 else None   # JMP = tail call
                        near=g.u16(a-2)
                        if near>>12==9 and (near>>8)&15==(w>>8)&15: m=None      # far branch, not a table
                        lim=next((g.u16(b)&255 for b in range(a,a-60,-2) if g.u16(b)>>12==0xe and any(g.u16(c)&0xf00f==0x3006 and ((g.u16(c)>>4)&15)==((g.u16(b)>>8)&15) for c in range(b,b+16,2))),None)
                        if m is not None and lim is None and (w&0xf0ff)==0x0023:
                            # limit held in a register: the table ends where the first routine it points to starts
                            t=(m&~3)+4+(g.u16(m)&255)*4; i=0; low=1<<32
                            while t+2*i<low:
                                o=g.u16(t+2*i)
                                if o&1: break      # padding after the table
                                o-=(o&0x8000)*2; low=min(low,a+4+o) if o>0 else low; i+=1
                                assert i<64
                            lim=i-1
                        if (w&0xf0ff)==0x0023 and near>>12==9 and (near>>8)&15==(w>>8)&15:
                            o=g.u16(a+2+(near&255)*2); o-=(o&0x8000)*2; st.append(a+4+o)      # one far branch
                        elif m is None or lim is None: L.append((a,'BRAF/JMP'))
                        else:
                            t=(m&~3)+4+(g.u16(m)&255)*4; T=[]
                            reg=(w>>8)&15; byte=any(g.u16(b)&0xff0f==reg<<8|0xc for b in range(m,a,2))   # table of unsigned bytes
                            for i in range(lim+1):
                                o=g.u16(t+2*i); o-=(o&0x8000)*2
                                if byte: o=g.u16((t+i)&~1)>>(0 if (t+i)&1 else 8)&255
                                T.append(a+4+o)
                            assert not any(x&1 for x in T),hex(a)
                            TAB[a]=(t,T); st+=T
                    break
                a+=2
        return vis,L
    CODE=(0x0c050000,0x0c0f6000)
    c['nparts']=0
    while 0x0c050000<g.u32(c['parts']+16*c['nparts'])<0x0c700000: c['nparts']+=1
    SIZE=0xcc; PSREC=0x0c416968; PSTYPE=c['type']; ETYPE=c.get('etype',TYPE); LAYER=c['layer']; LASER=LAYER or c.get('laser')
    roots=list(c['roots']); BUILD,SPAWN,KILL,UPDATE=roots; XS=c.get('extras',[])
    k=c['nparts']
    for i,X in enumerate(XS): roots+=[r for r in X['roots'] if r]; X['n']=i; X['base']=k; k+=X['nparts']      # its parts follow the boss's
    NPARTS=k; assert k<=128
    OFF=0 if LAYER else PRIO-0x73      # drawing layer: the scroll layer's own, or fixed
    # engine calls that leave the robot: Pink Sweets address -> label of an adapter, or an address in this game
    REPL={0x0c06d4a0:0x0C0DA784,0x0c084e10:'claim',0x0c087240:'health',0x0c06d370:'ret0',0x0c08b050:'sound',0x0c094990:'ret1',0x0c0ef5e0:0x0c0d8290,0x0c0ef7b0:0x0c0d8290,
     0x0c08b220:RES+28,0x0c08b2e0:RES+8,0x0c08b3a0:RES+12,0x0c08b460:RES+16,0x0c08b520:RES+20,0x0c08b6e0:'ret0',0x0c08b760:'ret0',0x0c08b7e0:'ret0',
     0x0c0e87d0:'shot1',0x0c0e8940:'shotn',0x0c0ea260:'shots',0x0c0eef00:0x0c0d7fc0,0x0c0ef290:0x0c0d82c0,0x0c0ef0f0:0x0c0d8160,
     0x0c0c88a0:'missile',0x0c06a6a0:0x0c069370,0x0c084810:'ret1',0x0c087ac0:'ret1',0x0c0f46ee:0x0c0dcefe,
     0x0c0e9150:'shot2n',0x0c0e9b10:'shot3',0x0c0e9fe0:0x0c0d43d0,0x0c0ea440:'needles',0x0c0ebe30:0x0c0d5370,0x0c0ee050:0x0c0d7390,0x0c0ee090:0x0c0d7400,
     0x0c0f2560:0x0c0db180,0x0c0f2bc0:0x0c0db4b0,0x0c06d500:0x0C0D5434,
     # stage 3: single shots, fans, the two laser kinds, the spiky stars (this game's enemy type 0B), a part's explosion
     0x0c0e86e0:0x0c0d2a40,0x0c0e9000:'shot2',0x0c0ea820:'shots',0x0c0eacb0:'shot4',0x0c0eaf70:'las8',0x0c0eca50:0x0c0d6080,
     0x0c099740:0x0c0a5380,0x0c086d10:'partdie',0x0c086e60:'partdie',
     # stage 4: lasers, a ring of stars, the launched enemies' flash, burst and ring of bullets, their pushing of the players
     0x0c0ec010:0x0c0d5570,0x0c0ec060:0x0c0d55f0,0x0c0ecaa0:'las8',0x0c0ec640:0x0c0d5ba0,0x0c0ec670:0x0c0d5c00,0x0c0e8830:0x0c0d2b40,0x0c0ea0d0:'shotscr',
     0x0c099860:0x0c0a54a0,0x0c0db2c0:0x0c0d07f0,0x0c0e9740:0x0c0d34b0,0x0c0f11f0:0x0c0d9a30,0x0c0f2980:0x0c0db280,
     # stage 5: two lasers, fans at listed angles, its bombs, sparks, the homing missiles' launch and smoke trail
     0x0c0edff0:0x0c0d7320,0x0c0ee0d0:0x0c0d7470,0x0c0e90b0:0x0c0d3570,0x0c0ea140:'shott',0x0c0c7da0:'bomb',0x0c0f0fd0:'sparks',0x0c0efe00:'debris',0x0c0f1560:'smoke',
     0x0c084ea0:'claimp',0x0c0f1440:'trail',0x0c0f0de0:'trailn',0x0c0f0e50:'trailu',0x0c08b860:'ret0',0x0c060078:'ret0',
     0x0c07a470:0x0c077dc0,0x0c07a530:0x0c077e90,0x0c0801e0:0x0c07d320,0x0c080210:0x0c07d350}
    if any(X['type']==0x2b for X in c.get('extras',[])): del REPL[0x0c0db2c0]      # the big bomb: its own code
    if c['boom']: REPL[0x0c08b050]='sn0'
    if c.get('waits'): REPL[0x0c08b6e0]=RES+36     # 'is the line of the phase change still being said?'
    cmds=[g.u32(0x0c0f6910+4*i) for i in range(28)]
    fns={}; todo=roots+[c for c in cmds]; dat=set()
    while todo:
        f=todo.pop()
        if f in fns or f in REPL: continue
        v,L=lits(f); end=max(v)+2
        for a in v:
            w=g.u16(a); h=w>>12
            if h==0xd: end=max(end,(a&~3)+8+(w&255)*4)
            if h==9: end=max(end,a+6+(w&255)*2)
            if w>>8==0xc7: end=max(end,(a&~3)+4+(w&255)*4)
        fns[f]=(min(min(v),f),end,v)
        for a,x in L:
            if x=='BRAF/JMP': continue
            if CODE[0]<=x<CODE[1]: todo.append(x)
            else: dat.add(x)
    # merge the routines into blocks
    iv=sorted((a&~15,(e+15)&~15) for a,e,_ in fns.values()); bl=[]
    for a,e in iv:
        if bl and a<=bl[-1][1]: bl[-1][1]=max(bl[-1][1],e)
        else: bl.append([a,e])
    DATA=[[0x0c1062c0,0x0c106340]]+c['data']+[[0x0c0f64b0,0x0c0f68c0],[0x0c0f6900,0x0c0f6990],[0x0c0f6fe0,0x0c0f7600]]
    ROW=0x0c108ec0+32*PSTYPE
    if XS:      # the rows from the lowest to the highest of the types
        for X in XS: DATA+=X['data']
        t=sorted([PSTYPE]+[X['type'] for X in XS]); DATA.append([0x0c108ec0+32*t[0],0x0c108ec0+32*t[-1]+32])
    else: DATA.append([ROW,ROW+32])
    PIC=[0x0c110bd2+18*i for i in range(16)]+c['person']+[0x0c110e28]   # cutin2(n): 16 ring frames, the person x2, cracked glass
    # private copies of Pink Sweets variables
    GAMEVAR={0x0c5c00b9:0x0c53ee14,0x0c5c00ba:0x0c53ee15,   # 'boss destroyed' flags the stage script waits for
     0x0c19e08c:0x0c1c3328,   # random seed: a private one restarts at zero, so every fight rolled the same numbers
     0x0c3b2958:0x0c640f40,   # scroll speed
     0x0c5c00a1:0x0c515c38,   # 'a portrait is showing'
     0x0c5bff8c:0x0c53ede0}   # vertical scroll position: enemies off the screen remove themselves by it
    # difficulty (0x1000000 easiest): how far apart timed attacks come. Every boss gets a fixed E00000 (a constant in the game's
    # difficulty table), where Pink Sweets starts and never gets above: this game's own value sinks to 600000, and the attacks came far too close together
    GAMEVAR[0x0c453ab0]=0x0c0e1320
    # ('keep': an unused slot, so that the code after it stays where the other bosses' gaps expect it)
    RAM=sorted(x for x in dat if (x not in GAMEVAR or x in c.get('keep',())) and 0x0c190000<=x<0x0d000000 and not PSREC<=x<PSREC+0x400 and not any(a<=x<b for a,b in DATA))
    ORG=org=c['org']; MAP=[]; GAPS=c.get('gaps'); ADPLEN=c.get('adplen',0xb80)
    if GAPS:    # code goes into the gaps the other bosses' code leaves, data anywhere else in the area
        free=[list(g) for g in GAPS]; taken=[]
        def fit(n,L):
            g=next((g for g in L if g[1]-g[0]>=n),None); assert g,(c['name'],'no gap for',hex(n),[(hex(x),hex(y)) for x,y in L])
            a=g[0]; g[0]+=n+15&~15; return a
        CODEAT={}; MIR={}      # MIR: the mirror each block runs in
        for a,b in sorted(bl+[[0,ADPLEN]],key=lambda q:q[0]-q[1]): n=fit(b-a,free); MIR[a]=n&0x80000000 or c['mirror']; CODEAT[a]=n=n&0x7fffffff; taken.append((n,n+(b-a+15&~15)))
        room=[]; at=AREA[0]
        for a,b in sorted(taken):
            if a>at: room.append([at,a])
            at=b
        room.append([at,AREA[2]])
    def place(a,b):
        nonlocal org
        if GAPS:
            n=CODEAT[a] if [a,b] in bl else fit(b-a,room); MAP.append((a,b,n)); org=max(org,n+b-a); return n
        n=(org+15)&~15; MAP.append((a,b,n)); org=n+b-a; return n
    for a,b in bl: place(a,b)
    for a,b in sorted(DATA,key=lambda q:q[0]-q[1]) if c.get('bigfirst') else DATA: place(a,b)
    VSZ={0x0c49c5dc:0x570,0x0c416740:0x240,0x0c4aead4:0x30,0x0c42389e:max(0x20,2*c['slots']+17&~15)}
    VARS=[]
    for x in RAM:
        if VARS and x<VARS[-1][1]: continue
        VARS.append((x&~3,(x&~3)+VSZ.get(x,0x10)))
    for a,b in VARS: place(a,b)
    def rel(v):
        if PSREC<=v<PSREC+0x400: return SHADOW+v-PSREC
        if v in GAMEVAR: return GAMEVAR[v]
        if v in REPL: r=REPL[v]; return lab[r] if isinstance(r,str) else r
        if v==0x0c108ec0: return new(ROW)-32*PSTYPE
        return V(v)
    def new(v):
        for a,b,n in MAP:
            if a<=v<b: return n+v-a
        return None
    def V(v):      # address as the boss sees it: code through its mirror
        n=new(v)
        k=next((a for a,b in bl if a<=v<b),None)
        return n|(MIR[k] if GAPS else c['mirror']) if n and k is not None else n
    ADP=CODEAT[0] if GAPS else (org+15)&~15; ADPM=MIR[0] if GAPS else c['mirror']
    FIELDS=[(0x00,0x00),(0x08,0x0c),(0x0c,0x10),(0x20,0x1c),(0x1c,0x20),(0x2c,0x2c),(0x30,0x30),(0x34,0x34),(0x38,0x38),(0x3c,0x3c),
            (0x28,0x24)]    # zoom pointer: without it a zoomed part uses what the slot's last user left there (froze the game)
    copy=''.join('  mov.l @(%d,r8),r0\n  mov.l r0,@(%d,r9)\n'%(p,m) for p,m in FIELDS)
    # Pink Sweets' 'topmost ground layer', which a missile falls to: kept at this game's own (0C515C18), in the boss's numbering
    ground=groundk=''
    if V(0x0c4ac934):
        ground=f'''  mov.l GLY,r1
  mov.b @r1,r1
  add #{-OFF},r1
  mov.l GLP,r2
  mov.b r1,@r2
'''
        groundk=f'GLP: .long {V(0x0c4ac934):#x}\n'
    # with a scroll layer: heading for the lasers that follow it, and the layer's position and drawing order
    angle='''  mov.w k9A,r0
  mov.w @(r0,r8),r1
  mov.w k92b,r0
  mov.w r1,@(r0,r9)
  mov.w kB0,r0
  mov.b @(r0,r8),r1
  mov.w kA8,r0
  mov.b r1,@(r0,r9)
''' if LASER else ''
    # the lasers' own on/off count, which they work down when they are through and the boss waits for
    laserflag='''  mov.w kA8b,r0
  mov.b @(r0,r9),r1
  mov.w kB0b,r0
  mov.b r1,@(r0,r8)
''' if LASER else ''
    if c.get('lasparts'):   # only the parts that fire lasers count them; on others the boss's own parts signal through that byte
        one,frm=c['lasparts']
        laserflag=f'''  mov.l @(8,r8),r0
  cmp/eq #{one},r0
  bt lfg
  mov #{frm},r1
  cmp/ge r1,r0
  bf lfn
lfg:
{laserflag}lfn:
'''
    lasput=lasflush=''
    if c.get('lasdelta'):
        laserflag='''  mov.l LSTa,r1
  add r10,r1
  mov.w kA8b,r0
  mov.b @(r0,r9),r2
  mov.b @r1,r3
  mov.b r2,@r1
  sub r3,r2
  mov.w kB0b,r0
  mov.b @(r0,r8),r3
  add r2,r3
  mov.b r3,@(r0,r8)
'''
        lasput='''  mov.w kB0c,r0
  mov.b @(r0,r8),r1
  mov.l LSTb,r2
  add r10,r2
  mov.b r1,@r2
'''
        lasflush='''  mov.w kB0d,r0
  mov.b @(r0,r8),r1
  mov.l LSTc,r2
  mov.l @r11,r0
  mov.b r1,@(r0,r2)
'''
    # a launched enemy among the boss's records: its own routines, parts after the boss's in the table, its own sheet list
    exrun=expush=exflush=exinit=''
    for X in XS:
        i=X['n']
        exrun+=f'''  mov.l @(4,r8),r0
  cmp/eq #{X['type']},r0
  bf exr{i}
  mov.l UPDx,r0
  cmp/eq r0,r1
  bt exu{i}
  mov.l XKI{i},r1
  bra exrz
  nop
exu{i}:
  mov.l XUP{i},r1
  bra exrz
  nop
exr{i}:
'''
        expush+=f'''  mov.l @(4,r8),r0
  cmp/eq #{X['type']},r0
  bf exp{i}
  mov.l @(8,r8),r0
  add #{X['base']},r0
  mov.l r0,@(12,r9)
  mov.l @(40,r8),r0
  tst r0,r0
  bt exp{i}
  mov.l r0,@(36,r9)
exp{i}:
'''
        exflush+=f'''  mov.l @(4,r8),r0
  cmp/eq #{X['type']},r0
  bf exf{i}
  mov.l XSL{i},r0
  mov.l r0,@(40,r9)
exf{i}:
'''
    exnew=expush.replace('exp','exn')
    bombrun='  bsr bombs\n  nop\n' if c['type']==0x24 else ''
    # the last boss: his music stops dead (the game's own stop, channel 0) as he is destroyed, so his last words are heard without it
    ringcode=''
    REPL[0x0c0e9b10]='shot3'
    if c.get('knives'):     # her volleys of four: this game's bullet of the same kind is a blue rod. It flies the same way, so it only gets
        # the picture and the pink streak of Pink Sweets' knife (knupd in build.py), by way of the game's bullet code
        REPL[0x0c0e9b10]='knives'
        ringcode='''knives:                    ; kind, x, y, angle, speed
  mov r4,r0
  cmp/eq #2,r0
  bf shot3
  sts.l pr,@-r15
  mov.l @(4,r15),r0
  mov.l r0,@-r15
  bsr shot3
  nop
  add #4,r15
  tst r0,r0
  bt kf9
  mov.l KFL,r1             ; its three pieces
  mov.l KFT,r2
  mov #3,r3
kf1:
  mov.l @r1+,r0
  mov.l r2,@(4,r0)
  dt r3
  bf kf1
  mov #1,r0
kf9:
  lds.l @r15+,pr
  rts
  nop
  .align 4
KFL: .long 0x0C63FCF8
KFT: .long 0x0C0D38C4
'''
    if c.get('rings'):      # Pink Sweets' ring bullets and plasma balls: this game has neither (its own bullet 4 is a brown needle). They start as that
        # bullet (flash, flight, cancelling) and get a routine that shows their own pictures (ringupd, plasupd in build.py), by way of the
        # game's bullet code: bguard and Fever's clean-up only know that
        REPL[0x0c0eacb0]='rings'; REPL[0x0c0ea820]='plasma'
        ringcode='''rings:                     ; x, y, angle, speed, list
  mov.l r14,@-r15
  mov.l r13,@-r15
  mov.l r12,@-r15
  mov.l r11,@-r15
  mov.l r10,@-r15
  mov.l r9,@-r15
  mov.l r8,@-r15
  sts.l pr,@-r15
  mov.l RGU,r14
  mov r4,r8
  mov r5,r9
  mov r6,r10
  mov r7,r11
  bra rg1
  mov.l @(32,r15),r12
plasma:                    ; kind, x, y, angle, speed, list
  mov.l r14,@-r15
  mov.l r13,@-r15
  mov.l r12,@-r15
  mov.l r11,@-r15
  mov.l r10,@-r15
  mov.l r9,@-r15
  mov.l r8,@-r15
  sts.l pr,@-r15
  mov.l PLU,r14
  mov r5,r8
  mov r6,r9
  mov r7,r10
  mov.l @(32,r15),r11
  mov.l @(36,r15),r12
rg1:
  mov.w @r12+,r13
rg2:
  mov.w @r12+,r6
  add r10,r6
  exts.w r6,r6
  mov r8,r4
  mov r9,r5
  mov r11,r7
  mov.l RGM,r0
  jsr @r0
  nop
  tst r0,r0
  bt rg3
  mov.l RGL,r1
  mov.l @r1,r1
  mov.l r14,@(4,r1)
rg3:
  dt r13
  bf rg2
  lds.l @r15+,pr
  mov.l @r15+,r8
  mov.l @r15+,r9
  mov.l @r15+,r10
  mov.l @r15+,r11
  mov.l @r15+,r12
  mov.l @r15+,r13
  mov.l @r15+,r14
  rts
  mov #1,r0
  .align 4
RGL: .long 0x0C63FCF8        ; the bullet just made
RGM: .long 0x0C0D4AC0
RGU: .long 0x0C0D4A84
PLU: .long 0x0C0D48D4
'''
    hush='  mov.l pHSH,r0\n  jsr @r0\n  mov #0,r4\n' if c.get('hush') else ''; hushp='pHSH: .long 0x0C05FED8\n' if hush else ''
    if exrun: exrun+='exrz:\n'
    # a dying part may take the protection (20000000) off the main body: carry that over, or the next pull puts it back
    killroot='''  mov.l PAR,r1
  jsr @r1
  mov r10,r4
  exts.w r0,r4
  cmp/pz r4
  bf krn
  bsr recs
  nop
  mov.l @r8,r1
  mov.l PRB,r2
  mov.l @r9,r0
  tst r2,r1
  bf krn
  mov.l PRM,r2
  and r2,r0
  mov.l r0,@r9
krn:
''' if c.get('killroot') else ''
    killrootl=f'''  .align 4
PAR: .long {V(0x0c085a20):#x}
PRB: .long 0x20000000
PRM: .long 0xdfffffff
''' if c.get('killroot') else ''
    layers=f'''layers:
  mov.l LYS,r1
  mov.l @r1,r0
  mov.l LYD,r2
  mov.l r0,@(12,r2)
  mov r2,r3
  add #0x5c,r3
  mov.l r0,@(12,r3)
  add #0x50,r1
  mov.b @r1,r0
  add #0x4c,r2
  mov.b r0,@r2
  add #0x4c,r3
  rts
  mov.b r0,@r3
  .align 4
LYS: .long {0x0C4B793C+0x6C*LAYER+12:#x}
LYD: .long {V(0x0c416740):#x}
''' if LAYER else '''layers:
  rts
  nop
  .align 4
'''
    setlayer=f'''  mov.w kCB,r0
  mov #{LAYER},r1
  mov.b r1,@(r0,r8)
''' if LAYER else ''
    initcode=f'''  mov.l BLD,r0
  jmp @r0
  nop
  .align 4
BLD: .long {V(BUILD):#x}
'''
    XB=[X for X in XS if X['roots'][0]]
    if XB:
        exinit=''.join(f'''  mov.l BL3{X['n']},r0
  jsr @r0
  nop
''' for X in XB)
        initcode='  sts.l pr,@-r15\n  mov.l BLD,r0\n  jsr @r0\n  nop\n'+exinit.replace('BL3','BLX')+f'''  lds.l @r15+,pr
  rts
  nop
  .align 4
BLD: .long {V(BUILD):#x}
'''+''.join(f"BLX{X['n']}: .long {V(X['roots'][0]):#x}\n" for X in XB)
    XROUT=''.join(f"XUP{X['n']}: .long {V(X['roots'][1]):#x}\nXKI{X['n']}: .long {V(X['roots'][2]):#x}\n" for X in XS)
    XBL=''.join(f"BL3{X['n']}: .long {V(X['roots'][0]):#x}\n" for X in XB); XSLS=''.join(f"XSL{X['n']}: .long XSHEETS{X['n']}\n" for X in XS)
    SHOTT=f'''
; 64 bullets at listed angles, one call each (kind, x, y, angle, then speed and list on the stack)
shott:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  mov.l r12,@-r15
  mov.l r13,@-r15
  sts.l pr,@-r15
  mov r4,r8
  mov r5,r9
  mov r6,r10
  mov r7,r11
  mov.l @(32,r15),r12
  mov.w @r12+,r13
st1:
  mov.l @(28,r15),r0
  mov.l r0,@-r15
  mov.w @r12+,r7
  add r11,r7
  mov r8,r4
  mov r9,r5
  mov.l STS,r0
  jsr @r0
  mov r10,r6
  dt r13
  bf/s st1
  add #4,r15
  lds.l @r15+,pr
  mov.l @r15+,r13
  mov.l @r15+,r12
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  rts
  mov #1,r0
  .align 4
STS: .long 0x0C0D43D0
''' if c['type'] in (0x24,0x27) else ''
    STAGE5='' if c['type']!=0x24 else f'''
; the small bombs: this game's own (enemy 01). Pink Sweets answers 0 when it worked, this game 1
bomb:
  sts.l pr,@-r15
  mov.l r4,@-r15
  mov.l r5,@-r15
  mov.l r6,@-r15
  mov.l r7,@-r15
  bsr flush
  nop
  mov.l @r15+,r7
  mov.l @r15+,r6
  mov.l @r15+,r5
  mov.l @r15+,r4
  add #{OFF},r6
  mov.l @(4,r15),r0
  mov.l r0,@-r15
  mov.l BMB,r0
  jsr @r0
  nop
  add #4,r15
  tst r0,r0
  bt bmb9
; ... and flies as in Pink Sweets: 1 to 16 steps at full speed (its own fuse, record +AA), then it brakes (see `bombs`)
  mov.l BRN,r0
  jsr @r0
  nop
  mov #15,r1
  and r1,r0
  add #1,r0
  mov r0,r2
  mov.l BLS,r1
  mov.l @r1,r1
  mov #100,r0
  add r0,r0
  .word 0x0107          ; mul.l r0,r1
  sts macl,r1
  mov.l BRC,r0
  add r0,r1
  mov.w bAA,r0
  mov.b r2,@(r0,r1)
  mov #0,r0
  lds.l @r15+,pr
  rts
  nop
bmb9:
  lds.l @r15+,pr
  rts
  mov #1,r0
bAA: .word 0xaa
  .align 4
BMB: .long 0x0C0CFF60
BRN: .long 0x0C06B450
BLS: .long 0x0C4C24EC
BRC: .long 0x0C4B7C9C
; once per game step, before the enemies move: this game's bomb would fly on until it's near the player and brake half as hard
bombs:
  mov.l BGT,r1
  mov.l @r1,r0
  mov.l BGL,r2
  mov.l @r2,r3
  cmp/eq r0,r3
  bt bb9
  mov.l r0,@r2
  mov.l BRC2,r4
  mov.w bN,r5
bb1:
  mov.l @r4,r0
  tst r0,r0
  bt bb8
  mov.l @(8,r4),r0
  cmp/eq #1,r0
  bf bb8
  mov.l @(12,r4),r0
  cmp/eq #64,r0         ; going off
  bt bb8
  mov.w bAA2,r0
  mov.b @(r0,r4),r1
  mov.l @(16,r4),r2
  mov #4,r3
  tst r1,r1
  bt bb3
  add #-1,r1
  mov.b r1,@(r0,r4)
  tst r1,r1
  bt bb2
  cmp/ge r3,r2
  bf bb8
  mov #0,r2
  bra bb8
  mov.l r2,@(16,r4)
bb2:
  bra bb4
  mov.l r3,@(16,r4)
bb3:
  cmp/ge r3,r2
  bf bb8
bb4:
  mov.w b9C,r0
  mov.l @(r0,r4),r1
  mov.w bK,r2
  .word 0x0217          ; mul.l r1,r2
  sts macl,r1
  .word 0x4119          ; shlr8 r1
  shlr2 r1
  shlr2 r1
  mov.l r1,@(r0,r4)     ; x F7C/1000, and the game's own x F8/100 makes F0/100
bb8:
  mov.w bC8,r0
  dt r5
  bf/s bb1
  add r0,r4
bb9:
  rts
  nop
bN: .word 192
bAA2: .word 0xaa
b9C: .word 0x9c
bK: .word 0xf7c
bC8: .word 0xc8
  .align 4
BGT: .long 0x0C4857C4
BGL: .long bstep
BRC2: .long 0x0C4B7C9C
bstep: .long 0
sparks:
  mov.l @(4,r15),r0
  add #{OFF},r0
  mov.l r0,@(4,r15)
  mov.l SPK,r0
  jmp @r0
  nop
  .align 4
SPK: .long 0x0C0D9870
; debris: x, y, layer, number (Pink Sweets also aims it; this game's flies everywhere)
debris:
  sts.l pr,@-r15
  mov.l r7,@-r15
  add #{OFF},r6
  mov.l r6,@-r15
  mov r5,r6
  mov r4,r5
  mov #0,r4
  mov.l DEB,r0
  jsr @r0
  mov #0,r7
  add #8,r15
  lds.l @r15+,pr
  rts
  nop
smoke:
  mov.l SMK,r0
  jmp @r0
  add #{OFF},r6
  .align 4
DEB: .long 0x0C0D8A50
SMK: .long 0x0C0D9F20
; claim one slot, handing over the address of its private record
claimp:
  sts.l pr,@-r15
  bsr claim
  mov #1,r4
  lds.l @r15+,pr
  tst r0,r0
  bt cp9
  mov.l CPV,r1
  mov.w @r1,r1
  mov.w cpC,r0
  .word 0x0107
  sts macl,r1
  mov.l CPS,r0
  add r0,r1
  mov.l CPL,r0
  mov.l r1,@r0
  mov #1,r0
cp9:
  rts
  nop
cpC: .word 0xcc
  .align 4
CPV: .long {V(0x0c42389e):#x}
CPS: .long {SHADOW:#x}
CPL: .long {V(0x0c4a1d88):#x}
; the missile's smoke: reserve 12 puffs, tie each to the missile, then set one down per frame
trail:
  sts.l pr,@-r15
  mov.l TRA,r0
  jsr @r0
  mov #1,r4
  tst r0,r0
  bt tr9
  mov.l TRF,r1
  mov.l TRT,r2
  mov #12,r3
tr1:
  mov.l @r1+,r0
  mov.l r0,@r2
  dt r3
  bf/s tr1
  add #4,r2
  mov #1,r0
tr9:
  lds.l @r15+,pr
  rts
  nop
  .align 4
TRA: .long 0x0C0D9B80
TRF: .long 0x0C515CDC
TRT: .long {V(0x0c4aead4):#x}
trailn:
  mov.l r8,@-r15
  mov.l r9,@-r15
  sts.l pr,@-r15
  mov.l r5,@-r15
  bsr flush
  nop
  mov.l TRV,r1
  bsr recs
  mov.w @r1,r4
  mov r9,r4
  mov.l @r15+,r5
  mov #1,r6
  mov.l TRC,r7
  mov.l TRN,r0
  jsr @r0
  nop
  lds.l @r15+,pr
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
  .align 4
TRV: .long {V(0x0c42389e):#x}
TRC: .long 0x0040C040
TRN: .long 0x0C0D96D0
trailu:
  mov r4,r3
  add #0x58,r3
  mov.w @r3,r0
  add #1,r0
  mov #11,r1
  cmp/gt r1,r0
  bf tu1
  mov #0,r0
tu1:
  mov.w r0,@r3
  shll2 r0
  add #8,r3
  add r0,r3
  mov.l @r3,r3
  mov.l @r4,r0
  mov #16,r1
  and r1,r0
  mov.l @r3,r1
  or r0,r1
  mov.l TUF,r0
  or r0,r1
  mov.l r1,@r3
  mov.l r5,@(32,r3)
  mov.l r6,@(36,r3)
  mov.l r7,@(40,r3)
  mov.l @r15,r0
  mov.l r0,@(44,r3)
  mov #0,r0
  mov.l r0,@(16,r3)
  mov.l TUZ,r0
  mov.l r0,@(48,r3)
  mov.w tuL,r0
  mov.b @(r0,r4),r0
  add #{OFF},r0
  add #88,r3
  rts
  mov.b r0,@r3
tuL: .word 0xc4
  .align 4
TUF: .long 0x40000000
TUZ: .long 0x0200C0C0
'''
    YELL=''
    for n,ps in enumerate(c.get('yells',[])):       # r4 = the sound: a line, with its window
        v=next((v for v in pink_sweets.VOICES if v[0]==ps),None)
        if not v:       # no room for it: not heard
            YELL+=f"  mov.w YL{n},r0\n  cmp/eq r0,r4\n  bf yn{n}\n  rts\n  nop\nYL{n}: .word {ps:#x}\n  .align 4\nyn{n}:\n"; continue
        YELL+=f"  mov.w YL{n},r0\n  cmp/eq r0,r4\n  bf yn{n}\n  mov.w YV{n},r4\n  mov.l YG{n},r0\n  jmp @r0\n  nop\nYL{n}: .word {ps:#x}\nYV{n}: .word {v[1]|v[3]<<8:#x}\n  .align 4\nYG{n}: .long {RES+48:#x}\nyn{n}:\n"
    SRC=f'''
ret0:
  rts
  mov #0,r0
ret1:
  rts
  mov #1,r0
; ---- set r8 = private record, r9 = game record of slot r4 (uses r0,r1) ----
recs:
  mov.w kCC,r0
  mov r4,r1
  .word 0x0107
  sts macl,r8
  mov.l kSH,r0
  add r0,r8
  mov.w kC8,r0
  .word 0x0107
  sts macl,r9
  mov.l kAR,r0
  rts
  add r0,r9
kCC: .word 0xcc
kC8: .word 0xc8
  .align 4
kSH: .long {SHADOW:#x}
kAR: .long 0x0C4B7C9C
; ---- game -> private: flags and health; both players ----
pull:
  mov.l @r9,r0
  mov.l r0,@r8
  mov r8,r1
  add #0x44,r1
  mov r9,r2
  add #0x44,r2
  mov.w @r2,r0
  mov.w r0,@r1
{laserflag}  mov.l kPL,r1
  mov.l kPV,r2
  mov #2,r3
pl1:
  mov.l @r1,r0
  mov.l r0,@r2
  mov.l @(28,r1),r0
  mov.l r0,@(24,r2)
  mov.l @(32,r1),r0
  mov.l r0,@(28,r2)
  mov.w k24c,r0
  add r0,r1
  mov.w k2b8,r0
  dt r3
  bf/s pl1
  add r0,r2
  rts
  nop
k24c: .word 0x24c
k2b8: .word 0x2b8
kA8b: .word 0xa8
kB0b: .word 0xb0
  .align 4
LSTa: .long {LAST:#x}
kPL: .long 0x0C510B28
kPV: .long {V(0x0c49c5dc):#x}
; ---- private -> game ----
push:
{copy}{expush}  mov r8,r1
  add #0x40,r1
  mov r9,r2
  add #0x40,r2
  mov.l @r1,r0
  mov.l r0,@r2
  mov.w @(4,r1),r0
  add #4,r2
  mov.w r0,@r2
  mov.w kC4,r0
  mov.b @(r0,r8),r1
  add #{OFF},r1
  exts.b r1,r1
  cmp/pz r1
  bt pok        ; a layer of 128 or more would write far outside the drawing lists: use the ground's
  mov.l GLY,r1
  mov.b @r1,r1
pok:
  mov.w kC0,r0
  .word 0x0914
{ground}{angle}  rts
  nop
kC4: .word 0xc4
kC0: .word 0xc0
k9A: .word 0x9a
k92b: .word 0x92
kB0: .word 0xb0
kA8: .word 0xa8
  .align 4
GLY: .long 0x0C515C18
{groundk}{layers}; ---- row entries of this game's enemy table ----
upd:
  mov.l UPD,r1
  bra run
  nop
kill:
  mov.l KIL,r1
run:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  sts.l pr,@-r15
  mov r4,r10
  mov.l r1,@-r15
  bsr recs
  nop
  bsr pull
  nop
  bsr layers
  nop
  mov.l VTK,r0
  jsr @r0
  nop
{bombrun}  mov.l @r15+,r1
{exrun}  jsr @r1
  mov r10,r4
{lasput}  bsr push
  nop
  bsr flush
  nop
{killroot}  lds.l @r15+,pr
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
{killrootl}kB0c: .word 0xb0
  .align 4
LSTb: .long {LAST:#x}
UPDx: .long {V(UPDATE):#x}
{XROUT}VTK: .long VOICETK
UPD: .long {V(UPDATE):#x}
KIL: .long {V(KILL):#x}
init:
{initcode}spawn:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  sts.l pr,@-r15
  mov.l RDY,r0
  jsr @r0
  mov #{ETYPE:#x},r4
  tst r0,r0
  bt no
  mov.l VTY,r1
  mov #{PSTYPE:#x},r0
  mov.w r0,@r1
  mov.l YPS,r1
  mov.w @r1,r0
  mov.l VYP,r1
  mov.w r0,@r1
  mov.l BL2,r0
  jsr @r0
  nop
{exinit}  bsr layers
  nop
  mov.l SPW,r0
  jsr @r0
  nop
  tst r0,r0
  bt no
  bsr flush
  nop
  mov.l GON,r1
  mov #0,r0
  mov.l r0,@r1
  mov.l BMS,r1
  mov.l r0,@r1
  bra yes
  mov #1,r0
no:
  mov #0,r0
yes:
  lds.l @r15+,pr
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
  .align 4
RDY: .long 0x0C06C040
GON: .long 0x0C51090C
BMS: .long boomed
BL2: .long {V(BUILD):#x}
{XBL}VTY: .long {V(0x0c3d64ac):#x}
YPS: .long 0x0C485196
VYP: .long {V(0x0c3b0b02):#x}
SPW: .long {V(SPAWN):#x}
; ---- switch on the game slots claimed since the last call, once their private records are filled in (at the start of a fight, and
; for parts that break off later: without this the next copy from the game would clear them) ----
flush:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  sts.l pr,@-r15
  mov.l PDN,r1
  mov.l @r1,r10
  tst r10,r10
  bt fl9
  mov #0,r0
  mov.l r0,@r1
  mov.l PDL,r11
fl1:
  mov.l @r11,r4
  bsr recs
  mov.l @r11,r4
  mov #{ETYPE:#x},r0
  mov.l r0,@(8,r9)
  mov.l @(8,r8),r0
  mov.l r0,@(12,r9)
  mov.l @(12,r8),r0
  mov.l r0,@(16,r9)
{exnew}  mov.l INI,r0
  jsr @r0
  mov.l @r11,r4
{exflush}  mov.l HLT,r0
  jsr @r0
  mov.l @r11,r4
  mov.w k90,r0
  mov.w @(r0,r8),r1
  mov.w k80,r0
  mov.l r1,@(r0,r9)
  mov.w k92,r0
  mov.w @(r0,r8),r1
  mov.w k84,r0
  mov.l r1,@(r0,r9)
  mov.w k92,r0
  mov.w k100,r1
  mov.w r1,@(r0,r9)
{setlayer}{lasflush}  bsr push
  add #4,r11
  dt r10
  bf fl1
fl9:
  lds.l @r15+,pr
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
k80: .word 0x80
k84: .word 0x84
k90: .word 0x90
k92: .word 0x92
k100: .word 0x100
kCB: .word 0xcb
kB0d: .word 0xb0
  .align 4
LSTc: .long {LAST:#x}
{XSLS}PDN: .long pend
PDL: .long pendlist
INI: .long 0x0C082C00
HLT: .long 0x0C082D40
; ---- claim n game slots and hand the list over as 16-bit numbers; the private records start empty ----
claim:
  sts.l pr,@-r15
  mov.l r4,@-r15
  bsr flush
  nop
  mov.l @r15,r4
  mov.l CLM,r0
  jsr @r0
  nop
  mov.l @r15+,r4
  tst r0,r0
  bt cl9
  mov.l CLS,r1
  mov.l CLV,r2
cl1:
  mov.l @r1+,r3
  mov.w r3,@r2
  add #2,r2
  mov.l CPN,r6
  mov.l @r6,r0
  add #1,r0
  mov.l r0,@r6
  shll2 r0
  add r6,r0
  mov.l r3,@r0
  mov.w cCC,r0
  .word 0x0307
  sts macl,r3
  mov.l CSH,r0
  add r0,r3
  mov #51,r5
  mov #0,r0
cl2:
  mov.l r0,@r3
  dt r5
  bf/s cl2
  add #4,r3
  dt r4
  bf cl1
  mov #1,r0
cl9:
  lds.l @r15+,pr
  rts
  nop
cCC: .word 0xcc
  .align 4
CPN: .long pend
CLM: .long 0x0C082160
CLS: .long 0x0C4C24EC
CLV: .long {V(0x0c42389e):#x}
CSH: .long {SHADOW:#x}
; ---- base health of a part, not scaled by rank (as in Matsuri) ----
health:
  mov.w cCC2,r0
  .word 0x0407
  sts macl,r1
  mov.l CSH2,r0
  add r0,r1
  mov.l @(8,r1),r2
  shll2 r2
  shll2 r2
  mov.l @(16,r1),r0
  add r0,r2
  add #0x44,r1
  mov.w @(14,r2),r0
  mov.w r0,@r1
  mov.l @(4,r2),r0
  mov.l r0,@(4,r1)
  mov.l @(8,r2),r0
  rts
  mov.l r0,@(8,r1)
cCC2: .word 0xcc
  .align 4
CSH2: .long {SHADOW:#x}
; ---- sounds: numbers differ per game; these are the ones Matsuri uses in the same places ----
sound:
  mov #0x4e,r0
  cmp/eq r0,r4
  bf sn0
; the end of the robot (Pink Sweets only plays the sound): this game's big boss explosion as well, as in Matsuri.
; r14 points to the slot number. Once per boss: some keep playing the sound on every frame while they burn, and that many
; explosions at a time overflow the game's drawing list.
  mov.l BMP,r1
  mov.l @r1,r0
  tst r0,r0
  bf sn9
  mov #1,r0
  mov.l r0,@r1
  sts.l pr,@-r15
  bsr boom
  mov.l @r14,r4
  lds.l @r15+,pr
  mov #0x4e,r4
sn0:
{YELL}  mov.l SNT,r1
sn1:
  mov.b @r1+,r0
  tst r0,r0
  bt sn9
  cmp/eq r0,r4
  bt/s sn2
  mov.b @r1+,r0
  bra sn1
  nop
sn2:
  mov r0,r4
  mov.l SND,r0
  jmp @r0
  nop
sn9:
  rts
  nop
  .align 4
SNT: .long sndtab
BMP: .long boomed
boomed: .long 0
pend: .long 0
pendlist: .long {', '.join(['0']*(c['slots']+8))}
SND: .long 0x0C088CC0
sndtab: .word 0x2e4c, 0x4e71, 0x2d4b, 0x4c3c, 0x2c4a, 0x4941{', 0x4a3e, 0x4840, 0x4b3d' if XS else ''}, 0
; ---- big boss explosion at slot r4 ----
boom:
  mov.l r8,@-r15
  mov.l r9,@-r15
  sts.l pr,@-r15
  bsr recs
  nop
  mov #12,r0
  mov.l r0,@-r15
  mov.l BXD,r0
  mov.l r0,@-r15
  mov #0x74,r0
  mov.l r0,@-r15
  mov.l @(44,r8),r5
  mov.l @(48,r8),r6
  mov #0,r7
  mov.l BXF,r0
  jsr @r0
  mov #0,r4
  add #12,r15
  lds.l @r15+,pr
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
; a boss whose own code has no such moment: destroyed, then the explosion
killboom:
  sts.l pr,@-r15
  mov.l r4,@-r15
  mov.l KLB,r0
  jsr @r0
  nop
  bsr boom
  mov.l @r15+,r4
  lds.l @r15+,pr
  rts
  nop
  .align 4
KLB: .long {V(KILL):#x}
BXF: .long 0x0C0DBFA0
BXD: .long 0x0C102F20
; ---- needles flying in formation: (kind,x,y,angle,speed,pattern), pattern = count, then along/across per needle ----
needl:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  mov.l r12,@-r15
  mov.l r13,@-r15
  mov.l r14,@-r15
  sts.l pr,@-r15
  mov.l @(32,r15),r13
  mov.l @(36,r15),r12
  mov r4,r8
  mov r5,r9
  mov r6,r10
  mov r7,r11
  mov.w @r12+,r14
nd1:
  mov.l r13,@-r15
  mov r8,r4
  mov r9,r5
  mov r10,r6
  mov.l NSH,r0
  jsr @r0
  mov r11,r7
  add #4,r15
  tst r0,r0
  bt nd9
  mov.l NLS,r1
  mov.l @r1,r1
  mov.l r1,@-r15
  mov.w @r12+,r0
  shll8 r0
  exts.w r0,r0
  mov.l r0,@-r15
  mov.w @r12+,r0
  shll8 r0
  exts.w r0,r0
  mov.l r0,@-r15
; across the screen: cos(speed) + 4 (cos(along) - sin(across))
  mov.l NCO,r0
  mov.l @(4,r15),r5
  jsr @r0
  mov r11,r4
  mov.l r0,@-r15
  mov.l NSI,r0
  mov.l @(4,r15),r5
  jsr @r0
  mov r11,r4
  mov.l @r15+,r1
  sub r0,r1
  shll2 r1
  mov.l r1,@-r15
  mov.l NCO,r0
  mov r13,r5
  jsr @r0
  mov r11,r4
  mov.l @r15+,r1
  add r1,r0
  mov.l @(8,r15),r2
  mov.l r0,@(56,r2)
; sin(speed) + 4 (sin(along) + cos(across))
  mov.l NSI,r0
  mov.l @(4,r15),r5
  jsr @r0
  mov r11,r4
  mov.l r0,@-r15
  mov.l NCO,r0
  mov.l @(4,r15),r5
  jsr @r0
  mov r11,r4
  mov.l @r15+,r1
  add r0,r1
  shll2 r1
  mov.l r1,@-r15
  mov.l NSI,r0
  mov r13,r5
  jsr @r0
  mov r11,r4
  mov.l @r15+,r1
  add r1,r0
  mov.l @(8,r15),r2
  mov.l r0,@(60,r2)
  add #12,r15
  dt r14
  bf nd1
nd9:
  lds.l @r15+,pr
  mov.l @r15+,r14
  mov.l @r15+,r13
  mov.l @r15+,r12
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  rts
  mov #1,r0
  .align 4
NSH: .long 0x0C0D43D0
NLS: .long 0x0C63FCF8
NCO: .long 0x0C069250
NSI: .long 0x0C0691F0
; ---- bullets: only from inside the screen, as in Pink Sweets; arguments pass straight through ----
shot1:
  mov.l SH1,r3
  bra shot
  nop
shotn:
  mov.l SHN,r3
  bra shot
  nop
needles:
  mov.l SHF,r3
  bra shot
  nop
shot2n:
  mov.l SH2,r3
  bra shot
  nop
shot3:
  mov.l SH3,r3
  bra shot
  nop
shot2:
  mov.l SH2S,r3
  bra shot
  nop
; Pink Sweets: x, y, angle, speed, list (count, angles) with no kind; here one call per bullet
; lightning: this game's own (unused) call loads the muzzle pictures of the wrong kind
las8:
  mov.l r4,@-r15
  mov.l r5,@-r15
  mov.l r6,@-r15
  mov.l r7,@-r15
  sts.l pr,@-r15
  mov.l LRD,r0
  jsr @r0
  mov #8,r4
  lds.l @r15+,pr
  mov.l @r15+,r7
  mov.l @r15+,r6
  mov.l @r15+,r5
  mov.l @r15+,r4
  tst r0,r0
  bf las8b
  rts
  nop
las8b:
  sts.l pr,@-r15
  mov.l @(12,r15),r0
  mov.l r0,@-r15
  mov.l @(12,r15),r0
  mov.l r0,@-r15
  mov.l @(12,r15),r0
  mov.l r0,@-r15
  mov.l r7,@-r15
  mov r6,r7
  mov r5,r6
  mov r4,r5
  mov.l LMK,r0
  jsr @r0
  mov #8,r4
  add #16,r15
  lds.l @r15+,pr
  rts
  nop
  .align 4
LRD: .long 0x0C0D9FE0
LMK: .long 0x0C0D4C90
shot4:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  mov.l r12,@-r15
  mov.l r13,@-r15
  sts.l pr,@-r15
  mov r4,r8
  mov r5,r9
  mov r6,r10
  mov r7,r11
  mov.l @(28,r15),r12
  mov.w @r12+,r13
s41:
  mov.w @r12+,r6
  add r10,r6
  exts.w r6,r6
  mov r8,r4
  mov r9,r5
  mov r11,r7
  mov.l SH4,r0
  jsr @r0
  nop
  dt r13
  bf s41
  lds.l @r15+,pr
  mov.l @r15+,r13
  mov.l @r15+,r12
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  rts
  mov #1,r0
; a part blows up: this game's explosion for slot r4, then the slot goes
partdie:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r4,@-r15
  sts.l pr,@-r15
  mov.l PDX,r0
  jsr @r0
  nop
  mov.l @(4,r15),r4
  bsr recs
  nop
  mov #0,r0
  mov.l r0,@r8
  mov.l r0,@r9
  lds.l @r15+,pr
  mov.l @r15+,r4
  mov.l @r15+,r9
  rts
  mov.l @r15+,r8
  .align 4
SH2S: .long 0x0C0D3340
SH4: .long 0x0C0D4AC0
{ringcode}PDX: .long 0x0C0854E0
shotscr:
  mov.l SHC,r3
  bra shot
  nop
shots:
  mov.l SHS,r3
shot:
  mov.l SX,r0
  add r5,r0
  mov.l SXM,r1
  cmp/hi r1,r0
  bt off
  mov.l CAM,r1
  mov.l @r1,r1
  mov r6,r0
  sub r1,r0
  mov.l SY,r1
  add r1,r0
  mov.l SYM,r1
  cmp/hi r1,r0
  bt off
  jmp @r3
  nop
off:
  rts
  mov #0,r0
  .align 4
SX: .long 0xFF800000
SXM: .long 0x00C00000
CAM: .long 0x0C53EDE0
SY: .long 0xFFF80000
SYM: .long 0x00E00000
SH1: .long 0x0C0D2A40
SHN: .long 0x0C0D2B40
SHS: .long 0x0C0D44F0
SH2: .long 0x0C0D34B0
SH3: .long 0x0C0D3E50
SHF: .long needl
SHC: .long 0x0C0D43D0
; ==== round portrait: Pink Sweets picture cutin2(1), in this game's picture objects (stride 120), number 2E as in Matsuri ====
portrait:
  sts.l pr,@-r15
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  mov.l pCAN,r0
  mov.l pCNF,r4
  jsr @r0
  nop
  mov.l pGON,r1
  mov #1,r0
  mov.l r0,@r1
{hush}  mov.l pRDY,r0
  jsr @r0
  mov #0x2e,r4
  tst r0,r0
  bt pt9
  mov.l pCLM,r0
  jsr @r0
  mov #4,r4
  tst r0,r0
  bt pt9
  mov.l pLST,r11
  mov.l pROW,r9
  mov #4,r10
pt1:
  mov.l @r11+,r4
  mov #120,r1
  .word 0x0417
  sts macl,r8
  mov.l pOBJ,r0
  add r0,r8
  mov.l @r9+,r0
  mov.l r0,@r8
  mov #0x2e,r0
  mov.l r0,@(4,r8)
  mov.l @r9+,r0
  mov.l r0,@(8,r8)
  mov.l @r9+,r0
  mov.l r0,@(12,r8)
  mov.l pINI,r0
  jsr @r0
  nop
  mov.l pLST,r0
  mov.l @r0,r0
  mov r8,r1
  add #0x64,r1
  mov.l r0,@r1
  mov.l @r9+,r0
  mov.l r0,@(0x2c,r8)
  mov.l r0,@(0x34,r8)
  mov.l @r9+,r0
  mov.l r0,@(0x30,r8)
  mov.l r0,@(0x38,r8)
  mov.l @r9+,r0
  mov.l r0,@(0x3c,r8)
  mov r8,r1
  add #0x40,r1
  mov #7,r0
  mov.b r0,@r1
  add #8,r1
  mov.l r1,@(0x24,r8)
  mov #0,r0
  mov.l r0,@r1
  mov.l r0,@(4,r1)
  mov #0x7f,r0
  add #16,r1
  mov.b r0,@r1
  add #6,r1
  mov.l @r9+,r0
  mov.w r0,@r1
  dt r10
  bf pt1
; 'a portrait is showing': the robot's destruction script holds the big explosions until it has gone
  mov.l pSHW,r1
  mov #1,r0
  mov.b r0,@r1
; the boss's last words (`voice` in the resident part)
  mov.l pVPL,r0
  mov.l pVID,r4
  jsr @r0
  nop
pt9:
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  lds.l @r15+,pr
  rts
  mov #1,r0
  .align 4
pCAN: .long 0x0C086FD0
pSHW: .long 0x0C515C38
pCNF: .long 0x40000000
pGON: .long 0x0C51090C
{hushp}pRDY: .long 0x0C06C220
pCLM: .long 0x0C080E30
pLST: .long 0x0C4C24EC
pROW: .long picrows
pVPL: .long VOICEFN
pVID: .long VOICEID
pOBJ: .long 0x0C52B648
pINI: .long 0x0C080C30
; flags, part, frame, x, y, blend|alpha, flags2 : portrait frame (root), portrait on top, cracked glass, ring
picrows: .long 0xC0000000,1,1,0x00F00000,0x00A00000,0x00000000,0x40, 0xC0000000,1,0,0,0,0x0000FFFF,0, 0xC0000000,3,0,0,0,0x02070000,0, 0xC0000000,0,0,0,0,0,0
; ---- one step of a piece, r4 = object number ----
picupd:
  sts.l pr,@-r15
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov r4,r10
  mov #120,r1
  .word 0x0417
  sts macl,r8
  mov.l uOBJ,r0
  add r0,r8
  mov.l @(8,r8),r0
  cmp/eq #1,r0
  bf pu_child
  mov.l @(12,r8),r0
  cmp/eq #1,r0
  bf pu_child
; root: fixed on screen (and the voice's turn)
  mov.l uVGO,r0
  jsr @r0
  nop
  mov.l @(0x34,r8),r0
  mov.l r0,@(0x2c,r8)
  mov.l uCAM,r1
  mov.l @r1,r0
  shlr16 r0
  shll8 r0
  shll8 r0
  mov.l @(0x38,r8),r1
  add r1,r0
  mov.l r0,@(0x30,r8)
  mov r8,r1
  add #0x74,r1
  mov.b @r1,r0
  mov r8,r2
  add #0x48,r2
  cmp/eq #0,r0
  bt ro_grow
  cmp/eq #1,r0
  bt ro_w1
  cmp/eq #2,r0
  bt ro_sync
  cmp/eq #3,r0
  bt ro_w2
; 4: shrink and go
  mov.l @r2,r0
  add #-16,r0
  mov.l r0,@r2
  mov.l r0,@(4,r2)
  tst r0,r0
  bf pu_end
  mov.l uSHW,r1
  mov.b r0,@r1
  bra pu_del
  nop
  .align 4
uSHW: .long 0x0C515C38
uVGO: .long VOICEGO
ro_grow:
  mov.l @r2,r0
  add #16,r0
  mov.l r0,@r2
  mov.l r0,@(4,r2)
  mov.w u100,r3
  cmp/eq r3,r0
  bt pu_next
  bra pu_end
  nop
ro_sync:
  mov.b @(1,r1),r0
  tst #1,r0
  bt pu_next
  bra pu_end
  nop
ro_w1:
  mov #1,r3
  bra ro_wait
  nop
ro_w2:
  mov #2,r3
ro_wait:
  mov.b @(3,r1),r0
  add #1,r0
  mov.b r0,@(3,r1)
  cmp/eq #30,r0
  bf pu_end
  mov #0,r0
  mov.b r0,@(3,r1)
  mov.b @(1,r1),r0
  or r3,r0
  mov.b r0,@(1,r1)
pu_next:
  mov.b @r1,r0
  add #1,r0
  mov.b r0,@r1
pu_end:
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  lds.l @r15+,pr
  rts
  nop
pu_del:
  mov #0,r0
  bra pu_end
  mov.l r0,@r8
; the other pieces follow the root: place, size, and go when it goes
pu_child:
  mov.l uPAR,r0
  jsr @r0
  mov r10,r4
  cmp/pz r0
  bf pu_del
  mov #120,r1
  .word 0x0017
  sts macl,r9
  mov.l uOBJ,r0
  add r0,r9
  mov.l @(0x2c,r9),r0
  mov.l r0,@(0x2c,r8)
  mov.l @(0x30,r9),r0
  mov.l r0,@(0x30,r8)
  mov r8,r1
  add #0x48,r1
  mov r9,r2
  add #0x48,r2
  mov.l @r2,r0
  mov.l r0,@r1
  mov.l @(4,r2),r0
  mov.l r0,@(4,r1)
  add #0x2c,r1
  add #0x2d,r2
  mov r8,r3
  add #0x3e,r3
  mov.l @(8,r8),r0
  tst r0,r0
  bt ch_ring
  cmp/eq #1,r0
  bf ch_glass
  mov.b @r1,r0
  tst r0,r0
  bf ch_fade
  mov.b @r2,r0
  tst #1,r0
  bt pu_end
  mov.w u204,r0
  mov r8,r3
  add #0x3c,r3
  mov.w r0,@r3
  bra pu_next
  nop
ch_fade:
  mov.b @r3,r0
  extu.b r0,r0
  mov #16,r5
  cmp/hi r5,r0
  bf ch_gone
  add #-16,r0
  mov.b r0,@r3
  mov.b r0,@(1,r3)
  bra pu_end
  nop
ch_gone:
  mov.b @r2,r0
  mov #-2,r5
  and r5,r0
  mov.b r0,@r2
  bra pu_del
  nop
ch_glass:
  mov.b @r1,r0
  tst r0,r0
  bf ch_gl1
  mov.b @r2,r0
  tst #2,r0
  bt pu_end2
  bra pu_next
  nop
ch_gl1:
  cmp/eq #1,r0
  bf pu_end2
  mov.b @r3,r0
  add #16,r0
  mov.b r0,@r3
  extu.b r0,r0
  mov.w uC0,r5
  cmp/hs r5,r0
  bf pu_end2
  mov.b @r2,r0
  mov #-3,r5
  and r5,r0
  mov.b r0,@r2
  bra pu_next
  nop
pu_end2:
  bra pu_end
  nop
ch_ring:
  mov.l @(12,r8),r0
  add #3,r0
  mov #15,r1
  and r1,r0
  mov.l r0,@(12,r8)
  mov.l uRED,r0
  jsr @r0
  mov r10,r4
  bra pu_end
  nop
u100: .word 0x100
u204: .word 0x204
uC0: .word 0xc0
  .align 4
uOBJ: .long 0x0C52B648
uCAM: .long 0x0C53EDE0
uPAR: .long 0x0C080D50
uRED: .long 0x0C080CE0
; ---- (kind,x,y,prio,[angle,speed]) -> (x,y,prio,angle,[speed]) ----
missile:
  mov r5,r4
  mov r6,r5
  mov #{PRIO+1},r6
  mov.l @r15,r7
  mov.l @(4,r15),r0
  sts.l pr,@-r15
  mov.l r0,@-r15
  mov.l MIS,r0
  jsr @r0
  nop
  add #4,r15
  lds.l @r15+,pr
  rts
  nop
  .align 4
MIS: .long 0x0C0D0AA0
{SHOTT}{STAGE5}'''
    lab={}
    SRC=re.sub(r'@\((0x[0-9a-f]+),r',lambda m:'@(%d,r'%int(m.group(1),16),SRC)
    def sheetlist(q):
        L=[]
        while g.u16(q): L.append(g.u16(q)); q+=2
        return L
    SL=sheetlist(c['sheets'])
    own=c.get('nums',{}); low=min(x&0x3ff for x in SL if x&0x3ff not in own)
    num=lambda x,nums: nums.get(x&0x3ff,c['first']+(x&0x3ff)-low)|(x&0xc00)<<1      # variants: 400/800 there, 800/1000 here
    SL=[num(x,own) for x in SL]
    for X in XS:        # the launched enemies' sheets: loaded with the boss's; their own lists only for their records
        X['list']=[num(x,X['nums']) for x in sheetlist(X['sheets'])]; X['at']=0; SL+=[x for x in X['list'] if x not in SL]
    if c is BOSSES[EARLY_BOSS]: SL.sort(key=lambda x: x&0x800)      # mirrored pages last: they load early (EARLY5)
    if GAPS:
        SHEETS=fit(2*len(SL)+4,room); PB=fit(0x300,room); end=max(org,ADP+ADPLEN,SHEETS+2*len(SL)+4,PB+0x300)
        if XS:
            for X in XS: X['at']=fit(2*len(X['list'])+4,room); end=max(end,X['at']+2*len(X['list'])+4)
            PARTS=fit(16*NPARTS,room); end=max(end,PARTS+16*NPARTS)
    n=[v[1] for v in pink_sweets.VOICES].index(c['voice']); vid=[v[1]|v[3]<<8 for v in pink_sweets.VOICES[n:n+5]]
    SRC=SRC.replace('VOICETK',hex(RES+24))
    asm=SRC.replace('VOICEFN',hex(RES)).replace('VOICEGO',hex(RES+4)).replace('VOICEID',hex(vid[0]))
    for X in XS: asm=re.sub(r'\bXSHEETS%d\b'%X['n'],hex(X['at']-2),asm)
    if only: asm=prune(asm,only)
    acode,lab=Asm(ADP|ADPM).assemble(asm); lab=Used(lab)
    if GAPS: assert len(acode)<=ADPLEN,('adapters need',hex(len(acode)))
    else:
        end=ADP+len(acode); SHEETS=(end+15)&~15; end=SHEETS+2*len(SL)+4
        PB=(end+15)&~15; end=PB+0x300
    img=bytearray(end-ORG); unk=collections.Counter()
    for a,b,n in MAP[:len(bl)+len(DATA)]: img[n-ORG:n-ORG+b-a]=D[a-B:b-B]
    done=set()
    for f,(lo,e,v) in fns.items():
        for a in v:
            w=g.u16(a)
            if w>>12==0xd:
                p=(a&~3)+4+(w&255)*4
                if p in done: continue
                done.add(p); x=g.u32(p)
                if 0x0c000000<=x<0x0d000000:
                    r=lab['portrait'] if (f,x)==(KILL,0x0c094990) else lab['killboom'] if p==c['boom'] else RES+36 if p in c.get('waitat',()) else rel(x)
                    if r is None: unk[x]+=1
                    else: struct.pack_into('>I',img,new(p)-ORG,r)
            if w>>12==0xb:
                d=w&0xfff; d-=(d&0x800)*2; t=a+4+2*d; assert new(t)-new(a)==t-a,'bsr leaves its block'
    flips=[]
    left=[]     # longs in copied data that look like addresses of something not copied
    for a,b in DATA:
        for p in range((a+3)&~3,b-3,4):
            x=g.u32(p)
            if 0x0c050000<=x<0x0c400000 or c.get('frames') and c['frames'][0]<=x<c['frames'][1]:
                r=rel(x)
                if r is not None: struct.pack_into('>I',img,new(p)-ORG,r)
                else: left.append((p,x))
            elif x>>30 and any(q<=x&0x3fffffff<e for q,e in DATA):      # a picture with its mirror bits (40000000, 80000000)
                struct.pack_into('>I',img,new(p)-ORG,x&0xc0000000|rel(x&0x3fffffff)&0x3fffffff); flips.append((p,x))
    img[ADP-ORG:ADP-ORG+len(acode)]=acode
    struct.pack_into('>%dH'%len(SL),img,SHEETS-ORG,*SL)
    if XS:
        for X in XS: struct.pack_into('>%dH'%len(X['list']),img,X['at']-ORG,*X['list'])
        T=b''.join(bytes(img[new(q['parts'])-ORG:new(q['parts'])-ORG+16*q['nparts']]) for q in [c]+XS); img[PARTS-ORG:PARTS-ORG+len(T)]=T
    # portrait tables: 4 part rows (16), frame lists (8 per frame), sprites with sheet numbers cut down to the 4 used, sheet list
    def u16s(a,n): return [g.u16(a+2*i) for i in range(n)]
    # nothing may still point into Pink Sweets: check every long the copied code loads, followed or not
    OURS={v for v in REPL.values() if isinstance(v,int)}|set(GAMEVAR.values())|{RES+36 for _ in c.get('waitat',())}
    for a,b,n in MAP[:len(bl)]:
        for x in range(n,n+b-a,2):
            w=struct.unpack_from('>H',img,x-ORG)[0]
            if w>>12!=0xd or (x-n+a)&~3 in done: continue       # (skip constants that only look like a load)
            q=(x&~3)+4+(w&255)*4
            if q+4>n+b-a: continue
            v=struct.unpack_from('>I',img,q-ORG)[0]
            ok=v in OURS or LAST<=v<LAST+0xc0 or ORG<=v&0x7fffffff<ORG+len(img) or SHADOW<=v<SHADOW+0x400
            assert ok or not 0x0c000000<=v<0x0c800000,'%x still loads the Pink Sweets address %x'%(x-n+a,v)
    IDX={0:0,1:1,2:2,7:3,14:c.get('who',4)}; pic=bytearray(0x300); fl=0x50; sp=0x50+8*19; box=new(0x0c106310); at=[]
    for k,a in enumerate(PIC):
        w=u16s(a,9) if k<16 else u16s(a,5); w[0]=w[0]&0xff00|IDX[w[0]&255]
        if k<16: w[4]=w[4]&0xff00|IDX[w[4]&255]
        struct.pack_into('>%dH'%len(w),pic,sp,*w); struct.pack_into('>II',pic,fl+8*k,PB+sp,box); at.append(PB+fl+8*k); sp+=2*len(w)
    struct.pack_into('>16I',pic,0,at[0],0,0,0, at[16],0,0,0, 0,0,0,0, at[18],0,0,0)
    sl=(sp+3)&~3; struct.pack_into('>%dH'%(len(c['pic'])+1),pic,sl,*c['pic'],0); assert sl+2*len(c['pic'])+2<=0x300
    img[PB-ORG:PB-ORG+0x300]=pic
    picrow=[0,PB,PB+sl,lab['picupd'],0,0,0,0]
    assert not unk, 'unresolved addresses: '+str([hex(x) for x in unk])
    row=[lab['init'],PARTS if XS else new(c['parts']),SHEETS,lab['upd'],lab['kill'],lab['spawn'],lab['spawn'],0]
    code=[(V(a),V(a)+b-a) for a,b,n in MAP[:len(bl)]]+[(ADP|ADPM,(ADP|ADPM)+len(acode))]
    info=dict(name=c['name'],limits=c['limits'],clock=c.get('clock',0xa0),stop=end,code=code,sheets=SL,etype=ETYPE,row=row,picrow=picrow,upd=lab['upd'],spawn=lab['spawn'],kill=lab['kill'],adapters=len(acode),left=left,flips=flips,used=lab.used)
    copies=[(n-ORG,a-B,b-a) for a,b,n in MAP[:len(bl)+len(DATA)]]
    p=PB+0x50+8*19
    for k,a in enumerate(PIC):
        n=18 if k<16 else 10; copies.append((p-ORG,a-B,n)); p+=n
    while len(img)%16: img.append(0)
    return bytes(img),info,copies


# ---- resident part ----
# where a stage's script waits for its regular boss (command FF0B), and our ending from there. Words: time, command.
# Stage 1: load the robot, wait for the regular boss to go, 40 frames (60 in Matsuri: the explosion slows this hardware
# down, and with 40 the robot arrives as soon as it does there), robot, wait for it to go, 1 s, then the usual end.
# Stage 2: as in Matsuri, first drop the graphics of enemies that don't come back, to make room.
DROP3 = 0x3b, 0x2a, 0x36, 0x4b
DROP4 = 0x29, 0x2b, 0x2c, 0x3d
DROP5 = 0x27, 0x29, 0x32, 0x35, 0x39, 0x4e
DROP5B = 0x54, 0x15          # stage 5's two bosses don't fit together: as in Matsuri, ours is loaded when the regular one is gone, in its place
EARLY5, EARLY5N = 0x52, 0    # but its mirrored pictures, which take longest (11 frames a page, 3 for others), already load in the regular boss's
                             # fight, through this borrowed enemy type (stage 3's boss), once the last small enemies are gone: over 60 pages stay free
                             # for that fight. EARLY5N: how many of the others load early too
TAIL = '0,0xff0b, 0,0xff04,60, 0,0xff16, 0,0xff05,0, 0,0xff06, 0,0xff00, 0x7fff'
ENDINGS = [
    (0x0C113856, '0,0xff0c,0x55, 0,0xff38,0x2e, 0,0xff0b, 0,0xff04,40, 0,0x55,0x200, ' + TAIL),
    (0x0C112086, ''.join('0,0xff37,%#x, ' % t for t in (3, 6, 0xf, 0x28, 0x2b, 0x2c, 0x2e, 0x32, 0x33, 0x36, 0x3e, 0x41, 0x43))
     + '0,0xff0c,0x55, 0,0xff38,0x2e, 0,0xff0b, 0,0xff04,240, 0,0x55,0x300, ' + TAIL),
    # The portrait and dialogue pictures (FF38) load before the second boss's: the first one speaks as she arrives
    # stage 3: the stars (0B), both bosses' pictures; the second FF0B after the first boss is where the second one's code comes in
    (0x0C112D52, ''.join('0,0xff37,%#x, ' % t for t in DROP3) + '0,0xff0c,0xb, 0,0xff0c,0x55, 0,0xff38,0x2e, 0,0xff0c,0x54, 0,0xff0b, 0,0xff04,60, 0,0x55,0x200, 0,0xff0b, '),
    (None, '0,0xff04,60, 0,0x54,0x200, ' + TAIL),
    # stage 4
    (0x0C114CB4, ''.join('0,0xff37,%#x, ' % t for t in DROP4) + '0,0xff0c,0xb, 0,0xff0c,0xa, 0,0xff0c,0x55, 0,0xff38,0x2e, 0,0xff0c,0x52, 0,0xff0b, 0,0xff04,90, 0,0x55,0x200, 0,0xff0b, '),
    (None, '0,0xff04,90, 0,0x52,0x200, 0,0xff0b, 0,0xff04,90, 0,0xff16, 0,0xff11,0x1c20, 0,0xff05,0, 0,0xff06, 0,0xff00, 0x7fff'),
    # stage 5: also the bombs (01) and the blue ball's sparks and rubble (FF24: effects 13, 16)
    (0x0C1161EE, ''.join('0,0xff37,%#x, ' % t for t in DROP5) + '0,0xff0c,%#x, ' % EARLY5 + '0,0xff0b, ' + ''.join('0,0xff37,%#x, ' % t for t in DROP5B) + '0,0xff0c,0x55, 0,0xff0c,0x1, 0,0xff38,0x2e, 0,0xff24,0x13, 0,0xff24,0x16, 0,0xff04,120, 0,0xff04,10, 0,0x55,0x200, ' + TAIL),
]

EARLY_BOSS = len(ENDINGS) - 1


def resident(parts, rom):
    """parts: (blob, info) per boss; rom: where each blob is in u4. Returns (code at RES, labels)."""
    dirs = ends = stubs = ''
    for i, (blob, info) in enumerate(parts):
        pos, text = ENDINGS[i]
        follows = i + 1 < len(parts) and ENDINGS[i + 1][0] is None      # a second boss comes after this one
        dirs += '  .long %s, ending%d, %#x, %d, %#x, %#x, %s\n' % ('swap%d' % i if pos is None else hex(pos), i, 0x80000000 | rom[i], len(blob) // 4,
                BOSSES[i]['org'], ROWS + 32 * info['etype'], '%#x, stub%d' % (ROWS + 32 * parts[i + 1][1]['etype'], i + 1) if follows else '%#x, stub_early' % (ROWS + 32 * EARLY5) if i == EARLY_BOSS else '0, 0')
        dirs += '  .long ' + ', '.join('%#x' % v for v in info['row'] + info['picrow']) + '\n'
        # spawnN: where the script stands during the last pause before the boss (build.py loads the shield's pictures then)
        a, b = re.fullmatch(r'(.*0,0xff04,\d+, )(0,0x5[245],0x[23]00, .*)', text).groups()
        ends += 'ending%d: .word %s\nspawn%d: .word %s\n' % (i, a.rstrip(', '), i, b.rstrip(', '))
        if follows: ends += 'swap%d: .word 0,0xff0b,0x7fff\n' % (i + 1)
        if i == EARLY_BOSS:
            stubs += 'stub_early: .long nothing, %#x, %#x, nothing, nothing, nothing, nothing, 0\n' % (info['row'][1], info['row'][2] + 2 * (sum(not x & 0x800 for x in info['sheets']) - EARLY5N))
        if pos is None:
            stubs += 'stub%d: .long nothing, %#x, stubs%d, nothing, nothing, nothing, nothing, 0\n' % (i, info['row'][1], i)
            stubs += 'stubs%d: .word %s, 0, 0\n  .align 4\n' % (i, ', '.join('%#x' % x for x in info['sheets']))
    V=[v[1]|v[3]<<8 for v in pink_sweets.VOICES]
    lines=''.join('  .word '+', '.join(map(hex,V[i+1:i+4]+[0]))+'\n' for i in range(0,4*len(BOSSES),4))
    return Asm(RES).assemble(f'''
; ---- play a boss's voice (r4 = sound number, volume << 8) ----
; Must stay first: the bosses call these five by address. `voice` is for the portrait and always gets its turn (it can play on
; two channels at once, louder than the chip's full volume; not used now). The chip ends a channel's current block (72 ms)
; before it starts another sound, which would put the two apart (an echo): they are silenced first and start some frames
; later, in `voicego` (every frame of the portrait). `line` is for what a boss says in the fight: if it's still talking, the
; next line waits (one, the latest). `linego` (every frame of the fight) starts it; the last entry drops it (the boss is
; destroyed). Entries +8 to +20: the boss changes phase, starts, arrives, is out of time (says nothing). Pink Sweets' bosses stand still until
; their first and third line have been said; here only the second stage 3 boss does, at a phase change ('waits'),
; and the last boss's head once it has come off ('waitat': the call that waits).
  bra voice
  nop
  bra voicego
  nop
  bra say
  mov #0,r4
  bra say
  mov #2,r4
  bra say
  mov #4,r4
  rts
  mov #1,r0
  bra linego
  nop
  mov.l VOL,r1
  mov #0,r0
  rts
  mov.l r0,@(8,r1)
; entry +36: is the boss still speaking, or is a line waiting? (r0: 0 = no). Bosses with 'waits' hold their fire for it
  mov.l VOL,r1
  mov.l @(8,r1),r0
  tst r0,r0
  bt linebusy
  rts
  nop
; entry +48: what a boss shouts with an attack (r4 = sound number, volume << 8)
  bra yell
  nop
voicego:
  mov.l VO9,r1
  mov.l @r1,r0
  tst r0,r0
  bt vog9
  add #-1,r0
  mov.l r0,@r1
  tst r0,r0
  bf vog9
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  sts.l pr,@-r15
  mov.l @(4,r1),r8
  mov.l @(8,r1),r9
  mov.l @(12,r1),r10
  bra vogo
  nop
vog9:
  rts
  nop
; the game's own checks: sound on, and in the attract mode only if it has sound (r0: 1 = play)
vochk:
  mov.l VO1,r1
  mov.l @r1,r0
  tst r0,r0
  bt voc9
  mov.l VO2,r1
  mov.b @r1,r0
  tst r0,r0
  bt voc1
  mov.l VO3,r1
  mov.l @r1,r0
  tst r0,r0
  bt voc9
voc1:
  mov #1,r0
voc9:
  rts
  nop
; is the last line still playing? (r0: its channel or 0)
linebusy:
  mov.l VOL,r1
  mov.l @(4,r1),r2
  tst r2,r2
  bt lb9
  mov #0x38,r0
  .word 0x0207          ; mul.l r0,r2
  sts macl,r3
  mov.l VO6,r0
  add r0,r3
  mov.l @r3,r0
  tst r0,r0
  bt lb9
  mov.l @r1,r0
  extu.b r0,r0
  mov.l @(4,r3),r3
  cmp/eq r0,r3
  bf lb9
  rts
  mov r2,r0
lb9:
  rts
  mov #0,r0
linego:
  mov.l VOL,r1
  mov.l @(8,r1),r4
  tst r4,r4
  bt lg9
  sts.l pr,@-r15
  bsr linebusy
  nop
  lds.l @r15+,pr
  tst r0,r0
  bf lg9
  mov.l VOL,r1
  mov.l r0,@(8,r1)
  bra line
  nop
lg9:
  rts
  nop
say:
  mov.l VOB,r1
  mov.l @r1,r0
  .word 0x044d          ; mov.w @(r0,r4),r4
  tst r4,r4
  bf line
  rts
  nop
; a shout is always heard at once, as in Pink Sweets: the same one again starts over, another line goes on beside it
yell:
  bra li0
  mov #1,r5
line:
  mov #0,r5
li0:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  sts.l pr,@-r15
  bsr vochk
  mov r4,r8
  tst r0,r0
  bt vo9
  bsr linebusy
  nop
  tst r0,r0
  bt ln1
  mov.l VOL,r1
  mov.l @r1,r2
  cmp/eq r2,r8
  bt li2
  tst r5,r5
  bf ln1
  bra vo9
  mov.l r8,@(8,r1)
li2:
  tst r5,r5
  bt vo9
  bra ln2
  mov r0,r9
ln1:
  bsr vopick
  nop
  tst r0,r0
  bt vo9
  mov r0,r9
ln2:
  mov.l VOL,r1
  mov.l r8,@r1
  mov.l r9,@(4,r1)
  bra vogo
  mov #0,r10
voice:
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  sts.l pr,@-r15
  bsr vochk
  mov r4,r8
  tst r0,r0
  bt vo9
; a line that's still playing gives way
  bsr linebusy
  nop
  tst r0,r0
  bf vo1
  bsr vopick
  nop
  tst r0,r0
  bt vo9
vo1:
  mov r0,r9
  mov.l VOL,r1
  mov #0,r0
  mov.l r0,@(4,r1)
  mov.l r0,@(8,r1)
; one channel. Build 88 added a second (`bsr vopick / nop / mov r0,r10`) at full volume, which was far too loud
  mov #0,r10
  mov.l VO9,r1
  mov #8,r0
  mov.l r0,@r1
  mov.l r8,@(4,r1)
  mov.l r9,@(8,r1)
  mov.l r10,@(12,r1)
  mov.l VOF,r11
  bra voboth
  nop
; start it, and note it for the dialogue window (`talk` in build.py)
vogo:
  mov.l VOK,r1
  mov.l r8,@r1
  mov.l r9,@(4,r1)
  mov.l VOA,r11
; both channels: driver record, then routine r11 (on or off). No interrupts: the sound driver runs in one
voboth:
  .word 0x0002          ; stc sr,r0
  mov.l r0,@-r15
  .word 0xcbf0          ; or #0xf0,r0
  .word 0x400e          ; ldc r0,sr
  bsr vostart
  mov r9,r4
  tst r10,r10
  bt vo8
  bsr vostart
  mov r10,r4
vo8:
  mov.l @r15+,r0
  .word 0x400e          ; ldc r0,sr
vo9:
  lds.l @r15+,pr
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  rts
  mov #0,r0
; the game's choice of a channel (0: none), marked as taken (not with the sound's number: the second pick would return the same one)
; priority FE: the explosions are F0 and would cut it off
vopick:
  sts.l pr,@-r15
  extu.b r8,r4
  mov #6,r0
  .word 0x0407
  sts macl,r1
  mov.l VO4,r0
  add r0,r1
  mov #-2,r0
  mov.b r0,@r1
  mov.l VO5,r0
  jsr @r0
  nop
  tst r0,r0
  bt vop9
  mov r0,r2
  shll2 r2
  add r2,r2
  mov.l VO7,r1
  add r2,r1
  mov #-2,r2
  mov.b r2,@r1
vop9:
  lds.l @r15+,pr
  rts
  nop
; channel r4: its record in the driver (busy, so that the game keeps it reserved), then r11
vostart:
  mov #0x38,r0
  .word 0x0407          ; mul.l r0,r4
  sts macl,r3
  mov.l VO6,r0
  add r0,r3
  mov #0,r1
  mov.l r1,@(8,r3)
  mov.l r1,@(12,r3)
  mov.l r1,@(16,r3)
  mov.l r1,@(32,r3)
  mov.l r1,@(40,r3)
  mov.l r1,@(44,r3)
; the volume (0x7f: full): one per voice, so that all are as loud as the game's own louder voices
  mov r8,r6
  .word 0x4619          ; shlr8 r6
  mov.l r6,@(24,r3)
  extu.b r8,r0
  mov.l r0,@(4,r3)
  mov.l VO8,r1
  mov.l @r1,r1
  shll2 r0
  add r0,r1
  mov.l r1,@(36,r3)
  mov.l @r1,r1
  mov.l r1,@r3
  jmp @r11
  extu.b r8,r5
  .align 4
VO1: .long 0x0C640F08
VO2: .long 0x0C481DE0
VO3: .long 0x0C4B77AC
VO4: .long 0x0C514D29
VOL: .long lcur
VOB: .long lboss
VO5: .long 0x0C088940
VO6: .long 0x0C05F71C
VO7: .long 0x0C4EAC54
VO8: .long 0x0C05F8DC
VO9: .long vowait
VOA: .long 0x0C0602F8
VOF: .long 0x0C060388
VOK: .long talking
talking: .long 0, 0       ; the line heard last (sound number, volume << 8) and its channel
vowait: .long 0, 0, 0, 0
lcur: .long 0, 0, 0         ; the last line, its channel, the line that waits
lboss: .long lines      ; the lines of the boss that was loaded last
lines:
{lines}; ---- copy boss r4 from the ROM and put it into the enemy and picture tables ----
load:
  mov r4,r0
  shll2 r0
  add r0,r0
  mov.l LDL,r1
  add r1,r0
  mov.l LDB,r1
  mov.l r0,@r1
  mov #96,r0
  .word 0x0407
  sts macl,r5
  mov.l LDR,r0
  add r0,r5
  mov.l @(8,r5),r1
  mov.l @(12,r5),r2
  mov.l @(16,r5),r3
ld1:
  mov.l @r1+,r0
  mov.l r0,@r3
  dt r2
  bf/s ld1
  add #4,r3
; a second boss follows: keep the row it borrows, and put in one that only has its pictures
  mov.l @(24,r5),r3
  tst r3,r3
  bt ld4
  mov.l @(28,r5),r1
  mov.l LDS,r2
  mov.l r3,@r2
  add #4,r2
  mov #8,r4
ld5:
  mov.l @r3,r0
  mov.l r0,@r2
  mov.l @r1+,r0
  mov.l r0,@r3
  add #4,r2
  dt r4
  bf/s ld5
  add #4,r3
ld4:
  mov.l @(20,r5),r3
  add #32,r5
  mov #8,r2
ld2:
  mov.l @r5+,r0
  mov.l r0,@r3
  dt r2
  bf/s ld2
  add #4,r3
  mov.l LDP,r3
  mov #8,r2
ld3:
  mov.l @r5+,r0
  mov.l r0,@r3
  dt r2
  bf/s ld3
  add #4,r3
  rts
  nop
nothing:
  rts
  mov #0,r0
  .align 4
LDR: .long dir
LDL: .long lines
LDB: .long lboss
LDS: .long saved
LDP: .long 0x0C0E30D4
saved: .long 0, 0,0,0,0, 0,0,0,0
; ---- the regular boss's end card fades the music out. As in Matsuri, the music plays on while one of our stage
; endings is running (a Pink Sweets boss follows); the stage clear tune replaces it ----
cardmus:
  mov.l CMP,r1
  mov.l @r1,r0
  mov.l CME,r1
  cmp/hs r1,r0
  bf cm9
  mov.l CMZ,r1
  cmp/hs r1,r0
  bt cm9
  rts
  mov #1,r0
cm9:
  mov.l CMO,r0
  jmp @r0
  nop
  .align 4
CMP: .long 0x0C515338
CME: .long ending0
CMZ: .long endings_end
CMO: .long 0x0C076CA0
; ---- stage script command FF0B (wait until the boss is gone), entered through the game's command table ----
; MATSURI (its flag is set by the menu) at the end of a stage: load its boss and carry on in our own ending
bosswait:
; back in a script of the game itself: give a borrowed enemy type its own row again
  mov.l BWP,r1
  mov.l @r1,r2
  mov.l BWR,r0
  cmp/hs r0,r2
  bt bw0
  mov.l BWV,r1
  mov.l @r1,r3
  tst r3,r3
  bt bw0
  mov #0,r0
  mov.l r0,@r1
  add #4,r1
  mov #8,r2
bw8:
  mov.l @r1+,r0
  mov.l r0,@r3
  dt r2
  bf/s bw8
  add #4,r3
bw0:
  mov.l BWS,r1
  mov.l @r1,r0
  tst r0,r0
  bt bw9
  mov.l BWP,r1
  mov.l @r1,r2
  mov.l BWD,r5
  mov #0,r4
bw1:
  mov.l @r5,r3
  mov r2,r0
  sub r3,r0
  mov #2,r3
  cmp/hi r3,r0
  bf bw2
  add #96,r5
  add #1,r4
  mov #{len(parts)},r0
  cmp/hs r0,r4
  bf bw1
bw9:
  mov.l BWO,r0
  jmp @r0
  nop
bw2:
; for a second boss, first wait until nothing of the first one is left: its portrait, then its parts
  mov.l BWR,r0
  cmp/hs r0,r2
  bf bw3
  mov.l BWF,r3
  mov.b @r3,r0
  tst r0,r0
  bf bw7
  mov.l BWO1,r3
  mov.w BWN,r7
  mov #-64,r6
  extu.b r6,r6
bw5:
  mov.l @r3,r0
  tst r0,r0
  bt bw6
  mov.l @(8,r3),r0
  cmp/eq #0x55,r0
  bt bw7
bw6:
  dt r6
  bf/s bw5
  add r7,r3
bw3:
  mov.l @(4,r5),r0
  mov.l r0,@r1
  sts.l pr,@-r15
  bsr load
  nop
  lds.l @r15+,pr
  rts
  mov #1,r0
bw7:
  rts
  mov #0,r0
BWN: .word 0xc8
  .align 4
BWS: .long {FLAG:#x}
BWR: .long {RES:#x}
BWV: .long saved
BWF: .long 0x0C515C38
BWO1: .long 0x0C4B7C9C
BWP: .long 0x0C515338
BWD: .long dir
BWO: .long 0x0C0771A0
; script position, our ending, code in the ROM, its size in longs, its place in RAM, enemy table row, picture table row
dir:
{dirs}{stubs}{ends}endings_end: .long 0
''')


def talk_table(D):
    """What the bosses say as text: per line (sound number here, portrait's place, English strip, Japanese strip)."""
    rows = []
    for ps, here, _, _ in pink_sweets.VOICES:
        e = 0x10a5a0 + 27 * ps
        strips = struct.unpack_from('>10H', D, 0x113336 + 20 * D[e + 23])
        C = pink_sweets.TALK_COPIES     # (moved to one sheet per stage)
        to = {tuple(C[i:i + 5]): C[i + 5:i + 8] for i in range(0, len(C), 8)}
        new = [to[s[0] - 9, s[4], s[3], s[2], s[1]] for s in (strips[5:], strips[:5])]
        face = to[3, 32 * D[e + 22], 0, 32, 32]
        assert face[0] == new[0][0] == new[1][0]
        rows.append((here, face[2] << 8 | face[1]) + tuple((n[0], s[2] - 1, n[2], n[1]) for n, s in zip(new, (strips[5:], strips[:5]))))
    return rows


def convert(D):
    """Returns (image for u4 at pink_sweets.BLOB_ROM: resident part, then the bosses; info; recipe)."""
    talk = talk_table(D)
    for i, c in enumerate(BOSSES):      # its portrait's sheets, and the one of the dialogue window (one per stage)
        c['pic'] = c['pic'][:c.setdefault('npic', len(c['pic']))] + [pink_sweets.TALK_SHEET + x for x in sorted({r[0] for l in talk[4*i:4*i+4] for r in l[2:]})]
    done = [convert_boss(D, c) for c in BOSSES]
    for i, c in enumerate(BOSSES): assert AREA[0] <= c['org'] and c['org'] + len(done[i][0]) <= AREA[2], 'no room for ' + c['name']
    code = sorted((a, b, d[1]['name']) for d in done for a, b in d[1]['code'])
    for x, y in zip(code, code[1:]): assert x[1] <= y[0] or x[2] == y[2], '%s and %s have code at the same address: %x-%x, %x' % (x[2], y[2], x[0], x[1], y[0])
    size = len(resident([d[:2] for d in done], [0] * len(done))[0]) + 15 & ~15
    at = []; p = size
    for blob, _, _ in done:
        at.append(p); p += len(blob)
    assert RES + size <= AREA[0]
    res, lab = resident([d[:2] for d in done], [pink_sweets.BLOB_ROM + x for x in at])
    img = bytes(res).ljust(size, b'\0') + b''.join(d[0] for d in done)
    # recipe: ranges copied from Pink Sweets, then the bytes that differ
    copies = [(o + to, a, n) for o, d in zip(at, done) for to, a, n in d[2]]
    base = bytearray(len(img))
    for to, a, n in copies: base[to:to+n] = D[a:a+n]
    runs = []
    for i in range(len(img)):
        if img[i] != base[i]:
            if runs and i-runs[-1][1] <= 6 and i-runs[-1][0] < 65000: runs[-1][1] = i+1
            else: runs.append([i, i+1])
    rec = struct.pack('>IHH', len(img), len(copies), len(runs)) + b''.join(struct.pack('>3I', *x) for x in copies)
    rec += b''.join(struct.pack('>IH', a, b-a) + img[a:b] for a, b in runs)
    assert pink_sweets.build_blob(D, rec) == img
    info = dict(org=RES, longs=size//4, load=lab['load'], bosswait=lab['bosswait'], cardmus=lab['cardmus'], talking=lab['talking'], spawns=[lab['spawn%d' % i] for i in range(len(ENDINGS))], talk=talk, bosses=[d[1] for d in done], at=at)
    return img, info, rec
