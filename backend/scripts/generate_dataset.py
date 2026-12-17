import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

RNG = random.Random(42)

COMPANIES = [
    ("Kinetix AI Labs", "AI & Applied ML", "Startup (11-50)", "Bengaluru"),
    ("VerveStack Systems", "Cloud & Developer Tools", "Growth (51-200)", "Gurugram"),
    ("NeevPay FinTech", "Financial Technology", "Mid-Market (201-500)", "Mumbai"),
    ("PranaHealth Tech", "Digital Health", "Startup (11-50)", "Hyderabad"),
    ("Aarohan Robotics", "Autonomous Systems", "Startup (11-50)", "Pune"),
    ("LoomGrid Analytics", "Enterprise Data", "Growth (51-200)", "Delhi NCR"),
    ("SynapseCraft AI", "Conversational AI", "Startup (11-50)", "Bengaluru"),
    ("CloudHarbor India", "Infrastructure SaaS", "Mid-Market (201-500)", "Chennai"),
    ("MetricPulse Ops", "Observability", "Startup (11-50)", "Remote (India)"),
    ("Sankhya Ledger", "B2B SaaS", "Growth (51-200)", "Gurugram"),
    ("CodeFoundry Studio", "Product Engineering", "Startup (11-50)", "Noida"),
    ("VectorLeaf AI", "Search & Retrieval", "Startup (11-50)", "Bengaluru"),
    ("OrbitCart Commerce", "E-Commerce Platform", "Mid-Market (201-500)", "Mumbai"),
    ("ShieldMesh Security", "Application Security", "Growth (51-200)", "Hyderabad"),
    ("EduSpark Labs", "EdTech", "Growth (51-200)", "Pune"),
]

ROLE_TEMPLATES = [
    {
        "track": "AI / LLM Engineering",
        "titles": [
            "AI Chatbot Development Intern",
            "Conversational AI & LLM Intern",
            "Generative AI Engineering Intern",
            "NLP & RAG Systems Intern",
            "Junior Applied AI Engineer",
            "Machine Learning Engineer",
            "LLM Application Developer",
            "AI Agents Engineer",
        ],
        "req_skills": ["Python", "LLM", "NLP", "FastAPI", "PostgreSQL"],
        "pref_skills": ["LangGraph", "pgvector", "RAG", "Docker", "PyTorch"],
        "desc": (
            "Build and evaluate production conversational AI assistants, retrieval-augmented generation (RAG) "
            "pipelines, and tool-calling agents. Work with vector embeddings, structured JSON outputs, "
            "prompt injection safeguards, and latency/relevance benchmarking."
        ),
    },
    {
        "track": "Python Backend",
        "titles": [
            "Python Backend Engineering Intern",
            "FastAPI Backend Developer Intern",
            "Backend Systems Intern",
            "Junior Python Backend Engineer",
            "Software Engineer - Python & APIs",
            "Distributed Backend Engineer",
        ],
        "req_skills": ["Python", "FastAPI", "PostgreSQL", "SQL", "REST APIs"],
        "pref_skills": ["SQLAlchemy", "Alembic", "Docker", "Redis", "Pytest"],
        "desc": (
            "Design, build, and maintain asynchronous REST APIs, database schemas, and ingestion pipelines "
            "in Python and FastAPI. Focus on query optimization, connection pooling, clean service-repository "
            "boundaries, and automated integration testing."
        ),
    },
    {
        "track": "Full-Stack & Next.js",
        "titles": [
            "Full-Stack Engineering Intern",
            "Next.js & TypeScript Intern",
            "Frontend Product Engineer Intern",
            "Junior Full-Stack Developer",
            "Software Engineer - Next.js & Python",
        ],
        "req_skills": ["TypeScript", "React", "Next.js", "Tailwind CSS", "REST APIs"],
        "pref_skills": ["PostgreSQL", "TanStack Query", "Playwright", "Python", "Supabase"],
        "desc": (
            "Craft responsive, accessible SaaS interfaces in Next.js App Router, TypeScript, and Tailwind CSS. "
            "Collaborate closely with backend engineers on SSE streaming chat UX, optimistic state updates, "
            "and Core Web Vitals performance."
        ),
    },
    {
        "track": "Data & ML Analytics",
        "titles": [
            "Data Science Intern",
            "ML & Analytics Intern",
            "Data Engineering Intern",
            "Junior Data Engineer",
            "Applied Data Scientist",
        ],
        "req_skills": ["Python", "SQL", "PostgreSQL", "Pandas", "Scikit-learn"],
        "pref_skills": ["dbt", "NumPy", "Statistics", "ETL", "Airflow"],
        "desc": (
            "Develop clean data transformation pipelines, analytical SQL models, and predictive ranking baselines. "
            "Partner with product teams to measure precision, recall, and funnel conversion metrics."
        ),
    },
    {
        "track": "Cloud & DevOps",
        "titles": [
            "Cloud & DevOps Intern",
            "Platform Engineering Intern",
            "Site Reliability Engineer (Junior)",
            "DevOps & CI/CD Engineer",
        ],
        "req_skills": ["Docker", "Linux", "GitHub Actions", "CI/CD", "PostgreSQL"],
        "pref_skills": ["Terraform", "AWS", "GCP", "Python", "Monitoring"],
        "desc": (
            "Automate containerised deployments, CI/CD test gates, health checks, and structured observability "
            "pipelines across cloud environments with least-privilege security controls."
        ),
    },
    {
        "track": "Security & QA",
        "titles": [
            "Application Security Intern",
            "QA Automation & Playwright Intern",
            "Software Development Engineer in Test",
        ],
        "req_skills": ["Python", "Playwright", "Pytest", "REST APIs", "Security"],
        "pref_skills": ["OWASP", "TypeScript", "CI/CD", "Linux", "SQL"],
        "desc": (
            "Write automated end-to-end tests, security regression checks, and API contract validations "
            "covering authentication, authorization isolation, and input sanitization."
        ),
    },
]

LOCATIONS = [
    "Bengaluru, India",
    "Gurugram, India",
    "Delhi NCR, India",
    "Hyderabad, India",
    "Pune, India",
    "Mumbai, India",
    "Noida, India",
    "Chennai, India",
    "Remote (India)",
]

WORK_MODES = ["remote", "hybrid", "onsite"]


def build_jobs(count: int = 300) -> list[dict]:
    now = datetime(2026, 12, 16, 10, 0, 0, tzinfo=timezone.utc)
    jobs: list[dict] = []

    for idx in range(1, count + 1):
        tmpl = ROLE_TEMPLATES[(idx - 1) % len(ROLE_TEMPLATES)]
        company_name, industry, size_band, hq = COMPANIES[(idx * 3) % len(COMPANIES)]
        title = tmpl["titles"][(idx // len(ROLE_TEMPLATES)) % len(tmpl["titles"])]

        is_intern = "Intern" in title
        emp_type = "internship" if is_intern else RNG.choice(["full_time", "full_time", "full_time", "contract"])
        work_mode = WORK_MODES[idx % len(WORK_MODES)]
        location = "Remote (India)" if work_mode == "remote" and idx % 2 == 0 else LOCATIONS[(idx * 5) % len(LOCATIONS)]

        if is_intern:
            min_exp = 0.0
            max_exp = RNG.choice([0.5, 1.0, 1.0])
        elif "Junior" in title:
            min_exp = RNG.choice([0.0, 1.0])
            max_exp = RNG.choice([2.0, 3.0])
        else:
            min_exp = RNG.choice([1.0, 2.0, 3.0, 4.0])
            max_exp = min_exp + RNG.choice([2.0, 3.0])

        # Salary distribution including explicit unknown values (~10%)
        if idx % 10 == 0:
            min_sal, max_sal, period = None, None, "unknown"
        elif emp_type == "internship":
            min_sal = RNG.choice([15000, 20000, 25000, 30000, 35000, 40000, 50000])
            max_sal = min_sal + RNG.choice([5000, 10000, 15000])
            period = "monthly"
        else:
            min_sal = RNG.choice([600000, 800000, 1000000, 1200000, 1600000, 2000000])
            max_sal = min_sal + RNG.choice([300000, 500000, 800000])
            period = "yearly"

        posted_days_ago = idx % 28
        posted_at = now - timedelta(days=posted_days_ago)
        # Keep 6 intentionally expired jobs to verify expired-job filtering
        if idx in {295, 296, 297, 298, 299, 300}:
            expires_at = now - timedelta(days=2)
        else:
            expires_at = posted_at + timedelta(days=45)

        req_skills = list(tmpl["req_skills"])
        pref_skills = RNG.sample(tmpl["pref_skills"], k=min(4, len(tmpl["pref_skills"])))
        if idx % 4 == 0 and "LangGraph" not in req_skills and tmpl["track"] == "AI / LLM Engineering":
            req_skills = ["Python", "LangGraph", "LLM", "RAG", "FastAPI"]

        extra_focus = (
            f"Team focus #{(idx % 9) + 1}: {tmpl['track']} at {company_name} ({industry}, {size_band}). "
            f"Work mode: {work_mode}. Required core stack: {', '.join(req_skills)}."
        )

        jobs.append(
            {
                "external_id": f"cp-demo-{idx:04d}",
                "title": title,
                "company": company_name,
                "company_industry": industry,
                "company_size": size_band,
                "company_hq": hq,
                "description": f"{tmpl['desc']} {extra_focus}",
                "required_skills": req_skills,
                "preferred_skills": pref_skills,
                "location": location,
                "work_mode": work_mode,
                "employment_type": emp_type,
                "min_experience_years": min_exp,
                "max_experience_years": max_exp,
                "min_salary": min_sal,
                "max_salary": max_sal,
                "salary_currency": "INR",
                "salary_period": period,
                "application_url": f"https://careers.example.test/jobs/cp-demo-{idx:04d}",
                "source": "synthetic_demo",
                "is_synthetic": True,
                "posted_at": posted_at.isoformat(),
                "expires_at": expires_at.isoformat(),
                "last_verified_at": now.isoformat(),
            }
        )
    return jobs


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    out_dir = root / "datasets" / "samples"
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = build_jobs(300)

    json_path = out_dir / "jobs_seed.json"
    json_path.write_text(json.dumps(jobs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    csv_path = out_dir / "jobs_seed.csv"
    fieldnames = [
        "external_id",
        "title",
        "company",
        "location",
        "work_mode",
        "employment_type",
        "min_experience_years",
        "max_experience_years",
        "min_salary",
        "max_salary",
        "salary_currency",
        "salary_period",
        "required_skills",
        "preferred_skills",
        "application_url",
        "source",
        "is_synthetic",
        "posted_at",
        "expires_at",
        "description",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in jobs:
            flat = {k: row.get(k) for k in fieldnames}
            flat["required_skills"] = ";".join(row["required_skills"])
            flat["preferred_skills"] = ";".join(row["preferred_skills"])
            writer.writerow(flat)

    provenance = """# Dataset Provenance

## `datasets/samples/jobs_seed.json` and `datasets/samples/jobs_seed.csv`

- **Status**: Synthetic demonstration dataset (`is_synthetic = true`, `source = "synthetic_demo"`).
- **Count**: 300 listings (294 active, 6 intentionally expired for expiry-lifecycle verification; ~10% with `salary_period = "unknown"` for unknown-compensation filter verification).
- **Purpose**: Provide a reproducible, legally clean, zero-scraping development and evaluation corpus across AI/LLM Engineering, Python Backend, Full-Stack Next.js, Data & ML Analytics, Cloud/DevOps, and Security/QA roles.
- **Important Notice**: Company names and application URLs (`https://careers.example.test/...`) are synthetic placeholders and must never be represented as live external job postings. The ingestion pipeline also supports importing real CSV/JSON exports or permitted public employer JSON feeds while preserving `source` and `is_synthetic` provenance flags.
"""
    (root / "datasets" / "PROVENANCE.md").write_text(provenance.strip() + "\n", encoding="utf-8", newline="\n")
    print(f"Generated {len(jobs)} jobs -> {json_path} and {csv_path}")


if __name__ == "__main__":
    main()
