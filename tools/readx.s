| read_x_bounded(dsp.w, address.l) -> d0: the OS's X read ($10C32E, $10C34E in the 3.03b) with a way
| out, in its place for every call of it in the package (tools/g1rom.py, _bounded_reads).
|
| The OS's read writes the address and two host commands ($BF, then $BB) to the DSP's host port and
| waits for the answer with no way out, so a DSP that does not answer stops the main loop for good.
| This one asks the same way, after checking the DSP number (0-3) and taking away an answer left by
| a read that gave up, and waits TRIES turns at most. Each answer is kept by DSP and address (CACHE
| entries); a read that gets none gives the last one kept (0 if none), so a poll sees no change.
|
| The commands are written with the 68k's interrupts off, each waited on until the DSP has taken it (HC,
| CVR's bit 7, clear; HCTRIES turns at most): the OS's tick interrupt ($1008A4 in the 3.03b) writes $C7
| to every DSP's CVR through $10C2F6, which does not wait for HC, and on the Key one such write in the
| moment between our $BB and the DSP taking it replaced it, so no answer came (2026-12-14, R3's display:
| CVR $47, ISR $06). The OS's own read has the same race and waits for ever.
|
| A DSP that gave up is marked with the tick it did: its reads come from the cache at once, and it
| is asked again only after RETRY ticks, so a dead DSP costs one wait each RETRY instead of one per
| read (nine LEDs on it made the main loop crawl). An answer clears the mark.
|
| DIAG (--defsym DIAG=1, a diagnostic build): a read that gives up also prints on the display what
| was asked and what the host port says, on the first time and every 16th after:
|   DSPn dead cccccc       n the DSP, cccccc the caller (the return address of the call)
|   Xaaaa Cvv Iss kk       aaaa the X address, vv the port's CVR, ss its ISR, kk give-ups so far
| CVR with bit 7 set ($BB) is a host command the DSP never took (it takes none at all: crashed, or
| its interrupts off); $3B is one it took and did not answer; another value is someone else's command
| written over ours (R3: $47, the tick's $C7). ISR: RXDF bit 0, TXDE 1, TRDY 2, HF2 3,
| HF3 4, HREQ 7.
|
| Keeps every register but d0 (the OS's kept all but d0 and a0). Called from the main loop only.
| Assembled with GNU as for the CPU32 (tools/m68kasm.sh, or Homebrew's m68k-elf-as: the same
| bytes); position independent, its data at its end. The OS's addresses are the rack's: the build
| moves them for the 3.03b (RACK303B_CODE_CONSTANTS).

        .equ PORTS,  0x15BD68           | the four DSPs' host ports (long pointers)
        .equ TICK,   0x1C57E0           | the PIT's count, 4,096 a second
        .equ PRINT,  0x1048CC           | the display's print(text.l, line.w)
        .equ TRIES,  0x2000             | turns of the wait: a few ms, where an answer takes µs
        .equ HCTRIES, 256               | turns of the wait for HC to clear, interrupts off: well under 1 ms
        .equ RETRY,  1024               | ticks: a DSP that gave up is asked again after 250 ms
        .equ CACHE,  64
        .ifndef DIAG
        .equ DIAG,   0
        .endif

read_x:
        movem.l %d1-%d2/%a0-%a2,-(%sp)  | the caller's return at 20(sp), the DSP 24 (its byte 25), the address 26
        moveq   #0,%d0
        move.b  25(%sp),%d0
        cmp.b   #3,%d0
        bhi.w   fail                    | no such DSP
        lea     dead(%pc),%a1
        move.l  (%a1,%d0.w*4),%d1       | the tick it gave up at; 0 while it answers
        beq.s   ask
        move.l  TICK,%d2
        sub.l   %d1,%d2
        cmp.l   #RETRY,%d2
        bcs.w   fail                    | not yet: from the cache at once
ask:
        movea.l #PORTS,%a0
        movea.l (%a0,%d0.w*4),%a2
        move.w  %sr,-(%sp)              | the address now at 28(sp)
        ori.w   #0x0700,%sr             | no interrupt writes its own command over ours
        btst    #0,2(%a2)
        beq.s   1f
        move.l  4(%a2),%d1              | an answer that came too late, away
1:      move.l  28(%sp),4(%a2)          | the address
        move.b  #0xBF,1(%a2)            | the two host commands, as the OS's, each taken before the next
        bsr.s   taken
        bmi.s   3f
        move.b  #0xBB,1(%a2)
        bsr.s   taken
3:      move.w  (%sp)+,%sr              | the interrupts as they were (and the flags: d2 says)
        tst.w   %d2
        bmi.s   gaveup                  | not taken
        move.w  #TRIES-1,%d2
2:      btst    #0,2(%a2)
        dbne    %d2,2b                  | until the answer is there, or the turns are over
        beq.s   gaveup
        clr.l   (%a1,%d0.w*4)           | it answers
        move.l  4(%a2),%d0
        bsr.s   entry
        move.l  %d1,(%a0)+              | kept
        move.l  %d0,(%a0)
        bra.s   done
gaveup:
        move.l  TICK,%d1
        moveq   #1,%d2
        or.l    %d2,%d1                 | never 0
        move.l  %d1,(%a1,%d0.w*4)
        .if DIAG
        bsr     show
        .endif
fail:
        bsr.s   entry
        moveq   #0,%d0
        cmp.l   (%a0)+,%d1
        bne.s   done                    | none kept
        move.l  (%a0),%d0               | the last answer
done:
        movem.l (%sp)+,%d1-%d2/%a0-%a2
        rts

| Waits for the DSP to take the host command in a2's CVR (HC clear): d2 -1 and N set if it did not.
taken:
        move.w  #HCTRIES-1,%d2
1:      tst.b   1(%a2)
        dbpl    %d2,1b
        tst.w   %d2
        rts

| a0 = the entry of the DSP and address asked, d1 = their key (the address's 24 bits, the DSP above);
| d2 used. Under the bsr: the DSP's byte at 29(sp), the address at 30(sp).
entry:
        move.l  30(%sp),%d1
        and.l   #0xFFFFFF,%d1
        moveq   #0,%d2
        move.b  29(%sp),%d2
        ror.l   #8,%d2
        or.l    %d2,%d1
        move.l  %d1,%d2
        rol.l   #8,%d2
        add.l   %d1,%d2
        and.w   #CACHE-1,%d2
        lsl.w   #3,%d2
        lea     cache(%pc),%a0
        adda.w  %d2,%a0
        rts

        .if DIAG
| d0 = the DSP, a2 = its port. Under the bsr: the caller's return at 24(sp), the DSP's byte 29, the
| address 30; after the movem below (28 bytes), 52, 57 and 58.
show:
        move.b  1(%a2),%d1              | CVR and ISR now, before anything else touches the port
        lsl.w   #8,%d1
        move.b  2(%a2),%d1
        movem.l %d0-%d3/%a0-%a2,-(%sp)
        lea     count(%pc),%a0
        addq.b  #1,(%a0,%d0.w)
        move.b  (%a0,%d0.w),%d2
        and.b   #15,%d2
        cmp.b   #1,%d2
        bne.s   9f                      | the first time and every 16th
        move.w  %d1,%a1                 | (CVR, ISR) kept a moment
        lea     line0+3(%pc),%a0
        move.l  %d0,%d1
        moveq   #1,%d2
        bsr.s   hex                     | the DSP
        addq.l  #6,%a0                  | past " dead "
        move.l  52(%sp),%d1
        moveq   #6,%d2
        bsr.s   hex                     | the caller
        lea     line1+1(%pc),%a0
        move.l  58(%sp),%d1
        moveq   #4,%d2
        bsr.s   hex                     | the X address
        addq.l  #2,%a0
        move.w  %a1,%d1
        lsr.w   #8,%d1
        moveq   #2,%d2
        bsr.s   hex                     | CVR
        addq.l  #2,%a0
        move.w  %a1,%d1
        moveq   #2,%d2
        bsr.s   hex                     | ISR
        addq.l  #1,%a0
        move.l  (%sp),%d0
        lea     count(%pc),%a1
        move.b  (%a1,%d0.w),%d1
        moveq   #2,%d2
        bsr.s   hex                     | give-ups
        clr.w   -(%sp)
        pea     line0(%pc)
        jsr     PRINT
        move.w  #1,4(%sp)
        pea     line1(%pc)
        move.l  (%sp)+,(%sp)
        jsr     PRINT
        addq.l  #6,%sp
9:      movem.l (%sp)+,%d0-%d3/%a0-%a2
        rts

| d1's low d2 digits in hex to a0 (advanced past them); d1, d2, d3 used.
hex:
        moveq   #8,%d3
        sub.w   %d2,%d3
        lsl.w   #2,%d3
        rol.l   %d3,%d1                 | the first digit wanted at the top
        subq.w  #1,%d2
1:      rol.l   #4,%d1
        move.b  %d1,%d3
        and.b   #15,%d3
        add.b   #'0',%d3
        cmp.b   #'9',%d3
        bls.s   2f
        addq.b  #7,%d3
2:      move.b  %d3,(%a0)+
        dbra    %d2,1b
        rts

line0:  .ascii  "DSP? dead ??????\0"
line1:  .ascii  "X???? C?? I?? ??\0"
        .even
count:  .byte   0, 0, 0, 0
        .endif

dead:   .long   0, 0, 0, 0
cache:  .space  8 * CACHE
