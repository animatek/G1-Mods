| Panel functions (ROADMAP.md, "Panel functions"): Assign + a navigator key on the patch screen is
| ours, and so is Shift + Assign. Assign was Shift until 2026-11-21: Shift + A-D sets a slot on or
| off, too near (Javier, on the real G1); Assign does nothing outside Edit mode. The main loop hands every button event to the OS's handler ($10219E) with the event on the
| stack: 4(sp) the key's code, 6(sp) 0 = pressed. This routine takes that call first.
|
| Phase 2: variations. Assign + Left, then A-D, stores the active slot's parameter values and its
| four morph values as variation 1-4; Assign + Right, then A-D, recalls one. A recall goes through
| the OS's own two routines, as a change from the panel does: STORE_P (the value into the module's
| record, marked for the editor, which the OS then tells it about) and APPLY_P (the value to the
| DSP, morph included). Only what differs is sent.
|
| A variation keeps the patch's shape (every module's section, index, type and parameter count),
| and a recall checks it against the slot's patch first: a variation of another patch is refused.
|
| Phase 3: randoms as a row of presets (Javier, 2026-11-21). Assign + Up goes to the next random,
| Assign + Down to the one before, down to Random 0, the patch as it was; Shift + Assign jumps to
| any (the timer's count). Random N is always the base (the slot as it was before random 1, kept as
| its fifth block) with seed N, so the same number of the same patch is always the same random,
| and going down is going back (the undo it replaces). The display says "Random 12" (with Shift
| held, once it is let go). An edit made on a random is lost at the next step: one to keep goes
| into a variation. Each random is a mutation as NME's Patch Mutator makes one
| (each parameter that may move does so one time in two, by up to 60 % of its range, drawn evenly
| in the shape of its curve: bolder than NME's default, one in five by 40 %, which Javier found
| too discreet on the real G1). Which parameters move and in what shape is curves.bin (make_curves.py,
| from NME's modules.xml and our modules' own data): no mixer, In/Out, morph or MIDI module ever does.
| A frame's variant is its internal type (128-255) here, as in the type table, and moves as any.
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
        .set PNAMES,    0x1C3B1C     | + $1C: its parameters (12 bytes each, the maximum last)
        .set SLOT_SIZE, 0x6000

        .set VARS,      0x1DE000     | the variations: RAM the OS never touches (not relocated)
        .set VAR_SIZE,  2048         | 4 slots x 5 (4 variations and the randoms' base); 4096 until 2026-12-10
        .set MAGIC,     0x47314D56   | "G1MV"
        .set V_LEN,     4            | the entries' length (word)
        .set V_MORPH,   6            | the morph values, 4 bytes
        .set V_DATA,    10           | entries: section, index, type, count, values...

        .set K_ASSIGN,  0x404        | its own flag kept here: the OS keeps none outside Edit
        .set K_SHIFT,   0x405
        .set K_A,       0x406        | A-D are $406-$409
        .set K_UP,      0x40E        | up, left, down, right: $40E-$411

        .set PENDING,   0            | state: 1 = a slot key stores, 2 = it recalls
        .set ASSIGN,    1            | state: Assign held
        .set LINE,      2            | state: a display line being written, 17 bytes
        .set RNG,       20           | state: the random generator (xorshift32, long)
        .set SEEDS,     24           | state: each slot's random now (4 words), 0 the base itself
        .set LATE,      32           | state: LINE to be shown again when Shift is let go
        .set TCNT,      0xFFF90A     | the timer's free-running count: Shift + Assign's jump
        .set BASE,      4            | the base of the randoms is the slot's fifth variation
        .set P_MOVE,    32768        | of 65536: one in two parameters moves
        .set REACH,     19661        | of 32768: by up to 60 % of its range

        .text
panel:
        move.w  4(%sp),%d0
        lea     state(%pc),%a0
        cmpi.w  #K_ASSIGN,%d0
        bne.s   1f
        tst.w   6(%sp)
        seq     ASSIGN(%a0)             | held while pressed; the OS has it too, but for Shift + Assign
        sne     %d1                     | d1: a release
        tst.b   SHIFT
        beq     os
        bsr     onscreen
        bne     os
        tst.b   %d1
        beq     shuffle                 | Shift + Assign: a random, ours alone (the OS would redraw the line)
        rts                             | and its release
1:      tst.w   6(%sp)
        beq.s   2f
        cmpi.w  #K_SHIFT,%d0            | a release: Shift's, after a Shift + Assign?
        bne     os
        tst.b   LATE(%a0)
        beq     os
        clr.b   LATE(%a0)
        move.l  4(%sp),-(%sp)
        jsr     OS_KEYS                 | the OS draws its patch line back...
        addq.l  #4,%sp
        lea     state(%pc),%a0
        lea     LINE(%a0),%a0
        bra     show                    | ...and ours goes over it
2:      move.b  PENDING(%a0),%d1
        beq.s   keys
        clr.b   PENDING(%a0)
        subi.w  #K_A,%d0
        cmpi.w  #3,%d0
        bhi     os                      | any other key: given up, and the OS has it
        bsr     onscreen
        bne     os
        movem.l %d2-%d7/%a2-%a6,-(%sp)
        move.w  %d0,%d7                 | the variation, 0-3
        cmpi.b  #1,%d1
        bne.s   1f
        bsr     store
        lea     t_stored(%pc),%a0
        beq.s   3f
        lea     t_big(%pc),%a0
        bra.s   3f
1:      bsr     recall
        lea     t_recalled(%pc),%a0
        beq.s   3f
        lea     t_other(%pc),%a0
        subq.w  #1,%d0
        beq.s   3f
        lea     t_empty(%pc),%a0
3:
done:   bsr     showvar
        movem.l (%sp)+,%d2-%d7/%a2-%a6
        rts

keys:   subi.w  #K_UP,%d0
        cmpi.w  #3,%d0
        bhi     os                      | not a navigator key (unsigned: below $40E too)
        tst.b   ASSIGN(%a0)
        beq     os
        bsr     onscreen
        bne     os
        btst    #0,%d0
        bne     lr                      | left or right
        movem.l %d2-%d7/%a2-%a6,-(%sp)
        bsr     seedof                  | d3: the slot's random now
        move.w  %d3,%d2
        tst.w   %d0
        bne.s   1f
        addq.w  #1,%d2                  | Assign + Up: the next, 999 then 1 (the NM's presets)
        cmpi.w  #1000,%d2
        bcs.s   go
        moveq   #1,%d2
        bra.s   go
1:      tst.w   %d2                     | Assign + Down: the one before, down to 0, the patch itself
        beq.s   go
        subq.w  #1,%d2
        bra.s   go
| Shift + Assign: a jump to any random, 1-999 from the timer's count when pressed.
shuffle:
        st      LATE(%a0)               | Shift held: the OS keeps its voices line up until let go
        movem.l %d2-%d7/%a2-%a6,-(%sp)
        bsr     seedof
        moveq   #0,%d2
        move.w  TCNT,%d2
        divu.w  #999,%d2
        swap    %d2
        addq.w  #1,%d2                  | 1-999
| Random d2 of the slot (d3 the one it is at): its patch as it was before random 1 (the base, kept as
| its fifth block) mutated with seed d2. Random 0 is the base itself. Each is always the same, so
| going down is going back: no undo needed.
go:     move.w  %d2,-(%sp)
        moveq   #BASE,%d7
        tst.w   %d3
        beq.s   1f                      | at 0: the slot as it is now is the base
        bsr     recall                  | back to the base
        beq.s   2f
        bsr     seedof                  | the base is gone, another patch since: its row starts
        tst.b   LATE(%a1)               | again at 0, so Up is random 1 and Down the patch (a jump
        bne.s   1f                      | keeps its number)
        move.w  (%sp),%d0
        addq.w  #1,%d0
        cmp.w   %d3,%d0                 | down: d2 + 1 = d3
        seq     %d0
        addq.b  #1,%d0                  | down 0, up 1
        ext.w   %d0
        move.w  %d0,(%sp)
1:      bsr     store                   | (also when the base is gone: another patch since)
        beq.s   2f
        addq.l  #2,%sp
        lea     t_rbig(%pc),%a0
        bra     done
2:      bsr.s   seedof
        move.w  (%sp),SEEDS(%a1,%d1.w)
        move.w  (%sp)+,%d0
        beq.s   3f
        mulu.l  #0x9E3779B1,%d0         | the seed: a generator that starts the same for each number
        eori.l  #0x2545F491,%d0
        bne.s   4f
        moveq   #1,%d0
4:      move.l  %d0,RNG(%a1)
        lea     rand1(%pc),%a6
        bsr     walk
3:      bsr.s   seedof
        lea     t_random(%pc),%a0
        bsr     copyline                | "Random" and its number
        move.w  %d3,%d0
        lea     7(%a0),%a1
        moveq   #0,%d1
2:      andi.l  #0xFFFF,%d0             | the digits, last first, onto the stack
        divu.w  #10,%d0
        swap    %d0
        addi.w  #'0',%d0
        move.w  %d0,-(%sp)
        addq.w  #1,%d1
        clr.w   %d0
        swap    %d0
        bne.s   2b
3:      move.w  (%sp)+,%d0
        move.b  %d0,(%a1)+
        subq.w  #1,%d1
        bne.s   3b
        bsr     show
        movem.l (%sp)+,%d2-%d7/%a2-%a6
        rts
| The active slot's random: d3 the number, a1 the state, d1 the slot x 2. Keeps d0, d2.
seedof: lea     state(%pc),%a1
        moveq   #0,%d1
        move.b  ACTIVE,%d1
        add.w   %d1,%d1
        move.w  SEEDS(%a1,%d1.w),%d3
        rts
lr:     move.w  %d0,%d1                 | left 1, right 3: PENDING 1 (store), 2 (recall)
        lsr.w   #1,%d1
        addq.b  #1,%d1
        move.b  %d1,PENDING(%a0)
        lsr.w   #1,%d0                  | left 0, right 1
        lea     t_store(%pc),%a0
        beq.s   3f
        lea     t_recall(%pc),%a0
3:      bra     show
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

| Stores the active slot as variation d7 (0-4): Z set, or d0 = 1 when it does not fit.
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
        moveq   #0,%d0                  | Z set: stored
        rts
1:      moveq   #1,%d0                  | too big
        rts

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

| Recalls variation d7 (0-4) into the active slot: d0 = 0 (Z set), 1 another patch's, 2 empty.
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
        moveq   #0,%d0                  | Z set: recalled
        rts
7:      moveq   #1,%d0                  | another patch's
        rts
8:      moveq   #2,%d0                  | empty
        rts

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

| One module of the random (walk's callback): a2 its record, d3 its type, d2 its parameter count,
| d4/d5 its index and section, d6 the slot. Each parameter its curve lets move does so one time
| in five. Z set: the walk goes on.
rand1:
        movem.l %d2-%d7/%a1-%a5,-(%sp)
        lea     curves(%pc),%a0         | a bit a type, 0-255 (a frame's variant is its internal type,
        lea     32(%a0),%a5             | 128-255), then the entries of those whose bit is set
        moveq   #0,%d1                  | d1: the type the entry at a5 would be
1:      move.w  %d1,%d0
        lsr.w   #3,%d0
        move.w  %d1,%d7
        not.w   %d7                     | the bit: 7 - type mod 8
        btst    %d7,(%a0,%d0.w)
        beq.s   2f
        cmp.w   %d3,%d1
        beq.s   4f
        moveq   #0,%d0                  | past this entry: its count, then (count + 1) / 2
        move.b  (%a5),%d0
        addq.w  #3,%d0
        lsr.w   #1,%d0
        adda.w  %d0,%a5
2:      cmp.w   %d3,%d1
        beq     9f                      | nothing of this type moves
        addq.w  #1,%d1
        bra.s   1b
4:      moveq   #0,%d7
        move.b  (%a5)+,%d7              | the table's parameters, no more than the module's
        cmp.w   %d2,%d7
        bls.s   5f
        move.w  %d2,%d7
5:      move.w  %d3,%d0
        mulu.w  #0x30,%d0
        lea     PNAMES,%a0
        movea.l (%a0,%d0.l),%a4         | a4: the parameters' names and maximums
        lea     0x24+5(%a2),%a1         | a1: the first parameter's value
        moveq   #0,%d3                  | d3: the parameter
        bra.s   8f
2:      move.w  %d3,%d0
        lsr.w   #1,%d0
        moveq   #0,%d2
        move.b  (%a5,%d0.w),%d2
        btst    #0,%d3
        bne.s   3f
        lsr.b   #4,%d2
3:      andi.w  #0xF,%d2                | d2: its curve
        beq.s   7f
        bsr     rnd
        cmpi.w  #P_MOVE,%d0
        bcc.s   7f                      | not this time
        moveq   #0,%d1
        move.b  11(%a4),%d1             | its maximum
        beq.s   7f
        moveq   #0,%d0
        move.b  (%a1),%d0
        cmp.w   %d1,%d0
        bhi.s   7f                      | out of its range: left alone
        bsr     mutate
        cmp.b   (%a1),%d0
        beq.s   7f
        bsr     setparam
7:      addq.l  #8,%a1
        lea     12(%a4),%a4
        addq.w  #1,%d3
8:      cmp.w   %d7,%d3
        bcs.s   2b
9:      movem.l (%sp)+,%d2-%d7/%a1-%a5
        moveq   #0,%d0
        rts

| d0 the value (0-d1), d1 the maximum, d2 the curve (1-4): the new value, as NME's mutateValue
| draws it. In Q15 (32768 = the whole range): x the value's middle, the span x +/- REACH (cut at
| the range's ends, where NME folds back), the draw even between the span's ends in the curve's
| shape, and back. Keeps every register but d0.
mutate:
        movem.l %d1-%d7/%a0,-(%sp)
        moveq   #0,%d3
        move.w  %d1,%d3                 | d3: the maximum
        move.l  %d3,%d4
        addq.l  #1,%d4                  | d4: the number of values
        add.w   %d0,%d0
        addq.w  #1,%d0
        swap    %d0
        lsr.l   #2,%d0                  | (2v + 1) x 16384
        divu.w  %d4,%d0
        ext.l   %d0
        move.l  %d0,%d6                 | d6: x
        move.l  %d3,%d5
        mulu.w  #REACH,%d5
        divu.w  %d4,%d5
        ext.l   %d5                     | d5: the reach
        sub.l   %d5,%d0
        bpl.s   1f
        moveq   #0,%d0
1:      moveq   #0,%d1                  | into the shape
        bsr.s   shape
        move.l  %d0,%d7                 | d7: the low end, shaped
        move.l  %d6,%d0
        add.l   %d5,%d0
        moveq   #1,%d1
        ror.w   #1,%d1                  | 32768
        cmp.l   %d1,%d0
        bls.s   2f
        move.l  %d1,%d0
2:      moveq   #0,%d1
        bsr.s   shape
        sub.l   %d7,%d0
        move.l  %d0,%d5                 | d5: the span, shaped
        bsr     rnd
        andi.w  #0x7FFF,%d0
        mulu.w  %d5,%d0
        bsr     q15
        add.l   %d7,%d0                 | the draw
        moveq   #5,%d1                  | and back
        bsr.s   shape
        mulu.w  %d4,%d0
        bsr     q15                     | x (the number of values) / 32768
        cmp.l   %d3,%d0
        bls.s   3f
        move.l  %d3,%d0
3:      movem.l (%sp)+,%d1-%d7/%a0
        rts

| d0 / 32768 (d0 below 2^31). Keeps all but d0.
q15:
        add.l   %d0,%d0
        clr.w   %d0
        swap    %d0
        rts

| d0 (Q15) into curve d2's shape (d1 = 0) or back (d1 = 5), by acts: 0 as it is, 1 pow, 2 pow's
| inverse, 3 cube, 4 cube's inverse. Keeps all but d0, d1 and a0.
shape:
        add.w   %d2,%d1
        move.b  acts(%pc,%d1.w),%d1
        beq.s   9f
        lea     f_pow(%pc),%a0
        cmpi.b  #3,%d1
        bcs.s   1f
        lea     f_cube(%pc),%a0
1:      btst    #0,%d1
        beq.s   inverse
        jmp     (%a0)
9:      rts
acts:   .byte   0, 0, 2, 1, 4           | into the shape: by curve (0-4)
        .byte   0, 0, 1, 2, 3           | and back
        .balign 2

| The largest a (Q15) with f(a) <= d0, f at a0 (rising): by halves.
inverse:
        movem.l %d1-%d4,-(%sp)
        move.l  %d0,%d4                 | d4: the target
        moveq   #0,%d2                  | d2: low
        moveq   #1,%d3
        ror.w   #1,%d3                  | d3: high, 32768
1:      cmp.l   %d3,%d2
        bcc.s   3f
        move.l  %d2,%d0
        add.l   %d3,%d0
        addq.l  #1,%d0
        lsr.l   #1,%d0
        move.l  %d0,%d1
        jsr     (%a0)
        cmp.l   %d4,%d0
        bhi.s   2f
        move.l  %d1,%d2
        bra.s   1b
2:      move.l  %d1,%d3
        subq.l  #1,%d3
        bra.s   1b
3:      move.l  %d2,%d0
        movem.l (%sp)+,%d1-%d4
        rts

| a^2.5 (Q15): NME's FineHigh shape, and FineLow's way back. Keeps all but d0.
f_pow:
        movem.l %d1-%d4,-(%sp)
        move.l  %d0,%d1
        mulu.w  %d0,%d1
        exg     %d0,%d1
        bsr     q15
        exg     %d0,%d1                 | d1: a^2
        swap    %d0
        lsr.l   #1,%d0                  | a x 32768: its square root is a^0.5 in Q15
        moveq   #0,%d2                  | d2: the root, bit by bit
        move.l  #0x40000000,%d3
1:      move.l  %d2,%d4
        add.l   %d3,%d4
        lsr.l   #1,%d2
        cmp.l   %d4,%d0
        bcs.s   2f
        sub.l   %d4,%d0
        add.l   %d3,%d2
2:      lsr.l   #2,%d3
        bne.s   1b
        move.l  %d2,%d0
        mulu.w  %d1,%d0
        bsr     q15
        movem.l (%sp)+,%d1-%d4
        rts

| 0.5 (1 + (2w - 1)^3) (Q15): NME's Centered way back, and its shape's inverse. Keeps all but d0.
f_cube:
        movem.l %d1-%d2,-(%sp)
        add.l   %d0,%d0
        subi.l  #32768,%d0
        smi     %d2
        bpl.s   1f
        neg.l   %d0
1:      move.l  %d0,%d1
        mulu.w  %d0,%d0
        bsr     q15
        mulu.w  %d1,%d0
        bsr     q15
        tst.b   %d2
        beq.s   2f
        neg.l   %d0
2:      addi.l  #32768,%d0
        asr.l   #1,%d0
        movem.l (%sp)+,%d1-%d2
        rts

| The next random number, in d0 (xorshift32). Keeps all but d0.
rnd:
        movem.l %d1-%d2/%a0,-(%sp)
        lea     state(%pc),%a0
        move.l  RNG(%a0),%d0
        move.l  %d0,%d1
        moveq   #13,%d2
        lsl.l   %d2,%d1
        eor.l   %d1,%d0
        move.l  %d0,%d1
        moveq   #17,%d2
        lsr.l   %d2,%d1
        eor.l   %d1,%d0
        move.l  %d0,%d1
        lsl.l   #5,%d1
        eor.l   %d1,%d0
        move.l  %d0,RNG(%a0)
        movem.l (%sp)+,%d1-%d2/%a0
        rts

| d0 into slot d6, section d5, module d4, parameter d3, as the panel does: into the record (for
| the editor too) and to the DSP. Keeps d2-d7, a1-a6.
setparam:
        movem.l %d2-%d7/%a1-%a6,-(%sp)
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
        movem.l (%sp)+,%d2-%d7/%a1-%a6
        rts

| a0: a 16-character text whose '#' becomes the variation's letter (d7), on the second line.
showvar:
        bsr.s   copyline
        bra.s   show

| a0's text into the state's LINE, the '#' made d7's letter and spaces after it up to 16
| characters: a0 the line.
copyline:
        lea     state(%pc),%a4
        lea     LINE(%a4),%a1
        moveq   #15,%d1
1:      move.b  (%a0)+,%d0
        beq.s   3f
        cmpi.b  #'#',%d0
        bne.s   2f
        moveq   #'A',%d0
        add.b   %d7,%d0
2:      move.b  %d0,(%a1)+
        dbra    %d1,1b
        bra.s   4f
3:      subq.l  #1,%a0                  | the end: spaces from here
        moveq   #' ',%d0
        bra.s   2b
4:      clr.b   (%a1)
        lea     LINE(%a4),%a0
        rts

show:
        move.w  #1,-(%sp)               | the second line
        move.l  %a0,-(%sp)
        jsr     PRINT
        addq.l  #6,%sp
        rts

| Shown as they are (16 characters, the line's whole width)
t_store:    .asciz "Store var: A-D  "   | Assign + Left
t_recall:   .asciz "Recall var: A-D "   | Assign + Right
| through showvar
t_stored:   .asciz "Var # stored"
t_recalled: .asciz "Var # recalled"
t_empty:    .asciz "Var # is empty"
t_other:    .asciz "Var #: other pch"
t_big:      .asciz "Var #: too big"
t_random:   .asciz "Random"
t_rbig:     .asciz "Random: too big"
        .balign 2
state:  .byte   0, 0                    | PENDING, ASSIGN
        .space  18                      | LINE
        .long   0x2545F491              | RNG
        .word   0, 0, 0, 0                | SEEDS
        .byte   0, 0                    | LATE, pad
| How the random moves each type's parameters (make_curves.py).
curves: .incbin "curves.bin"
