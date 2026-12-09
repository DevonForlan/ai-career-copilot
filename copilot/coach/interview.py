"""English interview practice: question sets from a job's parsed facts + rule-based answer feedback.

Answers describe the user's real experience (personal data), so feedback is computed locally by rules.
An LLM is used only if the configured provider is local (Ollama); otherwise the rule feedback stands alone.
"""
from __future__ import annotations

import json
import re

BEHAVIORAL = [
    "Tell me about yourself and why you are interested in this role.",
    "Describe a production incident you handled. What was the root cause and what did you change afterwards?",
    "Tell me about a time you disagreed with a customer or stakeholder. How did you resolve it?",
    "Describe a time you had to learn a new technology quickly to deliver something.",
    "Tell me about a project you are proud of. What was your specific contribution?",
    "Why do you want to work in {country_hint}? How do you see yourself settling into the team?",
]
SKILL_Q = {
    "MongoDB": ["How would you diagnose a slow MongoDB query in production? Walk me through the tools you would use.",
                "Explain how you would design indexes for a collection with mixed read and write workloads."],
    "Replica Sets / HA": ["What happens during a replica set election, and how do write concerns affect durability?"],
    "Sharding": ["How do you choose a shard key? Give an example of a bad shard key and its consequences."],
    "Kafka": ["How would you guarantee at-least-once delivery from Kafka into a database, and handle duplicates?"],
    "CDC": ["Compare log-based change data capture with query-based polling. When would you choose each?"],
    "Kubernetes": ["How would you run a stateful database on Kubernetes, and what are the main risks?"],
    "Python": ["Describe a Python tool or script you wrote to automate operations work. How did you test it?"],
    "SQL": ["How do you approach optimising a slow SQL query? What do you look for in the execution plan?"],
    "Observability": ["Which metrics and alerts would you set up for a database cluster, and why those?"],
    "RAG": ["Explain retrieval-augmented generation and how you would evaluate its answer quality."],
    "Vector Search": ["How does vector search work, and how would you combine it with keyword filters?"],
    "LLM": ["How would you keep confidential customer data out of prompts sent to an external LLM?"],
    "Troubleshooting": ["Walk me through how you troubleshoot an issue you have never seen before."],
    "Customer-facing": ["How do you explain a complex technical root cause to a non-technical customer?"],
}
GENERIC_TECH = "Tell me about your hands-on experience with {skill}. What problem did it solve and what would you do differently?"

FILLERS = re.compile(r"\b(um+|uh+|like,|you know|basically|actually|kind of|sort of)\b", re.I)
STAR = {   # rules-v2: explicit "Situation:" style labels count, plus a wider set of first-person verbs
    "situation": re.compile(r"\bsituation\s*:|\b(when|at the time|our (team|customer|client)|the (system|cluster|project)|we had|there was|a customer)\b", re.I),
    "task": re.compile(r"\btask\s*:|\b(my (role|task|job|responsibility|goal)|i (was (asked|responsible)|owned|had to)|needed to|the goal)\b", re.I),
    "action": re.compile(r"\baction\s*:|\b(i (built|designed|wrote|led|analy[sz]ed|migrated|fixed|implemented|created|tuned|automated|"
                         r"investigated|proposed|reviewed|added|documented|ran|set up|configured|tested|rolled out|introduced|"
                         r"worked with|coordinated|traced|profiled|benchmarked))\b", re.I),
    "result": re.compile(r"\bresults?\s*:|\b(result(ed|s)?|as a result|reduced|improved|increased|decreased|saved|cut|dropped|so that|which meant|outcome)\b", re.I),
}


def questions(job: dict | None, facts: list[dict] | None, country_hint: str = "this country") -> list[dict]:
    qs = [{"category": "behavioral", "question": q.format(country_hint=country_hint)} for q in BEHAVIORAL]
    seen = set()
    for f in facts or []:
        if f["fact_type"] not in ("skill_required", "skill_preferred") or f["value"] in seen:
            continue
        seen.add(f["value"])
        for q in SKILL_Q.get(f["value"], [GENERIC_TECH.format(skill=f["value"])])[:1]:
            qs.append({"category": "technical", "question": q, "skill": f["value"],
                       "jd_evidence": (f.get("evidence") or "")[:200]})
        if len(seen) >= 6:
            break
    if job:
        qs.append({"category": "company", "question": f"What do you know about {job['company']}, and why this {job['title']} role?"})
        qs.append({"category": "company", "question": "Do you have any questions for us?"})
    return qs


def feedback(question: str, answer: str) -> dict:
    words = re.findall(r"[A-Za-z']+", answer)
    n = len(words)
    i_count = sum(w.lower() in ("i", "i'm", "i've", "my", "me") for w in words)
    we_count = sum(w.lower() in ("we", "our", "us", "we're", "we've") for w in words)
    star = {k: bool(rx.search(answer)) for k, rx in STAR.items()}
    numbers = re.findall(r"\b\d+(?:\.\d+)?\s*(?:%|x|ms|s|seconds|minutes|hours|days|tb|gb|k|m)?\b", answer, re.I)
    fillers = [m.group(0) for m in FILLERS.finditer(answer)]
    cjk = len(re.findall(r"[一-鿿]", answer))
    tips, score = [], 100
    if cjk:
        tips.append("答案含中文字元：英文面試請全程用英文作答。"); score -= 20
    if n < 60:
        tips.append(f"太短（{n} 字）。行為題建議 120–250 字（約 1–2 分鐘口說）。"); score -= 20
    elif n > 320:
        tips.append(f"偏長（{n} 字）。精簡到 2 分鐘內，先講結論。"); score -= 10
    behavioral = not re.search(r"how would you|explain|compare|what happens|how does", question, re.I)
    if behavioral:
        missing = [k for k, v in star.items() if not v]
        if missing:
            tips.append("STAR 缺少：" + ", ".join(missing) + "（Situation/Task/Action/Result）。"); score -= 8 * len(missing)
        if we_count > i_count * 2 and we_count >= 3:
            tips.append("「we」遠多於「I」：說清楚你個人做了什麼。"); score -= 10
    if not numbers:
        tips.append("沒有量化結果：加入真實數字（時間、比例、規模）——只用你能證明的數字。"); score -= 10
    if len(fillers) >= 3:
        tips.append(f"贅詞 {len(fillers)} 次（{', '.join(sorted(set(f.lower() for f in fillers)))}）。"); score -= 5
    if not tips:
        tips.append("結構完整。下一步：計時口說練習，控制在 2 分鐘內。")
    return {"words": n, "i": i_count, "we": we_count, "star": star, "numbers": numbers[:10], "fillers": len(fillers),
            "score": max(0, score), "tips": tips, "engine": "rules-v2"}


def save(conn, job_id: int | None, category: str, question: str, answer: str) -> tuple[int, dict]:
    fb = feedback(question, answer)
    cur = conn.execute("INSERT INTO interview_answer(job_id, category, question, answer, feedback) VALUES (?,?,?,?,?)",
                       (job_id, category, question, answer, json.dumps(fb, ensure_ascii=False)))
    return cur.lastrowid, fb


def history(conn, limit: int = 30) -> list[dict]:
    rows = [dict(r) for r in conn.execute(
        """SELECT a.*, j.title AS job_title, j.company FROM interview_answer a LEFT JOIN job j ON j.id=a.job_id
           ORDER BY a.id DESC LIMIT ?""", (limit,))]
    for r in rows:
        r["feedback"] = json.loads(r["feedback"])
    return rows
