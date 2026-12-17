| KnobCV's 68k side: the OS's main loop calls this once a turn, in place of its own first call
| ($1156BE, at $100E6E), which it makes first (chained with Note Out's and CtrlSend's polls, whose
| way of finding their modules this is: modules/note-out/noteout_poll.s).
|
| It finds the KnobCV modules of the four slots and, for each, reads its word from its DSP (In
| times Amount, -127..127: knobcv.asm), looks up what the panel's knob of its Knob parameter is
| assigned to in the slot's knob table, and gives that parameter the value it has in the patch
| plus the word's share of its range, kept to 0..maximum: with the OS's own "to the DSP" routine,
| so the value in the patch stays as it is, the editor is told nothing, and the parameter comes
| back to its own value when the word is 0. It does so only when the value to give, or the
| parameter's own value, is not what it was the last time. A turn of the main loop looks at one
| module pointer and at one of the modules it follows (eight at most, each in its turn).
| A patch loaded again (from a bank, or sent again by the editor) may put the module's record
| where it was, so that nothing here tells: the module's word has a bit that is set for half a
| second after its data is set up, and when that bit goes out the parameter is given its value
| again. A knob assigned to a morph group, or to nothing, is left alone. A parameter it turned and no
| longer does (Knob turned to another knob, the knob assigned to something else, the module
| deleted) is given its own value again first.
|
| Assembled with GNU as for the CPU32 (tools/m68kasm.sh); position independent. TYPE comes from
| the build (--defsym): the variant's internal type, which is what a module's record holds.
|
| The OS, rack 3.03 (G1-Emu/NOTES.md, G1-Mods/NOTES.md, system/panel/panel.s):
|   slot block       $1AB988 + slot * $6000; module pointers, a long an index: +$467A common,
|                    +$4C66 poly; voice records from +$228 of the same; the knob table at +$5C36,
|                    four bytes a knob: section (0 common, 1 poly, 2 morph), module (0: none),
|                    parameter
|   module record    the type at +$0E, its X base (word) at +8; a parameter's value at
|                    +$24 + 8 * parameter + 5
|   $1C3B18 + type * 48   the type's number of parameters (a byte); at +4 a pointer to them,
|                    12 bytes each, the maximum last
|   $10C32E(dsp.w, address.l)   reads an X word through the DSP's host port
|   $10D8D8(slot.w, section.w, module.w, parameter.w, value.w)   a parameter's value to the DSP

        .equ SLOTS,      0x1AB988
        .equ SLOT_SIZE,  0x6000
        .equ COMMON,     0x467A
        .equ POLY,       0x4C66
        .equ KNOBS,      0x5C36
        .equ VOICES,     0x228
        .equ READ_X,     0x10C32E
        .equ APPLY_P,    0x10D8D8
        .equ PCOUNT,     0x1C3B18
        .equ PNAMES,     0x1C3B1C
        .equ OS_FIRST,   0x1156BE
        .equ P_KNOB,     0x24+5          | the module's own Knob parameter, in its record
        .equ MAX,        8               | modules followed at once
        .equ RAM_LO,     0x100000
        .equ RAM_HI,     0x1FFF00
        .ifdef MICRO                     | the Micro Modular: one DSP and one slot (--defsym MICRO=1)
        .equ DSPS,       1
        .equ CURSORS,    0xFF            | the section and the index
        .else
        .equ DSPS,       4
        .equ CURSORS,    0x3FF           | the slot, the section and the index
        .endif
        .equ SCAN_STEP,  1               | module pointers looked at a turn (1,024 in all: a new module is
                                         | found within a third of a second)

| an entry, 26 bytes
        .equ E_MOD,      0               | module record (0: free)
        .equ E_VOICE,    4               | voice record
        .equ E_SLOT,     8               | the module pointer's address
        .equ E_COMMON,   12              | the slot's common module pointers
        .equ E_NUM,      16              | the slot's number (word)
        .equ E_GIVEN,    18              | the value last given, or $FF
        .equ E_OWN,      19              | the parameter's own value then
        .equ E_TGT,      20              | what it turned last: section << 16 | module << 8 | parameter (0: nothing)
        .equ E_NEW,      24              | the module's word said "new" at its last turn
        .equ E_SIZE,     26

        .equ S_CURSOR,   0               | the next pointer to look at: slot, section, index
        .equ S_TURN,     2               | the entry whose turn it is (word)
        .equ S_ENTRIES,  4

        .text
        .globl poll
poll:
        jsr     OS_FIRST                 | the call this one replaces
        movem.l %d2-%d7/%a2-%a5,-(%sp)
        lea     (state,%pc),%a5
        bsr     scan

        move.w  S_TURN(%a5),%d0          | one entry a turn, each in its turn: the main loop has very
        addq.w  #1,%d0                   | little to spare (CHANGELOG, 2026-11: a third poll that looked
        andi.w  #MAX-1,%d0               | at 16 pointers a turn made the FlipFlop miss its clock; this
        move.w  %d0,S_TURN(%a5)          | one did the same at 8, in G1-Emu)
        mulu.w  #E_SIZE,%d0
        lea     S_ENTRIES(%a5,%d0.l),%a4
        tst.l   E_MOD(%a4)
        beq.w   done
        movea.l E_SLOT(%a4),%a0          | still this module, of our type?
        move.l  (%a0),%d0
        cmp.l   E_MOD(%a4),%d0
        bne.w   gone
        movea.l %d0,%a2                  | a2 = our module's record
        cmpi.b  #TYPE,0x0E(%a2)
        bne.w   gone
        bsr     target                   | d0 = what its knob is assigned to (0: nothing to turn)
        movea.l %d0,%a3
        move.l  E_TGT(%a4),%d1           | a parameter it turned before, and no longer does (Knob
        beq.s   1f                       | turned, the knob assigned anew): back to its own value
        cmp.l   %d0,%d1
        beq.s   1f
        bsr     restore
        bra.w   done
1:      move.l  %a3,%d0
        beq.w   done
        moveq   #0,%d0                   | a1 = the parameter's module, d3-d5 as target left them
        move.b  0x0E(%a1),%d0            | its type: the parameter's maximum
        mulu.w  #48,%d0
        lea     PNAMES,%a0
        move.l  (%a0,%d0.l),%d0
        beq.w   done
        movea.l %d0,%a0
        move.w  %d3,%d0
        mulu.w  #12,%d0
        moveq   #0,%d6
        move.b  11(%a0,%d0.l),%d6        | d6 = the maximum
        move.w  %d3,%d0
        lsl.w   #3,%d0
        moveq   #0,%d2
        move.b  0x24+5(%a1,%d0.w),%d2    | d2 = the parameter's own value
        movem.l %d2-%d6/%a3,-(%sp)
        moveq   #0,%d0
        bsr     readx                    | the word: -127..127 in its low byte, bit 8 while the module is new
        movem.l (%sp)+,%d2-%d6/%a3
        btst    #8,%d0
        sne     %d1
        bne.s   6f
        tst.b   E_NEW(%a4)               | new no longer: the patch has been loaded (again), and every
        beq.s   6f                       | parameter put at its own value: this one is given its value again
        move.b  #0xFF,E_GIVEN(%a4)
6:      move.b  %d1,E_NEW(%a4)
        ext.w   %d0                      | the low byte's sign
        ext.l   %d0
        move.w  %d6,%d1
        addq.w  #1,%d1
        muls.w  %d1,%d0                  | the word's share of the range
        asr.l   #7,%d0
        add.l   %d2,%d0                  | around the parameter's own value
        bpl.s   2f
        moveq   #0,%d0
2:      cmp.l   %d6,%d0
        bls.s   3f
        move.l  %d6,%d0
3:      cmp.b   E_GIVEN(%a4),%d0         | given already, and the parameter's own value the same?
        bne.s   4f
        cmp.b   E_OWN(%a4),%d2
        beq.s   done
4:      move.b  %d0,E_GIVEN(%a4)
        move.b  %d2,E_OWN(%a4)
        move.l  %a3,E_TGT(%a4)
        bsr     apply
        bra.s   done
gone:   tst.l   E_TGT(%a4)               | the module is gone: what it turned, back to its own value
        beq.s   5f
        bsr     restore
5:      clr.l   E_MOD(%a4)
done:   movem.l (%sp)+,%d2-%d7/%a2-%a5
        rts

| What the knob of our module's Knob parameter (a2 its record) is assigned to, in entry a4's slot:
| d0 = section << 16 | module << 8 | parameter, and d5, d4, d3 the three, a1 the module's record;
| d0 = 0 when it is nothing this turns (no module, a morph group, a record that is not one).
target: moveq   #0,%d0
        move.b  P_KNOB(%a2),%d0
        lsl.w   #2,%d0
        movea.l E_COMMON(%a4),%a0
        lea     KNOBS-COMMON(%a0),%a0
        adda.l  %d0,%a0
        moveq   #0,%d5
        move.b  (%a0),%d5                | the section
        moveq   #0,%d4
        move.b  1(%a0),%d4               | the module
        moveq   #0,%d3
        move.b  2(%a0),%d3               | the parameter
| a1 = the record of module d4 in section d5 of entry a4's slot, if it has a parameter d3;
| d0 = the three packed, or 0
record: tst.b   %d4
        beq.s   none
        cmpi.b  #1,%d5
        bhi.s   none                     | a morph group
        movea.l E_COMMON(%a4),%a0
        bne.s   1f
        lea     POLY-COMMON(%a0),%a0
1:      move.l  %d4,%d0
        lsl.l   #2,%d0
        move.l  (%a0,%d0.l),%d0
        beq.s   none
        cmpi.l  #RAM_LO,%d0
        bcs.s   none
        cmpi.l  #RAM_HI,%d0
        bcc.s   none
        btst    #0,%d0
        bne.s   none
        movea.l %d0,%a1
        moveq   #0,%d0
        move.b  0x0E(%a1),%d0            | its type has that many parameters?
        beq.s   none
        mulu.w  #48,%d0
        lea     PCOUNT,%a0
        cmp.b   (%a0,%d0.l),%d3
        bcc.s   none
        move.l  %d5,%d0
        lsl.l   #8,%d0
        or.b    %d4,%d0
        lsl.l   #8,%d0
        or.b    %d3,%d0
        tst.l   %d0                      | never 0: a module's number is 1 and up
        rts
none:   moveq   #0,%d0
        rts

| The parameter entry a4 turned last (E_TGT) gets its own value again, if it is still there.
restore:
        move.l  E_TGT(%a4),%d0
        clr.l   E_TGT(%a4)
        move.b  #0xFF,E_GIVEN(%a4)
        moveq   #0,%d3
        move.b  %d0,%d3
        lsr.l   #8,%d0
        moveq   #0,%d4
        move.b  %d0,%d4
        lsr.l   #8,%d0
        moveq   #0,%d5
        move.b  %d0,%d5
        bsr     record
        beq.s   1f
        move.w  %d3,%d0
        lsl.w   #3,%d0
        move.b  0x24+5(%a1,%d0.w),%d0    | its own value
        bsr     apply
1:      rts

| The value d0 to parameter d3 of module d4, section d5, of entry a4's slot: to the DSP, as a
| knob's turn is before it is stored.
apply:  andi.w  #0xFF,%d0
        move.w  %d0,-(%sp)               | apply(slot, section, module, parameter, value)
        move.w  %d3,-(%sp)
        move.w  %d4,-(%sp)
        move.w  %d5,-(%sp)
        move.w  E_NUM(%a4),-(%sp)
        jsr     APPLY_P
        lea     10(%sp),%sp
        rts

| X word d0 of entry a4's module, through the host port, into d0
readx:  movea.l E_VOICE(%a4),%a0
        movea.l E_MOD(%a4),%a1
        moveq   #0,%d1
        move.w  8(%a0),%d1
        add.l   %d1,%d0
        move.w  8(%a1),%d1
        add.l   %d1,%d0
        move.l  %d0,-(%sp)               | the address
        moveq   #0,%d0
        move.b  (%a0),%d0
        move.w  %d0,-(%sp)               | the DSP
        jsr     READ_X
        addq.l  #6,%sp
        rts

| SCAN_STEP more module pointers, from the cursor (bits 9-8 the slot, 7 the section, poly when
| set, 6-0 the index): a KnobCV there not followed yet gets a free entry.
scan:   movem.l %d7/%a4,-(%sp)
        moveq   #SCAN_STEP-1,%d4
s_next: move.w  S_CURSOR(%a5),%d2
        move.w  %d2,%d0
        addq.w  #1,%d0
        andi.w  #CURSORS,%d0
        move.w  %d0,S_CURSOR(%a5)
        move.w  %d2,%d3
        andi.w  #0x7F,%d3                | the index
        beq.w   s_done                   | 0 is no module
        move.w  %d2,%d0
        lsr.w   #8,%d0                   | the slot
        mulu.w  #SLOT_SIZE,%d0
        addi.l  #SLOTS+COMMON,%d0
        movea.l %d0,%a2                  | the slot's common module pointers
        btst    #7,%d2
        beq.s   1f
        addi.l  #POLY-COMMON,%d0
1:      movea.l %d0,%a3                  | the section's module pointers
        moveq   #0,%d0
        move.w  %d3,%d0
        lsl.w   #2,%d0
        lea     (%a3,%d0.l),%a1          | the pointer's address
        move.l  (%a1),%d0
        beq.w   s_done
        cmpi.l  #RAM_LO,%d0              | a pointer into RAM, even (a slot never used holds
        bcs.w   s_done                   | whatever the RAM had at power-on)
        cmpi.l  #RAM_HI,%d0
        bcc.w   s_done
        btst    #0,%d0
        bne.w   s_done
        movea.l %d0,%a0
        cmpi.b  #TYPE,0x0E(%a0)
        bne.w   s_done
        cmpi.b  #DSPS-1,VOICES(%a3)      | and the section's DSP one of the four
        bhi.w   s_done
        lea     S_ENTRIES(%a5),%a4       | followed already?
        moveq   #MAX-1,%d7
2:      cmp.l   E_MOD(%a4),%d0
        beq.w   s_done
        lea     E_SIZE(%a4),%a4
        dbra    %d7,2b
        lea     S_ENTRIES(%a5),%a4       | a free entry
        moveq   #MAX-1,%d7
3:      tst.l   E_MOD(%a4)
        beq.s   4f
        lea     E_SIZE(%a4),%a4
        dbra    %d7,3b
        bra.w   s_done                   | none: not followed
4:      move.l  %d0,E_MOD(%a4)
        move.l  %a1,E_SLOT(%a4)
        lea     VOICES(%a3),%a0
        move.l  %a0,E_VOICE(%a4)
        move.l  %a2,E_COMMON(%a4)
        move.w  %d2,%d0
        lsr.w   #8,%d0
        move.w  %d0,E_NUM(%a4)
        move.b  #0xFF,E_GIVEN(%a4)
        move.b  #0xFF,E_OWN(%a4)
        clr.l   E_TGT(%a4)
        clr.b   E_NEW(%a4)
s_done: dbra    %d4,s_next
        movem.l (%sp)+,%d7/%a4
        rts

        .even
state:
        .fill   S_ENTRIES+MAX*E_SIZE,1,0
