# ADR-006: OCR behind an interface, with Azure Document Intelligence as the target, not AWS Textract

Status: accepted (27 Nov 2026). Not built: the reference has the interface and the fail-fast default only.

## Context

The course uses AWS Textract for scanned pages, and Tesseract or a VLM for the rest. The learner's stack is Azure. Managed document services are paid per page, and they send document content to a vendor. We cannot test a paid service offline, and we cannot fake its output.

## Decision

- `app/ingest/ocr.py` defines `OcrProvider` and a default `NotConfiguredOcr` that raises `OcrNotConfiguredError`. A scanned page is never indexed as empty text.
- Page routing (`app/ingest/page_route.py`) decides which pages need OCR, and `needs_vlm` decides when OCR output is too poor and must go to a vision model. Both are tested offline.
- The production provider is Azure Document Intelligence (AZURE_REPLACEMENTS.md). Its prebuilt read model replaces Textract. A Tesseract provider can be added for offline runs.

## Consequences

- No scanned PDF is searchable until a provider is configured. This is deliberate: silent loss is worse than a clear error.
- Cost and data residency decide between a managed service and a self-hosted engine (course Module 5). That choice is the learner's and must be recorded in a later ADR with the measured cost per page.
- Block-level routing (tables to Markdown, logos skipped) is not built. The stage notes say so.
