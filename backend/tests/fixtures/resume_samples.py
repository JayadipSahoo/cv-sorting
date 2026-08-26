SAMPLE_RESUME_PLAINTEXT = """Jane Doe
Email: jane.doe@example.com
Phone: +1-555-0100

Skills
Java, Spring Boot, Kafka

Experience
Senior Backend Engineer at Acme Corp (4 years)
Built event-driven microservices using Java and Kafka.

Education
B.Tech in Computer Science, State University

Projects
Order Processing System — Kafka-based event pipeline (Java, Kafka, Spring Boot)

Certifications
Oracle Certified Professional Java SE, Oracle, 2022
"""

VALID_LLM_RESUME_JSON = """
{
  "name": "Jane Doe",
  "skills": ["Java", "Spring Boot", "Kafka"],
  "experience": [
    {
      "company": "Acme Corp",
      "role": "Senior Backend Engineer",
      "years": 4,
      "skills": ["Java", "Kafka"],
      "responsibilities": ["Built event-driven microservices"]
    }
  ],
  "education": [
    {
      "degree": "B.Tech",
      "field": "Computer Science",
      "institution": "State University"
    }
  ],
  "projects": [
    {
      "name": "Order Processing System",
      "description": "Kafka-based event pipeline",
      "technologies": ["Java", "Kafka", "Spring Boot"]
    }
  ],
  "certifications": [
    {
      "name": "Oracle Certified Professional Java SE",
      "issuer": "Oracle",
      "year": 2022
    }
  ]
}
"""

MALFORMED_LLM_RESPONSE = "Sure! Here is the resume data: not-json"
