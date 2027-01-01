#!/usr/bin/env python3
"""Rebuilds a public list of nursing jobs, state by state, from the file NursingJobs.Now publishes: README.md, one page per
state, per city, per employer and per specialty (per start month for travel contracts), and the same rows as data. Standard
library only.

    LIST=rn|np|lpn|cna|travel-jobs|per-diem python3 update.py

Which jobs are on it, their order, pay and addresses come from that file (https://nursingjobs.now/nurse-jobs-by-state.json).
This script only lays them out, and writes nothing when the file looks broken, so the last good list stays.

THE FRONT PAGE ENDS AT 90,000 CHARACTERS. An AI assistant reads the first 100,000 of a page and no more, so a longer one
hides its own end from the people asking (29 Dec 2026). The state pages hold every row.
"""
import calendar
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter

SITE = "https://nursingjobs.now"
OWNER = "founden-bot"
ROOT = os.environ.get("ROOT", os.path.dirname(os.path.abspath(__file__)))
README_CHARS = 90_000
FEWEST = 400        # fewer jobs than this is a broken file, not a list
FEWEST_STATES = 40
OWN_PAGE = 5        # an employer, a specialty or a start month has its own page from this many jobs
PAGE_ROWS = 150     # rows of a page that spans the country
CITIES_SHOWN = 60   # cities the front page names; each state's page names all of its own
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

LISTS = {
    "rn": {
        "repo": "Registered-Nurse-Jobs-2027", "file": "rn", "tag": "rn-jobs-list",
        "title": "Registered Nurse (RN) Jobs by State, 2027", "what": "registered nurse jobs", "short": "RN Jobs",
        "intro": "Open registered nurse jobs at US hospitals, clinics, home health and hospice companies, by state and by specialty, with the pay each posting states.",
        "before": "Your license has to be valid where the patients are: a compact (multistate) RN license covers the compact states, and any other state asks for its own. Read the posting for the shift, the experience it asks for and whether it wants a BSN.",
        "alert": "alert=registered-nurse%2Frole", "wages": ("What registered nurses earn, state by state", "/salaries/registered-nurse"),
        "guides": [
            ("Which specialties pay the most", "/highest-paying-nursing-specialties"),
            ("Changing specialty? Jobs that train you for the OR, ICU or ER", "/paid-training-healthcare-jobs/nurses"),
            ("Sign-on bonuses compared, with what you pay back if you leave", "/sign-on-bonus-comparison"),
            ("The nurse license compact, state by state", "/nurse-compact-states"),
            ("Nurse interview questions, with answers", "/nurse-interview-questions"),
            ("Travel contract or staff job: what each pays", "/travel-or-staff"),
            ("Free practice tests: ACLS, telemetry, stroke scale and more", "/nursing-exam-prep"),
        ],
    },
    "lpn": {
        "repo": "LPN-LVN-Jobs-2027", "file": "lpn", "tag": "lpn-jobs-list",
        "title": "LPN and LVN Jobs by State, 2027", "what": "LPN and LVN jobs", "short": "LPN and LVN Jobs",
        "intro": "Open jobs for licensed practical nurses (LPN), called licensed vocational nurses (LVN) in Texas and California: nursing homes, clinics, hospitals, home health and private duty, by state, with the pay each posting states.",
        "before": "LPN and LVN are the same license under two names. It has to be valid where the patients are: a compact (multistate) license covers the compact states. Read the posting for the shift, IV certification and the experience it asks for.",
        "alert": "alert=licensed-practical-nurse%2Frole", "wages": ("What LPNs and LVNs earn, state by state", "/salaries/licensed-practical-nurse"),
        "guides": [
            ("2027 LPN travel pay, hospital wages and bonuses", "/2027/lpn-travel-and-staff-pay-2027"),
            ("Travel contract or staff job: what each pays", "/travel-or-staff"),
            ("Hospitals that hire LPNs", "/hospitals-hiring-lpns"),
            ("Agencies with travel contracts for LPNs", "/lpn-travel-agencies"),
            ("Free NCLEX-PN practice test, every answer explained", "/nclex-pn-practice-test"),
            ("Employers that pay for nursing school", "/tuition-reimbursement-and-student-loan-help"),
            ("The nurse license compact, state by state", "/nurse-compact-states"),
        ],
    },
    "np": {
        "repo": "Nurse-Practitioner-Jobs-2027", "file": "np", "tag": "np-jobs-list",
        "title": "Nurse Practitioner (NP) Jobs by State, 2027", "what": "nurse practitioner jobs", "short": "Nurse Practitioner Jobs",
        "intro": "Open nurse practitioner jobs at US hospitals, clinics, primary care and mental health practices, by state and by specialty (family, psychiatric, acute care and more), with the pay each posting states.",
        "before": "What a nurse practitioner may do without a doctor's agreement differs from state to state, and so does the license: the nurse license compact covers your RN license, never the NP one. Many postings ask for a board certification (FNP, PMHNP, AGACNP) and a DEA registration, so read which.",
        "alert": "alert=nurse-practitioner%2Frole", "wages": ("What nurse practitioners earn, state by state", "/salaries/nurse-practitioner"),
        "guides": [
            ("CRNA jobs and locum anesthesia hourly pay ($175/hr median)", "/locum-crna-jobs"),
            ("CRNA posted hourly pay by state", "/occupations/crna"),
            ("Fellowships for new nurse practitioners", "/nurse-practitioner-and-pa-fellowships"),
            ("Travel contract or staff job: what each pays a nurse practitioner", "/travel-or-staff/nurse-practitioners"),
            ("Sign-on bonuses compared, with what you pay back if you leave", "/sign-on-bonus-comparison"),
            ("Employers that help pay back student loans", "/tuition-reimbursement-and-student-loan-help"),
        ],
    },
    "cna": {
        "repo": "CNA-and-Patient-Care-Tech-Jobs-2027", "file": "cna", "tag": "cna-jobs-list",
        "title": "CNA and Patient Care Technician Jobs by State, 2027", "what": "CNA and patient care technician jobs", "short": "CNA and Patient Care Tech Jobs",
        "intro": "Open jobs for certified nursing assistants (CNA) and patient care technicians (PCT): nursing homes, hospitals, hospice and home care, by state, with the pay each posting states.",
        "before": "A CNA certificate is kept on one state's nurse aide registry, and most states let you move it to theirs. Many hospitals hire patient care technicians who are in nursing school or train them on the job, so read what the posting asks for.",
        "alert": "kind=nursing-assistants", "wages": ("What nursing assistants earn, state by state", "/salaries/certified-nursing-assistant"),
        "guides": [
            ("2027 CNA and healthcare minimum wage raises by state (including CA SB 525)", "/nursing-minimum-wage-2027"),
            ("No certificate yet? Employers that train you and pay you meanwhile", "/paid-training-healthcare-jobs/nursing-assistants"),
            ("Hospitals that hire nursing assistants", "/hospitals-hiring-cnas"),
            ("How to get your CNA certificate, state by state", "/cna-certification-by-state"),
            ("Free CNA practice test, with answers", "/cna-practice-test"),
            ("From CNA to RN: the bridge programs", "/cna-to-rn-bridge"),
            ("Employers that pay for nursing school", "/tuition-reimbursement-and-student-loan-help"),
        ],
    },
    "per-diem": {
        "repo": "Per-Diem-PRN-Nurse-Jobs-2027", "file": "per-diem", "tag": "per-diem-jobs-list",
        "title": "Per Diem and PRN Nurse Jobs by State, 2027", "what": "per diem and PRN jobs", "short": "Per Diem and PRN Nurse Jobs", "prefix": "Per Diem (PRN) ",
        "labels": {"nurses": "RNs and LPNs", "nursing-assistants": "Nursing assistants and technicians", "nurse-practitioners": "Nurse practitioners, PAs and CRNAs"},
        "intro": "Open per diem and PRN jobs for RNs, LPNs, nursing assistants and nurse practitioners at US hospitals, clinics, home health and hospice companies, by state and by specialty, with the hourly pay each posting states.",
        "before": "Per diem, PRN, casual and as needed mean the same thing: you work the shifts the employer needs and you agree to, usually without health insurance and without a promised number of hours. Read the posting for how many shifts a month it asks for, whether weekends and holidays are among them, and how much experience it wants. Some titles below do not say per diem: the posting itself does.",
        "alert": "alert=prn", "wages": ("What per diem and PRN jobs pay, by kind of work", "/prn-jobs"),
        "guides": [
            ("Apps and agencies with per diem shifts, compared", "/per-diem-nursing-apps"),
            ("Extra pay for nights, evenings and weekends", "/shift-differentials"),
            ("Float pool jobs, with the pay in the postings", "/float-pool-nursing-jobs"),
            ("Jobs where you pick your own shifts", "/self-scheduling-nurse-jobs"),
            ("Part-time nursing jobs", "/part-time-healthcare-jobs"),
            ("The nurse license compact, state by state", "/nurse-compact-states"),
        ],
    },
    "travel-jobs": {
        "repo": "Travel-Nurse-Jobs-2027", "file": "travel", "tag": "travel-jobs-list",
        "title": "Travel Nurse Jobs by State, 2027", "what": "travel nurse jobs", "short": "Travel Nurse Jobs", "prefix": "Travel ",
        "labels": {"nurses": "RNs and LPNs", "nurse-practitioners": "Nurse practitioners"},
        "intro": "Open travel nurse contracts for RNs, LPNs and nurse practitioners, by state, specialty, agency and start month, with the weekly pay, the weeks and the hours each posting states.",
        "before": "A weekly figure is the gross an agency posts: taxable hourly pay plus money for housing and meals, which is tax-free only for a nurse who keeps and pays for a home elsewhere. Compare contracts by what an hour worked pays, since $2,600 for 48 hours is less an hour than $2,200 for 36.",
        "alert": "alert=travel", "wages": ("What travel nurses earn, state by state", "/travel-nurse-pay"),
        "guides": [
            ("Travel contract vs. permanent hospital staff pay by state", "/travel-or-staff"),
            ("Is this offer fair? Check it against its state and specialty", "/travel-nurse-offer-check"),
            ("Travel nurse agencies compared", "/travel-nurse-agencies"),
            ("What the housing and meal money can be, by place", "/travel-nurse-stipends"),
            ("Do you have a tax home?", "/travel-nurse-tax-home-calculator"),
            ("Skills tests agencies ask for, to practice free", "/travel-nurse-skills-tests"),
            ("The nurse license compact, state by state", "/nurse-compact-states"),
        ],
    },
}
OTHERS = [
    ("rn", None), ("np", None), ("travel-jobs", None), ("per-diem", None), ("lpn", None), ("cna", None),
    (None, ("Travel vs. staff hospital wages across all 5 licenses (RN, LPN, NP, CRNA, CNA)", "Travel-to-Staff-Nurse-Jobs-2027")),
    (None, ("Nurse sign-on bonuses, with the amount and how long you must stay", "Nurse-Sign-On-Bonuses-by-State-2027")),
    (None, ("New grad nurse jobs and residencies", "2027-New-Grad-Nurse-Jobs")), (None, ("Nurse externships and student nurse jobs", "Summer-2027-Nurse-Externships")),
    (None, ("Paid RN training programs (Periop 101, ICU, ER)", "RN-Specialty-Training-Programs-2027")), (None, ("Paid CNA training", "Paid-CNA-Training-by-State-2027")), (None, ("Remote nursing jobs", "Remote-Nursing-Jobs")), (None, ("Nurse hiring events and job fairs", "Nurse-Hiring-Events")),
]


def public(repo):
    """Whether a list of ours can be opened: a new one is named here before GitHub has made it, and a link waits for its page."""
    try:
        urllib.request.urlopen(urllib.request.Request(f"https://raw.githubusercontent.com/{OWNER}/{repo}/main/README.md", method="HEAD"), timeout=20).close()
    except urllib.error.HTTPError as e:
        return e.code != 404
    except OSError:
        return True
    return True


def text(value):
    """A title or a name as one plain table cell: no table, link, emphasis or template marks of its own."""
    value = re.sub(r"\s+", " ", str(value or "")).strip()
    value = value.replace("|", "/").replace("[", "(").replace("]", ")").replace("{", "(").replace("}", ")")
    value = value.replace("<", "").replace(">", "").replace("`", "'").replace("\u2014", "-")
    return re.sub(r"([*_~#\\])", r"\\\1", value)


def towns(where, code):
    """The cities of one state a row names: "Houston, TX", "Kansas City and Lee's Summit, MO", "Shelton, Wallingford and 1 more, CT"."""
    m = re.fullmatch(r"(.+), " + code + r"(?: and \d+ more.*)?", where)
    return [t for t in re.split(r", | and ", m.group(1)) if t and not re.fullmatch(r"\d+ more", t)] if m else []


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def day(iso, year=False):
    d = dt.date.fromisoformat(iso)
    year = year or abs((dt.date.today() - d).days) > 300
    return f"{d.strftime('%b')} {d.day}{', ' + str(d.year) if year else ''}"


def pay(job):
    """The posting's own pay line, in plain dashes."""
    return text((job["pay"] or "").replace("–", "-").replace("\\", ""))


def usd(n):
    return f"${n:,.2f}"


def capital(name):
    return name[:1].upper() + name[1:]


def headed(name):
    """A specialty as a title writes it: "ICU Nurse", "Labor and Delivery Nurse"."""
    return re.sub(r"(?<![A-Za-z])(?!and |of )[a-z]", lambda m: m.group().upper(), name)


def across(codes):
    """How many states, the District of Columbia said apart."""
    n = len(set(codes) - {"DC"})
    return f"{n} state{'s' if n != 1 else ''}" + (" and Washington, DC" if "DC" in codes and n else "")


def names(items, n):
    return ", ".join(items[:n]) + (" and others" if len(items) > n else "")


def main():
    kind = os.environ.get("LIST")
    if kind not in LISTS:
        sys.exit(f"LIST must be one of {', '.join(LISTS)}")
    me, travel = LISTS[kind], kind == "travel-jobs"
    source = os.environ.get("SOURCE") or f"{SITE}/nurse-jobs-by-state.json?list={me['file']}"
    if source.startswith("http"):
        req = urllib.request.Request(source, headers={"User-Agent": "nursingjobsnow-public-list/1.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            doc = json.load(r)
    else:
        with open(source) as f:
            doc = json.load(f)

    def link(url):
        base, _, section = (url if url.startswith("http") else SITE + url).partition("#")
        return f"{base}{'&' if '?' in base else '?'}utm_source=github&utm_medium={me['tag']}{'#' + section if section else ''}"

    def tagged(url, campaign):
        return link(url + ("&" if "?" in url else "?") + "utm_campaign=" + campaign)

    def schedule_table():
        """Use the date finder's own group counts and pay, never the sample of jobs below."""
        if kind not in ("rn", "lpn", "travel-jobs"):
            return []
        rows = [r for r in doc.get("travel_schedules", []) if r["day"] >= doc["read"]]
        if not rows:
            return []
        # The site orders each license by number of openings. Keep the table short
        # and show the actual dates in calendar order, including smaller LPN groups.
        choices = [item for license in ("rn", "lpn") for item in [r for r in rows if r["license"] == license][:6]]
        table = ["## Compare travel contracts with the same weekly hours", "",
                 "The busiest schedules in the start date search, including jobs outside this list. Open a date to choose a state or shift and save a contract.", "",
                 "| First day | License | Hours a week | Open contracts | Median weekly package |",
                 "|---|---|---:|---:|---:|"]
        for r in sorted(choices, key=lambda x: (x["day"], x["license"], x["hours"])):
            url = tagged(r["url"], "travel-hours") + "#results"
            when = day(r["day"], year=True)
            sources = "agency" if r["agencies"] == 1 else "agencies"
            package = f"{r['weekly']} ({r['rates']} rates, {r['agencies']} {sources})" if r.get("weekly") else ""
            label = r["license"].upper()
            table.append(f"| [{when}]({url}) | {label} | {r['hours']} | {r['count']:,} | {package} |")
        return [*table, "", "Each agency, job title and weekly rate counts once. Ranges count at their midpoint. Blank cells mean too few rates. Packages may include stipends. Check each start and the onboarding deadline with the agency.", ""]

    def local_schedules(state):
        examples = [r for r in doc.get("state_schedules", []) if r["state"] == state and r["day"] >= doc["read"]]
        if not examples:
            return []
        result = ["## Travel contracts by start date", ""] if travel else ["One schedule from these dates", ""]
        for r in examples:
            count = r["count"]
            label = f"{count:,} {r['license'].upper()} contract" + ("s" if count != 1 else "")
            when = day(r["day"], year=True)
            url = tagged(r["url"], "travel-hours") + "#results"
            median = f" · Median package {r['weekly']}/week across {r['rates']} distinct rates" if r.get("weekly") else ""
            result.append(f"- [{label} starting {when} at {r['hours']} hours a week]({url}){median}")
        return [*result, ""]

    def travel_dates(state=None):
        if kind not in ("rn", "lpn"):
            return []
        license_name = "RN" if kind == "rn" else "LPN and LVN"
        windows = [w for w in doc.get("travel_windows", []) if w.get("state") == state and w["to"] >= doc["read"]]
        if not windows:
            if state or "travel_windows" in doc:
                return []
            finder = tagged("/nursing-jobs-by-start-date?type=travel&license=" + kind, "license-starts")
            return [f"[Find travel {license_name} contracts by start date]({finder})", ""]
        heading = f"## Travel {license_name} starts" + (" in " + state if state else "")
        result = [heading, "", "Choose a first day of work. Confirm the onboarding deadline with the agency.", ""]
        for window in windows[:4]:
            start, end = max(window["from"], doc["read"]), window["to"]
            dates = day(end, year=True) if start == end else f"{day(start)} to {day(end, year=True)}"
            count = window["count"]
            label = f"{count:,} contract" + ("s" if count != 1 else "")
            result.append(f"- [{dates}]({tagged(window['url'], 'license-starts')}) · {label}")
        return [*result, ""]

    def remote_projects():
        if kind not in ("rn", "lpn", "np"):
            return []
        projects = doc.get("projects") or []
        hub = tagged("/remote-clinical-ai-jobs", "us-clinical-openings")
        if not projects:
            return [f"[Check remote clinical AI projects by nursing license]({hub})", ""]
        result = ["## Remote clinical AI projects", "",
                  "Open to US applicants. Check each listing for required experience, state restrictions and hours.", ""]
        for project in projects:
            name = text(project["title"])
            company = text(project["platform"])
            url = tagged(project["url"], "us-clinical-openings")
            pay = text(project["pay"]) or "Rate not listed"
            result.append(f"- [{name}]({url}) · {company} · {pay}")
        return [*result, "", f"[Compare the posted rates and estimate income for your hours]({hub})", ""]

    # One state holds one entry per group (nursing assistants and patient care technicians are two).
    states, jobs = {}, {}
    for g in doc["groups"]:
        g["name"] = me.get("labels", {}).get(g["group"], g["name"])
        for s in g["states"]:
            here = states.setdefault(s["code"], {"code": s["code"], "name": s["name"], "slug": s["slug"], "groups": []})
            here["groups"].append({**s, "group": g["group"], "label": g["name"]})
            for j in s["jobs"]:
                jobs.setdefault(j["url"], {**j, "states": []})["states"].append(s["code"])
    ordered = sorted(states.values(), key=lambda s: s["name"])
    if len(jobs) < FEWEST or len(ordered) < FEWEST_STATES:
        sys.exit(f"{len(jobs)} jobs in {len(ordered)} states read: keeping the last list")
    read = day(doc["read"], year=True)
    total = sum(g["open"] for g in doc["groups"])
    everyone = list(jobs.values())
    who, boss = ("Agency", "agency") if travel else ("Employer", "employer")

    def contract(j):
        c = j.get("contract") or {}
        said = [f"{c['weeks']} weeks" if c.get("weeks") else "", f"{c['hours']} hours a week" if c.get("hours") else "", c.get("shift") or ""]
        return ", ".join(x for x in said if x)

    def rows(some, place=True, employer=True):
        head = [who] * employer + ["Job"] + ["Where"] * place + ["Pay in the posting"] + (["Starts", "Contract"] if travel else []) + ["Posted on"]
        out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        for j in some:
            start = (j.get("contract") or {}).get("start")
            cells = [text(j["employer"])] * employer + [f"[{text(j['title'])}]({link(j['url'])})"] + [text(j["where"])] * place + [pay(j)] \
                + ([day(start) if start else "", contract(j)] if travel else []) + [day(j["posted"])]
            out.append("| " + " | ".join(cells) + " |")
        return out

    written = {}

    def page(path, title, description, lines):
        head = ["---", f"title: {json.dumps(title)}", f"description: {json.dumps(description)}", "---", "", f"# {title}", ""]
        written[path] = "\n".join(head + lines + [""])

    note = f"\"Posted on\" is the day the job went up, never a last day to apply. Every job here was open when we last read it, on {read}."
    order = "Contracts that have already started are left out. The newest come first, with a few from each agency." if travel \
        else "Jobs whose page takes you straight to the application come first, then the newest."
    back = f"[All {me['what']}](../README.md)"
    employers, specialties, starts, cities = {}, {}, {}, {}
    for s in ordered:
        for j in {j["url"]: j for g in s["groups"] for j in g["jobs"]}.values():
            for t in towns(j["where"], s["code"]):
                cities.setdefault((f"{slug(t)}-{s['code'].lower()}", t, s["code"]), []).append(j)
    for j in everyone:
        employers.setdefault((j["employer_slug"], j["employer"]), []).append(j)
        if j.get("specialty"):
            key, name = j["specialty"]["slug"], j["specialty"]["name"]
            # A short form alone (PMHNP) is said in full, the way half the people write it.
            specialties.setdefault((key, f"{key.replace('-', ' ')} ({name})" if name.isupper() and len(key) > len(name) + 4 else name), []).append(j)
        start = (j.get("contract") or {}).get("start")
        if start:
            starts.setdefault(start[:7], []).append(j)
    keep = lambda groups: sorted(((k, v) for k, v in groups.items() if len(v) >= OWN_PAGE), key=lambda x: (-len(x[1]), str(x[0])))
    employers, specialties, cities, starts = keep(employers), keep(specialties), keep(cities), sorted(keep(starts))[:6]
    first = lambda some: sorted(some, key=lambda j: (not j["apply"], -dt.date.fromisoformat(j["posted"]).toordinal(), j["employer"], j["title"]))[:PAGE_ROWS]
    hourly = lambda g: " to ".join(dict.fromkeys((usd(g["hourly"]["p25"]), usd(g["hourly"]["p75"])))) if g["hourly"] else ""

    for s in ordered:
        many, said = sum(g["open"] for g in s["groups"]), []
        # A tie must not change the page description with Python's set order.
        counts = Counter(j["employer"] for g in s["groups"] for j in g["jobs"])
        biggest = sorted(counts, key=lambda name: (-counts[name], name))
        for g in s["groups"]:
            if len(s["groups"]) > 1:
                said += [f"## {g['label']}", ""]
            band = f" Half of the hourly pay in these postings is between {usd(g['hourly']['p25'])} and {usd(g['hourly']['p75'])}, with {usd(g['hourly']['median'])} in the middle." if g["hourly"] else ""
            near = g.get("areas") or []
            if near:
                said += [("What travel nurses are paid by city, the middle of the open postings: " if travel else "Every open job by city area, with pay and employers: ")
                         + ", ".join(f"[{text(a['name'])}]({link(a['url'])}) ({'$' + format(round(a['weekly']), ',') + ' a week' if travel else format(a['open'], ',')})" for a in near) + ".", ""]
            said += [f"**{g['open']:,} open in {s['name']}. Updated {read}.**{band} The {len(g['jobs'])} below are some of them: [all of them, with filters]({link(g['url'])}).", "", *rows(g["jobs"]), ""]
        alert = f"[New {me['what']} in {s['name']} by email, three times a week]({link('/job-alerts?' + me['alert'] + '&state=' + s['code'])})"
        its = [f"[{text(t)}](../cities/{key}.md) ({len(some)})" for (key, t, code), some in cities if code == s["code"]]
        if its:
            said = ["By city: " + ", ".join(its), "", *said]
        page(f"states/{s['slug']}.md", f"{me['short']} in {s['name']} (2027)", f"{many:,} open {me['what']} in {s['name']}, at {names(biggest, 3)}, with the pay each posting states. Updated every day.",
             [order, "", note, "", f"{alert} · {back} · [Other states](../README.md#by-state)", "", *travel_dates(s["code"]), *local_schedules(s["code"]), *said])
    of_code = {s["code"]: s for s in ordered}
    for (key, t, code), some in cities:
        s = of_code[code]
        # The city's own page on the site holds every open job of its area; a town without one is sent to its state's.
        around = [(g, a) for g in s["groups"] for a in g.get("areas") or [] if t in a["cities"]]
        rest = " and ".join(f"[all {a['open']:,} {g['label'].lower().removesuffix('s') + ' jobs' if len(s['groups']) > 1 else me['what']} in the {text(a['name'])} area]({link(a['url'])})" for g, a in around) \
            or f"[all of them in {s['name']}, with filters]({link(s['groups'][0]['url'])})"
        if travel and around:
            a = around[0][1]
            rest = f"[all of them in {s['name']}, with filters]({link(s['groups'][0]['url'])}). [What travel nurses are paid in {text(t)}]({link(a['url'])}): ${round(a['weekly']):,} a week in the middle of {a['open']:,} open postings, by specialty and by agency"
        page(f"cities/{key}.md", f"{me['short']} in {t}, {code} (2027)", f"{len(some)} open {me['what']} in {t}, {s['name']}, with the pay each posting states. Updated every day.",
             [f"**{len(some)} open {me['what']} in {text(t)}, {code}, are on this list. Updated {read}.** It holds some of each state's jobs: {rest}.", "", note, "",
              f"[This list in {s['name']}](../states/{s['slug']}.md) · [New ones by email, three times a week]({link('/job-alerts?' + me['alert'] + '&state=' + code)}) · {back}", "", *rows(first(some), place=False)])
    for (key, name), some in employers:
        page(f"{'agencies' if travel else 'employers'}/{key}.md", f"{name}: {me['what']} (2027)", f"Open {me['what']} at {name}, with the pay each posting states. Updated every day.",
             [f"**{len(some)} open {me['what']} at {text(name)}, from its own job site. Updated {read}.** [{text(name)} on NursingJobs.Now]({link('/employers/' + key)}) has all of its jobs.", "", note, "", back, "", *rows(first(some), employer=False)])
    for (key, name), some in specialties:
        title = f"{me.get('prefix', '')}{headed(name)} Jobs (2027)"
        near = (doc.get("specialty_areas") or {}).get(key) or []
        near = ["Every open job by city area, with pay and employers: " + ", ".join(f"[{text(a['name'])}]({link(a['url'])}) ({a['open']:,})" for a in near) + ".", ""] if near else []
        page(f"specialties/{key}.md", title, f"{len(some)} open {'travel contracts' if travel else 'jobs'} whose title says {name}, with the place and the pay each posting states. Updated every day.",
             [f"**{len(some)} open jobs whose title names this work, in {across([c for j in some for c in j['states']])}. Updated {read}.**", "", note, "",
              f"[{capital(name)} pay, state by state]({link('/travel-nurse-pay' if travel else '/salaries/' + key)}) · {back} · [Other specialties](../README.md#by-specialty)", "", *near, *rows(first(some))])
    month = lambda m: f"{MONTHS[int(m[5:7]) - 1]} {m[:4]}"
    # The state feed is a sample. The live start directory checks exact dates,
    # licenses and posting IDs against agency inventory on every visit.
    def start_ranges(m, some):
        first = dt.date.fromisoformat(m + "-01")
        last = calendar.monthrange(first.year, first.month)[1]
        dates = sorted({j["contract"]["start"] for j in some})
        lines = []
        for lo, hi in [(1, 15), (16, last)]:
            begin = max(doc["read"], first.replace(day=lo).isoformat())
            end = first.replace(day=hi).isoformat()
            if not any(begin <= d <= end for d in dates):
                continue
            url = f"/nursing-jobs-by-start-date?type=travel&from={begin}&to={end}&utm_campaign=contract-starts"
            label = day(begin, year=True) if begin == end else f"{day(begin)} to {day(end, year=True)}"
            lines.append(f"- **{label}** · [RN contracts]({link(url + '&license=rn')}) · [LPN and LVN contracts]({link(url + '&license=lpn')})")
        return lines

    for m, some in starts:
        page(f"starts/{slug(month(m))}.md", f"Travel Nurse Jobs Starting {month(m)}", f"{len(some)} open travel nurse contracts that start in {month(m)}, with weekly pay, weeks and hours. Updated every day.",
             [f"**{len(some)} open contracts in this list with a stated {month(m)} start. Updated {read}.**", "",
              "Check current RN and LPN openings by first day of work. Confirm the credentialing deadline with the recruiter.", "",
              *start_ranges(m, some), "", note, "", f"{back} · [Other start months](../README.md#by-start-month)", "",
              *rows(sorted(some, key=lambda j: (j["contract"]["start"], j["employer"], j["title"]))[:PAGE_ROWS])])

    date_links = [line for m, some in starts for line in start_ranges(m, some)] if travel else []
    by_date = ["## When can you start?", "",
               "Choose a range to see agency openings by first day of work. You can narrow the dates, state and specialty on the next page.", "",
               *date_links, ""] if date_links else []
    paid = sum(1 for j in everyone if j["pay"])
    readme = [
        f"# {me['title']}", "", me["intro"], "",
        f"**{total:,} open {me['what']} in {across([s['code'] for s in ordered])}. Updated {read}.** This list holds {len(everyone):,} of them, {paid:,} with the pay in the posting: open your state for its jobs.", "",
        f"[NursingJobs.Now]({link('/')}) reads the {'agencies' + chr(39) if travel else 'employers' + chr(39)} own job sites every night, and this list follows once a day. A job leaves it when the {boss} takes it down.", "",
        *schedule_table(), *by_date, f"> {note}", "", me["before"], "",
        "Jump to: " + ", ".join(["[by state](#by-state)"] + (["[by city](#by-city)"] if cities else []) + (["[by specialty](#by-specialty)"] if specialties else []) + (["[by start month](#by-start-month)"] if starts else [])
                                + [f"[by {boss}](#by-{boss})", "[jobs](#jobs)"]), "",
        *travel_dates(), *remote_projects(), "## By state", "",
    ]
    two = [g["name"] for g in doc["groups"]] if len(doc["groups"]) > 1 and not travel else None
    of = lambda s, g: next((x for x in s["groups"] if x["group"] == g["group"]), None)
    if travel:
        readme += [", ".join(f"[{s['name']}](states/{s['slug']}.md) ({sum(g['open'] for g in s['groups']):,})" for s in ordered), ""]
    else:
        if any(g["hourly"] for s in ordered for g in s["groups"]):
            readme += ["Pay is the middle half of the hourly pay in the state's postings: a quarter pay less, a quarter pay more. A state without a figure has too few postings that say what they pay.", ""]
        head = ["State"] + [x for g in doc["groups"] for x in ((f"{g['name']}: open" if two else "Open jobs"), (f"{g['name']}: pay" if two else "Pay in the postings, an hour"))]
        readme += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        for s in ordered:
            cells = [x for g in doc["groups"] for x in ((f"{of(s, g)['open']:,}", hourly(of(s, g))) if of(s, g) else ("", ""))]
            readme.append(f"| [{s['name']}](states/{s['slug']}.md) | " + " | ".join(cells) + " |")
        readme.append("")
    if cities:
        readme += ["## By city", "", ", ".join(f"[{text(t)}, {code}](cities/{key}.md) ({len(some)})" for (key, t, code), some in cities[:CITIES_SHOWN]), ""]
        if len(cities) > CITIES_SHOWN:
            readme += [f"{len(cities) - CITIES_SHOWN} more cities have a page: each state's page names its own.", ""]
    if specialties:
        readme += ["## By specialty", "", ", ".join(f"[{capital(name)}](specialties/{key}.md) ({len(some)})" for (key, name), some in specialties), "",
                   "The counts are of the jobs on this list whose title names the work.", ""]
    if starts:
        readme += ["## By start month", "", ", ".join(f"[{month(m)}](starts/{slug(month(m))}.md) ({len(some)})" for m, some in starts), "", "Only contracts whose posting gives a start day are counted here.", ""]
    shown = employers[:80]
    readme += [f"## By {boss}", "", ", ".join(f"[{text(name)}]({'agencies' if travel else 'employers'}/{key}.md) ({len(some)})" for (key, name), some in shown), ""]
    readme += ["## Before you apply", ""] + [f"- [{label}]({link(path)})" for label, path in [me["wages"], *me["guides"]]] + [
        f"- [New jobs by email, three times a week]({link('/job-alerts?' + me['alert'])})",
        "- No real employer asks you to pay for a job, or to buy equipment with a check it sends you.", "",
        "## Other lists", "", *[f"- [{LISTS[k]['title'].split(',')[0] if k else other[0]}](https://github.com/{OWNER}/{LISTS[k]['repo'] if k else other[1]})" for k, other in OTHERS if k != kind and public(LISTS[k]['repo'] if k else other[1])],
        *([f"- [Travel nurse pay by state and specialty](https://github.com/{OWNER}/Travel-Nurse-Pay-by-State-2027), read every day"] if travel else []), "",
        "The same list as data: [data/jobs.json](data/jobs.json), free to reuse with credit (CC BY 4.0). Missing an employer, or is a job closed? Write to hello@nursingjobs.now.", "",
        "## Jobs", "", "A few from every state, " + ("those that state their pay first" if travel else "first the ones whose page takes you straight to the application") + f", and one of each {boss}. [Each state's page](#by-state) has more.", ""]
    # As many from every state as the page has room for, the same number each.
    room = README_CHARS - len("\n".join(readme)) - 200
    lead = {}
    for s in ordered:
        # One of an employer in a state's few, each kind of work in turn. Travel contracts have a list of their own, so on the
        # others an agency's comes after the employers'.
        few = (lambda j: (not j["pay"], not (j.get("contract") or {}).get("start"))) if travel else (lambda j: (not j["apply"], j["agency"]))
        turns = [sorted(g["jobs"], key=few) for g in s["groups"]]
        mixed = turns[0] if travel else [t[i] for i in range(max(map(len, turns))) for t in turns if i < len(t)]
        seen, once = set(), []
        for j in mixed:
            if j["employer_slug"] not in seen:
                seen.add(j["employer_slug"])
                once.append(j)
        lead[s["code"]] = once
    block = lambda s, n: [f"### {s['name']}", "", *rows(lead[s["code"]][:n]), ""]
    each = max((n for n in range(1, 13) if sum(len("\n".join(block(s, n))) + 1 for s in ordered) <= room), default=0)
    for s in ordered if each else []:
        readme += block(s, each)
    written["README.md"] = "\n".join(readme)
    if len(written["README.md"]) > README_CHARS:
        sys.exit(f"the front page is {len(written['README.md'])} characters")

    written["data/jobs.json"] = json.dumps({
        "source": "NursingJobs.Now (https://nursingjobs.now)", "license": "CC BY 4.0", "updated": doc["read"], "note": note,
        "open_jobs_by_state": {s["name"]: {g["group"]: g["open"] for g in s["groups"]} for s in ordered},
        "jobs": [{k: v for k, v in {"title": j["title"], boss: j["employer"], "where": j["where"], "states": j["states"], "pay": j["pay"], "specialty": (j.get("specialty") or {}).get("name"),
                                    **(j.get("contract") or {}), "posted_on": j["posted"], "url": link(j["url"])}.items() if v is not None} for j in everyone],
    }, indent=1, ensure_ascii=False) + "\n"
    pages = f"https://{OWNER}.github.io/{me['repo']}/"
    written["data/pages.txt"] = "\n".join([pages] + sorted(pages + p[:-3] + ".html" for p in written if p.endswith(".md") and p != "README.md")) + "\n"

    for path, body in written.items():
        full = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(body)
    # A page that no longer has enough jobs would show closed jobs as open.
    for folder in ("states", "cities", "employers", "agencies", "starts", "specialties"):
        full = os.path.join(ROOT, folder)
        for name in os.listdir(full) if os.path.isdir(full) else []:
            if name.endswith(".md") and f"{folder}/{name}" not in written:
                os.remove(os.path.join(full, name))
    big = max((len(b), p) for p, b in written.items() if p.endswith(".md"))
    print(f"{len(everyone)} jobs of {total}, {len(ordered)} states, {len(employers)} {boss} pages, {len(specialties)} specialty pages, {len(cities)} city pages, {len(starts)} start pages, "
          f"{each} jobs a state on the front page of {len(written['README.md'])} characters; longest page {big[1]} {big[0]}")


if __name__ == "__main__":
    main()
