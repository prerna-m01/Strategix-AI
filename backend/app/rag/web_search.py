"""Live web search for the knowledge assistant.

Finds pages for a question, downloads their readable text, and turns
each page into a `Document` so the normal chunk -> embed -> retrieve ->
extract pipeline can rank web text alongside the local documents and
business records. Nothing here writes an answer: the answer is still
quoted verbatim from whichever passages rank best, with the page URL
as its source.

Providers, in order:
1. Tavily (https://api.tavily.com/search) when TAVILY_API_KEY is set.
   Returns page text itself, so no separate page download is needed.
2. ddgs, a free, keyless metasearch library (Bing, Wikipedia and other
   engines via its "auto" backend). Used when no key is set, or when
   Tavily fails. Page text is then downloaded here.

Every failure (network down, engine blocking, timeouts) degrades to
"unavailable" and the assistant answers from local data alone; it
never raises to the caller.
"""

import ipaddress
import socket
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.parse import urlsplit

import httpx2 as httpx

from backend.app.config.settings import settings
from backend.app.core.logger import logger
from backend.app.rag.loaders import Document

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
# Readable text kept per page; long pages are cut at a paragraph
# boundary near this many words.
MAX_WORDS_PER_PAGE = 2500
MAX_PAGE_BYTES = 3_000_000
USER_AGENT = "Mozilla/5.0 (compatible; StrategixAI-KnowledgeAssistant/0.1)"


@dataclass
class WebResult:
    title: str
    url: str
    snippet: str
    # Readable page text; "" when the page could not be downloaded, in
    # which case the snippet stands in for it.
    content: str = ""


@dataclass
class WebSearchOutcome:
    provider: str  # "tavily" | "ddgs" | "none"
    status: str  # "ok" | "no_results" | "unavailable" | "disabled"
    message: str
    results: list[WebResult] = field(default_factory=list)


# --------------------------------------------------------------------- safety


def is_public_http_url(url: str) -> bool:
    """Only plain http(s) URLs whose host resolves exclusively to public
    addresses may be downloaded, so a search result can never make the
    server fetch localhost, the local network or cloud metadata
    endpoints."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    try:
        infos = socket.getaddrinfo(parts.hostname, parts.port or None)
    except (socket.gaierror, UnicodeError):
        return False
    for info in infos:
        address = ipaddress.ip_address(info[4][0].split("%")[0])
        if not address.is_global:
            return False
    return bool(infos)


# --------------------------------------------------------------- html -> text


class _TextExtractor(HTMLParser):
    """Collects headings, paragraphs, list items and table cells as
    separate lines; skips scripts, styles and page chrome."""

    _SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header",
             "aside", "form", "button", "template"}
    _BLOCKS = {"p", "li", "td", "th", "blockquote", "pre", "dd", "dt",
               "h1", "h2", "h3", "h4"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self._skip_depth = 0
        self._block: str | None = None
        self._buffer: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self._SKIP:
            self._skip_depth += 1
        elif tag in self._BLOCKS and not self._skip_depth:
            self._flush()
            self._block = tag

    def handle_endtag(self, tag):
        if tag in self._SKIP and self._skip_depth:
            self._skip_depth -= 1
        elif tag in self._BLOCKS:
            self._flush()

    def handle_data(self, data):
        if self._block and not self._skip_depth:
            self._buffer.append(data)

    def _flush(self):
        text = " ".join("".join(self._buffer).split())
        if text and self._block:
            if self._block in ("h1", "h2", "h3", "h4"):
                self.lines.append(f"## {text}")
            elif len(text.split()) >= 4:  # drop menu-like fragments
                self.lines.append(text)
        self._block = None
        self._buffer = []

    def close(self):
        self._flush()
        super().close()


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    parser.close()
    return _limit_words("\n\n".join(parser.lines))


def _limit_words(text: str) -> str:
    kept, count = [], 0
    for paragraph in text.split("\n\n"):
        count += len(paragraph.split())
        if count > MAX_WORDS_PER_PAGE and kept:
            break
        kept.append(paragraph)
    return "\n\n".join(kept)


def _fetch_page_text(client: httpx.Client, url: str) -> str:
    if not is_public_http_url(url):
        return ""
    try:
        # No automatic redirects: a redirect target would skip the
        # public-address check above.
        response = client.get(url, follow_redirects=False)
    except httpx.HTTPError:
        return ""
    content_type = response.headers.get("content-type", "")
    if (
        response.status_code != 200
        or "html" not in content_type
        or len(response.content) > MAX_PAGE_BYTES
    ):
        return ""
    return html_to_text(response.text)


# ------------------------------------------------------------------ providers


def _search_tavily(query: str) -> list[WebResult]:
    response = httpx.post(
        TAVILY_SEARCH_URL,
        headers={"Authorization": f"Bearer {settings.TAVILY_API_KEY}"},
        json={
            "query": query,
            "max_results": settings.WEB_SEARCH_MAX_RESULTS,
            "search_depth": "basic",
            "include_raw_content": "text",
        },
        timeout=settings.WEB_SEARCH_TIMEOUT_SECONDS * 2,
    )
    response.raise_for_status()
    return [
        WebResult(
            title=item.get("title") or item["url"],
            url=item["url"],
            snippet=item.get("content") or "",
            content=_limit_words(item.get("raw_content") or ""),
        )
        for item in response.json().get("results", [])
        if item.get("url")
    ]


def _search_ddgs(query: str) -> list[WebResult]:
    from ddgs import DDGS
    from ddgs.exceptions import DDGSException

    try:
        hits = DDGS(timeout=int(settings.WEB_SEARCH_TIMEOUT_SECONDS)).text(
            query, max_results=settings.WEB_SEARCH_MAX_RESULTS, backend="auto"
        )
    except DDGSException as error:
        if "no results" in str(error).lower():
            return []
        raise

    results = [
        WebResult(title=hit.get("title") or hit["href"], url=hit["href"],
                  snippet=hit.get("body") or "")
        for hit in hits
        if hit.get("href")
    ]
    with httpx.Client(
        timeout=settings.WEB_SEARCH_TIMEOUT_SECONDS,
        headers={"User-Agent": USER_AGENT},
    ) as client, ThreadPoolExecutor(max_workers=len(results) or 1) as pool:
        texts = pool.map(lambda r: _fetch_page_text(client, r.url), results)
        for result, text in zip(results, texts, strict=True):
            result.content = text
    return results


def search_web(query: str) -> WebSearchOutcome:
    if not settings.WEB_SEARCH_ENABLED:
        return WebSearchOutcome("none", "disabled", "Web search is turned off.")

    attempts = []
    if settings.TAVILY_API_KEY:
        attempts.append(("tavily", _search_tavily))
    attempts.append(("ddgs", _search_ddgs))

    for provider, search in attempts:
        try:
            results = search(query)
        except Exception as error:  # any provider failure -> try the next
            logger.warning("Web search via %s failed: %s", provider, error)
            continue
        if not results:
            return WebSearchOutcome(provider, "no_results", "The web search found no pages.")
        return WebSearchOutcome(
            provider, "ok", f"Searched the web and read {len(results)} page(s).", results
        )

    return WebSearchOutcome(
        "none",
        "unavailable",
        "Web search is unavailable right now; answered from local data only.",
    )


def web_documents(outcome: WebSearchOutcome) -> list[Document]:
    """One Document per page (its URL is the citation source). A page
    whose text could not be downloaded is represented by its search
    snippet."""
    documents = []
    for result in outcome.results:
        body = result.content or result.snippet
        if not body.strip():
            continue
        documents.append(
            Document(
                doc_id=result.url,
                source_path=result.url,
                title=result.title,
                text=f"# {result.title}\n\n{body}",
            )
        )
    return documents
