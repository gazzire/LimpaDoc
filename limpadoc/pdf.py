"""PDF: blank the author and program names in place. The file keeps its size, so nothing inside moves."""
import re
import zlib

LIMIT = 300_000_000
KEYS = rb"Author|Creator|Producer|LastModifiedBy|Company"
LITERAL = re.compile(rb"/(?:" + KEYS + rb")\s*\(((?:\\.|[^\\()]|\((?:\\.|[^\\()])*\))*)\)", re.DOTALL)
HEXA = re.compile(rb"/(?:" + KEYS + rb")\s*<([0-9A-Fa-f\s]*)>")
XMP = re.compile(rb"<(dc:creator|xmp:CreatorTool|pdf:Producer|pdf:Author)\b[^>]*>(.*?)</\1>", re.DOTALL)
XMP_ATTRIBUTE = re.compile(rb"\b(?:pdf:Producer|pdf:Author|xmp:CreatorTool)=\"([^\"]*)\"")
INSIDE = re.compile(rb">([^<]*)<")
NOTE = re.compile(rb"/Subtype\s*/(?:Text|FreeText|Highlight|Underline|StrikeOut|Ink|Popup)\b")
STREAM = re.compile(rb"stream\r?\n(.*?)endstream", re.DOTALL)


def _spans(data):
    """(start, end, filler) of every personal value written in the clear."""
    for found in LITERAL.finditer(data):
        yield found.start(1), found.end(1), b" "
    for found in HEXA.finditer(data):
        yield found.start(1), found.end(1), b" "
    for found in XMP.finditer(data):
        whole = data[found.start():found.end()]
        for text in INSIDE.finditer(whole):
            yield found.start() + text.start(1), found.start() + text.end(1), b" "
    for found in XMP_ATTRIBUTE.finditer(data):
        yield found.start(1), found.end(1), b" "


def _packed(data):
    """The decompressed content of the streams that can be opened."""
    for found in STREAM.finditer(data):
        try:
            yield zlib.decompressobj().decompress(found.group(1), 20_000_000)
        except zlib.error:
            continue


def _filled(value):
    return bool(value.strip(b" \t\r\n0"))


def clean(source, target):
    """Write the clean copy in target and return what was found and what could not be removed."""
    with open(source, "rb") as handle:
        data = handle.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("document too large")
    if not data.startswith(b"%PDF-"):
        raise ValueError("not a PDF")
    if b"/Encrypt" in data:
        raise ValueError("PDF protegido por senha ou restrição: não mexo")
    copy = bytearray(data)
    blanked = 0
    for start, end, filler in _spans(data):
        if _filled(data[start:end]) and _filled(bytes(copy[start:end])):
            copy[start:end] = filler * (end - start)
            blanked += 1
    hidden = notes = 0
    for content in _packed(data):
        hidden += sum(_filled(content[start:end]) for start, end, _ in _spans(content))
        notes += len(NOTE.findall(content))
    with open(target, "xb") as handle:
        handle.write(bytes(copy))
    return {"nomes de autor e programa apagados": blanked,
            "nomes guardados em parte comprimida (NÃO removidos)": hidden,
            "comentários e marcações (NÃO removidos)": notes + len(NOTE.findall(data))}
