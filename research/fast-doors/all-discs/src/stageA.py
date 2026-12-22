"""Stage A: no fixed wait, early music fade, faster door script, picture loaded during the door."""
import struct, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from asm import assemble
CAVE = 0x80045EBC; CAVE_END = 0x800465B8
SRC = '''
STATE = 0x800C7CE4
CD = 0x800CD380
STAGE = 0x800CC948
FADEV = 0x800D7C04
ANIMON = 0x800D0761

mode: .word 0                       # 0 normal, 1 door running and loading, 2 room ready

door_begin:                         # instead of the first call in the door driver
    addiu sp,sp,-32
    sw ra,28(sp)
    sw s0,24(sp)
    jal 0x8002B22C
    sw s1,20(sp)
    li v0,1
    sw v0,mode
    la s0,STAGE
    lw s1,0(s0)
    lw v1,0x800C66C0
    nop
    lbu v0,8(v1)
    lbu v1,9(v1)
    sh v0,0(s0)
    jal 0x800564AC                  # music fade for the room behind the door
    sh v1,2(s0)
    sw s1,0(s0)
    lw ra,28(sp)
    lw s0,24(sp)
    lw s1,20(sp)
    jr ra
    addiu sp,sp,32

load_room:                          # instead of the room loader call
    addiu sp,sp,-24
    sw ra,20(sp)
    jal 0x80046964
    nop
    jal 0x8002BACC                  # camera for the new position, as the caller does later
    li a0,1
    lw v0,STATE
    lui v1,0x2000
    and v0,v0,v1
    bnez v0,ready
    lbu t0,0x800C7D1E               # camera
    lh a3,STAGE+2                   # room
    lw v1,0x800C7C58
    sll v0,a3,5
    addu v1,v1,v0
    sll v0,t0,1
    addu v1,v1,v0
    lhu v1,0(v1)
    la t1,CD
    sw v1,8(t1)                     # size
    lw v0,0x800C66B0
    sll v1,a3,4
    addu v0,v0,v1
    addu v0,v0,t0
    lbu v0,0(v0)
    lh v1,STAGE
    sb v0,30(t1)                    # check byte
    sll v1,v1,2
    lui v0,0x800A
    addu v0,v0,v1
    lw v0,0xF6C8(v0)
    sll v1,a3,1
    addu v0,v0,v1
    lhu a0,0(v0)
    nop
    addiu a0,a0,-469
    sll v1,a0,3
    lui v0,0x8009
    addu v0,v0,v1
    lbu v1,0x17D6(v0)
    lhu v0,0x17D4(v0)
    sll v1,v1,16
    addu v0,v0,v1
    sll v1,t0,5
    addu v0,v0,v1
    sw v0,20(t1)                    # where
    li v0,2
    sb v0,2(t1)
    lui a1,0x8019
    li a2,3
    jal 0x80012C5C
    move a3,zero
    sb zero,CD+2
    lw v0,STATE
    lui v1,0x2000
    or v0,v0,v1
    sw v0,STATE
ready:
    li v0,2
    sw v0,mode
    lw ra,20(sp)
    nop
    jr ra
    addiu sp,sp,24

door_steps:                         # instead of one door script step
    addiu sp,sp,-24
    sw ra,20(sp)
    sw s0,16(sp)
    lw v0,mode
    li s0,STEPS
    la a1,FADEV
    lh v1,2(a1)                     # fade speed, positive while fading out
    li t0,FADE_LOADING
    addiu v0,v0,-2
    bnez v0,speed
    lh a0,0(a1)                     # fade value, negative when finished
    li t0,FADE_READY
    bgtz v1,speed
    nop
    li a0,0x200                     # room is ready: start fading out now
    li a1,FADE_READY
    li a2,7
    jal 0x8002B5E4
    li a3,1
    b steps
    nop
speed:
    blez v1,steps
    nop
    bnez v0,slow
    nop
    bgez a0,slow
    nop
    sb zero,ANIMON                  # black and ready: leave the door scene
slow:
    slt v0,v1,t0
    beqz v0,steps
    nop
    sh t0,2(a1)
steps:
    jal 0x80013BD4
    addiu s0,s0,-1
    lbu v0,ANIMON
    nop
    beqz v0,out
    nop
    bnez s0,steps
    nop
out:
    lw ra,20(sp)
    lw s0,16(sp)
    jr ra
    addiu sp,sp,24
'''
def jal(a): return struct.pack('<I', 0x0C000000 | ((a >> 2) & 0x3ffffff))
def j(a): return struct.pack('<I', 0x08000000 | ((a >> 2) & 0x3ffffff))
W = lambda *v: struct.pack(f'<{len(v)}I', *v)
def patches(steps=2, fade=45, floading=0x800, fready=0x1000):
    code, s = assemble(SRC, CAVE, dict(STEPS=steps, FADE_LOADING=floading, FADE_READY=fready))
    assert CAVE + len(code) <= CAVE_END, len(code)
    return [(CAVE, code), (0x80026118, jal(s['door_begin'])), (0x800262A8, W(0)), (0x800262C0, jal(s['load_room'])),
            (0x80013AE8, jal(s['door_steps'])),
            (0x8005652C, W(0x24040000 | fade)), (0x8005659C, W(0x24060000 | fade)), (0x800565E8, W(0x24060000 | fade)),
            (0x800565F4, j(0x8005660C) + W(0))], s
if __name__ == '__main__':
    p, s = patches(); print({k: hex(v) for k, v in s.items() if v >= CAVE and v < CAVE_END}, sum(len(d) for a, d in p))
