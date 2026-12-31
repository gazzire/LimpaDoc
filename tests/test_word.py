import contextlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.dom import minidom

from limpadoc import word
from limpadoc.cli import main

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
BODY = f"""<?xml version="1.0" encoding="UTF-8"?><w:document {W}><w:body>
<w:p><w:commentRangeStart w:id="0"/><w:r><w:t>fica</w:t></w:r><w:commentRangeEnd w:id="0"/><w:r><w:rPr/><w:commentReference w:id="0"/></w:r>
<w:del w:author="Ana"><w:r><w:delText>apagado</w:delText></w:r></w:del><w:ins w:author="Ana"><w:r><w:t>novo</w:t></w:r></w:ins></w:p>
<w:tbl><w:tr><w:trPr><w:del w:author="Ana"/></w:trPr><w:tc><w:p><w:r><w:t>linha fora</w:t></w:r></w:p></w:tc></w:tr></w:tbl>
</w:body></w:document>"""
FILES = {
    "[Content_Types].xml": '<Types><Override PartName="/word/comments.xml"/><Override PartName="/word/document.xml"/></Types>',
    "word/_rels/document.xml.rels": '<Relationships><Relationship Id="1" Type="x/comments" Target="comments.xml"/></Relationships>',
    "word/document.xml": BODY,
    "word/comments.xml": f'<w:comments {W}><w:comment w:author="Ana"/></w:comments>',
    "docProps/core.xml": '<cp:coreProperties xmlns:cp="c" xmlns:dc="d"><dc:creator>Ana Souza</dc:creator><dc:title>Proposta</dc:title></cp:coreProperties>',
}


def make(folder):
    path = Path(folder, "p.docx")
    with zipfile.ZipFile(path, "w") as archive:
        for name, text in FILES.items():
            archive.writestr(name, text)
    return path


class WordTest(unittest.TestCase):
    def test_copy_has_no_traces_and_keeps_the_text(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = make(folder), Path(folder, "c.docx")
            before = source.read_bytes()
            found = word.clean(source, target)
            with zipfile.ZipFile(target) as copy:
                names = copy.namelist()
                everything = "".join(copy.read(n).decode() for n in names)
                minidom.parseString(copy.read("word/document.xml"))
            self.assertEqual(source.read_bytes(), before)
        self.assertEqual((found["comentários"], found["alterações marcadas"], found["dados de autor e empresa"]), (1, 3, 1))
        self.assertNotIn("word/comments.xml", names)
        for gone in ("Ana", "apagado", "linha fora", "comment"):
            self.assertNotIn(gone, everything)
        for kept in ("fica", "novo", "Proposta"):
            self.assertIn(kept, everything)

    def test_never_writes_over_a_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            source = make(folder)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(source)]), 0)
                self.assertEqual(main([str(source)]), 1)


if __name__ == "__main__":
    unittest.main()
