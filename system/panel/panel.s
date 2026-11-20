| Panel functions (ROADMAP.md, "Panel functions"): Shift + a navigator key on the patch screen is
| ours. The main loop hands every button event to the OS's handler ($10219E) with the event on the
| stack: 4(sp) the key's code, 6(sp) 0 = pressed. This routine takes that call first.
|
| Phase 2: variations. Shift + Left, then A-D, stores the active slot's parameter values and its
| four morph values as variation 1-4; Shift + Right, then A-D, recalls one. A recall goes through
| the OS's own two routines, as a change from the panel does: STORE_P (the value into the module's
| record, marked for the editor, which the OS then tells it about) and APPLY_P (the value to the
| DSP, morph included). Only what differs is sent.
|
| A variation keeps the patch's shape (every module's section, index, type and parameter count),
| and a recall checks it against the slot's patch first: a variation of another patch is refused.
| Up and Down (random and undo) only write their name: phase 3.
|
| Every OS address below is the factory OS's (rack 3.03); tools/g1rom.py moves them $20 up for the
| 3.03b (RACK303B_CODE_CONSTANTS). NOTES.md, "The panel's buttons" and "Parameters, from the
| panel". Assembled with tools/m68kasm.sh into panel.m68k, which the build keeps.

        .set OS_KEYS,   0x10219E     | the OS's button handler
        .set SHIFT,     0x1C39D4     | Shift held (the OS's own flag)
        .set MODE,      0x1C3A04     | 0 Play, 1 Edit, 2 System
        .set SCREEN,    0x15EC9C     | in Play: 0 the patch, 1 Load?, 2 Store?, 3 the patch, Shift held
        .set ACTIVE,    0x1C3ABE     | the active slot, 0-3
        .set PRINT,     0x1048CC     | print(string.l, line.w)
        .set APPLY_P,   0x10D8D8     | apply(slot, section, module, param, value): to the DSP
        .set STORE_P,   0x1107E8     | store(fromEditor, slot, section, module, param, value)
        .set COMMON_T,  0x1B0002     | slot 0's module pointers, section 0 (slots $1AB988 + $467A)
        .set POLY_T,    0x1B05EE     | section 1 (+$4C66)
        .set MORPH_V,   0x1B16EC     | the four morph values (+$5D64)
        .set PCOUNT,    0x1C3B18     | type table ($1C3B00) + $18: a type's parameter count
        .set SLOT_SIZE, 0x6000

        .set VARS,      0x1D4000     | the variations: RAM the OS never touches (not relocated)
        .set VAR_SIZE,  4096         | 4 slots x 5 (4 variations and, later, the undo)
        .set MAGIC,     0x47314D56   | "G1MV"
        .set V_LEN,     4            | the entries' length (word)
        .set V_MORPH,   6            | the morph values, 4 bytes
        .set V_DATA,    10           | entries: section, index, type, count, values...

        .set K_SHIFT,   0x405
        .set K_A,       0x406        | A-D are $406-$409
        .set K_UP,      0x40E        | up, left, down, right: $40E-$411

        .set PENDING,   0            | state: 1 = a slot key stores, 2 = it recalls
        .set LINE,      2            | state: a display line being written, 17 bytes

        .text
panel:
        move.w  4(%sp),%d0
        tst.w   6(%sp)
        bne.s   os                      | a release
        lea     state(%pc),%a0
        move.b  PENDING(%a0),%d1
        beq.s   keys
        cmpi.w  #K_SHIFT,%d0
        beq.s   os                      | Shift again: still waiting for the slot key
        clr.b   PENDING(%a0)
        subi.w  #K_A,%d0
        cmpi.w  #3,%d0
        bhi.s   os                      | any other key: given up, and the OS has it
        bsr     onscreen
        bne.s   os
        movem.l %d2-%d7/%a2-%a6,-(%sp)
        move.w  %d0,%d7                 | the variation, 0-3
        cmpi.b  #1,%d1
        bne.s   1f
        bsr     store
        bra.s   2f
1:      bsr     recall
2:      movem.l (%sp)+,%d2-%d7/%a2-%a6
        rts

keys:   subi.w  #K_UP,%d0
        cmpi.w  #3,%d0
        bhi.s   os                      | not a navigator key (unsigned: below $40E too)
        tst.b   SHIFT
        beq.s   os
        bsr     onscreen
        bne.s   os
        cmpi.w  #1,%d0
        bne.s   1f
        move.b  #1,PENDING(%a0)         | left: store
1:      cmpi.w  #3,%d0
        bne.s   2f
        move.b  #2,PENDING(%a0)         | right: recall
2:      mulu.w  #18,%d0
        lea     texts(%pc),%a0
        adda.w  %d0,%a0
        bra     show
os:
        jmp     OS_KEYS

| Z set when in Play mode on the patch screen (with or without Shift). Keeps d0, d1, a0.
onscreen:
        tst.b   MODE
        bne.s   1f
        tst.b   SCREEN
        beq.s   1f
        cmpi.b  #3,SCREEN
1:      rts

| The variation d7 of the active slot: a1 its block, a3 the slot's block offset (slot x $6000),
| d6 the slot.
varblock:
        moveq   #0,%d6
        move.b  ACTIVE,%d6
        move.l  %d6,%d0
        mulu.w  #5,%d0
        add.w   %d7,%d0
        mulu.w  #VAR_SIZE,%d0
        lea     VARS,%a1
        adda.l  %d0,%a1
        move.l  %d6,%d0
        mulu.w  #SLOT_SIZE,%d0
        movea.l %d0,%a3
        rts

| Walks the slot's modules: for each section (d5 = 0, 1) and index (d4 = 1-126) with a module
| (type != 0), calls a6 with a2 = its record, d3 = its type, d2 = its parameter count. a6 may use
| d0, d1, a0 and a4; it returns Z clear to stop the walk (and so does the walk).
walk:
        moveq   #0,%d5
1:      lea     COMMON_T,%a0
        tst.b   %d5
        beq.s   2f
        lea     POLY_T,%a0
2:      adda.l  %a3,%a0
        moveq   #1,%d4
3:      move.l  %d4,%d0
        lsl.l   #2,%d0
        movea.l (%a0,%d0.l),%a2
        moveq   #0,%d3
        move.b  0x0E(%a2),%d3
        beq.s   4f
        move.l  %d3,%d0
        mulu.w  #0x30,%d0
        lea     PCOUNT,%a4
        moveq   #0,%d2
        move.b  (%a4,%d0.l),%d2
        move.l  %a0,-(%sp)
        jsr     (%a6)
        movea.l (%sp)+,%a0
        bne.s   9f
4:      addq.w  #1,%d4
        cmpi.w  #127,%d4
        bcs.s   3b
        addq.b  #1,%d5
        cmpi.b  #2,%d5
        bcs.s   1b
        moveq   #0,%d0                  | Z set: walked to the end
9:      rts

store:
        bsr     varblock
        lea     V_DATA(%a1),%a5         | a5: where the next entry goes
        lea     MORPH_V,%a0
        adda.l  %a3,%a0
        move.l  (%a0),V_MORPH(%a1)      | the four morph values
        clr.l   (%a1)                   | not a variation while it is written
        lea     store1(%pc),%a6
        bsr     walk
        bne.s   1f
        move.l  %a5,%d0
        sub.l   %a1,%d0
        subi.w  #V_DATA,%d0
        move.w  %d0,V_LEN(%a1)
        move.l  #MAGIC,(%a1)
        lea     t_stored(%pc),%a0
        bra     showvar
1:      lea     t_big(%pc),%a0
        bra     showvar

store1:                                 | one module: its entry
        move.l  %a5,%d0
        sub.l   %a1,%d0
        add.l   %d2,%d0
        addq.l  #4,%d0
        cmpi.l  #VAR_SIZE,%d0
        bhi.s   2f                      | Z clear: does not fit
        move.b  %d5,(%a5)+
        move.b  %d4,(%a5)+
        move.b  %d3,(%a5)+
        move.b  %d2,(%a5)+
        lea     0x24+5(%a2),%a4         | the first parameter's current value
        move.w  %d2,%d0
        bra.s   1f
3:      move.b  (%a4),(%a5)+
        addq.l  #8,%a4
1:      dbra    %d0,3b
        moveq   #0,%d0                  | Z set
2:      rts

recall:
        bsr     varblock
        cmpi.l  #MAGIC,(%a1)
        bne.s   8f
        lea     V_DATA(%a1),%a5         | a5: the next entry to compare
        lea     check1(%pc),%a6
        bsr     walk
        bne.s   7f
        move.l  %a5,%d0                 | and every entry used: no module of it is gone
        sub.l   %a1,%d0
        subi.w  #V_DATA,%d0
        cmp.w   V_LEN(%a1),%d0
        bne.s   7f
        lea     V_DATA(%a1),%a5
        lea     apply1(%pc),%a6
        bsr     walk
        lea     MORPH_V,%a2             | the morph values: section 2, module 1, parameter i
        adda.l  %a3,%a2
        moveq   #0,%d2
1:      move.b  V_MORPH(%a1,%d2.w),%d0
        cmp.b   (%a2,%d2.w),%d0
        beq.s   2f
        moveq   #2,%d5
        moveq   #1,%d4
        move.w  %d2,%d3
        bsr     setparam
2:      addq.w  #1,%d2
        cmpi.w  #4,%d2
        bcs.s   1b
        lea     t_recalled(%pc),%a0
        bra     showvar
7:      lea     t_other(%pc),%a0
        bra     showvar
8:      lea     t_empty(%pc),%a0
        bra     showvar

check1:                                 | Z clear unless the next entry is this module
        move.l  %a5,%d0
        sub.l   %a1,%d0
        subi.w  #V_DATA,%d0
        cmp.w   V_LEN(%a1),%d0
        bcc.s   2f                      | past the entries: a module the variation does not have
        cmp.b   (%a5),%d5
        bne.s   1f
        cmp.b   1(%a5),%d4
        bne.s   1f
        cmp.b   2(%a5),%d3
        bne.s   1f
        cmp.b   3(%a5),%d2
        bne.s   1f
        lea     4(%a5,%d2.w),%a5
        moveq   #0,%d0
1:      rts
2:      moveq   #1,%d0
        rts

apply1:                                 | one module: every parameter that differs
        move.w  %d2,-(%sp)
        move.w  %d3,-(%sp)
        addq.l  #4,%a5                  | the values
        lea     0x24+5(%a2),%a4
        moveq   #0,%d3                  | d3: the parameter
        bra.s   2f
1:      move.b  (%a5)+,%d0
        cmp.b   (%a4),%d0
        beq.s   3f
        move.l  %a4,-(%sp)
        bsr     setparam
        movea.l (%sp)+,%a4
3:      addq.l  #8,%a4
        addq.w  #1,%d3
2:      cmp.w   (2,%sp),%d3
        bcs.s   1b
        move.w  (%sp)+,%d3
        move.w  (%sp)+,%d2
        moveq   #0,%d0
        rts

| d0 into slot d6, section d5, module d4, parameter d3, as the panel does: into the record (for
| the editor too) and to the DSP. Keeps d2-d7, a1-a3, a5, a6.
setparam:
        movem.l %d2-%d7/%a1-%a3/%a5-%a6,-(%sp)
        andi.w  #0xFF,%d0
        move.w  %d0,%d2
        move.w  %d2,-(%sp)              | store(0, slot, section, module, param, value)
        move.w  %d3,-(%sp)
        move.w  %d4,-(%sp)
        move.w  %d5,-(%sp)
        move.w  %d6,-(%sp)
        clr.w   -(%sp)
        jsr     STORE_P
        lea     12(%sp),%sp
        move.w  %d2,-(%sp)              | apply(slot, section, module, param, value)
        move.w  %d3,-(%sp)
        move.w  %d4,-(%sp)
        move.w  %d5,-(%sp)
        move.w  %d6,-(%sp)
        jsr     APPLY_P
        lea     10(%sp),%sp
        movem.l (%sp)+,%d2-%d7/%a1-%a3/%a5-%a6
        rts

| a0: a 16-character text whose '#' becomes the variation's letter (d7), on the second line.
showvar:
        lea     state(%pc),%a4
        lea     LINE(%a4),%a1
        moveq   #15,%d1
1:      move.b  (%a0)+,%d0
        cmpi.b  #'#',%d0
        bne.s   2f
        moveq   #'A',%d0
        add.b   %d7,%d0
2:      move.b  %d0,(%a1)+
        dbra    %d1,1b
        clr.b   (%a1)
        lea     LINE(%a4),%a0
show:
        move.w  #1,-(%sp)               | the second line
        move.l  %a0,-(%sp)
        jsr     PRINT
        addq.l  #6,%sp
        rts

texts:                                  | 16 characters, a NUL and a pad: 18 bytes each
        .ascii  "Random          \0\0"   | Shift + Up
        .ascii  "Store var: A-D  \0\0"   | Shift + Left
        .ascii  "Undo            \0\0"   | Shift + Down
        .ascii  "Recall var: A-D \0\0"   | Shift + Right
t_stored:   .ascii "Var # stored    "
t_recalled: .ascii "Var # recalled  "
t_empty:    .ascii "Var # is empty  "
t_other:    .ascii "Var #: other pch"
t_big:      .ascii "Var #: too big  "
        .balign 2
state:  .byte   0, 0                    | PENDING, pad
        .space  18                      | LINE
