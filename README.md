# Court Bundle Generator

Professional legal document bundling system for creating indexed, cross-referenced court bundles with multimedia support.

## Features

- **Professional Cover Pages** - Legal format with court details, parties, case information
- **Chronological Evidence Ordering** - Exhibits sorted by timeline to match statement flow
- **Multimedia Index** - Clickable links to audio/video evidence files
- **Cross-Reference Mapping** - Automatic linking between statement paragraphs and exhibits
- **PDF Bookmarks & Navigation** - Full table of contents with clickable navigation
- **Professional Formatting** - Proper margins, footers, page numbers, zebra-striped tables

## Generated Bundles

This repository contains the bundling tools and structure for two defense bundles:

### Chevaun Ann Hefferman Defense Bundle
- 48 exhibits chronologically ordered (2021-2025)
- Complete multimedia index with video evidence
- Cross-referenced to defense statement paragraphs

### Hudson Leonard Fisher Defense Bundle  
- 26 exhibits chronologically ordered
- Matching professional styling and layout
- Coordinated defense documentation

## Technical Implementation

Built with Python using:
- **PyMuPDF** for PDF composition and manipulation
- **pdfminer.six** for text extraction from PDFs
- **pypdfium2** for handling corrupted/complex PDFs
- **rapidfuzz** for fuzzy matching between exhibits and statements
- **pandas** for data processing and CSV handling

## Usage

The bundling system automatically:
1. Scans evidence directories for all supported file types
2. Extracts text content for cross-referencing
3. Generates chronological exhibit indexes
4. Creates professional PDF bundles with working links
5. Produces both standalone and portable package versions

## File Structure

```
/
├── Bundle_Output_[timestamp]/          # Generated bundles and indexes
├── FINAL_EVIDENCE_ARCHIVE_*/           # Evidence directories
├── [Statement].pdf                     # Defense statements
└── README.md                          # This file
```

## Privacy Notice

This repository contains the structure and tools for legal document bundling. Actual evidence files and personal information have been excluded for privacy protection. The bundling system can be used with any evidence directory and statement PDF.