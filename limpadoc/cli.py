"""python -m limpadoc arquivo.docx [copia.docx]"""
import argparse
import sys
import zipfile
from pathlib import Path
from xml.parsers.expat import ExpatError

from . import pdf, word

CLEANERS = {".docx": word.clean, ".pdf": pdf.clean}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="limpadoc", description="Tira rastros escondidos de um documento, numa cópia.")
    parser.add_argument("files", nargs="+", help="documentos a limpar")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    failed = 0
    for name in args.files:
        source = Path(name)
        target = source.with_name(f"{source.stem}-limpo{source.suffix}")
        try:
            cleaner = CLEANERS.get(source.suffix.lower())
            if not cleaner:
                raise ValueError("só " + ", ".join(CLEANERS))
            if target.exists():
                raise ValueError(f"a cópia já existe: {target.name}")
            found = cleaner(source, target)
        except (OSError, ValueError, zipfile.BadZipFile, ExpatError) as error:
            print(f"limpadoc: {source.name}: {error}", file=sys.stderr)
            failed = 1
            continue
        print(f"{source.name} -> {target.name}")
        for what, count in found.items():
            if count:
                print(f"  {what}: {count}")
        if not any(found.values()):
            print("  nada encontrado")
    return failed
