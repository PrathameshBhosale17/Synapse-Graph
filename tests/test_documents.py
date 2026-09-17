from io import BytesIO
import pytest
import docx

from synapse_graph.documents import read, Vocabulary
from synapse_graph.graph import load


def test_recognize_mentions():
    vocab = Vocabulary(load()[0]["skills"])
    assert vocab.find("R&D teams go to GitHub. React Native, K8s, Kubernetes, C#, C++.") == {
        "GitHub": "GitHub", "React Native": "React Native", "Kubernetes": "K8s",
        "C#": "C#", "C++": "C++"}
    assert set(vocab.find("NodeJS, SQL and AWS, Python3, JavaScript")) == {
        "Node.js", "Structured query language SQL", "Amazon Web Services AWS software",
        "Python", "JavaScript"}


def test_read_table():
    f = BytesIO()
    doc = docx.Document()
    doc.add_table(rows=1, cols=1).cell(0,0).text = "Postgres"
    doc.save(f)
    assert read("CV.DOCX", f.getvalue()) == "Postgres"


def test_pdf_text_layer():
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    pdf = PdfWriter()
    page = pdf.add_blank_page(width=600, height=800)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    text = DecodedStreamObject()
    text.set_data(b"BT /F1 12 Tf 50 740 Td (Python Docker) Tj ET")
    page[NameObject("/Contents")] = text
    data = BytesIO()
    pdf.write(data)
    assert read("synthetic.pdf", data.getvalue()) == "Python Docker"


@pytest.mark.parametrize("name,data", [("a.pdf",b"bad"), ("a.txt",b"  "), ("a.zip",b"x")])
def test_bad_files(name, data):
    with pytest.raises(ValueError):
        read(name, data)
