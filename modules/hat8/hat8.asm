; Hat8 (G1-Mods, frame8's variant 26): a hi-hat after the TR-808's circuit, from Mutable
; Instruments' Plaits (hi_hat.h, Emilie Gillet, MIT): six square oscillators, a resonant
; band-pass, the "swing" VCA and a high-pass, written again here in 24-bit fixed point. Not its
; sustain mode; its clocked noise is plain noise here, and a plain strike is 0.6 of a full one
; (Plaits': 0.3).
;   inputs 0 Trig, 1 Accent, 2 Open        output 0 Out
;   parameters 0 Tune, 1 Decay, 2 Tone, 3 Noise, 4 Accent, 5 Level
; As Kick8, the model runs at 24 kHz, a quarter of the G1's rate, a quarter of it each
; sample; unlike it the output holds each value for its four samples, which leaves what the
; rate folds over above 12 kHz in the sound: a hat's top. The turns, in order:
;   A  the VCA: 4 times what is over 0 and a tenth of what is under, then x / (1 + |x|), a
;      division of 14 steps, plus 0.1, by the envelope; and three of the oscillators
;   C  the high-pass (a state variable filter at the band-pass's frequency, q 0.5), the other
;      three oscillators, the noise's generator
;   B  the band-pass over the six squares' sum (Tone: 150 Hz to 9.6 kHz, q 3 to 6), Noise's
;      share of noise in its place, what the VCA's division needs, the output's value
;   D  Trig (looked at here: a trigger must last four samples): a strike sets the envelope,
;      higher with the Accent input by the Accent knob's share and for a short Decay; else the
;      Open input moves the envelope's decay from Decay's to the longest (a gate there is an
;      open hat, and its end chokes it), and the envelope takes its step.
; An oscillator is a phase that wraps; its square is high while the sum of phase and step is
; under 0, which is a sample late where the phase wraps. The band-pass runs at 1/16 of the
; model's levels, the high-pass at 1/8. The filters' coefficients are the 68k's, from Tone.
; A turn reads its words through r2, in the order they lie in; a word of another turn is read
; by its displacement.
; X data (45 words):
; [0] whose turn it was, [1] 1/40, [2] 1, [3] 0.4 of the Accent knob, [4] 0.6: a plain strike,
; [5] Decay, the knob, [6] the high-pass's states:, [7] its (2 + g) / 8 (Tone),
; [8] the other state, [9] its h (Tone), [10] g / 4, both filters' (Tone),
; [11] the high-pass's output / 8, [12] 0.33 / 16 again, [13] oscillator 4's step (Tune),
; [14] its phase, [15] oscillator 5's step (Tune), [16] its phase,
; [17] oscillator 6's step (Tune), [18] its phase, [19] $0343fd: the noise's multiplier,
; [20] the noise's state, [21] the band-pass's states:, [22] its (r + g) / 4 (Tone),
; [23] the other state, [24] its h (Tone), [25] Noise, [26] Level, [27] the output,
; [28] Trig's last value, [29] the envelope's decay a step (Decay), [30] the longest decay's,
; [31] the decay in use, [32] the envelope / 2, [33] the VCA's x / 64,
; [34] the band-pass's output and the noise, / 16, [35] 0.1, [36] the VCA's output / 8,
; [37] 0.33 / 16, [38] oscillator 1's step (Tune), [39] its phase,
; [40] oscillator 2's step (Tune), [41] its phase, [42] oscillator 3's step (Tune),
; [43] its phase, [44] the six squares' sum / 16.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 98 -> 91 cycles on the chip's dearest way (87 -> 84
; as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:(r3),x0            ;       whose turn it was
    tfr x0,a
    add #<$1,a
    and #<$3,a
    cmp #<$1,a
    move a1,x:(r3)
    blt phb
    beq phd
    cmp #<$2,a
    beq pha
; === C: the high-pass, three oscillators, the noise's generator
; --- hp = (in - (2 + g) s1 - s2) h
    lua (r3+$6),r2
    move x:(r3+$24),a
    move x:(r2)+,x0
    move x:(r2)+,y0
    mpy -y0,x0,b
    asl #$3,b,b
    add b,a x:(r2)+,b
    sub b,a x:(r2)+,y1
    move x0,y0              ;       y0 = s1
    move a,x0
    mpy x0,y1,a x:(r2)+,y1    ;       hp; y1 = g / 4
    move a,x0
    mpy x0,y1,a a,x:(r2)+
    asl #$2,a,a             ;       g hp
    tfr y0,b b,x0           ;       x0 = s2
    add a,b                 ;       b = bp
    add b,a
    move b,y0               ;       y0 = bp
    move a,x:(r3+$6)
    mpy y1,y0,a
    asl #$3,a,a             ;       2 g bp
    tfr x0,b
    add a,b
    move x:(r2)+,y1
    move b,x:(r3+$8)
    move x:(r3+$2c),b
    move x:(r2)+,x0
    move x:(r2),a
    add x0,a
    add y1,b ifmi           ;       a square: 0.33 more while the phase is under 0
    move a1,x:(r2)+
    move x:(r2)+,x0
    move x:(r2),a
    add x0,a
    add y1,b ifmi           ;       a square: 0.33 more while the phase is under 0
    move a1,x:(r2)+
    move x:(r2)+,x0
    move x:(r2),a
    add x0,a
    add y1,b ifmi           ;       a square: 0.33 more while the phase is under 0
    move a1,x:(r2)+
    move x:(r2)+,y0         ;       x = x * $0343fd
    move x:(r2),x0
    mpy y0,x0,a
    asr a
    move b,x:(r3+$2c)
    move a0,x:(r2)+
    bra join
; === B: the band-pass, the noise in its place, the VCA's x, the output
; --- hp = (in - (r + g) s1 - s2) h
phb:
    lua (r3+$15),r2
    move x:(r3+$2c),a
    move x:(r2)+,x0
    move x:(r2)+,y0
    mac -y0,x0,a
    mac -y0,x0,a
    mac -y0,x0,a
    mac -y0,x0,a x:(r2)+,b
    sub b,a x:(r2)+,y1
    move x0,y0              ;       y0 = s1
    move a,x0
    mpy x0,y1,a             ;       hp
    move x:(r3+$a),y1
    move a,x0
    mpy x0,y1,a
    asl #$2,a,a             ;       g hp
    tfr y0,b b,x0           ;       x0 = s2
    add a,b                 ;       b = bp
    add b,a
    move b,y0               ;       y0 = bp
    move a,x:(r3+$15)
    mpy y1,y0,a
    asl #$3,a,a             ;       2 g bp
    tfr x0,b
    add a,b
    move x:(r3+$14),a
; --- v = bp + Noise * (noise / 2 - bp)
    asr #$5,a,a
    sub y0,a x:(r2)+,y1
    move b,x:(r3+$17)
    tfr y0,a a,x0
    mac x0,y1,a
    abs a a,y1
    move y1,x:(r3+$22)
; --- the VCA's x / 64: v over 0, |v| / 40 under
    tfr y1,b a,x0
    tst b
    bgt vpos
    move x:(r3+$1),y0
    mpy y0,x0,a
    move a,x0
vpos:
    move x0,x:(r3+$21)
; --- the output: the high-pass's, by Level, held for the model's step
    move x:(r3+$b),x0
    move x:(r2)+,y1
    mpy x0,y1,a
    asl a
    move a,x:(r2)+
    bra join
; === D: a strike, or the Open input and the envelope's step
phd:
    lua (r3+$1c),r2
    move x:$0,y1            ; @in0  y1 = Trig
    move x:(r2),a          ;       a = its last value
    tst a y1,x:(r2)+
    bgt nohit               ;       Trig was high already
    tfr y1,a
    tst a
    ble nohit               ;       Trig is low
; --- the strike: the envelope / 2 = (0.6 + 0.4 accent) (1 - decay / 4)
    move x:$0,x0            ; @in1  Accent, as it is now
    tfr x0,b
    tst b
    clr b iflt
    asl #$2,b,b             ;       a full control level (1/4) is 1
    move x:(r3+$2),x0
    cmp x0,b
    tgt x0,b                ;       at most 1
    move x:(r3+$3),y0             ;       the knob: what an accented strike adds
    move b,x0
    mpy y0,x0,b
    move x:(r3+$4),y0           ;       the plain strike
    add y0,b
    move x:(r3+$2),a
    move b,x0
    move x:(r3+$5),b
    asr #$2,b,b
    sub b,a
    move a,y0
    mpy y0,x0,a
    move a,x:(r3+$20)
    bra join
; --- the decay in use: Decay's, moved to the longest by the Open input
nohit:
    move x:$0,x0            ; @in2  Open
    tfr x0,b
    tst b
    clr b iflt
    asl #$2,b,b             ;       a full control level (1/4) is 1
    move x:(r3+$2),x0
    cmp x0,b x:(r2)+,y0
    tgt x0,b                ;       at most 1
    move x:(r2)+,a
    sub y0,a b,x0
    tfr y0,a a,y1
    mac x0,y1,a
    move a,x:(r2)+ a,y0
    move x:(r2),y1
    tfr y1,b
    mac -y1,y0,b
    move b,x:(r2)+
    bra join
; === A: the swing VCA and three oscillators
pha:
    lua (r3+$21),r2
    move x:(r2)+,x0           ;       x / 64 (x = 4 v over 0, v / 10 under), from turn B
    tfr x0,a #$2,y0         ;       1/64
    tfr x0,b
    add y0,b                ;       (1 + x) / 64 (and the carry is clear for the division)
    move b,y0
    rep #<$e
    div y0,a
    move x:(r2)+,b
    move a0,x0
    tfr x0,a
    asl #$a,a,a             ;       x / (1 + x)
    tst b x:(r2)+,x0
    neg a ifle              ;       with v's sign
    add x0,a
    move x:(r3+$20),y1
    move a,x0
    mpy x0,y1,a             ;       by the envelope
    asr #$2,a,a
    move #$f8,b             ;       -1/16: no square high
    move a,x:(r2)+
    move x:(r2)+,y1
    move x:(r2)+,x0
    move x:(r2),a
    add x0,a
    add y1,b ifmi           ;       a square: 0.33 more while the phase is under 0
    move a1,x:(r2)+
    move x:(r2)+,x0
    move x:(r2),a
    add x0,a
    add y1,b ifmi           ;       a square: 0.33 more while the phase is under 0
    move a1,x:(r2)+
    move x:(r2)+,x0
    move x:(r2),a
    add x0,a
    add y1,b ifmi           ;       a square: 0.33 more while the phase is under 0
    move a1,x:(r2)+
    move b,x:(r2)+
join:
; --- every sample: the output as the model left it
    move x:(r3+$1b),b
    lua (r3+$2d),r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
