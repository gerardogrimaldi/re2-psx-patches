"""Fast doors for SLUS-00421: game code."""
import struct
from pathlib import Path
from asm import assemble
from conf import M, C
A, A_END = M(0x80045EBC), M(0x80045EBC)+(0x800465B8-0x80045EBC)          # code that nothing calls (dead2.py: checked against all files of the disc)
E, E_END = M(0x800285BC), M(0x800285BC)+0x2EC
G, G_END = M(0x8008C908), M(0x8008C908)+0x150
H, H_END = M(0x8008296C), M(0x8008296C)+C.get('h_size',0x134)
TABLE, TABLE_END = M(0x80047EE0), M(0x80047EE0)+0x6BC  # list of doors
DATA, DATA_END = A_END - 64, A_END         # variables
APPLY, APPLY_END = M(0x8002900C), M(0x8002900C)+0x124  # menu switch: puts the quick code or the game's own code in place (also unused)
DIR = 0x801BCC00                           # list of the files of this door, above everything the doors draw with (freeall2.py, freeroom.py)
SYM = dict(DATA=DATA, DIR=DIR, DIRSIZE=1020, DOORS=TABLE,
    MODE=0, ON=4, STATE=8, PROD=12, CONS=16, WPTR=20, RPTR=24, BASE=28, DIROK=32, CUR=36, LOC=40, TASK=44, LOW=48, SLOTS=52, SPEED=56, REST=60, SPEED_AT=1016,
    RING_END=0x801BCC00, RING_BIG=0x801B2C00, BIG=20, RING_SMALL=0x801BA400, SMALL=5, SKIP=24,
    CD=0x800CD380, STAGE=0x800CC948, GSTATE=0x800C7CE4, FADEV=0x800D7C04, ANIMON=0x800D0761, RECORD=0x800C66C0, CUT=0x800C7D1E,
    DsCommand=0x80085C60, DsFlush=0x8008641C, DsIntToPos=0x800877D4, DsPosToInt=0x800878D8, DsSyncCallback=0x80088634, DsReadyCallback=0x80088648,
    DsGetSector=0x80087774, GameSync=0x80013288, GameMode=0x80092C11, FILES=0x800917D0, Sleep=0x8003143C, VSync=0x800818B4,
    SpuPart=0x800815E4, SpuDone=0x800817D4, ReadBack=0x80012C64, VabBack=0x80012F18, BlackBars=0x8002B22C, MusicFade=0x800564AC, MusicTick=0x80056FF0, DrawSync=0x8008BC70,
    FADECOUNT=0x800D7AC7, MusicOut=0x80057314, EchoOff=0x8007AAF4,
    LoadRoom=0x80046964, APPLY=APPLY, FlushCache=0x80090EB0, PickCut=0x8002BACC, FadeTo=0x8002B5E4, DoorStep=0x80013BD4, VSIZES=0x800C7C58, VCHECKS=0x800C66B0, RDTS=0x8009F6C8)
FIXED={'RING_END','RING_BIG','RING_SMALL','DIR'}
SYM={k:(M(v) if isinstance(v,int) and v>=0x80000000 and k not in FIXED and k not in ('DATA','DOORS','APPLY') else v) for k,v in SYM.items()}
VIEW=C['num']['view']-0x10000
DUAL=C['serial'] in ('SLUS-00748','SLUS-00756','SLPS-01510','SLPS-01511')
RD=C.get('reader',dict(frame=48,reg='s4',off=32))
STREAM = '''
# ---------------------------------------------------------------- sector arrives
stream_cb:
    addiu sp,sp,-40
    sw ra,36(sp)
    sw s0,32(sp)
    la s0,DATA
    lw v1,STATE(s0)
    andi a0,a0,0xff
    beqz v1,cb_out
    li v0,2
    beq v1,v0,cb_out
    li v0,1
    bne a0,v0,cb_error
    nop
cb_head:
    addiu a0,sp,16
    jal DsGetSector
    li a1,3
    beqz v0,cb_head
    nop
    jal DsPosToInt
    addiu a0,sp,16
    lw v1,PROD(s0)
    lw a1,STATE(s0)
    subu a0,v0,v1
    beqz a0,cb_good
    li v0,4
    bne a1,v0,cb_set                 # a sector got lost: start again from there
    li v0,2
    sltiu a0,a0,64
    bnez a0,cb_set                   # just started and the first one got lost
    nop
    b cb_out                         # just started: still sectors of the last read
    nop
cb_good:
    lw a0,CONS(s0)
    lw v0,SLOTS(s0)
    subu a0,v1,a0
    sltu a0,a0,v0
    beqz a0,cb_set                   # no room: read it again later
    li v0,2
cb_get:
    lw a0,WPTR(s0)
    jal DsGetSector
    li a1,512
    beqz v0,cb_get
    nop
    lw a0,WPTR(s0)
    lw v1,PROD(s0)
    addiu a0,a0,2048
    li v0,RING_END
    bne a0,v0,cb_wrap
    addiu v1,v1,1
    lw a0,LOW(s0)
    nop
cb_wrap:
    sw a0,WPTR(s0)
    sw v1,PROD(s0)
    b cb_set
    li v0,1
cb_error:
    li v0,5
    bne a0,v0,cb_out
    li v0,2
cb_set:
    sw v0,STATE(s0)
cb_out:
    lw ra,36(sp)
    lw s0,32(sp)
    jr ra
    addiu sp,sp,40
# ---------------------------------------------------------------- a0 = sector: start reading there
stream_start:
    addiu sp,sp,-32
    sw ra,28(sp)
    sw s0,24(sp)
    sw s1,20(sp)
    la s0,DATA
    sw zero,STATE(s0)
    sw a0,PROD(s0)
    sw a0,CONS(s0)
    move s1,a0
    lw v0,LOW(s0)
    nop
    sw v0,WPTR(s0)
    jal DsFlush
    sw v0,RPTR(s0)
    move a0,s1
    jal DsIntToPos
    addiu a1,s0,LOC
    la a0,GameSync
    jal DsSyncCallback
    nop
    li a0,9
    jal ds_command
    move a1,zero
    la a1,GameMode
    jal ds_command
    li a0,14
    li v0,4
    sw v0,STATE(s0)
    la a0,stream_cb
    jal DsReadyCallback
    nop
    li a0,6
    jal ds_command
    addiu a1,s0,LOC
back2:
    lw ra,28(sp)
    lw s0,24(sp)
    lw s1,20(sp)
    jr ra
    addiu sp,sp,32
ds_command:
    addiu sp,sp,-32
    sw ra,28(sp)
    sw s0,24(sp)
    sw s1,20(sp)
    move s0,a0
    move s1,a1
dc_again:
    move a0,s0
    move a1,s1
    move a2,zero
    jal DsCommand
    li a3,-1
    beqz v0,dc_again
    nop
    b back2
    nop
stream_stop:
    addiu sp,sp,-32
    sw ra,28(sp)
    sw s0,24(sp)
    sw s1,20(sp)
    la s0,DATA
    lw v0,STATE(s0)
    nop
    beqz v0,back2
    nop
    sw zero,STATE(s0)
    jal DsReadyCallback
    move a0,zero
    li a0,9
    jal ds_command
    move a1,zero
    b back2
    nop
# ---------------------------------------------------------------- v0 = address of the wanted sector
stream_wait:
    addiu sp,sp,-32
    sw ra,28(sp)
    sw s0,24(sp)
    sw s1,20(sp)
    la s0,DATA
    li s1,90
sw_look:
    lw v0,PROD(s0)
    lw v1,CONS(s0)
    lw a1,STATE(s0)
    bne v0,v1,sw_got
    nop
    beqz a1,sw_start
    li v0,2
    beq a1,v0,sw_start
    nop
    beqz s1,sw_start
    lw v0,TASK(s0)
    addiu s1,s1,-1
    beqz v0,sw_vsync
    nop
    jal Sleep
    li a0,1
    b sw_look
    nop
sw_vsync:
    jal VSync
    move a0,zero
    b sw_look
    nop
sw_start:
    lw a0,CONS(s0)
    jal stream_start
    nop
    b sw_look
    li s1,90
sw_got:
    lw v0,RPTR(s0)
    b back2
    nop
stream_next:
    la a0,DATA
    lw v0,RPTR(a0)
    lw v1,CONS(a0)
    addiu v0,v0,2048
    li a1,RING_END
    bne v0,a1,sn_wrap
    addiu v1,v1,1
    lw v0,LOW(a0)
    nop
sn_wrap:
    sw v0,RPTR(a0)
    jr ra
    sw v1,CONS(a0)
# ---------------------------------------------------------------- a0 = sector: go on reading from there
stream_to:
    addiu sp,sp,-32
    sw ra,28(sp)
    sw s0,24(sp)
    sw s1,20(sp)
    la s0,DATA
    move s1,a0
st_look:
    lw v1,CONS(s0)
    lw v0,PROD(s0)
    lw a1,STATE(s0)
    beq v1,s1,back2
    slt a0,s1,v1
    bnez a0,st_jump
    nop
    bne v0,v1,st_drop
    li a0,2
    beqz a1,st_jump
    nop
    beq a1,a0,st_jump
    subu a0,s1,v0
    slti a0,a0,SKIP
    beqz a0,st_jump
    nop
    jal stream_wait
    nop
st_drop:
    jal stream_next
    nop
    b st_look
    nop
st_jump:
    jal stream_start
    move a0,s1
    b back2
    nop
# ---------------------------------------------------------------- a0 = normal place of a file: v0 = its entry or 0
lookup:
    addiu sp,sp,-32
    sw ra,28(sp)
    sw s0,24(sp)
    sw s1,20(sp)
    la s0,DATA
    lw v0,DIROK(s0)
    move s1,a0
    bnez v0,lk_find
    nop
    lw a0,BASE(s0)
    jal stream_to
    nop
    jal stream_wait
    nop
    la a0,DIR
    move a1,v0
    jal copy
    li a2,DIRSIZE
    jal stream_next
    nop
    la v0,DIR
    lw v1,SPEED_AT(v0)
    sw v0,CUR(s0)
    li v0,1
    sw v0,DIROK(s0)
    sw v1,SPEED(s0)
lk_find:
    lw v0,CUR(s0)
    move a0,zero
lk_next:
    lw v1,0(v0)
    nop
    beq v1,s1,back2
    nop
    bnez v1,lk_next
    addiu v0,v0,12
    la v0,DIR
    beqz a0,lk_next                  # once more from the first one
    li a0,1
    b back2
    move v0,zero
# ---------------------------------------------------------------- a0 to, a1 from, a2 bytes
copy:
    or v0,a0,a1
    andi v0,v0,3
    bnez v0,cp_bytes
    srl v1,a2,2
    beqz v1,cp_bytes
    andi a2,a2,3
cp_word:
    lw v0,0(a1)
    addiu a1,a1,4
    addiu v1,v1,-1
    sw v0,0(a0)
    bnez v1,cp_word
    addiu a0,a0,4
cp_bytes:
    beqz a2,cp_end
    nop
cp_byte:
    lbu v0,0(a1)
    addiu a1,a1,1
    addiu a2,a2,-1
    sb v0,0(a0)
    bnez a2,cp_byte
    addiu a0,a0,1
cp_end:
    jr ra
    nop
'''
READ = '''
# ---------------------------------------------------------------- start of the game's file reader
read_hook:
    lw v0,DATA+ON
    nop
    bnez v0,rh_on
    nop
rh_game:
    addiu sp,sp,-RDFRAME
    j ReadBack
    sw RDREG,RDOFF(sp)
rh_on:
    addiu sp,sp,-48
    sw ra,44(sp)
    sw s0,40(sp)
    sw s1,36(sp)
    sw s2,32(sp)
    sw s3,28(sp)
    sw s4,24(sp)
    move s0,a0
    move s1,a1
    move s2,a2
    la s3,CD
    sltiu v0,a2,2
    beqz v0,rh_find                  # the caller has set size and place
    andi v0,a2,1
    jal file_place
    nop
    andi v0,s2,1
rh_find:
    sw v0,DATA+TASK
    jal lookup
    lw a0,0x14(s3)
    beqz v0,rh_none
    move s4,v0
    jal go_entry
    nop
    lw a2,8(s4)
    lw a1,8(s3)
    beqz a2,rh_plain
    addu a1,s1,a1
    subu a1,a1,a2                    # packed data ends where the file ends
    jal unpack
    move a0,s1
rh_check:
    jal check_file
    move a0,s1
    beqz v0,rh_done
    nop
rh_none:
    jal stream_stop                  # the game reads it as always
    nop
    move a0,s0
    move a1,s1
    move a2,s2
    lw ra,44(sp)
    lw s0,40(sp)
    lw s1,36(sp)
    lw s2,32(sp)
    lw s3,28(sp)
    lw s4,24(sp)
    b rh_game
    addiu sp,sp,48
rh_plain:
    lw a1,8(s3)
    jal read_plain
    move a0,s1
    b rh_check
    nop
rh_done:
    jal file_done
    move a0,s0
    lw ra,44(sp)
    lw s0,40(sp)
    lw s1,36(sp)
    lw s2,32(sp)
    lw s3,28(sp)
    lw s4,24(sp)
    jr ra
    addiu sp,sp,48
stream_end:                          # a0 = sector where the arm shall wait
    addiu sp,sp,-32
    sw ra,28(sp)
    sw s0,24(sp)
    sw s1,20(sp)
    jal stream_stop
    move s0,a0
    la s1,DATA+LOC
    move a0,s0
    jal DsIntToPos
    move a1,s1
    li a0,21
    jal ds_command
    move a1,s1
    j back2
    nop
file_place:                          # a0 = file number
    la v1,CD
    sll a0,a0,3
    lui v0,%hi(FILES)
    addu v0,v0,a0
    addiu v0,v0,%lo(FILES)
    lw a0,0(v0)
    lbu a1,6(v0)
    sw a0,8(v1)
    lbu a0,7(v0)
    sll a1,a1,16
    sb a0,30(v1)                     # check byte
    lhu a0,4(v0)
    nop
    addu a0,a0,a1
    jr ra
    sw a0,0x14(v1)
go_entry:                            # v0 = entry
    la v1,DATA
    addiu a0,v0,12
    sw a0,CUR(v1)
    lw a0,4(v0)
    lw v1,BASE(v1)
    li v0,1
    sb v0,CD
    j stream_to
    addu a0,a0,v1
check_file:                          # a0 = place: v0 = 0 if the file is good (same check as the game's reader)
    la v1,CD
    lw a1,8(v1)
    lbu v0,30(v1)
    addu a1,a0,a1
ck_next:
    lbu a2,0(a0)
    addiu a0,a0,512
    xor v0,v0,a2
    sltu a2,a0,a1
    bnez a2,ck_next
    lbu a2,2(v1)
    li a1,1
    bne a2,a1,ck_out                 # 1: this file has no check byte
    nop
    move v0,zero
ck_out:
    jr ra
    nop
file_done:                           # a0 = file number, v0 = size
    la v1,CD
    lw v0,8(v1)
    sb zero,0(v1)
    sw v0,0x10(v1)
    sw zero,0xC(v1)
    sh zero,0x18(v1)
    jr ra
    sh a0,0x1C(v1)
read_plain:                          # a0 to, a1 bytes
    addiu sp,sp,-32
    sw ra,28(sp)
    sw s0,24(sp)
    sw s1,20(sp)
    move s0,a0
    move s1,a1
rp_next:
    jal stream_wait
    nop
    move a0,s0
    move a1,v0
    li a2,2048
    sltu v0,s1,a2
    beqz v0,rp_full
    nop
    move a2,s1
rp_full:
    addu s0,s0,a2
    jal copy
    subu s1,s1,a2
    jal stream_next
    nop
    bnez s1,rp_next
    nop
    j back2
    nop
# ---------------------------------------------------------------- a0 to, a1 place of the packed data, a2 packed bytes
up_fill:                             # one more sector of packed data
    addiu sp,sp,-24
    sw ra,20(sp)
    jal stream_wait
    subu a2,s3,s2
    move a1,v0
    subu a2,s3,s2
    li v0,2048
    sltu v1,v0,a2
    beqz v1,uf_last
    move a0,s2
    move a2,v0
uf_last:
    jal copy
    addu s2,s2,a2
    jal stream_next
    nop
    lw ra,20(sp)
    nop
    jr ra
    addiu sp,sp,24
unpack:
    addiu sp,sp,-48
    sw ra,44(sp)
    sw s0,40(sp)
    sw s1,36(sp)
    sw s2,32(sp)
    sw s3,28(sp)
    sw s4,24(sp)
    sw s5,20(sp)
    move s0,a0
    move s1,a1
    move s2,a1
    addu s3,a1,a2
up_token:
    beq s2,s3,up_go
    subu v0,s2,s1
    sltiu v0,v0,16
    beqz v0,up_go
    nop
    jal up_fill
    nop
    b up_token
    nop
up_go:
    sltu v0,s0,s1
    beqz v0,up_rest                  # the rest is stored as it is, and already in place
    lbu s4,0(s1)
    addiu s1,s1,1
    srl s5,s4,4
    andi s5,s5,7
    beqz s5,up_match
    li v0,7
    bne s5,v0,up_lit
    nop
    lbu v0,0(s1)
    addiu s1,s1,1
    li v1,255
    bne v0,v1,up_lit
    addu s5,s5,v0
    lbu s5,0(s1)
    lbu v0,1(s1)
    addiu s1,s1,2
    sll v0,v0,8
    or s5,s5,v0
up_lit:
    beq s2,s3,up_copy
    addu v0,s1,s5
    addiu v0,v0,8
    sltu v0,s2,v0
    beqz v0,up_copy
    nop
    jal up_fill
    nop
    b up_lit
    nop
up_copy:
    lbu v0,0(s1)
    addiu s1,s1,1
    addiu s5,s5,-1
    sb v0,0(s0)
    bnez s5,up_copy
    addiu s0,s0,1
up_match:
    andi v0,s4,0x80
    lbu v1,0(s1)
    beqz v0,up_near
    addiu s1,s1,1
    lbu v0,0(s1)
    addiu s1,s1,1
    sll v0,v0,8
    or v1,v1,v0
    b up_len
    andi a0,s4,15
up_rest:
    beq s2,s3,up_end
    nop
    jal up_fill
    nop
    b up_rest
    nop
up_end:
    lw ra,44(sp)
    lw s0,40(sp)
    lw s1,36(sp)
    lw s2,32(sp)
    lw s3,28(sp)
    lw s4,24(sp)
    lw s5,20(sp)
    jr ra
    addiu sp,sp,48
up_near:
    addiu v1,v1,1
    andi a0,s4,15
up_len:
    li v0,15
    bne a0,v0,up_len3
    subu v1,s0,v1
    lbu v0,0(s1)
    addiu s1,s1,1
    li a1,255
    bne v0,a1,up_len3
    addu a0,a0,v0
    lbu a0,0(s1)
    lbu v0,1(s1)
    addiu s1,s1,2
    sll v0,v0,8
    or a0,a0,v0
    addiu a0,a0,-3
up_len3:
    addiu a0,a0,3
up_again:
    lbu v0,0(v1)
    addiu v1,v1,1
    addiu a0,a0,-1
    sb v0,0(s0)
    bnez a0,up_again
    addiu s0,s0,1
    b up_token
    nop
'''
DOOR = '''
# ---------------------------------------------------------------- start of the game's sound reader
vab_hook:
    lw v0,DATA+ON
    nop
    bnez v0,vh_on
    nop
vh_game:
    addiu sp,sp,-48
    j VabBack
    sw VABREG,VABOFF(sp)
vh_on:
    addiu sp,sp,-48
    sw ra,44(sp)
    sw s0,40(sp)
    sw s1,36(sp)
    sw s2,32(sp)
    sw s3,28(sp)
    sw s4,24(sp)
    move s0,a0
    move s1,a1
    move s2,a2
    move s3,a3
    bnez a1,vh_find
    nop
    jal file_place
    nop
vh_find:
    li v0,1
    sw v0,DATA+TASK
    la s4,CD
    jal lookup
    lw a0,0x14(s4)
    bnez v0,vh_have
    nop
    jal stream_stop
    nop
    move a0,s0
    move a1,s1
    move a2,s2
    move a3,s3
    lw ra,44(sp)
    lw s0,40(sp)
    lw s1,36(sp)
    lw s2,32(sp)
    lw s3,28(sp)
    lw s4,24(sp)
    b vh_game
    addiu sp,sp,48
vh_have:
    jal go_entry
    nop
    lw s4,8(s4)
vh_next:
    jal stream_wait
    nop
    move a0,v0
    li a1,2048
    sltu v0,s4,a1
    beqz v0,vh_full
    sll a2,s3,16
    move a1,s4
vh_full:
    sra a2,a2,16
    jal SpuPart
    subu s4,s4,a1
vh_spu:
    jal SpuDone
    move a0,zero
    sll v0,v0,16
    beqz v0,vh_spu
    nop
    jal stream_next
    nop
    bgtz s4,vh_next
    nop
    jal file_done
    move a0,s0
    lw ra,44(sp)
    lw s0,40(sp)
    lw s1,36(sp)
    lw s2,32(sp)
    lw s3,28(sp)
    lw s4,24(sp)
    jr ra
    addiu sp,sp,48
# ---------------------------------------------------------------- the door starts
door_begin:
    addiu sp,sp,-32
    sw ra,28(sp)
    sw s0,24(sp)
    jal BlackBars
    sw s1,20(sp)
    li v0,1
    sw v0,DATA+MODE
    li v0,48
    sw v0,DATA+SPEED
    lw v1,RECORD
    la s0,STAGE
    lbu a0,0(s0)                     # which door: from, to, kind, camera
    lbu a1,2(s0)
    sll a0,a0,5
    or t0,a0,a1
    lbu a0,8(v1)
    lbu a1,9(v1)
    sll a0,a0,5
    or a0,a0,a1
    sll a0,a0,8
    or t0,t0,a0
    lbu a0,12(v1)
    lbu a1,10(v1)
    nop
    sll a1,a1,8
    or t1,a0,a1
    la a0,DOORS
    li a1,0xffff
db_look:
    lhu v0,0(a0)
    lhu v1,2(a0)
    beq v0,a1,db_music
    nop
    bne v0,t0,db_look
    addiu a0,a0,6
    bne v1,t1,db_look
    nop
    lhu a0,-2(a0)
    la v1,DATA
    sll a0,a0,2
    sw a0,BASE(v1)
    sw zero,DIROK(v1)
    andi t1,t1,0xff
    li a2,4
    beq t1,a2,db_small               # these two draw with nearly all of the free memory
    li a2,27
    beq t1,a2,db_small
    nop
    li a1,RING_BIG
    b db_ring
    li v0,BIG
db_small:
    li v0,SMALL
    li a1,RING_SMALL
db_ring:
    sw v0,SLOTS(v1)
    sw a1,LOW(v1)
    li v0,1
    jal stream_start
    sw v0,ON(v1)
db_music:
    lw s1,0(s0)
    lw v1,RECORD
    nop
    lbu v0,8(v1)
    lbu v1,9(v1)
    sh v0,0(s0)
    jal MusicFade                    # for the room behind the door
    sh v1,2(s0)
    j back2
    sw s1,0(s0)
# ---------------------------------------------------------------- the room is loaded, then its picture
load_room:
    addiu sp,sp,-32
    sw ra,28(sp)
    jal LoadRoom
    sw s0,24(sp)
    jal PickCut
    li a0,1
    lw v0,GSTATE
    lui v1,0x2000
    and v0,v0,v1
    bnez v0,lr_ready
    sw s1,20(sp)
    lbu t0,CUT
    lh a3,STAGE+2
    lw v1,VSIZES
    sll v0,a3,5
    addu v1,v1,v0
    sll v0,t0,1
    addu v1,v1,v0
    lhu v1,0(v1)
    la t1,CD
    sw v1,8(t1)
    lw v0,VCHECKS
    sll v1,a3,4
    addu v0,v0,v1
    addu v0,v0,t0
    lbu v0,0(v0)
    lh v1,STAGE
    sb v0,30(t1)
    sll v1,v1,2
    lui v0,%hi(RDTS)
    addu v0,v0,v1
    lw v0,%lo(RDTS)(v0)
    sll v1,a3,1
    addu v0,v0,v1
    lhu a0,0(v0)
    nop
    addiu a0,a0,VIEW
    sll v1,a0,3
    lui v0,%hi(FILES)
    addu v0,v0,v1
    lbu v1,%lo(FILES+6)(v0)
    lhu v0,%lo(FILES+4)(v0)
    sll v1,v1,16
    addu v0,v0,v1
    sll v1,t0,5
    addu v0,v0,v1
    sw v0,20(t1)
    li v0,2
    sb v0,2(t1)
    lui a1,0x8019
    li a2,3
    jal READER
    move a3,zero
    sb zero,CD+2
    lw v0,GSTATE
    lui v1,0x2000
    or v0,v0,v1
    sw v0,GSTATE
lr_ready:
    lw a0,CD+20
    jal stream_end
    nop
    la v1,DATA
    sw zero,ON(v1)
    li v0,2
    j back2
    sw v0,MODE(v1)
'''
STEP = '''
# ---------------------------------------------------------------- moving the door
door_steps:
    addiu sp,sp,-24
    sw ra,20(sp)
    sw s0,16(sp)
    lw v0,DATA+MODE
    la a1,FADEV
    lh v1,2(a1)
    li t0,FADE_LOADING
    addiu v0,v0,-2
    bnez v0,ds_speed
    lh a0,0(a1)
    li t0,FADE_READY
    bgtz v1,ds_speed
    nop
    li a0,0x200                      # the room is ready: fade out now
    li a1,FADE_READY
    li a2,7
    jal FadeTo
    li a3,1
    b ds_step
    nop
ds_speed:
    blez v1,ds_step
    nop
    bnez v0,ds_slow
    nop
    bgez a0,ds_slow
    nop
    sb zero,ANIMON
ds_slow:
    slt v0,v1,t0
    beqz v0,ds_step
    nop
    sh t0,2(a1)
ds_step:                             # steps per picture in 1/16, so that the door is open when the room is ready
    lw s0,DATA+REST
    lw v0,DATA+SPEED
    nop
    addu s0,s0,v0
ds_more:
    jal DoorStep
    addiu s0,s0,-16
    lbu v0,ANIMON
    slti v1,s0,16
    beqz v0,ds_out
    nop
    beqz v1,ds_more
    nop
ds_out:
    sw s0,DATA+REST
    lw ra,20(sp)
    lw s0,16(sp)
    jr ra
    addiu sp,sp,24
'''
i = READ.index('# ---------------------------------------------------------------- a0 to, a1 place of the packed data')
READ, UNPACK = READ[:i], READ[i:]
i = DOOR.index('# ---------------------------------------------------------------- the door starts')
VAB, DOOR = DOOR[:i], DOOR[i:]
F, F_END = M(0x8005A3F4), M(0x8005A3F4)+0x290
i = DOOR.index('# ---------------------------------------------------------------- the room is loaded')
DOOR, ROOM = DOOR[:i], DOOR[i:]
TICK = '''
# ---------------------------------------------------------------- the music fades while the screen fades
fade_tick:
    addiu sp,sp,-24
    sw ra,20(sp)
    jal MusicTick
    nop
    lw ra,20(sp)
    move a0,zero
    j DrawSync
    addiu sp,sp,24
# ---------------------------------------------------------------- the music has faded out: the game clears the echo memory.
# That takes away the "finished" signal of a sound on its way to the sound chip, so wait until it is there.
music_end:
    addiu sp,sp,-24
    sw ra,20(sp)
    jal SpuDone
    move a0,zero
    lw ra,20(sp)
    andi v0,v0,1
    bnez v0,me_go
    addiu sp,sp,24
    lbu v0,FADECOUNT
    nop
    addiu v0,v0,1
    sltiu v1,v0,200
    beqz v1,me_go                    # never wait forever
    nop
    sb v0,FADECOUNT
    j MusicOut
    nop
me_go:
    j EchoOff
    move a0,zero
'''
SWAP = '''
apply:                             # a0 = 0: the quick code, 1: the game's own
    la t0, APPLY_TABLE
    li t1, SWAPS
    addu t3, a0, a0
    addu t3, t3, t3
ap_next:
    lw t2, 0(t0)                   # table: place, quick word, the game's word
    addu t4, t0, t3
    lw t4, 4(t4)
    addiu t0, t0, 12
    sw t4, 0(t2)
    addiu t1, t1, -1
    bnez t1, ap_next
    nop
    # No BIOS FlushCache here: it froze a real console (USA Claire). It is not needed: the game
    # refills the 4 KB instruction cache many times before it next reaches a changed place.
    jr ra
    nop
'''
READ = READ.replace('RDFRAME',str(RD['frame'])).replace('RDREG',RD['reg']).replace('RDOFF',str(RD['off']))
VB=C.get('vab',dict(reg='s3',off=28))
VAB = VAB.replace('VABREG',VB['reg']).replace('VABOFF',str(VB['off']))
if DUAL:
    # the room record holds the stage as stage + 9 * something: the game takes it modulo 9
    assert DOOR.count('    sh v0,0(s0)\n') == 1
    DOOR = DOOR.replace('    sh v0,0(s0)\n', 'db_mod:\n    sltiu a0,v0,9\n    bnez a0,db_modded\n    nop\n    b db_mod\n    addiu v0,v0,-9\ndb_modded:\n    sh v0,0(s0)\n')
    # one kind of door skips the animation (and door_begin): the music must still fade there
    DOOR += '''
music_late:
    lw v0,DATA+MODE
    li v1,1
    beq v0,v1,ml_done
    nop
    j MusicFade
    nop
ml_done:
    jr ra
    nop
'''
PARTS = ((A, DATA, STREAM + UNPACK), (G, G_END, ROOM), (H, H_END, DOOR), (E, E_END, READ), (F, F_END, VAB + STEP + TICK))
def jal(a): return struct.pack('<I', 0x0C000000 | ((a >> 2) & 0x3ffffff))
def j(a): return struct.pack('<I', 0x08000000 | ((a >> 2) & 0x3ffffff))
W = lambda *v: struct.pack(f'<{len(v)}I', *v)
def build(fade=15, black=16, floading=0x800, fready=0x1000, skip=24):
    s = dict(SYM, VIEW=VIEW, READER=M(0x80012C5C), FADE_LOADING=floading, FADE_READY=fready, SKIP=skip)
    parts = PARTS
    for _ in range(3):
        out = []
        for start, end, text in parts:
            known = dict(s)
            while True:
                try: code, new = assemble(text, start, known); break
                except SystemExit as e:
                    import re; m = re.search(r"name '(\w+)' is not defined", str(e))
                    if not m: raise
                    known[m[1]] = 0x80046000
            s.update({k: v for k, v in new.items() if start <= v < end}); out.append((start, end, code))
    for start, end, code in out: print(f'{start:08x}: {len(code)} of {end-start} bytes'); assert len(code) <= end - start, 'too big'
    p = [(a, c) for a, _, c in out]
    p += [(M(0x80012C5C), j(s['read_hook']) + W(0)), (M(0x80012F10), j(s['vab_hook']) + W(0)), (M(0x80026118), jal(s['door_begin'])), (M(0x800262A8), jal(s['music_late']) if DUAL else W(0)),
          (M(0x800262C0), jal(s['load_room'])), (M(0x80013AE8), jal(s['door_steps'])), (M(0x8005652C), W(0x24040000 | fade)), (M(0x8005659C), W(0x24060000 | fade)),
          (M(0x800565E8), W(0x24060000 | fade)), (M(0x800565F4), j(M(0x8005660C)) + W(0)), (DATA, bytes(DATA_END - DATA)),
          (M(0x8002A8AC), jal(s['fade_tick'])), (M(0x800572E8), jal(s['music_end'])), (M(0x8002A834), W(0x24050000 | black - 1, 0x3C060000 | 256 // black, 0x34C60000 | 256 // black * 0x101))]
    # the menu switch swaps every change that is made to the game's own code
    areas = [(A, DATA), (G, G_END), (H, H_END), (E, E_END), (F, F_END), (TABLE, TABLE_END), (DATA, DATA_END)]
    exe = Path(__file__).with_name('us1.exe').read_bytes()
    swaps = [(a + k, struct.unpack_from('<I', c, k)[0], struct.unpack_from('<I', exe, a + k - 0x80010000 + 0x800)[0])
             for a, c in p if not any(x <= a < y for x, y in areas) for k in range(0, len(c), 4)]
    size = len(assemble(SWAP, APPLY, dict(s, APPLY_TABLE=APPLY, SWAPS=len(swaps)))[0])
    code, new = assemble(SWAP, APPLY, dict(s, APPLY_TABLE=APPLY + size, SWAPS=len(swaps)))
    code += b''.join(struct.pack('<3I', *x) for x in swaps)
    print(f'{APPLY:08x}: {len(code)} of {APPLY_END-APPLY} bytes, {len(swaps)} words to swap'); assert len(code) <= APPLY_END - APPLY, 'too big'
    s['APPLY_TABLE'] = APPLY + size
    return p + [(APPLY, code)], s
if __name__ == '__main__': build()
