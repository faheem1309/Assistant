"""Safe, dependency-free browser helpers for public websites."""
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse, urldefrag
from urllib.request import Request, urlopen
import re

USER_AGENT = "Zikra/0.2 (public timetable finder)"
MAX_BYTES = 40 * 1024 * 1024


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)


def normalise_public_url(url):
    url = url.strip()
    if not url.startswith(("https://", "http://")):
        url = "https://" + url
    parsed = urlparse(url)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise ValueError("College website must be a valid http(s) URL.")
    return url


def _fetch(url, limit=2 * 1024 * 1024):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=15) as response:
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError("The page is larger than Zikra's safety limit.")
        return response.geturl(), response.headers, data


def find_timetable_pdf(site_url, max_pages=16):
    """Find the best PDF linked from public pages on the configured website."""
    site_url = normalise_public_url(site_url)
    host = urlparse(site_url).netloc.lower()
    pending, visited, candidates = [(site_url, 0)], set(), []
    while pending and len(visited) < max_pages:
        page, depth = pending.pop(0)
        page = urldefrag(page)[0]
        if page in visited:
            continue
        visited.add(page)
        try:
            final_url, headers, body = _fetch(page)
        except (HTTPError, URLError, TimeoutError, ValueError):
            continue
        content_type = headers.get_content_type()
        if content_type not in {"text/html", "application/xhtml+xml"}:
            continue
        parser = _Links()
        parser.feed(body.decode(headers.get_content_charset() or "utf-8", errors="replace"))
        for href in parser.links:
            target = urldefrag(urljoin(final_url, href))[0]
            parsed = urlparse(target)
            if parsed.scheme not in {"http", "https"} or parsed.netloc.lower() != host:
                continue
            text = target.lower()
            if ".pdf" in parsed.path.lower():
                score = sum(word in text for word in ("timetable", "schedule", "exam", "latest", "2026"))
                candidates.append((score, target))
            elif depth < 2 and any(word in text for word in ("timetable", "academ", "student", "notice", "schedule")):
                pending.append((target, depth + 1))
    if not candidates:
        return None
    return sorted(set(candidates), key=lambda item: (item[0], item[1]), reverse=True)[0][1]


def download_pdf(url, destination):
    """Download one PDF to an explicit folder and verify its PDF signature."""
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    final_url, headers, data = _fetch(url, limit=MAX_BYTES)
    if not data.startswith(b"%PDF"):
        raise ValueError("The selected file is not a valid PDF document.")
    filename = Path(urlparse(final_url).path).name or "timetable.pdf"
    filename = re.sub(r"[^A-Za-z0-9._ -]", "_", filename)
    if not filename.lower().endswith(".pdf"):
        filename += ".pdf"
    target = destination / filename
    index = 2
    while target.exists():
        target = destination / f"{Path(filename).stem} ({index}).pdf"
        index += 1
    target.write_bytes(data)
    if target.stat().st_size == 0 or target.read_bytes()[:4] != b"%PDF":
        target.unlink(missing_ok=True)
        raise ValueError("Downloaded file did not pass verification.")
    return str(target), len(data)
