"""SaaS seat true-up audit, run inside a Floo sandbox.
Phase 1 seeds simulated seat exports for 6 tools plus an HR roster as files,
classifies every seat, writes approval_queue.json. Phase 2 reads the approval
file, writes deprovision packets per tool, scores against planted truth.
Simulated data, zero model calls.
"""
import hashlib, json, os, random, sys, time

TOOLS = {"crm": 95.0, "support_desk": 79.0, "design": 45.0,
         "analytics": 60.0, "project_tracker": 24.0, "video": 19.0}  # $/seat/month, simulated

def seed():
    rng = random.Random(2219)
    os.makedirs("/work/exports", exist_ok=True)
    roster = {}
    for i in range(420):
        roster[f"emp{i:03d}@example.com"] = {
            "status": "departed" if i >= 392 else "active",
            "name": f"Employee {i}"}
    json.dump(roster, open("/work/roster.json", "w"), indent=1)
    planted = {}
    kinds = (["departed_still_seated"] * 34 + ["inactive_90d"] * 58 +
             ["duplicate_alias"] * 22 + ["premium_unused"] * 27)
    total_seats = 0
    # Build clean seats first, then plant waste on top.
    seats_by_tool = {t: [] for t in TOOLS}
    active = [e for e, v in roster.items() if v["status"] == "active"]
    for tool in TOOLS:
        for email in rng.sample(active, rng.randint(150, 260)):
            seats_by_tool[tool].append({"email": email, "tier": "standard",
                                        "last_active_days": rng.randint(0, 45),
                                        "premium_feature_used": False})
    departed = [e for e, v in roster.items() if v["status"] == "departed"]
    kind_iter = iter(kinds)
    for kind in kinds:
      for _try in range(20):
        tool = rng.choice(list(TOOLS))
        if kind == "departed_still_seated":
            email = rng.choice(departed)
            if any(s["email"] == email for s in seats_by_tool[tool]):
                continue
            seat = {"email": email, "tier": "standard",
                    "last_active_days": rng.randint(60, 300), "premium_feature_used": False}
        elif kind == "inactive_90d":
            email = rng.choice(active)
            if any(s["email"] == email for s in seats_by_tool[tool]):
                continue
            seat = {"email": email, "tier": "standard",
                    "last_active_days": rng.randint(91, 280), "premium_feature_used": False}
        elif kind == "duplicate_alias":
            base = rng.choice(seats_by_tool[tool])["email"]
            email = base.replace("@", "+old@")
            if any(s["email"] == email for s in seats_by_tool[tool]):
                continue
            seat = {"email": email, "tier": "standard",
                    "last_active_days": rng.randint(0, 20), "premium_feature_used": False}
        else:  # premium_unused: premium tier, feature never touched
            email = rng.choice(active)
            if any(s["email"] == email for s in seats_by_tool[tool]):
                continue
            seat = {"email": email, "tier": "premium",
                    "last_active_days": rng.randint(0, 30), "premium_feature_used": False}
        seats_by_tool[tool].append(seat)
        planted[f"{tool}:{seat['email']}"] = kind
        break
    for tool, seats in seats_by_tool.items():
        total_seats += len(seats)
        json.dump(seats, open(f"/work/exports/{tool}.json", "w"), indent=1)
    json.dump(TOOLS, open("/work/prices.json", "w"), indent=1)
    json.dump(planted, open("/work/planted.json", "w"), indent=1)
    return total_seats

def audit():
    roster = json.load(open("/work/roster.json"))
    flagged, total = {}, 0
    for fname in sorted(os.listdir("/work/exports")):
        tool = fname[:-5]
        seats = json.load(open(f"/work/exports/{fname}"))
        total += len(seats)
        canonical = {s["email"].replace("+old@", "@") for s in seats}
        for s in seats:
            reasons, saving = [], 0.0
            person = roster.get(s["email"])
            if person and person["status"] == "departed":
                reasons.append("departed_still_seated"); saving = TOOLS[tool]
            elif "+old@" in s["email"] and s["email"].replace("+old@", "@") in canonical:
                reasons.append("duplicate_alias"); saving = TOOLS[tool]
            elif s["last_active_days"] > 90:
                reasons.append("inactive_90d"); saving = TOOLS[tool]
            elif s["tier"] == "premium" and not s["premium_feature_used"]:
                reasons.append("premium_unused"); saving = round(TOOLS[tool] * 0.6, 2)
            if reasons:
                flagged[f"{tool}:{s['email']}"] = {
                    "tool": tool, "email": s["email"], "reasons": reasons,
                    "monthly_saving": saving}
    return total, flagged

def phase1():
    t0 = time.perf_counter()
    seed()
    total, flagged = audit()
    by_reason = {}
    for v in flagged.values():
        for r in v["reasons"]:
            by_reason[r] = by_reason.get(r, 0) + 1
    queue = {"seats_audited": total, "flagged": flagged,
             "monthly_saving": round(sum(v["monthly_saving"] for v in flagged.values()), 2)}
    json.dump(queue, open("/work/approval_queue.json", "w"), indent=1)
    print(json.dumps({"seats_audited": total, "flagged_count": len(flagged),
                      "monthly_saving": queue["monthly_saving"],
                      "by_reason": by_reason,
                      "audit_seconds": round(time.perf_counter() - t0, 4)}))

def phase2():
    approval = json.load(open("/work/approvals.json"))
    assert approval["decision"] == "deprovision", approval
    queue = json.load(open("/work/approval_queue.json"))
    planted = json.load(open("/work/planted.json"))
    os.makedirs("/work/deprovision", exist_ok=True)
    manifest = {}
    for key, v in sorted(queue["flagged"].items()):
        packet = {**v, "action": "remove_seat" if v["reasons"] != ["premium_unused"]
                  else "downgrade_to_standard"}
        raw = json.dumps(packet, sort_keys=True)
        manifest[key] = hashlib.sha256(raw.encode()).hexdigest()
    for tool in TOOLS:
        items = [v for v in queue["flagged"].values() if v["tool"] == tool]
        json.dump(items, open(f"/work/deprovision/{tool}.json", "w"), indent=1)
    json.dump(manifest, open("/work/deprovision/manifest.json", "w"), indent=1)
    tp = len(set(queue["flagged"]) & set(planted))
    reason_match = sum(1 for k in planted if k in queue["flagged"]
                       and planted[k] in queue["flagged"][k]["reasons"])
    print(json.dumps({"packets": len(manifest), "true_positives": tp,
                      "false_positives": len(queue["flagged"]) - tp,
                      "false_negatives": len(planted) - tp,
                      "reason_match": reason_match,
                      "monthly_saving": queue["monthly_saving"]}))

if __name__ == "__main__":
    {"phase1": phase1, "phase2": phase2}[sys.argv[1]]()
