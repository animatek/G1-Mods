| micro: the Micro Modular's start, dressed up (G1MODS_HELLO=1 and/or G1MODS_LABEL on the Micro; tools/g1rom.py).
| The Micro has no LCD: two 7-segment digits. Its OS's start routine ($1013F6 in its 3.03b) shows "3.0" (sprintf
| "%d0" of 3, the left digit's dot lit), blinks the right dot three times and waits 900. The call that shows that
| "30" (jsr $102942, a string of two characters and a word on the stack) is replaced by a jsr here: this runs a
| sweep of the outer segments around the two digits (rounds as asked), scrolls a text through them, then goes on
| into the OS's own call with the stack as it came, so the start goes on as Clavia's.
|   text: a byte, the sweep's rounds (0: none), then the text, ending in 0; the build puts it after the code.
| The digits are drawn by the OS's multiplex from two bytes (left, right; a segment lit when its bit is low) and a
| copy for blinking two bytes on: both are written. A character is drawn with the OS's own font (ASCII, at FONT).
| DELAY, BACK, FONT and BUF are marks the build replaces with the OS's addresses, read off the image.
| Position independent. Assembled into micro.m68k (tools/m68kasm.sh).
        .equ    DELAY,  0x5A5A0002
        .equ    BACK,   0x5A5A0006
        .equ    FONT,   0x5A5A0008
        .equ    BUF,    0x5A5A000A
        .text
micro:
        movem.l %d2-%d3/%a2-%a4,-(%sp)
        movea.l #BUF,%a2
        movea.l #FONT,%a3
        lea     text(%pc),%a4
        moveq   #0,%d3
        move.b  (%a4)+,%d3              | the sweep's rounds
round:
        subq.w  #1,%d3
        bmi.s   scroll
        moveq   #0,%d2
step:
        lea     ring(%pc),%a0
        move.w  (%a0,%d2.w),%d0
        bsr.s   show
        pea     50.w
        jsr     DELAY
        addq.l  #4,%sp
        addq.w  #2,%d2
        cmpi.w  #16,%d2
        bne.s   step
        bra.s   round
scroll:
        tst.b   (%a4)
        beq.s   done
        tst.b   1(%a4)
        beq.s   done
window:                                 | the two characters from a4 on, for 250
        moveq   #0,%d1
        move.b  (%a4),%d1
        move.b  (%a3,%d1.w),%d0
        lsl.w   #8,%d0
        move.b  1(%a4),%d1
        move.b  (%a3,%d1.w),%d0
        bsr.s   show
        pea     250.w
        jsr     DELAY
        addq.l  #4,%sp
        addq.l  #1,%a4
        tst.b   1(%a4)
        bne.s   window
done:
        movem.l (%sp)+,%d2-%d3/%a2-%a4
        jmp     BACK
show:                                   | d0.w: left digit's segments, right digit's
        move.w  %d0,(%a2)
        move.w  %d0,2(%a2)
        rts
ring:                                   | one segment lit, around both digits: a, a, b, c, d, d, e, f
        .word   0xFEFF, 0xFFFE, 0xFFFD, 0xFFFB, 0xFFF7, 0xF7FF, 0xEFFF, 0xDFFF
text:
