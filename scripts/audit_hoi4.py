#!/usr/bin/env python3
"""Аудит HOI4-мода: парс-баги + фан-метрики. Юз: python3 audit_hoi4.py <корень>
Ивенты — только по определениям в col-0; зеркала локали ru/en не дубли;
ванильные refs не флагать."""
import re, os, sys
from collections import Counter

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."

def read(p):
    try:
        return open(p, encoding="utf-8-sig", errors="replace").read()
    except OSError:
        return ""

def strip_comments(t):
    return "\n".join(l.split("#", 1)[0] for l in t.splitlines())

issues = []

for top in ("common", "events", "history", "interface", "map"):
    d = os.path.join(ROOT, top)
    if not os.path.isdir(d):
        continue
    for dp, _, fs in os.walk(d):
        for f in fs:
            if not f.endswith(".txt"):
                continue
            t = strip_comments(read(os.path.join(dp, f)))
            if t.count("{") != t.count("}"):
                issues.append(f"[BRACE] {os.path.join(dp, f)}: {{={t.count('{')} }}={t.count('}')}")

def def_ids(folder, pat):
    found = []
    d = os.path.join(ROOT, folder)
    if not os.path.isdir(d):
        return found
    for dp, _, fs in os.walk(d):
        for f in fs:
            if not f.endswith(".txt"):
                continue
            t = strip_comments(read(os.path.join(dp, f)))
            found += [(m.group(1), f) for m in re.finditer(pat, t, re.M)]
    return found

focuses = def_ids("common/national_focus", r"focus\s*=\s*\{\s*\n\s*id\s*=\s*(\S+)")
events   = def_ids("events", r"^(?:country_event|news_event|state_event)\s*=\s*\{\s*\n?\s*id\s*=\s*(\S+)")
for label, ids in (("focus", focuses), ("event", events)):
    for i, n in Counter(x for x, _ in ids).items():
        if n > 1:
            issues.append(f"[DUP {label}] {i} x{n}: {sorted({f for x, f in ids if x == i})}")

for dp, _, fs in os.walk(os.path.join(ROOT, "localisation")):
    for f in fs:
        if f.endswith(".yml") and not open(os.path.join(dp, f), "rb").read(3).startswith(b"\xef\xbb\xbf"):
            issues.append(f"[LOC no BOM] {os.path.join(dp, f)}")

all_ev = ""
ev_dir = os.path.join(ROOT, "events")
if os.path.isdir(ev_dir):
    for f in os.listdir(ev_dir):
        if f.endswith(".txt"):
            all_ev += strip_comments(read(os.path.join(ev_dir, f)))
n_ev = len(re.findall(r"^(?:country_event|news_event)\s*=\s*\{", all_ev, re.M))
n_opt = len(re.findall(r"\boption\s*=\s*\{", all_ev))
n_iso = all_ev.count("is_triggered_only = yes")
n_mtth = len(re.findall(r"mean_time_to_happen", all_ev))

all_fx = ""
fx_dir = os.path.join(ROOT, "common/national_focus")
for dp, _, fs in os.walk(fx_dir) if os.path.isdir(fx_dir) else []:
    for f in fs:
        if f.endswith(".txt"):
            all_fx += strip_comments(read(os.path.join(dp, f)))
n_fx = len(re.findall(r"focus\s*=\s*\{\s*\n\s*id\s*=", all_fx))
costs = Counter(int(x) for x in re.findall(r"\bcost\s*=\s*(\d+)", all_fx))
n_aiwd = all_fx.count("ai_will_do")
eff = Counter(re.findall(r"^\t\t\t(\w+)\s*=", all_fx, re.M))
mech = sum(v for k, v in eff.items() if k not in {"country_event", "set_country_flag",
          "custom_effect_tooltip", "if", "else", "hidden_effect", "limit"})
tot_eff = sum(eff.values())

print(f"== {ROOT} ==")
print(f"ивенты {n_ev} | фокусы {n_fx} | опций/ивент {n_opt / max(n_ev, 1):.1f} | "
      f"iso-only {n_iso / max(n_ev, 1) * 100:.0f}% | mtth {n_mtth} | "
      f"ai_will_do {n_aiwd / max(n_fx, 1) * 100:.0f}%")
print(f"cost (дни=x7): {dict(sorted(costs.items()))}")
print(f"механич. эффектов: {mech}/{tot_eff} = {mech / max(tot_eff, 1) * 100:.0f}%")
print(f"проблем: {len(issues)}")
for i in issues[:60]:
    print(" ", i)
if len(issues) > 60:
    print(f"  ...ещё {len(issues) - 60}")
