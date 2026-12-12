#!/usr/bin/python3
"""bDS tool: builds, checks and explains baramundi Deploy Scripts.

  python bds_tool.py --version
  python bds_tool.py new     NAME.bdsplan --title T --description D [--description "second line"]
                             [--recipe R] [--set "Name=value"] [--version 1.0] [--schema 2620] ...
                                                       start a plan from the standard template or a recipe
  python bds_tool.py new     STEP.ps1 --title T --description D --why "reason" [--var ps=BdsVar] [--exit "2=meaning"] ...
                                                       PowerShell skeleton (header box, log, trap -> exit 99)
  python bds_tool.py new     --recipes [NAME]          list the recipes, or describe one
  python bds_tool.py build   PLAN.bdsplan TARGET.bds [--keep-lastchange] [--schema 2420|2620] [--no-backup]
                                                       plan -> .bds (the normal way to write a script)
  python bds_tool.py plan    FILE.bds [PLAN.bdsplan] [--normalize]
                                                       .bds -> plan, to change an existing script
  python bds_tool.py explain FILE [...]                numbered outline (.bds or plan)
  python bds_tool.py diff    OLD NEW                   what changed, action by action (.bds or plan)
  python bds_tool.py fields  [TYPE]                    what a plan can say: types, fields, option names
  python bds_tool.py check   FILE.bds [...] [--as-template]  (a template: [[placeholders]] are expected)
  python bds_tool.py summary FILE                      hand-over sheet: parameters, inputs, exits, fields to fill in
  python bds_tool.py specs   SPECS.md [--script FILE.bds]
                                                       SPECS.md against its fixed template (12 sections, R/F/A numbers);
                                                       with --script also coverage, messages, embedded steps
  python bds_tool.py handover HANDOVER.md [--script FILE.bds] [--specs SPECS.md]
                                                       hand-over sheet against its fixed template (11 sections);
                                                       with --script also exits, messages, embedded steps, to-dos
  python bds_tool.py migrate OLD.bds NEW.bds --schema 2420|2620
                                                       switch the format version, everything else stays byte-identical
  python bds_tool.py box     FILE.ps1|PLAN [...]       straighten the comment boxes (#| ... |) after editing
  python bds_tool.py user    [--init [PATH]]           show the user file in use / write a new one
  python bds_tool.py open    FILE.bds DRAFT.xml        .bds -> UTF-8 XML draft (fallback without plan)
  python bds_tool.py save    DRAFT.xml TARGET.bds [--keep-lastchange]
                                                       (alias: encode)

build and save check the result and write TARGET ONLY if the check finds 0 errors; an existing
TARGET with other content is kept as TARGET.bak-<timestamp> (build --no-backup: when you rebuild your
own fresh output while fixing findings). Never write a .bds directly.
A plan names fields and options in words; the generator (bds_gen.py) adds element order, escaping,
bitmasks, the Studio's line layout, ISO-8859-1 and CRLF. Plan format: references/plan-format.md.
Structure and values come from bds_schema.json (built from Studio exports).
Standards (header, sections, placeholders; references/standards.md) is on by default; switch it
off with --no-standards, BDS_STANDARDS=off or standards = off in bds-user.ini.
Python standard library only. Exit code: 0 = no errors, 1 = errors found, 2 = wrong usage.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ATTRS = ["level", "breakpoint", "ignore_error", "comment", "is_included", "logging_enabled"]

KNOWN_TYPES = {
    # User interaction
    "ShowMsg", "UserInput",
    # Variables
    "SetVar", "EvalVar",
    # Program flow
    "Comment", "Label", "GotoLabel", "Subroutine", "CallSubroutine", "Conditional", "EndBDS", "IncludeBDS",
    # System functions
    "LaunchProcess", "TerminateProcess", "RunEmbeddedCmd", "RunEmbeddedScript", "Wait",
    "RegisterComponent", "SetDisplayMode", "SetX64Mode", "Acl", "KeyboardMouseLock",
    # File operations
    "CopyFiles", "DeleteFiles", "MoveFileOrFolder", "CreateFolder", "DeleteFolder",
    "CreateShortcut", "DeleteShortcut", "CopyFileReplaceVars", "CreateFile", "DownloadFile",
    "Unzip", "SetIniValue",
    # Registry
    "CreateRegKey", "DeleteRegKey", "SetRegValue", "DeleteRegValue",
    # Services
    "StartService", "StopService", "DeleteService",
    # User management
    "CreateUser", "DeleteUser", "CreateGroup", "DeleteGroup", "AddUserToGroup", "RemoveUserFromGroup",
    # Network
    "CreateShare", "RemoveShare", "MountShare",
}

BUILTIN_GROUPS = {"administratoren", "administrators", "benutzer", "users", "gäste", "guests",
    "remotedesktopbenutzer", "remote desktop users", "domain admins", "domänen-admins",
    "domain users", "domänen-benutzer", "enterprise admins", "organisations-admins"}

COND_OPS = {"=", "<>", ">", "<", ">=", "<=", "STARTSWITH", "ENDSWITH", "CONTAINS", "MATCHES", "DOESNOTMATCH"}
SERVICE_TYPES = {"StartService": "48", "StopService": "49", "DeleteService": "50"}
HIVES = {"2147483648", "2147483649", "2147483650", "2147483651", "2147483653"}
PS_LANGS = {"PowerShell", "PowerShell Core"}
SCRIPT_LANGS = PS_LANGS | {"VBScript", "VBScript (WSH)", "JScript", "JScript (WSH)"}

# Variables provided by baramundi itself (base name, lower case)
BUILTIN_VARS = {
    "adminuseraccount", "adminusername", "adminuserpassword", "agentoptions", "arch", "architecture", "baramundipath", "bdppath", "bdscript", "bmapath", "bmspath", "bmsversion", "bpmfolder", "cdrom", "client", "client:communicationmode", "client:displayname", "client:entraiddeviceid", "client:guid", "client:ip", "client:lastchannel", "client:mac", "clientaddress", "clientport", "company", "depot", "dip", "domain", "group", "groupdips", "guidclient", "guidjob", "installenginefile", "installtargetpath", "installuseraccount", "installusername", "installuserpassword", "job", "kitsserver", "langid", "lcid", "licence", "license", "localbmcpath", "localemsccpath", "machine", "manufacturer", "mode", "modelname", "name", "ostargetdrive", "ostype", "primaryip", "primarymac", "primaryserver", "registereduser", "responsefile", "scanresult", "script", "server", "serverhostname", "serverkey", "serverport", "software", "unattendedfile", "uniqueclientdirectory", "userinput", "userlcid", "username", "uuid",
}
DEPRECATED_VARS = {"kitsserver": "{DIP}", "depot": "{DIP}", "cdrom": None}

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bds_schema.json")
try:
    with open(SCHEMA_PATH, encoding="utf-8") as _f:
        SCHEMA = json.load(_f)
except OSError:
    SCHEMA = None
# Variable prefixes filled by baramundi at runtime (job parameters, client and job data)
RUNTIME_PREFIXES = ("jobparam.", "client.", "job.", "machine.", "bdscript.", "env.")
SPECIAL_HIVES = {"2147484162"}  # seen in third-party exports, meaning not confirmed
SECRET_RE = re.compile(r"pass|pwd|pw(?![a-z])|kennwort|geheim|secret|token|credential", re.I)
CONTAINERS = {"Conditional", "Subroutine", "Comment", "Label"}
# elements missing in files from versions before 24R2 (no error, the Studio adds them)
# values with their own, more specific rule in check_tree (schema check skips them)
HAND_CHECKED = {("UserInput", "USERINPUTDEFAULTCHOICE"), ("UserInput", "USERINPUTICON"), ("UserInput", "USERINPUTUSETIMEOUT"),
                ("ShowMsg", "FORMAT"), ("ShowMsg", "OPTIONS"), ("EndBDS", "RETURNMODESTR")}
LEGACY_OPTIONAL = {("RunEmbeddedScript", "HIDDENEXECUTION"), ("RunEmbeddedCmd", "HIDDENEXECUTION")}

VAR_RE = re.compile(r"\{([^{}\s]+)\}")
GUID_RE = re.compile(r"[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}")  # {product code} is not a variable
SCHEMA_VERSIONS = ("2420", "2620")
PLACEHOLDER_RE = re.compile(r"\[\[([A-Z][A-Za-z0-9 _.-]*)\]\]")
STD_PLACEHOLDERS = {"first name", "last name", "company", "title", "description", "date", "version"}
PS_STUB_RE = re.compile(r"\$ = '\{_\}'|<LogFolder>|<LogName>")
STANDARDS = {"on": True}  # set per run by main(): standard rules of the checker on/off
AT_VAR_RE = re.compile(r"@[A-Za-z_][A-Za-z0-9_.]*@")
# .NET format items of PowerShell's -f operator ({0}, {1,-10}, {2:yyyy-MM-dd}) are not bDS variables
FORMAT_ITEM_RE = re.compile(r"\d+(,-?\d+)?(:[^{}]*)?")
# A password typed into a command line or an embedded script (the token after it is not a switch, "*" or a variable)
PLAIN_PW_RES = [
    ("net use", re.compile(r"\bnet(?:\.exe)?[ \t]+use[ \t]+(?:[A-Za-z*]:[ \t]+)?\\\\\S+[ \t]+(?![/*{%$\"'])\S", re.I)),
    ("net use /user", re.compile(r"\bnet(?:\.exe)?[ \t]+use\b[^\r\n]*?/user:\S+[ \t]+(?![/*{%$\"'])\S", re.I)),
    ("net user", re.compile(r"\bnet(?:\.exe)?[ \t]+user[ \t]+\S+[ \t]+(?![/*{%$\"'])\S+[ \t]+/add\b", re.I)),
    ("ConvertTo-SecureString -AsPlainText", re.compile(r"ConvertTo-SecureString[ \t]+(?:-String[ \t]+)?['\"][^'\"{$\r\n]+['\"][ \t]+-AsPlainText", re.I)),
    ("schtasks /rp", re.compile(r"\bschtasks(?:\.exe)?\b[^\r\n]*?[ \t]/rp[ \t]+(?![/*{%$])\S", re.I)),
    ("cmdkey /pass", re.compile(r"\bcmdkey(?:\.exe)?\b[^\r\n]*?[ \t]/pass:(?![*{%$])\S", re.I)),
    ("PASSWORD=", re.compile(r"(?<![A-Za-z])(?:PASSWORD|PASSWD|PWD)=[\"']?(?![{%$])[^\s\"']{3,}", re.I)),
]
IMAGE_RE = re.compile(rb"(<FORMAT>3</FORMAT>\s*<CONTENT>)(.*?)(</CONTENT>)", re.S)
MOJIBAKE_RE = re.compile("[ÂÃ][\u0080-¿]")


class Report:
    def __init__(self, path):
        self.path = path
        self.items = []

    def add(self, sev, where, msg):
        self.items.append((sev, where, msg))

    def errors(self):
        return sum(1 for s, _, _ in self.items if s == "ERROR")

    def print(self):
        print(f"== {self.path}")
        if not self.items:
            print("   no findings")
        order = {"ERROR": 0, "RISK": 1, "NOTE": 2}
        for sev, where, msg in sorted(self.items, key=lambda i: order[i[0]]):
            print(f"   [{sev}] {where}: {msg}")
        f = self.errors()
        r = sum(1 for s, _, _ in self.items if s == "RISK")
        h = sum(1 for s, _, _ in self.items if s == "NOTE")
        print(f"   -> {f} errors, {r} risks, {h} notes")


def txt(el, tag):
    c = el.find(tag) if el is not None else None
    return (c.text or "") if c is not None else None


def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def check_bytes(raw, rep):
    head = raw[:200].decode("latin-1", "replace")
    m = re.search(r'encoding="([^"]+)"', head)
    if not m:
        rep.add("ERROR", "File", 'XML header without encoding (expected ISO-8859-1)')
    elif m.group(1).upper() != "ISO-8859-1":
        rep.add("ERROR", "File", f'encoding="{m.group(1)}", expected ISO-8859-1')
    if raw.startswith(b"\xef\xbb\xbf"):
        rep.add("ERROR", "File", "UTF-8 BOM at start, file must be ISO-8859-1")
    text = raw.decode("latin-1")
    outside = re.sub(r"<SCRIPT>.*?</SCRIPT>", "", text, flags=re.S)
    if MOJIBAKE_RE.search(outside):
        rep.add("ERROR", "File", "umlauts appear to be UTF-8 encoded (e.g. 'Ã¤'), file must be ISO-8859-1")
    elif MOJIBAKE_RE.search(text) or "<SCRIPT>ï»¿" in text:
        rep.add("NOTE", "File", "an embedded script contains UTF-8 bytes (imported .ps1 in the old format): keep it byte-exact, do not re-encode")
    _img = IMAGE_RE.search(raw)
    _txt = raw[:_img.start(2)] + raw[_img.end(2):] if _img else raw
    lf = _txt.count(b"\n")
    crlf = _txt.count(b"\r\n")
    if lf and crlf != lf:
        rep.add("RISK", "File", f"{lf - crlf} of {lf} line endings are not CRLF")
    img = IMAGE_RE.search(raw)
    rest = raw[:img.start(2)] + raw[img.end(2):] if img else raw
    bad = sorted({c for c in rest if c < 32 and c not in (9, 10, 13)})
    if bad:
        rep.add("ERROR", "File", f"control characters/binary data in content (bytes {bad[:8]})")
    elif img and re.search(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", img.group(2)):
        rep.add("NOTE", "File", "ShowMsg image (FORMAT 3) stored as raw bytes, as the Studio exports it: keep the file byte-exact")


VENDOR = False  # set by check_tree: script maintained by baramundi (MANAGEDSOFTWAREWRITELOCK)


USER_ENV_RE = re.compile(r"\{%(APPDATA|LOCALAPPDATA|USERPROFILE|USERNAME|HOMEPATH)%\}", re.I)


def check_user_context(actions, rep):
    """Test 7.1 (12.12.2026): a job runs as LocalSystem; HKCU and user folders are not the logged-on user's."""
    hits = []
    for n, a in enumerate(actions, 1):
        if a.get("comment") == "1":
            continue
        t = a.get("type", "?")
        data = a.find("DATA")
        if t in ("CreateRegKey", "DeleteRegKey", "SetRegValue", "DeleteRegValue", "EvalVar") and data is not None \
                and txt(data, "REGISTRY") == "2147483649":
            hits.append(f"{n} (HKCU)")
            continue
        blob = " ".join((el.text or "") + " " + " ".join(el.attrib.values()) for el in a.iter() if el.tag != "SCRIPT")
        m = USER_ENV_RE.search(blob)
        if m:
            hits.append(f"{n} ({{%{m.group(1).upper()}%}})")
    if hits:
        rep.add("NOTE", "User context", "action(s) " + ", ".join(hits[:8]) + (" ..." if len(hits) > 8 else "")
                + ": as a job the script runs as LocalSystem by default (test 7.1), so HKCU and user folders are those "
                  "of the job account, not of the logged-on user; for per-user settings write to each profile (HKU\\<SID>)")


SSA_WORDS_RE = re.compile(r"server.?side|serverseitig", re.I)
SSA_NO_DIALOG = {"ShowMsg", "UserInput", "KeyboardMouseLock", "GUIAction"}


def check_server_side(root, actions, rep):
    """Server-side action rules (baramundi help 2026 R2, references/server-side.md). Returns True when the script is one."""
    info = root.find("META/INFO")
    words = " ".join(info.attrib.values()) if info is not None else ""
    delay = [n for n, a in enumerate(actions, 1) if a.get("type") == "EndBDS" and a.get("comment") != "1"
             and "#DELAYJOB#" in (a.findtext("DATA/RETURNMESSAGE") or "")]
    if not (STANDARDS.get("ssa") or SSA_WORDS_RE.search(words) or delay):
        return False
    how = "--ssa" if STANDARDS.get("ssa") else ("#DELAYJOB#" if delay and not SSA_WORDS_RE.search(words) else "script properties")
    rep.add("NOTE", "Server-side action", f"checked as a server-side action ({how}): runs on the bMS server, paths and registry are the server's (server-side.md)")
    for n, a in enumerate(actions, 1):
        if a.get("comment") == "1":
            continue
        t = a.get("type", "?")
        where = f"Action {n} ({t})"
        if t in SSA_NO_DIALOG:
            rep.add("ERROR", where, "dialog or input in a server-side action: nobody sees it on the server, report through EndBDS and a log instead")
        elif t == "IncludeBDS":
            fn = (a.findtext("DATA/FILENAME") or "").strip()
            if not (fn.startswith("\\\\") or re.match(r"^[A-Za-z]:\\", fn) or fn.startswith("{")):
                rep.add("RISK", where, f"IncludeBDS '{fn}' is relative: a server-side action runs from a temporary copy, give an absolute path")
    jp = [n for n, a in enumerate(actions, 1) if a.get("comment") != "1"
          and "jobparam." in " ".join((el.text or "") + " " + " ".join(el.attrib.values()) for el in a.iter()).lower()]
    if jp:
        rep.add("ERROR", "Server-side action", "action(s) " + ", ".join(map(str, jp[:8])) + " use {JobParam.…}: SSA jobs have no job parameters, "
                "the value stays literal; take it from a variable of the device or its logical group ({Group.bMS.<name>})")
    for n in delay:
        a = actions[n - 1]
        if (a.findtext("DATA/RETURNMODESTR") or "").strip() != "1":
            rep.add("ERROR", f"Action {n} (EndBDS)", "#DELAYJOB# only reschedules with mode 'Beenden mit Erfolg' (RETURNMODESTR 1)")
    if delay:
        rep.add("RISK", "Server-side action", "#DELAYJOB# reschedules without limit: check at the start how often it was retried "
                "(counter file, date) and end with an error after N attempts")
    return True


def check_tree(root, rep):
    if root.tag != "baramundiDeployScript":
        rep.add("ERROR", "Root", f"root is <{root.tag}>, expected <baramundiDeployScript>")
    ver = root.get("Version")
    _meta = root.find("META")
    _vendor = _meta is not None and (_meta.findtext("MANAGEDSOFTWAREWRITELOCK") or "").strip().lower() == "true"
    global VENDOR
    VENDOR = _vendor
    if not ver:
        rep.add("ERROR", "Root", "attribute Version missing (2026 R1: 2420)")
    elif ver not in SCHEMA_VERSIONS and not _vendor:
        rep.add("NOTE", "Root", f"format version {ver}: this tool knows 2420 (24R2 to 2026 R1) and 2620 (2026 R2); "
                                "open and save the script in the Studio to bring it to the current format")
    meta = root.find("META")
    if meta is None:
        rep.add("ERROR", "Root", "<META> missing")
    vendor = meta is not None and (meta.findtext("MANAGEDSOFTWAREWRITELOCK") or "").strip().lower() == "true"
    if vendor:
        rep.add("NOTE", "Vendor", "write-locked script maintained by baramundi (Managed Software): review it, do not "
                                  "change it; the standards and the format version rules do not apply. To adapt it, "
                                  "copy the logic into an own script")
    extras = [el.tag for el in list(root) + (list(meta) if meta is not None else [])
              if el.tag not in ("META", "ACTIONS", "INFO", "STATICVARS", "MANAGEDSOFTWAREWRITELOCK", "RUNOPTIONS")]
    if extras:
        rep.add("NOTE", "Root", "header elements without reference: " + ", ".join(dict.fromkeys(extras))
                + " (kept as they are by plan/build; meaning not confirmed by a Studio test)")
    acts_el = root.find("ACTIONS")
    if acts_el is None:
        rep.add("ERROR", "Root", "<ACTIONS> missing")
        return
    actions = acts_el.findall("ACTION")

    labels, gotos, subs, calls = {}, [], {}, []
    defined, used = {}, []  # name.lower() -> original name ; (name, where)
    prev_level = -1

    for n, a in enumerate(actions, 1):
        t = a.get("type", "")
        where = f"Action {n} ({t or '?'})"
        data = a.find("DATA")

        # Header
        if not t:
            rep.add("ERROR", where, "attribute type missing")
        elif t not in KNOWN_TYPES:
            rep.add("NOTE", where, "type without reference (GUI action or new building block): review functionally only")
        for at in ATTRS:
            v = a.get(at)
            if v is None:
                rep.add("ERROR", where, f"attribute {at} missing")
            elif at == "level":
                if not v.isdigit():
                    rep.add("ERROR", where, f"level='{v}' is not a number")
            elif v not in ("0", "1"):
                rep.add("ERROR", where, f"{at}='{v}', allowed 0/1")
        lv = a.get("level", "0")
        if lv.isdigit():
            lv = int(lv)
            if lv > prev_level + 1:
                rep.add("ERROR", where, f"level jumps from {max(prev_level, 0)} to {lv} (max. +1)")
            prev_level = lv
        if a.get("breakpoint") == "1":
            rep.add("RISK", where, "breakpoint set")
        if a.get("comment") == "1" and t != "Comment":
            rep.add("NOTE", where, "the action is commented out (comment='1'): the Studio shows it grey and does not run it")
        if t == "Comment" and a.get("comment") != "1":
            rep.add("NOTE" if VENDOR else "RISK", where, "Comment action should have comment='1'")
        if data is None and t:
            rep.add("ERROR", where, "<DATA> missing")

        # Condition
        cond = a.find("CONDITION")
        if cond is not None:
            op = cond.get("op")
            if op not in COND_OPS:
                rep.add("ERROR", where, f"CONDITION op='{op}' unknown")

        # Collect variables: all texts and attributes
        for el in a.iter():
            for val in [el.text or ""] + list(el.attrib.values()):
                if AT_VAR_RE.search(val):
                    rep.add("ERROR", where, f"@Var@ syntax is not replaced: {AT_VAR_RE.search(val).group(0)} -> {{...}}")
                for v in VAR_RE.findall(val):
                    used.append((v, where))
        for tag in ("VARNAME", "PIDVARNAME"):
            name = txt(data, tag)
            if name:
                if "{" in name or "}" in name:
                    rep.add("ERROR", where, f"{tag} '{name}' with braces, give names without {{}}")
                else:
                    defined[name.lower()] = name
        if t == "UserInput" and not txt(data, "VARNAME"):
            defined["userinput"] = "UserInput"

        # Building-block rules
        if t == "Label":
            nm = (txt(data, "NAME") or "").lower()
            if nm in labels:
                rep.add("ERROR", where, f"label '{nm}' duplicated (also {labels[nm]})")
            labels[nm] = where
        elif t == "GotoLabel":
            gotos.append(((txt(data, "NAME") or "").lower(), where))
        elif t == "Subroutine":
            subs[(txt(data, "NAME") or "").lower()] = where
        elif t == "CallSubroutine":
            calls.append(((txt(data, "NAME") or "").lower(), where))
        elif t == "ShowMsg":
            fmt = txt(data, "FORMAT")
            if fmt not in ("0", "1", "2", "3"):
                rep.add("ERROR", where, f"FORMAT '{fmt}', allowed 0-3")
            opt = txt(data, "OPTIONS") or "0"
            if opt.isdigit():
                o = int(opt)
                if (o & 14) not in (0, 6, 14):
                    rep.add("ERROR", where, f"OPTIONS {o}: influence bits {o & 14}, allowed 0/6/14")
                if o & 1:
                    to = txt(data, "TIMEOUT") or "0"
                    if to.isdigit() and int(to) < 10:
                        rep.add("ERROR", where, f"TIMEOUT {to} < 10")
                elif o & 14:
                    rep.add("NOTE", where, "influence set without timeout bit 1, no effect")
        elif t == "UserInput":
            btns = data.findall("USERINPUTBUTTONS/USERINPUTBUTTONTEXT") if data is not None else []
            if not 1 <= len(btns) <= 5:
                if VENDOR and not btns:  # seen in scripts maintained by baramundi (format 2220)
                    rep.add("NOTE", where, "0 buttons (form of scripts maintained by baramundi; not for own scripts)")
                else:
                    rep.add("ERROR", where, f"{len(btns)} buttons, allowed 1-5")
            dc = txt(data, "USERINPUTDEFAULTCHOICE")
            if dc != "2":
                if not (dc or "").isdigit() or not 10000 <= int(dc) <= 10004:
                    rep.add("ERROR", where, f"USERINPUTDEFAULTCHOICE '{dc}', allowed 2 or 10000-10004")
                elif int(dc) - 10000 >= len(btns):
                    rep.add("ERROR", where, f"default choice points to button {int(dc) - 9999}, there are only {len(btns)}")
            if txt(data, "USERINPUTUSETIMEOUT") not in ("true", "false"):
                rep.add("ERROR", where, "USERINPUTUSETIMEOUT must be 'true' or 'false'")
            to = txt(data, "USERINPUTTIMEOUT") or ""
            if not to.isdigit() or not 1 <= int(to) <= 65535:
                rep.add("ERROR", where, f"USERINPUTTIMEOUT '{to}': the Studio accepts only a number from 1 to 65535 here, "
                                        "no variable (its dialog shows 0 and refuses to close)")
            if txt(data, "USERINPUTICON") not in ("16", "32", "48", "64"):
                rep.add("ERROR", where, "USERINPUTICON allowed 16/32/48/64")
        elif t == "RunEmbeddedScript":
            lang = txt(data, "SCRIPTLANGUAGE")
            if lang not in SCRIPT_LANGS:
                rep.add("ERROR", where, f"SCRIPTLANGUAGE '{lang}' unknown")
            elif lang not in PS_LANGS:
                if txt(data, "VARNAME"):
                    rep.add("RISK", where, f"VARNAME has no effect with {lang}, use PowerShell")
                if (txt(data, "RETURNCODES") or "0") != "0":
                    rep.add("RISK", where, f"RETURNCODES fixed to 0 with {lang}")
        elif t == "EndBDS":
            mode = txt(data, "RETURNMODESTR")
            if mode not in ("0", "1", "2"):
                rep.add("ERROR", where, f"RETURNMODESTR '{mode}', allowed 0/1/2")
            elif mode == "2" and not txt(data, "RETURNCODESTR"):
                rep.add("ERROR", where, "mode 'with return value' without RETURNCODESTR")
            if not txt(data, "RETURNMESSAGE"):
                rep.add("NOTE", where, "RETURNMESSAGE empty")
        elif t == "MountShare":
            d = txt(data, "DRIVE") or ""
            if not (d == "0" or (d.isdigit() and 65 <= int(d) <= 90)):
                rep.add("ERROR", where, f"DRIVE '{d}', expected 0 or ASCII 65-90")
        elif t == "RemoveShare":
            if (txt(data, "NAME") or "").startswith("\\\\"):
                rep.add("ERROR", where, "RemoveShare NAME is a UNC path: returns SUCCESS but deletes nothing, use the share name only")
        elif t == "DeleteUser":
            o = txt(data, "OPTIONS") or "0"
            if o.isdigit() and int(o) & 4:
                rep.add("RISK", where, "DeleteUser with bit 4 (delete profile) fails and keeps the account if the user never logged on")
        elif t == "DeleteGroup":
            g = (txt(data, "GROUP") or "").strip().lower()
            if g in BUILTIN_GROUPS:
                rep.add("ERROR", where, f"DeleteGroup removes the built-in group '{txt(data, 'GROUP')}'")
        elif t in ("CreateRegKey", "DeleteRegKey", "SetRegValue", "DeleteRegValue"):
            hv = txt(data, "REGISTRY")
            if hv in SPECIAL_HIVES:
                rep.add("NOTE", where, f"REGISTRY '{hv}' is not a standard hive constant (meaning not confirmed), check in the Studio")
            if (txt(data, "REGKEY") or "").upper().startswith("HKEY"):
                rep.add("ERROR", where, "give REGKEY without hive")

    for nm, where in gotos:
        if nm not in labels:
            rep.add("ERROR", where, f"label '{nm}' does not exist")
    for nm, where in calls:
        if nm not in subs:
            rep.add("ERROR", where, f"subroutine '{nm}' does not exist")

    if not check_server_side(root, actions, rep):
        check_user_context(actions, rep)
    check_schema(actions, rep)
    check_flow(actions, rep)
    check_expressions(actions, rep)
    if not STANDARDS.get("template"):
        check_placeholders(root, actions, rep)
    if STANDARDS["on"] and not vendor:
        check_standards(actions, rep)

    # Variables without definition
    reported = set()
    for v, where in used:
        base = v.split(".")[0].lower()
        if base in DEPRECATED_VARS and base not in reported:
            repl = DEPRECATED_VARS[base]
            rep.add("RISK", where, f"{{{v}}} is deprecated" + (f", use {repl}" if repl else ", must not be used in bDS files"))
        if base == "%processor_architecture%" and base not in reported:
            rep.add("RISK", where, "{%processor_architecture%} always returns x86 (32-bit process), use {Architecture}")
        if (base.startswith("%") or base in BUILTIN_VARS or base in defined or base in reported
                or FORMAT_ITEM_RE.fullmatch(v) or v.lower().startswith(RUNTIME_PREFIXES) or base.startswith("$") or GUID_RE.fullmatch(v)
                or any(v.lower().startswith(d + ".") or v.lower() == d for d in defined)):
            continue
        reported.add(base)
        similar = [defined[d] for d in defined if edit_distance(base, d) <= 2]
        if similar:
            rep.add("RISK", where, f"{{{v}}} is never set, typo? Similar: {', '.join(similar)}")
        else:
            rep.add("NOTE", where, f"{{{v}}} is not set in the script (Install.ini/bMS variable? Otherwise it stays as literal text)")


def only_visual_parents(levels_types, i):
    """True if the action at index i stands on level 0 or is indented only under Comment/Label heads (visual
    groups): then nothing decides whether it runs. levels_types is a list of (level, type) in file order."""
    cur = levels_types[i][0]
    for lv, t in reversed(levels_types[:i]):
        if cur == 0:
            break
        if lv < cur:
            if t not in ("Comment", "Label"):
                return False
            cur = lv
    return True


def check_placeholders(root, actions, rep):
    """Template leftovers: [[Name]] placeholders and stubs of the PowerShell template."""
    def scan(where, text, in_script):
        names = sorted({m.group(1) for m in PLACEHOLDER_RE.finditer(text or "")})
        sure = [n for n in names if n.lower() in STD_PLACEHOLDERS or not in_script]
        maybe = [n for n in names if n not in sure]
        if sure:
            rep.add("ERROR", where, "placeholder not filled in: " + ", ".join(f"[[{n}]]" for n in sure))
        if maybe:
            rep.add("RISK", where, "looks like a placeholder that was not filled in: " + ", ".join(f"[[{n}]]" for n in maybe))
    info = root.find("META/INFO")
    if info is not None:
        scan("Script properties", " ".join(info.attrib.values()), False)
    for n, a in enumerate(actions, 1):
        where = f"Action {n} ({a.get('type', '?')})"
        plain, script = [], []
        for el in a.iter():
            (script if el.tag == "SCRIPT" else plain).append(" ".join([el.text or ""] + list(el.attrib.values())))
        scan(where, " ".join(plain), False)
        scan(where, " ".join(script), True)
        stubs = sorted(set(PS_STUB_RE.findall(" ".join(script))))
        if stubs:
            rep.add("ERROR", where, "stub of the PowerShell template left in the script: " + ", ".join(stubs))


def check_standards(actions, rep):
    """Standards (references/standards.md): header comment, final 'End script', x64 mode only around the
    actions that need it. Off with --no-standards, BDS_STANDARDS=off or standards = off in bds-user.ini."""
    if not actions:
        return
    if actions[0].get("type") != "Comment":
        rep.add("NOTE", "Standards", "no header comment block at the start (author, version, description); "
                                       "'bds_tool.py new' writes one from the template")
    main, sub_level = [], None  # actions outside subroutine blocks
    for n, a in enumerate(actions, 1):
        lv = int(a.get("level", "0")) if a.get("level", "0").isdigit() else 0
        if sub_level is not None and lv > sub_level:
            continue
        sub_level = lv if a.get("type") == "Subroutine" else None
        if sub_level is None:
            main.append((n, a, lv))
    flow = [x for x in main if x[1].get("type") != "Comment"]
    if flow:
        n, a, lv = flow[-1]
        lt = [(x[2], x[1].get("type")) for x in main]
        free = only_visual_parents(lt, main.index(flow[-1]))
        if a.get("type") != "EndBDS" or not free or a.find("CONDITION") is not None:
            rep.add("NOTE", "Standards", f"the script does not end with an unconditional 'End script' (EndBDS): "
                                           f"last action is {n} ({a.get('type')}); add a final result message as fallback")
    # language rule: everything inside a script is English (umlauts are a sure sign of German text)
    # name lines (Author:, Last modified by:) are skipped: a person's or company's name may contain umlauts
    german = [n for n, a in enumerate(actions, 1)
              if any(re.search(r"[äöüÄÖÜß]", NAME_LINE_RE.sub("", el.text or "")) for el in a.iter())]
    if german:
        shown = ", ".join(map(str, german[:6])) + (" …" if len(german) > 6 else "")
        rep.add("NOTE", "Standards", f"German text (umlauts) in action(s) {shown}: texts in a script are English "
                                       "unless the user asked for another language")
    # author placeholders (standards.md, user file): set when the user gave no name
    ph = [n for n, a in enumerate(actions, 1) if any(AUTHOR_PH_RE.search(el.text or "") for el in a.iter())]
    if ph:
        rep.add("NOTE", "Standards", f"author placeholder (<First Name>, <Last Name>, <Company>) in action(s) "
                                       f"{', '.join(map(str, ph[:6]))}: replace it in the Studio, or rebuild with the user's name")
    # native first (SKILL.md rule 12): every embedded script says why no building block does the job
    for n, a in enumerate(actions, 1):
        if a.get("type") in ("RunEmbeddedScript", "RunEmbeddedCmd"):
            if not WHY_EMBEDDED_RE.search(txt(a.find("DATA"), "SCRIPT") or ""):
                rep.add("NOTE", "Standards", f"action {n} ({a.get('type')}) has no 'Why embedded: <reason>' comment line: "
                                               "say why no building block can do this step")
    on_at = None
    for n, a, lv in main:
        if a.get("type") == "SetX64Mode":
            on_at = n if (txt(a.find("DATA"), "MODE") or "0") != "0" else None
    if on_at is not None:
        rep.add("NOTE", "Standards", f"x64 mode is switched on in action {on_at} and never switched back: "
                                       "switch it on only around the actions that need it")


def check_schema(actions, rep):
    """Element names, order and values against bds_schema.json (built from Studio exports)."""
    if not SCHEMA:
        rep.add("NOTE", "Schema", "bds_schema.json not found, structure check skipped")
        return
    types = SCHEMA["types"]
    for n, a in enumerate(actions, 1):
        t = a.get("type", "")
        if t not in types:
            continue
        where = f"Action {n} ({t})"
        spec = types[t]
        data = a.find("DATA")
        if data is None:
            continue
        top = [p for p in spec["elements"] if "/" not in p]
        have = [c.tag for c in data]
        for e in top:
            if e not in have:
                if (t, e) in LEGACY_OPTIONAL:
                    rep.add("NOTE", where, f"older format without <{e}> (before 24R2): the option is missing, check it after import")
                else:
                    rep.add("ERROR", where, f"element <{e}> missing (Studio writes all of: {', '.join(top)})")
        for e in have:
            if e not in top:
                hint = [x for x in top if edit_distance(e.lower(), x.lower()) <= 2]
                rep.add("ERROR", where, f"unknown element <{e}>" + (f", did you mean <{hint[0]}>?" if hint else ""))
        known = [e for e in have if e in top]
        if known != [e for e in top if e in known]:
            rep.add("ERROR", where, f"element order differs from the Studio: expected {', '.join(top)}")
        for c in a:
            if c.tag not in ("DATA", "CONDITION") and c.tag not in spec["after_data"]:
                rep.add("ERROR", where, f"<{c.tag}> not expected after <DATA>")
        for e in spec["after_data"]:
            if a.find(e) is None:
                rep.add("ERROR", where, f"<{e}> missing after <DATA>")
        for e, rule in spec["values"].items():
            if e.startswith("@") or (t, e) in HAND_CHECKED:
                continue
            v = txt(data, e)
            if v is None or "{" in v or (e == "REGISTRY" and v in SPECIAL_HIVES):
                continue
            if "fixed" in rule and v != rule["fixed"]:
                rep.add("ERROR", where, f"{e} must be {rule['fixed']}, is '{v}'")
            if "enum" in rule and v not in rule["enum"]:
                rep.add("ERROR", where, f"{e} '{v}' not allowed, known values: {', '.join(rule['enum'])}")
            if "bits" in rule and v.lstrip("-").isdigit():
                allowed = sum(int(b) for b in rule["bits"])
                extra = int(v) & ~allowed
                if int(v) < 0 or extra:
                    rep.add("RISK", where, f"{e} {v} sets bit(s) {extra} with unknown meaning")
                for b, (meaning, status) in rule["bits"].items():
                    if int(v) & int(b) and status != "confirmed":
                        rep.add("NOTE", where, f"{e} bit {b} ({meaning}) is {status}, verify in the Studio")
            if "min" in rule and v.isdigit() and int(v) < rule["min"] and t != "ShowMsg":
                rep.add("ERROR", where, f"{e} {v} below minimum {rule['min']}")
        pr = spec.get("properties")
        if pr:
            entries = data.findall("Properties/PropertyEntry")
            names = [e.findtext("Param") or "" for e in entries]
            if names != sorted(names, key=str.lower) and names != sorted(names):
                rep.add("RISK", where, "PropertyEntry items not sorted by Param (the Studio sorts them)")
            if len(set(names)) != len(names):
                rep.add("ERROR", where, "duplicate Param in Properties")
            key = "+".join(txt(data, k) or "" for k in pr["key"].split("+"))
            if key in pr["params"]:
                missing = [x for x in pr["always"][key] if x not in names]
                if key == "TextFile" and "Index" in missing:  # an empty <Value/> is how the Studio writes "(Ganze Datei)": no note
                    # test 7.1b (12.12.2026): no line number = "(Ganze Datei)", the whole file, SUCCESS
                    rep.add("NOTE", where, "TextFile without line number (Index): reads the WHOLE file with its line breaks "
                                           "(Studio: \"(Ganze Datei)\"); give Index for one line")
                    missing = [x for x in missing if x != "Index"]
                if missing:
                    rep.add("RISK", where, f"Param {', '.join(missing)} missing for {pr['key']}={key} (always present in Studio exports)")
                unknown = [x for x in names if x not in pr["params"][key]]
                if unknown:
                    rep.add("RISK", where, f"Param {', '.join(unknown)} unknown for {pr['key']}={key} (known: {', '.join(pr['params'][key])})")
            elif key.strip("+"):
                rep.add("NOTE", where, f"{pr['key']}={key} has no Studio export yet, Params not checked")


# Native first (SKILL.md rule 12): commands in an embedded script that a building block also does.
# Only commands that change something; reading inside a script that then decides is fine. Checked only in scripts
# without a loop or pipeline filter: there the embedded part is usually justified.
NATIVE_PS = [
    (r"\bCopy-Item\b", "CopyFiles"),
    (r"\b(Move|Rename)-Item\b", "MoveFileOrFolder"),
    (r"\bRemove-Item\b", "DeleteFiles / DeleteFolder / DeleteRegKey"),
    (r"\b(Set|New)-ItemProperty\b", "SetRegValue"),
    (r"\bRemove-ItemProperty\b", "DeleteRegValue"),
    (r"\b(Start|Stop|Restart)-Service\b", "StartService / StopService"),
    (r"\bStop-Process\b", "TerminateProcess"),
    (r"\bStart-Sleep\b", "Wait (Duration)"),
    (r"\bWait-Process\b", "Wait (ProcessTermination)"),
    (r"\bStart-Process\b|\bmsiexec\b", "LaunchProcess"),
    (r"\bInvoke-WebRequest\b[^\n]*-OutFile|\bStart-BitsTransfer\b|\.DownloadFile\(", "DownloadFile"),
    (r"\bExpand-Archive\b", "Unzip"),
    (r"\b(New|Remove)-LocalUser\b", "CreateUser / DeleteUser"),
    (r"\bNew-LocalGroup\b", "CreateGroup"),
    (r"\b(Add|Remove)-LocalGroupMember\b", "AddUserToGroup / RemoveUserFromGroup"),
    (r"\b(New|Remove)-SmbShare\b", "CreateShare / RemoveShare"),
    (r"\bNew-SmbMapping\b|\bNew-PSDrive\b", "MountShare"),
    (r"\bSet-Acl\b", "Acl"),
]
NATIVE_CMD = [
    (r"^\s*@?(copy|xcopy|robocopy)\b", "CopyFiles"),
    (r"^\s*@?(del|erase)\b", "DeleteFiles"),
    (r"^\s*@?(md|mkdir)\b", "CreateFolder"),
    (r"^\s*@?(rd|rmdir)\b", "DeleteFolder"),
    (r"^\s*@?(move|ren|rename)\b", "MoveFileOrFolder"),
    (r"\breg(\.exe)?\s+(add|delete)\b", "CreateRegKey / SetRegValue / DeleteRegValue"),
    (r"\b(net|sc)(\.exe)?\s+(start|stop)\b", "StartService / StopService"),
    (r"\bsc(\.exe)?\s+delete\b", "DeleteService"),
    (r"\btaskkill\b", "TerminateProcess"),
    (r"\btimeout(\.exe)?\s+/t\b|\bping\b[^\n]*-n\s+\d+[^\n]*(127\.0\.0\.1|localhost)", "Wait (Duration)"),
    (r"\bnet(\.exe)?\s+user\b[^\n]*/(add|delete)\b", "CreateUser / DeleteUser"),
    (r"\bnet(\.exe)?\s+localgroup\b", "CreateGroup / AddUserToGroup / RemoveUserFromGroup"),
    (r"\bnet(\.exe)?\s+share\b", "CreateShare / RemoveShare"),
    (r"\bnet(\.exe)?\s+use\b", "MountShare"),
    (r"\bi?cacls\b", "Acl"),
    (r"\bregsvr32\b", "RegisterComponent"),
    (r"\bmsiexec\b", "LaunchProcess"),
]
LOOP_PS = re.compile(r"\bforeach\b|\bForEach-Object\b|\bWhere-Object\b|\bwhile\s*\(|\bfor\s*\(|\|\s*[%?]\s*\{", re.I)
LOOP_CMD = re.compile(r"^\s*for\s+(/\w|%)", re.I | re.M)


def _code_only(script, ps):
    """Script text without comment lines (PowerShell # and <# #>, CMD REM and ::)."""
    if ps:
        script = re.sub(r"<#.*?#>", "", script, flags=re.S)
        return "\n".join(l for l in script.splitlines() if not l.lstrip().startswith("#"))
    return "\n".join(l for l in script.splitlines() if not re.match(r"\s*(@?rem\b|::)", l, re.I))


def native_hits(script, ps):
    """Building blocks that could replace commands of an embedded script; [] if it loops or filters."""
    code = _code_only(script, ps)
    if (LOOP_PS if ps else LOOP_CMD).search(code):
        return []
    hits = []
    for rx, block in (NATIVE_PS if ps else NATIVE_CMD):
        m = re.search(rx, code, re.I | re.M)
        if m and block not in [b for _, b in hits]:
            hits.append((m.group(0).strip(), block))
    return hits


AUTHOR_PH_RE = re.compile(r"<(First Name|Last Name|Company)>")
NAME_LINE_RE = re.compile(r"(?im)^.*\b(Author|Last modified by|Created by|Modified by)\s*:.*$")
WHY_EMBEDDED_RE = re.compile(r"why embedded\s*:[ \t|]*(\r?\n[ \t]*(#\|?|rem|::)?[ \t]*)?[A-Za-z0-9]", re.I)


def _ps_has_catch(script):
    return bool(re.search(r"\btrap\b|\btry\s*\{", script, re.I))


def check_flow(actions, rep):
    """Rules about the script as a whole (order, reachability, loops, logging, exit codes)."""
    info = []
    for n, a in enumerate(actions, 1):
        lv = a.get("level", "0")
        info.append((n, a.get("type", ""), int(lv) if lv.isdigit() else 0, a, a.find("DATA")))
    labels = {}
    for n, t, lv, a, d in info:
        if t == "Label":
            labels[(txt(d, "NAME") or "").lower()] = n
    x64 = False
    sw_lookups = []  # (action, x64 mode on?) of every installed-software lookup
    set_at = {}
    for i, (n, t, lv, a, d) in enumerate(info):
        where = f"Action {n} ({t})"
        prev = info[i - 1] if i else None
        # indentation only below containers
        if prev and lv == prev[2] + 1 and prev[1] not in CONTAINERS:
            rep.add("NOTE" if VENDOR else "RISK", where, f"indented under action {prev[0]} ({prev[1]}): only Conditional, Subroutine (and as visual group Comment/Label) group actions")
        # condition on a comment or label
        if a.find("CONDITION") is not None and t in ("Comment", "Label"):
            rep.add("RISK", where, "condition on a Comment/Label is ignored: the Studio shows \"(nicht unterstützt)\" and "
                                   "the following actions run anyway (test 7.1b); use a Conditional group")
        # unreachable code after EndBDS on the same level
        if t == "EndBDS" and a.find("CONDITION") is None and i + 1 < len(info):
            nxt = info[i + 1]
            if nxt[2] >= lv and nxt[1] not in ("Label", "Subroutine") and not (nxt[2] < lv):
                if nxt[2] == lv:
                    rep.add("RISK", f"Action {nxt[0]} ({nxt[1]})", f"unreachable: follows 'End script' (action {n}) on the same level without a label")
        # backward jump without condition
        if t == "GotoLabel":
            target = labels.get((txt(d, "NAME") or "").lower())
            if target and target < n and a.find("CONDITION") is None \
                    and only_visual_parents([(x[2], x[1]) for x in info], i):
                rep.add("RISK", where, "jumps back to an earlier label without any condition: endless loop")
        if t == "SetX64Mode":
            x64 = (txt(d, "MODE") or "0") != "0"
        if t == "EvalVar" and txt(d, "SOURCE") == "InstalledSoftwareInfo":
            sw_lookups.append((n, x64))
        if t == "CopyFiles" and (txt(d, "OPTIONS") or "0").isdigit() and not int(txt(d, "OPTIONS") or "0") & 1:
            rep.add("NOTE", where, "copies without 'overwrite' (OPTIONS bit 1): a file that already exists at the destination "
                    "keeps its old content and the action still returns SUCCESS (test 4.1); intended?")
            if int(txt(d, "OPTIONS") or "0") & 6:
                rep.add("NOTE", where, "'overwrite-readonly' (2) and 'keep-newer' (4) only work together with 'overwrite' (1); "
                        "the Studio dialog greys them out without it (test 5.4)")
        # registry / System32 without x64 mode
        if t in ("CreateRegKey", "DeleteRegKey", "SetRegValue", "DeleteRegValue") and not x64:
            if txt(d, "REGISTRY") == "2147483650" and (txt(d, "REGKEY") or "").lower().startswith("software"):
                rep.add("NOTE", where, "HKLM\\SOFTWARE without x64 mode lands in WOW6432Node on 64-bit Windows; intended?")
        if t == "EvalVar" and txt(d, "SOURCE") == "Registry" and not x64:
            props = {(e.findtext("Param") or ""): (e.findtext("Value") or "") for e in d.findall("Properties/PropertyEntry")}
            if props.get("Registry") == "HKEY_LOCAL_MACHINE" and props.get("Key", "").lower().startswith("software"):
                rep.add("NOTE", where, "reads HKLM\\SOFTWARE without x64 mode: on 64-bit Windows that is the 32-bit view "
                        "(WOW6432Node), a value in the 64-bit view is NOTFOUND; intended?")
        if not x64 and d is not None:
            for e in d.iter():
                if e.tag not in ("SCRIPT", "CONTENT") and "\\system32\\" in (e.text or "").lower() + "\\":
                    if re.search(r"\\system32\\", e.text or "", re.I):
                        rep.add("NOTE", where, "System32 path without x64 mode is redirected to SysWOW64 on 64-bit Windows; intended?")
                        break
        # secrets in the log
        if a.get("logging_enabled") == "1":
            secret = t == "SetVar" and SECRET_RE.search(txt(d, "VARNAME") or "")
            if not secret and d is not None:
                secret = any(SECRET_RE.search(v) for e in d.iter() for v in VAR_RE.findall(e.text or ""))
            if secret:
                rep.add("RISK", where, "secret value with logging on: set logging_enabled='0' for this step")
        if t in ("LaunchProcess", "RunEmbeddedCmd", "RunEmbeddedScript"):
            line = " ".join(txt(d, k) or "" for k in ("COMMAND", "PARAM", "SCRIPT"))
            hit = next((label for label, rx in PLAIN_PW_RES if rx.search(line)), None)
            if hit:
                rep.add("RISK", where, f"looks like a password in plain text ({hit}): a .bds is readable in any editor"
                        + (" and this step is logged" if a.get("logging_enabled") == "1" else "")
                        + ". Do not type a password into the script: enter the account in the Studio where a building "
                          "block offers it (e.g. 'Freigabe verbinden'), or pass a password variable, and set logging_enabled='0'")
        if t == "CreateUser":
            pw = txt(d, "PASSWORD") or ""
            if pw and not re.fullmatch(r"[a-p]{32,}", pw) and "{" not in pw:
                rep.add("ERROR", where, "PASSWORD looks like plain text, the Studio stores it encrypted: leave it empty and enter it in the Studio")
        # exit codes
        if t == "LaunchProcess":
            cmd = ((txt(d, "COMMAND") or "") + " " + (txt(d, "PARAM") or "")).lower()
            rc = txt(d, "RETURNCODES") or ""
            opt = txt(d, "OPTIONS") or "0"
            waits = opt.isdigit() and int(opt) & 1
            if "msiexec" in cmd and waits and "3010" not in rc and "*" not in rc:
                rep.add("RISK", where, "msiexec without 3010 in RETURNCODES: a pending reboot is reported as error")
            if waits and not rc and not txt(d, "VARNAME"):
                rep.add("NOTE", where, "exit code is neither checked (RETURNCODES) nor stored (VARNAME)")
        if t in ("RunEmbeddedScript", "RunEmbeddedCmd"):
            if (txt(d, "HIDDENEXECUTION") or "1") == "0":
                rep.add("RISK", where, "'Unsichtbar ausführen' is off: a console window appears for the user")
            sc = txt(d, "SCRIPT") or ""
            is_ps = t == "RunEmbeddedScript" and txt(d, "SCRIPTLANGUAGE") in PS_LANGS
            hits = native_hits(sc, is_ps) if (is_ps or t == "RunEmbeddedCmd") else []
            if hits:
                rep.add("NOTE", where, "native building block available: "
                        + ", ".join(f"{c} -> {b}" for c, b in hits[:4]) + (" …" if len(hits) > 4 else "")
                        + ". Prefer the building block; keep it embedded only with a reason (SKILL.md rule 12)")
            if is_ps:
                if not x64 and re.search(r"HKLM:|HKEY_LOCAL_MACHINE|Registry::|System32|Program Files|ProgramFiles|Sysnative", sc, re.I):
                    rep.add("NOTE", where, "x64 mode is off: this PowerShell runs as 32-bit process, its registry/System32/Program Files access is redirected")
                if len(sc.splitlines()) > 5 and not _ps_has_catch(sc):
                    rep.add("NOTE", where, "PowerShell without trap/try: an exception may end with exit code 0")
        if t == "EndBDS" and re.search(r"\$[A-Za-z_]", txt(d, "RETURNMESSAGE") or ""):
            rep.add("RISK", where, "RETURNMESSAGE contains a PowerShell variable ($...), bDS only replaces {Var}")
        # variable used before it is set (first use earlier than first set)
        name = txt(d, "VARNAME") if d is not None else None
        if name and name.lower() not in set_at:
            set_at[name.lower()] = n
    # installed software is listed per view (test 4.1): a lookup in one view misses the products of the other
    if sw_lookups and len({v for _, v in sw_lookups}) == 1:
        n0, on = sw_lookups[0]
        seen, missed, fix = ("64-bit", "32-bit", "without x64 mode") if on else ("32-bit", "64-bit", "between SetX64Mode on / off")
        rep.add("NOTE", f"Action {n0} (EvalVar)", f"installed software is looked up only {'in' if on else 'without'} x64 mode: "
                f"that finds {seen} products only, a {missed} product is NOTFOUND. Look a second time {fix} "
                "(references/variables.md, subroutine FindApp of the recipes) unless the product's bitness is certain")
    # used before set
    first_use = {}
    for n, t, lv, a, d in info:
        for el in a.iter():
            if el.tag == "VARNAME":
                continue
            texts = [el.text or ""] + ([el.get("op1", ""), el.get("op2", "")] if el.tag == "CONDITION" else [])
            for v in VAR_RE.findall(" ".join(texts)):
                first_use.setdefault(v.split(".")[0].lower(), (n, t, v))
    in_sub, sub_level = set(), None  # actions inside a subroutine run when called, not where they stand
    for n, t, lv, a, d in info:
        if sub_level is not None and lv > sub_level:
            in_sub.add(n)
            continue
        sub_level = lv if t == "Subroutine" else None
    sub_sets = {(txt(d, "VARNAME") or "").lower() for n, t, lv, a, d in info if n in in_sub and d is not None}
    labels = {(txt(d, "NAME") or "").lower(): n for n, t, lv, a, d in info if t == "Label"}
    jumps = [(n, labels.get((txt(d, "NAME") or "").lower())) for n, t, lv, a, d in info if t == "GotoLabel"]

    def loops_back(use, set_):  # a jump after the set leads to a label before the use: the order is fine at run time
        return any(target is not None and target <= use and at >= set_ for at, target in jumps)

    for k, (n, t, v) in first_use.items():
        if k in set_at and set_at[k] > n and set_at[k] not in in_sub and n not in in_sub and k not in sub_sets \
                and not loops_back(n, set_at[k]):
            rep.add("RISK", f"Action {n} ({t})", f"{{{v}}} is used before it is set (action {set_at[k]})")
    # second branch runs too: consecutive conditions on the same variable, first branch changes it
    for i, (n, t, lv, a, d) in enumerate(info):
        c = a.find("CONDITION")
        if t != "Conditional" or c is None:
            continue
        var = c.get("op1") or ""
        m = VAR_RE.fullmatch(var.strip())
        if not m:
            continue
        vname = m.group(1).lower()
        j = i + 1
        changes = False
        while j < len(info) and info[j][2] > lv:
            if (txt(info[j][4], "VARNAME") or "").lower() == vname:
                changes = True
            j += 1
        if changes and j < len(info) and info[j][1] == "Conditional" and info[j][2] == lv:
            c2 = info[j][3].find("CONDITION")
            if c2 is not None and (c2.get("op1") or "").strip().lower() == var.strip().lower():
                rep.add("RISK", f"Action {info[j][0]} (Conditional)", f"tests {var} again after action {n} changed it in its branch: both branches may run")


PS_PARSE = r"""
$ErrorActionPreference = 'Stop'
foreach ($f in Get-ChildItem -LiteralPath $args[0] -Filter *.ps1 | Sort-Object Name) {
  $tokens = $null; $errors = $null
  [void][System.Management.Automation.Language.Parser]::ParseFile($f.FullName, [ref]$tokens, [ref]$errors)
  foreach ($e in $errors) { "{0}`t{1}`t{2}" -f $f.BaseName, $e.Extent.StartLineNumber, $e.Message }
}
"""



# --------------------------------------------------------------------------- calculated expressions (references/expressions.md)

EXPR_FUNCS = {f.lower() for f in """
Asc Chr Filter InStr InStrRev Join LCase Left Len LTrim Mid Replace Right RTrim Space Split StrComp String StrReverse
Trim UCase Abs Atn Cos Exp Fix Hex Int Log Oct Rnd Round Sgn Sin Sqr Tan Date DateAdd DateDiff DatePart DateSerial
DateValue Day Hour Minute Month MonthName Now Second Time TimeSerial TimeValue Timer Weekday WeekdayName Year CBool
CByte CCur CDate CDbl CInt CLng CSng CStr IsArray IsDate IsEmpty IsNull IsNumeric IsObject TypeName VarType
FormatCurrency FormatDateTime FormatNumber FormatPercent Escape Unescape Eval GetLocale InputBox MsgBox RGB
CreateObject GetObject Array LBound UBound""".split()}
EXPR_UNSUPPORTED = {f.lower() for f in "GetRef LoadPicture ScriptEngine ScriptEngineBuildVersion ScriptEngineMajorVersion "
                    "ScriptEngineMinorVersion SetLocale Execute ExecuteGlobal".split()}
EXPR_DIALOG = {"msgbox", "inputbox"}
EXPR_CODE = {"createobject", "getobject", "eval"}
EXPR_LOCALE = {"now", "date", "time", "formatcurrency", "formatdatetime", "formatnumber", "formatpercent"}
EXPR_DATE_RESULT = {"dateadd", "dateserial", "timeserial", "datevalue", "timevalue", "cdate"}
EXPR_TEXTFUNCS = {"ucase", "lcase", "left", "right", "mid", "trim", "ltrim", "rtrim", "len", "instr", "instrrev",
                  "replace", "split", "strreverse", "asc", "strcomp"}
EXPR_WORDS = {w.lower() for w in """
And Or Not Xor Eqv Imp Mod Is True False Null Empty Nothing vbTrue vbFalse vbUseDefault vbCrLf vbCr vbLf vbNewLine
vbTab vbBack vbFormFeed vbVerticalTab vbNullChar vbNullString vbBinaryCompare vbTextCompare vbUseSystemDayOfWeek
vbUseSystem vbSunday vbMonday vbTuesday vbWednesday vbThursday vbFriday vbSaturday vbFirstJan1 vbFirstFourDays
vbFirstFullWeek vbGeneralDate vbLongDate vbShortDate vbLongTime vbShortTime vbEmpty vbNull vbInteger vbLong vbSingle
vbDouble vbCurrency vbDate vbString vbBoolean vbByte vbObject vbArray vbOKOnly vbOKCancel vbAbortRetryIgnore
vbYesNoCancel vbYesNo vbRetryCancel vbCritical vbQuestion vbExclamation vbInformation vbDefaultButton1
vbDefaultButton2 vbDefaultButton3 vbDefaultButton4 vbOK vbCancel vbAbort vbRetry vbIgnore vbYes vbNo vbBlack vbRed
vbGreen vbYellow vbBlue vbMagenta vbCyan vbWhite""".split()}
EXPR_STATEMENTS = {w.lower() for w in "Dim ReDim Set Let Const If Then Else ElseIf Select Case For Each Next While Wend Do "
                   "Loop Until Function Sub Class On Call Exit End Private Public Randomize Option Erase".split()}


def _mask_expression(expr):
    """Mask string literals (\\x01), date literals (\\x02) and {Var} outside strings (\\x03).
    Returns (masked, error or None, list of bare variable spans as (start in masked, name))."""
    out, i, n, bare = [], 0, len(expr), []
    while i < n:
        c = expr[i]
        if c == '"':
            j = i + 1
            while True:
                k = expr.find('"', j)
                if k < 0:
                    return "".join(out), "unbalanced quotes: a string literal is not closed", bare
                if k + 1 < n and expr[k + 1] == '"':
                    j = k + 2
                    continue
                break
            out.append("\x01")
            i = k + 1
        elif c == "#":
            k = expr.find("#", i + 1)
            if k < 0:
                return "".join(out), "a date literal #…# is not closed", bare
            out.append("\x02")
            i = k + 1
        elif c == "{":
            k = expr.find("}", i + 1)
            if k < 0:
                return "".join(out), "a variable {… is not closed", bare
            bare.append((len("".join(out)), expr[i + 1:k]))
            out.append("\x03")
            i = k + 1
        else:
            out.append(c)
            i += 1
    return "".join(out), None, bare


def expression_findings(expr):
    """Findings (severity, message) for one calculated expression (references/expressions.md)."""
    res = []
    if not (expr or "").strip():
        return [("ERROR", "the expression is empty")]
    m, err, bare = _mask_expression(expr)
    if err:
        return [("ERROR", err)]
    if "\n" in m or "\r" in m:
        res.append(("ERROR", "line break: an expression is a single line (one expression, no statements)"))
    if ":" in m:
        res.append(("ERROR", "':' outside a string: several statements are not supported, only one expression"))
    if "'" in m:
        res.append(("RISK", "' outside a string starts a VBScript comment; an expression cannot carry a comment"))
    depth = mx = 0
    for ch in m:
        if ch == "(":
            depth += 1
            mx = max(mx, depth)
        elif ch == ")":
            depth -= 1
            if depth < 0:
                break
    if depth != 0:
        res.append(("ERROR", "unbalanced parentheses"))
    elif mx > 100:
        res.append(("ERROR", f"{mx} nesting levels: the limit is 100 (error 'Out of stack space')"))
    first = re.match(r"\s*([A-Za-z_]\w*)", m)
    if first and first.group(1).lower() in EXPR_STATEMENTS:
        res.append(("ERROR", f"'{first.group(1)}' is a statement: only an expression is allowed (no Dim/Set/If/For/Function …)"))
    unknown, seen = [], set()
    for t in re.finditer(r"(?<![\w.&])([A-Za-z_]\w*)(\s*\()?", m):
        name, call = t.group(1), bool(t.group(2))
        low = name.lower()
        if t.start() > 0 and m[t.start() - 1].isdigit():
            continue  # exponent like 1.0E6
        if low in seen:
            continue
        seen.add(low)
        if low in EXPR_STATEMENTS and not (first and t.start() == first.start(1)):
            if low in ("then", "else", "next", "loop", "wend"):
                res.append(("ERROR", f"'{name}' is a statement keyword: only an expression is allowed"))
            continue
        if low == "iif":
            res.append(("ERROR", "IIf does not exist in VBScript: use two SetVar with conditions or a Conditional"))
        elif low in EXPR_UNSUPPORTED:
            res.append(("ERROR", f"{name} is not supported by the expression interpreter (result: invalid expression)"))
        elif low in EXPR_DIALOG:
            res.append(("ERROR", f"{name} opens a dialog in the system context of the job: invisible, the job may hang; "
                                 "use UserInput/ShowMsg (user-interaction.md)"))
        elif low in EXPR_CODE:
            res.append(("RISK", f"{name} runs code from inside a value field (hidden in a review); "
                                "use a building block or embedded PowerShell with a 'Why embedded:' line"))
        elif low in EXPR_FUNCS:
            pre = m[:t.start()]
            if low in EXPR_LOCALE and (low.startswith("format") or pre.count("(") == pre.count(")")):
                res.append(("NOTE", f"{name}: the text of the result depends on the locale of the device; "
                                    "do not compare it as fixed text (expressions.md, Locale)"))
        elif low in EXPR_WORDS:
            pass
        elif call:
            res.append(("RISK", f"unknown function {name}(): the result would be the invalid-expression marker"))
        else:
            unknown.append(name)
    top = re.match(r"\s*([A-Za-z_]\w*)\s*\(", m)
    if top and top.group(1).lower() in EXPR_DATE_RESULT and not any("locale" in x[1] for x in res):
        res.append(("NOTE", f"{top.group(1)} gives a date: its text depends on the locale of the device; "
                            "do not compare it as fixed text (expressions.md, Locale)"))
    if unknown and not any("is a statement" in x[1] for x in res):
        res.append(("RISK", "bare name(s) " + ", ".join(unknown) + ": neither function, constant nor operator; "
                    "a variable needs {…}, text needs quotes"))
    for b, nm in bare:
        before = m[:b]
        t = re.search(r"([A-Za-z_]\w*)\s*\(\s*$", before)
        if t and t.group(1).lower() in EXPR_TEXTFUNCS:
            res.append(("NOTE", f"{{{nm}}} is used bare as text argument of {t.group(1)}: write \"{{{nm}}}\" in quotes "
                                "(bare works only when the value is a number or with 'Werte als Daten behandeln')"))
    if re.search(r"\x01\s*\+|\+\s*\x01", m):
        res.append(("NOTE", "'+' next to a string: it adds when both sides look like numbers; use '&' to join text"))
    if re.search(r"(?:^|[-+*/\\^&])\s*\d+,\d", m):
        res.append(("NOTE", "decimal comma like '2,5': in an expression that is two values (two arguments); "
                            "a decimal number takes a point (2.5)"))
    if re.search(r"(?:^|[-+*/\\^=<>&(,])\s*-\s*[\w\x03.]+\s*\^", m):
        res.append(("NOTE", "sign before '^': in 2026 R1 '-2 ^ 2' is 4, i.e. (-2) ^ 2 (test 6.1); write -(2 ^ 2) for the negative"))
    if re.search(r"\bxor\b", m, re.I) and re.search(r"\b(or|and)\b", m, re.I):
        res.append(("NOTE", "Xor mixed with Or/And: in 2026 R1 Or binds tighter than Xor, unlike the R2 help (test 6.1); make sure parentheses set the order"))
    if re.search(r"(/|\\|\bMod)\s*0+(?![\d.\w])", m, re.I):
        res.append(("ERROR", "division by 0: the result is the invalid-expression marker"))
    return res


EXPR_OUTSIDE_SOURCES = {"Registry", "IniFile", "XML", "TextFile", "ProcessInfo", "InstalledSoftwareInfo"}


def check_expressions(actions, rep):
    outside = {}  # variable name (lower) -> where its text comes from
    for n, a in enumerate(actions, 1):
        d = a.find("DATA")
        if a.get("type") == "EvalVar" and d is not None and txt(d, "SOURCE") in EXPR_OUTSIDE_SOURCES and txt(d, "VARNAME"):
            outside[txt(d, "VARNAME").lower()] = f"EvalVar {txt(d, 'SOURCE')}, action {n}"
        if a.get("type") != "EvalVar" or d is None or txt(d, "SOURCE") != "Expression":
            continue
        ex = ""
        for e in d.findall("Properties/PropertyEntry"):
            if (e.findtext("Param") or "") == "Expression":
                ex = e.findtext("Value") or ""
        srcs = []
        for v in re.findall(r"\{([^{}]+)\}", ex):
            if v.lower().startswith("jobparam."):
                srcs.append(f"{{{v}}} (job parameter)")
            elif v.split(".")[0].lower() in outside:
                srcs.append(f"{{{v}}} ({outside[v.split('.')[0].lower()]})")
        if srcs:
            rep.add("RISK", f"Action {n} (EvalVar Expression)", "value from outside in the expression: " + ", ".join(dict.fromkeys(srcs))
                    + "; in 2026 R1 it is pasted in and runs as code (test 6.1). Check the input first and compare the "
                    "result with <Invalid expression> afterwards: the action reports SUCCESS even on an error")
        expr = None
        for e in d.findall("Properties/PropertyEntry"):
            if (e.findtext("Param") or "") == "Expression":
                expr = e.findtext("Value") or ""
        for sev, msg in expression_findings(expr or ""):
            rep.add(sev, f"Action {n} (EvalVar Expression)", msg)


def check_powershell(root, rep):
    """2.7: syntax check of embedded PowerShell, only if pwsh/powershell is installed."""
    exe = None if os.environ.get("BDS_NO_PS") == "1" else (shutil.which("pwsh") or shutil.which("powershell"))
    scripts = []
    for n, a in enumerate(root.iter("ACTION"), 1):
        d = a.find("DATA")
        if a.get("type") == "RunEmbeddedScript" and txt(d, "SCRIPTLANGUAGE") in PS_LANGS and txt(d, "SCRIPT"):
            scripts.append((n, txt(d, "SCRIPT")))
    if not scripts:
        return
    if not exe:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ps_lint  # next to this file
        for n, sc in scripts:
            for ln, msg in ps_lint.lint(sc):
                rep.add("RISK", f"Action {n} (RunEmbeddedScript)", f"PowerShell, script line {ln}: {msg} (simple check)")
        rep.add("NOTE", "PowerShell", f"full syntax check of {len(scripts)} embedded PowerShell script(s) needs pwsh/powershell; "
                                      "done here: simple check of brackets, quotes, here-strings and block comments")
        return
    with tempfile.TemporaryDirectory() as tmp:
        for n, sc in scripts:
            with open(os.path.join(tmp, f"a{n:04d}.ps1"), "w", encoding="utf-8-sig") as f:
                f.write(sc)
        with open(os.path.join(tmp, "parse.ps1"), "w", encoding="utf-8-sig") as f:
            f.write(PS_PARSE)
        os.rename(os.path.join(tmp, "parse.ps1"), os.path.join(tmp, "parse.txt"))
        try:
            # UTF-8 on both sides: otherwise German messages arrive in the console code page (test 2.7: „Schlieáende“)
            r = subprocess.run([exe, "-NoProfile", "-NonInteractive", "-Command",
                                "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
                                f"& ([scriptblock]::Create((Get-Content -Raw -Encoding UTF8 -LiteralPath '{os.path.join(tmp, 'parse.txt')}'))) '{tmp}'"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        except (OSError, subprocess.TimeoutExpired) as e:
            rep.add("NOTE", "PowerShell", f"syntax check not possible: {e}")
            return
        found = {}  # one finding per action and line: the parser often reports one mistake twice
        for line in r.stdout.splitlines():
            parts = line.split("\t", 2)
            if len(parts) == 3 and parts[0].startswith("a"):
                found.setdefault((int(parts[0][1:]), parts[1]), []).append(parts[2].strip())
        for (n, ln), msgs in found.items():
            rep.add("ERROR", f"Action {n} (RunEmbeddedScript)", f"PowerShell syntax error, script line {ln}: " + " / ".join(msgs))


# --------------------------------------------------------------------------- SPECS.md (references/project-docs.md)

SPECS_HEADINGS = [
    ("Purpose", "Zweck"), ("Scope", "Umfang"), ("Environment", "Umgebung"),
    ("Parameters and inputs", "Parameter und Eingaben"), ("Requirements", "Anforderungen"), ("Flow", "Ablauf"),
    ("Exits and messages", "Ausgänge und Meldungen"), ("Embedded scripts", "Eingebettete Skripte"),
    ("To fill in in the Studio", "Im Studio auszufüllen"), ("Assumptions to verify", "Annahmen zum Prüfen"),
    ("Acceptance test", "Abnahmetest"), ("Coverage", "Abdeckung"),
]
SPECS_NONE_RE = re.compile(r"^\W*(none|keine|keiner|nichts)\b", re.I)
SPECS_PENDING_RE = re.compile(r"\b(pending|after the build|nach dem Bau|offen|open)\b", re.I)
REQ_RE = re.compile(r"^\s*[-*]\s*\*\*R(\d+)\*\*(.*)$")
REQ_SRC_RE = re.compile(r"\b[FQDA]\d+\b|\b(request|Auftrag)\b|\b(assumption|Annahme)\s+A\d+", re.I)


def _range_numbers(text, letter):
    """'F1–F12', 'F1-F12', 'F1 bis F12', 'F3, F5' -> set of numbers."""
    nums = set()
    for a, b in re.findall(rf"\b{letter}(\d+)\s*(?:–|-|bis|to)\s*{letter}?(\d+)\b", text):
        nums.update(range(int(a), int(b) + 1))
    nums.update(int(n) for n in re.findall(rf"\b{letter}(\d+)\b", text))
    return nums


def specs_check(path, script=None):
    """Check a SPECS.md against the fixed template; with --script also against the built .bds."""
    rep = Report(path)
    try:
        text = open(path, encoding="utf-8-sig").read().replace("\r\n", "\n")
    except UnicodeDecodeError:
        rep.add("ERROR", "File", "not UTF-8")
        return rep
    lines = text.split("\n")
    if not re.match(r"#\s+SPECS\b", lines[0] if lines else ""):
        rep.add("ERROR", "Title", "first line must be '# SPECS <script title> (<date>, version <v>)'")
    head = "\n".join(lines[:8])
    if not re.search(r"^Status\s*:", head, re.M | re.I):
        rep.add("ERROR", "Title", "line 'Status: …' missing below the title")
    src = re.search(r"^(Sources|Quellen)\s*:(.*)$", head, re.M | re.I)
    if not src:
        rep.add("ERROR", "Title", "line 'Sources: interview F1–F<n>, decisions D1–D<m>' missing below the title")
    # sections: exactly 12, numbered 1..12 in order, known headings, none empty
    secs = []
    for i, ln in enumerate(lines):
        m = re.match(r"##\s+(\d+)\.?\s+(.+?)\s*$", ln)
        if m:
            secs.append([int(m.group(1)), m.group(2), i, []])
        elif ln.startswith("## "):
            rep.add("ERROR", f"Line {i + 1}", f"heading without number: '{ln.strip()}' (use '## <n> <heading>')")
        elif secs:
            secs[-1][3].append(ln)
    nums = [x[0] for x in secs]
    if nums != list(range(1, 13)):
        rep.add("ERROR", "Sections", f"need the 12 sections 1 to 12 in order, found {nums or 'none'}")
    lang = None
    for n, title, i, body in secs:
        where = f"Section {n} (line {i + 1})"
        if 1 <= n <= 12:
            en, de = SPECS_HEADINGS[n - 1]
            t = title.lower()
            if t in (en.lower(), de.lower()):
                l_ = "en" if t == en.lower() else "de"
                if lang and l_ != lang:
                    rep.add("NOTE", where, "headings mix English and German")
                lang = lang or l_
            else:
                rep.add("ERROR", where, f"heading '{title}' should be '{en}' (German: '{de}')")
        if not "\n".join(body).strip():
            rep.add("ERROR", where, "empty: write the content, or 'none' / 'keine'")
    by = {n: "\n".join(body) for n, _, _, body in secs}
    # requirements
    reqs = []
    for ln in by.get(5, "").split("\n"):
        m = REQ_RE.match(ln)
        if m:
            reqs.append((int(m.group(1)), m.group(2)))
    if 5 in by and not reqs:
        rep.add("ERROR", "Section 5", "no requirement in the form '- **R1** <sentence> (F2, D1)'")
    seen = [r for r, _ in reqs]
    if seen and seen != list(range(1, len(seen) + 1)):
        rep.add("ERROR", "Section 5", f"requirement numbers must run R1, R2 … without gaps or doubles (dropped ones stay), found {', '.join('R%d' % r for r in seen)}")
    assumptions = _range_numbers(by.get(10, ""), "A")
    for r, rest in reqs:
        if not REQ_SRC_RE.search(rest):
            rep.add("ERROR", f"R{r}", "cites no source: (F<n>), (D<n>), (request) or (assumption A<n>)")
        for a in _range_numbers(rest, "A"):
            if a not in assumptions:
                rep.add("ERROR", f"R{r}", f"cites A{a}, which section 10 does not list")
    # every answered card appears somewhere outside the title block
    body_text = "\n".join(ln for n, _, _, b in secs for ln in b)
    if src:
        asked = _range_numbers(src.group(2), "F") | _range_numbers(src.group(2), "Q")
        cited = _range_numbers(body_text, "F") | _range_numbers(body_text, "Q")
        missing = sorted(asked - cited)
        if missing:
            rep.add("ERROR", "Cards", "answered cards not used in any requirement or table: "
                    + ", ".join(f"F{n}" for n in missing[:20]))
        if not asked and not re.search(r"assumptions only|nur Annahmen|request|Auftrag", text[:600], re.I):
            rep.add("NOTE", "Cards", "the Sources line names no card numbers (F1–F<n>)")
    # coverage
    cov = by.get(12, "")
    active = [r for r, rest in reqs if not re.search(r"\((dropped|entfallen)", rest, re.I)]
    covered = {}
    for ln in cov.split("\n"):
        m = re.match(r"\s*\|?\s*\**R(\d+)\**\s*\|\s*([^|]*)\|?", ln)
        if m:
            covered[int(m.group(1))] = m.group(2).strip()
    pending = not covered and SPECS_PENDING_RE.search(cov)
    if script:
        if pending or not covered:
            rep.add("ERROR", "Section 12", "coverage not filled in: one row '| R<n> | <action numbers> |' per requirement")
    elif pending:
        rep.add("NOTE", "Section 12", "coverage still pending (fill it after the build, then check again with --script)")
    if covered or script:
        for r in active:
            acts = covered.get(r)
            if acts is None:
                rep.add("ERROR", f"R{r}", "missing in the coverage table (section 12)")
            elif not re.search(r"\d", acts):
                rep.add("ERROR", f"R{r}", f"not covered by any action ('{acts}'): fix the plan or the spec")
    # against the built script
    if script:
        try:
            raw = open(script, "rb").read()
            img = IMAGE_RE.search(raw)
            if img:
                raw = raw[:img.start(2)] + b"IMAGE" + raw[img.end(2):]
            acts = ET.fromstring(raw).findall("ACTIONS/ACTION")
        except (OSError, ET.ParseError) as e:
            rep.add("ERROR", "Script", f"cannot read {script}: {e}")
            return rep
        total = len(acts)
        for r, a in covered.items():
            for n in re.findall(r"\d+", a):
                if int(n) > total or int(n) < 1:
                    rep.add("ERROR", f"R{r}", f"coverage names action {n}, the script has {total}")
        msgs = {txt(a.find("DATA"), "RETURNMESSAGE") or "" for a in acts if a.get("type") == "EndBDS"}
        sec7 = by.get(7, "")
        for m_ in sorted(x for x in msgs if x):
            if m_ not in sec7:
                rep.add("ERROR", "Section 7", f"message of the script not in the specs word for word: '{m_[:80]}'")
        emb = [i for i, a in enumerate(acts, 1) if a.get("type") in ("RunEmbeddedScript", "RunEmbeddedCmd")]
        sec8 = by.get(8, "")
        if emb and SPECS_NONE_RE.search(sec8.strip()):
            rep.add("ERROR", "Section 8", f"says none, but the script embeds scripts in action(s) {', '.join(map(str, emb))}")
        if not emb and sec8.strip() and not SPECS_NONE_RE.search(sec8.strip()) and "|" in sec8 and re.search(r"\|\s*\d", sec8):
            rep.add("NOTE", "Section 8", "lists embedded steps, but the script has none")
    return rep


# --------------------------------------------------------------------------- hand-over sheet (SKILL.md section 9)

HANDOVER_HEADINGS = [
    ("Flow", "Ablauf"), ("Changes", "Änderungen"), ("Parameters", "Parameter"),
    ("Needed from outside", "Von außen benötigt"), ("Exits and messages", "Ausgänge und Meldungen"),
    ("Embedded steps", "Eingebettete Schritte"), ("Coverage", "Abdeckung"), ("To do in the Studio", "Im Studio zu tun"),
    ("Tests (F5)", "Testfälle (F5)"), ("Assumptions to verify", "Annahmen zum Prüfen"), ("Files", "Dateien"),
]


def _script_actions(script, rep):
    try:
        raw = open(script, "rb").read()
        img = IMAGE_RE.search(raw)
        if img:
            raw = raw[:img.start(2)] + b"IMAGE" + raw[img.end(2):]
        return ET.fromstring(raw).findall("ACTIONS/ACTION")
    except (OSError, ET.ParseError) as e:
        rep.add("ERROR", "Script", f"cannot read {script}: {e}")
        return None


def handover_check(path, script=None, specs=None):
    """Check a hand-over sheet against the fixed template; with --script against the built .bds,
    with --specs against the requirements of SPECS.md."""
    rep = Report(path)
    try:
        text = open(path, encoding="utf-8-sig").read().replace("\r\n", "\n")
    except UnicodeDecodeError:
        rep.add("ERROR", "File", "not UTF-8")
        return rep
    lines = text.split("\n")
    title = re.match(r"#\s+✅\s+(\S+\.bds)\b", lines[0] if lines else "")
    if not title:
        rep.add("ERROR", "Title", "first line must be '# ✅ <Name>.bds'")
    result = re.search(r"^\*\*(Result|Ergebnis):\*\*(.*)$", "\n".join(lines[:6]), re.M)
    if not result:
        rep.add("ERROR", "Title", "line '**Ergebnis:** Bau 0 Fehler, 0 Warnungen · <n> Aktionen · Format <v> · …' missing below the title")
    secs = []
    for i, ln in enumerate(lines):
        m = re.match(r"##\s+(\d+)\.?\s+(.+?)\s*$", ln)
        if m:
            secs.append([int(m.group(1)), m.group(2), i, []])
        elif ln.startswith("## "):
            rep.add("ERROR", f"Line {i + 1}", f"heading without number: '{ln.strip()}' (use '## <n> <heading>')")
        elif secs:
            secs[-1][3].append(ln)
    nums = [x[0] for x in secs]
    if nums != list(range(1, 12)):
        rep.add("ERROR", "Sections", f"need the 11 sections 1 to 11 in order, found {nums or 'none'}")
    lang = None
    for n, ttl, i, body in secs:
        where = f"Section {n} (line {i + 1})"
        if 1 <= n <= 11:
            en, de = HANDOVER_HEADINGS[n - 1]
            t = ttl.lower()
            if t in (en.lower(), de.lower()):
                l_ = "en" if t == en.lower() else "de"
                if lang and l_ != lang:
                    rep.add("NOTE", where, "headings mix English and German")
                lang = lang or l_
            else:
                rep.add("ERROR", where, f"heading '{ttl}' should be '{en}' (German: '{de}')")
        if not "\n".join(body).strip():
            rep.add("ERROR", where, "empty: write the content, or 'none' / 'keine'")
    by = {n: "\n".join(body) for n, _, _, body in secs}
    tests = re.findall(r"^\s*\|\s*\**T(\d+)\**\s*\|", by.get(9, ""), re.M)
    if 9 in by and not tests:
        rep.add("ERROR", "Section 9", "no test row '| T1 | <how to prepare> | <expected result and message> |'")
    elif tests and [int(t) for t in tests] != list(range(1, len(tests) + 1)):
        rep.add("ERROR", "Section 9", "tests must run T1, T2 … without gaps")
    covered = {}
    for ln in by.get(7, "").split("\n"):
        m = re.match(r"\s*\|?\s*\**R(\d+)\**\s*\|\s*([^|]*)\|?", ln)
        if m:
            covered[int(m.group(1))] = m.group(2).strip()
    for r, acts in covered.items():
        if not re.search(r"\d", acts):
            rep.add("ERROR", f"R{r}", f"not covered by any action ('{acts}'): fix the plan or the spec")
    if specs:
        try:
            stext = open(specs, encoding="utf-8-sig").read()
            reqs = [int(m.group(1)) for ln in stext.split("\n") for m in [REQ_RE.match(ln)]
                    if m and not re.search(r"\((dropped|entfallen)", m.group(2), re.I)]
        except (OSError, UnicodeDecodeError) as e:
            rep.add("ERROR", "SPECS", f"cannot read {specs}: {e}")
            reqs = []
        for r in reqs:
            if r not in covered:
                rep.add("ERROR", f"R{r}", "missing in the coverage table (section 7)")
    elif 7 in by and not covered and not SPECS_NONE_RE.search(by[7].strip()):
        rep.add("ERROR", "Section 7", "rows '| R<n> | <action numbers> |', or 'keine' / 'none' when there is no SPECS.md")
    if not script:
        return rep
    acts = _script_actions(script, rep)
    if acts is None:
        return rep
    total = len(acts)
    if title and os.path.basename(script).lower() != title.group(1).lower():
        rep.add("ERROR", "Title", f"names {title.group(1)}, the script is {os.path.basename(script)}")
    if result:
        m = re.search(r"(\d+)\s+(Aktionen|actions)", result.group(2))
        if not m:
            rep.add("ERROR", "Title", f"result line does not give the number of actions ({total} actions)")
        elif int(m.group(1)) != total:
            rep.add("ERROR", "Title", f"result line says {m.group(1)} actions, the script has {total}")
    for r, a in covered.items():
        for n in re.findall(r"\d+", a):
            if not 1 <= int(n) <= total:
                rep.add("ERROR", f"R{r}", f"coverage names action {n}, the script has {total}")
    # flow: every section of the script is named
    sec1 = by.get(1, "")
    for a in acts:
        if a.get("type") == "Comment" and a.get("level") == "0":
            m = re.match(r"\s*=+\s*([A-Za-z]+)\s*=+", txt(a.find("DATA"), "VALUE") or "")
            if m and m.group(1).upper() not in sec1.upper():
                rep.add("ERROR", "Section 1", f"section {m.group(1).upper()} of the script is not described")
    # exits: every EndBDS with its action number and its message word for word
    sec5 = by.get(5, "")
    for n, a in enumerate(acts, 1):
        if a.get("type") == "EndBDS":
            msg = txt(a.find("DATA"), "RETURNMESSAGE") or ""
            if not re.search(rf"(?<!\d){n}(?!\d)", sec5):
                rep.add("ERROR", "Section 5", f"exit in action {n} missing")
            if msg and msg not in sec5:
                rep.add("ERROR", "Section 5", f"message of action {n} not word for word: '{msg[:80]}'")
    # embedded steps
    emb = [n for n, a in enumerate(acts, 1) if a.get("type") in ("RunEmbeddedScript", "RunEmbeddedCmd")]
    sec6 = by.get(6, "")
    if emb and SPECS_NONE_RE.search(sec6.strip()):
        rep.add("ERROR", "Section 6", f"says none, but the script embeds scripts in action(s) {', '.join(map(str, emb))}")
    for n in emb:
        if not re.search(rf"(?<!\d){n}(?!\d)", sec6):
            rep.add("ERROR", "Section 6", f"embedded step in action {n} missing (action number and why embedded)")
    # to do in the Studio: author placeholders and empty encrypted fields
    sec8 = by.get(8, "")
    root_text = " ".join((el.text or "") for a in acts for el in a.iter())
    for ph in sorted(set(AUTHOR_PH_RE.findall(root_text))):
        if f"<{ph}>" not in sec8:
            rep.add("ERROR", "Section 8", f"author placeholder <{ph}> is in the script but not in the to-do list")
    for n, a in enumerate(acts, 1):
        d = a.find("DATA")
        if a.get("type") == "MountShare" and txt(d, "ACCOUNT") in ("", "1#00#0#0#") \
                or a.get("type") == "CreateUser" and txt(d, "PASSWORD") == "":
            if not re.search(rf"(?<!\d){n}(?!\d)", sec8):
                rep.add("ERROR", "Section 8", f"action {n} ({a.get('type')}) has an empty encrypted field the user must fill in")
    return rep


def check_file(path):
    rep = Report(path)
    with open(path, "rb") as f:
        raw = f.read()
    check_bytes(raw, rep)
    img = IMAGE_RE.search(raw)
    if img:
        raw = raw[:img.start(2)] + b"IMAGE" + raw[img.end(2):]
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        rep.add("ERROR", "XML", f"not well-formed: {e}")
        return rep
    check_tree(root, rep)
    check_powershell(root, rep)
    return rep


def open_bds(src, dst):
    """Turn a .bds file into a UTF-8 draft with LF line ends for editing."""
    raw = open(src, "rb").read()
    img = IMAGE_RE.search(raw)
    if img and re.search(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", img.group(2)):
        print("ERROR: the file contains a ShowMsg image as raw bytes. Editing it as text would destroy the image;")
        print("change this script in the Studio, or remove the image step there first.")
        return 1
    text = raw.decode("latin-1").replace("\r\n", "\n")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"draft written: {dst} (UTF-8, LF). Edit it, then: bds_tool.py save {dst} TARGET.bds")
    return 0


def gate_write(data, dst, plan_lines=None, notes=(), backup=True):
    """The save gate: check the bytes, write dst only with 0 errors, keep the old file as backup."""
    tmp = dst + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    rep = check_file(tmp)
    rep.path = dst
    if plan_lines:  # findings name the plan line of their action
        def with_line(where):
            m = re.match(r"Action (\d+) ", where)
            return where + f", plan line {plan_lines[int(m.group(1)) - 1]}" if m and int(m.group(1)) <= len(plan_lines) else where
        rep.items = [(sev, with_line(where), msg) for sev, where, msg in rep.items]
    for n in notes:
        rep.add("NOTE", "Assumption", n)
    rep.print()
    if rep.errors():
        os.remove(tmp)
        print(f"NOT saved: {dst} ({rep.errors()} errors). Fix them and run the command again.")
        return 1
    if os.path.exists(dst):
        strip = lambda b: re.sub(rb'LastChange="[^"]*"', b"", b, count=1)
        with open(dst, "rb") as f:
            old = f.read()
        if strip(old) != strip(data) and backup:
            bak = dst + ".bak-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            os.replace(dst, bak)
            print(f"backup of the previous file: {bak}")
    os.replace(tmp, dst)
    print(f"saved: {dst} (ISO-8859-1, CRLF)")
    return 0


def save(src, dst, keep_lastchange=False):
    """Encode a UTF-8 draft as ISO-8859-1 + CRLF. Writes TARGET only if the check finds 0 errors."""
    with open(src, "r", encoding="utf-8-sig") as f:
        text = f.read()
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", text)
    text = '<?xml version="1.0" encoding="ISO-8859-1"?>\n' + text
    if not keep_lastchange:
        now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        if re.search(r'LastChange="[^"]*"', text):
            text = re.sub(r'LastChange="[^"]*"', f'LastChange="{now}"', text, count=1)
        else:
            text = text.replace("<baramundiDeployScript", f'<baramundiDeployScript LastChange="{now}"', 1)
    bad = sorted({c for c in text if ord(c) > 255})
    if bad:
        print("ERROR: characters not representable in ISO-8859-1: " + " ".join(f"{c!r} (U+{ord(c):04X})" for c in bad))
        print("Replace them (e.g. '–' with '-', '„“' with '\"') or solve it via a variable in the script.")
        print(f"NOT saved: {dst}")
        return 1
    return gate_write(text.replace("\n", "\r\n").encode("iso-8859-1"), dst)


# ---- generator commands (plan <-> .bds, explain, diff, fields); the work is done in bds_gen.py

def _gen():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bds_gen
    if bds_gen.SCHEMA is None:
        print("ERROR: bds_schema.json not found next to bds_tool.py, the generator needs it")
        sys.exit(2)
    return bds_gen


def _is_plan(path):
    with open(path, "rb") as f:
        head = f.read(64).lstrip(b"\xef\xbb\xbf \t\r\n")
    return head.startswith(b"bds-plan") or (path.lower().endswith(".bdsplan") and not head.startswith(b"<"))


def _plan_errors(path, e, what):
    print(f"== {path}")
    for msg in e.errors:
        print(f"   [PLAN] {msg}")
    print(f"   -> {len(e.errors)} plan errors")
    print(f"NOT {what}. Fix the plan and run the command again (fields of a type: bds_tool.py fields TYPE).")
    return 1


def build_cmd(src, dst, keep_lastchange=False, schema=None, backup=True):
    """Plan -> .bds through the save gate."""
    g = _gen()
    with open(src, encoding="utf-8-sig") as f:
        text = f.read()
    if schema:
        if schema not in SCHEMA_VERSIONS:
            print(f"ERROR: --schema must be one of {', '.join(SCHEMA_VERSIONS)}")
            return 2
        text = re.sub(r"(?m)^[ \t]+Schema:.*\n", "", text)
        if re.search(r"(?m)^Script[ \t]*$", text):
            text = re.sub(r"(?m)^Script[ \t]*$", f"Script\n  Schema: {schema}", text, count=1)
        else:
            text = re.sub(r"(?m)^(bds-plan 1[ \t]*)$", f"\\1\nScript\n  Schema: {schema}", text, count=1)
    try:
        script = g.parse_plan(text, os.path.dirname(os.path.abspath(src)))
        data, notes = g.build(text, os.path.dirname(os.path.abspath(src)), keep_lastchange)
    except g.PlanError as e:
        return _plan_errors(src, e, f"built: {dst}")
    return gate_write(data, dst, [a.line for a in script.actions], notes, backup)


def _load(g, path):
    """Script object from a .bds or from a plan (built in memory)."""
    if _is_plan(path):
        with open(path, encoding="utf-8-sig") as f:
            data, _ = g.build(f.read(), os.path.dirname(os.path.abspath(path)), True)
    else:
        with open(path, "rb") as f:
            data = f.read()
    return g.load_bds(data)


def plan_cmd(src, dst, normalize=False):
    g = _gen()
    with open(src, "rb") as f:
        script = g.load_bds(f.read())
    text, notes = g.to_plan(script, normalize)
    if dst == "-":
        sys.stdout.write(text)
    else:
        if os.path.exists(dst) and not _is_plan(dst):
            print(f"ERROR: {dst} exists and is not a plan, not overwritten")
            return 2
        with open(dst, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print(f"plan written: {dst} ({len(script.actions)} actions, UTF-8). Edit it, then: bds_tool.py build {dst} TARGET.bds")
    for n in notes:
        print(("   " if n.startswith("  ") else "   [NOTE] ") + n.strip(), file=sys.stderr if dst == "-" else sys.stdout)
    return 0


def explain_cmd(paths):
    g = _gen()
    rc = 0
    for p in paths:
        try:
            print("\n".join(g.explain(_load(g, p), p)))
        except g.PlanError as e:
            rc = _plan_errors(p, e, "explained")
    return rc


def diff_cmd(old, new):
    g = _gen()
    try:
        a = _load(g, old)
    except g.PlanError as e:
        return _plan_errors(old, e, "compared")
    try:
        b = _load(g, new)
    except g.PlanError as e:
        return _plan_errors(new, e, "compared")
    print("\n".join(g.diff(a, b, old, new)))
    return 0


def _style():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bds_style
    return bds_style


def set_standards(flag_off, near=None):
    """Decide once per run whether the standard rules of the checker apply."""
    try:
        st = _style()
        STANDARDS["on"] = st.standards_on(st.load_user(near=near), flag_off)
    except Exception:  # a broken user file must never stop a check
        STANDARDS["on"] = not flag_off


def assumption_notes_of(path):
    """The notes 'build' prints about names that are only assumed, for a finished .bds (so 'check' says the same)."""
    try:
        g = _gen()
        with open(path, "rb") as f:
            script = g.load_bds(f.read())
        return g.assumption_notes(g.parse_plan(g.to_plan(script, True)[0]))
    except (Exception, SystemExit):  # a file the generator cannot read is reported by the checker itself
        return []


def summary_cmd(paths):
    """Hand-over sheet: what the script takes in, how it can end, what the user still has to fill in."""
    g = _gen()
    rc = 0
    for p in paths:
        try:
            s = _load(g, p)
        except g.PlanError as e:
            rc = _plan_errors(p, e, "summarised")
            continue
        root = ET.fromstring(IMAGE_RE.sub(rb"\1IMAGE\3", g.ser_script(s).encode("iso-8859-1", "replace")))
        acts = root.findall("ACTIONS/ACTION")
        print(f"== {p}")
        # parameters: SetVar in the SETUP section, or at the start of the script
        params, section, seen_other = [], None, False
        for a in acts:
            t, d = a.get("type"), a.find("DATA")
            if t == "Comment" and a.get("level") == "0":
                m = re.match(r"\s*=+\s*([A-Za-z]+)\s*=+", txt(d, "VALUE") or "")
                if m:
                    section = m.group(1).upper()
                continue
            if t == "SetVar" and a.get("level") == "0" and (section == "SETUP" or (section is None and not seen_other)):
                params.append((txt(d, "VARNAME") or "", txt(d, "VALUE") or ""))
            elif t != "Comment":
                seen_other = True
        # a SETUP variable the script writes again later is a start value, not a parameter
        writes = {}
        for a in acts:
            for tag in ("VARNAME", "PIDVARNAME"):
                name = (txt(a.find("DATA"), tag) or "").lower()
                if name:
                    writes[name] = writes.get(name, 0) + 1
        working, seen_w = [], set()
        for k, v in params:  # each name once, with its first value
            if writes.get(k.lower(), 0) > 1 and k.lower() not in seen_w:
                seen_w.add(k.lower())
                working.append((k, v))
        params = [(k, v) for k, v in params if writes.get(k.lower(), 0) <= 1]
        print("   Parameters (set at the start, change them there):")
        for k, v in params:
            print(f"     {k} = {v}")
        if not params:
            print("     none")
        if working:
            print("   Working variables (start value, changed by the script itself): "
                  + ", ".join(f"{k} = {v}" for k, v in working))
        # inputs: variables read but never set
        defined = {(txt(a.find("DATA"), tag) or "").lower() for a in acts for tag in ("VARNAME", "PIDVARNAME")}
        defined |= {"userinput"} if any(a.get("type") == "UserInput" for a in acts) else set()
        builtin, outside, jobparams = [], [], []
        for a in acts:
            if a.get("type") == "Comment":  # a name in a comment is text, not an input
                continue
            for el in a.iter():
                for val in [el.text or ""] + list(el.attrib.values()):
                    for v in VAR_RE.findall(val):
                        base = v.split(".")[0].lower()
                        if base in defined or FORMAT_ITEM_RE.fullmatch(v) or base.startswith("$") or GUID_RE.fullmatch(v) or base == "bdscript":
                            continue
                        known = base.startswith("%") or base in BUILTIN_VARS or v.lower().startswith(RUNTIME_PREFIXES)
                        lst = jobparams if base == "jobparam" else builtin if known else outside
                        if v.lower() not in [x.lower() for x in lst]:
                            lst.append(v)
        if jobparams:
            print("   Job parameters (create each one at the application in the Management Center, tab "
                  "'Konfigurierbare Parameter' / 'Configurable parameters', and fill it when creating the job; "
                  "references/job-parameters.md): "
                  + ", ".join(v.split(".", 1)[1] for v in jobparams))
        print("   Provided by baramundi or Windows: " + (", ".join("{" + v + "}" for v in builtin) or "none"))
        print("   Must come from outside (job, Install.ini, custom variable): " + (", ".join("{" + v + "}" for v in outside) or "none"))
        # exits
        print("   Exits:")
        stack, any_exit = [], False
        modes = {"0": "error", "1": "success", "2": "return value"}
        for n, a in enumerate(acts, 1):
            lv = int(a.get("level", "0")) if a.get("level", "0").isdigit() else 0
            stack = [x for x in stack if x[0] < lv]
            c = a.find("CONDITION")
            if c is not None:
                stack.append((lv, f"{c.get('op1')} {c.get('op')} {c.get('op2')}"))
            if a.get("type") == "EndBDS":
                any_exit = True
                d = a.find("DATA")
                mode = modes.get(txt(d, "RETURNMODESTR") or "", "?")
                if mode == "return value":
                    mode += " " + (txt(d, "RETURNCODESTR") or "")
                when = " and ".join(x[1] for x in stack) or "end of the flow"
                print(f"     action {n}: {mode}: {txt(d, 'RETURNMESSAGE') or '(no message)'}   [when: {when}]")
        if not any_exit:
            print("     none (the script runs to its last action)")
        # fields only the user can fill in
        todo = []
        for n, a in enumerate(acts, 1):
            d = a.find("DATA")
            for tag in ("PASSWORD", "ACCOUNT"):
                v = txt(d, tag)
                if v is not None and a.get("type") in ("CreateUser", "MountShare") and (v == "" or v == "1#00#0#0#") \
                        and not (a.get("type") == "CreateUser" and tag == "ACCOUNT"):
                    todo.append(f"action {n} ({a.get('type')}): {tag}")
        ph = sorted({m.group(0) for a in acts for el in a.iter() for m in AUTHOR_PH_RE.finditer(el.text or "")}
                    | {m.group(0) for v in root.find("INFO").attrib.values() for m in AUTHOR_PH_RE.finditer(v)} if root.find("INFO") is not None else
                    {m.group(0) for a in acts for el in a.iter() for m in AUTHOR_PH_RE.finditer(el.text or "")})
        if ph:
            todo.append("author placeholders " + ", ".join(ph) + " (header and script properties)")
        print("   Left empty for the Studio (encrypted values, enter them there if the step needs them): " + ("; ".join(todo) or "none"))
        # embedded steps and their reason (SKILL.md rule 12)
        print("   Embedded scripts (why no building block does the step):")
        emb = 0
        for n, a in enumerate(acts, 1):
            if a.get("type") in ("RunEmbeddedScript", "RunEmbeddedCmd"):
                emb += 1
                sc = (txt(a.find("DATA"), "SCRIPT") or "").replace("\r\n", "\n")
                m = re.search(r"why embedded\s*:(.*)", sc, re.I)
                why = ""
                if m:
                    why = m.group(1).strip(" \t|")
                    nxt = sc[m.end():].lstrip("\n").split("\n")
                    for ln in nxt:  # continuation lines (wrapped box or '#   ' comment)
                        body = re.sub(r"^\s*(#\|?|rem\b|::)", "", ln, flags=re.I).strip(" \t|")
                        if not body or re.match(r"[A-Z][\w ]*:", body) or not re.match(r"\s*(#|rem\b|::)", ln, re.I):
                            break
                        why += " " + body
                print(f"     action {n} ({a.get('type')}): " + (why.strip() or "NO REASON GIVEN (add a 'Why embedded:' line)"))
        if not emb:
            print("     none (fully native)")
        tmp = Report(p)
        STANDARDS_keep = STANDARDS["on"]
        STANDARDS["on"] = False
        check_tree(root, tmp)
        STANDARDS["on"] = STANDARDS_keep
        assume = [f"{w}: {m}" for sev, w, m in tmp.items if "assumption" in m or "is open" in m or "no Studio export" in m]
        try:  # option names marked '?' are known to the plan form of the script
            assume += g.assumption_notes(g.parse_plan(g.to_plan(s, True)[0]))
        except g.PlanError:
            pass
        print("   Assumptions to verify in the Studio:")
        for x in assume:
            print("     " + x)
        if not assume:
            print("     none")
    return rc


def migrate_cmd(src, dst, schema):
    """Switch the format version in the root element; every other byte stays."""
    if schema not in SCHEMA_VERSIONS:
        print(f"ERROR: --schema must be one of {', '.join(SCHEMA_VERSIONS)}")
        return 2
    with open(src, "rb") as f:
        raw = f.read()
    m = re.search(rb'(<baramundiDeployScript\b[^>]*?\bVersion=")([^"]*)(")', raw)
    if not m:
        print(f"ERROR: {src} has no <baramundiDeployScript Version=...> root element")
        return 1
    old = m.group(2).decode("latin-1")
    if old == schema:
        print(f"{src} already has format version {schema}, nothing to do")
        return 0
    if old not in SCHEMA_VERSIONS:
        print(f"ERROR: {src} has format version {old}. migrate only switches between {' and '.join(SCHEMA_VERSIONS)}; "
              "open and save an older script in the Studio first, it upgrades the file.")
        return 1
    data = raw[:m.start(2)] + schema.encode() + raw[m.end(2):]
    print(f"format version {old} -> {schema}; all actions unchanged")
    if schema == "2420":
        print("   [NOTE] Going down: this tool knows no building block or field that exists only in 2620. "
              "If the script was edited in 2026 R2 with new functions, import it into the older Studio and test it.")
    return gate_write(data, dst)


VALUE_OPTS = {"title", "version", "date", "first-name", "last-name", "company", "schema", "template", "specs",
              "recipe", "log-folder", "log-name", "user-file", "why", "script"}
LIST_OPTS = {"set", "var", "exit", "description"}  # --description may repeat: one line each


def parse_opts(argv):
    """-> (positional args, options). --name value, --name=value; --set/--var/--exit may repeat."""
    args, opts, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        i += 1
        if not a.startswith("--"):
            args.append(a)
            continue
        name, eq, val = a[2:].partition("=")
        if name in VALUE_OPTS or name in LIST_OPTS:
            if not eq:
                if i >= len(argv):
                    print(f"ERROR: --{name} needs a value")
                    sys.exit(2)
                val = argv[i]
                i += 1
            if name in LIST_OPTS:
                opts.setdefault(name, []).append(val)
            else:
                opts[name] = val
        else:
            opts[name] = val if eq else True
    return args, opts


def new_cmd(args, opts):
    st = _style()
    try:
        if "recipes" in opts or opts.get("recipe") == "list":
            name = args[0] if args else (opts["recipes"] if isinstance(opts.get("recipes"), str) and opts["recipes"] else None)
            if name:
                print("\n".join(st.recipe_info(name)))
            else:
                for k, (_, what) in st.recipes().items():
                    print(f"  {k:<18} {what}")
                print("Details and values to pass: bds_tool.py new --recipes NAME")
            return 0
        if len(args) != 1:
            print(__doc__)
            return 2
        dst = args[0]
        if os.path.exists(dst) and "force" not in opts:
            print(f"ERROR: {dst} exists, not overwritten (use --force)")
            return 2
        user = st.load_user(opts.get("user-file"), os.path.dirname(os.path.abspath(dst)))
        if dst.lower().endswith(".ps1"):
            text, notes = st.new_powershell(opts, user)
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            print(f"PowerShell skeleton written: {dst}. Put your code into the 'Script Area', then use it in the plan: SCRIPT:< {os.path.basename(dst)}")
        else:
            text, notes = st.new_plan(opts, user)
            with open(dst, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            print(f"plan written: {dst}. Fill the sections, then: bds_tool.py build {dst} TARGET.bds")
        if user.get("file"):
            print(f"   user file: {user['file']}")
        for n in notes:
            print("   [NOTE] " + n)
        return 0
    except st.StyleError as e:
        print(f"ERROR: {e}")
        return 1


def box_cmd(paths):
    st = _style()
    for p in paths:
        n = st.box_file(p)
        print(f"{p}: {n} line(s) re-aligned" if n else f"{p}: boxes are straight")
    return 0


def user_cmd(args, opts):
    st = _style()
    try:
        if "init" in opts:
            path = (opts["init"] if isinstance(opts["init"], str) and opts["init"] else None) or (args[0] if args else None) \
                or os.path.join(os.path.expanduser("~"), st.USER_DIR, st.USER_FILE)
            st.write_user_file(path, opts.get("first-name", ""), opts.get("last-name", ""), opts.get("company", ""), "force" in opts)
            print(f"user file written: {path}")
            return 0
        user = st.load_user(opts.get("user-file"))
        if not user["file"]:
            print("no user file found. Looked in:")
            for c in st.user_file_candidates(opts.get("user-file")):
                print("   " + c)
            print("Create one with: bds_tool.py user --init [PATH] --first-name … --last-name … --company …")
        else:
            print(f"user file: {user['file']}")
            for k in ("first_name", "last_name", "company", "schema", "date_format", "script_template", "powershell_template"):
                if user.get(k):
                    print(f"   {k} = {user[k]}")
        print("standards: " + ("on" if st.standards_on(user) else "off"))
        return 0
    except st.StyleError as e:
        print(f"ERROR: {e}")
        return 1


def tool_version():
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "VERSION"), encoding="utf-8") as f:
            v = f.read().strip()
    except OSError:
        v = "unknown"
    return f"bds_tool {v}, schema {SCHEMA['schema'] if SCHEMA else 'missing'}"


def main(argv):
    for stream in (sys.stdout, sys.stderr):  # never fail on a console that cannot show a character
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    cmd = argv[0] if argv else ""
    args, opts = parse_opts(argv[1:])
    flags = ["--" + k for k in opts]
    reads = {"handover": 1, "specs": 1, "check": None, "explain": None, "summary": 1, "plan": 1, "open": 1, "diff": 2, "migrate": 1, "box": None}
    if cmd in reads:  # input files must exist: a clear line instead of a traceback
        given = args if reads[cmd] is None else args[:reads[cmd]]
        missing = [a for a in given if not os.path.exists(a)]
        if missing:
            for a in missing:
                print(f"file not found: {a} (current folder: {os.getcwd()})", file=sys.stderr)
            return 2
    if cmd == "--version":
        print(tool_version())
        return 0
    if cmd == "new":
        return new_cmd(args, opts)
    if cmd == "user":
        return user_cmd(args, opts)
    if cmd == "box" and args:
        return box_cmd(args)
    set_standards("no-standards" in opts, os.path.dirname(os.path.abspath(args[-1])) if args else None)
    STANDARDS["template"] = "as-template" in opts  # check --as-template: placeholders are expected
    STANDARDS["ssa"] = "ssa" in opts  # check --ssa: script runs as a server-side action
    if cmd == "summary" and args:
        return summary_cmd(args)
    if cmd == "migrate" and len(args) == 2 and opts.get("schema"):
        return migrate_cmd(args[0], args[1], opts["schema"])
    if cmd == "check" and args:
        rc = 0
        for p in args:
            rep = check_file(p)
            if not rep.errors() and not _is_plan(p):
                for n in assumption_notes_of(p):
                    rep.add("NOTE", "Assumption", n)
            rep.print()
            rc |= 1 if rep.errors() else 0
        return rc
    if cmd in ("save", "encode") and len(args) == 2:
        return save(args[0], args[1], "--keep-lastchange" in flags)
    if cmd == "open" and len(args) == 2:
        return open_bds(args[0], args[1])
    if cmd == "build" and len(args) == 2:
        return build_cmd(args[0], args[1], "--keep-lastchange" in flags, opts.get("schema"), "--no-backup" not in flags)
    if cmd == "plan" and len(args) in (1, 2):
        dst = args[1] if len(args) == 2 else os.path.splitext(args[0])[0] + ".bdsplan"
        return plan_cmd(args[0], dst, "--normalize" in flags)
    if cmd == "explain" and args:
        return explain_cmd(args)
    if cmd == "specs" and len(args) == 1:
        rep = specs_check(args[0], opts.get("script"))
        rep.print()
        return 1 if rep.errors() else 0
    if cmd == "handover" and len(args) == 1:
        rep = handover_check(args[0], opts.get("script"), opts.get("specs"))
        rep.print()
        return 1 if rep.errors() else 0
    if cmd == "diff" and len(args) == 2:
        return diff_cmd(args[0], args[1])
    if cmd == "fields" and len(args) <= 1:
        print("\n".join(_gen().fields(args[0] if args else None)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
