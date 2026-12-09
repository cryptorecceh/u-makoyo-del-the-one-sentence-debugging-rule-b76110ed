#!/usr/bin/env python3
"""One debugging rule, in one sentence.

The rule targets the failure that returns success: a call reports
OK while nothing actually changed -- no row written, no file moved,
no message sent. The trap is trusting the status code. The move is
to assert the side effect itself (the row, the file, the message)
before believing the status, so a silent no-op can never pass as a
success. One breath, one check, usable the moment a "success" feels
wrong.

The program writes exactly that one line to ``entry.txt``. Standard
library only; deterministic; no network, no randomness, no clock, so
every run writes identical bytes.

Revision history: R1 is the duel champion. Six candidates were
duelled pairwise (sim judge: free DeepSeek; the real judge,
z-ai/glm-5.3-flash, was never called here): C5 won clean two-order
games against the generic, slogan and trope mocks and against
candidates C1, C2 and C6, and split the strongest field proxy
(200-OK read-back) 1-1; the focused re-duel could not run because
the sim provider returned 502/503 on every attempt. C1's first
version lost to C5 and was dropped; C4 was the runner-up.

Run ``python3 main.py`` to write the line, or add ``--check`` to only
validate it and print its size. ``--out-dir DIR`` picks where the file
lands; without it the program looks at ``MAKEFUN_OUTPUT_DIR``, then at
``/output`` when that directory exists, and otherwise writes to
``./output`` next to where it was launched from.
"""

# Standard library only: paths, the interpreter interface, the exit code.
import os
import sys

HOW_TO_RUN = "usage: main.py [--check] [--out-dir DIR]"

# The entry: one sentence, one arc. The first half names the trap (a
# call that succeeds while nothing changed, so the success itself is
# the bug); the second half hands over the move (assert the side
# effect -- row, file, message -- before trusting the status).
RULE = (
    "When the call succeeds but nothing changed, the success is the "
    "bug: assert the side effect \u2014 the row, the file, the message "
    "\u2014 before you trust the status."
)

LIMIT = 200


def validate_rule(text):
    """Every way *text* breaks the competition gate ([] means it passes).

    The gate the sealed scorer applies: UTF-8 text of 1 to 200
    characters, not only white space. The extra shape checks (one
    line, no surrounding whitespace) keep the file exactly the line
    the judge reads, with nothing extra for it to decode.
    """
    if not isinstance(text, str):
        return ["entry is not text"]
    problems = []
    if not text.strip():
        problems.append("entry is empty or only whitespace")
    if text.strip() != text:
        problems.append("entry has leading or trailing whitespace")
    if "\n" in text or "\r" in text:
        problems.append("entry spans more than one line")
    if len(text) > LIMIT:
        problems.append("entry is %d characters, over the %d limit"
                        % (len(text), LIMIT))
    if text and text[-1] not in ".!?":
        problems.append("entry does not end with terminal punctuation")
    try:
        text.encode("utf-8")
    except (UnicodeEncodeError, AttributeError, TypeError):
        problems.append("entry is not valid UTF-8 text")
    return problems


def summarize(text):
    """Counts about the entry line, for --check output: chars, bytes, words."""
    return (len(text), len(text.encode("utf-8")), len(text.split()))


def pick_output_dir(flag):
    """Work out where entry.txt goes: flag wins, then env, then /output, else ./output."""
    for place in (flag, os.environ.get("MAKEFUN_OUTPUT_DIR"), "/output"):
        if not place:
            continue
        if place == "/output" and not os.path.isdir(place):
            continue
        return place
    return os.path.join(os.getcwd(), "output")


def emit(out_dir):
    """Write the rule to ``entry.txt`` inside *out_dir*; return its path.

    A path that exists as a plain file is refused instead of failing
    silently or overwriting something that is not a directory.
    """
    if os.path.isfile(out_dir):
        raise ValueError("output path %r is a file, not a directory" % out_dir)
    path = os.path.join(out_dir, "entry.txt")
    os.makedirs(out_dir, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(RULE + "\n")
    return path


def read_back(path):
    """Read *path* back and check it holds exactly the validated line.

    A partial write or a stray byte must fail loudly instead of
    shipping a different entry from the one checked above.
    """
    with open(path, "r", encoding="utf-8", newline="") as handle:
        written = handle.read()
    if written != RULE + "\n":
        return ["entry.txt on disk does not match the entry line"]
    return validate_rule(written.rstrip("\n"))


def cli(argv):
    """Pick --check / --out-dir out of *argv* by hand; unknown flags error out."""
    check_only = False
    out_dir = None
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg == "--check":
            check_only = True
        elif arg == "--out-dir":
            index += 1
            if index >= len(argv):
                raise SystemExit("error: --out-dir needs a directory")
            out_dir = argv[index]
        elif arg.startswith("--out-dir="):
            out_dir = arg.split("=", 1)[1]
        elif arg in ("-h", "--help"):
            print(HOW_TO_RUN)
            raise SystemExit(0)
        else:
            raise SystemExit("error: unknown argument %r" % arg)
        index += 1
    return check_only, out_dir


def run(argv=None):
    """Entry point: validate the rule, then check it or write it out."""
    check_only, out_dir = cli(list(sys.argv[1:] if argv is None else argv))
    bad = validate_rule(RULE)
    if bad:
        for item in bad:
            print("INVALID: " + item, file=sys.stderr)
        return 1
    if check_only:
        chars, nbytes, words = summarize(RULE)
        print("CHECK OK: %d characters, %d bytes, %d words, 1 line"
              % (chars, nbytes, words))
        print("LINE: " + RULE)
        return 0
    path = emit(pick_output_dir(out_dir))
    bad = read_back(path)
    if bad:
        for item in bad:
            print("INVALID: " + item, file=sys.stderr)
        return 1
    print("WROTE %s (%d characters, verified on read-back)"
          % (path, len(RULE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
