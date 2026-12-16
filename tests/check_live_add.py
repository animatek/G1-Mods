#!/usr/bin/env python3
"""Every module of ours added to a running patch the way NME adds it, against the same patch uploaded whole.

    tests/check_live_add.py              the rack ROM, and the 3.03b (`os =`, skipped without Roms/clavia-original)
    G1_MICRO_IMAGE=os-micro.bin ...       and the Micro Modular's (its `all` image, built once; G1_EMU_BUILD with the Micro model)
    G1MODS_LIVE_ONLY=rack ...            only the targets whose name has that word
    G1MODS_LIVE_PATCHES=1,4 ...          only those patches (counted from 1)
    G1MODS_LIVE_JOBS=2                   bench processes at once

Found on 2026-12-15: a patch built one step at a time through NME's MCP bridge (create_patch, add_module
twelve times, connect_cable, set_parameter) played other values than the editor showed, and the same patch
uploaded whole played right. The words the 68k writes to the DSPs, compared, said where: NME queues a
NewModule until the synth ACKs the one before, and sent a parameter change at once, so the parameters
set right after the adds reached the synth before their modules (the recorded PC Port stream had eight
modules' parameters ahead of their NewModule); the OS drops a change for a module it does not have, and
the NewModule then made the module with its defaults. NME's fix (its branch live-add): an edit the synth
does not ACK waits behind the queued ones. The OS side was right: a variant's NewModule carries its
subtype, the module is made as the variant at once, and its parameters and cables are linked live.

What this checks is the OS side, for every module in modules/registry.json (frames' variants included,
the bare frames not), in patches packed by NME's load figures. Each patch is played three times:
  whole   uploaded as a patch, each parameter at a value of its own (its maximum, or 0 when that is
          its default; the parameters of the frame that are not the module's, at 0)
  live    the PC Port stream NME sends for it built live (G1_REPLAY, each packet after the ACK of the one
          before): an empty patch uploaded, a NewModule per module (its type, or its frame's with the
          subtype in custom value 0, its defaults, the parameters as wide as NME makes them), then a
          $40 for every parameter not at its default, after the module it is for
  early   the same with the changes before the modules, the order NME's queue gave them: it must
          differ from the whole patch, or the check could not see the fault it was written for
and compared by what the 68k gave the DSPs: every program word of the whole patch's chain (its last
upload of a chain on each DSP, G1_DUMP), and the last word the 68k wrote at every X and Y address from
the start of the slot's last compile on (G1_HPTRACE from boot: a patch of two packets is compiled twice,
and a live build once a module; an earlier compile's words where the last writes nothing are not the slot). A patch of Clavia's modules played both ways first gives the words
the two roads leave differently whatever the modules (two words on DSP 0, X:$06A and Y:$060); those are
left out. A patch that gets no voice (CSaw, Swarm, Byte, Acid, CZ and Triple get none together, at 21 % of the
cycles by NME's load figures: not looked into, the figures' other columns are placeholders for most of
ours) is split in two until each part plays, so every module is compared.

Not with the bench's --add-module-at: it builds NME's NewModule without the widths NME takes from the
data for a type of ours that is no frame's, so such a module's parameters are 7 bits wide in it and
the OS makes nothing of the packet (measured: FlipFlop, Mix1-1A, StepSeq5, TuringMachine, ScaleQuant
missing from the chain; 8Counter, with no parameter, there). An emulator matter, not this one.

No cables: they need the ACK of each (the bench's replay waits for a packet's only). The patch of the
report (patches/complex/dpo-v1b.pch, seventeen cables) was replayed as NME sent it, with the cables
paced by their ACKs, in the order the fix gives: the same words as NME's own upload of it whole
(NOTES.md, 'A patch built live').
Exit code 0 when all hold.
"""
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_morph import BIN, CLAVIA, RACK, ROOT, XML, all_modules, block, read_dump  # noqa: E402

LOAD = {"cycles": 90, "x-mem": 95, "y-mem": 95, "prog-mem": 95, "zero-page": 95, "dyn-mem": 95}
MAX_MODULES = 6
SECONDS = 0.5                            # played after the patch is in
REFERENCE = (68, 43, 24, 31, 4)           # ClkGen, Constant, LFOA, Noise, 2Output (none has custom values)


def packed(mods):
    patches, cur, load = [], [], dict.fromkeys(LOAD, 0.0)
    for m in mods:
        mload = m[6]
        fits = len(cur) < MAX_MODULES and all(load[k] + mload.get(k, 0) <= LOAD[k] for k in LOAD)
        if cur and not fits:
            patches.append(cur)
            cur, load = [], dict.fromkeys(LOAD, 0.0)
        cur.append(m)
        for k in LOAD:
            load[k] += mload.get(k, 0)
    if cur:
        patches.append(cur)
    return patches


def values_of(m):
    """Every parameter of the module in a patch (the frame's count): its own at a value that is not its
    default, the frame's others at 0."""
    _, _, _, _, count, params, _, _ = m
    values = [0] * count
    for idx, _, default, maximum in params:
        values[idx] = maximum if default != maximum else 0
    return values


def defaults_of(m):
    _, _, _, _, count, params, _, _ = m
    values = [0] * count
    for idx, _, default, _ in params:
        values[idx] = default
    return values


def clavia(t):
    """One of Clavia's modules as all_modules() gives ours, from NME's data."""
    import re
    text = open(XML).read()
    m = re.search(rf'<module component-id="m{t}" index="{t}" name="([^"]*)"[^>]*>(.*?)</module>', text, re.S)
    params = []
    for tag in re.findall(r"<parameter [^>]*>", m.group(2)):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        if a.get("class") == "parameter":
            params.append((int(a["index"]), a["name"], int(a.get("defaultValue", 0)), int(a.get("maxValue", 127))))
    return (m.group(1), "Clavia", t, None, len(params), sorted(params), {}, 3)


def patch_text(mods, live):
    """The whole patch, or (live) the empty one the modules are added to."""
    rows, y = [], 0
    for i, m in enumerate(mods, 1):
        rows.append((i, m, y))
        y += m[7] + 1
    if live:
        rows = []
    return ("[Header]\nVersion=Nord Modular patch 3.0\n0 127 0 127 2 0 0 1 4000 2 1 1 0 0 0 0 1 1 1 1 1 1 1 \n[/Header]\n"
            + block("ModuleDump", [f"{i} {m[2]} 0 {y} " for i, m, y in rows])
            + "[CurrentNoteDump]\n64 0 0 64 0 0 \n[/CurrentNoteDump]\n"
            + block("CableDump", [])
            + block("ParameterDump", [f"{i} {m[2]} {m[4]} " + " ".join(map(str, values_of(m))) + " " for i, m, _ in rows])
            + "[MorphMapDump]\n0 0 0 0 \n[/MorphMapDump]\n[KeyboardAssignment]\n0 0 0 0 \n[/KeyboardAssignment]\n"
            + "[KnobMapDump]\n[/KnobMapDump]\n[CtrlMapDump]\n[/CtrlMapDump]\n"
            + block("CustomDump", [f"{i} 1 {m[3]} " for i, m, _ in rows if m[3] is not None])
            + block("NameDump", [f"{i} {m[0][:16]}" for i, m, _ in rows]))


# ---- NME's messages, encoded as NME encodes them (its NewModuleMessage, ParameterChangeMessage; the
# bytes were checked against NME's reference OscA packet and against a session NME sent, byte for byte) ----

def nme_widths(t):
    """ParameterEncoder::getParameterBitWidths: Clavia's types from its table, ours from the data as NME
    sets them at startup (a variant's, and a frame's, 7 bits; another type's, as wide as its maximum)."""
    import re
    src = open(os.path.join(ROOT, "..", "Nomad2026", "source", "protocol", "ParameterEncoder.cpp")).read()
    body, table, pending = src[src.index("switch (moduleType)"):], {}, []
    for m in re.finditer(r"case\s+(\d+)\s*:|return\s*\{([^}]*)\}\s*;", body):
        if m.group(1):
            pending.append(int(m.group(1)))
        else:
            for c in pending:
                table[c] = [int(v) for v in m.group(2).split(",") if v.strip()]
            pending = []
    return table.get(t)


def bits_to_midi(bits):
    bits = bits + [0] * (-len(bits) % 8)
    out = []
    for i in range(0, len(bits), 7):
        chunk = bits[i:i + 7]
        v = 0
        for b in chunk:
            v = v << 1 | b
        out.append(v << (7 - len(chunk)))
    return out


def frame(cc, payload):
    msg = [0xF0, 0x33, (cc & 0x1F) << 2, 0x06] + payload
    return msg + [sum(msg) % 128, 0xF7]


def new_module(pid, wire, index, y, name, params, widths, customs):
    bits = []
    w = lambda v, n: bits.extend((v >> k) & 1 for k in range(n - 1, -1, -1))
    align = lambda: bits.extend([0] * (-len(bits) % 8))

    def s16(text):
        text = text.encode("latin-1")[:16]
        for ch in text:
            w(ch, 8)
        if len(text) < 16:
            w(0, 8)
    w(48, 8); w(wire, 8); w(1, 8); w(index, 8); w(0, 8); w(y, 8); s16(name); align()
    w(82, 8); w(1, 1); w(0, 15); align()
    w(77, 8); w(1, 1); w(1 if params else 0, 7)
    if params:
        w(index, 7); w(wire, 7)
        for k, v in enumerate(params):
            w(v, widths[k] if k < len(widths) else 7)
    align()
    w(91, 8); w(1, 1); w(1 if customs else 0, 7)
    if customs:
        w(index, 7); w(len(customs), 8)
        for v in customs:
            w(v, 8)
    align()
    w(90, 8); w(1, 1); w(1, 7); w(index, 8); s16(name); align()
    return frame(0x1F, [pid & 0x3F] + bits_to_midi(bits))


def parameter(pid, module, p, v):
    return frame(0x13, [pid & 0x7F, 0x40, 1, module & 0x7F, p & 0x7F, v & 0x7F])


def live_stream(mods, empty_packet, early=False, pid=1):
    """The live run's PC Port stream: the empty patch's upload, a NewModule per module (its defaults, a
    variant as its frame with the subtype in custom value 0), then the parameters that are not at their
    default, each after its module. early: the changes before the modules, as NME's queue sent them."""
    msgs, changes, y = [empty_packet], [], 0
    for i, m in enumerate(mods, 1):
        name, _, t, sub, count, params, _, height = m
        widths = nme_widths(t) or [7 if sub is not None else max(1, mx.bit_length()) for _, _, _, mx in sorted(params)]
        defaults = defaults_of(m)[:count if sub is not None else len(params)]
        msgs.append(new_module(pid, t, i, y, name[:16], defaults, widths, [sub] if sub is not None else []))
        y += height + 1
        for p, (v, d) in enumerate(zip(values_of(m), defaults_of(m))):
            if v != d:
                changes.append(parameter(pid, i, p, v))
    if early:
        return msgs[:1] + changes + msgs[1:]
    return msgs + changes


def run(tmp, tag, image, env, text, stream=None):
    """A bench run: the patch uploaded whole, or (stream) the messages replayed instead, each packet after
    the ACK of the one before (G1_REPLAY, G1_REPLAY_ONLY)."""
    d = os.path.join(tmp, tag)
    os.makedirs(d)
    pch = os.path.join(d, "m.pch")
    open(pch, "w").write(text)
    hp = os.path.join(d, "hp.txt")
    e = dict(os.environ, G1_MODULES_XML=XML, G1_DUMP=d, G1_HPTRACE=hp, G1_HPTRACE_BOOT="1", **env)
    e.setdefault("G1_BOOTMS", "4000")
    if stream is not None:
        syx = os.path.join(d, "live.syx")
        open(syx, "wb").write(bytes(b for m in stream for b in m))
        e.update(G1_REPLAY=syx, G1_REPLAY_ONLY="1", G1_REPLAY_MS="20")
    r = subprocess.run(["nice", "-n", "19", BIN, image, pch, "--note", "60", "--seconds", str(SECONDS)],
                       env=e, capture_output=True, text=True, errors="replace", timeout=900)
    out = r.stdout + r.stderr
    words = read_dump(d)
    writes, last_compile = (last_compile_writes(hp), last_chain(hp)) if os.path.exists(hp) else ({}, {})
    shutil.rmtree(d)
    hang = next((ln for ln in out.splitlines() if ln.startswith("HANG")), None)
    unconfirmed = "has not confirmed" in out or (stream is not None and "without an ACK); pid=1" not in out)
    bad = hang or ("the OS did not confirm the patch or a packet" if unconfirmed else None) or (None if words else f"no DSP dump (exit {r.returncode})")
    return words, writes, last_compile, bad


def last_compile_writes(f):
    """{(area, DSP k * 4096 + address): the last word the 68k wrote there} for X and Y, from the start of the
    slot's last compile on (its first word: P:$174 of DSP 0, where every compile starts the chain). A patch
    in two packets is compiled twice, and a live build once a module: what an earlier compile wrote where
    the last one writes nothing is no part of the slot as it plays. The kernel's commands as
    check_morph.read_writes reads them."""
    tx, addr, events, start = {}, {}, [], 0
    area = {0xB2: ("x", 1), 0xB3: ("y", 1), 0xB4: ("p", 1), 0xB5: ("x", 0), 0xB6: ("y", 0), 0xB7: ("p", 0)}
    for ln in open(f):
        rw, d, reg, v = ln.split()[:4]
        if rw != "w":
            continue
        d, reg, v = int(d), int(reg), int(v, 16)
        hi, lo = tx.get(d, (0, 0))
        if reg == 4:
            tx[d] = (v & 0xFF, lo)
        elif reg == 6:
            tx[d] = (hi, v & 0xFFFF)
        elif reg == 1:
            if v == 0xBF:
                addr[d] = (hi << 16 | lo) & 0xFFF
            elif v in area:
                a, step = area[v]
                if a == "p" and d == 0 and addr[d] == 0x174:
                    start = len(events)
                events.append((a, d * 4096 + addr[d], hi << 16 | lo))
                addr[d] = (addr[d] + step) & 0xFFF
    return {(a, k): w for a, k, w in events[start:] if a != "p"}


def last_chain(f):
    """{DSP: the P addresses written by its last upload of a chain}: an upload writes P words in one run
    from the chain's start; a later shorter chain leaves the end of an earlier one behind."""
    tx, addr, runs, cur = {}, {}, {}, {}
    for ln in open(f):
        rw, d, reg, v = ln.split()[:4]
        if rw != "w":
            continue
        d, reg, v = int(d), int(reg), int(v, 16)
        hi, lo = tx.get(d, (0, 0))
        if reg == 4:
            tx[d] = (v & 0xFF, lo)
        elif reg == 6:
            tx[d] = (hi, v & 0xFFFF)
        elif reg == 1:
            if v == 0xBF:
                addr[d] = (hi << 16 | lo) & 0xFFF
            elif v == 0xB4:
                a = addr[d]
                if d not in cur or a != cur[d][-1] + 1:
                    if d in cur and len(cur[d]) > 32:
                        runs[d] = cur[d]           # the last long run of P words: a chain
                    cur[d] = []
                cur[d].append(a)
                addr[d] = (a + 1) & 0xFFF
            elif v in (0xB2, 0xB3, 0xB5, 0xB6, 0xB7):
                addr[d] = (addr[d] + (1 if v in (0xB2, 0xB3) else 0)) & 0xFFF
    for d, c in cur.items():
        if len(c) > 32:
            runs[d] = c
    return {d: (min(c), max(c)) for d, c in runs.items()}


def compare(whole, live):
    """[(area, DSP, address, whole's word, live's word)] that differ."""
    w_words, w_writes, w_chain, _ = whole
    l_words, l_writes, l_chain, _ = live
    out = []
    for d, (lo, hi) in w_chain.items():
        for a in range(lo, hi + 1):
            k = ("p", d * 4096 + a)
            if w_words.get(k) != l_words.get(k):
                out.append(("p", d, a, w_words.get(k), l_words.get(k)))
    for k in sorted(set(w_writes) | set(l_writes)):
        if w_writes.get(k) != l_writes.get(k):
            out.append((k[0], k[1] // 4096, k[1] % 4096, w_writes.get(k), l_writes.get(k)))
    return out


def main():
    only = os.environ.get("G1MODS_LIVE_ONLY")
    wanted = lambda name: not only or only in name
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(XML)], check=True, capture_output=True)
        targets = []
        if wanted("rack 3.03"):
            rom = os.path.join(tmp, "rom.bin")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all", RACK, rom],
                           check=True, capture_output=True)
            targets.append(("rack 3.03", rom, {}))
        if wanted("3.03b (os =)") and os.path.exists(CLAVIA):
            ours = os.path.join(tmp, "os.bin")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all+panel", CLAVIA, ours],
                           check=True, capture_output=True)
            targets.append(("3.03b (os =)", RACK, {"G1_OS": ours}))
        elif wanted("3.03b (os =)"):
            print("3.03b: skipped, no Clavia 3.03b image in Roms/clavia-original")
        # G1_MICRO_IMAGE=<the Micro's `all` image, built once>: the Micro Modular too, in G1-Emu's Micro model (the bench
        # from G1_EMU_BUILD must have it), its note through the MIDI port (G1_MIDINOTE: its OS ignores the PC Port's)
        if os.environ.get("G1_MICRO_IMAGE") and wanted("micro"):
            targets.append(("micro", RACK, {"G1_MODEL": "micro", "G1_OS": os.environ["G1_MICRO_IMAGE"], "G1_MIDINOTE": "1",
                                            "G1_BOOTMS": os.environ.get("G1_BOOTMS", "8000")}))
        patches = packed(all_modules())
        if os.environ.get("G1MODS_LIVE_PATCHES"):
            keep = {int(v) for v in os.environ["G1MODS_LIVE_PATCHES"].split(",")}
            patches = [(k, p) for k, p in enumerate(patches, 1) if k in keep]
        else:
            patches = list(enumerate(patches, 1))
        print(f"{sum(len(p) for _, p in patches)} modules in {len(patches)} patches")
        for target, image, env in targets:
            # NME's upload of an empty patch (create_patch), as the bench's serialiser cuts it
            dump = os.path.join(tmp, "empty-packets")
            os.makedirs(dump, exist_ok=True)
            empty = os.path.join(tmp, "empty.pch")
            open(empty, "w").write(patch_text([], True))
            e = dict(os.environ, G1_MODULES_XML=XML, **env)
            e.setdefault("G1_BOOTMS", "4000")
            subprocess.run(["nice", "-n", "19", BIN, image, empty, "--seconds", "0.05", "--dump-packets", dump], env=e,
                           capture_output=True, timeout=900)
            empty_packet = list(open(os.path.join(dump, "packet-00.syx"), "rb").read())
            shutil.rmtree(dump)
            # Clavia's modules, both ways: a word that differs there too is the OS's own (the live road
            # and the patch road leave some word of their own), not a module's
            reference = [clavia(t) for t in REFERENCE]
            fmt = lambda v: "-" if v is None else f"{v:06x}"

            def three(pool, k, mods):
                return (k, mods,
                        pool.submit(run, tmp, f"{k}w", image, env, patch_text(mods, False)),
                        pool.submit(run, tmp, f"{k}l", image, env, patch_text(mods, True), live_stream(mods, empty_packet)),
                        pool.submit(run, tmp, f"{k}e", image, env, patch_text(mods, True),
                                    live_stream(mods, empty_packet, early=True)))
            with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("G1MODS_LIVE_JOBS", "2"))) as pool:
                empty_run = pool.submit(run, tmp, "empty", image, env, patch_text([], True))
                k, mods, fw, fl, fe = three(pool, "0", reference)
                whole, live = fw.result(), fl.result()
                bad = whole[3] or live[3] or empty_run.result()[3]
                noise = {x[:3] for x in compare(whole, live)}
                good = not bad and len(noise) <= 4
                ok &= good
                print(f"{target}, Clavia's ({', '.join(m[0] for m in mods)}): {bad or (len(noise) or 'no')} words "
                      f"differ, left out of the comparisons: {', '.join(f'{a} DSP{d} ${x:03x}' for a, d, x in sorted(noise)) or '-'}"
                      f" -> {'ok' if good else 'WRONG'}")
                empty_chain = empty_run.result()[2]
                todo = [three(pool, str(k), mods) for k, mods in patches]
                while todo:
                    k, mods, fw, fl, fe = todo.pop(0)
                    whole, live, early = fw.result(), fl.result(), fe.result()
                    names = ", ".join(m[0] for m in mods)
                    bad = whole[3] or live[3] or early[3]
                    if not bad and whole[2] == empty_chain:
                        # NME's load figures let a patch through that gets no voice: nothing was compared
                        if len(mods) == 1:
                            bad = "no voice for it alone"
                        else:
                            half = len(mods) // 2
                            print(f"{target}, patch {k} ({names}): no voice, split in two")
                            todo += [three(pool, k + "a", mods[:half]), three(pool, k + "b", mods[half:])]
                            continue
                    if bad:
                        print(f"{target}, patch {k} ({names}): {bad} -> WRONG")
                        ok = False
                        continue
                    diff = [x for x in compare(whole, live) if x[:3] not in noise]
                    seen = [x for x in compare(whole, early) if x[:3] not in noise]
                    good = not diff and bool(seen)
                    ok &= good
                    print(f"{target}, patch {k} ({names}): live as whole: {len(diff)} words differ; "
                          f"the parameters before their modules: {len(seen)} differ -> {'ok' if good else 'WRONG'}")
                    for area, d, a, w, l in diff[:6]:
                        print(f"    {area} DSP{d} ${a:03x}: whole {fmt(w)} live {fmt(l)}")
    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
