"""lorenz: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type, m68k, write_audio_x_routine

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lorenz.asm")

# Rate: D = 16 dt = 0.16 2^-(n / 8), n = 127 - the value; sent as m = 0.64 2^-((n & 7) / 8) and k = 2 + n / 8
MANTISSA = [round(0.64 * 2 ** (-r / 8) * 2 ** 23) for r in range(8)]


def rate_routine(b):
    """Rate's routine: m to X word 0 and k to X word 1, each through write_audio_x_routine."""
    table = b.put(b"".join(m.to_bytes(4, "big") for m in MANTISSA))
    m = b.put(write_audio_x_routine(0, "707f 9082 0280 0000 0007"     # moveq #127,d0 / sub.l d2,d0 / andi.l #7,d0
                                    f" 41f9 {table:08x} 2030 0400"))  # lea table,a0 / move.l (a0,d0.w*4),d0
    k = b.put(write_audio_x_routine(1, "707f 9082 e688 5480"))        # moveq #127,d0 / sub.l d2,d0 / lsr.l #3,d0 / addq.l #2,d0
    return b.put(m68k("2f2f 0008 2f2f 0008",     # move.l (8,sp),-(sp) twice: the value and the module again
                      f"4eb9 {m:08x}",           # jsr m
                      "508f",                    # addq.l #8,sp
                      f"4ef9 {k:08x}"))          # jmp k


def build(b, new_type):
    """Lorenz: the Lorenz attractor. In, Rst; X, Y, Z out; Rate, Rho, Sigma, Level. Rho is rho / 128 (a value
    of v gives rho = v / 2), Sigma sigma / 16 (sigma = v / 8), Level a fraction."""
    frac = "2002 7210 e3a0"       # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    half = "2002 720f e3a0"       # value << 15: rho / 128 for rho = value / 2
    rate, rho, sigma, level = 48, 56, 80, 100
    n = 127 - rate
    # lorenz.asm's X words: m, k, Rst's last value, x's start, y, x, sigma, 1/4, the constant, x low, rho, z,
    # 1/128, y low, beta, z low, Level, 1/128, Rho's knob (word 10 glides to it); x starts at 0.1 (12.8 of
    # Lorenz's), y and z at 0, and a rising edge at Rst puts them back there
    start = 0x0CCCCD
    x = (MANTISSA[n & 7], 2 + n // 8, 0, start, 0, start, sigma << 16, 1 << 21, 8, 0,
         rho << 15, 0, 1 << 16, 0, round(8 / 3 / 128 * 2 ** 23), 0, level << 16, 1 << 16, rho << 15)
    audio_type(b, new_type, ASM, x,
               [Param("Rate", 127, 0, routine=rate_routine), Param("Rho", 127, 18, half),
                Param("Sigma", 127, 6, frac), Param("Level", 127, 16, frac)],
               led=5)     # x, whose sign lights it
