"""
analyser.py – AI analyser/summariser for a single stock, powered by OpenAI.

Answers predetermined and ad-hoc questions about a company using:
  - the stored "About" text and "Key Points" commentary
  - the registered Annual Report PDF, optionally filtered down to only the
    pages whose extracted text matches a keyword list (see
    config.ANALYSER_PDF_KEYWORDS) before being uploaded to OpenAI's Files API
    and passed to the Responses API as a native file input — keeps large
    reports out of the model's context window and cuts token cost
  - live web search, for information not present in the stored documents

Requires the OPENAI_API_KEY environment variable. See config.OPENAI_MODEL
for the model used, config.ANALYSER_QUESTIONS for the predetermined question
set, and config.ANALYSER_PDF_KEYWORDS for the default page filter.
"""

from __future__ import annotations

import io
import logging
import os

import requests
from pypdf import PdfReader, PdfWriter

import config
import storage

log = logging.getLogger(__name__)

try:
    from openai import OpenAI, BadRequestError
except ImportError:  # pragma: no cover
    OpenAI = None
    BadRequestError = None

_client = None


def _get_client():
    global _client
    if OpenAI is None:
        raise RuntimeError(
            "The 'openai' package is not installed. Run: pip install openai"
        )
    if _client is None:
        _client = OpenAI()  # reads OPENAI_API_KEY from the environment
    return _client


def is_configured() -> bool:
    """True if the openai package is installed and an API key is available."""
    return OpenAI is not None and bool(os.environ.get("OPENAI_API_KEY"))


def _download_pdf(url: str) -> bytes | None:
    try:
        resp = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        return resp.content
    except Exception as exc:
        log.warning("Failed to download PDF %s: %s", url, exc)
        return None


def filter_pdf_pages(pdf_bytes: bytes, keywords: list[str]) -> tuple[bytes | None, int, int]:
    """
    Return (filtered_pdf_bytes, matched_page_count, total_page_count).
    filtered_pdf_bytes is None if no page matched any keyword (or the PDF
    couldn't be parsed, in which case matched_page_count is -1 and the
    original bytes should be used as-is by the caller).
    Keywords are matched case-insensitively against each page's extracted text.
    """
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
    except Exception as exc:
        log.warning("Failed to parse PDF for keyword filtering: %s", exc)
        return pdf_bytes, -1, -1

    total = len(reader.pages)
    lowered = [k.strip().lower() for k in keywords if k.strip()]
    if not lowered:
        return pdf_bytes, total, total

    writer = PdfWriter()
    matched = 0
    for page in reader.pages:
        try:
            text = (page.extract_text() or "").lower()
        except Exception:
            text = ""
        if any(kw in text for kw in lowered):
            writer.add_page(page)
            matched += 1

    if matched == 0:
        return None, 0, total

    out = io.BytesIO()
    writer.write(out)
    return out.getvalue(), matched, total


def _upload_pdf_bytes(pdf_bytes: bytes, filename: str) -> str | None:
    try:
        client = _get_client()
        uploaded = client.files.create(
            file=(f"{filename}.pdf", io.BytesIO(pdf_bytes), "application/pdf"),
            purpose="user_data",
        )
        return uploaded.id
    except Exception as exc:
        log.warning("Failed to upload PDF %s: %s", filename, exc)
        return None


def build_context_input(company_id: int, include_pdf: bool = True,
                         pdf_keywords: list[str] | None = None) -> list[dict]:
    """
    Build the Responses API input content list (file input + text) describing
    this company. pdf_keywords defaults to config.ANALYSER_PDF_KEYWORDS —
    pass [] explicitly to force the full, unfiltered PDF.
    """
    stock = next((s for s in storage.get_all_stocks() if s["company_id"] == company_id), None)
    name = stock.get("name", "") if stock else ""

    about = storage.get_about(company_id)
    key_points = storage.get_key_points(company_id)

    context_text = f"Company: {name}\n\n"
    if about:
        context_text += f"About:\n{about}\n\n"
    if key_points:
        context_text += f"Key Points:\n{key_points}\n\n"

    content: list[dict] = []

    if include_pdf:
        doc = storage.get_document(company_id, "annual_report")
        if doc and doc.get("url"):
            keywords = config.ANALYSER_PDF_KEYWORDS if pdf_keywords is None else pdf_keywords
            pdf_bytes = _download_pdf(doc["url"])
            if pdf_bytes is None:
                context_text += f"(Annual report PDF at {doc['url']} could not be downloaded.)\n\n"
            else:
                filtered, matched, total = filter_pdf_pages(pdf_bytes, keywords)
                if filtered is None:
                    context_text += (
                        f"(None of the {total} pages in the Annual Report PDF matched the "
                        f"keyword filter {keywords} — PDF was skipped. Try different keywords "
                        "or disable filtering.)\n\n"
                    )
                else:
                    if matched >= 0 and keywords:
                        context_text += (
                            f"(Annual Report PDF filtered from {total} to {matched} page(s) "
                            f"matching keywords: {', '.join(keywords)}.)\n\n"
                        )
                    file_id = _upload_pdf_bytes(filtered, doc.get("label") or "annual_report")
                    if file_id:
                        content.append({"type": "input_file", "file_id": file_id})
                    else:
                        context_text += "(Annual report PDF could not be uploaded.)\n\n"

    content.append({"type": "input_text", "text": context_text})
    return content


def _call_model(company_id: int, question: str, use_web_search: bool, include_pdf: bool,
                 pdf_keywords: list[str] | None) -> str:
    client = _get_client()
    content = build_context_input(company_id, include_pdf=include_pdf, pdf_keywords=pdf_keywords) + [
        {"type": "input_text", "text": f"Question: {question}"}
    ]

    kwargs = dict(
        model=config.OPENAI_MODEL,
        instructions=(
            "You are a financial research assistant analysing an Indian listed company. "
            "Answer the user's question using the provided company context (About, Key "
            "Points, and the Annual Report PDF, when present) as the primary source. You "
            "may use web search for information not present in the provided context, such "
            "as recent news. Be concise and factual, and cite figures from the documents "
            "where relevant."
        ),
        input=[{"role": "user", "content": content}],
    )
    if use_web_search:
        kwargs["tools"] = [{"type": "web_search"}]

    response = client.responses.create(**kwargs)
    return (response.output_text or "").strip() or "(No answer returned.)"


def ask_question(company_id: int, question: str, use_web_search: bool = True,
                  include_pdf: bool = True, pdf_keywords: list[str] | None = None) -> str:
    """
    Ask the model a single question about a company, grounded in stored context.
    pdf_keywords defaults to config.ANALYSER_PDF_KEYWORDS (restricts the annual
    report to matching pages); pass [] to send the full PDF instead.
    If the request still exceeds the model's context window, automatically
    retry without the PDF (About/Key Points only) rather than failing outright.
    """
    try:
        return _call_model(company_id, question, use_web_search, include_pdf, pdf_keywords)
    except BadRequestError as exc:
        if include_pdf and getattr(exc, "code", None) == "context_length_exceeded":
            log.warning("Context window exceeded with PDF for company %s — retrying without it.", company_id)
            answer = _call_model(company_id, question, use_web_search, include_pdf=False, pdf_keywords=None)
            return (
                answer
                + "\n\n_(Note: the Annual Report PDF was too large to include in this "
                  f"model's context window (`{config.OPENAI_MODEL}`) even after keyword "
                  "filtering, and was skipped — this answer is based on About/Key Points "
                  "and web search only.)_"
            )
        raise


def run_predetermined_questions(company_id: int, use_web_search: bool = True,
                                 force_refresh: bool = False,
                                 pdf_keywords: list[str] | None = None) -> list[dict]:
    """
    Run every question in config.ANALYSER_QUESTIONS against this company.
    Answers are cached in the database; pass force_refresh=True to re-ask
    everything instead of reusing cached answers.
    """
    results = []
    for question in config.ANALYSER_QUESTIONS:
        cached = None if force_refresh else storage.get_analyser_answer(company_id, question)
        if cached:
            results.append(cached)
            continue
        answer = ask_question(company_id, question, use_web_search=use_web_search, pdf_keywords=pdf_keywords)
        storage.save_analyser_answer(company_id, question, answer, config.OPENAI_MODEL)
        results.append(storage.get_analyser_answer(company_id, question))
    return results
