Bundle Generation – Quick Guide

What you have
- `bundle_builder.py`: scans your evidence, creates index CSVs and a DOCX draft.
- `pdf_bundler.py`: composes the final curated PDF with cover, front statement page, multimedia index, exhibit index, bookmarks, and footers.
- `make_bundle.sh`: one‑shot orchestrator that runs both and outputs: (1) a curated bundle and (2) a portable package with relative file links.

One‑shot usage
1) Ensure your venv exists (optional but recommended): `BASE/.bundle_venv` with PyMuPDF (fitz), pandas, pypdfium2, Pillow, rapidfuzz, pdfminer.six (and pytesseract for OCR fallback).
2) Run the script (from repo root):

   ./make_bundle.sh \
     -b "/absolute/path/to/BASE" \
     -s "Your Statement.pdf" \
     -e "YourEvidenceFolder" \
     --title "Court Bundle — Case XYZ" \
     --court "High Court" \
     --case "XYZ-12345" \
     --parties "Claimant v Defendant" \
     --hearing "2025-10-15" \
     --prepared "Your Name" \
     --front "/path/to/front_statement.txt"

Outputs
- Curated bundle: `BASE/Bundle_Output_YYYYMMDD_HHMMSS/Court_Bundle_FINAL_Curated.pdf`
- Portable package: `BASE/Bundle_Package/Court_Bundle_Package.pdf` with `evidence/` copied and all file links relative, so it works when moved.

Tips
- Front statement: edit `front_statement.txt` or pass a different file via `--front`.
- Cover fields: set `--court/--case/--parties/--hearing/--prepared` to remove placeholders.
- Viewer trust: some PDF viewers require enabling “Open external file links” for the multimedia/evidence links to launch.
- Size: to reduce size, downsample images in source PDFs, and prefer two fonts (serif/sans) in your sources.

