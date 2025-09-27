#!/usr/bin/env python3
import argparse
import os
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import fitz  # PyMuPDF


MEDIA_EXTS = {".mp3", ".m4a", ".wav", ".aac", ".ogg", ".flac", ".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}


@dataclass
class Layout:
    page_w: int = 595  # A4
    page_h: int = 842
    ml: int = 36
    mr: int = 36
    mt: int = 36
    mb: int = 60
    footer_fs: int = 9
    index_fs: int = 10
    index_hfs: int = 16
    index_lh: int = 14


@dataclass
class ExhibitRow:
    exhibit_id: str
    filename: str
    description: str
    modified: str


def read_index_csv(path: Path) -> List[ExhibitRow]:
    rows: List[ExhibitRow] = []
    with path.open(newline="") as f:
        r = csv.DictReader(f)
        for rec in r:
            rows.append(
                ExhibitRow(
                    exhibit_id=str(rec.get("exhibit_id", "")).strip(),
                    filename=str(rec.get("filename", "")).strip(),
                    description=str(rec.get("description", "")).strip(),
                    modified=str(rec.get("modified", "")).strip(),
                )
            )
    return rows


def add_footer(page: fitz.Page, left: str, right: str, layout: Layout):
    y = page.rect.height - 24
    page.draw_line((36, y - 8), (page.rect.width - 36, y - 8), color=(0.6, 0.6, 0.6), width=0.5)
    if len(left) > 110:
        left = left[:107] + "…"
    page.insert_text((36, y), left, fontname="Times-Roman", fontsize=layout.footer_fs)
    page.insert_text((page.rect.width - 36 - 120, y), right, fontname="Times-Roman", fontsize=layout.footer_fs)


def insert_pdf(doc: fitz.Document, src_path: Path, layout: Layout) -> Tuple[int, int]:
    src = fitz.open(str(src_path))
    start = doc.page_count
    cw = layout.page_w - layout.ml - layout.mr
    ch = layout.page_h - layout.mt - layout.mb
    for pno in range(src.page_count):
        sp = src.load_page(pno)
        srect = sp.rect
        scale = min(cw / srect.width, ch / srect.height)
        dw, dh = srect.width * scale, srect.height * scale
        x0 = layout.ml + (cw - dw) / 2
        y0 = layout.mt
        page = doc.new_page(width=layout.page_w, height=layout.page_h)
        page.show_pdf_page(fitz.Rect(x0, y0, x0 + dw, y0 + dh), src, pno)
    src.close()
    return start, doc.page_count - 1


def insert_image(doc: fitz.Document, img_path: Path, layout: Layout) -> Tuple[int, int]:
    page = doc.new_page(width=layout.page_w, height=layout.page_h)
    rect = page.rect
    max_w = rect.width - (layout.ml + layout.mr)
    max_h = rect.height - (layout.mt + layout.mb + 36)
    try:
        pix = fitz.Pixmap(str(img_path))
        w, h = pix.width, pix.height
        scale = min(max_w / w, max_h / h)
        dw, dh = w * scale, h * scale
        x0 = (rect.width - dw) / 2
        y0 = (rect.height - dh) / 2
        page.insert_image(fitz.Rect(x0, y0, x0 + dw, y0 + dh), filename=str(img_path))
    except Exception:
        # fallback simple insert
        page.insert_text((layout.ml, layout.mt + 40), img_path.name, fontsize=12)
    return page.number, page.number


def insert_media_placeholder(doc: fitz.Document, exhibit_id: str, description: str, target_rel: str, layout: Layout) -> Tuple[int, int]:
    page = doc.new_page(width=layout.page_w, height=layout.page_h)
    y = 120
    page.insert_text((72, y), f"{exhibit_id} – Multimedia Exhibit", fontname="Times-Bold", fontsize=16)
    y += 26
    page.insert_text((72, y), description[:120], fontname="Times-Roman", fontsize=12)
    y += 22
    page.insert_text((72, y), "Open file:", fontname="Times-Bold", fontsize=12)
    y += 18
    page.insert_text((72, y), Path(target_rel).name, fontname="Times-Roman", fontsize=12, color=(0.02, 0.2, 0.7))
    tw = fitz.get_text_length(Path(target_rel).name, fontname="Times-Roman", fontsize=12)
    rect = fitz.Rect(72, y - 10, 72 + tw + 4, y + 4)
    try:
        page.insert_link({"kind": fitz.LINK_LAUNCH, "from": rect, "file": target_rel})
    except Exception:
        pass
    return page.number, page.number


def draw_index_pages(doc: fitz.Document, lines: List[Tuple[str, str, str, str, int]], insert_at: int, layout: Layout, link_launch: bool = True):
    left = 36
    top = max(layout.mt, 72)
    right = layout.page_w - 36
    bottom = layout.page_h - layout.mb - 24
    lh = layout.index_lh
    header_gap = 24
    body_top = top + header_gap + lh * 2
    usable_lines = int((bottom - body_top) // lh)
    if usable_lines < 8:
        usable_lines = 8
    col_exh = 60
    col_page = 60
    col_mod = 80
    col_file = 140
    col_desc = (right - left) - (col_exh + col_file + col_mod + col_page)

    idx = 0
    while idx < len(lines) or idx == 0:
        page = doc.new_page(pno=insert_at, width=layout.page_w, height=layout.page_h)
        page.insert_text((left, top), "Index of Exhibits", fontname="Times-Bold", fontsize=layout.index_hfs)
        y = top + header_gap
        # header row
        page.draw_rect(fitz.Rect(left - 2, y - 10, right + 2, y + 10), fill=(0.93, 0.93, 0.93))
        page.insert_text((left, y), "Exhibit", fontname="Times-Bold", fontsize=layout.index_fs)
        page.insert_text((left + col_exh, y), "Description", fontname="Times-Bold", fontsize=layout.index_fs)
        page.insert_text((left + col_exh + col_desc, y), "File", fontname="Times-Bold", fontsize=layout.index_fs)
        page.insert_text((left + col_exh + col_desc + col_file, y), "Modified", fontname="Times-Bold", fontsize=layout.index_fs)
        page.insert_text((right - col_page, y), "Start Page", fontname="Times-Bold", fontsize=layout.index_fs)
        y = body_top
        rendered = 0
        while rendered < usable_lines and idx < len(lines):
            eid, desc, fname, modified, start_page = lines[idx]
            # first line
            page.insert_text((left, y), eid, fontsize=layout.index_fs)
            page.insert_text((left + col_exh, y), desc[:90], fontsize=layout.index_fs)
            page.insert_text((left + col_exh + col_desc, y), Path(fname).name[:40], fontsize=layout.index_fs)
            page.insert_text((left + col_exh + col_desc + col_file, y), modified[:16], fontsize=layout.index_fs)
            page.insert_text((right - col_page, y), str(start_page), fontsize=layout.index_fs)
            # internal goto links
            try:
                rect_exh = fitz.Rect(left, y - 11, left + col_exh, y + 3)
                rect_page = fitz.Rect(right - col_page, y - 11, right, y + 3)
                tgt = int(start_page) - 1
                if tgt >= 0:
                    page.insert_link({"kind": fitz.LINK_GOTO, "from": rect_exh, "page": tgt, "zoom": 0})
                    page.insert_link({"kind": fitz.LINK_GOTO, "from": rect_page, "page": tgt, "zoom": 0})
            except Exception:
                pass
            # external file link
            try:
                rect_file = fitz.Rect(left + col_exh + col_desc, y - 11, left + col_exh + col_desc + col_file, y + 3)
                if link_launch:
                    page.insert_link({"kind": fitz.LINK_LAUNCH, "from": rect_file, "file": fname})
            except Exception:
                pass
            y += lh
            rendered += 1
            idx += 1


def main():
    ap = argparse.ArgumentParser(description="Compose an indexed, paginated PDF bundle with footers and bookmarks.")
    ap.add_argument("--base", required=True)
    ap.add_argument("--statement", required=True)
    ap.add_argument("--evidence-dir", required=True)
    ap.add_argument("--index-csv", required=True)
    ap.add_argument("--xref-csv", required=False)
    ap.add_argument("--title", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--court", default="High Court")
    ap.add_argument("--case-number", default="")
    ap.add_argument("--parties", default="")
    ap.add_argument("--hearing-date", default="")
    ap.add_argument("--prepared-by", default="")
    ap.add_argument("--front-statement-file", default="")
    ap.add_argument("--index-position", default="front", choices=["front", "back"])
    ap.add_argument("--link-index", default="true", choices=["true", "false"])
    ap.add_argument("--bookmarks", default="true", choices=["true", "false"])
    ap.add_argument("--page-number-style", default="page_x_of_y", choices=["page_x_of_y", "x", "x_of_y"])
    ap.add_argument("--relative-links", default="false", choices=["true", "false"])
    ap.add_argument("--package-evidence-dir", default="")
    args = ap.parse_args()

    base = Path(args.base)
    statement_pdf = (base / args.statement).resolve()
    evidence_dir = (base / args.evidence_dir).resolve()
    index_csv = Path(args.index_csv)
    rows = read_index_csv(index_csv)

    layout = Layout()
    doc = fitz.open()
    doc.metadata["title"] = args.title

    # Cover
    cover = doc.new_page(width=layout.page_w, height=layout.page_h)
    cx = cover.rect.width / 2
    y = 100
    for text, font, size in [
        (args.court.upper() or "HIGH COURT", "Times-Bold", 16),
        ("IN THE MATTER OF:", "Times-Roman", 14),
        ("DEFENSE BUNDLE", "Times-Bold", 24),
        (args.title, "Times-Italic", 12),
    ]:
        tw = fitz.get_text_length(text, fontname=font, fontsize=size)
        cover.insert_text((cx - tw / 2, y), text, fontname=font, fontsize=size)
        y += 28
    y += 32
    meta = [
        ("Case Number:", args.case_number or "[To be assigned]"),
        ("Hearing Date:", args.hearing_date or "[To be scheduled]"),
        ("Prepared by:", args.prepared_by or ""),
    ]
    for k, v in meta:
        cover.insert_text((layout.ml, y), k, fontname="Times-Bold", fontsize=11)
        cover.insert_text((layout.ml + 120, y), v, fontname="Times-Roman", fontsize=11)
        y += 20

    # Optional front statement page
    front_offset = 1  # cover
    if args.front_statement_file:
        try:
            text = Path(args.front_statement_file).read_text(encoding="utf-8", errors="ignore").strip()
        except Exception:
            text = ""
        if text:
            page = doc.new_page(width=layout.page_w, height=layout.page_h)
            y = layout.mt + 40
            left = layout.ml
            maxw = page.rect.width - layout.ml - layout.mr
            page.insert_text((left, y), "CONFIDENTIAL LEGAL SUBMISSION", fontname="Times-Bold", fontsize=14)
            y += 30
            for raw in text.splitlines():
                if not raw.strip():
                    y += 8
                    continue
                # simple word wrap
                words = raw.strip().split()
                cur = ""
                for w in words:
                    t = (cur + " " + w).strip()
                    if fitz.get_text_length(t, fontname="Times-Roman", fontsize=11) <= maxw:
                        cur = t
                    else:
                        page.insert_text((left, y), cur, fontname="Times-Roman", fontsize=11)
                        y += 16
                        cur = w
                if cur:
                    page.insert_text((left, y), cur, fontname="Times-Roman", fontsize=11)
                    y += 16
            front_offset += 1

    # Collect file paths and insert content (statement + exhibits)
    # Import statement next to keep order similar to curated
    stmt_range = insert_pdf(doc, statement_pdf, layout)

    exhibit_ranges: Dict[str, Tuple[int, int]] = {}
    file_map: Dict[str, List[Path]] = {}
    for root, _, files in os.walk(evidence_dir):
        for name in files:
            p = Path(root) / name
            file_map.setdefault(name, []).append(p)

    for r in rows:
        paths = file_map.get(r.filename, [])
        if not paths:
            # try case-insensitive match
            for name, lst in file_map.items():
                if name.lower() == r.filename.lower():
                    paths = lst
                    break
        if not paths:
            continue
        src = sorted(paths, key=lambda p: str(p).lower())[0]
        ext = src.suffix.lower()
        if ext == ".pdf":
            start, end = insert_pdf(doc, src, layout)
        elif ext in IMAGE_EXTS:
            start, end = insert_image(doc, src, layout)
        elif ext in MEDIA_EXTS:
            # relative path inside package
            rel = str(Path(args.package_evidence_dir or "evidence") / src.relative_to(evidence_dir))
            start, end = insert_media_placeholder(doc, r.exhibit_id, r.description, rel, layout)
        else:
            # unknown: add a simple placeholder
            page = doc.new_page(width=layout.page_w, height=layout.page_h)
            page.insert_text((72, 120), f"{r.exhibit_id} – Unsupported file: {src.name}")
            start = end = page.number
        exhibit_ranges[r.exhibit_id] = (start, end)

    # Build raw index lines with 1-based start pages
    raw_lines: List[Tuple[str, str, str, str, int]] = []
    for r in rows:
        s = exhibit_ranges.get(r.exhibit_id, (None, None))[0]
        if s is None:
            continue
        raw_lines.append((r.exhibit_id, r.description, r.filename, r.modified, s + 1))

    # Multimedia index at front (list media files as relative launch links)
    media_items: List[Tuple[str, str, str]] = []
    for r in rows:
        paths = file_map.get(r.filename, [])
        if paths and paths[0].suffix.lower() in MEDIA_EXTS:
            rel = str(Path(args.package_evidence_dir or "evidence") / paths[0].relative_to(evidence_dir))
            media_items.append((r.exhibit_id, r.description, rel))

    if media_items and args.index_position == "front":
        page = doc.new_page(pno=front_offset, width=layout.page_w, height=layout.page_h)
        left = layout.ml
        top = max(layout.mt, 72)
        y = top
        page.insert_text((left, y), "Multimedia Index", fontname="Times-Bold", fontsize=layout.index_hfs)
        y += 30
        page.insert_text((left, y), f"Total media files found: {len(media_items)}", fontname="Times-Italic", fontsize=layout.index_fs)
        y += 25
        for eid, label, rel in media_items:
            page.insert_text((left, y), f"{eid} · {label}"[:90], fontsize=layout.index_fs)
            y += layout.index_lh
            disp = rel
            if len(disp) > 80:
                disp = "..." + disp[-77:]
            page.insert_text((left + 24, y), disp, fontsize=layout.index_fs - 1, color=(0.02, 0.2, 0.7))
            tw = fitz.get_text_length(disp, fontsize=layout.index_fs - 1)
            rect = fitz.Rect(left + 24, y - 11, left + 24 + tw + 4, y + 3)
            try:
                page.insert_link({"kind": fitz.LINK_LAUNCH, "from": rect, "file": rel})
            except Exception:
                pass
            y += layout.index_lh + 8
        front_offset += 1

    # Insert index pages at front and adjust shown start pages by front insertion count + index pages
    if args.index_position == "front":
        # Estimate pages needed to reserve offset for display
        left = layout.ml
        top = max(layout.mt, 72)
        right = layout.page_w - layout.mr
        bottom = layout.page_h - layout.mb - 24
        lh = layout.index_lh
        header_gap = 24
        body_top = top + header_gap + lh * 2
        usable_lines = int((bottom - body_top) // lh)
        if usable_lines < 8:
            usable_lines = 8
        index_pages_needed = max(1, (len(raw_lines) + usable_lines - 1) // usable_lines)
        corrected: List[Tuple[str, str, str, str, int]] = []
        for eid, desc, fname, modified, sp1 in raw_lines:
            corrected.append((eid, desc, fname, modified, sp1 + front_offset + index_pages_needed))
        draw_index_pages(doc, corrected, insert_at=front_offset, layout=layout, link_launch=True)
        front_offset += index_pages_needed
    else:
        draw_index_pages(doc, raw_lines, insert_at=doc.page_count, layout=layout, link_launch=True)

    # Footers for every page
    total = doc.page_count
    # Build quick reverse lookup for exhibit footers
    by_range: List[Tuple[Tuple[int, int], ExhibitRow]] = []
    row_map = {r.exhibit_id: r for r in rows}
    for eid, (s, e) in exhibit_ranges.items():
        r = row_map.get(eid)
        if r:
            by_range.append(((s + (front_offset if args.index_position == 'front' else 0), e + (front_offset if args.index_position == 'front' else 0)), r))
    for i in range(total):
        page = doc.load_page(i)
        left = ""
        # identify index/multimedia by text header
        txt = page.get_text("text")[:50]
        if i == 0:
            # cover
            continue
        elif "CONFIDENTIAL LEGAL SUBMISSION" in page.get_text("text"):
            left = "Defense Statement"
        elif "Multimedia Index" in txt:
            left = "Multimedia Index"
        elif "Index of Exhibits" in page.get_text("text"):
            left = "Index of Exhibits"
        else:
            # match exhibit range
            for (s, e), r in by_range:
                if s <= i <= e:
                    left = f"{r.exhibit_id} – {r.description[:60]}"
                    break
            if not left:
                left = "Statement/Exhibits"
        if args.page_number_style == "page_x_of_y":
            right = f"Page {i + 1} of {total}"
        elif args.page_number_style == "x_of_y":
            right = f"{i + 1} of {total}"
        else:
            right = f"{i + 1}"
        add_footer(page, left, right, layout)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out), deflate=True, clean=True)
    doc.close()
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()

