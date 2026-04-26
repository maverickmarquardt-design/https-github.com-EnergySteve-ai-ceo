import sys
import random
import threading
from datetime import datetime, timedelta
from collections import deque

try:
    from flask import Flask, jsonify, render_template, request
except ImportError:
    sys.exit("Flask required. Run: pip install -r requirements.txt")

app = Flask(__name__)

AGENT_ACTIONS = {
    "Sales": [
        "Qualified 3 enterprise leads from Salesforce pipeline",
        "Sent 47 personalized follow-up emails to prospects",
        "Updated CRM with Q2 opportunity data — pipeline at $2.1M",
        "Closed discovery calls with 5 mid-market accounts",
        "Flagged 2 at-risk deals for immediate CEO review",
    ],
    "Marketing": [
        "Published 3 blog posts — projected 4,200 impressions",
        "Analyzed competitor pricing page, 3 action items queued",
        "Launched A/B test on homepage hero — variant B +18% CTR",
        "Distributed Q2 product newsletter to 14,800 subscribers",
        "Completed SEO audit — 37 optimizations recommended",
    ],
    "Finance": [
        "Generated monthly P&L variance report — $12K favorable",
        "Flagged 2 vendor invoices for contract renegotiation",
        "Updated cash flow model with March actuals",
        "Completed Series B cap table reconciliation",
        "Identified $34K in reducible SaaS spend",
    ],
    "Operations": [
        "Resolved 4 customer escalations (avg 22min response)",
        "Optimized AWS infrastructure — saving $3,200/month",
        "Updated vendor SLA tracking dashboard",
        "Coordinated Q2 OKR alignment across 6 departments",
        "Automated 3 manual reporting workflows",
    ],
    "HR": [
        "Screened 12 engineering applicants — 4 advancing",
        "Scheduled onboarding for new hire starting Monday",
        "Completed quarterly compensation benchmarking",
        "Published updated PTO policy to all-hands Slack",
        "Initiated background checks for 2 final-round candidates",
    ],
    "R&D": [
        "Completed API endpoint performance analysis — p99 < 120ms",
        "Filed 2 technical spec drafts for Q3 features",
        "Code review completed for auth module — 0 critical issues",
        "Prototyped ML recommendation engine — accuracy at 84%",
        "Resolved 11 open bugs from Q1 backlog",
    ],
}

ACTIVITY_TEMPLATES = [
    ("Sales", "🟢", "New enterprise lead qualified: Acme Corp ($240K ACV)"),
    ("Finance", "💰", "Monthly burn rate confirmed at $278K — 2% under budget"),
    ("Sales", "🏆", "Deal closed: TechFlow Inc — $84K ARR"),
    ("HR", "👤", "Offer accepted: Senior Engineer role filled"),
    ("Operations", "⚡", "AWS cost optimization deployed — $3.2K/mo saved"),
    ("R&D", "🔬", "Sprint velocity up 23% — Q3 roadmap on track"),
    ("Marketing", "📊", "Campaign ROI: $4.20 per lead (target: $5.00)"),
    ("Finance", "📈", "ARR milestone crossed: $4.25M"),
    ("Sales", "📞", "12 outbound calls completed — 3 demos booked"),
    ("HR", "🎓", "L&D budget approved: $1,200/employee for FY26"),
    ("Operations", "✅", "Customer escalation resolved: NPS score maintained"),
    ("R&D", "🚀", "Feature shipped to production: AI recommendations v2"),
    ("Marketing", "📧", "Email campaign sent: 14.8K subscribers, 34% open rate"),
    ("Finance", "🔍", "Vendor audit complete: $34K reducible spend identified"),
    ("Sales", "❌", "Deal lost: BetaCo chose competitor — pricing gap noted"),
]

INTELLIGENCE = [
    "Burn rate trending 8% below forecast — consider accelerating R&D hiring.",
    "Top 3 enterprise accounts show 94% renewal probability based on usage signals.",
    "Competitor raised Series C — recommend urgent competitive positioning review.",
    "Sales cycle shortening by 6 days QoQ — qualification process improving.",
    "Engineering velocity up 23% since Q1 — Q3 delivery risk is low.",
    "Customer NPS at 71 — top driver is response time, not product gaps.",
    "CAC payback period down to 8.2 months — unit economics improving.",
    "3 high-value accounts showing churn signals — immediate outreach recommended.",
    "Marketing spend efficiency at all-time high: $4.20 CPL vs $6.80 industry avg.",
    "Runway extended by 2 months due to Q1 collections acceleration.",
    "HR pipeline health: 4 critical roles <30 days to fill — on track.",
    "Revenue concentration risk: top 3 customers = 38% of ARR — diversify.",
]

DECISIONS = [
    {
        "id": "d1",
        "department": "Finance",
        "title": "Renew AWS Enterprise Agreement",
        "description": "3-year commit at $180K/year (vs $240K pay-as-you-go). Savings: $60K/year.",
        "impact": "critical",
        "recommendation": "Approve — strong ROI, locks in pricing before rate increases.",
        "confidence": 94,
        "value": "$60K annual savings",
    },
    {
        "id": "d2",
        "department": "Sales",
        "title": "Hire VP of Sales",
        "description": "Series B growth requires dedicated sales leadership. $240K OTE, $30K equity.",
        "impact": "high",
        "recommendation": "Approve — pipeline velocity is bottlenecked by leadership gap.",
        "confidence": 87,
        "value": "Projected 40% ARR uplift",
    },
    {
        "id": "d3",
        "department": "Operations",
        "title": "Expand to European Market",
        "description": "GDPR compliance sprint required before EU launch. 60-day timeline, $45K cost.",
        "impact": "high",
        "recommendation": "Delay 60 days — legal review incomplete, risk exposure too high.",
        "confidence": 78,
        "value": "$800K TAM expansion",
    },
    {
        "id": "d4",
        "department": "Operations",
        "title": "Upgrade to Gainsight Enterprise",
        "description": "Customer success platform upgrade enables health scoring and churn prediction.",
        "impact": "medium",
        "recommendation": "Approve — churn risk reduction justifies $48K/year cost.",
        "confidence": 91,
        "value": "Est. $120K churn prevention",
    },
    {
        "id": "d5",
        "department": "HR",
        "title": "4-Day Work Week Pilot (Engineering)",
        "description": "12-week pilot for engineering team. Benchmark productivity before company-wide rollout.",
        "impact": "medium",
        "recommendation": "Approve with monitoring — retention benefit outweighs productivity risk.",
        "confidence": 72,
        "value": "15% attrition reduction",
    },
]


class DataEngine:
    def __init__(self):
        self._lock = threading.Lock()
        self.kpis = {
            "arr": 4_230_000,
            "mrr": 352_500,
            "burn": 278_000,
            "runway": 18.4,
            "growth": 127.3,
            "cash": 5_120_000,
        }
        self.agents = [
            {"id": "sales", "name": "Sales Agent", "dept": "Sales", "status": "active", "tasks_done": 142, "tasks_active": 3, "efficiency": 94, "uptime": 99.8},
            {"id": "marketing", "name": "Marketing Agent", "dept": "Marketing", "status": "active", "tasks_done": 98, "tasks_active": 2, "efficiency": 88, "uptime": 99.2},
            {"id": "finance", "name": "Finance Agent", "dept": "Finance", "status": "thinking", "tasks_done": 211, "tasks_active": 1, "efficiency": 97, "uptime": 100.0},
            {"id": "ops", "name": "Operations Agent", "dept": "Operations", "status": "active", "tasks_done": 176, "tasks_active": 4, "efficiency": 91, "uptime": 98.7},
            {"id": "hr", "name": "HR Agent", "dept": "HR", "status": "idle", "tasks_done": 63, "tasks_active": 0, "efficiency": 85, "uptime": 97.4},
            {"id": "rd", "name": "R&D Agent", "dept": "R&D", "status": "thinking", "tasks_done": 134, "tasks_active": 2, "efficiency": 96, "uptime": 99.5},
        ]
        self.decisions = [dict(d) for d in DECISIONS]
        self.activity = deque(maxlen=50)
        self._seed_activity()
        self.intelligence = random.sample(INTELLIGENCE, 5)
        self.revenue_history = self._gen_revenue_history()
        self._tick_count = 0

    def _seed_activity(self):
        now = datetime.now()
        for i, (dept, icon, text) in enumerate(random.sample(ACTIVITY_TEMPLATES, 12)):
            ts = now - timedelta(minutes=i * 4 + random.randint(0, 3))
            self.activity.appendleft({
                "dept": dept, "icon": icon, "text": text,
                "time": ts.strftime("%H:%M"),
            })

    def _gen_revenue_history(self):
        base = 2_800_000
        months = []
        now = datetime.now()
        for i in range(12):
            m = (now - timedelta(days=30 * (11 - i)))
            months.append(m.strftime("%b"))
        values = []
        v = base
        for _ in range(12):
            v = v * random.uniform(1.02, 1.06)
            values.append(round(v))
        return {"labels": months, "values": values}

    def tick(self):
        with self._lock:
            self._tick_count += 1
            # Drift KPIs
            self.kpis["arr"] += random.randint(-5000, 15000)
            self.kpis["mrr"] = round(self.kpis["arr"] / 12)
            self.kpis["burn"] += random.randint(-2000, 2000)
            self.kpis["cash"] -= random.randint(5000, 12000)
            self.kpis["runway"] = round(self.kpis["cash"] / self.kpis["burn"], 1)
            self.kpis["growth"] += round(random.uniform(-0.3, 0.5), 1)

            # Rotate agent statuses
            statuses = ["active", "active", "active", "thinking", "idle"]
            for ag in self.agents:
                ag["status"] = random.choice(statuses)
                ag["last_action"] = random.choice(AGENT_ACTIONS[ag["dept"]])
                if ag["status"] == "active":
                    ag["tasks_done"] += random.randint(0, 2)
                    ag["tasks_active"] = random.randint(1, 5)
                elif ag["status"] == "thinking":
                    ag["tasks_active"] = random.randint(1, 2)
                else:
                    ag["tasks_active"] = 0

            # Add activity event every other tick
            if self._tick_count % 2 == 0:
                dept, icon, text = random.choice(ACTIVITY_TEMPLATES)
                self.activity.appendleft({
                    "dept": dept, "icon": icon, "text": text,
                    "time": datetime.now().strftime("%H:%M"),
                })

            # Rotate intelligence every 6 ticks
            if self._tick_count % 6 == 0:
                self.intelligence = random.sample(INTELLIGENCE, 5)

            # Extend revenue history
            self.revenue_history["values"][-1] = self.kpis["arr"]

    def get_kpis(self):
        k = self.kpis
        return {
            "arr": k["arr"],
            "mrr": k["mrr"],
            "burn": k["burn"],
            "runway": k["runway"],
            "growth": k["growth"],
            "cash": k["cash"],
        }

    def get_agents(self):
        return list(self.agents)

    def get_decisions(self):
        impact_order = {"critical": 0, "high": 1, "medium": 2}
        return sorted(self.decisions, key=lambda d: impact_order.get(d["impact"], 3))

    def get_activity(self):
        return list(self.activity)[:20]

    def get_intelligence(self):
        return list(self.intelligence)

    def get_revenue_chart(self):
        return self.revenue_history

    def resolve_decision(self, decision_id, action):
        with self._lock:
            before = len(self.decisions)
            self.decisions = [d for d in self.decisions if d["id"] != decision_id]
            if len(self.decisions) < before:
                self.activity.appendleft({
                    "dept": "CEO",
                    "icon": "✅" if action == "approve" else "❌",
                    "text": f"CEO {action}d decision — #{decision_id.upper()}",
                    "time": datetime.now().strftime("%H:%M"),
                })
                return True
        return False


engine = DataEngine()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/kpis")
def api_kpis():
    engine.tick()
    return jsonify(engine.get_kpis())


@app.route("/api/agents")
def api_agents():
    return jsonify(engine.get_agents())


@app.route("/api/decisions")
def api_decisions():
    return jsonify(engine.get_decisions())


@app.route("/api/decisions/<decision_id>/approve", methods=["POST"])
def api_approve(decision_id):
    ok = engine.resolve_decision(decision_id, "approve")
    return jsonify({"ok": ok})


@app.route("/api/decisions/<decision_id>/reject", methods=["POST"])
def api_reject(decision_id):
    ok = engine.resolve_decision(decision_id, "reject")
    return jsonify({"ok": ok})


@app.route("/api/activity")
def api_activity():
    return jsonify(engine.get_activity())


@app.route("/api/intelligence")
def api_intelligence():
    return jsonify(engine.get_intelligence())


@app.route("/api/chart/revenue")
def api_chart_revenue():
    return jsonify(engine.get_revenue_chart())


if __name__ == "__main__":
    print("\n  ╔══════════════════════════════════════╗")
    print("  ║   AI CEO  |  Command Center  v1.0   ║")
    print("  ║   http://localhost:5000              ║")
    print("  ╚══════════════════════════════════════╝\n")
    app.run(host="0.0.0.0", port=5000, debug=False)
