| Cartesian's switches, the 68k side: the routine of every one of the sixteen On switches (parameters 16-31)
| and of Off (parameter 34: Skip 0, Wait 1). A switch turned changes which steps of every path are on, so the
| routine works out all sixteen paths' windows (cartesian.asm) and writes them to the module's X words: path
| p's window is a word whose bit 15 - t is set when the cell of the path's step t is on, or every bit in Wait
| (a clock lands on every cell). The DSP finds the next step that is on from it with a rotate and a count of
| leading zeros, whatever the path. It also writes ON, bit c set when cell c is on: in Wait the DSP gives an
| off cell no gate and holds Out.
|
| Called as any parameter's routine, by the OS's loop over the voices at $10DA00 (modules/lucy/build.py,
| pattern()), with the place (slot, section, voice, module, parameter) in a2 and the section's table of
| modules in a4; on the stack the request the X writer takes and the value. The switch's own stub
| (build.py) adds its number in d1's low word (Off: 16), the X word of the first window in its high word, and the paths'
| table (sixteen paths of sixteen cells, a byte each) in a0.
| The switch turned has its new value in the call; the others and Off are read from the module's record,
| +$24 + 8 * parameter + 3 (the value in use: a morph writes it, +5 is the knob). ON is the X word 18 below the first window (build.py checks it).
|
| Assembled with GNU as for the CPU32 (tools/m68kasm.sh, or m68k-elf-as -mcpu=cpu32); position independent.
|   $10D142(request.l, value.l, x_word.w)   a control type's X word

        .equ WRITE_X,  0x10D142
        .equ VALUES,   0x27 + 8 * 16        | the first switch's value in use in the record (+3; +5 is the knob's own, which a morph leaves)
        .equ OFFV,     0x27 + 8 * 34        | Off's
        .equ ON_BELOW, 18                   | ON's X word, below the first window's

        .text
access:
        movem.l %d2-%d7/%a2-%a5,-(%sp)      | 10 registers: the request at 44(sp), the value at 48(sp)
        movea.l %a0,%a5                     | the paths
        move.l  %d1,%d7
        swap    %d7                         | d7.w = the first window's X word
        moveq   #0,%d0
        move.b  3(%a2),%d0                  | the place's module
        movea.l 0(%a4,%d0.l*4),%a3          | its record
        move.l  48(%sp),%d3                 | the value
        movea.l 44(%sp),%a2                 | the request
| d6 = Wait: Off's value (the call's, when Off is the one turned)
        move.b  OFFV(%a3),%d6
        cmpi.w  #16,%d1
        bne.s   0f
        move.b  %d3,%d6
| d4 = the cells that are on, bit c for cell c
0:
        lea     VALUES(%a3),%a1
        moveq   #0,%d4
        moveq   #15,%d2
1:      move.b  0(%a1,%d2.w*8),%d0
        cmp.w   %d1,%d2
        bne.s   2f
        move.b  %d3,%d0                     | the switch turned: its new value
2:      tst.b   %d0
        beq.s   3f
        bset    %d2,%d4
3:      dbra    %d2,1b
| ON
        move.w  %d7,%d0
        subi.w  #ON_BELOW,%d0
        move.w  %d0,-(%sp)
        move.l  %d4,-(%sp)
        move.l  %a2,-(%sp)
        jsr     WRITE_X
        lea     10(%sp),%sp
| the sixteen windows
        moveq   #0,%d5                      | the path
4:      moveq   #0,%d0
        moveq   #15,%d2
5:      add.l   %d0,%d0
        move.b  (%a5)+,%d1                  | the cell of the path's next step
        btst    %d1,%d4
        beq.s   6f
        addq.l  #1,%d0
6:      dbra    %d2,5b
        tst.b   %d6
        beq.s   7f
        move.w  #-1,%d0                     | Wait: every step (d0's top word is 0)
7:
        move.w  %d7,-(%sp)
        move.l  %d0,-(%sp)
        move.l  %a2,-(%sp)
        jsr     WRITE_X
        lea     10(%sp),%sp
        addq.w  #1,%d7
        addq.w  #1,%d5
        cmpi.w  #16,%d5
        bne.s   4b
        movem.l (%sp)+,%d2-%d7/%a2-%a5
        rts
