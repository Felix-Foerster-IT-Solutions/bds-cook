"""Simple PowerShell structure check for machines without PowerShell (claude.ai, Linux).

It is not a parser. It finds the mistakes that break a whole script and that a language model makes
most often: brackets that do not match, strings, here-strings and block comments that never end,
text after the start of a here-string, and a here-string end that is not at the start of its line.
Python standard library only. Used by bds_tool.py when neither pwsh nor powershell is installed.
"""

OPEN = {"(": ")", "{": "}", "[": "]"}
CLOSE = {v: k for k, v in OPEN.items()}
# characters after which '#' starts a comment (otherwise it is part of a word, e.g. a#b)
COMMENT_BEFORE = set(" \t\r\n;(){}[]|&,=")


def lint(script):
    """Returns a list of (line, message). Empty list = nothing found."""
    s = script.replace("\r\n", "\n").replace("\r", "\n")
    n = len(s)
    found = []
    stack = []  # (char, line) of open brackets; "$(" inside a double-quoted string counts as "("
    i, line = 0, 1
    mode = [("code", 0)]  # stack of modes: code, dq (double-quoted string), with start line

    def at_line_start(pos):
        return pos == 0 or s[pos - 1] == "\n"

    while i < n:
        c = s[i]
        m, mline = mode[-1]
        if c == "\n":
            line += 1
            i += 1
            continue
        if m == "dq":
            if c == "`":
                if i + 1 < n and s[i + 1] == "\n":
                    line += 1
                i += 2
                continue
            if c == '"':
                if i + 1 < n and s[i + 1] == '"':  # "" inside "..." is one quote
                    i += 2
                    continue
                mode.pop()
                i += 1
                continue
            if c == "$" and i + 1 < n and s[i + 1] == "(":
                stack.append(("(", line, "sub"))
                mode.append(("code", line))
                i += 2
                continue
            i += 1
            continue
        if m == "dqhere" or m == "sqhere":
            # ends only with "@ / '@ at the very start of a line
            end = '"@' if m == "dqhere" else "'@"
            if at_line_start(i) and s.startswith(end, i):
                mode.pop()
                i += 2
                continue
            if at_line_start(i):
                stripped = s[i:s.find("\n", i) if "\n" in s[i:] else n]
                if stripped.strip().startswith(end) and stripped[0] in " \t":
                    found.append((line, f"here-string end {end} must stand at the very start of the line (no spaces before it)"))
            if m == "dqhere" and c == "$" and i + 1 < n and s[i + 1] == "(":
                stack.append(("(", line, "sub"))
                mode.append(("code", line))
                i += 2
                continue
            if m == "dqhere" and c == "`":
                i += 2
                continue
            i += 1
            continue
        # code
        if c == "`":  # escape / line continuation
            if i + 1 < n and s[i + 1] == "\n":
                line += 1
            i += 2
            continue
        if c == "<" and s.startswith("<#", i):
            j = s.find("#>", i + 2)
            if j < 0:
                found.append((line, "block comment <# is never closed with #>"))
                return found
            line += s.count("\n", i, j)
            i = j + 2
            continue
        if c == "#" and (i == 0 or s[i - 1] in COMMENT_BEFORE):
            j = s.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "@" and i + 1 < n and s[i + 1] in "'\"":
            q = s[i + 1]
            j = s.find("\n", i)
            rest = s[i + 2:j if j >= 0 else n]
            if rest.strip(" \t") != "":
                found.append((line, f"here-string @{q} must end its line (found text after it: {rest.strip()[:30]!r})"))
                return found
            else:
                mode.append(("dqhere" if q == '"' else "sqhere", line))
                i = j if j >= 0 else n
                continue
            i += 2
            continue
        if c == "'":
            j = i + 1
            while True:
                k = s.find("'", j)
                if k < 0:
                    found.append((line, "string with ' is never closed"))
                    return found
                if k + 1 < n and s[k + 1] == "'":  # '' inside '...' is one quote
                    j = k + 2
                    continue
                break
            line += s.count("\n", i, k)
            i = k + 1
            continue
        if c == '"':
            mode.append(("dq", line))
            i += 1
            continue
        if c in OPEN:
            stack.append((c, line, "code"))
            i += 1
            continue
        if c in CLOSE:
            if not stack:
                found.append((line, f"'{c}' without a matching '{CLOSE[c]}'"))
                return found
            o, oline, kind = stack.pop()
            if o != CLOSE[c]:
                found.append((line, f"'{c}' closes '{o}' from line {oline}"))
                return found
            if kind == "sub":  # end of $( ) inside a string: back to the string
                mode.pop()
            i += 1
            continue
        i += 1
    m, mline = mode[-1]
    if m == "dq":
        found.append((mline, 'string with " is never closed'))
    elif m in ("dqhere", "sqhere"):
        end = '"@' if m == "dqhere" else "'@"
        found.append((mline, f"here-string is never closed ({end} at the very start of a line)"))
    for o, oline, _ in stack[:1]:
        found.append((oline, f"'{o}' is never closed with '{OPEN[o]}'"))
    return found
