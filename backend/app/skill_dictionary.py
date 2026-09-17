"""Từ điển kỹ năng dùng cho việc trích xuất thông tin từ CV.

Mỗi kỹ năng có một tên chuẩn và danh sách các cách viết khác thường gặp
trong CV tiếng Việt lẫn tiếng Anh. Khi tìm thấy bất kỳ cách viết nào,
kết quả trích xuất luôn lưu về tên chuẩn để sau này so khớp với yêu cầu
công việc được nhất quán.

Giai đoạn sau có thể thay từ điển này bằng mô hình học máy mà không phải
sửa các module khác.
"""

# Tên chuẩn của kỹ năng -> các cách viết khác của chính kỹ năng đó.
SKILL_ALIASES: dict[str, tuple[str, ...]] = {
    # Ngôn ngữ lập trình
    "Python": ("python",),
    "Java": ("java",),
    "JavaScript": ("javascript", "java script", "js"),
    "TypeScript": ("typescript", "ts"),
    "C": ("c",),
    "C++": ("c++", "cpp"),
    "C#": ("c#", "c sharp", "csharp"),
    "PHP": ("php",),
    "Go": ("golang",),
    "Kotlin": ("kotlin",),
    "Swift": ("swift",),
    "Ruby": ("ruby",),
    "R": ("r",),
    "Dart": ("dart",),
    "HTML": ("html", "html5"),
    "CSS": ("css", "css3"),
    "SQL": ("sql",),

    # Thư viện và framework
    "React": ("react", "reactjs", "react.js"),
    "Angular": ("angular", "angularjs"),
    "Vue.js": ("vue", "vuejs", "vue.js"),
    "Next.js": ("next.js", "nextjs"),
    "Node.js": ("node.js", "nodejs", "node"),
    "Express.js": ("express", "expressjs", "express.js"),
    "Tailwind CSS": ("tailwind", "tailwind css", "tailwindcss"),
    "Bootstrap": ("bootstrap",),
    "jQuery": ("jquery",),
    "FastAPI": ("fastapi", "fast api"),
    "Django": ("django",),
    "Flask": ("flask",),
    "Spring Boot": ("spring boot", "springboot", "spring"),
    "Laravel": ("laravel",),
    ".NET": (".net", "dotnet", "asp.net"),
    "Flutter": ("flutter",),
    "React Native": ("react native",),

    # Dữ liệu và trí tuệ nhân tạo
    "Pandas": ("pandas",),
    "NumPy": ("numpy",),
    "scikit-learn": ("scikit-learn", "scikit learn", "sklearn"),
    "TensorFlow": ("tensorflow",),
    "PyTorch": ("pytorch",),
    "Machine Learning": ("machine learning", "hoc may", "may hoc"),
    "Deep Learning": ("deep learning", "hoc sau"),
    "NLP": ("nlp", "natural language processing", "xu ly ngon ngu tu nhien"),
    "Data Analysis": ("data analysis", "phan tich du lieu"),
    "Power BI": ("power bi", "powerbi"),
    "Tableau": ("tableau",),
    "Excel": ("excel", "microsoft excel", "ms excel"),

    # Cơ sở dữ liệu
    "MySQL": ("mysql",),
    "PostgreSQL": ("postgresql", "postgres"),
    "SQL Server": ("sql server", "sqlserver", "ms sql"),
    "SQLite": ("sqlite",),
    "MongoDB": ("mongodb", "mongo"),
    "Redis": ("redis",),
    "Oracle": ("oracle",),

    # Công cụ và hạ tầng
    "Git": ("git",),
    "GitHub": ("github",),
    "GitLab": ("gitlab",),
    "Docker": ("docker",),
    "Kubernetes": ("kubernetes", "k8s"),
    "Linux": ("linux", "ubuntu"),
    "AWS": ("aws", "amazon web services"),
    "Azure": ("azure", "microsoft azure"),
    "Google Cloud": ("google cloud", "gcp"),
    "CI/CD": ("ci/cd", "cicd", "ci cd"),
    "REST API": ("rest api", "restful api", "restful", "rest"),
    "GraphQL": ("graphql",),
    "Postman": ("postman",),
    "Jira": ("jira",),
    "Confluence": ("confluence",),
    "Trello": ("trello",),
    "Figma": ("figma",),

    # Kỹ năng nghiệp vụ, phân tích
    "Business Analysis": (
        "business analysis",
        "business analyst",
        "phan tich nghiep vu",
        "phan tich kinh doanh",
    ),
    "Requirement Analysis": (
        "requirement analysis",
        "requirements gathering",
        "phan tich yeu cau",
        "thu thap yeu cau",
    ),
    "UML": ("uml",),
    "BPMN": ("bpmn",),
    "Wireframe": ("wireframe", "wireframing"),
    "Prototype": ("prototype", "prototyping"),
    "User Story": ("user story", "user stories"),
    "Use Case": ("use case", "use cases"),
    "Agile": ("agile",),
    "Scrum": ("scrum",),
    "Waterfall": ("waterfall",),
    "Project Management": ("project management", "quan ly du an"),
    "Software Testing": (
        "software testing",
        "manual testing",
        "kiem thu phan mem",
        "kiem thu",
        "testing",
    ),
    "Data Modeling": ("data modeling", "mo hinh du lieu"),
    "Technical Writing": (
        "technical writing",
        "documentation",
        "viet tai lieu",
        "tai lieu ky thuat",
    ),

    # Kỹ năng mềm
    "Teamwork": ("teamwork", "team work", "lam viec nhom"),
    "Communication": ("communication", "giao tiep"),
    "Problem Solving": ("problem solving", "giai quyet van de"),
    "Time Management": ("time management", "quan ly thoi gian"),
    "Presentation": ("presentation", "thuyet trinh"),
    "Critical Thinking": ("critical thinking", "tu duy phan bien"),
    "Leadership": ("leadership", "lanh dao"),

    # Ngoại ngữ và chứng chỉ ngoại ngữ
    "English": ("english", "tieng anh"),
    "Japanese": ("japanese", "tieng nhat"),
    "Korean": ("korean", "tieng han"),
    "Chinese": ("chinese", "tieng trung"),
    "TOEIC": ("toeic",),
    "IELTS": ("ielts",),
}

# Các kỹ năng viết rất ngắn, dễ trùng với từ thông thường nên chỉ nhận
# khi xuất hiện trong mục kỹ năng, không quét trên toàn bộ văn bản.
SHORT_SKILLS: frozenset[str] = frozenset({"C", "R", "Go"})

# Cách viết tắt quá ngắn cũng chỉ được nhận trong mục kỹ năng.
MAX_SHORT_ALIAS_LENGTH = 2
