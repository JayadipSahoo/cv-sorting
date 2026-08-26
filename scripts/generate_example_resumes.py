#!/usr/bin/env python3
"""Generate demo resume PDFs under data/examples/resumes/."""

from __future__ import annotations

from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "examples" / "resumes"

RESUMES = {
    "01_priya_sharma.pdf": """Priya Sharma
Email: priya.sharma@example.com

Skills
Java, Spring Boot, Kafka, Docker, PostgreSQL

Experience
Senior Backend Engineer at Acme Corp (5 years)
Built REST APIs using Spring Boot.
Designed Kafka event pipelines for order processing.

Education
B.S. in Computer Science, State University

Projects
Order Processing System — Event-driven pipeline (Java, Kafka, Docker)
""",
    "02_marcus_chen.pdf": """Marcus Chen
Email: marcus.chen@example.com

Skills
Java, Spring, SQL, Redis

Experience
Backend Developer at FinServe (3 years)
Maintained payment APIs with Spring.

Education
B.S. in Computer Science, Tech College

Projects
Billing Service — Internal billing microservice (Java, SQL)
""",
    "03_elena_rossi.pdf": """Elena Rossi
Email: elena.rossi@example.com

Skills
Python, Django, PostgreSQL, Redis

Experience
Backend Engineer at DataNest (4 years)
Built REST APIs with Django.

Education
B.S. in Software Engineering, Polytechnic

Projects
Analytics API — Internal analytics service (Python, PostgreSQL)
""",
    "04_jordan_lee.pdf": """Jordan Lee
Email: jordan.lee@example.com

Skills
JVM, Micronaut, Apache Pulsar, Kubernetes

Experience
Platform Engineer at StreamCo (4 years)
Built event-driven microservices on the JVM.
Operated streaming platforms with Apache Pulsar.

Education
M.S. in Computer Science, Institute of Technology

Projects
Event Bus — Internal streaming backbone (JVM, Apache Pulsar, Kubernetes)
""",
    "05_sam_ortiz.pdf": """Sam Ortiz
Email: sam.ortiz@example.com

Skills
Photoshop, Illustrator, Figma, Brand Strategy

Experience
Graphic Designer at Studio North (6 years)
Designed marketing collateral.

Education
B.F.A. in Graphic Design, Art School

Projects
Brand Refresh — Visual identity redesign (Figma, Illustrator)
""",
    "06_aisha_khan.pdf": """Aisha Khan
Email: aisha.khan@example.com

Skills
Java, Kafka, AWS, PostgreSQL, Redis

Experience
Software Engineer at CloudLedger (4 years)
Built Java microservices and Kafka consumers for ledger events.
Deployed services on AWS.

Education
B.S. in Computer Science, Metro University

Projects
Ledger Stream — Kafka-backed ledger ingest (Java, Kafka, AWS)
""",
}


def write_pdf(path: Path, text: str) -> None:
    document = fitz.open()
    page = document.new_page()
    # insert_text wraps poorly for long blocks; use textbox
    page.insert_textbox(page.rect + (36, 36, -36, -36), text, fontsize=11)
    document.save(path)
    document.close()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in RESUMES.items():
        target = OUT / name
        write_pdf(target, text)
        print(f"wrote {target}")


if __name__ == "__main__":
    main()
