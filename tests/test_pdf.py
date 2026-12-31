import tempfile
import unittest
import zlib
from pathlib import Path

from limpadoc import pdf

PLAIN = (b"%PDF-1.7\n1 0 obj << /Author (Ana \\(Souza\\)) /Creator <FEFF0041> /Title (Proposta) >> endobj\n"
         b"2 0 obj <x:xmpmeta><dc:creator><rdf:Seq><rdf:li>Ana Souza</rdf:li></rdf:Seq></dc:creator></x:xmpmeta> endobj\n%%EOF")


class PdfTest(unittest.TestCase):
    def run_clean(self, data):
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder, "a.pdf"), Path(folder, "b.pdf")
            source.write_bytes(data)
            found = list(pdf.clean(source, target).values())
            self.assertEqual(source.read_bytes(), data)
            return found, target.read_bytes()

    def test_blanks_names_keeping_the_size(self):
        found, copy = self.run_clean(PLAIN)
        self.assertEqual(found, [3, 0, 0])
        self.assertEqual(len(copy), len(PLAIN))
        self.assertNotIn(b"Ana", copy)
        self.assertNotIn(b"FEFF", copy)
        for kept in (b"Proposta", b"<rdf:li>", b"%%EOF"):
            self.assertIn(kept, copy)

    def test_says_what_it_could_not_remove(self):
        packed = zlib.compress(b"<< /Author (Ana) >> << /Subtype /Text >>")
        found, _ = self.run_clean(b"%PDF-1.7\n<< /Filter /FlateDecode >> stream\n" + packed + b"endstream\n%%EOF")
        self.assertEqual(found, [0, 1, 1])

    def test_refuses_protected_files(self):
        with self.assertRaises(ValueError):
            self.run_clean(b"%PDF-1.7\n<< /Encrypt 3 0 R >>\n%%EOF")


if __name__ == "__main__":
    unittest.main()
