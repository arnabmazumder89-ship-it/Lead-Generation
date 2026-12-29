"""Skill vocabulary. The same patterns read the CV and the job post, so a match
always means both documents literally name the skill."""
import re

_SKILLS = {
    "React": r"react(?:\.?js)?(?!\s+(?:to|quickly|fast|native))",
    "React Native": r"react native",
    "TypeScript": r"typescript",
    "JavaScript": r"javascript",
    "Redux": r"redux(?: toolkit)?",
    "Material UI": r"material[- ]ui|mui",
    "Next.js": r"next\.?js",
    "Vue": r"vue(?:\.?js)?",
    "Angular": r"angular(?:js)?",
    "Svelte": r"svelte(?:kit)?",
    "Tailwind CSS": r"tailwind(?: ?css)?",
    "Frontend architecture": r"front[- ]?end architecture|micro[- ]?front[- ]?ends?",
    "Node.js": r"node\.?js",
    "Express": r"express\.?js|mern",
    "MongoDB": r"mongo(?:db)?|mern",
    "Python": r"python",
    "Django": r"django",
    "FastAPI": r"fastapi",
    "Flask": r"flask",
    "PostgreSQL": r"postgres(?:ql)?",
    "MySQL": r"mysql",
    "Redis": r"redis",
    "REST APIs": r"rest(?:ful)? apis?|rest/graphql|rest services",
    "GraphQL": r"graphql",
    "LangChain": r"langchain",
    "LangGraph": r"langgraph",
    "LLMs": r"llms?|large language models?",
    "RAG": r"(?-i:RAG)|retrieval[- ]augmented generation",
    "Vector databases": r"vector (?:databases?|stores?|search)|pgvector|pinecone|weaviate|qdrant",
    "n8n": r"n8n",
    "Data visualisation": r"data visuali[sz]ations?|d3(?:\.?js)?|recharts",
    "Machine learning": r"machine learning|pytorch|tensorflow",
    "Docker": r"docker",
    "Kubernetes": r"kubernetes|k8s",
    "AWS": r"(?-i:AWS)|amazon web services",
    "Azure": r"azure",
    "GCP": r"(?-i:GCP)|google cloud",
    "Terraform": r"terraform",
    "Kafka": r"kafka",
    "Go": r"golang|(?-i:Go)(?=\s*(?:,|/|\)|and\s+(?:Python|Rust|Java)))",
    "Rust": r"(?-i:Rust)",
    "Java": r"(?-i:Java)",
    "Kotlin": r"kotlin",
    "Swift": r"(?-i:Swift)(?:UI)?",
    "Ruby on Rails": r"ruby(?: on rails)?|(?-i:Rails)",
    "PHP": r"php|laravel",
    "C#/.NET": r"c#|\.net core|asp\.net",
    "C++": r"c\+\+",
}
PATTERNS = {name: re.compile(rf"(?<![\w.])(?:{p})(?!\w)", re.I) for name, p in _SKILLS.items()}

_PREFERRED = re.compile(r"nice[- ]to[- ]have|preferred|bonus|(?:is|are) a plus|desirable|good to have", re.I)


def find_skills(text: str) -> dict[str, re.Match]:
    """First literal mention of each known skill."""
    return {name: m for name, p in PATTERNS.items() if (m := p.search(text))}


def find_requirements(text: str) -> dict[str, dict]:
    """Skills a job names: {skill: {must_have, start, end}}.

    A line saying "nice to have" marks its own skills as preferred; if it is a
    heading (no skills on it) it marks everything until the next heading.
    """
    found: dict[str, dict] = {}
    offset, section_preferred = 0, False
    for line in text.splitlines(keepends=True):
        bare = line.strip()
        skills = find_skills(line)
        soft = bool(_PREFERRED.search(line))
        if bare and not skills and len(bare) < 60 and (soft or bare.endswith(":")):
            section_preferred = soft
        for name, m in skills.items():
            must = not (soft or section_preferred)
            if name not in found or (must and not found[name]["must_have"]):
                found[name] = {"must_have": must, "start": offset + m.start(), "end": offset + m.end()}
        offset += len(line)
    return found
