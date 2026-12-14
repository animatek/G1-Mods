| Cartesian's switches, the 68k side: the routine of every one of the sixteen On switches (parameters 16-31).
| A switch turned changes which steps of every path are on, so the routine works out all sixteen paths'
| windows (cartesian.asm) and writes them to the module's X words: path p's window is a word whose bit 15 - t
| is set when the cell of the path's step t is on. The DSP finds the next step that is on from it with a
| rotate and a count of leading zeros, whatever the path.
|
| Called as any parameter's routine, by the OS's loop over the voices at $10DA00 (modules/lucy/build.py,
| pattern()), with the place (slot, section, voice, module, parameter) in a2 and the section's table of
| modules in a4; on the stack the request the X writer takes and the value. The switch's own stub
| (build.py) adds its number in d1's low word, the X word of the first window in its high word, and the paths'
| table (sixteen paths of sixteen cells, a byte each) in a0.
| The switch turned has its new value in the call; the other fifteen are read from the module's record,
| +$24 + 8 * parameter + 5.
|
| Assembled with GNU as for the CPU32 (tools/m68kasm.sh, or m68k-elf-as -mcpu=cpu32); position independent.
|   $10D142(request.l, value.l, x_word.w)   a control type's X word

        .equ WRITE_X,  0x10D142
        .equ VALUES,   0x29 + 8 * 16        | the first switch's value in the record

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
| d4 = the cells that are on, bit c for cell c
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
| the sixteen windows
        moveq   #0,%d5                      | the path
4:      moveq   #0,%d0
        moveq   #15,%d2
5:      add.l   %d0,%d0
        move.b  (%a5)+,%d6                  | the cell of the path's next step
        btst    %d6,%d4
        beq.s   6f
        addq.l  #1,%d0
6:      dbra    %d2,5b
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
