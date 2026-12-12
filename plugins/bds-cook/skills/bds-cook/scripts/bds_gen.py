#!/usr/bin/python3
"""bDS generator: plan <-> .bds, explain, diff. Call it through bds_tool.py:

  python bds_tool.py build   PLAN.bdsplan TARGET.bds   plan -> .bds (checked, saved only with 0 errors)
  python bds_tool.py plan    FILE.bds [PLAN.bdsplan]   .bds -> plan (lossless)
  python bds_tool.py explain FILE.bds                  numbered outline, same numbers as check
  python bds_tool.py diff    OLD.bds NEW.bds           action-by-action list "before -> after"
  python bds_tool.py fields  [TYPE]                    fields, defaults and option names of a type

A plan is a short UTF-8 text file. The generator knows element order, escaping, bitmasks, line
layout and encoding from bds_schema.json (built from Studio exports), so none of that is written
by hand. Format description: references/plan-format.md. Python standard library only.
"""
import datetime
import difflib
import json
import os
import re
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
try:
    with open(os.path.join(HERE, "bds_schema.json"), encoding="utf-8") as _f:
        SCHEMA = json.load(_f)
except OSError:
    SCHEMA = None

NL = "\r\n"
PLAN_MARK = "bds-plan 1"
FLAGS = ["breakpoint", "ignore_error", "comment", "is_included", "logging_enabled"]
INFO = ["Vendor", "Name", "Version", "Author", "Comment"]
SCRIPT_FIELDS = INFO + ["LastChange", "Schema", "LoadInstallIni", "BMSVars", "HideProgress", "Header"]
# Elements of the script header that the plan models; anything else (e.g. the write lock of scripts
# maintained by baramundi, run options) is kept verbatim in the plan field Header.
HEADER_KNOWN = {"baramundiDeployScript", "META", "INFO", "STATICVARS", "BMSVars", "RUNOPTIONS", "ACTIONS"}
COND_KEYS = ["op1", "op", "op2", "options"]
CTRL_RE = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f]")
WS = " \t"  # the only characters a plan treats as blank (str.strip() would also eat e.g. a no-break space)
TS_FORMAT = "%d.%m.%Y %H:%M:%S"


class PlanError(Exception):
    """All problems of one plan, each as 'line N: text'."""

    def __init__(self, errors):
        super().__init__("\n".join(errors))
        self.errors = errors


# --------------------------------------------------------------------------- schema access

class Spec:
    """Everything the generator needs to know about one action type."""

    def __init__(self, name, d):
        self.name = name
        self.label = d.get("label", name)
        self.section = d.get("section", "")
        self.top = [p for p in d["elements"] if "/" not in p]
        self.children = {t: [p.split("/")[1] for p in d["elements"] if p.startswith(t + "/") and p.count("/") == 1]
                         for t in self.top}
        self.has_props = "Properties" in self.top
        self.containers = [t for t in self.top if self.children[t] and t != "Properties"]
        self.leafs = [t for t in self.top if not self.children[t] and t != "Properties"]
        self.multi = [c for t in self.containers for c in self.children[t]]
        lay = d.get("layout", {})
        self.glued = set(lay.get("glued", []))
        self.selfclose = set(lay.get("selfclose", []))
        self.el_attrs = lay.get("attrs", {})
        self.attr_names = [a for names in self.el_attrs.values() for a in names]
        self.values = d.get("values", {})
        self.defaults = d.get("defaults", {})
        self.flag_defaults = d.get("attr_defaults", {})
        self.inline = d.get("inline") or []
        self.props = d.get("properties")
        self.has_cond = "CONDITION" in d.get("after_data", [])

    def rule(self, field):
        """Value rule of a field; element attributes and condition options are stored as '@name'."""
        if field in self.attr_names or field == "options":
            return self.values.get("@" + field, {})
        return self.values.get(field, {})

    def default(self, field):
        key = "@" + field if field in self.attr_names or field == "options" else field
        return self.defaults.get(key)

    def props_key(self, vals):
        """Value(s) that decide which parameters exist, e.g. 'Registry' or '2+1' (several elements)."""
        if not self.props or not self.props.get("key"):
            return ""
        return "+".join(vals.get(k, "") for k in self.props["key"].split("+"))

    def known_params(self, vals):
        """Parameters seen in Studio exports for this key, None if there is no export for it."""
        return self.props["params"].get(self.props_key(vals)) if self.props else None

    def all_params(self):
        return sorted({p for ps in self.props["params"].values() for p in ps}) if self.props else []


_SPECS = {}


def spec(t):
    if SCHEMA is None:
        raise PlanError(["bds_schema.json not found next to bds_gen.py"])
    if t not in _SPECS:
        _SPECS[t] = Spec(t, SCHEMA["types"][t])
    return _SPECS[t]


def known_type(t):
    return SCHEMA is not None and t in SCHEMA["types"]


def operators():
    return sorted(SCHEMA["operators"], key=len, reverse=True)


# --------------------------------------------------------------------------- names <-> values

def _name_tables(rule):
    names = rule.get("names") or {}
    lookup = {n.lower(): v for v, n in names.items()}
    lookup.update({a.lower(): v for a, v in (rule.get("aliases") or {}).items()})
    return names, lookup


def _name_list(names, with_values=True):
    items = [f"{n} ({v})" if with_values else n for v, n in names.items()]
    return ", ".join(items) if len(items) <= 12 else ", ".join(items[:3]) + " ... " + items[-1]


def encode_value(rule, text):
    """Plan text -> XML value. Returns (value, error)."""
    names, lookup = _name_tables(rule)
    if not names or "{" in text:
        return text, None
    if rule.get("name_kind") == "bits":
        total = 0
        for tok in re.split(r"[,+]", text):
            tok = tok.strip(WS)
            if not tok:
                continue
            if tok.isdigit():
                total |= int(tok)
            elif tok.lower() in lookup:
                total |= int(lookup[tok.lower()])
            else:
                return None, f"unknown option '{tok}', known: {_name_list(names, False)} (or a number)"
        return str(total), None
    if text in names:
        return text, None
    if text.lower() in lookup:
        return lookup[text.lower()], None
    if re.fullmatch(r"-?\d+", text) and "enum" not in rule:
        return text, None
    return None, f"unknown value '{text}', known: {_name_list(names)}"


def decode_value(rule, raw):
    """XML value -> plan text with names where possible (None if it has to be written exactly)."""
    names, _ = _name_tables(rule)
    if not names:
        return raw
    if rule.get("name_kind") == "bits":
        if not raw.isdigit() or str(int(raw)) != raw:
            text = raw
        else:
            rest, parts = int(raw), []
            for mask in sorted((int(m) for m in names), key=lambda m: (-bin(m).count("1"), m)):
                if mask and rest & mask == mask:
                    parts.append(mask)
                    rest &= ~mask
            words = [names[str(m)] for m in sorted(parts)] + ([str(rest)] if rest else [])
            text = ", ".join(words) if words else "0"
    else:
        text = names.get(raw, raw)
    back, err = encode_value(rule, text)
    return text if err is None and back == raw else None


def name_status(rule, raw):
    """[(name, status)] for the names a value decodes to, status other than confirmed only."""
    names = rule.get("names") or {}
    status = rule.get("name_status") or {}
    out = []
    if rule.get("name_kind") == "bits" and raw.isdigit():
        rest = int(raw)
        for mask in sorted((int(m) for m in names), key=lambda m: (-bin(m).count("1"), m)):
            if mask and rest & mask == mask:
                rest &= ~mask
                if status.get(str(mask), "confirmed") != "confirmed":
                    out.append((names[str(mask)], status[str(mask)]))
    elif raw in names and status.get(raw, "confirmed") != "confirmed":
        out.append((names[raw], status[raw]))
    return out


# --------------------------------------------------------------------------- model

class Action:
    """One <ACTION>. Either structured (vals/props/cond) or raw (verbatim XML text)."""

    def __init__(self, type_="", level=0):
        self.type = type_
        self.level = level
        self.flags = {}
        self.vals = {}      # field -> str, repeatable fields -> list of str, element attributes by name
        self.props = {}     # Param -> Value
        self.cond = None    # {"op1", "op", "op2", "options"}
        self.raw = None     # verbatim "<ACTION ...>...</ACTION>"
        self.line = 0       # line in the plan
        self.issues = []    # why a file action is not in Studio form
        self.kind = ""      # exact / same / raw, set by to_plan


class Script:
    def __init__(self):
        self.info = {k: "" for k in INFO}
        self.schema = SCHEMA["schema"] if SCHEMA else "2420"
        self.lastchange = ""
        self.loadini = "1"
        self.bmsvars = ""
        self.hideprogress = ""  # script property "Fortschritt ausblenden": "1" writes <RUNOPTIONS HideProgress="1"/> (test 7.1)
        self.header_raw = None  # verbatim header (root tag .. <ACTIONS>) when it has elements the plan does not model
        self.actions = []
        self.notes = []


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;").replace("'", "&apos;"))


def _crlf(s):
    return s.replace("\r\n", "\n").replace("\n", NL)


def _leaf(tag, value, attrs="", selfclose=False):
    if value == "" and selfclose:
        return f"<{tag}{attrs}/>"
    return f"<{tag}{attrs}>{_crlf(esc(value))}</{tag}>"


def ser_action(a):
    """Action -> XML text exactly as the Studio lays it out (no trailing line break)."""
    if a.raw is not None:
        return a.raw
    sp = spec(a.type)
    out = [f'<ACTION type="{a.type}" level="{a.level}"']
    out += [f' {f}="{esc(a.flags[f])}"' for f in FLAGS]
    out.append(">" + NL + "<DATA>" + NL)
    for e in sp.top:
        if e == "Properties":
            out.append("<Properties>")
            for k in sorted(a.props):
                out.append("<PropertyEntry>" + _leaf("Param", k)
                           + _leaf("Value", a.props[k], selfclose="Properties//Value" in sp.selfclose)
                           + "</PropertyEntry>")
            out.append("</Properties>")
        elif sp.children[e]:
            out.append(f"<{e}>")
            for c in sp.children[e]:
                out += [_leaf(c, v, selfclose=f"{e}//{c}" in sp.selfclose) for v in a.vals.get(c, [])]
            out.append(f"</{e}>")
        else:
            attrs = "".join(f' {n}="{esc(a.vals[n])}"' for n in sp.el_attrs.get(e, []))
            out.append(_leaf(e, a.vals[e], attrs, e in sp.selfclose))
        out.append("" if e in sp.glued else NL)
    out.append("</DATA>" + NL)
    if a.cond is not None:
        out.append("<CONDITION " + " ".join(f'{k}="{esc(a.cond[k])}"' for k in COND_KEYS) + "/>" + NL)
    out.append("</ACTION>")
    return "".join(out)


def _set_attr(tag_text, name, value):
    """Replace (or add) one attribute in the text of a start tag."""
    new = f'{name}="{esc(value)}"'
    if re.search(r'\b%s="[^"]*"' % name, tag_text):
        return re.sub(r'\b%s="[^"]*"' % name, lambda m: new, tag_text, count=1)
    return re.sub(r"\s*(/?>)$", lambda m: " " + new + m.group(1), tag_text, count=1)


def ser_raw_header(s):
    """Verbatim header with the values the plan can change put back in (schema, LastChange, INFO, LoadInstallIni)."""
    h = s.header_raw

    def fix(tag, pairs):
        nonlocal h
        m = re.search(r"<%s\b[^>]*>" % tag, h)
        if m:
            t = m.group(0)
            for k, v in pairs:
                t = _set_attr(t, k, v)
            h = h[:m.start()] + t + h[m.end():]
    fix("baramundiDeployScript", [("Version", s.schema), ("LastChange", s.lastchange)])
    fix("INFO", [(k, s.info[k]) for k in INFO])
    fix("STATICVARS", [("LoadInstallIni", s.loadini)])
    if s.bmsvars != "":
        h = re.sub(r"<BMSVars>.*?</BMSVars>", lambda m: f"<BMSVars>{s.bmsvars}</BMSVars>", h, count=1, flags=re.S)
    if not h.endswith(NL):
        h += NL
    return '<?xml version="1.0" encoding="ISO-8859-1"?>' + NL + h


def header_extras(text):
    """Names of elements in the header (before <ACTIONS>) that the plan does not model, in order."""
    end = text.find("<ACTIONS>")
    head = text[:end] if end >= 0 else text
    seen = []
    for m in re.finditer(r"<([A-Za-z_][\w.-]*)", head):
        if m.group(1) not in HEADER_KNOWN and m.group(1) not in seen:
            seen.append(m.group(1))
    return seen


def ser_header(s):
    if s.header_raw is not None:
        return ser_raw_header(s)
    return ('<?xml version="1.0" encoding="ISO-8859-1"?>' + NL
            + f'<baramundiDeployScript Version="{esc(s.schema)}" LastChange="{esc(s.lastchange)}">' + NL
            + "<META>" + NL
            + "<INFO " + " ".join(f'{k}="{esc(s.info[k])}"' for k in INFO) + "/>" + NL
            + f'<STATICVARS LoadInstallIni="{esc(s.loadini)}">' + NL
            + f"<BMSVars>{s.bmsvars}</BMSVars>" + NL
            + "</STATICVARS>" + NL + "</META>" + NL
            + (f'<RUNOPTIONS HideProgress="{esc(s.hideprogress)}"/>' + NL if s.hideprogress != "" else "")
            + "<ACTIONS>" + NL)


TAIL = "</ACTIONS>" + NL + "</baramundiDeployScript>" + NL


def ser_script(s):
    return ser_header(s) + "".join(ser_action(a) + NL for a in s.actions) + TAIL


# --------------------------------------------------------------------------- .bds -> model

ACTION_RE = re.compile(r"<ACTION\b[^>]*>.*?</ACTION>", re.S)
ENT_RE = re.compile(r"&(#x[0-9a-fA-F]+|#[0-9]+|lt|gt|amp|quot|apos);")
_ENT = {"lt": "<", "gt": ">", "amp": "&", "quot": '"', "apos": "'"}


def _unesc(s):
    def rep(m):
        e = m.group(1)
        if e.startswith("#x"):
            return chr(int(e[2:], 16))
        if e.startswith("#"):
            return chr(int(e[1:]))
        return _ENT[e]
    return ENT_RE.sub(rep, s)


def _tree(el):
    """Whitespace-insensitive signature of an element tree (for 'same content, other layout')."""
    kids = list(el)
    text = "" if kids else (el.text or "")
    return (el.tag, tuple(sorted(el.attrib.items())), text, tuple(_tree(k) for k in kids))


def parse_action(seg):
    """XML text of one action -> Action. a.issues lists everything that keeps it from being
    rebuilt byte-identically; a.raw always holds the original text."""
    a = Action()
    a.raw = seg
    m = re.search(r'\btype="([^"]*)"', seg[:seg.find(">") + 1])
    a.type = _unesc(m.group(1)) if m else ""
    lv = re.search(r'\blevel="(\d+)"', seg[:seg.find(">") + 1])
    a.level = int(lv.group(1)) if lv else 0
    if CTRL_RE.search(seg.replace("\r\n", "")):
        a.issues.append("contains control characters or binary data")
        return a
    try:
        el = ET.fromstring(seg)
    except ET.ParseError as e:
        a.issues.append(f"not well-formed XML ({e})")
        return a
    for f in FLAGS:
        a.flags[f] = el.get(f, "")
    if not known_type(a.type):
        a.issues.append(f"type '{a.type}' is not in the schema (GUI action or new building block)")
        return a
    sp = spec(a.type)
    if list(el.attrib) != ["type", "level"] + FLAGS:
        a.issues.append("ACTION attributes differ from type, level, " + ", ".join(FLAGS))
    data = el.find("DATA")
    for c in el:
        if c.tag == "CONDITION":
            a.cond = {k: c.get(k, "") for k in COND_KEYS}
            if list(c.attrib) != COND_KEYS:
                a.issues.append("CONDITION attributes differ from op1, op, op2, options")
        elif c.tag != "DATA":
            a.issues.append(f"unexpected <{c.tag}>")
    if data is None:
        a.issues.append("<DATA> missing")
        return a
    seen = []
    for c in data:
        tag = c.tag
        seen.append(tag)
        if tag not in sp.top or seen.count(tag) > 1:
            a.issues.append(f"unknown or repeated element <{tag}>")
            continue
        if tag == "Properties":
            for pe in c:
                a.props[pe.findtext("Param") or ""] = pe.findtext("Value") or ""
                if pe.tag != "PropertyEntry" or [x.tag for x in pe] != ["Param", "Value"]:
                    a.issues.append("unusual <Properties> structure")
        elif sp.children[tag]:
            for k in c:
                if k.tag not in sp.children[tag] or len(k) or k.attrib:
                    a.issues.append(f"unknown element <{k.tag}> in <{tag}>")
                else:
                    a.vals.setdefault(k.tag, []).append(k.text or "")
        else:
            if len(c):
                a.issues.append(f"<{tag}> has child elements")
            a.vals[tag] = c.text or ""
            want = sp.el_attrs.get(tag, [])
            if list(c.attrib) != want:
                a.issues.append(f"attributes of <{tag}> differ from the Studio form")
            for n in want:
                a.vals[n] = c.get(n, sp.default(n) or "")
    missing = [e for e in sp.top if e not in seen]
    if missing:
        a.issues.append("element(s) missing: " + ", ".join(missing))
    return a


def _rebuild(a):
    """XML the generator would write for a parsed action, or None if it cannot."""
    if a.issues:
        return None
    b = Action(a.type, a.level)
    b.flags, b.vals, b.props, b.cond = a.flags, a.vals, a.props, a.cond
    try:
        return ser_action(b)
    except (KeyError, TypeError):
        return None


def classify(a):
    """'exact' = the generator reproduces the bytes; 'same' = same content, other layout;
    'raw' = must be kept verbatim."""
    text = _rebuild(a)
    if text is None:
        return "raw"
    if text == a.raw:
        return "exact"
    try:
        return "same" if _tree(ET.fromstring(text)) == _tree(ET.fromstring(a.raw)) else "raw"
    except ET.ParseError:
        return "raw"


HEADER_RE = re.compile(
    r'\A<\?xml version="1\.0" encoding="ISO-8859-1"\?>\r\n'
    r'<baramundiDeployScript Version="([^"]*)" LastChange="([^"]*)">\r\n<META>\r\n'
    r'<INFO Vendor="([^"]*)" Name="([^"]*)" Version="([^"]*)" Author="([^"]*)" Comment="([^"]*)"/>\r\n'
    r'<STATICVARS LoadInstallIni="([^"]*)">\r\n<BMSVars>(.*?)</BMSVars>\r\n</STATICVARS>\r\n</META>\r\n'
    r'(?:<RUNOPTIONS HideProgress="([^"]*)"/>\r\n)?<ACTIONS>\r\n',
    re.S)


def load_bds(raw):
    """Bytes of a .bds file -> Script. s.notes says where the file is not in Studio form."""
    s = Script()
    if raw.startswith(b"\xef\xbb\xbf") or re.search(rb'encoding="utf-?8"', raw[:200], re.I):
        text = raw.decode("utf-8-sig", "replace")
        s.notes.append("file is UTF-8, not ISO-8859-1: a rebuilt file is written as ISO-8859-1")
    else:
        text = raw.decode("latin-1")
    m = HEADER_RE.match(text)
    if m:
        g = [_unesc(x) for x in m.groups()[:8]]
        s.schema, s.lastchange, s.loadini, s.bmsvars = g[0], g[1], g[7], m.group(9)
        s.hideprogress = _unesc(m.group(10)) if m.group(10) is not None else ""
        s.info = dict(zip(INFO, g[2:7]))
        if ser_header(s) != m.group(0):
            s.notes.append("script header is not in Studio form: a rebuilt file gets the Studio form")
    else:
        s.notes.append("script header is not in Studio form: a rebuilt file gets the Studio form")
        root = re.search(r"<baramundiDeployScript\b([^>]*)>", text)
        info = re.search(r"<INFO\b([^>]*)>", text)
        stat = re.search(r"<STATICVARS\b([^>]*)>", text)
        bms = re.search(r"<BMSVars>(.*?)</BMSVars>", text, re.S)

        def attr(tag, name, default=""):
            mm = re.search(r'\b%s="([^"]*)"' % name, tag.group(1)) if tag else None
            return _unesc(mm.group(1)) if mm else default
        s.schema, s.lastchange = attr(root, "Version", s.schema), attr(root, "LastChange")
        s.info = {k: attr(info, k) for k in INFO}
        s.loadini = attr(stat, "LoadInstallIni", "1")
        s.bmsvars = bms.group(1) if bms else ""
        extras = header_extras(text)
        if extras and root and "<ACTIONS>" in text:
            s.header_raw = text[root.start():text.find("<ACTIONS>") + 9]
            s.notes[-1] = ("script header has elements the plan does not model (" + ", ".join(extras)
                           + "): kept verbatim in the plan field 'Header', a rebuilt file keeps them")
            if re.search(r"<MANAGEDSOFTWAREWRITELOCK>\s*True\s*</MANAGEDSOFTWAREWRITELOCK>", text, re.I):
                s.notes.append("VENDOR SCRIPT: write-locked script maintained by baramundi (Managed Software). "
                               "Do not change it; copy the logic into an own script instead")
    body_start = m.end() if m else (text.find("<ACTIONS>") + 9 if "<ACTIONS>" in text else 0)
    pos, framing_ok = body_start, bool(m)
    for am in ACTION_RE.finditer(text, body_start):
        if text[pos:am.start()] != "":
            framing_ok = False
        s.actions.append(parse_action(am.group(0)))
        pos = am.end()
        if text.startswith(NL, pos):
            pos += 2
        else:
            framing_ok = False
    if text[pos:] != TAIL:
        framing_ok = False
    if m and not framing_ok:
        s.notes.append("line breaks between actions are not in Studio form (CRLF): a rebuilt file gets CRLF")
    return s


# --------------------------------------------------------------------------- model -> plan

def _one_line(v):
    return v != "" and "\n" not in v and v == v.strip(" \t") and not CTRL_RE.search(v)


def _field_lines(name, value, ind, exact=False):
    """Plan lines for one field value (value already carries names where wanted)."""
    if value == "" and not exact:
        return [f"{ind}{name}:"]
    if _one_line(value) and not exact:
        return [f"{ind}{name}: {value}"]
    if exact or CTRL_RE.search(value) or "\r" in value:
        return [f"{ind}{name}:= {json.dumps(value)}"]
    return [f"{ind}{name}:"] + [f"{ind}  |" + (" " + ln if ln else "") for ln in value.split("\n")]


def _plan_value(sp, field, raw, ind, name=None):
    text = decode_value(sp.rule(field), raw)
    if text is None:
        return _field_lines(name or field, raw, ind, exact=True)
    if text != raw and not _one_line(text):
        return _field_lines(name or field, raw, ind, exact=True)
    return _field_lines(name or field, text, ind)


def cond_text(c):
    """One-line form 'op1 OP op2' if it reads back identically, else None."""
    if not (c["op1"] == "" or _one_line(c["op1"])) or not (c["op2"] == "" or _one_line(c["op2"])):
        return None
    text = " ".join(x for x in (c["op1"], c["op"], c["op2"]) if x != "")
    return text if parse_cond(text) == (c["op1"], c["op"], c["op2"]) else None


def parse_cond(text):
    m = re.match(r"^(?:(.*?) )?(%s)(?: (.*))?$" % "|".join(re.escape(o) for o in operators()), text)
    if not m:
        return None
    return ((m.group(1) or "").strip(WS), m.group(2), (m.group(3) or "").strip(WS))


def action_lines(a, depth):
    """Plan lines of a structured action at the given nesting depth."""
    sp = spec(a.type)
    ind = "    " * depth
    fi = ind + "  "
    head, body, done = a.type, [], set()
    if a.type == "Conditional" and a.cond is not None and cond_text(a.cond) is not None:
        head += " " + cond_text(a.cond)
        done.update(["op1", "op", "op2"])
    elif len(sp.inline) == 2:
        k, v = a.vals[sp.inline[0]], a.vals[sp.inline[1]]
        if re.fullmatch(r"[^ \t\n=]+", k):
            head += f" {k}"
            done.add(sp.inline[0])
            if v == "" or _one_line(v):
                head += " =" + (" " + v if v else "")
                done.add(sp.inline[1])
    elif len(sp.inline) == 1:
        v = decode_value(sp.rule(sp.inline[0]), a.vals[sp.inline[0]])
        if v is not None and _one_line(v):
            head += " " + v
            done.add(sp.inline[0])
    for e in sp.top:
        if e == "Properties":
            for k in sorted(a.props):
                body += _field_lines(k, a.props[k], fi)
        elif sp.children[e]:
            for c in sp.children[e]:
                for v in a.vals.get(c, []):
                    body += _field_lines(c, v, fi)
        else:
            if e not in done and a.vals[e] != sp.default(e):
                body += _plan_value(sp, e, a.vals[e], fi)
            for n in sp.el_attrs.get(e, []):
                if a.vals[n] != sp.default(n):
                    body += _plan_value(sp, n, a.vals[n], fi)
    if a.cond is not None:
        if "op1" not in done:
            one = cond_text(a.cond)
            if one is not None and a.type != "Conditional":
                body += [f"{fi}condition: {one}"]
            else:
                for k in ("op1", "op", "op2"):
                    body += _field_lines(k, a.cond[k], fi)
        if a.cond["options"] != (sp.default("options") or "1"):
            body += _plan_value(spec("Conditional"), "options", a.cond["options"], fi)
    for f in FLAGS:
        if a.flags[f] != sp.flag_defaults.get(f, "0"):
            body += [f"{fi}{f}: {a.flags[f]}"]
    if a.level != depth:
        body += [f"{fi}level: {a.level}"]
    return [ind + head] + body


def raw_lines(a, depth):
    ind = "    " * depth
    if CTRL_RE.search(a.raw.replace(NL, "")) or re.search(r"(?<!\r)\n", a.raw):
        return [ind + "Raw"] + _field_lines("XML", a.raw, ind + "  ", exact=True)  # bytes as they are
    return [ind + "Raw"] + _field_lines("XML", a.raw.replace(NL, "\n"), ind + "  ")


def to_plan(s, normalize=False):
    """Script (from load_bds) -> (plan text, notes). Without normalize every action that the
    generator cannot reproduce byte-identically is kept verbatim as Raw."""
    notes = list(s.notes)
    out = [PLAN_MARK, "Script"]
    for k in INFO:
        if s.info[k] != "":
            out += _field_lines(k, s.info[k], "  ")
    out += _field_lines("LastChange", s.lastchange, "  ")
    if s.schema != SCHEMA["schema"]:
        out += _field_lines("Schema", s.schema, "  ")
    if s.loadini != "1":
        out += _field_lines("LoadInstallIni", s.loadini, "  ")
    if s.bmsvars != "":
        out += _field_lines("BMSVars", s.bmsvars.replace(NL, "\n"), "  ")
    if s.hideprogress != "" and s.header_raw is None:
        out += _field_lines("HideProgress", s.hideprogress, "  ")
    if s.header_raw is not None:
        out += _field_lines("Header", s.header_raw.replace(NL, "\n"), "  ")
    out.append("")
    depth, kept, changed = -1, [], []
    for n, a in enumerate(s.actions, 1):
        depth = min(a.level, depth + 1)
        kind = classify(a)
        lines = None
        a.kind = kind
        if kind == "exact" or (kind == "same" and normalize):
            b = Action(a.type, a.level)
            b.flags, b.vals, b.props, b.cond = a.flags, a.vals, a.props, a.cond
            lines = action_lines(b, depth)
            try:  # the plan lines must read back to the very same XML
                back = parse_plan("\n".join([PLAN_MARK] + [ln[4 * depth:] for ln in lines])).actions[0]
                back.level = a.level
                if ser_action(back) != _rebuild(a):
                    lines = None
            except PlanError:
                lines = None
        if lines is None:
            lines = raw_lines(a, depth)
            kept.append((n, a))
        elif kind == "same":
            changed.append(n)
        out += lines
    if kept:
        other = [n for n, a in kept if a.kind == "same"]
        why = sorted({i for _, a in kept for i in a.issues})
        if any(a.kind == "raw" and not a.issues for _, a in kept):
            why.append("elements in another order or form than the Studio writes")
        notes.append(f"{len(kept)} action(s) kept verbatim as Raw: " + ", ".join(str(n) for n, _ in kept))
        notes += [f"  reason: {w}" for w in why]
        if other:
            notes.append(f"  {len(other)} of them only differ in layout from what the Studio writes; "
                         "'plan --normalize' turns them into editable fields (their layout then becomes the Studio's)")
    if changed:
        notes.append(f"{len(changed)} action(s) normalised to the Studio layout: " + ", ".join(map(str, changed)))
    return "\n".join(out) + "\n", notes


# --------------------------------------------------------------------------- plan -> model

FIELD_RE = re.compile(r"^([A-Za-z_]\w*):(=|<)?(?:[ \t]+(.*))?$")
BAR_RE = re.compile(r"^[ \t]*\|(.*)$")


def _indent(line):
    return len(line) - len(line.lstrip(" \t")) + 3 * line[:len(line) - len(line.lstrip(" \t"))].count("\t")


def _tokenize(text, errors):
    """Plan text -> list of records {type, rest, indent, line, fields: [(name, op, value, line)]}."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[0].startswith("\ufeff"):
        lines[0] = lines[0][1:]
    recs, cur, i, marked = [], None, 0, False
    type_names = set(SCHEMA["types"]) | {"Script", "Raw"}
    while i < len(lines):
        line, no = lines[i], i + 1
        i += 1
        s = line.strip(WS)
        if not s or s.startswith("#"):
            continue
        if not marked:
            marked = True
            if s == PLAN_MARK:
                continue
            errors.append(f"line {no}: a plan starts with the line '{PLAN_MARK}'")
        if BAR_RE.match(line):
            errors.append(f"line {no}: '|' line without a field before it (write 'FIELD:' on its own line first)")
            continue
        fm = FIELD_RE.match(s)
        first = re.split(r"[ \t]", s, 1)[0]
        if fm and first.rstrip(":") in type_names and (cur is None or _indent(line) <= cur["indent"]):
            errors.append(f"line {no}: an action line has no colon: write '{fm.group(1)} {fm.group(3) or ''}'".rstrip()
                          + f" (with a colon '{fm.group(1)}:' would be a field)")
            continue
        if fm:
            name, op, value = fm.group(1), fm.group(2), fm.group(3) or ""
            if cur is None or _indent(line) <= cur["indent"]:
                errors.append(f"line {no}: field '{name}' must be indented under its action")
                continue
            if op == "=":
                try:
                    value = json.loads(value)
                    if not isinstance(value, str):
                        raise ValueError
                except ValueError:
                    errors.append(f"line {no}: '{name}:=' needs a JSON string in double quotes")
                    continue
            elif op == "<":
                cur["fields"].append((name, "<", value.strip(WS), no))
                continue
            elif value == "":
                block, j, pending = [], i, 0
                while j < len(lines):
                    bm = BAR_RE.match(lines[j])
                    if bm:
                        block += [""] * pending
                        pending = 0
                        c = bm.group(1)
                        block.append(c[1:] if c.startswith(" ") else c)
                    elif lines[j].strip(WS) == "":
                        pending += 1
                    else:
                        break
                    j += 1
                if block:
                    value, i = "\n".join(block), j - pending
            else:
                value = value.strip(" \t")
            cur["fields"].append((name, op or ":", value, no))
            continue
        if first not in type_names:
            hint = ""
            if ":" in first:
                hint = " (a field is written 'NAME: value' with a space after the colon)"
            elif cur is not None and _indent(line) > cur["indent"]:
                hint = " (multi-line values need '|' in front of every line; unknown building blocks go into a Raw action)"
            errors.append(f"line {no}: '{first}' is not an action type{hint}; list the types with: bds_tool.py fields")
            continue
        cur = {"type": first, "rest": s[len(first):].strip(WS), "indent": _indent(line), "line": no, "fields": []}
        recs.append(cur)
    if not marked:
        errors.append(f"the plan is empty; it starts with the line '{PLAN_MARK}'")
    return recs


def _build_action(rec, depth, errors, base_dir):
    a = Action(rec["type"], depth)
    a.line = rec["line"]
    where = f"line {rec['line']} ({rec['type']})"

    def err(msg, line=None):
        errors.append((f"line {line} ({rec['type']})" if line else where) + ": " + msg)

    def content(name, op, value, line):
        if op != "<":
            return value
        path = value if os.path.isabs(value) else os.path.join(base_dir or ".", value)
        try:
            with open(path, encoding="utf-8-sig") as f:
                return f.read().replace("\r\n", "\n")
        except (OSError, UnicodeDecodeError) as e:
            why = "not UTF-8" if isinstance(e, UnicodeDecodeError) else (e.strerror or "not readable")
            err(f"{name}:< cannot read '{value}' ({why}); the path is relative to the plan file", line)
            return ""

    if rec["type"] == "Raw":
        xml = [content(*f) for f in rec["fields"] if f[0] == "XML"]
        if len(xml) != 1 or len(rec["fields"]) != 1 or rec["rest"]:
            err("a Raw action has exactly one field 'XML:' with the complete <ACTION>...</ACTION> text")
            return a
        a.raw = xml[0] if rec["fields"][0][1] == "=" else xml[0].replace("\n", NL)  # ':=' = exact bytes
        lv = re.search(r'\blevel="(\d+)"', a.raw[:a.raw.find(">") + 1])
        a.level = int(lv.group(1)) if lv else depth
        a.type = (re.search(r'\btype="([^"]*)"', a.raw[:a.raw.find(">") + 1]) or [None, "Raw"])[1]
        if not re.match(r"<ACTION\b", a.raw) or not a.raw.endswith("</ACTION>"):
            err("XML must start with <ACTION and end with </ACTION>")
        return a

    sp = spec(rec["type"])
    a.flags = dict(sp.flag_defaults)
    given, exact, cond, level = {}, set(), {}, None
    known = set(sp.leafs) | set(sp.multi) | set(sp.attr_names)
    for name, op, value, line in rec["fields"]:
        value = content(name, op, value, line)
        if name in sp.multi:
            given.setdefault(name, []).append(value)
            continue
        if name in given or name in cond or (name == "level" and level is not None):
            err(f"field '{name}' is given twice", line)
            continue
        if name in FLAGS:
            if value not in ("0", "1"):
                hint = f" (the element is '{name.upper()}')" if name.upper() in known else ""
                err(f"{name} must be 0 or 1{hint}", line)
            else:
                a.flags[name] = value
            given[name] = value
        elif name == "level":
            if not value.isdigit():
                err("level must be a number", line)
            else:
                level = int(value)
        elif name in ("op1", "op", "op2", "options"):
            cond[name] = (value, op, line)
        elif name == "condition":
            c = parse_cond(value)
            if c is None:
                err("condition must be 'operand1 OPERATOR operand2', operators: " + " ".join(SCHEMA["operators"]), line)
            else:
                cond.update({k: (v, ":", line) for k, v in zip(("op1", "op", "op2"), c)})
        elif name in known:
            given[name] = value
            if op == "=":
                exact.add(name)
        elif sp.has_props:
            a.props[name] = value
        else:
            near = [k for k in sorted(known) if k.lower() == name.lower()] or difflib.get_close_matches(name, sorted(known), 1)
            err(f"unknown field '{name}'" + (f", did you mean '{near[0]}'?" if near else "")
                + f" Fields: {', '.join(sp.leafs + sp.multi + sp.attr_names) or 'none'}", line)
    # one-line form
    rest = rec["rest"]
    if rest:
        if rec["type"] == "Conditional":
            c = parse_cond(rest)
            if c is None:
                err("write 'Conditional operand1 OPERATOR operand2', operators: " + " ".join(SCHEMA["operators"]))
            elif any(k in cond for k in ("op1", "op", "op2")):
                err("condition given twice (on the action line and as fields)")
            else:
                cond.update({k: (v, ":", rec["line"]) for k, v in zip(("op1", "op", "op2"), c)})
        elif len(sp.inline) == 2:
            m = re.match(r"^([^ \t=]+)(?:[ \t]*=(?:[ \t](.*))?)?$", rest)
            if not m:
                err(f"write '{rec['type']} {sp.inline[0]} = {sp.inline[1]}' or give the fields below the action")
            elif sp.inline[0] in given or (sp.inline[1] in given and "=" in rest):
                err(f"{sp.inline[0]}/{sp.inline[1]} given twice (on the action line and as fields)")
            else:
                given[sp.inline[0]] = m.group(1)
                if "=" in rest[len(m.group(1)):]:
                    given[sp.inline[1]] = (m.group(2) or "").strip(WS)
        elif len(sp.inline) == 1:
            if sp.inline[0] in given:
                err(f"{sp.inline[0]} given twice (on the action line and as a field)")
            else:
                given[sp.inline[0]] = rest
        else:
            err(f"text after the type is not allowed for {rec['type']}; give the fields below it, one 'NAME: value' per line")
    # values: names -> numbers, defaults
    missing = []
    for e in sp.leafs + sp.attr_names:
        if e in given:
            if e in exact:
                a.vals[e] = given[e]
                continue
            v, problem = encode_value(sp.rule(e), given[e])
            if problem:
                err(f"{e}: {problem}")
                v = ""
            a.vals[e] = v
        elif sp.default(e) is not None:
            a.vals[e] = sp.default(e)
        else:
            missing.append(e)
            a.vals[e] = ""
    for e in sp.multi:
        a.vals[e] = given.get(e, [])
    if missing:
        err("field(s) missing: " + ", ".join(missing) + f" (see: bds_tool.py fields {rec['type']})")
    if sp.has_props and not missing:
        known_p = sp.known_params(a.vals)
        key = f"{sp.props['key']}={sp.props_key(a.vals)}"
        bad = [p for p in a.props if p not in (sp.all_params() if known_p is None else known_p)]
        if bad:
            err(f"unknown field or parameter {', '.join(bad)}" + (f" for {key}" if known_p is not None else "")
                + f". Parameters: {', '.join(sp.all_params() if known_p is None else known_p)}; fields: {', '.join(sp.leafs)}")
        need = [p for p in sp.props["always"].get(sp.props_key(a.vals), []) if p not in a.props]
        if need:
            err(f"parameter(s) missing for {key}: {', '.join(need)} (an empty value is written 'Name:')")
    # condition
    if cond:
        got = {k: v[0] for k, v in cond.items()}
        if not all(k in got for k in ("op1", "op", "op2")):
            err("a condition needs op1, op and op2 (or one line 'condition: operand1 OPERATOR operand2')")
        elif got["op"] not in SCHEMA["operators"]:
            err(f"operator '{got['op']}' unknown, operators: " + " ".join(SCHEMA["operators"]))
        else:
            options = spec("Conditional").default("options") or "1"
            if "options" in got:
                if cond["options"][1] == "=":
                    options = got["options"]
                else:
                    options, problem = encode_value(spec("Conditional").rule("options"), got["options"])
                    if problem:
                        err(f"options: {problem}")
                        options = "0"
            a.cond = {"op1": got["op1"], "op": got["op"], "op2": got["op2"], "options": options}
            if any("\n" in a.cond[k] for k in COND_KEYS):
                err("line breaks are not possible in a condition")
    elif rec["type"] == "Conditional" and not rest:
        err("a Conditional needs its condition: 'Conditional operand1 OPERATOR operand2'")
    if level is not None:
        a.level = level
    return a


def parse_plan(text, base_dir=None):
    """Plan text -> Script. Raises PlanError with every problem found."""
    if SCHEMA is None:
        raise PlanError(["bds_schema.json not found next to bds_gen.py"])
    errors = []
    recs = _tokenize(text, errors)
    s = Script()
    stack = []
    for n, rec in enumerate(recs):
        if rec["type"] == "Script":
            if n != 0 or rec["rest"]:
                errors.append(f"line {rec['line']}: 'Script' stands once, on its own line, before the first action")
            for name, op, value, line in rec["fields"]:
                if name not in SCRIPT_FIELDS:
                    errors.append(f"line {line}: unknown Script field '{name}', known: {', '.join(SCRIPT_FIELDS)}")
                elif op == "<":
                    errors.append(f"line {line}: ':<' is not possible in the Script block")
                elif "\n" in value and name not in ("BMSVars", "Header"):
                    errors.append(f"line {line}: {name} must be a single line")
                elif name in INFO:
                    s.info[name] = value
                elif name == "Header":
                    v = value.replace("\n", NL)
                    if not (v.startswith("<baramundiDeployScript") and v.rstrip().endswith("<ACTIONS>")):
                        errors.append(f"line {line}: Header must run from <baramundiDeployScript ...> to <ACTIONS>")
                    s.header_raw = v.rstrip() if v.rstrip().endswith("<ACTIONS>") else v
                else:
                    setattr(s, {"LastChange": "lastchange", "Schema": "schema", "LoadInstallIni": "loadini",
                                "BMSVars": "bmsvars", "HideProgress": "hideprogress"}[name], value.replace("\n", NL) if name == "BMSVars" else value)
            continue
        while stack and stack[-1] >= rec["indent"]:
            stack.pop()
        a = _build_action(rec, len(stack), errors, base_dir)
        stack.append(rec["indent"])
        s.actions.append(a)
    if s.lastchange and not re.fullmatch(r"\d\d\.\d\d\.\d{4} \d\d:\d\d:\d\d", s.lastchange):
        errors.append(f"LastChange '{s.lastchange}' must look like 08.12.2026 19:30:57 (or leave it out)")
    if errors:
        def line_no(e):
            m = re.match(r"line (\d+)", e)
            return int(m.group(1)) if m else 0
        raise PlanError(sorted(errors, key=line_no))
    return s


def build(plan_text, base_dir=None, keep_lastchange=False):
    """Plan text -> (bytes of the .bds, notes). Raises PlanError."""
    s = parse_plan(plan_text, base_dir)
    if not keep_lastchange or not s.lastchange:
        s.lastchange = os.environ.get("BDS_NOW") or datetime.datetime.now().strftime(TS_FORMAT)  # BDS_NOW: self-test
    text = ser_script(s)
    bad = sorted({c for c in text if ord(c) > 255})
    if bad:
        errors = []
        for n, a in enumerate(s.actions, 1):
            hit = sorted({c for c in ser_action(a) if ord(c) > 255})
            if hit:
                errors.append(f"line {a.line} ({a.type}, action {n}): not representable in ISO-8859-1: "
                              + " ".join(f"{c!r} (U+{ord(c):04X})" for c in hit))
        errors = errors or ["Script block: characters not representable in ISO-8859-1: " + " ".join(repr(c) for c in bad)]
        errors[-1] += ". Replace such characters (e.g. '–' with '-', '„“' with '\"', '€' with 'EUR')"
        raise PlanError(errors)
    flat = [f"Script {k}" for k in INFO if re.search(r"[\t\r\n]", s.info[k])]
    for n, a in enumerate(s.actions, 1):
        if a.raw is None:
            in_attr = [(k, a.cond[k]) for k in COND_KEYS] if a.cond else []
            in_attr += [(k, a.vals[k]) for k in spec(a.type).attr_names]
            flat += [f"line {a.line} ({a.type}, action {n}): {k}" for k, v in in_attr if re.search(r"[\t\r\n]", v)]
    if flat:
        raise PlanError([f"{w} must not contain a tab or line break (it is stored as an XML attribute)" for w in flat])
    return text.encode("iso-8859-1"), assumption_notes(s)


def assumption_notes(s):
    """Notes on option names and forms whose meaning is not confirmed by a Studio export or test."""
    notes, seen = [], set()
    for n, a in enumerate(s.actions, 1):
        if a.raw is not None:
            continue
        sp = spec(a.type)
        for e in sp.leafs + sp.attr_names:
            rule = sp.rule(e)
            if "bits" in rule or "enum" in rule:
                continue  # the checker reports these per action
            for name, status in name_status(rule, a.vals[e]):
                if (a.type, e, name) not in seen:
                    seen.add((a.type, e, name))
                    notes.append(f"{a.type} {e} '{name}' is an {status}, verify in the Studio (first used in action {n})")
    return notes


# --------------------------------------------------------------------------- explain

def _short(v, width=70):
    lines = v.split("\n")
    first = lines[0] if len(lines[0]) <= width else lines[0][:width - 1] + "…"
    more = len(lines) - (1 if lines[-1] == "" and len(lines) > 1 else 0)
    return first + (f" … ({more} lines)" if more > 1 else "")


def _shown(sp, field, raw):
    rule = sp.rule(field)
    text = decode_value(rule, raw)
    if text is None or text == raw:
        return _short(raw)
    doubt = {n for n, _ in name_status(rule, raw)}
    return ", ".join(w + "?" if w in doubt else w for w in text.split(", "))


def explain_action(a):
    """One line in Studio terms for an action from load_bds or parse_plan."""
    if not known_type(a.type) or (a.raw is not None and not a.vals and not a.cond and spec(a.type).top):
        t = a.type or "?"
        return f"{t}: not readable by the generator (kept as Raw)" + (f" - {a.issues[0]}" if a.issues else "")
    sp = spec(a.type)
    parts, done, head = [], set(), ""
    if a.type == "Conditional" and a.cond is not None:
        head = f"if {a.cond['op1']} {a.cond['op']} {a.cond['op2']}"
    elif len(sp.inline) == 2 and all(k in a.vals for k in sp.inline):
        head = f"{a.vals[sp.inline[0]]} = {_short(a.vals[sp.inline[1]])}"
        done.update(sp.inline)
    elif len(sp.inline) == 1 and sp.inline[0] in a.vals:
        head = _shown(sp, sp.inline[0], a.vals[sp.inline[0]])
        done.add(sp.inline[0])
    for e in sp.top:
        if e == "Properties":
            parts += [f"{k}={_short(a.props[k])}" for k in sorted(a.props)]
        elif sp.children[e]:
            for c in sp.children[e]:
                vals = a.vals.get(c, [])
                if vals:
                    parts.append(f"{c}=[" + " | ".join(_short(v, 30) for v in vals) + "]")
        else:
            if e in a.vals and e not in done and a.vals[e] != sp.default(e):
                parts.append(f"{e}={_shown(sp, e, a.vals[e])}")
            for n in sp.el_attrs.get(e, []):
                if n in a.vals and a.vals[n] != sp.default(n):
                    parts.append(f"{n}={a.vals[n]}")
    marks = []
    if a.cond is not None:
        opt = _shown(spec("Conditional"), "options", a.cond["options"])
        if a.type == "Conditional":
            head += f" ({opt})" if opt != "0" else " (not case-sensitive)"
        else:
            marks.append(f"only if {a.cond['op1']} {a.cond['op']} {a.cond['op2']} ({opt})")
    for f, word in (("ignore_error", "ignore error"), ("breakpoint", "breakpoint"), ("is_included", "included")):
        if a.flags.get(f) == "1":
            marks.append(word)
    if a.flags.get("logging_enabled") == "0":
        marks.append("logging off")
    if a.flags.get("comment") != sp.flag_defaults.get("comment", "0"):
        marks.append("commented out, does not run" if a.flags.get("comment") == "1" else "comment flag " + a.flags.get("comment", "?"))
    if a.issues:
        marks.append("not in Studio form")
    text = f"{sp.label}: " + "; ".join(x for x in [head] + parts if x)
    return text.rstrip(": ").rstrip() + ("" if not marks else "  [" + "; ".join(marks) + "]")


def explain(s, path):
    """Numbered outline; the numbers are the 'Action N' of bds_tool.py check."""
    info = ", ".join(f"{k} \"{s.info[k]}\"" for k in INFO if s.info[k])
    out = [f"== {path}",
           f"   Script: {info or 'no name'}; schema {s.schema}; last change {s.lastchange or '?'}; {len(s.actions)} actions"]
    w = len(str(len(s.actions)))
    for n, a in enumerate(s.actions, 1):
        out.append(f"   {n:>{w}}  " + "    " * a.level + explain_action(a))
    if any("?" in ln for ln in out[2:]):
        out.append("   (name? = meaning is an assumption, verify in the Studio)")
    return out


# --------------------------------------------------------------------------- diff

def _flat(a):
    """All settings of an action as {name: value} for a field-by-field comparison."""
    d = {"type": a.type, "level": str(a.level)}
    d.update({f: v for f, v in a.flags.items()})
    for k, v in a.vals.items():
        d[k] = "\n".join(f"[{i}] {x}" for i, x in enumerate(v, 1)) if isinstance(v, list) else v
    d.update({f"{k} (parameter)" if k in d else k: v for k, v in a.props.items()})
    if a.cond is not None:
        d.update({"condition " + k: v for k, v in a.cond.items()})
    return d


def _field_diff(a, b):
    out = []
    da, db = _flat(a), _flat(b)
    if not known_type(a.type) or a.type != b.type or (not a.vals and not b.vals and a.raw != b.raw and not a.cond):
        return None
    sp = spec(a.type)
    for k in list(da) + [k for k in db if k not in da]:
        x, y = da.get(k), db.get(k)
        if x == y:
            continue
        if x is not None and y is not None and ("\n" in x or "\n" in y):
            lines = list(difflib.unified_diff(x.split("\n"), y.split("\n"), "before", "after", n=1, lineterm=""))[2:]
            out.append(f"{k}: {sum(1 for ln in lines if ln.startswith('-'))} line(s) removed, "
                       f"{sum(1 for ln in lines if ln.startswith('+'))} added")
            out += ["    " + ln for ln in lines[:40]] + (["    …"] if len(lines) > 40 else [])
        else:
            def show(v):
                if v is None:
                    return "(not set)"
                t = decode_value(sp.rule(k), v) if k in sp.leafs + sp.attr_names else v
                return '"' + _short(v if t is None else t, 60) + '"'
            out.append(f"{k}: {show(x)} -> {show(y)}")
    return out


def diff(old, new, old_path, new_path):
    """Action-by-action comparison of two loaded scripts -> lines."""
    out = [f"== diff {old_path} -> {new_path}"]
    for k in INFO:
        if old.info[k] != new.info[k]:
            out.append(f'   Script {k}: "{old.info[k]}" -> "{new.info[k]}"')
    for label, x, y in (("schema", old.schema, new.schema), ("LoadInstallIni", old.loadini, new.loadini),
                        ("BMSVars", old.bmsvars, new.bmsvars)):
        if x != y:
            out.append(f'   Script {label}: "{x}" -> "{y}"')
    A, B = [a.raw for a in old.actions], [a.raw for a in new.actions]
    changed = added = removed = same = 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if tag == "equal":
            same += i2 - i1
            continue
        pairs = min(i2 - i1, j2 - j1) if tag == "replace" else 0
        for k in range(pairs):
            a, b = old.actions[i1 + k], new.actions[j1 + k]
            fd = _field_diff(a, b)
            if fd is None:
                out.append(f"   - action {i1 + k + 1} removed: {explain_action(a)}")
                out.append(f"   + action {j1 + k + 1} added:   {explain_action(b)}")
                removed, added = removed + 1, added + 1
            else:
                changed += 1
                num = f"{i1 + k + 1}" if i1 == j1 else f"{i1 + k + 1} (now {j1 + k + 1})"
                out.append(f"   ~ action {num} changed: {explain_action(b)}")
                out += [f"       {ln}" for ln in (fd or ["layout only (same content, other line breaks or escaping)"])]
        for i in range(i1 + pairs, i2):
            removed += 1
            out.append(f"   - action {i + 1} removed: {explain_action(old.actions[i])}")
        for j in range(j1 + pairs, j2):
            added += 1
            out.append(f"   + action {j + 1} added:   {explain_action(new.actions[j])}")
    out.append(f"   -> {changed} changed, {added} added, {removed} removed, {same} unchanged (byte-identical)")
    return out


# --------------------------------------------------------------------------- fields (lookup)

def fields(type_=None):
    """What a plan can say: all types, or the fields of one type."""
    types = SCHEMA["types"]
    out = []
    if not type_:
        section = None
        for t, d in types.items():
            if d["section"] != section:
                section = d["section"]
                out.append(f"{section}:")
            sp = spec(t)
            one = (" " + " = ".join(sp.inline)) if sp.inline else (" operand1 OPERATOR operand2" if t == "Conditional" else "")
            out.append(f"  {t + one:<40} {sp.label}")
        out.append("Details of one type: bds_tool.py fields TYPE")
        return out
    match = [t for t in types if t.lower() == type_.lower()]
    if not match:
        near = difflib.get_close_matches(type_, list(types), 3)
        return [f"unknown type '{type_}'" + (f", did you mean {', '.join(near)}?" if near else "")]
    sp = spec(match[0])
    out.append(f"{sp.name} ({sp.label}), section {sp.section}")

    def describe(e):
        rule = sp.rule(e)
        d = sp.default(e)
        if d is None:
            need = "required"
        else:
            need = "default " + (decode_value(rule, d) or d or '""' if d != "" else "empty")
        names, status = rule.get("names") or {}, rule.get("name_status") or {}
        if names:
            kind = "options (combine with ', ')" if rule.get("name_kind") == "bits" else "one of"
            vals = _name_list({v: n + ("?" if status.get(v, "confirmed") != "confirmed" else "") for v, n in names.items()})
            vals = re.sub(r"\?( \(\d+\))", r"\1?", vals)
            extra = f"{kind}: {vals}"
            if rule.get("aliases"):
                extra += "; short: " + ", ".join(rule["aliases"])
        elif "fixed" in rule:
            extra = f"always {rule['fixed']}"
        else:
            extra = rule.get("note", "") or rule.get("enum_note", "")
        return f"  {e:<24} {need:<24} {extra}".rstrip()
    for e in sp.top:
        if e == "Properties":
            continue
        if sp.children[e]:
            out += [f"  {c:<24} one line per entry" for c in sp.children[e]]
        else:
            out.append(describe(e))
            out += [describe(n) for n in sp.el_attrs.get(e, [])]
    if sp.props:
        out.append(f"  parameters, one line each, depending on {sp.props['key']}:")
        keys = sp.props["key"].split("+")
        for k, ps in sp.props["params"].items():
            shown = "+".join(decode_value(sp.rule(e), v) or v for e, v in zip(keys, k.split("+")))
            ran = sp.props.get("run_confirmed", {}).get(k)
            out.append(f"    {sp.props['key']}={shown}: {', '.join(ps)}" + (f"   (no export; ran in the Studio, {ran})" if ran else ""))
        if len(keys) > 1:
            out.append("    other combinations have no Studio export yet: any of the parameters above is accepted")
    if sp.name == "Conditional":
        r = sp.rule("options")
        out.append("  on the action line: operand1 OPERATOR operand2; operators: " + " ".join(SCHEMA["operators"]))
        out.append("  options                  default " + (decode_value(r, sp.default("options") or "1") or "1")
                   + "       options: " + ", ".join(f"{n} ({v})" for v, n in (r.get("names") or {}).items()) + "; 0 = none")
    if sp.inline:
        out.append(f"  one-line form: {sp.name} " + " = ".join(sp.inline))
    out.append("  every action: ignore_error, logging_enabled, breakpoint, comment, is_included (0/1); level = indentation")
    if any("?" in ln for ln in out):
        out.append("  (name? = meaning is an assumption, verify in the Studio)")
    return out
