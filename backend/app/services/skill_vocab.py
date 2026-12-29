"""Canonical skill names -> extraction aliases.

Used by (a) light skill normalisation and (b) the MOCK resume parser's keyword
matching. Real NLP skill extraction/normalisation belongs to Member 4's module.
"""

VOCAB: dict[str, list[str]] = {
    "Python": [], "Java": [], "JavaScript": ["JS", "ECMAScript"], "TypeScript": ["TS"],
    "C++": [], "C#": [], ".NET": ["dotnet"], "PHP": [], "Kotlin": [], "Swift": [],
    "Golang": [], "Rust": [],
    "React": ["ReactJS", "React.js"], "Angular": ["AngularJS"], "Vue.js": ["Vue", "VueJS"],
    "Next.js": ["NextJS"], "Node.js": ["NodeJS", "Node"], "Express.js": ["ExpressJS", "Express"],
    "HTML": ["HTML5"], "CSS": ["CSS3"], "Tailwind CSS": ["Tailwind"], "Bootstrap": [],
    "Redux": [], "Material UI": ["MUI"],
    "SQL": [], "MySQL": [], "PostgreSQL": ["Postgres"], "MongoDB": ["Mongo"], "Redis": [],
    "SQLite": [], "Oracle": [], "Firebase": [],
    "Git": [], "GitHub": [], "Docker": [], "Kubernetes": ["K8s"], "AWS": ["Amazon Web Services"],
    "Azure": [], "GCP": ["Google Cloud"], "Linux": [], "CI/CD": [], "Jenkins": [],
    "Cloud Computing": [], "Microservices": [],
    "REST APIs": ["REST API", "RESTful API", "RESTful APIs"], "GraphQL": [],
    "FastAPI": [], "Django": [], "Flask": [], "Spring Boot": ["SpringBoot"], "Hibernate": [],
    "OOP": ["Object Oriented Programming", "Object-Oriented Programming"],
    "Data Structures": ["DSA", "Data Structures and Algorithms"], "Algorithms": [],
    "System Design": [],
    "Machine Learning": ["ML"], "Deep Learning": [], "NLP": ["Natural Language Processing"],
    "TensorFlow": [], "PyTorch": [], "Scikit-learn": ["sklearn"], "Pandas": [], "NumPy": [],
    "Statistics": [], "Data Analysis": [], "Data Visualization": [], "Power BI": [],
    "Tableau": [], "Excel": [], "Spark": ["Apache Spark", "PySpark"], "Hadoop": [], "Kafka": [],
    "MLOps": [],
    "Testing": ["Unit Testing", "Integration Testing", "Test Automation"], "Jest": [],
    "Pytest": [], "Selenium": [], "JUnit": [], "Postman": [],
    "Figma": [], "UX Research": ["User Research"], "Prototyping": [], "Design Systems": [],
    "Accessibility": ["WCAG"], "Motion": [],
    "Agile": [], "Scrum": [], "JIRA": [], "Communication": [], "Leadership": [],
    "Problem Solving": [], "Android": [], "iOS": [], "Flutter": [], "React Native": [],
    "Cybersecurity": [], "Networking": [],
}

# Extra aliases used ONLY when comparing user/job-provided skill strings
# (too ambiguous to use as free-text extraction patterns).
KEY_ONLY_ALIASES: dict[str, str] = {
    "rest": "REST APIs", "rest api": "REST APIs", "restful": "REST APIs",
    "js": "JavaScript", "ts": "TypeScript", "py": "Python", "ml": "Machine Learning",
    "dsa": "Data Structures", "node": "Node.js", "express": "Express.js",
}
