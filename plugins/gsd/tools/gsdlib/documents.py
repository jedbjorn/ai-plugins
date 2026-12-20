"""Simultaneous literal edits and isolated, optional visual proofs on Linux."""

import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree
from xml.sax.saxutils import escape
import zipfile

from .files import digest, need

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def literal_spans(source, pairs, label):
    """Resolve the entire batch on the unchanged source, including overlapping matches."""
    spans = []
    for old, new in pairs:
        start = source.find(old)
        need(old and start >= 0 and source.find(old, start + 1) == -1,
             f"Expected a single match for each literal edit in {label}.")
        spans.append((start, start + len(old), new))
    spans.sort(key=lambda span: span[0])
    need(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])),
         f"Overlapping literal edits in {label}. Specify disjoint source text.")
    return spans


def splice(source, spans):
    """Copy untouched slices verbatim. Replacement values are never searched."""
    parts = []
    cursor = 0
    for start, end, value in spans:
        parts.extend((source[cursor:start], value))
        cursor = end
    parts.append(source[cursor:])
    return source[:0].join(parts)


def word(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = archive.infolist()
        need(len(members) <= 5000 and sum(i.file_size for i in members) <= 64 * 1024**2 and
             len({i.filename for i in members}) == len(members), "Unsupported Word package size or duplicates.")
        need(all(not re.search(r"vbaproject|activex|embeddings/", i.filename, re.I) for i in members),
             "Embedded programs are unsupported.")
        parts = {i.filename: archive.read(i) for i in members}
    need("word/document.xml" in parts, "A standard .docx document is required.")
    xml = parts["word/document.xml"]
    need(b"<!DOCTYPE" not in xml.upper(), "Unexpected Word XML declaration.")
    root = ElementTree.fromstring(xml)
    paragraphs = ["".join((n.text or "") for n in p.iter(WORD + "t"))
                  for p in root.iter(WORD + "p")]
    layout = re.sub(rb"(<w:t\b[^>]*>)[^<]*(</w:t>)", rb"\1\2", xml)
    return members, parts, {"text": "\n".join(paragraphs), "structure": digest(layout),
                            "other_parts": {k: digest(v) for k, v in parts.items() if k != "word/document.xml"}}


def replace_word(data, replacements):
    members, parts, info = word(data)
    xml = parts["word/document.xml"].decode()
    spans = literal_spans(info["text"], replacements, "the Word document")
    need(all(not any(c in value for c in "\r\n\t") for _, _, value in spans),
         "Word replacements must stay within a single text run.")
    # Locate only the selected characters inside existing XML text elements.
    # Keep untouched escapes, markup, fonts and other package parts byte-for-byte.
    xml_spans = []
    for run in re.finditer(r"<w:t\b[^>]*>([^<]*)</w:t>", xml):
        raw = run[1]
        value = ElementTree.fromstring("<t>" + raw + "</t>").text or ""
        local = [(old, new) for old, new in replacements if old in value]
        if not local:
            continue
        # XML entity references and CRLF each represent a single logical character.
        offsets = (range(len(raw) + 1) if raw == value else
                   [m.start() for m in re.finditer(r"&[^;]+;|\r\n|.", raw, re.S)] + [len(raw)])
        need(len(offsets) == len(value) + 1, "Unsupported Word text encoding.")
        for start, end, new in literal_spans(value, local, "the Word text run"):
            xml_spans.append((run.start(1) + offsets[start], run.start(1) + offsets[end], escape(new)))
    need(len(xml_spans) == len(spans),
         "The Word edit crosses text runs or is ambiguous. Formatting was preserved.")
    parts["word/document.xml"] = splice(xml, xml_spans).encode()
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as archive:
        for i in members:
            archive.writestr(i, parts[i.filename])
    updated = result.getvalue()
    need(word(updated)[2]["text"] == splice(info["text"], spans),
         "The Word text could not be matched to the requested edits.")
    return updated


def isolated(source, destination, program, *args):
    """Expose just one input, a fresh output directory and system runtime. No network."""
    sandbox, tool = [shutil.which(p, path=os.defpath) for p in ("bwrap", program)]
    need(sandbox and tool, f"Protected document checks require Bubblewrap and {program}.")
    cmd = [sandbox, "--unshare-all", "--die-with-parent", "--new-session",
           "--ro-bind", "/usr", "/usr", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
           "--dir", "/home", "--dir", "/home/gsd", "--chdir", "/tmp",
           "--ro-bind", str(source), "/source" + source.suffix.lower(), "--bind", str(destination), "/out"]
    for path in ("/bin", "/lib", "/lib64", "/etc/fonts", "/etc/ld.so.cache", "/etc/libreoffice"):
        if os.path.exists(path):
            cmd += ["--ro-bind", os.path.realpath(path), path]
    env = {"HOME": "/home/gsd", "PATH": os.defpath, "LANG": "C.UTF-8", "SAL_USE_VCLPLUGIN": "svp"}
    run = subprocess.run([*cmd, tool, *args], env=env, capture_output=True, timeout=40)
    need(not run.returncode, "Protected document check failed. " + run.stderr.decode(errors="replace")[:400])
    return run.stdout


def pdf(source):
    word(source.read_bytes())
    with tempfile.TemporaryDirectory() as output:
        isolated(source, output, "soffice", "-env:UserInstallation=file:///tmp/gsd-profile", "--headless",
                 "--norestore", "--convert-to", "pdf", "--outdir", "/out", "/source.docx")
        target = Path(output, "source.pdf")
        need(target.is_file() and not target.is_symlink(), "Word export produced no inspectable PDF.")
        return target.read_bytes()


def proofs(source, folder):
    """Produce inspectable pages plus source text and style evidence for a reviewer."""
    folder.mkdir(parents=True)
    evidence = {}
    if source.suffix.lower() == ".docx":
        evidence["word"] = word(source.read_bytes())[2]
        rendered = folder / "render.pdf"
        rendered.write_bytes(pdf(source))
        source = rendered
    for tool, filename in [("pdftotext", "text.txt"), ("pdffonts", "fonts.txt")]:
        if tool == "pdftotext":
            isolated(source, folder, tool, "-layout", "/source.pdf", "/out/text.txt")
        else:
            (folder / filename).write_bytes(isolated(source, folder, tool, "/source.pdf"))
        evidence[tool] = (folder / filename).read_text(errors="replace")
    isolated(source, folder, "pdftoppm", "-png", "-scale-to", "1350", "/source.pdf", "/out/page")
    evidence["pages"] = sorted(str(p) for p in folder.glob("page-*.png"))
    need(evidence["pages"], "No document pages were rendered.")
    return evidence
