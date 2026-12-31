"""Word (.docx): author names, comments and tracked changes. The original is never written."""
import posixpath
import zipfile
from xml.dom import minidom

LIMIT = 300_000_000  # total size after unpacking
PERSONAL = {"docProps/core.xml": ("creator", "lastModifiedBy", "lastPrinted", "revision"),
            "docProps/app.xml": ("Company", "Manager", "Template", "TotalTime")}
COMMENT_PARTS = ("comments.xml", "commentsExtended.xml", "commentsIds.xml", "commentsExtensible.xml", "people.xml")
DROP_PARTS = ("docProps/custom.xml",)
COMMENT_MARKS = {"w:commentRangeStart", "w:commentRangeEnd", "w:commentReference"}
REMOVE = {"w:del", "w:moveFrom", "w:moveFromRangeStart", "w:moveFromRangeEnd", "w:moveToRangeStart", "w:moveToRangeEnd",
          "w:pPrChange", "w:rPrChange", "w:sectPrChange", "w:tblPrChange", "w:trPrChange", "w:tcPrChange", "w:tblGridChange",
          "w:numberingChange", "w:cellIns", "w:cellMerge"}
UNWRAP = {"w:ins", "w:moveTo"}


def _parse(data):
    if b"<!DOCTYPE" in data[:2000]:
        raise ValueError("unexpected DTD inside the document")
    return minidom.parseString(data)


def _elements(node):
    stack = [node]
    while stack:
        current = stack.pop()
        for child in list(current.childNodes):
            if child.nodeType == child.ELEMENT_NODE:
                yield child
                stack.append(child)


def _ancestor(node, name):
    while node is not None and getattr(node, "tagName", "") != name:
        node = node.parentNode
    return node


def _clean_text(document, found):
    """Accept the tracked changes and drop the comment marks of one part."""
    changed = False
    # deleted table rows and cells first: the mark sits inside what must go
    for element in list(_elements(document)):
        parent = element.parentNode
        outer = None
        if element.tagName == "w:del" and parent is not None and getattr(parent, "tagName", "") == "w:trPr":
            outer = _ancestor(parent, "w:tr")
        elif element.tagName == "w:cellDel":
            outer = _ancestor(element, "w:tc")
        if outer is not None and outer.parentNode is not None:
            outer.parentNode.removeChild(outer)
            found["alterações marcadas"] += 1
            changed = True
    for element in list(_elements(document)):
        parent = element.parentNode
        if parent is None:
            continue
        name = element.tagName
        if name in REMOVE:
            parent.removeChild(element)
            found["alterações marcadas"] += 1
        elif name in UNWRAP:
            while element.firstChild:
                parent.insertBefore(element.firstChild, element)
            parent.removeChild(element)
            found["alterações marcadas"] += 1
        elif name in COMMENT_MARKS:
            run = _ancestor(element, "w:r") if name == "w:commentReference" else None
            parent.removeChild(element)
            if run is not None and run.parentNode is not None and not any(
                    getattr(c, "tagName", "w:rPr") != "w:rPr" for c in run.childNodes):
                run.parentNode.removeChild(run)
        elif name == "w:vanish" and element.getAttribute("w:val") not in ("0", "false"):
            found["texto oculto (não removido)"] += 1
            continue
        elif name == "w:attachedTemplate":
            parent.removeChild(element)
            found["caminho do modelo"] += 1
        else:
            continue
        changed = True
    return changed


def _clean_properties(document, names, found):
    changed = False
    for element in list(_elements(document)):
        if element.localName in names or element.tagName.split(":")[-1] in names:
            if element.firstChild:
                found["dados de autor e empresa"] += 1
                while element.firstChild:
                    element.removeChild(element.firstChild)
                changed = True
            if element.tagName.split(":")[-1] in ("lastPrinted", "revision", "TotalTime"):
                element.parentNode.removeChild(element)
                changed = True
    return changed


def _dropped(name):
    return name in DROP_PARTS or name.startswith("docProps/thumbnail") or posixpath.basename(name) in COMMENT_PARTS


def _references(document, part, gone):
    """Take the removed parts out of the content types and relationships."""
    changed = False
    base = posixpath.dirname(posixpath.dirname(part))
    for element in list(_elements(document)):
        target = element.getAttribute("PartName").lstrip("/")
        if element.localName == "Relationship":
            link = element.getAttribute("Target")
            if element.getAttribute("Type").endswith("/attachedTemplate"):
                target = next(iter(gone), "")
            elif element.getAttribute("TargetMode") != "External":
                target = link.lstrip("/") if link.startswith("/") else posixpath.normpath(posixpath.join(base, link))
            if element.getAttribute("Type").endswith("/attachedTemplate"):
                element.parentNode.removeChild(element)
                changed = True
                continue
        if target in gone:
            element.parentNode.removeChild(element)
            changed = True
    return changed


def clean(source, target):
    """Write the clean copy in target and return how much of each trace was found."""
    found = dict.fromkeys(("dados de autor e empresa", "comentários", "alterações marcadas", "caminho do modelo",
                           "texto oculto (não removido)"), 0)
    with zipfile.ZipFile(source) as original:
        entries = original.infolist()
        if sum(e.file_size for e in entries) > LIMIT:
            raise ValueError("document too large")
        if "word/document.xml" not in original.namelist():
            raise ValueError("not a Word document (.docx)")
        gone = {e.filename for e in entries if _dropped(e.filename)}
        parts = []
        for entry in entries:
            name = entry.filename
            data = original.read(entry)
            if posixpath.basename(name) == "comments.xml":
                found["comentários"] = sum(e.tagName == "w:comment" for e in _elements(_parse(data)))
            if name in gone:
                continue
            if name == "[Content_Types].xml" or name.endswith(".rels"):
                document = _parse(data)
                if _references(document, name, gone):
                    data = document.toxml(encoding="UTF-8")
            elif name in PERSONAL:
                document = _parse(data)
                if _clean_properties(document, PERSONAL[name], found):
                    data = document.toxml(encoding="UTF-8")
            elif name.startswith("word/") and name.endswith(".xml"):
                document = _parse(data)
                if _clean_text(document, found):
                    data = document.toxml(encoding="UTF-8")
            parts.append((entry, data))
    with open(target, "xb") as handle, zipfile.ZipFile(handle, "w", zipfile.ZIP_DEFLATED) as copy:
        for entry, data in parts:
            copy.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    return found
