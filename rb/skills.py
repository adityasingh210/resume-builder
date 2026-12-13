"""Skill vocabulary and matching. Add a line here when a JD uses a skill the tool misses."""
import re

# canonical name: aliases (all matched case-insensitively, on word boundaries)
VOCAB = {
    "Java": ["java"], "Python": ["python"], "JavaScript": ["javascript", "js", "es6"],
    "TypeScript": ["typescript"], "C++": ["c++", "cpp"], "C#": ["c#"], "Go": ["golang"],
    "Kotlin": ["kotlin"], "Rust": ["rust"], "PHP": ["php"], "SQL": ["sql"],
    "Spring Boot": ["spring boot", "springboot"], "Spring": ["spring framework", "spring mvc"],
    "Hibernate": ["hibernate"], "JPA": ["jpa", "spring data"],
    "Microservices": ["microservices", "microservice", "micro-services"],
    "REST API": ["rest api", "rest apis", "restful", "rest services"],
    "GraphQL": ["graphql"], "gRPC": ["grpc"],
    "Node.js": ["node.js", "nodejs", "node js"], "Express.js": ["express.js", "expressjs"],
    "React": ["react", "react.js", "reactjs"], "Angular": ["angular"], "Vue": ["vue", "vue.js"],
    "Next.js": ["next.js", "nextjs"], "HTML": ["html", "html5"], "CSS": ["css", "css3"],
    "Tailwind CSS": ["tailwind", "tailwind css"], "FastAPI": ["fastapi"], "Django": ["django"], "Flask": ["flask"],
    "MySQL": ["mysql"], "PostgreSQL": ["postgresql", "postgres"], "MongoDB": ["mongodb"],
    "Oracle": ["oracle"], "Redis": ["redis"], "Elasticsearch": ["elasticsearch"], "NoSQL": ["nosql"],
    "Kafka": ["kafka"], "RabbitMQ": ["rabbitmq"],
    "Docker": ["docker"], "Kubernetes": ["kubernetes", "k8s"], "AWS": ["aws", "amazon web services"],
    "Azure": ["azure"], "GCP": ["gcp", "google cloud"],
    "CI/CD": ["ci/cd", "continuous integration"], "GitHub Actions": ["github actions"], "Jenkins": ["jenkins"],
    "Git": ["git"], "Linux": ["linux"], "Nginx": ["nginx"], "Terraform": ["terraform"],
    "JUnit": ["junit"], "Mockito": ["mockito"], "Unit Testing": ["unit testing", "unit tests", "unit test"],
    "Maven": ["maven"], "Gradle": ["gradle"], "Postman": ["postman"],
    "JWT": ["jwt"], "OAuth": ["oauth", "oauth2"],
    "Data Structures and Algorithms": ["data structures", "algorithms", "dsa"],
    "OOP": ["oop", "oops", "object oriented", "object-oriented"],
    "System Design": ["system design"], "DBMS": ["dbms", "database management"],
    "Multithreading": ["multithreading", "multi-threading", "concurrency", "concurrent"],
    "Operating Systems": ["operating systems", "operating system"],
    "LLM": ["llm", "llms", "large language model", "large language models", "generative ai", "genai"],
    "Prompt Engineering": ["prompt engineering"], "RAG": ["rag", "retrieval augmented", "retrieval-augmented"],
    "LangChain": ["langchain"], "Machine Learning": ["machine learning", "ai/ml"],
    ".NET": [".net", "asp.net", "dotnet"], "SQL Server": ["sql server"], "JDBC": ["jdbc"], "Swagger": ["swagger", "openapi"],
    "Mongoose": ["mongoose"], "scikit-learn": ["scikit-learn", "sklearn"], "TensorFlow": ["tensorflow"], "PyTorch": ["pytorch"],
    "Design Patterns": ["design patterns"], "Distributed Systems": ["distributed systems"], "Caching": ["caching"],
    "Message Queues": ["message queues", "messaging queues"], "JIRA": ["jira"],
    "Agile": ["agile", "scrum"],
}


def has(text, term):
    """True if term appears as a whole word. 'java' must not match 'javascript'."""
    pattern = r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9+#])"
    return re.search(pattern, text, re.I) is not None


def aliases(skill):
    """'Java / Python' means either one is enough."""
    return [a for part in skill.split(" / ") for a in VOCAB.get(part, [part])]


def present(text, skill):
    return any(has(text, a) for a in aliases(skill))


def find_all(text):
    return [s for s in VOCAB if present(text, s)]
