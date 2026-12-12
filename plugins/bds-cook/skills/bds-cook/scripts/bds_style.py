#!/usr/bin/python3
"""Standards of the bDS skill: user file, templates and recipes.

Used by bds_tool.py (commands new, box, user). Python standard library only.

  user file   bds-user.ini: author, company and defaults; it is the user's and never part of the skill
  templates   ../templates/script.bdsplan (script header + sections), ../templates/powershell.ps1
  recipes     ../recipes/<name>.bdsplan (ready-made flows; the part below "#@body" is used)

Placeholders are written [[Name]] because baramundi itself replaces {Name}.
"""
import configparser
import datetime
import os
import re
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
TEMPLATES = os.path.join(SKILL, "templates")
RECIPES = os.path.join(SKILL, "recipes")
USER_FILE = "bds-user.ini"
USER_DIR = ".bds-cook"
LEGACY_USER_DIRS = (".baramundi-bds",)  # alternative folder name, also read
BODY_MARK = "#@body"
STANDARD = ["First Name", "Last Name", "Company", "Title", "Description", "Date", "Version"]
PLACEHOLDER_RE = re.compile(r"\[\[([A-Z][A-Za-z0-9 _.-]*)\]\]")
SCHEMAS = ("2420", "2620")
OFF = {"off", "0", "no", "false", "aus", "nein"}


class StyleError(Exception):
    pass


# --------------------------------------------------------------------------- user file

def user_file_candidates(explicit=None, near=None):
    """Where the user file is looked for, in order. An explicit path or BDS_USER_FILE ends the search."""
    if explicit:
        return [explicit]
    env = os.environ.get("BDS_USER_FILE")
    if env:
        return [env]
    out = []
    for d in (near, os.getcwd()):
        if d:
            p = os.path.join(os.path.abspath(d), USER_FILE)
            if p not in out:
                out.append(p)
    out.append(os.path.join(os.path.expanduser("~"), USER_DIR, USER_FILE))
    for d in LEGACY_USER_DIRS:
        out.append(os.path.join(os.path.expanduser("~"), d, USER_FILE))
    return out


def load_user(explicit=None, near=None):
    """-> dict with 'file' (path or None) and the settings found (keys lower case, values stripped)."""
    user = {"file": None}
    for p in user_file_candidates(explicit, near):
        if os.path.isfile(p):
            cp = configparser.ConfigParser(interpolation=None)
            try:
                with open(p, encoding="utf-8-sig") as f:
                    cp.read_file(f)
            except (configparser.Error, UnicodeDecodeError) as e:
                raise StyleError(f"user file {p} cannot be read: {e}")
            user["file"] = p
            for sec in cp.sections():
                for k, v in cp.items(sec):
                    user[k.lower()] = v.strip()
            break
    return user


def standards_on(user, flag_off=False):
    """Switch order: command line, environment BDS_STANDARDS, user file, default on."""
    if flag_off:
        return False
    env = os.environ.get("BDS_STANDARDS")
    if env:
        return env.strip().lower() not in OFF
    return user.get("standards", "on").lower() not in OFF


def user_sample():
    with open(os.path.join(TEMPLATES, "bds-user.sample.ini"), encoding="utf-8") as f:
        return f.read()


def write_user_file(path, first="", last="", company="", force=False):
    if os.path.exists(path) and not force:
        raise StyleError(f"{path} exists, not overwritten (use --force)")
    text = user_sample()
    for key, val in (("first_name", first), ("last_name", last), ("company", company)):
        text = re.sub(rf"(?m)^{key} =.*$", lambda m: f"{key} = {val}".rstrip(), text, count=1)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# --------------------------------------------------------------------------- placeholder values

def today(user):
    now = os.environ.get("BDS_NOW")  # fixed clock of the self-test: DD.MM.YYYY hh:mm:ss
    d = datetime.datetime.strptime(now, "%d.%m.%Y %H:%M:%S") if now else datetime.datetime.now()
    fmt = user.get("date_format") or "DD.MM.YYYY"
    return fmt.replace("YYYY", f"{d.year:04d}").replace("MM", f"{d.month:02d}").replace("DD", f"{d.day:02d}")


def values_from(opts, user):
    """Placeholder name -> value. A name that is missing stays in the text as [[Name]]."""
    vals = {}
    for name, opt, key in (("First Name", "first-name", "first_name"), ("Last Name", "last-name", "last_name"),
                           ("Company", "company", "company")):
        if opt in opts:
            vals[name] = opts[opt]
        elif key in user:
            vals[name] = user[key]
    if user.get("file") or "first-name" in opts or "last-name" in opts:
        vals.setdefault("Company", "")  # a known author without a company is fine
        vals.setdefault("First Name", "")
        vals.setdefault("Last Name", "")
        if not (vals["First Name"] or vals["Last Name"]):
            for k in ("First Name", "Last Name", "Company"):  # an empty user file names nobody
                if not vals[k]:
                    del vals[k]
    if opts.get("title"):
        vals["Title"] = opts["title"]
    desc = opts.get("description")
    if desc:  # one --description per line; a single string may carry real line breaks
        vals["Description"] = "\n".join(desc) if isinstance(desc, list) else desc
    if opts.get("why"):  # PowerShell skeleton: why no building block can do this step (SKILL.md rule 12)
        vals["Why Embedded"] = opts["why"]
    vals["Version"] = opts.get("version") or "1.0"
    vals["Date"] = opts.get("date") or today(user)
    known = {k.lower(): k for k in vals}
    for item in opts.get("set", []):
        if "=" not in item:
            raise StyleError(f"--set needs NAME=VALUE, got '{item}'")
        k, v = item.split("=", 1)
        vals[known.get(k.strip().lower(), k.strip())] = v
    return vals


def fill(text, vals):
    """Replace [[Name]] (case-insensitive name match) where a value is known."""
    low = {k.lower(): v for k, v in vals.items()}

    def rep(m):
        v = low.get(m.group(1).lower())
        return m.group(0) if v is None else v
    return PLACEHOLDER_RE.sub(rep, text)


def tidy_author(text, vals):
    """'First Last ()' -> 'First Last' when there is no company; no doubled blanks from an empty first name."""
    if vals.get("Company") == "":
        text = text.replace(" ()", "")
    return text


def leftover(text):
    return sorted({m.group(1) for m in PLACEHOLDER_RE.finditer(text)})


# --------------------------------------------------------------------------- comment boxes (#+---+ / #| ... |)

BOX_RE = re.compile(r"^(?P<pre>[ \t]*(?:\|[ ]?)?)#(?P<body>[|+].*)$")


def _box_runs(lines):
    """Yield (start, end) of consecutive box lines; a run starts with a border line '#+---+'."""
    i = 0
    while i < len(lines):
        m = BOX_RE.match(lines[i])
        if m and m.group("body").startswith("+"):
            j = i
            while j < len(lines) and BOX_RE.match(lines[j]):
                j += 1
            yield i, j
            i = j
        else:
            i += 1


def _centered(cell):
    s = cell.strip(" ")
    if not s:
        return False
    lead, trail = len(cell) - len(cell.lstrip(" ")), len(cell) - len(cell.rstrip(" "))
    return lead >= 3 and trail >= 3 and abs(lead - trail) <= 2


def _fit(text, width, center, lead=1):
    if center:
        return text.center(width) if len(text) <= width - 2 else f" {text} "
    out = " " * lead + text
    return out.ljust(width) if len(out) < width else out + " "


def _cells(body):
    body = body.rstrip()
    return (body[1:-1] if body.endswith("|") and len(body) > 1 else body[1:]).split("|")


def box_line(body, width, layout=None):
    """One box line (without the leading '#') padded to the box width. layout = the same line
    before placeholders were filled: its cell widths, indentation and centering are kept."""
    body = body.rstrip()
    if body.startswith("+"):
        return "+" + "-" * (width - 2) + "+"
    cells = _cells(body)
    inner = "|".join(cells)
    if inner.strip() and set(inner.strip()) == {"-"}:
        return "|" + "-" * (width - 2) + "|"
    ref = _cells(layout) if layout else cells
    if len(ref) != len(cells):  # a '|' inside the text: one cell
        cells = [inner]
        ref = ref if len(ref) == 1 else cells
    if len(cells) == 1:
        lead = (len(ref[0]) - len(ref[0].lstrip(" "))) if ref[0].strip() else 1
        return "|" + _fit(cells[0].strip(" "), width - 2, _centered(ref[0]), max(lead, 1)) + "|"
    out, used = [], 0
    for k, (cell, r) in enumerate(zip(cells, ref)):
        rest = len(cells) - 1 - k
        w = len(r) if rest else max(width - 2 - used, 1)
        piece = _fit(cell.strip(" "), w, _centered(r))
        out.append(piece)
        used += len(piece) + 1
    return "|" + "|".join(out) + "|"


def fix_boxes(lines, layouts=None):
    """Re-pad every comment box so the right border is straight again. Returns the number of changed lines."""
    changed = 0
    for a, b in _box_runs(lines):
        width = len(BOX_RE.match(lines[a]).group("body").rstrip())
        for i in range(a, b):
            m = BOX_RE.match(lines[i])
            lay = None
            if layouts and layouts.get(i) is not None:
                lm = BOX_RE.match(layouts[i])
                lay = lm.group("body").rstrip() if lm else None
            new = m.group("pre") + "#" + box_line(m.group("body").rstrip(), width, lay)
            if new != lines[i]:
                lines[i] = new
                changed += 1
    return changed


def box_width_at(lines, i):
    for a, b in _box_runs(lines):
        if a <= i < b:
            return len(BOX_RE.match(lines[a]).group("body").rstrip())
    return None


# --------------------------------------------------------------------------- filling a template

def _expand_description(lines, vals, key="Description"):
    """A line that carries [[Description]] (or [[Why Embedded]]) is repeated for every line of the text
    (wrapped inside a comment box). In the Script block the description becomes one line."""
    desc = vals.get(key)
    tag = "[[" + key + "]]"
    if desc is None:
        return lines, {}
    parts = [p.strip() for p in desc.split("\n") if p.strip()] or [""]
    out, layouts, in_script = [], {}, False
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s == "Script":
            in_script = True
        elif s and not ln[:1].isspace() and not s.startswith("#"):
            in_script = False
        if tag not in ln:
            out.append(ln)
            continue
        if in_script:
            out.append(ln.replace(tag, " ".join(parts)))
            continue
        width = box_width_at(lines, i)
        use = parts
        if width:
            m = BOX_RE.match(ln)
            room = max(width - 2 - (len(m.group("body")) - len(m.group("body")[1:].lstrip(" ")) - 1) - 1, 20)
            use = [w for p in parts for w in (textwrap.wrap(p, room) or [""])]
        for p in use:
            if width:
                layouts[len(out)] = ln
            out.append(ln.replace(tag, p))
    return out, layouts


def render(text, vals):
    """Template text -> filled text (placeholders, description lines, comment boxes)."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    lines, layouts = _expand_description(lines, vals)
    lines, more = _expand_description(lines, vals, "Why Embedded")
    layouts.update(more)
    full = None
    if "First Name" in vals and "Last Name" in vals:
        full = " ".join(x for x in (vals["First Name"].strip(), vals["Last Name"].strip()) if x)
    for i, ln in enumerate(lines):
        if not PLACEHOLDER_RE.search(ln):
            continue
        if BOX_RE.match(ln):
            layouts.setdefault(i, ln)
        if full is not None:
            ln = ln.replace("[[First Name]] [[Last Name]]", full)
        lines[i] = tidy_author(fill(ln, vals), vals)
    fix_boxes(lines, layouts)
    return "\n".join(lines)


def _read(path, what):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return f.read()
    except OSError as e:
        raise StyleError(f"{what} {path} cannot be read: {e}")
    except UnicodeDecodeError:
        raise StyleError(f"{what} {path} is not UTF-8")


def split_body(text):
    """-> (head, body) at the line '#@body'; without the mark everything is head."""
    lines = text.replace("\r\n", "\n").split("\n")
    for i, ln in enumerate(lines):
        if ln.strip() == BODY_MARK:
            return "\n".join(lines[:i]), "\n".join(lines[i + 1:])
    return "\n".join(lines), ""


def recipes():
    """-> {name: (path, one-line summary)}"""
    out = {}
    if os.path.isdir(RECIPES):
        for f in sorted(os.listdir(RECIPES)):
            if f.endswith(".bdsplan"):
                p = os.path.join(RECIPES, f)
                head = split_body(_read(p, "recipe"))[0]
                m = re.search(r"(?m)^# Recipe: *(.+)$", head)
                out[f[:-8]] = (p, m.group(1).strip() if m else "")
    return out


def recipe_info(name):
    """Lines describing one recipe: its notes above '#@body' and the placeholders it needs."""
    rc = recipes()
    if name not in rc:
        raise StyleError(f"unknown recipe '{name}', known: {', '.join(rc) or 'none'}")
    head, body = split_body(_read(rc[name][0], "recipe"))
    out = [ln[2:] if ln.startswith("# ") else ln.lstrip("#") for ln in head.split("\n") if ln.startswith("#")]
    need = [p for p in leftover(body) if p not in STANDARD]
    out.append("Values to pass with --set \"Name=value\": " + (", ".join(need) or "none"))
    return out


def new_plan(opts, user):
    """-> (plan text, notes). Standards on: header of the template + body (template or recipe)."""
    vals = values_from(opts, user)
    style = standards_on(user, opts.get("no-standards", False))
    body = None
    if opts.get("recipe"):
        rc = recipes()
        if opts["recipe"] not in rc:
            raise StyleError(f"unknown recipe '{opts['recipe']}', known: {', '.join(rc) or 'none'} "
                             "(bds_tool.py new --recipes lists them)")
        body = split_body(_read(rc[opts["recipe"]][0], "recipe"))[1]
    if style:
        tpl = opts.get("template") or user.get("script_template") or os.path.join(TEMPLATES, "script.bdsplan")
        head, tbody = split_body(_read(tpl, "template"))
        head = "\n".join(ln for ln in head.split("\n") if not ln.startswith("#"))
        text = head.rstrip("\n") + "\n" + (tbody if body is None else body).strip("\n") + "\n"
    else:
        script = ["bds-plan 1", "Script"]
        for field, ph in (("Name", "[[Title]]"), ("Version", "[[Version]]"),
                          ("Author", "[[First Name]] [[Last Name]] ([[Company]])"), ("Comment", "[[Description]]")):
            if not [p for p in leftover(ph) if p not in vals]:
                script.append(f"  {field}: {ph}")
        text = "\n".join(script) + "\n\n" + (body or "").strip("\n") + "\n"
    if not text.lstrip().startswith("bds-plan"):
        raise StyleError("the template must start with the line 'bds-plan 1'")
    schema = opts.get("schema") or user.get("schema") or SCHEMAS[0]
    if schema not in SCHEMAS:
        raise StyleError(f"schema '{schema}' unknown, known: {', '.join(SCHEMAS)}")
    if schema != SCHEMAS[0]:
        text = re.sub(r"(?m)^Script[ \t]*$", f"Script\n  Schema: {schema}", text, count=1)
    text = render(text, vals)
    notes = []
    if not style:
        notes.append("standards are off: no header, no sections")
    left = leftover(text)
    who = [p for p in left if p in ("First Name", "Last Name", "Company")]
    if who:
        notes.append("author unknown: no bds-user.ini found, or no name in it. Ask the user for first name, last name and company, "
                     "then run 'bds_tool.py user --init' or pass --first-name/--last-name/--company")
    rest = [p for p in left if p not in who]
    if rest:
        notes.append("still to fill in (build stops while they are in the plan): " + ", ".join(f"[[{p}]]" for p in rest))
    return text, notes


EXIT_LINE = re.compile(r"^(?P<pre>[ \t]*(?:\|[ ]?)?#\|\s*)(?P<code>\d+)(?P<gap>\s*)=\s*(?P<text>.*?)\s*\|\s*$")
STUB_RE = re.compile(r"^[ \t]*\$ = '\{_\}'[ \t]*$")


def new_powershell(opts, user):
    """-> (script text with CRLF, notes): the PowerShell skeleton with header box, log and trap."""
    vals = values_from(opts, user)
    tpl = opts.get("template") or user.get("powershell_template") or os.path.join(TEMPLATES, "powershell.ps1")
    text = _read(tpl, "template").replace("\r\n", "\n")
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", vals.get("Title", "")).strip("-.")
    folder = opts.get("log-folder") or safe
    name = opts.get("log-name") or safe
    if folder:
        text = text.replace("<LogFolder>", folder)
    if name:
        text = text.replace("<LogName>", name)
    lines = text.split("\n")
    # baramundi variables: one line per --var ps=Bds, the stub lines of the template go away
    pairs = []
    for item in opts.get("var", []):
        if "=" not in item:
            raise StyleError(f"--var needs psName=BdsVariable, got '{item}'")
        ps, bds = (x.strip() for x in item.split("=", 1))
        pairs.append((ps.lstrip("$"), bds.strip("{}")))
    if any(STUB_RE.match(ln) for ln in lines):
        first = next(i for i, ln in enumerate(lines) if STUB_RE.match(ln))
        lines = [ln for ln in lines if not STUB_RE.match(ln)]
        w = max((len(p) for p, _ in pairs), default=0)
        lines[first:first] = [f"${p.ljust(w)} = '{{{b}}}'" for p, b in pairs]
    # exit codes: extra lines in numeric order inside the header box
    extra = []
    for item in opts.get("exit", []):
        if "=" not in item or not item.split("=", 1)[0].strip().isdigit():
            raise StyleError(f"--exit needs CODE=meaning, got '{item}'")
        code, meaning = item.split("=", 1)
        extra.append((int(code), meaning.strip()))
    if extra:
        idx = [i for i, ln in enumerate(lines) if EXIT_LINE.match(ln)]
        if not idx:
            raise StyleError("the PowerShell template has no exit code lines ('#|   0  = success |') to extend")
        have = {int(EXIT_LINE.match(lines[i]).group("code")): lines[i] for i in idx}
        m = EXIT_LINE.match(lines[idx[0]])
        for code, meaning in extra:
            have[code] = f"{m.group('pre')}{str(code).ljust(len(m.group('code')) + len(m.group('gap')))}= {meaning} |"
        lines[idx[0]:idx[-1] + 1] = [have[c] for c in sorted(have)]
    text = render("\n".join(lines), vals)
    notes = []
    left = leftover(text)
    if left:
        notes.append("still to fill in: " + ", ".join(f"[[{p}]]" for p in left))
    if "<LogFolder>" in text or "<LogName>" in text:
        notes.append("<LogFolder>/<LogName> not set: pass --title, or --log-folder and --log-name")
    return text.replace("\n", "\r\n"), notes


def box_file(path):
    """Re-align the comment boxes of a .ps1 or a plan in place. -> number of changed lines"""
    with open(path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8-sig")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.replace("\r\n", "\n").split("\n")
    n = fix_boxes(lines)
    if n:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(nl.join(lines))
    return n
