#!/usr/bin/env python3
"""Inventory: give every Markdown file in the repo exactly ONE role and ONE home in the programme map.

The programme map is `_Curriculum/PROGRAMME.md` (course ids such as B3-OS, M1-AALG, TRK-PLATFORM).
This is a FIRST PASS by folder and filename rules; each course rebuild refines its own rows.

  python tools/map_roles.py            write 00_CURRICULUM/audit/file_roles.csv and print a summary
  python tools/map_roles.py --gaps     also list files whose assignment is low-confidence

Columns: path, role, course, confidence, note
  role        lecture | lab | exercise | project | reference | index | practice-log | meta | archive
  course      a programme id from PROGRAMME.md, a track id (TRK-*), a practice id (PRACTICE-*), META or ARCHIVE
  confidence  high (folder clearly owns the topic) | medium (folder rule, plausible) | low (needs a human look)
"""
import csv, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SKIP_DIRS = {"node_modules", ".git", ".kimchi", ".claude", "dist", "__pycache__", "test-results", "playwright-report",
             "allure-results", "allure-report", ".manifest"}

# _Curriculum course folder -> programme id (see PROGRAMME.md)
CSE_TO_PROGRAMME = {
    "CSE101": "B1-DISC", "CSE102": "B1-PROG", "CSE103": "B2-LA", "CSE104": "B1-ARCH",
    "CSE201": "B2-ADS", "CSE202": "B2-ADS", "CSE203": "B4-PROB", "CSE204": "B2-ARCHLAB", "CSE205": "B2-SE",
    "CSE206": "B2-FPV",
    "CSE301": "B5-ELEC-OOD", "CSE302": "B3-DB", "CSE303": "B4-TCS", "CSE304": "B5-NUM",
    "CSE401": "B3-OS", "CSE402": "B4-NET", "CSE403": "B3-SEC", "CSE404": "B5-ELEC-IR",
    "CSE501": "TRK-FRONTEND", "CSE502": "TRK-FRONTEND", "CSE503": "TRK-FRONTEND", "CSE504": "TRK-FRONTEND",
    "CSE601": "TRK-BACKEND", "CSE602": "TRK-BACKEND", "CSE603": "TRK-PLATFORM", "CSE604": "TRK-BACKEND",
    "CSE701": "MS-SWTECH", "CSE702": "MS-DSYS", "CSE703": "M1-AI", "CSE704": "M1-AALG",
    "CSE801": "B6-THESIS", "CSE802": "B5-ELEC-HCI", "CSE803": "B-SOFTSKILLS", "CSE804": "PRACTICE-INTERVIEW",
}

# top-level folder -> (default course, default role, confidence)
FOLDER_RULES = {
    "02_Data_Structures": ("B2-ADS", "lecture", "high"),
    "03_Algorithms": ("B2-ADS", "lecture", "high"),
    "04_Patterns_Templates": ("B2-ADS", "lecture", "medium"),
    "05_Problem_Solving": ("PRACTICE-ADS", "exercise", "high"),
    "06_OOP_Design": ("B5-ELEC-OOD", "lecture", "medium"),
    "07_Modern_Java": ("B1-PROG", "lecture", "medium"),
    "08_SQL": ("B3-DB", "lecture", "high"),
    "09_Career_Reference": ("PRACTICE-INTERVIEW", "reference", "medium"),
    "10_Enterprise_Systems": ("TRK-BACKEND", "lecture", "medium"),
    "12_Daily_Practice": ("PRACTICE-ADS", "practice-log", "high"),
    "13_Developer_Essentials": ("B2-SE", "lecture", "low"),
    "14_Mental_Models": ("B2-ADS", "reference", "medium"),
    "15_React_Frontend": ("TRK-FRONTEND", "lecture", "high"),
    "16_JavaScript": ("TRK-FRONTEND", "lecture", "high"),
    "17_TypeScript": ("TRK-FRONTEND", "lecture", "high"),
    "18_CSS_Complete": ("TRK-FRONTEND", "lecture", "high"),
    "19_Frontend_Integration": ("TRK-FRONTEND", "lecture", "high"),
    "20_Interview_Mastery": ("PRACTICE-INTERVIEW", "exercise", "high"),
    "21_SDET_Playwright_Automation": ("TRK-SDET", "lecture", "high"),
    "22_DevOps": ("TRK-PLATFORM", "lecture", "high"),
    "23_Mobile_Dev_And_Testing": ("TRK-MOBILE", "lecture", "high"),
    "24_Advanced_API_Testing": ("TRK-SDET", "lecture", "high"),
    "25_Python_ML_DL_NLP": ("MS-DATA", "lecture", "medium"),
    "26_Weekend_SDET_Track": ("TRK-SDET", "practice-log", "high"),
    "00_CONTEXT": ("META", "meta", "high"),
    "00_CURRICULUM": ("META", "meta", "medium"),
    "01_Getting_Started": ("META", "index", "medium"),
    "_archive": ("ARCHIVE", "archive", "high"),
    "tools": ("META", "meta", "high"),
}

# filename/path overrides: (regex on repo-relative path, course, role, confidence, note) — first match wins
OVERRIDES = [
    (r"/00_INDEX\.md$|/README\.md$|/CONTEXT\.md$|/00_START_HERE\.md$", None, "index", "high", "folder index"),
    (r"^22_DevOps/internals/I0[1-4]_", "B3-OS", "lecture", "high", "kernel chapter: canonical in OS; also read by TRK-PLATFORM"),
    (r"^22_DevOps/internals/I0[5-9]_|^22_DevOps/internals/I1[0-4]_", "TRK-PLATFORM", "lecture", "high", "platform internals"),
    (r"^22_DevOps/16_Linux_Administration", "B3-OS", "lab", "medium", "Linux practice for OS; also platform"),
    (r"^22_DevOps/(04|05|06|07|08|09|10|11|14|15)_", "B4-NET", "lecture", "high", "networking chapter: canonical in networks course"),
    (r"^22_DevOps/(12|13)_", "TRK-PLATFORM", "lecture", "medium", "applied networking"),
    (r"^22_DevOps/(BOOKS|SENIOR_READINESS)\.md$", "TRK-PLATFORM", "reference", "high", "track reading map / assessment"),
    (r"^22_DevOps/22_PROBLEM_SETS", "TRK-PLATFORM", "exercise", "high", ""),
    (r"^21_SDET_Playwright_Automation/labs/", "TRK-SDET", "lab", "high", ""),
    (r"^21_SDET_Playwright_Automation/(challenges|career)/", "TRK-SDET", "exercise", "medium", ""),
    (r"^07_Modern_Java/Ch\d+[a-z]?_SB_|^07_Modern_Java/.*(Spring|JPA|Microservice|Security_Part|Web_Part|Data_Part)", "TRK-BACKEND", "lecture", "high", "Spring/enterprise Java"),
    (r"^07_Modern_Java/.*(Concurren|Thread|JVM|Virtual_Threads|Memory_Model|GC)", "TRK-BACKEND", "lecture", "medium", "JVM/concurrency (CSE604)"),
    (r"^07_Modern_Java/.*(OS_Fundamentals)", "B3-OS", "reference", "medium", "OS overview inside Java module"),
    (r"^13_Developer_Essentials/(01_Git|06_Testing|05_Clean_Code|14_Code_Review|13_Agile|11_Production_Code)", "B2-SE", "lecture", "medium", "software-engineering basics"),
    (r"^13_Developer_Essentials/(02_Linux_CLI)", "B3-OS", "reference", "medium", "short pointer; canonical OS/Linux elsewhere"),
    (r"^13_Developer_Essentials/(03_Docker|04_CICD|12_Monitoring|15_Cloud|16_IaC|18_Backend_Cloud)", "TRK-PLATFORM", "reference", "high", "short pointer; canonical in 22_DevOps"),
    (r"^13_Developer_Essentials/(17_Servers_Ports_Networking)", "B4-NET", "reference", "medium", "short pointer"),
    (r"^13_Developer_Essentials/(19_Concurrency)", "B3-OS", "lecture", "medium", "concurrency models: used by OS synchronisation"),
    (r"^13_Developer_Essentials/(07_API_Design|09_System_Design)", "TRK-BACKEND", "lecture", "medium", ""),
    (r"^13_Developer_Essentials/(08_Security)", "B3-SEC", "lecture", "medium", ""),
    (r"^13_Developer_Essentials/(10_Dev_Tools)", "B2-SE", "reference", "medium", ""),
    (r"^13_Developer_Essentials/Reality_Checks", "B2-SE", "reference", "low", "mixed-topic reality checks"),
    (r"^20_Interview_Mastery/Problem_Sets_DSA/", "PRACTICE-ADS", "exercise", "high", ""),
    (r"^20_Interview_Mastery/Problem_Sets_SQL/", "B3-DB", "exercise", "high", "SQL exercise sheets"),
    (r"^25_Python_ML_DL_NLP/0[12]", "B1-PROG", "lecture", "medium", "Python language"),
    (r"^25_Python_ML_DL_NLP/.*(MLOps|LLM|RAG|Production)", "TRK-ML-ENG", "lecture", "medium", ""),
    (r"^06_OOP_Design/.*(System_Design|LLD|Distributed)", "TRK-BACKEND", "lecture", "low", "system design"),
    (r"^10_Enterprise_Systems/09_Distributed_Patterns", "MS-DSYS", "lecture", "medium", "distributed patterns"),
    (r"^10_Enterprise_Systems/01[bc]_D", "MS-SWTECH", "lecture", "medium", "domain-driven design"),
    (r"^03_Algorithms/.*(Network_Flow|Randomi|Approximation|np_hard)", "M1-AALG", "lecture", "medium", "graduate-level algorithms topic"),
    (r"^00_CURRICULUM/PROJECTS/", "B5-PRAK", "project", "medium", ""),
    (r"^00_CURRICULUM/(EXAM_BANK)", "PRACTICE-ADS", "exercise", "low", "mixed exam bank"),
    (r"^(00_MASTER_INDEX|WHERE_TO_START|00_TEXTBOOK_PREFACE|PATH_FRONTEND|PATH_JAVA_BACKEND)\.md$", "META", "index", "high", "superseded by START_HERE.md"),
    (r"^(START_HERE)\.md$", "META", "index", "high", "single entry point"),
    (r"^(AGENTS|AGENT_HANDOFF|knowledge_extraction_agent\.prompt)\.md$", "META", "meta", "high", "agent instructions"),
]


def md_files():
    for d, dirs, fs in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
        for f in fs:
            if f.endswith(".md"):
                yield os.path.relpath(os.path.join(d, f), ROOT).replace("\\", "/")


def classify(rel):
    top = rel.split("/")[0]
    course, role, conf, note = None, None, None, ""
    for pat, c, r, cf, n in OVERRIDES:
        if re.search(pat, rel):
            course, role, conf, note = c, r, cf, n
            break
    m = re.match(r"_Curriculum/S0\d/(CSE\d{3})", rel)
    if m:
        c = CSE_TO_PROGRAMME.get(m.group(1), "META")
        sub = rel.split("/")[3] if rel.count("/") >= 4 else ""
        kind = {"labs": "lab", "exercises": "exercise", "exam": "exercise", "project": "project", "reference": "reference"}.get(sub)
        return c, (kind or role or ("index" if rel.endswith("README.md") else "lecture")), "high", note or f"course folder {m.group(1)}"
    if rel.startswith("_Curriculum/"):
        return "META", role or "meta", "high", note or "curriculum infrastructure"
    if course is None and role is not None:          # index override without a course: inherit folder course
        course = FOLDER_RULES.get(top, ("META",))[0]
    if course is None:
        if top in FOLDER_RULES:
            course, role, conf = FOLDER_RULES[top]
        elif "/" not in rel:
            course, role, conf = "META", "index", "low"
        else:
            course, role, conf, note = "META", "meta", "low", "no rule matched"
    return course, role, conf, note


def main():
    rows = [(rel, *classify(rel)) for rel in sorted(md_files())]
    out = os.path.join(ROOT, "00_CURRICULUM", "audit", "file_roles.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["path", "course", "role", "confidence", "note"]); w.writerows(rows)
    from collections import Counter
    print(f"{len(rows)} files assigned -> {os.path.relpath(out, ROOT)}")
    print("by role:", dict(Counter(r[2] for r in rows)))
    print("by confidence:", dict(Counter(r[3] for r in rows)))
    by_course = Counter(r[1] for r in rows)
    print("by course:")
    for c, n in sorted(by_course.items()):
        print(f"  {c:<20} {n}")
    if "--gaps" in sys.argv:
        print("\nlow-confidence rows:")
        for r in rows:
            if r[3] == "low":
                print("  ", r[0], "->", r[1], r[4])


if __name__ == "__main__":
    main()
