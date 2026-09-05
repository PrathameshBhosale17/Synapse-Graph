"""Read one bounded document and find named tools or languages."""

import re
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from pypdf import PdfReader

MAX_BYTES = 5 * 1024 * 1024


def read(name: str, payload: bytes) -> str:
    suffix = Path(name).suffix.lower()
    if suffix not in (".txt", ".md", ".docx", ".pdf"):
        raise ValueError("Choose PDF, DOCX, TXT or Markdown.")
    if not 0 < len(payload) <= MAX_BYTES:
        raise ValueError("Choose a nonempty file up to 5 MiB.")
    stream = BytesIO(payload)
    try:
        if suffix == ".pdf":
            pdf = PdfReader(stream)
            if len(pdf.pages) > 40:
                raise ValueError("Page limit")
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        elif suffix == ".docx":
            with ZipFile(stream) as archive:
                if sum(item.file_size for item in archive.infolist()) > 32 * 1024 * 1024:
                    raise ValueError("Expanded file too large")
            doc = Document(stream)
            parts = [p.text for p in doc.paragraphs]
            parts.extend(cell.text for table in doc.tables for row in table.rows for cell in row.cells)
            text = "\n".join(parts)
        else:
            text = payload.decode("utf-8-sig")
    except Exception as exc:
        raise ValueError("Cannot read this file. Use unencrypted text documents up to 40 pages.") from exc
    clean = " ".join(text.split())
    if not clean:
        raise ValueError("No text found. Scanned pages need OCR first.")
    if len(clean) > 80000:
        raise ValueError("Document exceeds 80,000 characters.")
    return clean


SHORT = {
    "Amazon Web Services AWS software": "aws|amazon web services",
    "Amazon Elastic Compute Cloud EC2": "ec2",
    "Structured query language SQL": "sql",
    "JavaScript Object Notation JSON": "json",
    "Hypertext markup language HTML": "html|html5",
    "Cascading style sheets CSS": "css|css3",
    "Node.js": "nodejs|node js", "C#": "c sharp|csharp",
    "C++": "cpp", "Go": "golang", "JavaScript": "js",
    "PostgreSQL": "postgres", "React": "react.js|reactjs",
    "Kubernetes": "k8s", "Scikit-learn": "sklearn|scikit learn",
    "Hugging Face": "huggingface", "Microsoft .NET Framework": ".net",
    "IBM Terraform": "terraform", "Jenkins CI": "jenkins",
    "Microsoft Power BI": "powerbi", "Microsoft SQL Server": "mssql",
    "RESTful API": "rest api|rest apis|restful apis",
    "Rust programming language": "rust", "Python": "python3",
}
PREFIX = re.compile(r"^(?:Apache|Atlassian|Microsoft|Adobe|Oracle|IBM|Google|Amazon|Red Hat|The MathWorks) ")
AMBIGUOUS = {"teams","word","project","access","database","cloud","server","analytics","sheets","docs"}


class Vocabulary:
    def __init__(self, skills):
        self.terms = {}
        for name in sorted(skills):
            simple = PREFIX.sub("", name).removesuffix(" software").casefold()
            if len(simple) > 2 and simple not in AMBIGUOUS:
                self.terms[simple] = name
            for short in SHORT.get(name, "").split("|"):
                if short:
                    self.terms[short] = name
        self.terms.update((name.casefold(), name) for name in skills)
        patterns = [re.escape(key) for key in sorted(self.terms, key=len, reverse=True)]
        self.regex = re.compile(r"(?<![\w.+#])(?:" + "|".join(patterns) + r")(?![\w+#]|\.\w)", re.I)

    def find(self, text):
        evidence = {}
        for hit in self.regex.finditer(" ".join(text.split())):
            word = hit.group()
            if word.casefold() in {"c", "r", "go"} and word not in {"C","R","Go"}:
                continue
            if word in {"C", "R"} and hit.string[hit.end():].startswith("&"):
                continue
            canonical = self.terms.get(word.casefold())
            if canonical:
                evidence.setdefault(canonical, word)
        return dict(sorted(evidence.items()))
