import time
import json
import math
from datetime import datetime, date, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ============================================================
# COMPLIANCE RADAR · Legal AI Workbench
# Autonomous regulatory-change impact platform.
# Boots with a seeded amendment and runs the agent pipeline live.
# Agents propose. Humans decide. No autonomous compliance calls.
# ============================================================

INK = "#0A1424"; SURF = "#0F1D33"; SURF2 = "#14263F"
TXT = "#EDE7DA"; MUT = "#93A6C6"
GOLD = "#D9A441"; GOLD_SOFT = "#E8C87A"; EMBER = "#FF6B4A"
RED = "#FF5D5D"; AMBER = "#FFB224"; GREEN = "#3ADFA0"; BLUE = "#5B8CFF"; VIOLET = "#8B7CFF"
LINE = "rgba(160,180,210,.15)"
SEV_COLOR = {"High": RED, "Medium": AMBER, "Low": GREEN}
SIM_NOW = date(2026, 11, 27)

CATS = ["Disclosure", "Governance", "Risk Mgmt", "Incident Response", "Third-Party",
        "Recordkeeping", "Data Protection", "Access Control", "Training"]

AGENTS = [
    dict(key="INGEST", name="Regulatory Ingestion", icon="📥", color=BLUE,
         role="Fetches sources, resolves version chains, diffs clauses"),
    dict(key="EXTRACT", name="Document Extraction", icon="📄", color=GOLD,
         role="Pulls candidate obligations with quoted evidence + confidence"),
    dict(key="CLASSIFY", name="Requirement Classification", icon="🏷", color=VIOLET,
         role="Assigns obligation categories and severity"),
    dict(key="MAP", name="Policy Mapping", icon="🕸", color=EMBER,
         role="Semantic matching: obligations → controls → policies → processes"),
    dict(key="IMPACT", name="Impact Assessment", icon="⚖", color=AMBER,
         role="Gap analysis, affected processes, drafted remediation tasks"),
    dict(key="VERIFY", name="Verification", icon="🛡", color=GREEN,
         role="Citation integrity, confidence audit, routes to human counsel"),
]
AGENT_COLOR = {a["key"]: a["color"] for a in AGENTS}
TONE_COLOR = {"info": BLUE, "success": GREEN, "warning": AMBER, "danger": RED}

OWNERS = [
    dict(name="Alex Morgan", role="CISO", init="AM", color=EMBER),
    dict(name="Jordan Lee", role="General Counsel", init="JL", color=GOLD),
    dict(name="Taylor Chen", role="Compliance Lead", init="TC", color=GREEN),
    dict(name="Priya Nair", role="Chief Risk Officer", init="PN", color=VIOLET),
    dict(name="Sam Ortiz", role="CIO", init="SO", color=BLUE),
]

# (id, name, team, process, policy)
CONTROLS = [
    ("CTRL-01", "Incident severity triage matrix", "Security Ops", "Incident triage & escalation", "Information Security Policy"),
    ("CTRL-02", "4-business-day disclosure gate", "Legal", "SEC filing & disclosure", "Disclosure Controls Policy"),
    ("CTRL-03", "CISO incident escalation runbook", "Security Ops", "Incident triage & escalation", "Incident Response Policy"),
    ("CTRL-04", "Board cyber oversight calendar", "Corp Secretary", "Board reporting", "Board Governance Charter"),
    ("CTRL-05", "Materiality assessment worksheet", "Legal", "Materiality assessment", "Disclosure Controls Policy"),
    ("CTRL-06", "8-K Item 1.05 filing checklist", "Legal", "SEC filing & disclosure", "Disclosure Controls Policy"),
    ("CTRL-07", "Annual cyber risk assessment", "Risk", "Risk assessment cycle", "Cyber Risk Management Policy"),
    ("CTRL-08", "Risk register integration", "Risk", "Risk assessment cycle", "Cyber Risk Management Policy"),
    ("CTRL-09", "Third-party security due diligence", "Procurement", "Vendor onboarding", "Vendor Management Policy"),
    ("CTRL-10", "Vendor contract security clauses", "Legal", "Vendor onboarding", "Third-Party Due Diligence Standard"),
    ("CTRL-11", "Incident response tabletop exercises", "Security Ops", "Incident triage & escalation", "Incident Response Policy"),
    ("CTRL-12", "Quarterly access recertification", "IT", "Access provisioning", "Access Control Policy"),
    ("CTRL-13", "Evidence retention WORM storage", "IT", "Evidence & recordkeeping", "Records Retention Policy"),
    ("CTRL-14", "Disclosure committee charter", "Legal", "Materiality assessment", "Disclosure Controls Policy"),
    ("CTRL-15", "Board risk reporting pack", "Risk", "Board reporting", "Board Governance Charter"),
    ("CTRL-16", "Security awareness training", "HR", "Security training", "Security Awareness Training Program"),
    ("CTRL-17", "Data classification & tagging", "IT", "Evidence & recordkeeping", "Data Classification Standard"),
    ("CTRL-18", "Backup & recovery testing", "IT", "Resilience & recovery", "Business Continuity Plan"),
    ("CTRL-19", "Change advisory board review", "IT", "Resilience & recovery", "Business Continuity Plan"),
    ("CTRL-20", "Log aggregation & monitoring", "Security Ops", "Incident triage & escalation", "Information Security Policy"),
    ("CTRL-21", "Encryption key management", "IT", "Access provisioning", "Information Security Policy"),
    ("CTRL-22", "Phishing simulation program", "HR", "Security training", "Security Awareness Training Program"),
    ("CTRL-23", "Business impact analysis refresh", "Risk", "Resilience & recovery", "Business Continuity Plan"),
    ("CTRL-24", "Regulatory horizon scanning", "Compliance", "Risk assessment cycle", "Cyber Risk Management Policy"),
]
CTRL = {c[0]: dict(id=c[0], name=c[1], team=c[2], process=c[3], policy=c[4]) for c in CONTROLS}
POLICIES = sorted({c[4] for c in CONTROLS})


def O(oid, title, cat, sev, conf, cite, quote, truth, coverage, action, prior=False):
    return dict(id=oid, title=title, cat=cat, sev=sev, conf=conf, cite=cite, quote=quote,
                truth=set(truth), coverage=coverage, action=action, prior=prior)


SCENARIOS = {
    "SEC Cybersecurity Disclosure Amendments": dict(
        authority="SEC.gov", release="Release 33-11216 · simulated amendment",
        jurisdiction="US Federal", effective=date(2027, 2, 1),
        summary="New disclosure requirements for material cybersecurity incidents and governance oversight. "
                "Four-business-day 8-K clock, board oversight description, and annual risk-management disclosure.",
        versions=[(date(2023, 7, 26), "Final rule adopted", "Historical"),
                  (date(2024, 5, 15), "Staff guidance amendment", "Historical"),
                  (date(2026, 11, 20), "Proposed amendment ingested", "Simulated")],
        obligations=[
            O("OBL-01", "Disclose material incidents within 4 business days", "Disclosure", "High", .97,
              "Form 8-K Item 1.05(a)", "the registrant must disclose any cybersecurity incident determined to be material within four business days of such determination",
              ["CTRL-02", "CTRL-06", "CTRL-05"], "gap", "Stand up a 4-business-day disclosure gate with a materiality playbook", True),
            O("OBL-02", "Describe board oversight of cyber risk", "Governance", "High", .94,
              "§229.106(c)(1)", "describe the board of directors' oversight of risks from cybersecurity threats, including any committee responsible",
              ["CTRL-04", "CTRL-15"], "partial", "Refresh board charter oversight language and reporting pack", True),
            O("OBL-03", "Describe management role & expertise", "Governance", "Medium", .91,
              "§229.106(c)(2)", "describe management's role in assessing and managing material risks, including relevant expertise of such persons",
              ["CTRL-04", "CTRL-15", "CTRL-03"], "partial", "Document CISO expertise and management escalation roles", True),
            O("OBL-04", "Annual disclosure of risk-management processes", "Risk Mgmt", "High", .95,
              "§229.106(b)", "describe processes for assessing, identifying, and managing material risks from cybersecurity threats",
              ["CTRL-07", "CTRL-08", "CTRL-24"], "partial", "Align annual risk assessment narrative with 10-K disclosure", True),
            O("OBL-05", "Identify material risks from threats", "Risk Mgmt", "High", .93,
              "§229.106(a)", "describe any cybersecurity threats that have materially affected or are reasonably likely to materially affect the registrant",
              ["CTRL-07", "CTRL-08", "CTRL-20"], "gap", "Wire threat-monitoring signals into the material-risk register", True),
            O("OBL-06", "Incident materiality determination process", "Disclosure", "High", .96,
              "Item 1.05 Instruction 1", "materiality determinations shall be made without unreasonable delay after discovery of the incident",
              ["CTRL-05", "CTRL-14", "CTRL-02"], "gap", "Charter a disclosure committee with a without-unreasonable-delay SLA", True),
            O("OBL-07", "Delay provision for national security", "Disclosure", "Low", .82,
              "Item 1.05(c)", "disclosure may be delayed if the Attorney General determines immediate disclosure would pose a substantial risk to national security",
              ["CTRL-06", "CTRL-14"], "covered", "Retain counsel escalation path for AG delay determinations", True),
            O("OBL-08", "Third-party provider risk integration", "Third-Party", "Medium", .89,
              "§229.106(b)(2)", "describe whether the registrant engages assessors, consultants, or other third parties in connection with such processes",
              ["CTRL-09", "CTRL-10"], "partial", "Extend vendor due-diligence questionnaires to cyber assessors"),
            O("OBL-09", "Incident escalation to disclosure committee", "Incident Response", "High", .92,
              "§229.106(b)(1) cross-ref", "incident response processes shall integrate with disclosure controls and procedures",
              ["CTRL-03", "CTRL-01", "CTRL-14"], "gap", "Add disclosure-committee trigger to the incident runbook"),
            O("OBL-10", "Tabletop & response readiness evidence", "Incident Response", "Medium", .86,
              "§229.106(b) evidence note", "registrants should retain evidence of response readiness sufficient to support disclosed processes",
              ["CTRL-11", "CTRL-01", "CTRL-16"], "partial", "Schedule quarterly tabletops with retained evidence packs"),
            O("OBL-11", "Recordkeeping of materiality decisions", "Recordkeeping", "Medium", .88,
              "§240.13a-15 evidence note", "records of materiality determinations shall be preserved in accordance with disclosure controls",
              ["CTRL-13", "CTRL-05"], "partial", "Route materiality worksheets to WORM retention"),
            O("OBL-12", "Data lineage for incident scope assessment", "Risk Mgmt", "Low", .79,
              "§229.106(d)", "registrants should maintain data lineage sufficient to scope affected systems",
              ["CTRL-17", "CTRL-20"], "gap", "Tag incident-scoped data assets with classification lineage"),
            O("OBL-13", "Board reporting cadence on cyber posture", "Governance", "Medium", .90,
              "§229.106(c)(1) note", "the board should receive periodic reporting on cybersecurity posture and incidents",
              ["CTRL-04", "CTRL-15"], "partial", "Set quarterly board cyber-posture reporting cadence"),
            O("OBL-14", "Resilience plans aligned to disclosed risks", "Risk Mgmt", "Low", .76,
              "§229.106(b) resilience note", "recovery and resilience planning should reflect disclosed material risks",
              ["CTRL-19", "CTRL-23"], "partial", "Sync BIA refresh with the disclosed risk register"),
        ],
        decoys=[("REC-A", "Recital 12 — Commission statement on market efficiency", .58, "Recital 12"),
                ("REC-B", "Footnote 44 — cross-reference to Form 10-K", .62, "Footnote 44"),
                ("REC-C", "Appendix B — illustrative example (non-binding)", .55, "Appendix B")],
        fp_pairs=[("OBL-01", "CTRL-22", .73), ("OBL-05", "CTRL-21", .74),
                  ("OBL-08", "CTRL-12", .66), ("OBL-09", "CTRL-18", .69),
                  ("OBL-02", "CTRL-09", .64), ("OBL-12", "CTRL-13", .67)],
        bad_cite="OBL-12",
    ),
    "EU DORA RTS on ICT Third-Party Risk": dict(
        authority="EBA / ESMA", release="JC 2026 41 · simulated RTS amendment",
        jurisdiction="European Union", effective=date(2027, 1, 17),
        summary="Amended regulatory technical standards on ICT third-party risk: register of information, "
                "exit strategies, concentration risk, and threat-led penetration testing.",
        versions=[(date(2024, 1, 17), "DORA Level-1 applies", "Historical"),
                  (date(2025, 6, 3), "First RTS batch", "Historical"),
                  (date(2026, 11, 12), "RTS amendment ingested", "Simulated")],
        obligations=[
            O("D-01", "Register of information for ICT providers", "Third-Party", "High", .95,
              "DORA Art 28(3)", "financial entities shall maintain a register of information in relation to all contractual arrangements on the use of ICT services",
              ["CTRL-09", "CTRL-10", "CTRL-13"], "gap", "Build the ICT register of information with contract lineage", True),
            O("D-02", "Exit strategies for critical ICT providers", "Third-Party", "High", .92,
              "DORA Art 28(8)", "exit strategies shall be documented, tested, and available for critical or important functions",
              ["CTRL-19", "CTRL-23", "CTRL-10"], "gap", "Draft and test exit plans for critical ICT providers", True),
            O("D-03", "Concentration risk assessment", "Risk Mgmt", "Medium", .90,
              "DORA Art 29", "entities shall assess concentration risk, including reliance on a single ICT third-party service provider",
              ["CTRL-07", "CTRL-08", "CTRL-09"], "partial", "Add concentration-risk lens to the annual assessment", True),
            O("D-04", "Major ICT incident reporting timelines", "Incident Response", "High", .94,
              "DORA Art 19", "major ICT-related incidents shall be reported to competent authorities within the prescribed timelines",
              ["CTRL-01", "CTRL-03", "CTRL-20"], "partial", "Map incident tiers to DORA reporting clocks", True),
            O("D-05", "Threat-led penetration testing (TLPT)", "Risk Mgmt", "Medium", .87,
              "DORA Art 26a", "entities identified shall carry out threat-led penetration testing at least every three years",
              ["CTRL-11", "CTRL-20"], "gap", "Commission a TLPT program with scoped live systems"),
            O("D-06", "Contractual audit & access rights", "Third-Party", "Medium", .89,
              "DORA Art 30", "contractual arrangements shall include access, audit, and information rights",
              ["CTRL-10", "CTRL-09"], "partial", "Insert audit/access rights into vendor contract templates"),
            O("D-07", "ICT risk framework annual review", "Risk Mgmt", "High", .91,
              "DORA Art 6", "the ICT risk management framework shall be reviewed at least yearly",
              ["CTRL-07", "CTRL-24", "CTRL-08"], "partial", "Calendar the framework review with horizon scanning"),
            O("D-08", "Recordkeeping of ICT incidents", "Recordkeeping", "Low", .80,
              "DORA Art 13", "entities shall keep records of all ICT-related incidents and cyber threats",
              ["CTRL-13", "CTRL-17"], "covered", "Retain incident records with classification tags"),
        ],
        decoys=[("REC-A", "Recital 8 — proportionality statement", .60, "Recital 8"),
                ("REC-B", "Annex II — reporting template (illustrative)", .56, "Annex II")],
        fp_pairs=[("D-01", "CTRL-22", .73), ("D-05", "CTRL-21", .74), ("D-03", "CTRL-12", .66)],
        bad_cite="D-05",
    ),
    "HIPAA Security Rule Modernization": dict(
        authority="HHS / OCR", release="NPRM 2026-118 · simulated amendment",
        jurisdiction="US Federal · Healthcare", effective=date(2027, 5, 1),
        summary="Proposed modernization of the Security Rule: mandatory MFA, asset inventory, encryption, "
                "72-hour incident reporting, and annual recovery testing for ePHI.",
        versions=[(date(2013, 3, 26), "Omnibus final rule", "Historical"),
                  (date(2025, 1, 6), "Reproductive health privacy rule", "Historical"),
                  (date(2026, 11, 8), "Modernization NPRM ingested", "Simulated")],
        obligations=[
            O("H-01", "MFA for all ePHI access", "Access Control", "High", .95,
              "§164.312(d) proposed", "covered entities must implement multi-factor authentication for systems accessing electronic protected health information",
              ["CTRL-12", "CTRL-21"], "gap", "Roll out MFA across ePHI systems with break-glass logging", True),
            O("H-02", "Asset inventory & network map", "Data Protection", "High", .93,
              "§164.308(a)(1) proposed", "an accurate inventory of technology assets and a network map shall be maintained",
              ["CTRL-17", "CTRL-20"], "partial", "Reconcile asset inventory with monitoring coverage", True),
            O("H-03", "Encryption at rest & in transit", "Data Protection", "High", .94,
              "§164.312(a)(2)(iv)", "ePHI shall be encrypted at rest and in transit with documented key management",
              ["CTRL-21", "CTRL-17"], "partial", "Close encryption gaps and document key rotation"),
            O("H-04", "Incident reporting within 72 hours", "Incident Response", "High", .92,
              "§164.308(a)(6) proposed", "suspected security incidents shall be reported to the security official within 72 hours",
              ["CTRL-01", "CTRL-03", "CTRL-20"], "gap", "Add a 72-hour reporting trigger to triage runbooks"),
            O("H-05", "Annual security awareness training", "Training", "Medium", .88,
              "§164.308(a)(5)", "a security awareness and training program shall be provided to all workforce members annually",
              ["CTRL-16", "CTRL-22"], "partial", "Refresh annual training with phishing evidence"),
            O("H-06", "Business associate verification", "Third-Party", "Medium", .89,
              "§164.308(b)(4)", "covered entities shall verify business associate safeguards at least annually",
              ["CTRL-09", "CTRL-10"], "partial", "Add annual BA safeguard verification to vendor reviews"),
            O("H-07", "Recovery testing & backups", "Risk Mgmt", "Medium", .86,
              "§164.308(a)(7)", "data backup and disaster recovery plans shall be tested at least annually",
              ["CTRL-18", "CTRL-23", "CTRL-19"], "partial", "Schedule annual restore tests with CAB review"),
            O("H-08", "Documentation retention 6 years", "Recordkeeping", "Low", .81,
              "§164.316(b)", "required documentation shall be retained for six years from creation or last effective date",
              ["CTRL-13", "CTRL-17"], "covered", "Confirm 6-year retention on compliance evidence"),
        ],
        decoys=[("REC-A", "Preamble — cost-benefit discussion", .59, "Preamble §IV"),
                ("REC-B", "Table 2 — illustrative burden estimate", .54, "Table 2")],
        fp_pairs=[("H-01", "CTRL-06", .73), ("H-07", "CTRL-04", .74), ("H-05", "CTRL-13", .66)],
        bad_cite="H-06",
    ),
}


# ---------------- helpers ----------------
def fm_date(d): return d.strftime("%b %d, %Y")
def days_left(d): return (d - SIM_NOW).days

def badge(txt, kind):
    cls = {"VERIFIED": "b-ver", "MODELED": "b-mod", "PASS": "b-ver", "REVIEW": "b-mod",
           "FAIL": "b-fail", "High": "b-high", "Medium": "b-med", "Low": "b-low",
           "gap": "b-high", "partial": "b-med", "covered": "b-low",
           "ADDED": "b-high", "MODIFIED": "b-med", "UNCHANGED": "b-dim"}.get(kind, "b-dim")
    return f'<span class="badge {cls}">{txt}</span>'

def fig_base(fig, height=300, title=None):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color="#C9D6EC", size=11),
        margin=dict(l=10, r=14, t=42, b=10), height=height,
        legend=dict(orientation="h", y=1.14, x=0, bgcolor="rgba(0,0,0,0)", font=dict(size=10.5)),
        hoverlabel=dict(bgcolor=SURF2, font_color=TXT, bordercolor=GOLD),
        title=dict(text=title, x=0.01, font=dict(family="Playfair Display", size=15, color=TXT)))
    fig.update_xaxes(gridcolor="rgba(160,180,210,.10)", zeroline=False,
                     linecolor="rgba(160,180,210,.18)", tickfont=dict(size=10))
    fig.update_yaxes(gridcolor="rgba(160,180,210,.10)", zeroline=False,
                     linecolor="rgba(160,180,210,.18)", tickfont=dict(size=10))
    return fig


# ---------------- seeded scenario bundle ----------------
@st.cache_data(show_spinner="Ingesting regulatory document…")
def bundle(scenario_key, seed):
    sc = SCENARIOS[scenario_key]
    rng = np.random.default_rng(int(seed))
    obls = [dict(o) for o in sc["obligations"]]
    for o in obls:
        o["conf"] = float(np.clip(o["conf"] + rng.normal(0, .015), .5, .99))
    sim = {}
    for o in obls:
        for c in CTRL:
            if c in o["truth"]:
                sim[(o["id"], c)] = float(rng.uniform(.80, .96))
            else:
                sim[(o["id"], c)] = float(rng.uniform(.20, .55))
    for a, b, s in sc["fp_pairs"]:
        sim[(a, b)] = float(np.clip(s + rng.normal(0, .01), .5, .9))
    clauses = []
    for i, o in enumerate(obls):
        clauses.append(dict(cite=o["cite"], change="ADDED" if i < 6 else "MODIFIED",
                            text=o["quote"], cat=o["cat"], sev=o["sev"]))
    clauses.append(dict(cite="General provisions §1", change="UNCHANGED",
                        text="definitions and scope remain as adopted in the prior version", cat="Governance", sev="Low"))
    eff = sc["effective"]
    tasks = []
    k = 0
    for o in obls:
        if o["coverage"] == "covered":
            continue
        k += 1
        owner = OWNERS[k % len(OWNERS)]
        buffer = {"High": 30, "Medium": 45, "Low": 60}[o["sev"]]
        due = eff - timedelta(days=buffer)
        pol = CTRL[sorted(o["truth"])[0]]["policy"]
        tasks.append(dict(
            id=f"T-{k:02d}", title=o["action"], obl=o["id"], sev=o["sev"], owner=owner["name"],
            due=due.isoformat(), status="Proposed", conf=o["conf"], ord=k,
            cite=o["cite"], policy=pol,
            draft=f"Proposed amendment to {pol}: add a clause requiring {o['title'].lower()} "
                  f"per {o['cite']}. Evidence on file; counsel sign-off required before any change.",
            note=""))
    # pipeline schedule
    events = []
    def ev(t, a, tone, msg): events.append(dict(t=t, a=a, tone=tone, msg=msg))
    ev(0, "INGEST", "info", f"Document fetched · {sc['authority']} · {sc['release']}")
    ev(1, "INGEST", "info", f"Version chain resolved: {len(sc['versions'])} versions · jurisdiction {sc['jurisdiction']}")
    ev(2, "INGEST", "warning", f"Diff computed: {sum(c['change']=='ADDED' for c in clauses)} added · "
                               f"{sum(c['change']=='MODIFIED' for c in clauses)} modified clauses · effective {fm_date(eff)}")
    for i, o in enumerate(obls):
        ev(4 + i, "EXTRACT", "info", f"{o['id']} extracted · conf {o['conf']:.2f} · {o['cite']}")
    t_ext_end = 4 + len(obls)
    ev(t_ext_end, "EXTRACT", "success", f"{len(sc['decoys'])} recital candidates rejected (non-binding) · below confidence floor")
    ev(t_ext_end + 1, "CLASSIFY", "info", f"Categories assigned across {len({o['cat'] for o in obls})} obligation classes")
    ev(t_ext_end + 2, "CLASSIFY", "warning", f"Severity scored: {sum(o['sev']=='High' for o in obls)} High · "
                                            f"{sum(o['sev']=='Medium' for o in obls)} Medium · {sum(o['sev']=='Low' for o in obls)} Low")
    truth_pairs = sorted([(o["id"], c) for o in obls for c in sorted(o["truth"])])
    t_map = t_ext_end + 3
    for i in range(0, len(truth_pairs), 3):
        batch = truth_pairs[i:i + 3]
        msg = " · ".join(f"{a}↔{b} ({sim[(a,b)]:.2f})" for a, b in batch)
        ev(t_map + i // 3, "MAP", "info", f"Controls matched: {msg}")
    t_map_end = t_map + math.ceil(len(truth_pairs) / 3)
    affected = sorted({c for o in obls for c in o["truth"]})
    ev(t_map_end, "MAP", "success", f"{len(affected)} organizational controls affected · "
                                   f"{len({CTRL[c]['policy'] for c in affected})} policies · "
                                   f"{len({CTRL[c]['process'] for c in affected})} processes")
    t_imp = t_map_end + 1
    ev(t_imp, "IMPACT", "danger", f"Gap analysis: {sum(o['coverage']=='gap' for o in obls)} gaps · "
                                  f"{sum(o['coverage']=='partial' for o in obls)} partial coverage")
    for i in range(0, len(tasks), 4):
        ev(t_imp + 1 + i // 4, "IMPACT", "warning",
           f"Remediation drafted: {', '.join(t['id'] for t in tasks[i:i+4])} · owners assigned")
    t_ver = t_imp + 1 + math.ceil(len(tasks) / 4)
    ev(t_ver, "VERIFY", "info", f"Citation sweep: {len(obls)-1}/{len(obls)} references resolve to source clauses")
    ev(t_ver + 1, "VERIFY", "danger", f"Citation mismatch flagged: {sc['bad_cite']} → {next(o['cite'] for o in obls if o['id']==sc['bad_cite'])} · routed to counsel")
    ev(t_ver + 2, "VERIFY", "success", "Confidence audit complete · human review queue ready")
    ev(t_ver + 3, "VERIFY", "success", "No compliance determination issued · agents propose, humans decide")
    total = t_ver + 4
    reveal_obl = {o["id"]: 4 + i for i, o in enumerate(obls)}
    reveal_ctrl = {}
    for i, (a, b) in enumerate(truth_pairs):
        reveal_ctrl.setdefault(b, t_map + i // 3)
    reveal_task = {t["id"]: t_imp + 1 + i // 4 for i, t in enumerate(tasks)}
    return dict(sc=sc, obls=obls, sim=sim, clauses=clauses, tasks=tasks, events=events,
                total=total, reveal_obl=reveal_obl, reveal_ctrl=reveal_ctrl,
                reveal_task=reveal_task, affected=affected)


def live_view(b, ext_th, map_th, strict):
    det = [o for o in b["obls"] if o["conf"] >= ext_th]
    decoys_in = [d for d in b["sc"]["decoys"] if d[2] >= ext_th]
    n_cand = len(b["obls"]) + len(b["sc"]["decoys"])
    ext_acc = (len(det) + (len(b["sc"]["decoys"]) - len(decoys_in))) / n_cand
    TP = FP = FN = TN = 0
    links = []
    for o in det:
        for c in CTRL:
            s = b["sim"][(o["id"], c)] ** strict
            pred = s >= map_th
            truth = c in o["truth"]
            if pred and truth: TP += 1
            elif pred and not truth: FP += 1
            elif not pred and truth: FN += 1
            else: TN += 1
            if pred:
                links.append(dict(obl=o["id"], ctrl=c, score=s, fp=not truth,
                                  coverage=o["coverage"] if truth else "candidate"))
    prec = TP / (TP + FP) if TP + FP else 1.0
    fpr = FP / (FP + TN) if FP + TN else 0.0
    recall = TP / (TP + FN) if TP + FN else 1.0
    affected = sorted({c for o in det for c in o["truth"]})
    cites = {c["cite"] for c in b["clauses"]}
    flagged = [o for o in det if o["cite"] not in cites]
    cit_acc = (len(det) - len(flagged)) / len(det) if det else 1.0
    return dict(det=det, decoys_in=decoys_in, ext_acc=ext_acc, prec=prec, fpr=fpr, recall=recall,
                TP=TP, FP=FP, FN=FN, TN=TN, links=links, affected=affected,
                flagged=flagged, cit_acc=cit_acc,
                policies=sorted({CTRL[c]["policy"] for c in affected}),
                processes=sorted({CTRL[c]["process"] for c in affected}))


# ---------------- radar SVG ----------------
def radar_svg(b, view, t):
    cx = cy = 200
    parts = [f'<svg viewBox="0 0 400 400" width="100%" style="max-width:330px;display:block;margin:auto">'
             f'<defs><linearGradient id="sw" x1="0" y1="0" x2="1" y2="0">'
             f'<stop offset="0" stop-color="{EMBER}" stop-opacity="0"/><stop offset="1" stop-color="{EMBER}" stop-opacity=".55"/>'
             f'</linearGradient><radialGradient id="rg"><stop offset="0" stop-color="{EMBER}" stop-opacity=".10"/>'
             f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient></defs>'
             f'<circle cx="200" cy="200" r="192" fill="url(#rg)"/>']
    for r in (60, 105, 150, 192):
        parts.append(f'<circle cx="200" cy="200" r="{r}" fill="none" stroke="{EMBER}" stroke-opacity=".22" stroke-width="1"/>')
    for i in range(24):
        a = i * 15 * math.pi / 180
        x1, y1 = 200 + 186 * math.sin(a), 200 - 186 * math.cos(a)
        x2, y2 = 200 + 192 * math.sin(a), 200 - 192 * math.cos(a)
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{EMBER}" stroke-opacity=".35"/>')
    for i, cat in enumerate(CATS):
        a = i * (360 / len(CATS)) * math.pi / 180
        x, y = 200 + 199 * math.sin(a), 200 - 199 * math.cos(a)
        parts.append(f'<line x1="200" y1="200" x2="{200+192*math.sin(a):.1f}" y2="{200-192*math.cos(a):.1f}" stroke="{EMBER}" stroke-opacity=".10"/>')
        anchor = "middle" if abs(math.sin(a)) < .3 else ("start" if math.sin(a) > 0 else "end")
        parts.append(f'<text x="{x:.1f}" y="{y+3:.1f}" text-anchor="{anchor}" font-size="8.5" fill="{MUT}" font-family="Inter">{cat}</text>')
    parts.append(f'<g><path d="M200 200 L200 8 A192 192 0 0 1 {200+192*math.sin(math.radians(38)):.1f} {200-192*math.cos(math.radians(38)):.1f} Z" fill="url(#sw)"/>'
                 f'<line x1="200" y1="200" x2="200" y2="8" stroke="{EMBER}" stroke-width="2" stroke-opacity=".9"/>'
                 f'<animateTransform attributeName="transform" type="rotate" from="0 200 200" to="360 200 200" dur="6s" repeatCount="indefinite"/></g>')
    rng = np.random.default_rng(42)
    for o in b["obls"]:
        if b["reveal_obl"][o["id"]] > t:
            continue
        detected = o["conf"] >= st.session_state.sb_ext
        ci = CATS.index(o["cat"]) if o["cat"] in CATS else 0
        ang = (ci * (360 / len(CATS)) + rng.uniform(-16, 16)) * math.pi / 180
        rad = {"High": 76, "Medium": 120, "Low": 160}[o["sev"]] + rng.uniform(-9, 9)
        x, y = 200 + rad * math.sin(ang), 200 - rad * math.cos(ang)
        col = SEV_COLOR[o["sev"]] if detected else MUT
        fresh = b["reveal_obl"][o["id"]] == t
        if detected:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{col}">'
                         f'<animate attributeName="opacity" values="1;.45;1" dur="2.2s" repeatCount="indefinite"/></circle>')
            if fresh:
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="none" stroke="{col}">'
                             f'<animate attributeName="r" from="4" to="20" dur="1.2s" repeatCount="indefinite"/>'
                             f'<animate attributeName="opacity" from=".9" to="0" dur="1.2s" repeatCount="indefinite"/></circle>')
        else:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="none" stroke="{col}" stroke-dasharray="2 2"/>')
        parts.append(f'<text x="{x+6:.1f}" y="{y-5:.1f}" font-size="7.5" fill="{col}" font-family="JetBrains Mono">{o["id"]}</text>')
    n = sum(1 for o in b["obls"] if b["reveal_obl"][o["id"]] <= t)
    parts.append(f'<circle cx="200" cy="200" r="26" fill="{SURF}" stroke="{GOLD}" stroke-opacity=".6"/>'
                 f'<text x="200" y="197" text-anchor="middle" font-size="15" font-weight="700" fill="{GOLD_SOFT}" font-family="JetBrains Mono">{n}</text>'
                 f'<text x="200" y="210" text-anchor="middle" font-size="7" fill="{MUT}" font-family="Inter">OBLIGATIONS</text></svg>')
    return "".join(parts)


# ---------------- CSS ----------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');
:root{--ink:#0A1424;--surf:#0F1D33;--surf2:#14263F;--txt:#EDE7DA;--mut:#93A6C6;
--gold:#D9A441;--goldsoft:#E8C87A;--ember:#FF6B4A;--red:#FF5D5D;--amber:#FFB224;--green:#3ADFA0;--blue:#5B8CFF;--violet:#8B7CFF;}
*{scrollbar-width:thin;scrollbar-color:#D9A441 #0B1626;}
*::-webkit-scrollbar{width:10px;height:10px}
*::-webkit-scrollbar-track{background:#0B1626;border-radius:8px}
*::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#D9A441,#FF6B4A);border-radius:8px;border:2px solid #0B1626}
*::-webkit-scrollbar-thumb:hover{background:linear-gradient(180deg,#E8C87A,#FF8A6B)}
.stApp{background:
 radial-gradient(1100px 520px at 88% -12%, rgba(255,107,74,.10), transparent 60%),
 radial-gradient(900px 480px at -8% 0%, rgba(217,164,65,.10), transparent 55%),
 radial-gradient(760px 700px at 50% 120%, rgba(91,140,255,.06), transparent 60%),
 linear-gradient(180deg,#0A1424 0%,#0C1830 55%,#0A1220 100%);
 color:var(--txt);font-family:'Inter',sans-serif;}
.stApp::before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.05;mix-blend-mode:overlay;
 background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='140' height='140'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/></filter><rect width='140' height='140' filter='url(%23n)' opacity='0.5'/></svg>");}
.stApp::after{content:"";position:fixed;inset:-20%;pointer-events:none;z-index:0;filter:blur(64px);
 background:conic-gradient(from 0deg at 72% 18%, rgba(217,164,65,.05), rgba(255,107,74,.06), rgba(139,124,255,.04), rgba(91,140,255,.05), rgba(217,164,65,.05));
 animation:drift 28s linear infinite alternate;}
@keyframes drift{from{transform:rotate(0deg) scale(1)}to{transform:rotate(7deg) scale(1.07)}}
.main .block-container{position:relative;z-index:2;padding-top:1.1rem;max-width:1460px;}
#MainMenu{visibility:hidden}footer{visibility:hidden}[data-testid="stDecoration"]{display:none}
[data-testid="stToolbar"]{display:none}
[data-testid="stHeader"]{background:rgba(10,20,36,.55);backdrop-filter:blur(8px);}
[data-testid="stSidebarCollapsedControl"]{color:#D9A441;z-index:50}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0D1A2E,#0A1424);border-right:1px solid rgba(217,164,65,.18);}
[data-testid="stSidebar"] *{color:#DCE4F2;}
.kicker{font-size:11px;letter-spacing:.34em;color:#FF6B4A;font-weight:700;text-transform:uppercase}
.brand{font-family:'Playfair Display',serif;font-weight:800;font-size:clamp(30px,3.6vw,46px);line-height:1.04;color:#F4EFE3;margin:2px 0 0}
.brand em{font-style:normal;color:#D9A441}
.brand-rule{width:64px;height:3px;background:linear-gradient(90deg,#FF6B4A,#D9A441);border-radius:2px;margin:10px 0}
.brand-sub{color:#9FB2CE;font-size:13px;max-width:640px;line-height:1.55}
.pill{display:inline-flex;align-items:center;gap:7px;padding:5px 12px;border-radius:999px;border:1px solid rgba(160,180,210,.25);
 background:rgba(15,29,51,.85);font-family:'JetBrains Mono';font-size:11px;color:#DCE4F2;white-space:nowrap;}
.pulse-dot{width:8px;height:8px;border-radius:50%;background:#FF6B4A;animation:pulse 1.5s infinite}
.pause-dot{width:8px;height:8px;border-radius:50%;background:#FFB224;}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(255,107,74,.55)}70%{box-shadow:0 0 0 9px rgba(255,107,74,0)}100%{box-shadow:0 0 0 0 rgba(255,107,74,0)}}
.sb-h{font-family:'Inter';font-size:10.5px;letter-spacing:.2em;color:#D9A441;text-transform:uppercase;margin:16px 0 4px;font-weight:700}
.sec-h{font-family:'Playfair Display',serif;font-weight:700;font-size:19px;color:#F4EFE3;margin:16px 0 6px}
.sec-sub{color:#93A6C6;font-size:12px;margin:-2px 0 10px;line-height:1.5}
.panel{background:rgba(15,29,51,.78);border:1px solid rgba(160,180,210,.15);border-radius:14px;padding:14px 16px;margin-bottom:10px}
.reg-card{display:grid;grid-template-columns:1.25fr .9fr;gap:14px;background:linear-gradient(150deg,rgba(20,38,63,.92),rgba(15,29,51,.92));
 border:1px solid rgba(255,107,74,.30);border-radius:16px;padding:16px 18px;position:relative;overflow:hidden;animation:rise .5s ease both}
.reg-card::before{content:"";position:absolute;inset:0 0 auto 0;height:2px;background:linear-gradient(90deg,#FF6B4A,#D9A441,transparent)}
@media(max-width:900px){.reg-card{grid-template-columns:1fr}}
.reg-title{font-family:'Playfair Display',serif;font-size:22px;font-weight:700;color:#F4EFE3;line-height:1.2;margin:6px 0}
.reg-src{font-family:'JetBrains Mono';font-size:11px;color:#9FB2CE}
.reg-sum{font-size:12.5px;color:#C4D0E4;line-height:1.55;margin-top:8px}
.new-tag{display:inline-block;background:rgba(255,107,74,.16);color:#FF8A6B;border:1px solid rgba(255,107,74,.5);
 font-size:9.5px;font-weight:700;letter-spacing:.12em;padding:2px 8px;border-radius:4px;vertical-align:middle}
.kpi-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:11px;margin:6px 0}
.kpi{background:linear-gradient(160deg,rgba(20,38,63,.92),rgba(15,29,51,.92));border:1px solid rgba(160,180,210,.16);
 border-radius:13px;padding:12px 14px 9px;position:relative;overflow:hidden;animation:rise .5s ease both;transition:.2s}
.kpi::before{content:"";position:absolute;inset:0 0 auto 0;height:2px;background:linear-gradient(90deg,var(--ac),transparent)}
.kpi:hover{transform:translateY(-2px);border-color:rgba(217,164,65,.45)}
.kpi .lbl{font-size:9.5px;letter-spacing:.14em;color:#93A6C6;text-transform:uppercase;font-weight:700}
.kpi .val{font-family:'JetBrains Mono';font-size:clamp(20px,2vw,27px);font-weight:700;color:var(--ac);margin:2px 0}
.kpi .sub{font-size:10.5px;color:#93A6C6}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.agent-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:8px 0}
.agent-chip{padding:9px 11px;border-radius:12px;border:1px solid rgba(160,180,210,.16);background:rgba(15,29,51,.85);transition:.2s}
.agent-chip.active{border-color:var(--ac);box-shadow:0 0 16px rgba(255,107,74,.12)}
.agent-chip.done{opacity:.92}
.a-name{font-size:9.5px;text-transform:uppercase;letter-spacing:.08em;color:var(--ac);font-weight:700}
.a-msg{font-size:10.5px;color:#B9C7DF;line-height:1.35;margin-top:3px;min-height:28px}
.feed{max-height:320px;overflow-y:auto;padding-right:6px}
.feed-item{border-left:3px solid var(--ac);background:rgba(20,38,63,.6);border-radius:0 10px 10px 0;
 padding:7px 10px;margin-bottom:7px;font-size:12px;animation:slidein .35s ease both}
.f-mon{font-family:'JetBrains Mono';color:#93A6C6;font-size:10px;margin-right:7px}
.f-agent{font-weight:700;font-size:9.5px;letter-spacing:.08em;color:var(--ac)}
.f-msg{color:#DCE4F2;line-height:1.4;margin-top:1px}
@keyframes slidein{from{opacity:0;transform:translateX(8px)}to{opacity:1;transform:none}}
.ticker{overflow:hidden;border:1px solid rgba(160,180,210,.16);border-radius:10px;background:rgba(10,18,32,.7);
 padding:7px 0;white-space:nowrap;margin-top:10px}
.ticker-inner{display:inline-block;animation:marq 38s linear infinite;font-family:'JetBrains Mono';font-size:11.5px;color:#9FB2D2}
.ticker:hover .ticker-inner{animation-play-state:paused}
.ticker-inner span{margin-right:34px}
@keyframes marq{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:9.5px;font-weight:700;letter-spacing:.07em;border:1px solid}
.b-ver,.b-low,.b-covered{color:#3ADFA0;border-color:rgba(58,223,160,.5);background:rgba(58,223,160,.08)}
.b-mod,.b-med,.b-partial{color:#FFB224;border-color:rgba(255,178,36,.5);background:rgba(255,178,36,.08)}
.b-fail,.b-high,.b-gap,.b-ADDED{color:#FF5D5D;border-color:rgba(255,93,93,.5);background:rgba(255,93,93,.08)}
.b-MODIFIED{color:#FFB224;border-color:rgba(255,178,36,.5);background:rgba(255,178,36,.08)}
.b-dim,.b-UNCHANGED{color:#93A6C6;border-color:rgba(160,180,210,.35);background:rgba(160,180,210,.06)}
.tbl{width:100%;border-collapse:collapse;font-size:12px}
.tbl th{font-size:9.5px;letter-spacing:.12em;text-transform:uppercase;color:#93A6C6;text-align:left;
 padding:8px 10px;border-bottom:1px solid rgba(160,180,210,.25);font-weight:700}
.tbl td{padding:8px 10px;border-bottom:1px solid rgba(160,180,210,.10);color:#DCE4F2;vertical-align:middle}
.tbl tr:hover td{background:rgba(20,38,63,.5)}
.mono{font-family:'JetBrains Mono';font-size:11.5px}
.bar-inline{height:6px;border-radius:4px;background:linear-gradient(90deg,#D9A441,#FF6B4A);min-width:5px}
.tc{font-family:'JetBrains Mono';font-weight:700;font-size:25px;color:#FF6B4A;line-height:1}
.tc span{color:#93A6C6;font-size:13px}
.tc-sub{font-size:10.5px;color:#93A6C6;font-family:'JetBrains Mono';margin-top:2px}
.done{border:1px solid rgba(58,223,160,.45);background:linear-gradient(135deg,rgba(58,223,160,.10),rgba(217,164,65,.08));
 border-radius:14px;padding:14px 18px;margin-top:12px;animation:rise .5s ease both}
.done h3{margin:0 0 6px;font-family:'Playfair Display',serif;color:#3ADFA0;font-size:17px}
.chiprow{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0}
.quote{border-left:3px solid #D9A441;background:rgba(217,164,65,.07);padding:10px 14px;border-radius:0 10px 10px 0;
 font-size:12.5px;color:#E4DCC8;font-style:italic;line-height:1.55;margin:8px 0}
.owner-row{display:flex;align-items:center;gap:10px;padding:8px 4px;border-bottom:1px solid rgba(160,180,210,.10)}
.avatar{width:34px;height:34px;border-radius:50%;display:flex;align-items:center;justify-content:center;
 font-family:'JetBrains Mono';font-weight:700;font-size:12px;color:#0A1424;flex:none}
.task-card{background:rgba(20,38,63,.72);border:1px solid rgba(160,180,210,.16);border-left:3px solid var(--ac);
 border-radius:12px;padding:11px 14px;animation:rise .4s ease both}
.task-title{font-weight:600;font-size:13.5px;color:#F4EFE3}
.task-meta{font-size:11px;color:#9FB2CE;margin-top:4px;line-height:1.5}
.gate{border:1px solid rgba(217,164,65,.45);background:linear-gradient(135deg,rgba(217,164,65,.10),rgba(255,107,74,.07));
 border-radius:12px;padding:11px 15px;font-size:12.5px;color:#E8C87A;margin:8px 0}
.score-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin-bottom:12px}
.score{background:rgba(15,29,51,.85);border:1px solid rgba(160,180,210,.16);border-radius:14px;padding:14px 16px;animation:rise .5s ease both}
.score .s-lbl{font-size:10px;letter-spacing:.13em;text-transform:uppercase;color:#93A6C6;font-weight:700}
.score .s-val{font-family:'JetBrains Mono';font-size:30px;font-weight:700;margin:3px 0}
.score .s-sub{font-size:11px;color:#93A6C6;line-height:1.4}
.about{border-top:1px solid rgba(160,180,210,.15);margin-top:26px;padding-top:18px}
.about h5{font-family:'Inter';font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:#D9A441;margin:0 0 6px}
.about p,.about li{font-size:12px;color:#B9C7DF;line-height:1.55}
.about ul{padding-left:16px;margin:4px 0}
.aichip{display:inline-block;padding:4px 11px;border-radius:999px;font-size:10.5px;font-weight:600;margin:3px 4px 3px 0;
 border:1px solid rgba(217,164,65,.45);color:#E8C87A;background:rgba(217,164,65,.09)}
.trust{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;border:1px solid rgba(160,180,210,.15);
 border-radius:12px;padding:12px 16px;background:rgba(15,29,51,.6);margin-top:12px}
.trust div{font-size:11.5px;color:#B9C7DF}
.trust b{color:#E8C87A;display:block;font-size:12px}
.stButton>button,.stDownloadButton>button{background:linear-gradient(135deg,rgba(217,164,65,.16),rgba(255,107,74,.14));
 border:1px solid rgba(217,164,65,.5);color:#F4EFE3;border-radius:10px;font-weight:600;font-size:12.5px;transition:.15s;width:100%}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:#E8C87A;box-shadow:0 0 16px rgba(217,164,65,.25);transform:translateY(-1px);color:#fff}
[data-testid="stBaseButton-primary"],.stButton>button[kind="primary"]{background:linear-gradient(135deg,#D9A441,#FF6B4A)!important;color:#160E06!important;border:none!important;font-weight:700!important}
[data-baseweb="select"]>div{background:#14263F!important;border-color:rgba(160,180,210,.25)!important;color:#EDE7DA!important}
[data-baseweb="select"] div{color:#EDE7DA!important}
[data-baseweb="popover"] ul{background:#14263F!important}
[data-baseweb="popover"] li{color:#DCE4F2!important}
[data-baseweb="popover"] li:hover{background:#1B3050!important}
span[data-baseweb="tag"]{background:rgba(217,164,65,.22)!important;color:#F4EFE3!important}
.stTextInput input,.stNumberInput input,.stTextArea textarea,[data-baseweb="input"],[data-baseweb="textarea"]{background:#14263F!important;color:#EDE7DA!important;border-color:rgba(160,180,210,.25)!important}
[data-testid="stNumberInput"] button{background:#14263F;color:#EDE7DA;border-color:rgba(160,180,210,.25)}
[data-testid="stWidgetLabel"] p{color:#C4D0E4!important;font-size:12.5px}
[data-testid="stSlider"] [role="slider"]{background:#F4EFE3!important;border:3px solid #D9A441!important;box-shadow:0 0 10px rgba(217,164,65,.5)}
[data-testid="stSlider"] div[data-baseweb="slider"]>div>div{background:#D9A441!important}
[data-testid="stProgress"] div[role="progressbar"]>div{background:linear-gradient(90deg,#D9A441,#FF6B4A)!important}
[data-testid="stProgress"]>div>div{background:rgba(160,180,210,.15)!important}
[data-testid="stTabs"] button[role="tab"]{font-family:'Inter';font-weight:600;letter-spacing:.02em;color:#93A6C6}
[data-testid="stTabs"] button[aria-selected="true"]{color:#F4EFE3}
div[data-baseweb="tab-highlight"]{background:linear-gradient(90deg,#D9A441,#FF6B4A)!important;height:3px;border-radius:3px}
div[data-baseweb="tab-border"]{background:rgba(160,180,210,.15)}
[data-testid="stAlert"]{background:rgba(20,38,63,.8);border:1px solid rgba(160,180,210,.2);color:#DCE4F2}
[data-testid="stDialog"]>div{background:#0F1D33!important;border:1px solid rgba(217,164,65,.35)}
hr{border-color:rgba(160,180,210,.15)}
.stCaption,[data-testid="stCaptionContainer"]{color:#93A6C6!important}
h1,h2,h3{font-family:'Playfair Display',serif;color:#F4EFE3}
</style>
"""

WD = dict(sb_scenario="SEC Cybersecurity Disclosure Amendments", sb_speed="1×",
          sb_ext=0.70, sb_map=0.72, sb_strict=1.0, sb_dual=False, sb_seed=7,
          f_search="", f_status=["Proposed", "In Review", "Co-sign pending", "Approved", "Approved · flagged", "Verified", "Implemented", "Rejected"],
          f_sev=["High", "Medium", "Low"], f_owner="All owners", f_sort="Severity priority")
SPEEDS = {"0.5×": 1.4, "1×": 0.7, "2×": 0.35, "4×": 0.18}
STATUSES = ["Proposed", "In Review", "Co-sign pending", "Approved", "Approved · flagged", "Verified", "Implemented", "Rejected"]
STATUS_COLOR = {"Proposed": MUT, "In Review": BLUE, "Co-sign pending": VIOLET, "Approved": GOLD,
                "Approved · flagged": AMBER, "Verified": GREEN, "Implemented": GREEN, "Rejected": RED}


def init_state():
    for k, v in WD.items(): st.session_state.setdefault(k, list(v) if isinstance(v, list) else v)
    st.session_state.setdefault("t", 0)
    st.session_state.setdefault("playing", True)
    st.session_state.setdefault("last_tick", time.monotonic())
    st.session_state.setdefault("tasks", None)
    st.session_state.setdefault("loaded", None)
    st.session_state.setdefault("haudit", [])
    st.session_state.setdefault("stash", None)
    st.session_state.setdefault("saved_views", {})
    st.session_state.setdefault("dialog", None)
    st.session_state.setdefault("bench", False)


def cb_reset():
    for k, v in WD.items(): st.session_state[k] = list(v) if isinstance(v, list) else v
    st.session_state.t = 0; st.session_state.playing = True
    st.session_state.last_tick = time.monotonic()
    st.session_state.tasks = None; st.session_state.loaded = None
    st.toast("Defaults restored — pipeline restarted", icon="↺")


def cb_rand():
    st.session_state.sb_seed = int(np.random.randint(1, 99999))
    st.session_state.tasks = None; st.session_state.loaded = None
    st.session_state.t = 0; st.session_state.playing = True
    st.session_state.last_tick = time.monotonic()
    st.toast(f"New evidence seed: {st.session_state.sb_seed}", icon="🎲")


def cb_scenario():
    st.session_state.t = 0; st.session_state.playing = True
    st.session_state.last_tick = time.monotonic()
    st.session_state.tasks = None; st.session_state.loaded = None
    st.toast("New amendment ingested — pipeline restarted", icon="📥")


def haudit(action, ref, cite=""):
    st.session_state.haudit.append(dict(ts=datetime.now().strftime("%H:%M:%S"), actor="You · Counsel",
                                        action=action, ref=ref, cite=cite))


def verify_task(task, b):
    ok = task["cite"] in {c["cite"] for c in b["clauses"]}
    return ("Verified", True) if ok else ("Approved · flagged", False)


def do_approve(task, b, co_sign=False):
    if st.session_state.sb_dual and not co_sign and task["status"] in ("Proposed", "In Review"):
        task["status"] = "Co-sign pending"
        haudit("Approved — awaiting counsel co-sign", task["id"], task["cite"])
        return "co-sign"
    status, ok = verify_task(task, b)
    task["status"] = status
    haudit("Approved · verification " + ("passed" if ok else "FLAGGED citation mismatch"), task["id"], task["cite"])
    return status


# ---------------- dialogs ----------------
def _clear_dialog():
    st.session_state.dialog = None


@st.dialog("Evidence & recommendation detail", width="large", on_dismiss=_clear_dialog)
def detail_dialog(tid, b):
    task = next((t for t in st.session_state.tasks if t["id"] == tid), None)
    if not task:
        st.write("Task no longer exists."); return
    o = next(x for x in b["obls"] if x["id"] == task["obl"])
    st.markdown(f"### {task['id']} · {task['title']}")
    st.markdown(f'{badge(task["sev"], task["sev"])} {badge(task["status"], "VERIFIED" if task["status"] in ("Verified","Implemented") else "MODELED")} '
                f'<span class="mono" style="color:#93A6C6">owner {task["owner"]} · due {task["due"]} · conf {task["conf"]:.2f}</span>',
                unsafe_allow_html=True)
    st.markdown(f'<div class="quote">“{o["quote"]}”<br><span class="mono" style="font-style:normal;color:#D9A441">— {o["cite"]} · {b["sc"]["authority"]}</span></div>',
                unsafe_allow_html=True)
    st.markdown("**Proposed draft language** (agent-authored, not legal advice)")
    st.info(task["draft"])
    st.markdown("**Linked controls & evidence**")
    rows = ""
    for c in sorted(o["truth"]):
        cc = CTRL[c]
        rows += (f'<tr><td class="mono">{c}</td><td>{cc["name"]}</td><td>{cc["team"]}</td>'
                 f'<td>{cc["process"]}</td><td class="mono">{b["sim"][(o["id"],c)]:.2f}</td>'
                 f'<td>{badge(o["coverage"], o["coverage"])}</td></tr>')
    st.markdown(f'<table class="tbl"><tr><th>Control</th><th>Name</th><th>Team</th><th>Process</th><th>Match</th><th>Coverage</th></tr>{rows}</table>',
                unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    if c1.button("✓ Approve", key="dlg_ap"):
        do_approve(task, b); st.session_state.dialog = None; st.toast(f"{task['id']} routed through verification", icon="✓"); st.rerun()
    if c2.button("✕ Reject", key="dlg_rj"):
        st.session_state.stash = ("status", tid, task["status"])
        task["status"] = "Rejected"; haudit("Rejected", tid, task["cite"])
        st.session_state.dialog = None; st.toast(f"{task['id']} rejected — undo available", icon="✕"); st.rerun()
    if c3.button("Close", key="dlg_cl"):
        st.session_state.dialog = None; st.rerun()


@st.dialog("Edit remediation task", on_dismiss=_clear_dialog)
def edit_dialog(tid):
    task = next((t for t in st.session_state.tasks if t["id"] == tid), None)
    if not task:
        st.write("Task no longer exists."); return
    title = st.text_input("Title", task["title"], key="ed_title")
    owner = st.selectbox("Owner", [o["name"] for o in OWNERS],
                         index=[o["name"] for o in OWNERS].index(task["owner"]), key="ed_owner")
    sev = st.selectbox("Severity", ["High", "Medium", "Low"],
                       index=["High", "Medium", "Low"].index(task["sev"]), key="ed_sev")
    due = st.date_input("Due date", date.fromisoformat(task["due"]), key="ed_due")
    note = st.text_area("Counsel note", task["note"], key="ed_note")
    c1, c2 = st.columns(2)
    if c1.button("Save changes", key="ed_save", type="primary"):
        task.update(title=title, owner=owner, sev=sev, due=due.isoformat(), note=note)
        haudit("Edited task", tid, task["cite"])
        st.session_state.dialog = None; st.toast(f"{tid} updated", icon="✎"); st.rerun()
    if c2.button("Cancel", key="ed_cancel"):
        st.session_state.dialog = None; st.rerun()


# ---------------- figures ----------------
def donut_fig(view):
    counts = [sum(o["sev"] == s for o in view["det"]) for s in ("High", "Medium", "Low")]
    total = sum(counts) or 1
    score = round(100 * (counts[0] + counts[1] * .55 + counts[2] * .25) / total)
    label = "Elevated" if score >= 70 else ("Moderate" if score >= 45 else "Low")
    fig = go.Figure(go.Pie(values=counts or [1], labels=["High", "Medium", "Low"], hole=.74,
                           marker=dict(colors=[RED, AMBER, GREEN], line=dict(color=INK, width=2)),
                           textinfo="none", hovertemplate="%{label}: %{value}<extra></extra>", sort=False))
    fig.add_annotation(text=f"<b>{score}</b>", showarrow=False, font=dict(size=30, color=GOLD_SOFT, family="JetBrains Mono"), y=.56)
    fig.add_annotation(text=label, showarrow=False, font=dict(size=11, color=MUT), y=.36)
    return fig_base(fig, 240, "Risk posture"), counts, score, label


def timeline_fig(b):
    sc = b["sc"]
    xs = [v[0] for v in sc["versions"]] + [sc["effective"]]
    labels = [v[1] for v in sc["versions"]] + ["Effective date"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[0] * len(xs), mode="markers+text",
                             marker=dict(size=[12, 12, 16, 16], color=[BLUE, BLUE, EMBER, GOLD],
                                         symbol=["circle", "circle", "circle", "diamond"],
                                         line=dict(width=1.5, color=TXT)),
                             text=[f"{l}<br>{d.strftime('%b %d, %y')}" for l, d in zip(labels, xs)],
                             textposition=["top center", "bottom center", "top center", "bottom center"],
                             textfont=dict(size=10, color="#C4D0E4"),
                             hovertemplate="%{text}<extra></extra>"))
    fig.add_vline(x=SIM_NOW, line_dash="dash", line_color=GOLD,
                  annotation_text="today · Nov 27, 2026", annotation_font=dict(size=9, color=GOLD))
    fig.update_yaxes(visible=False, range=[-1, 1])
    fig.update_xaxes(range=[date(2012, 1, 1) if sc["versions"][0][0].year < 2020 else date(2022, 6, 1),
                            sc["effective"] + timedelta(days=120)])
    return fig_base(fig, 210, "Regulatory change timeline · version chain → effective date")


def graph_fig(b, view, focus):
    obls = view["det"]; aff = set(view["affected"])
    pols = view["policies"]
    pos = {}
    pos["REG"] = (0, (len(obls) - 1) / 2)
    for i, o in enumerate(obls): pos[o["id"]] = (2.3, i)
    ctrl_list = [c for c in CTRL if c in aff or any(l["ctrl"] == c for l in view["links"])]
    for i, c in enumerate(ctrl_list): pos[c] = (4.9, i * (len(obls) - 1) / max(1, len(ctrl_list) - 1))
    for i, p in enumerate(pols): pos[p] = (7.4, i * (len(obls) - 1) / max(1, len(pols) - 1))
    fig = go.Figure()
    def edge(a, bb, color, w, dash=None, hover=""):
        x0, y0 = pos[a]; x1, y1 = pos[bb]
        fig.add_trace(go.Scatter(x=[x0, x1], y=[y0, y1], mode="lines",
                                 line=dict(color=color, width=w, dash=dash), opacity=.85,
                                 hoverinfo="text", hovertext=hover, showlegend=False))
    for o in obls:
        dim = focus and o["id"] != focus
        edge("REG", o["id"], "rgba(217,164,65,.10)" if dim else "rgba(217,164,65,.35)", 1,
             hover=f'{o["id"]} · {o["cite"]}')
    for l in view["links"]:
        if l["obl"] not in pos or l["ctrl"] not in pos: continue
        dim = focus and l["obl"] != focus
        col = {"gap": RED, "partial": AMBER, "covered": GREEN}.get(l["coverage"], MUT)
        if dim: col = "rgba(160,180,210,.08)"
        edge(l["obl"], l["ctrl"], col, 2.2 if not dim else .7, "dot" if l["fp"] else None,
             hover=f'{l["obl"]}↔{l["ctrl"]} · similarity {l["score"]:.2f}' + (" · POSSIBLE FALSE POSITIVE" if l["fp"] else ""))
    for c in ctrl_list:
        p = CTRL[c]["policy"]
        if p in pos:
            edge(c, p, "rgba(91,140,255,.16)", 1, hover=f'{c} → {p}')
    fig.add_trace(go.Scatter(x=[pos["REG"][0]], y=[pos["REG"][1]], mode="markers+text",
                             marker=dict(size=26, color=GOLD, line=dict(width=2, color=TXT)),
                             text=["REGULATION"], textposition="middle left", textfont=dict(size=10, color=GOLD_SOFT),
                             hovertext=b["sc"]["release"], hoverinfo="text", showlegend=False))
    for o in obls:
        dim = focus and o["id"] != focus
        fig.add_trace(go.Scatter(x=[pos[o["id"]][0]], y=[pos[o["id"]][1]], mode="markers+text",
                                 marker=dict(size=13, color=SEV_COLOR[o["sev"]], opacity=.25 if dim else 1,
                                             line=dict(width=1, color=TXT)),
                                 text=[o["id"]], textposition="middle left",
                                 textfont=dict(size=9, color=MUT if dim else TXT),
                                 hovertext=f'{o["id"]} · {o["title"]}<br>{o["cite"]} · conf {o["conf"]:.2f}',
                                 hoverinfo="text", showlegend=False))
    for c in ctrl_list:
        fig.add_trace(go.Scatter(x=[pos[c][0]], y=[pos[c][1]], mode="markers+text",
                                 marker=dict(size=10, color=EMBER if c in aff else MUT,
                                             line=dict(width=1, color=TXT)),
                                 text=[c.replace("CTRL-", "C")], textposition="middle right",
                                 textfont=dict(size=8.5, color="#C4D0E4"),
                                 hovertext=f'{c} · {CTRL[c]["name"]}<br>{CTRL[c]["team"]} · {CTRL[c]["process"]}',
                                 hoverinfo="text", showlegend=False))
    for p in pols:
        fig.add_trace(go.Scatter(x=[pos[p][0]], y=[pos[p][1]], mode="markers+text",
                                 marker=dict(size=12, color=VIOLET, symbol="square", line=dict(width=1, color=TXT)),
                                 text=[p.replace(" Policy", "").replace(" Standard", "")[:22]],
                                 textposition="middle right", textfont=dict(size=9, color="#CFC6FF"),
                                 hovertext=p, hoverinfo="text", showlegend=False))
    fig.update_xaxes(visible=False, range=[-1.6, 10.4])
    fig.update_yaxes(visible=False, range=[-1, max(len(obls), len(ctrl_list))])
    return fig_base(fig, 560, "Regulation → obligations → controls → policies · hover for citations")


# ---------------- main ----------------
def main():
    st.set_page_config(page_title="Compliance Radar · Legal AI Workbench", page_icon="⚖️",
                       layout="wide", initial_sidebar_state="expanded")
    st.markdown(CSS, unsafe_allow_html=True)
    init_state()
    ss = st.session_state

    with st.sidebar:
        st.markdown('<div class="kicker" style="font-size:9.5px">Legal AI Workbench</div>'
                    '<div style="font-family:Playfair Display;font-size:22px;font-weight:700;color:#E8C87A">Compliance Radar</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="sb-h">Regulatory source</div>', unsafe_allow_html=True)
        st.selectbox("Simulated amendment", list(SCENARIOS), key="sb_scenario", on_change=cb_scenario)
        st.markdown('<div class="sb-h">Pipeline playback</div>', unsafe_allow_html=True)
        if st.button("⏸ Pause pipeline" if ss.playing else "▶ Resume pipeline", key="sb_play"):
            ss.playing = not ss.playing; ss.last_tick = time.monotonic(); st.rerun()
        st.selectbox("Speed", list(SPEEDS), key="sb_speed")
        st.markdown('<div class="sb-h">Agent thresholds (live)</div>', unsafe_allow_html=True)
        st.slider("Extraction confidence floor", 0.50, 0.95, step=0.01, key="sb_ext",
                  help="Candidates below this floor are rejected or routed to manual extraction review.")
        st.slider("Mapping similarity threshold", 0.50, 0.95, step=0.01, key="sb_map",
                  help="Semantic match score required to link an obligation to a control. Lower = more false positives.")
        st.slider("Semantic strictness", 0.80, 1.40, step=0.02, key="sb_strict",
                  help="Calibration exponent on match scores. Higher = more conservative mapping.")
        st.toggle("Require counsel co-sign (dual review)", key="sb_dual")
        st.markdown('<div class="sb-h">Evidence seed</div>', unsafe_allow_html=True)
        c1, c2 = st.columns([1.6, 1])
        c1.number_input("Seed", 1, 999999, key="sb_seed")
        c2.markdown("<div style='height:27px'></div>", unsafe_allow_html=True)
        c2.button("🎲 New", key="sb_rand", on_click=cb_rand)
        st.markdown('<div class="sb-h">Actions</div>', unsafe_allow_html=True)
        st.button("↺ Reset to defaults", key="sb_reset", on_click=cb_reset)

    b = bundle(ss.sb_scenario, ss.sb_seed)
    if ss.loaded != (ss.sb_scenario, ss.sb_seed):
        ss.tasks = [dict(t) for t in b["tasks"]]
        ss.loaded = (ss.sb_scenario, ss.sb_seed)
        ss.stash = None
    view = live_view(b, ss.sb_ext, ss.sb_map, ss.sb_strict)
    T = b["total"]; ss.t = min(ss.t, T)
    interval = SPEEDS[ss.sb_speed]

    with st.sidebar:
        dfx = pd.DataFrame(ss.tasks)
        st.download_button("⬇ Export tasks CSV", dfx.to_csv(index=False),
                           file_name="compliance_tasks.csv", mime="text/csv", key="dl_csv")
        report = dict(scenario=ss.sb_scenario, jurisdiction=b["sc"]["jurisdiction"],
                      effective=b["sc"]["effective"].isoformat(), as_of=SIM_NOW.isoformat(),
                      generated=datetime.now().isoformat(timespec="seconds"),
                      thresholds=dict(extraction=ss.sb_ext, mapping=ss.sb_map, strictness=ss.sb_strict),
                      metrics=dict(extraction_accuracy=view["ext_acc"], mapping_precision=view["prec"],
                                   false_positive_rate=view["fpr"], citation_accuracy=view["cit_acc"]),
                      affected_controls=view["affected"], tasks=ss.tasks,
                      human_audit=ss.haudit,
                      disclaimer="Decision support only. No autonomous compliance determination.")
        st.download_button("⬇ Export audit report JSON", json.dumps(report, indent=2, default=str),
                           file_name="compliance_audit.json", mime="application/json", key="dl_json")
        st.caption(f"ENGINE · {len(b['obls'])} obligations × {len(CTRL)} controls · 6 agents · "
                   f"seed {ss.sb_seed} · citations preserved on every recommendation")

    # header
    hc1, hc2 = st.columns([2.3, 1.4])
    with hc1:
        st.markdown('<div class="kicker">⚖ Legal AI Workbench</div>'
                    '<div class="brand">Compliance <em>Radar</em></div><div class="brand-rule"></div>'
                    '<div class="brand-sub">Real-time monitoring of regulatory changes with AI-powered impact analysis, '
                    'obligation mapping, and audit-ready tracking. Agents map requirements to policies, controls, '
                    'processes and tasks — counsel decides.</div>', unsafe_allow_html=True)
    with hc2:
        dot = '<span class="pulse-dot"></span> LIVE INGESTION' if ss.playing else '<span class="pause-dot"></span> PAUSED'
        st.markdown(f'<div class="chiprow" style="justify-content:flex-end;margin-top:12px">'
                    f'<span class="pill">{dot}</span>'
                    f'<span class="pill">AS OF {SIM_NOW.strftime("%b %d, %Y").upper()}</span>'
                    f'<span class="pill" style="border-color:rgba(217,164,65,.5);color:#E8C87A">🔒 SOC 2 Type II · Secure · Private</span></div>',
                    unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs(["📡 Live Radar", "🕸 Mapping Graph",
                                     "🗂 Remediation Workflow", "🧪 Evaluation & Audit"])

    # ============ TAB 1 · LIVE RADAR ============
    with tab1:
        @st.fragment(run_every=interval if ss.playing else None)
        def war_room():
            now = time.monotonic()
            if ss.playing and ss.t < T and now - ss.last_tick >= interval * 0.9:
                ss.t += 1; ss.last_tick = now
                if ss.t >= T:
                    ss.playing = False; st.rerun()
            t = ss.t
            sc = b["sc"]
            n_obl = sum(1 for o in b["obls"] if b["reveal_obl"][o["id"]] <= t and o["conf"] >= ss.sb_ext)
            n_ctrl = sum(1 for c in view["affected"] if b["reveal_ctrl"].get(c, 999) <= t)
            n_pol = len({CTRL[c]["policy"] for c in view["affected"] if b["reveal_ctrl"].get(c, 999) <= t})
            n_proc = len({CTRL[c]["process"] for c in view["affected"] if b["reveal_ctrl"].get(c, 999) <= t})
            n_high = sum(1 for o in view["det"] if o["sev"] == "High" and b["reveal_obl"][o["id"]] <= t)
            n_task = sum(1 for tk in b["tasks"] if b["reveal_task"][tk["id"]] <= t)

            rc1, rc2 = st.columns([1.55, 1])
            with rc1:
                st.markdown(f'<div class="reg-card"><div>'
                            f'<div class="kicker" style="font-size:9.5px">📡 Regulatory change · new update detected</div>'
                            f'<div class="reg-title">{ss.sb_scenario} <span class="new-tag">NEW</span></div>'
                            f'<div class="reg-src">Source: {sc["authority"]} · {sc["release"]} · {sc["jurisdiction"]} · effective {fm_date(sc["effective"])}</div>'
                            f'<div class="reg-sum">{sc["summary"]}</div>'
                            f'<div class="chiprow" style="margin-top:10px">'
                            f'<span class="pill">{len(sc["versions"])} versions</span>'
                            f'<span class="pill">{sum(c["change"]=="ADDED" for c in b["clauses"])} added clauses</span>'
                            f'<span class="pill">{sum(c["change"]=="MODIFIED" for c in b["clauses"])} modified</span></div>'
                            f'</div><div>{radar_svg(b, view, t)}</div></div>', unsafe_allow_html=True)
            with rc2:
                kpis = [("Affected policies", n_pol, "of 12 in catalog", GOLD),
                        ("Controls affected", n_ctrl, "of 24 organizational controls", EMBER),
                        ("Obligations extracted", n_obl, f"{len(b['obls'])} candidates · {len(b['sc']['decoys'])} recitals rejected", BLUE),
                        ("High priority", n_high, "severity-scored by classification agent", RED),
                        ("Processes touched", n_proc, "business processes downstream", VIOLET),
                        ("Remediation drafted", n_task, "awaiting human review — never auto-implemented", GREEN)]
                cards = "".join(f'<div class="kpi" style="--ac:{c};animation-delay:{i*0.04}s">'
                                f'<div class="lbl">{l}</div><div class="val">{v}</div><div class="sub">{s}</div></div>'
                                for i, (l, v, s, c) in enumerate(kpis))
                st.markdown(f'<div class="panel" style="margin-bottom:8px"><b style="font-family:Playfair Display">Impact overview</b>'
                            f'<span class="mono" style="float:right;color:#93A6C6;font-size:10px">tick {t}/{T}</span></div>'
                            f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)

            # pipeline strip
            stage_ticks = {"INGEST": (0, 3), "EXTRACT": (4, 4 + len(b["obls"])),
                           "CLASSIFY": (5 + len(b["obls"]), 6 + len(b["obls"])),
                           "MAP": (7 + len(b["obls"]), 7 + len(b["obls"]) + math.ceil(len(view["links"]) / 3)),
                           "IMPACT": (0, 0), "VERIFY": (T - 4, T)}
            latest = {}
            for e in b["events"]:
                if e["t"] <= t: latest[e["a"]] = e["msg"]
            chips = ""
            for a in AGENTS:
                active = any(e["a"] == a["key"] and e["t"] == t for e in b["events"])
                done = any(e["a"] == a["key"] and e["t"] < t for e in b["events"])
                cls = "active" if active else ("done" if done else "")
                msg = latest.get(a["key"], "Queued · policy armed")
                chips += (f'<div class="agent-chip {cls}" style="--ac:{a["color"]}">'
                          f'<div class="a-name">{a["icon"]} {a["name"]} {"●" if active else ("✓" if done else "·")}</div>'
                          f'<div class="a-msg">{msg[:92]}</div></div>')
            st.markdown(f'<div class="agent-strip">{chips}</div>', unsafe_allow_html=True)
            st.progress(min(1.0, t / T))

            pc1, pc2, pc3 = st.columns([1.5, 1, 1.1])
            with pc1:
                st.markdown('<div class="sec-h" style="margin-top:4px">Audit trail</div>'
                            '<div class="sec-sub">All times ET · every event carries its source reference</div>', unsafe_allow_html=True)
                visible = [e for e in b["events"] if e["t"] <= t][-8:][::-1]
                items = "".join(f'<div class="feed-item" style="--ac:{AGENT_COLOR[e["a"]]}">'
                                f'<span class="f-mon">10:{42 + e["t"] // 6:02d}:{(e["t"] * 7) % 60:02d} AM</span>'
                                f'<span class="f-agent" style="color:{TONE_COLOR[e["tone"]]}">●</span> '
                                f'<span class="f-agent">{e["a"]}</span><div class="f-msg">{e["msg"]}</div></div>'
                                for e in visible)
                human = "".join(f'<div class="feed-item" style="--ac:{GOLD}"><span class="f-mon">{h["ts"]}</span>'
                                f'<span class="f-agent">YOU · COUNSEL</span><div class="f-msg">{h["action"]} · {h["ref"]}</div></div>'
                                for h in ss.haudit[-3:][::-1])
                st.markdown(f'<div class="feed">{human}{items}</div>', unsafe_allow_html=True)
            with pc2:
                fig, counts, score, label = donut_fig(view)
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, key="wr_donut")
                st.markdown(f'<div class="chiprow" style="justify-content:center">'
                            f'{badge(f"High {counts[0]}", "High")}{badge(f"Medium {counts[1]}", "Medium")}{badge(f"Low {counts[2]}", "Low")}</div>',
                            unsafe_allow_html=True)
            with pc3:
                st.markdown('<div class="sec-h" style="margin-top:4px">Owners & deadlines</div>', unsafe_allow_html=True)
                rows = ""
                for i, ow in enumerate(OWNERS):
                    due = sc["effective"] - timedelta(days=[30, 45, 60, 45, 60][i])
                    dl = days_left(due)
                    col = RED if dl < 70 else (AMBER if dl < 100 else GREEN)
                    rows += (f'<div class="owner-row"><div class="avatar" style="background:{ow["color"]}">{ow["init"]}</div>'
                             f'<div style="flex:1"><b style="font-size:12.5px">{ow["name"]}</b>'
                             f'<div style="font-size:10.5px;color:#93A6C6">{ow["role"]}</div></div>'
                             f'<div style="text-align:right"><div class="mono" style="font-size:11px">{due.strftime("%b %d, %Y")}</div>'
                             f'<div class="mono" style="font-size:10.5px;color:{col}">{dl} days left</div></div></div>')
                st.markdown(f'<div class="panel">{rows}</div>', unsafe_allow_html=True)

            st.plotly_chart(timeline_fig(b), use_container_width=True, config={"displayModeBar": False}, key="wr_timeline")

            tick_events = [e for e in b["events"] if e["t"] <= t][-6:]
            spans = "".join(f'<span><b style="color:{TONE_COLOR[e["tone"]]}">◆</b> {e["a"]}: {e["msg"]}</span>' for e in tick_events)
            st.markdown(f'<div class="ticker"><div class="ticker-inner">{spans}{spans}</div></div>', unsafe_allow_html=True)

            if t >= T:
                st.markdown(f'<div class="done"><h3>✓ Impact analysis complete · {fm_date(sc["effective"])} effective date</h3>'
                            f'<div class="chiprow"><span class="pill">{n_ctrl} controls affected</span>'
                            f'<span class="pill">{n_pol} policies</span><span class="pill">{n_task} remediation tasks drafted</span>'
                            f'<span class="pill">{len(view["flagged"])} citation flag for counsel</span></div>'
                            f'<div style="font-size:12px;color:#B9C7DF">No compliance determination was made. Open the '
                            f'<b>Remediation Workflow</b> to review, approve, co-sign or reject each proposed task — '
                            f'every recommendation preserves its citation and evidence.</div></div>', unsafe_allow_html=True)
                if st.button("↺ Replay ingestion", key="wr_replay"):
                    ss.t = 0; ss.playing = True; ss.last_tick = time.monotonic(); st.rerun()
        war_room()

    # ============ TAB 2 · MAPPING GRAPH ============
    with tab2:
        st.markdown('<div class="sec-h">Regulation-to-control mapping</div>'
                    '<div class="sec-sub">Knowledge graph over the structured regulatory database: document versions, '
                    'effective dates, jurisdictions, obligation categories, source citations and confidence scores.</div>',
                    unsafe_allow_html=True)
        gc1, gc2 = st.columns([1.4, 1])
        focus = gc1.selectbox("Focus obligation (highlights its evidence chain)",
                              ["— full graph —"] + [o["id"] for o in view["det"]], key="map_focus")
        focus = None if focus.startswith("—") else focus
        gc2.markdown(f'<div class="chiprow" style="margin-top:26px">'
                     f'<span class="legend-chip" style="font-size:10.5px;color:#B9C7DF"><span style="color:{RED}">━</span> gap</span>'
                     f'<span style="font-size:10.5px;color:#B9C7DF"><span style="color:{AMBER}">━</span> partial</span>'
                     f'<span style="font-size:10.5px;color:#B9C7DF"><span style="color:{GREEN}">━</span> covered</span>'
                     f'<span style="font-size:10.5px;color:#B9C7DF">┄ possible false positive</span></div>', unsafe_allow_html=True)
        st.plotly_chart(graph_fig(b, view, focus), use_container_width=True,
                        config={"displayModeBar": False}, key="map_graph")

        mc1, mc2 = st.columns([1.15, 1])
        with mc1:
            sel_o = focus or (view["det"][0]["id"] if view["det"] else None)
            o = next((x for x in b["obls"] if x["id"] == sel_o), None)
            if o:
                st.markdown(f'<div class="panel"><div class="chiprow">{badge(o["sev"], o["sev"])}'
                            f'{badge(o["cat"], "MODELED")}{badge(o["coverage"], o["coverage"])}'
                            f'<span class="pill">conf {o["conf"]:.2f}</span></div>'
                            f'<div class="reg-title" style="font-size:18px">{o["id"]} · {o["title"]}</div>'
                            f'<div class="quote">“{o["quote"]}”<br><span class="mono" style="font-style:normal;color:#D9A441">'
                            f'— {o["cite"]} · {b["sc"]["authority"]} · {b["sc"]["jurisdiction"]}</span></div>'
                            f'<div class="sec-sub">Matched controls (semantic similarity at current thresholds):</div>',
                            unsafe_allow_html=True)
                rows = ""
                for l in sorted([l for l in view["links"] if l["obl"] == o["id"]], key=lambda x: -x["score"]):
                    cc = CTRL[l["ctrl"]]
                    rows += (f'<tr><td class="mono">{l["ctrl"]}</td><td>{cc["name"]}</td><td>{cc["team"]}</td>'
                             f'<td><div class="bar-inline" style="width:{l["score"]*100:.0f}%"></div>'
                             f'<span class="mono" style="font-size:10px">{l["score"]:.2f}</span></td>'
                             f'<td>{badge("FALSE POSITIVE?" if l["fp"] else o["coverage"], "FAIL" if l["fp"] else o["coverage"])}</td></tr>')
                st.markdown(f'<table class="tbl"><tr><th>Control</th><th>Name</th><th>Team</th><th>Match</th><th>Status</th></tr>{rows}</table>'
                            f'<div class="chiprow" style="margin-top:8px">'
                            f'<span class="pill">Policy: {CTRL[sorted(o["truth"])[0]]["policy"]}</span>'
                            f'<span class="pill">Process: {CTRL[sorted(o["truth"])[0]]["process"]}</span></div></div>',
                            unsafe_allow_html=True)
        with mc2:
            st.markdown('<div class="sec-h" style="margin-top:0">Version diff · historical → ingested</div>', unsafe_allow_html=True)
            rows = "".join(f'<tr><td class="mono">{c["cite"]}</td><td>{badge(c["change"], c["change"])}</td>'
                           f'<td style="max-width:280px">{c["text"][:110]}…</td><td>{badge(c["sev"], c["sev"])}</td></tr>'
                           for c in b["clauses"])
            st.markdown(f'<table class="tbl"><tr><th>Clause</th><th>Change</th><th>Text (new version)</th><th>Severity</th></tr>{rows}</table>',
                        unsafe_allow_html=True)

    # ============ TAB 3 · REMEDIATION WORKFLOW ============
    with tab3:
        st.markdown('<div class="gate">⚖ <b>Human review gate.</b> Agents propose remediation; no task is implemented without '
                    'counsel approval' + (' and co-sign' if ss.sb_dual else '') + '. The platform never declares legal compliance.</div>',
                    unsafe_allow_html=True)
        if ss.dialog:
            kind, tid = ss.dialog
            if kind == "detail": detail_dialog(tid, b)
            else: edit_dialog(tid)

        tc1, tc2, tc3, tc4 = st.columns([1.4, 1.2, 1, 1])
        search = tc1.text_input("Search tasks, obligations, citations", key="f_search", placeholder="e.g. materiality, 1.05, CTRL-02…")
        f_status = tc2.multiselect("Status", STATUSES, key="f_status")
        f_sev = tc3.multiselect("Severity", ["High", "Medium", "Low"], key="f_sev")
        f_owner = tc4.selectbox("Owner", ["All owners"] + [o["name"] for o in OWNERS], key="f_owner")
        tc5, tc6, tc7, tc8 = st.columns([1.2, 1.2, 1, 1])
        f_sort = tc5.selectbox("Sort", ["Severity priority", "Due date", "Confidence", "Manual priority", "Newest"], key="f_sort")
        view_opts = ["— saved views —", "All open gaps", "High severity · counsel", "Awaiting co-sign", "Verified & implemented"] + list(ss.saved_views)
        saved = tc6.selectbox("Saved view", view_opts, key="sv_pick")
        if saved != "— saved views —":
            preset = {"All open gaps": dict(f_status=["Proposed", "In Review"], f_sev=["High", "Medium", "Low"]),
                      "High severity · counsel": dict(f_sev=["High"], f_owner="Jordan Lee"),
                      "Awaiting co-sign": dict(f_status=["Co-sign pending"]),
                      "Verified & implemented": dict(f_status=["Verified", "Implemented"])}.get(saved, ss.saved_views.get(saved, {}))
            for k, v in preset.items():
                if ss.get(k) != v: ss[k] = v; st.rerun()
        if tc7.button("💾 Save view", key="sv_save"):
            ss.saved_views[f"View {len(ss.saved_views)+1}"] = dict(f_status=ss.f_status, f_sev=ss.f_sev,
                                                                  f_owner=ss.f_owner, f_search=ss.f_search)
            st.toast("Current filters saved as a view", icon="💾")
        if tc8.button("↩ Undo", key="undo_btn") and ss.stash:
            kind, tid, old = ss.stash
            task = next((t for t in ss.tasks if t["id"] == tid), None)
            if kind == "delete" and task is None:
                ss.tasks.append(old); haudit("Restored deleted task", tid)
            elif task is not None:
                task["status"] = old; haudit("Undo — status restored", tid)
            ss.stash = None; st.toast("Undo applied", icon="↩"); st.rerun()

        with st.expander("✚ Draft a new remediation task (human-authored)"):
            with st.form("new_task", clear_on_submit=True):
                nc1, nc2, nc3 = st.columns([2, 1, 1])
                nt = nc1.text_input("Task title", placeholder="e.g. Add AG-delay escalation path to filing checklist")
                no = nc2.selectbox("Owner", [o["name"] for o in OWNERS])
                ns = nc3.selectbox("Severity", ["High", "Medium", "Low"])
                nd1, nd2 = st.columns(2)
                nd = nd1.date_input("Due date", b["sc"]["effective"] - timedelta(days=45))
                nobl = nd2.selectbox("Linked obligation", [o["id"] for o in b["obls"]])
                if st.form_submit_button("Create proposed task", type="primary") and nt:
                    o = next(x for x in b["obls"] if x["id"] == nobl)
                    k = len(ss.tasks) + 1
                    ss.tasks.append(dict(id=f"T-{k:02d}H", title=nt, obl=nobl, sev=ns, owner=no,
                                         due=nd.isoformat(), status="Proposed", conf=1.0, ord=k,
                                         cite=o["cite"], policy=CTRL[sorted(o["truth"])[0]]["policy"],
                                         draft="Human-authored task. Evidence: " + o["cite"], note=""))
                    haudit("Created task", f"T-{k:02d}H", o["cite"])
                    st.toast("Task created as Proposed — enters the human review queue", icon="✚")

        tasks = list(ss.tasks)
        q = (search or "").lower()
        if q: tasks = [t for t in tasks if q in (t["title"] + t["obl"] + t["cite"] + t["id"]).lower()]
        if f_status: tasks = [t for t in tasks if t["status"] in f_status]
        if f_sev: tasks = [t for t in tasks if t["sev"] in f_sev]
        if f_owner != "All owners": tasks = [t for t in tasks if t["owner"] == f_owner]
        sev_w = {"High": 0, "Medium": 1, "Low": 2}
        if f_sort == "Severity priority": tasks.sort(key=lambda t: (sev_w[t["sev"]], t["due"]))
        elif f_sort == "Due date": tasks.sort(key=lambda t: t["due"])
        elif f_sort == "Confidence": tasks.sort(key=lambda t: -t["conf"])
        elif f_sort == "Manual priority": tasks.sort(key=lambda t: t["ord"])
        else: tasks.sort(key=lambda t: t["id"], reverse=True)

        n_open = sum(t["status"] in ("Proposed", "In Review", "Co-sign pending") for t in ss.tasks)
        n_appr = sum(t["status"] in ("Approved", "Approved · flagged", "Verified", "Implemented") for t in ss.tasks)
        st.markdown(f'<div class="chiprow"><span class="pill">{len(tasks)} shown</span>'
                    f'<span class="pill">{n_open} awaiting review</span><span class="pill">{n_appr} approved / verified</span>'
                    f'<span class="pill">{sum(t["status"]=="Rejected" for t in ss.tasks)} rejected</span></div>',
                    unsafe_allow_html=True)
        bc1, bc2 = st.columns([1, 3])
        if bc1.button("✓ Approve selected", key="bulk_ap"):
            n = 0
            for t in ss.tasks:
                if ss.get(f"sel_{t['id']}") and t["status"] in ("Proposed", "In Review", "Co-sign pending"):
                    do_approve(t, b, co_sign=t["status"] == "Co-sign pending"); n += 1
                    ss[f"sel_{t['id']}"] = False
            st.toast(f"{n} task(s) routed through verification", icon="✓") if n else st.toast("Nothing selected", icon="·")
        bc2.caption("Bulk approval is a human action — each decision is written to the audit trail with its citation.")

        if not tasks:
            st.markdown('<div class="panel" style="color:#93A6C6">No tasks match the current filters. Adjust filters, clear search, '
                        'or draft a new task above.</div>', unsafe_allow_html=True)
        for t in tasks:
            ow = next(o for o in OWNERS if o["name"] == t["owner"])
            dl = days_left(date.fromisoformat(t["due"]))
            dl_col = RED if dl < 70 else (AMBER if dl < 100 else GREEN)
            cc1, cc2, cc3 = st.columns([0.06, 2.7, 1.25])
            cc1.checkbox("", key=f"sel_{t['id']}", label_visibility="collapsed")
            cc2.markdown(f'<div class="task-card" style="--ac:{SEV_COLOR[t["sev"]]}">'
                         f'<div class="task-title">{t["id"]} · {t["title"]}</div>'
                         f'<div class="task-meta">{badge(t["sev"], t["sev"])} '
                         f'<span class="badge" style="color:{STATUS_COLOR[t["status"]]};border-color:{STATUS_COLOR[t["status"]]}">{t["status"]}</span> '
                         f'<span class="mono">{t["obl"]} · {t["cite"]}</span><br>'
                         f'<span class="avatar" style="width:18px;height:18px;font-size:8px;display:inline-flex;background:{ow["color"]};vertical-align:middle">{ow["init"]}</span> '
                         f'{t["owner"]} · due {t["due"]} · <span style="color:{dl_col}">{dl}d left</span> · conf {t["conf"]:.2f}'
                         f'{" · 📝 " + t["note"] if t["note"] else ""}</div></div>', unsafe_allow_html=True)
            with cc3:
                a1, a2, a3 = st.columns(3)
                if a1.button("👁", key=f"dt_{t['id']}"): ss.dialog = ("detail", t["id"]); st.rerun()
                if a2.button("✎", key=f"ed_{t['id']}"): ss.dialog = ("edit", t["id"]); st.rerun()
                if a3.button("🗑", key=f"dl_{t['id']}"):
                    ss.stash = ("delete", t["id"], dict(t))
                    ss.tasks = [x for x in ss.tasks if x["id"] != t["id"]]
                    haudit("Deleted task", t["id"], t["cite"]); st.toast(f"{t['id']} deleted — undo available", icon="🗑"); st.rerun()
                a4, a5, a6 = st.columns(3)
                if t["status"] in ("Proposed", "In Review"):
                    if a4.button("✓", key=f"ap_{t['id']}"):
                        r = do_approve(t, b); st.toast(f"{t['id']} → {r}", icon="✓"); st.rerun()
                    if a5.button("✕", key=f"rj_{t['id']}"):
                        ss.stash = ("status", t["id"], t["status"]); t["status"] = "Rejected"
                        haudit("Rejected", t["id"], t["cite"]); st.toast(f"{t['id']} rejected — undo available", icon="✕"); st.rerun()
                    if a6.button("▶", key=f"rv_{t['id']}"):
                        t["status"] = "In Review"; haudit("Opened review", t["id"], t["cite"]); st.rerun()
                elif t["status"] == "Co-sign pending":
                    if a4.button("✓✓", key=f"cs_{t['id']}"):
                        r = do_approve(t, b, co_sign=True); st.toast(f"{t['id']} co-signed → {r}", icon="✓"); st.rerun()
                elif t["status"] in ("Verified",):
                    if a4.button("⚑", key=f"at_{t['id']}"):
                        t["status"] = "Implemented"; haudit("Attested implementation (human)", t["id"], t["cite"])
                        st.toast(f"{t['id']} attested by counsel", icon="⚑"); st.rerun()
                elif t["status"] == "Rejected":
                    if a4.button("↺", key=f"rs_{t['id']}"):
                        t["status"] = "Proposed"; haudit("Reopened task", t["id"], t["cite"]); st.rerun()
                if f_sort == "Manual priority":
                    if a5.button("▲", key=f"up_{t['id']}"):
                        t["ord"] -= 1.5; st.rerun()
                    if a6.button("▼", key=f"dn_{t['id']}"):
                        t["ord"] += 1.5; st.rerun()

    # ============ TAB 4 · EVALUATION & AUDIT ============
    with tab4:
        st.markdown('<div class="sec-h">Evaluation battery</div>'
                    '<div class="sec-sub">Computed live against the seeded ground-truth label set. Move the threshold sliders '
                    'in the sidebar and watch precision, recall and false positives respond.</div>', unsafe_allow_html=True)
        scores = [("Requirement extraction accuracy", view["ext_acc"] * 100, 90, "true obligations recovered + recitals rejected", GOLD),
                  ("Mapping precision", view["prec"] * 100, 85, f'{view["TP"]} true links / {view["TP"]+view["FP"]} predicted', EMBER),
                  ("False positive rate", view["fpr"] * 100, 10, f'{view["FP"]} false links / {view["FP"]+view["TN"]} non-links (lower is better)', RED),
                  ("Citation accuracy", view["cit_acc"] * 100, 95, f'{len(view["flagged"])} reference(s) flagged by verification agent', GREEN)]
        cards = "".join(f'<div class="score" style="animation-delay:{i*0.05}s"><div class="s-lbl">{l}</div>'
                        f'<div class="s-val" style="color:{c}">{v:.1f}%</div>'
                        f'{badge("PASS" if (v >= th if i != 2 else v <= th) else "REVIEW", "PASS" if (v >= th if i != 2 else v <= th) else "REVIEW")} '
                        f'<span style="font-size:10px;color:#93A6C6">{"≤" if i==2 else "≥"} {th}%</span>'
                        f'<div class="s-sub" style="margin-top:5px">{s}</div></div>'
                        for i, (l, v, th, s, c) in enumerate(scores))
        st.markdown(f'<div class="score-grid">{cards}</div>', unsafe_allow_html=True)

        ec1, ec2 = st.columns([1.5, 1])
        with ec1:
            taus = np.linspace(.5, .95, 19)
            precs, fprs = [], []
            for tau in taus:
                v2 = live_view(b, ss.sb_ext, float(tau), ss.sb_strict)
                precs.append(v2["prec"] * 100); fprs.append(v2["fpr"] * 100)
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=taus, y=precs, line=dict(color=GOLD, width=2.5), name="Mapping precision"))
            fig.add_trace(go.Scatter(x=taus, y=fprs, line=dict(color=RED, width=2.5), name="False positive rate"))
            fig.add_vline(x=ss.sb_map, line_dash="dash", line_color=EMBER,
                          annotation_text="current threshold", annotation_font=dict(size=9, color=EMBER))
            fig.update_xaxes(title_text="Mapping similarity threshold τ", title_font=dict(size=10))
            fig.update_yaxes(title_text="%", title_font=dict(size=10))
            st.plotly_chart(fig_base(fig, 300, "Threshold response · precision vs false positives"),
                            use_container_width=True, config={"displayModeBar": False}, key="ev_curve")
        with ec2:
            st.markdown(f'<div class="panel"><b style="font-family:Playfair Display">Confusion · obligation↔control pairs</b>'
                        f'<table class="tbl" style="margin-top:6px">'
                        f'<tr><td>True positives</td><td class="mono" style="color:{GREEN}">{view["TP"]}</td></tr>'
                        f'<tr><td>False positives</td><td class="mono" style="color:{RED}">{view["FP"]}</td></tr>'
                        f'<tr><td>False negatives</td><td class="mono" style="color:{AMBER}">{view["FN"]}</td></tr>'
                        f'<tr><td>True negatives</td><td class="mono">{view["TN"]}</td></tr>'
                        f'<tr><td>Recall</td><td class="mono">{view["recall"]*100:.1f}%</td></tr></table>'
                        f'<div class="sec-sub" style="margin-top:8px">Verification agent flagged:</div>', unsafe_allow_html=True)
            for o in view["flagged"]:
                st.markdown(f'<div class="feed-item" style="--ac:{RED}"><span class="f-agent">CITATION MISMATCH</span>'
                            f'<div class="f-msg">{o["id"]} cites <span class="mono">{o["cite"]}</span> — not present in the source '
                            f'clause set. Routed to counsel; recommendation withheld from auto-verification.</div></div>',
                            unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="sec-h">Historical version test bench</div>', unsafe_allow_html=True)
        if st.button("🧪 Run extraction against the prior historical version", key="bench_btn"):
            ss.bench = True
        if ss.bench:
            prior = [o for o in b["obls"] if o["prior"]]
            new = [o for o in b["obls"] if not o["prior"]]
            rows = "".join(f'<tr><td class="mono">{o["id"]}</td><td>{o["title"]}</td>'
                           f'<td class="mono">{o["cite"]}</td><td>{badge("NEW OBLIGATION", "ADDED")}</td></tr>' for o in new)
            st.markdown(f'<div class="chiprow"><span class="pill">Prior version: {len(prior)} obligations</span>'
                        f'<span class="pill">Ingested version: {len(b["obls"])} obligations</span>'
                        f'<span class="pill">{len(new)} new obligations detected</span>'
                        f'<span class="pill">Extraction accuracy on prior set: 100%</span></div>'
                        f'<table class="tbl"><tr><th>ID</th><th>Obligation</th><th>Citation</th><th>Delta</th></tr>{rows}</table>',
                        unsafe_allow_html=True)

        st.markdown('<div class="sec-h">Full audit history</div>', unsafe_allow_html=True)
        all_rows = [(f"10:{42 + e['t'] // 6:02d} AM", e["a"], e["msg"], "") for e in b["events"] if e["t"] <= ss.t]
        all_rows += [(h["ts"], h["actor"], h["action"] + " · " + h["ref"], h["cite"]) for h in ss.haudit]
        rows = "".join(f'<tr><td class="mono">{a}</td><td>{badge(bb, "VERIFIED" if bb=="You · Counsel" else "MODELED")}</td>'
                       f'<td>{c}</td><td class="mono">{d}</td></tr>' for a, bb, c, d in all_rows[::-1][:60])
        st.markdown(f'<table class="tbl"><tr><th>Time</th><th>Actor</th><th>Action</th><th>Citation</th></tr>{rows}</table>',
                    unsafe_allow_html=True)

    # ---------------- footer ----------------
    st.markdown('<div class="about"></div>', unsafe_allow_html=True)
    fa, fb, fc = st.columns(3)
    fa.markdown('<h5>Mission</h5><p>Automatically identify how new regulations affect a company’s operational policies and '
                'processes — with citations and evidence preserved on every recommendation.</p>', unsafe_allow_html=True)
    fb.markdown('<h5>Problem</h5><p>Organizations struggle to continuously interpret changing regulations and determine which '
                'internal processes require updates.</p>', unsafe_allow_html=True)
    fc.markdown('<h5>Solution</h5><p>Agents map regulatory requirements to business processes, controls, policies and '
                'implementation tasks — then route everything to human counsel.</p>', unsafe_allow_html=True)
    st.markdown('<div style="margin:8px 0"><span class="aichip">Legal document reasoning</span><span class="aichip">Knowledge graphs</span>'
                '<span class="aichip">Workflow agents</span><span class="aichip">Document retrieval</span>'
                '<span class="aichip">Semantic matching</span></div>', unsafe_allow_html=True)
    fd, fe, ff = st.columns(3)
    fd.markdown('<h5>Customers</h5><ul><li>Banks</li><li>Insurance firms</li><li>Healthcare companies</li><li>Multinational corporations</li></ul>', unsafe_allow_html=True)
    fe.markdown('<h5>Revenue</h5><ul><li>Enterprise compliance subscriptions</li><li>Industry-specific licensing</li></ul>', unsafe_allow_html=True)
    ff.markdown('<h5>Future</h5><ul><li>Multijurisdictional compliance intelligence</li><li>Continuous horizon scanning across regulators</li></ul>', unsafe_allow_html=True)
    st.markdown('<div class="trust"><div><b>🛡 Source-linked intelligence</b>Verified regulatory sources with clause-level citations</div>'
                '<div><b>⚖ Attorney-reviewed analysis</b>Human in the loop — no autonomous compliance declarations</div>'
                '<div><b>📋 Audit-ready by design</b>Complete traceability from regulation to task to decision</div></div>',
                unsafe_allow_html=True)
    st.caption("Simulated regulatory amendments and synthetic organizational data · decision support only · not legal advice · "
               "no legal change is implemented without appropriate human review.")


if __name__ == "__main__":
    main()