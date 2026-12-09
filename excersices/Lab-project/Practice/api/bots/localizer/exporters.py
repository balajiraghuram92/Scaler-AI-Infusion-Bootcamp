"""Export approved units: XLIFF 1.2 for CAT-tool vendors, CSV for clients."""

import csv
import io
import xml.etree.ElementTree as ET
from collections.abc import Sequence

from pydantic import BaseModel

XLIFF_NS = "urn:oasis:names:tc:xliff:document:1.2"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


class ExportUnit(BaseModel):
    """One translatable unit: key, source text and approved target text."""

    key: str
    source: str
    target: str


def to_xliff12(units: Sequence[ExportUnit], source_lang: str, target_lang: str) -> str:
    """Build an XLIFF 1.2 document. ElementTree escapes &, < and > in text and attributes."""
    ET.register_namespace("", XLIFF_NS)
    root = ET.Element(f"{{{XLIFF_NS}}}xliff", {"version": "1.2"})
    file_el = ET.SubElement(
        root,
        f"{{{XLIFF_NS}}}file",
        {
            "original": "catalog_en-US.json",
            "source-language": source_lang,
            "target-language": target_lang,
            "datatype": "plaintext",
        },
    )
    body = ET.SubElement(file_el, f"{{{XLIFF_NS}}}body")
    for unit in units:
        unit_el = ET.SubElement(body, f"{{{XLIFF_NS}}}trans-unit", {"id": unit.key, XML_SPACE: "preserve"})
        ET.SubElement(unit_el, f"{{{XLIFF_NS}}}source").text = unit.source
        ET.SubElement(unit_el, f"{{{XLIFF_NS}}}target").text = unit.target
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")


FORMULA_PREFIXES = ("=", "+", "-", "@")


def _guard_cell(value: str) -> str:
    """Neutralise spreadsheet formula injection: a leading apostrophe stops Excel and Sheets evaluating the cell."""
    return "'" + value if value.startswith(FORMULA_PREFIXES) else value


def to_csv(units: Sequence[ExportUnit]) -> str:
    """Build a CSV with a key, source, target header (RFC 4180 line endings). Formula-like cells are guarded."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["key", "source", "target"])
    for unit in units:
        writer.writerow([_guard_cell(unit.key), _guard_cell(unit.source), _guard_cell(unit.target)])
    return buffer.getvalue()
