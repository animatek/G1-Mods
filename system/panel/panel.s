| Panel functions, phase 1 (ROADMAP.md, "Panel functions"): Shift + a navigator key on the patch
| screen is ours. The main loop hands every button event to the OS's handler ($10219E, the factory
| OS's address: tools/g1rom.py moves it $20 up for the 3.03b) with the event on the stack:
|   4(sp) the key's code ($40E up, $40F left, $410 down, $411 right on the rack), 6(sp) 0 = pressed.
| This routine takes the call: Shift + a navigator key, pressed, in Play mode on the patch screen
| (not Load? nor Store?; with Shift held the OS calls the patch screen 3, its voices view), writes what it would do on the display's second line and eats the
| event; anything else goes on to the OS's handler, untouched. Phase 1 only writes the text.
|
| Assembled with tools/m68kasm.sh into panel.m68k, which the build keeps.

        .set OS_KEYS,   0x10219E     | the OS's button handler
        .set SHIFT,     0x1C39D4     | Shift held (the OS's own flag)
        .set MODE,      0x1C3A04     | 0 Play, 1 Edit, 2 System
        .set SCREEN,    0x15EC9C     | in Play: 0 the patch, 1 Load?, 2 Store?, 3 the patch with Shift held
        .set PRINT,     0x1048CC     | the display: print(string, line)

        .text
panel:
        move.w  4(%sp),%d0
        subi.w  #0x40E,%d0
        cmpi.w  #3,%d0
        bhi.s   os                      | not a navigator key (unsigned: below $40E too)
        tst.w   6(%sp)
        bne.s   os                      | a release
        tst.b   SHIFT
        beq.s   os
        tst.b   MODE
        bne.s   os
        move.b  SCREEN,%d1
        beq.s   ours
        cmpi.b  #3,%d1
        bne.s   os
ours:
        mulu.w  #18,%d0
        lea     texts(%pc,%d0.w),%a0
        move.w  #1,-(%sp)               | the second line
        move.l  %a0,-(%sp)
        jsr     PRINT
        addq.l  #6,%sp
        rts
os:
        jmp     OS_KEYS

texts:                                  | 16 characters, a NUL and a pad: 18 bytes each
        .ascii  "Random          \0\0"   | Shift + Up
        .ascii  "Store var: A-D  \0\0"   | Shift + Left
        .ascii  "Undo            \0\0"   | Shift + Down
        .ascii  "Recall var: A-D \0\0"   | Shift + Right
