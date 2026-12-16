; Lorenz (G1-Mods, frame8's variant 39): the Lorenz attractor, three chaotic outputs.
;   input 0 In            outputs 0 X, 1 Y, 2 Z
;   parameters 0 Rate, 1 Rho, 2 Sigma, 3 Level
; Audio rate. dx = sigma (y - x), dy = x (rho - z) - y, dz = x y - beta z (beta 8/3), one Euler step a
; sample, each state updated from the ones before it in the sample (x, then y with the new x, then z).
; The states are kept as 1/128 of Lorenz's (z reaches about 120 at Rho 63), the derivatives as 1/16 of
; theirs, and the time step dt as D = 16 dt = m 2^-k: Rate's routines send m (0.35 .. 0.64) and k
; (2 .. 17), dt from 0.01 down to about 1.7e-7 (15.9 octaves, 8 steps an octave). The step g D is the
; product g m (48 bits) shifted right by k, added to a state of two words, so the slowest rates still
; move the states (a step can be a millionth of a word's last bit).
; In is added to dx (a quarter of it): an LFO or a sound pushes the system. A tiny constant there too, so
; that the states never settle on 0, where the system would stay.
; Out: X, Y, and Z less its centre (rho - 1), each times Level, four times over.
; Rho glides: the knob's value is word 16, and word 8, the rho the code uses, moves 1/512 of the way to it
; each sample (5 ms at 96 kHz), so a knob step does not jump Z's centre (a click a step, heard on the Key).
; X data (17 words), in the order the code meets them:
; [0] m, [1] k, [2] y, [3] x, [4] sigma / 16, [5] 1/4, [6] the constant added to dx, [7] x's low word,
; [8] rho / 128, [9] z, [10] 1/128, [11] y's low word, [12] beta / 128, [13] z's low word, [14] Level,
; [15] 1/128, [16] Rho's knob, rho / 128.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 96 -> 80 cycles on the chip's dearest way (78 -> 74
; as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,y1            ; @in0  y1 = In
    lua (r3+$2),r2
    move r3,r1              ;       r1 -> m, k
; --- x: g = sigma (y - x) / 16 + In / 4 + the constant
    move x:(r2)+,a          ;       y
    move x:(r2)+,b          ;       x (and b0 = 0)
    sub b,a x:(r2)+,x1      ;       y - x; sigma / 16
    move a,y0
    mpy x1,y0,a x:(r2)+,x1  ;       ; 1/4
    mac y1,x1,a x:(r2)+,x1  ;       In / 4; the constant
    add x1,a x:(r1)+,y0     ;       ; m
    move x:(r2),b0          ;       x's low word
    move a,x0               ;       g
    mpy y0,x0,a x:(r1)-,x1  ;       g m; k
    normf x1,a              ;       g D
    add a,b
    move b0,x:(r2)+
    move b,x:(r3+$3)
    move b,x0               ;       x0 = x, new
; --- y: g = 8 (rho x - x z - y / 128)
    move x:(r2),a           ;       rho / 128, gliding
    move x:(r3+$10),b       ;       Rho's knob
    sub a,b
    asr #$9,b,b
    add b,a
    move x:(r3+$2),b        ;       y (and b0 = 0)
    move a,x:(r2)+ a,y0     ;       rho / 128
    mpy y0,x0,a x:(r2)+,y0  ;       rho x; z
    mac -y0,x0,a x:(r2)+,x1 b,y1 ;       - x z; 1/128
    mac -y1,x1,a            ;       - y / 128
    asl #$3,a,a
    move x:(r1)+,y1         ;       m
    move a,x1               ;       g
    mpy y1,x1,a x:(r1)-,y1  ;       g m; k
    normf y1,a              ;       g D
    move x:(r2),b0          ;       y's low word
    add a,b
    move b0,x:(r2)+
    move b,x:(r3+$2)
    move b,y1               ;       y1 = y, new
; --- z: g = 8 (x y - beta z / 128)
    mpy x0,y1,a x:(r2)+,x1  ;       x y; beta / 128
    mac -x1,y0,a            ;       - beta z
    asl #$3,a,a
    move y0,b               ;       z (and b0 = 0)
    move a,x1               ;       g
    move x:(r1)+,y0         ;       m
    mpy x1,y0,a x:(r1)-,y0  ;       g m; k
    normf y0,a              ;       g D
    move x:(r2),b0          ;       z's low word
    add a,b
    move b0,x:(r2)+
    move b,x:(r3+$9)
; --- the outputs, times Level, four times over; Z about its centre, rho - 1
    move x:(r2)+,y0         ;       Level
    mpy y0,x0,a
    asl #$2,a,a
    move x:(r3+$8),x1       ;       rho / 128
    sub x1,b x:(r2)+,x1     ;       ; 1/128
    add x1,b a,x:$0         ; @out0  z - (rho - 1); X
    mpy y1,y0,a
    asl #$2,a,a
    lua (r3+$11),r3         ;       r3 -> past the data
    move b,x1
    mpy x1,y0,b a,x:$0      ; @out1  Y
    asl #$2,b,b
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out2 Z
