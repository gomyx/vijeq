"""vijeq: rgb clamp.

Reads CSS colors, one per line (lines starting with ``# `` are comments), and checks that rgb()/rgba() channels are in
range (0-255 or 0%-100%, alpha 0-1 or 0%-100%) and that hex colors have 3, 4,
6 or 8 digits. ``pass``: in range. ``repair``: out of range channels, which
--write clamps. ``note``: not a color vijeq understands.

>>> clamp("rgb(300, -5, 12)")
'rgb(255, 0, 12)'
>>> clamp("rgba(10 20 30 / 1.5)")
'rgba(10 20 30 / 1)'
>>> clamp("rgb(120%, 50%, 0%)")
'rgb(100%, 50%, 0%)'
>>> check("rgb(1, 2, 3)")
('pass', 'rgb(1, 2, 3)')
>>> check("rgb(256, 2, 3)")
('repair', 'rgb(255, 2, 3)')
>>> check("#fff")[0], check("#ffffffaa")[0], check("#ffff0")[0]
('pass', 'pass', 'note')
>>> check("#ggg")[0]
'note'
>>> check("blue")[0]
'note'
>>> import tempfile, os
>>> p = os.path.join(tempfile.mkdtemp(), "c.txt")
>>> _ = open(p, "w").write("# palette\\n#336699\\nrgb(0, 300, 20)\\n#12345\\n")
>>> run([p])
vijeq [pass] color #1: #336699
vijeq [repair] color #2: rgb(0, 300, 20)
vijeq [note] color #3: #12345
1
>>> run(["--format", "ndjson", p])
{"color": 1, "status": "pass", "text": "#336699"}
{"color": 2, "status": "repair", "text": "rgb(0, 300, 20)", "fixed": "rgb(0, 255, 20)"}
{"color": 3, "status": "note", "text": "#12345"}
1
>>> run(["--write", "--silent", p])
1
>>> open(p + ".fixed").read().splitlines()
['#336699', 'rgb(0, 255, 20)', '#12345']
>>> run([])
2
"""
import json
import re
import sys

VERSION = "0.3.6"
USAGE = "usage: vijeq [--silent] [--write] [--format ndjson] FILE|-"
FUNC = re.compile(r"^(rgba?)\(\s*([^)]*)\)$", re.I)
NUM = re.compile(r"(-?\d*\.?\d+)(%?)")
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")


def clamp(color):
    """Clamp rgb()/rgba() channel values into range, keeping the original layout."""
    m = FUNC.match(color.strip())
    if not m:
        return color
    idx = [0]

    def fix(n):
        i, v, pct = idx[0], float(n.group(1)), n.group(2)
        idx[0] += 1
        top = 100 if pct else (1 if i == 3 else 255)
        v = min(max(v, 0), top)
        text = ("%g" % v)
        return text + pct

    body = NUM.sub(fix, m.group(2))
    return color.strip()[: m.start(2)] + body + ")"


def check(color):
    """Return (status, clamped_or_original)."""
    c = color.strip()
    if HEX.match(c):
        return "pass", c
    m = FUNC.match(c)
    if not m or len(NUM.findall(m.group(2))) not in (3, 4):
        return "note", c
    if re.sub(r"[\s,/]|" + NUM.pattern, "", m.group(2)):
        return "note", c
    new = clamp(c)
    return ("pass" if new == c else "repair"), new


def run(argv):
    """Check the inputs named in argv and return an exit code."""
    silent = write = use_stdin = as_json = False
    paths = []
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--silent":
            silent = True
        elif a == "--write":
            write = True
        elif a == "-":
            use_stdin = True
        elif a == "--format":
            if not args or args.pop(0) != "ndjson":
                print("vijeq: --format only supports ndjson", file=sys.stderr)
                return 2
            as_json = True
        elif a.startswith("--"):
            print("vijeq: unknown flag " + a, file=sys.stderr)
            return 2
        else:
            paths.append(a)
    if not use_stdin and len(paths) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if use_stdin else open(paths[0], encoding="utf-8").read()
    except (OSError, UnicodeDecodeError) as exc:
        print("vijeq: cannot read input: %s" % exc, file=sys.stderr)
        return 2
    lines = [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("# ")]
    out, findings = [], 0
    for n, line in enumerate(lines, 1):
        status, new = check(line)
        out.append(new)
        findings += status != "pass"
        if silent:
            continue
        if as_json:
            extra = {"fixed": new} if status == "repair" else {}
            print(json.dumps({"color": n, "status": status, "text": line[:70], **extra}))
        else:
            print("vijeq [%s] color #%d: %s" % (status, n, line[:70]))
    if write and not use_stdin:
        with open(paths[0] + ".fixed", "w", encoding="utf-8") as fh:
            fh.write("".join(c + "\n" for c in out))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
