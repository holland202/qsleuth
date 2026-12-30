"""Runs a test with a planted fault and says whether the test noticed. python sabotage_gate.py [test.py ...]    (none: all of them)

The workflow used `! python test.py --sabotage`. That is satisfied by ANY failure, a crash or a missing file included, so a broken test looked
like a working control. This asks for more: exit code 1, no traceback, every known prediction with exactly one verdict, and exactly
the recorded ones still held. `python sabotage_gate.py --faults` plants faults in the gate itself."""
import os
import re
import subprocess
import sys
import tempfile

# test -> (the names of its predictions, those that still hold with the fault planted, and why that is right)
KNOWN = {
    'test_noisy.py': ('N1 N2 N3 N4 N5 N6 N7', ''),
    'test_shift.py': ('S1 S2 S3 S4 S5 S6 S7 S8', ''),
    'test_switch.py': ('W1 W2 W3 W4 W5 W6 W7', 'W2 W5'),   # W2 is about the old search; W5: see SWITCH-001.md
    'real_ions.py': ('E1 E2 E3', ''),
    'real_transmon.py': ('V1 V2 V3 V4 V5', ''),
    'test_input.py': (' '.join(f'I{i}' for i in range(1, 14)), 'I6 I13'),   # I6: a second check covers it; I13: good data
}


def gate(path, names, may_hold, limit=1500):
    """'' if the test noticed its planted fault, else what is wrong."""
    try: p = subprocess.run([sys.executable, path, '--sabotage'], capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired: return f'no answer within {limit} s'
    found = re.findall(r'^([A-Z]\d+):? (HELD|FAILED|HOLDS|BROKEN)\b', p.stdout, re.M); verdict = dict(found)
    twice = sorted(k for k in verdict if sum(name == k for name, _ in found) > 1)
    held = {k for k, v in verdict.items() if v in ('HELD', 'HOLDS')}
    if 'Traceback (most recent call last)' in p.stderr + p.stdout: return 'it crashed: ' + (p.stderr.strip().splitlines() or ['?'])[-1][:150]
    if p.returncode != 1: return f'exit code {p.returncode}, expected 1'
    if twice: return f'more than one verdict for {twice}'            # a later line must not overwrite an earlier one
    if set(verdict) != set(names.split()): return f'verdicts for {sorted(verdict)}, expected {names}'
    if held != set(may_hold.split()): return f'still held: {sorted(held)}, expected {may_hold.split()}'
    return ''


def faults():
    """The gate has to refuse each of these stand-ins and accept the last."""
    ok = "import sys\nprint('A1: FAILED'); print('A2 HELD')\nsys.exit(1)"
    cases = [('a crash', 'raise RuntimeError("broken")', False), ('a missing module', 'import no_such_module', False), ('a syntax error', 'print(', False), ('a missing file', None, False),
             ('exit 1 and no word', 'import sys; sys.exit(1)', False), ('exit 0', ok.replace('exit(1)', 'exit(0)'), False), ('exit 2', ok.replace('exit(1)', 'exit(2)'), False),
             ('one verdict missing', ok.replace("print('A1: FAILED'); ", ''), False), ('one verdict too many', ok.replace('import sys', "import sys; print('A3: FAILED')"), False),
             ('the fault not noticed', ok.replace('A1: FAILED', 'A1: HELD'), False), ('one that should still hold fails', ok.replace('A2 HELD', 'A2 FAILED'), False),
             ('two verdicts that contradict each other', ok.replace("print('A1: FAILED')", "print('A1: HELD'); print('A1: FAILED')"), False),
             ('the same two the other way round', ok.replace("print('A2 HELD')", "print('A2 FAILED'); print('A2 HELD')"), False),
             ('the same verdict twice', ok.replace("print('A1: FAILED')", "print('A1: FAILED'); print('A1: FAILED')"), False),
             ('verdicts, then a crash', ok.replace('sys.exit(1)', 'raise ValueError("late")'), False), ('no end', 'while True: pass', False), ('a proper control', ok, True)]
    good = True
    with tempfile.TemporaryDirectory() as d:
        for i, (name, code, want) in enumerate(cases):
            f = os.path.join(d, f't{i}.py')
            if code is not None: open(f, 'w').write(code)
            said = gate(f, 'A1 A2', 'A2', limit=3); right = (said == '') == want; good &= right
            print(f"{'ok   ' if right else 'WRONG'} {name}: {said or 'accepted'}")
    return 0 if good else 1


def main():
    if '--faults' in sys.argv: return faults()
    bad = 0
    for t in sys.argv[1:] or list(KNOWN):
        said = gate(t, *KNOWN[os.path.basename(t)]); bad += bool(said)
        print(f"{t}: {said or 'noticed its planted fault'}", flush=True)
    return 1 if bad else 0


if __name__ == '__main__': sys.exit(main())
