from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import random
import re
import time
from typing import Any
from urllib.parse import quote, urlencode, urljoin
from urllib.request import Request, urlopen

from .config import DEFAULT_BASE_URL


def _clean_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\n{3,}", "\n\n", value.replace("\r", "")).strip()


_JOB_DETAIL_JS = """
(() => {
  const text = el => (el && (el.innerText || el.textContent || '') || '').trim();
  const firstText = selectors => {
    for (const selector of selectors) {
      for (const el of document.querySelectorAll(selector)) {
        const value = text(el);
        if (value) return value;
      }
    }
    return '';
  };
  const texts = selectors => {
    const seen = new Set();
    const values = [];
    for (const selector of selectors) {
      for (const el of document.querySelectorAll(selector)) {
        const value = text(el);
        if (value && !seen.has(value)) {
          seen.add(value);
          values.push(value);
        }
      }
    }
    return values;
  };
  return {
    job_title: firstText(['h1', '.job-name', '.job-title']),
    company_name: firstText([
      '.job-detail-company .company-name',
      '.company-info h2',
      '.company-info .company-name',
      '.company-info a',
      '.company-name'
    ]),
    salary_text: firstText(['.salary', '.job-salary', '.salary-box']),
    description_text: firstText([
      '.job-sec-text',
      '.job-detail-section .text',
      '.job-description',
      '[class*="job-sec-text"]',
      '[class*="detail-content"]'
    ]),
    company_text: firstText([
      '.company-detail',
      '.company-info-detail',
      '.company-info',
      '.job-detail-company'
    ]),
    job_tags: texts(['.tag-list li', '.job-labels li', '.job-tags span', '.job-card-tag']),
    body_text: document.body ? (document.body.innerText || '') : '',
    page_title: document.title
  };
})()
"""

_JOB_DETAIL_JS_STRINGIFIED = f"JSON.stringify({_JOB_DETAIL_JS.strip()})"

_JOB_META_JS = """
(() => {
  const text = el => (el && (el.innerText || el.textContent || '') || '').trim();
  const values = [];
  document.querySelectorAll('.job-info li, .job-primary .info-primary p, .job-detail-head .info-primary *').forEach(el => {
    const v = text(el);
    if (v) values.push(v);
  });
  return values;
})()
"""

_JOB_URLS_JS = """
Array.from(document.querySelectorAll("a[href]"))
  .map(el => el.href || el.getAttribute("href"))
  .filter(Boolean)
  .filter(href => href.includes("/job_detail/"))
"""

_JOB_URLS_JS_STRINGIFIED = f"JSON.stringify({_JOB_URLS_JS.strip()})"


EXPERIENCE_PATTERNS = [
    r"经验不限",
    r"应届生",
    r"\d+\s*-\s*\d+\s*年",
    r"\d+\s*年(?:及)?以上",
    r"\d+\s*年",
]
EDUCATION_PATTERNS = [r"初中及以下", r"中专/中技", r"高中", r"大专", r"本科", r"硕士", r"博士", r"学历不限"]


@dataclass(slots=True)
class JobDetailPayload:
    job_title: str
    company_name: str
    salary_text: str
    experience_text: str
    education_text: str
    job_tags: list[str]
    description_text: str
    company_text: str


class BossBrowserBase:
    def __init__(
        self,
        *,
        base_url: str = DEFAULT_BASE_URL,
        wait_seconds: float = 1.0,
        timeout_ms: int = 15_000,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.wait_seconds = wait_seconds
        self.timeout_ms = timeout_ms

    def build_search_url(self, *, keyword: str, city_code: str, page_index: int) -> str:
        query = quote(keyword)
        return f"{self.base_url}/web/geek/job?query={query}&city={city_code}&page={page_index}"

    @staticmethod
    def _extract_by_patterns(text: str, patterns: list[str]) -> str:
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        return ""

    @staticmethod
    def _extract_salary_from_body(text: str) -> str:
        match = re.search(r"\d{1,2}\s*[-~—]\s*\d{1,2}K", text, re.I)
        return match.group(0) if match else ""

    @staticmethod
    def _extract_title_from_body(text: str) -> str:
        return text.splitlines()[0].strip() if text else ""

    @staticmethod
    def _extract_company_from_title(title: str) -> str:
        match = re.search(r"》_([^_]+?)招聘", title)
        return match.group(1).strip() if match else ""

    @staticmethod
    def _normalize_company_name(value: str) -> str:
        cleaned = _clean_text(value)
        if not cleaned:
            return ""
        lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
        if not lines:
            return ""
        if lines[0] in {"公司名称", "企业名称"} and len(lines) > 1:
            return lines[1]
        return cleaned.replace("公司名称", "", 1).strip() if cleaned.startswith("公司名称") else cleaned

    @staticmethod
    def _header_excerpt(text: str, *, max_lines: int = 12) -> str:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines[:max_lines])

    def get_debug_snapshot(self) -> dict[str, str]:
        return {}

    def _random_wait(self) -> None:
        time.sleep(self.wait_seconds + random.uniform(0.3, 1.5))

    def _check_page_valid(self, job_title: str, body_text: str) -> None:
        captcha_signals = ["验证", "安全验证", "请完成验证", "滑动验证", "captcha"]
        lower_body = body_text[:500].lower()
        for signal in captcha_signals:
            if signal in lower_body:
                raise RuntimeError(f"检测到验证码页面 (signal: {signal})")
        if not job_title and len(body_text) < 100:
            raise RuntimeError("页面内容异常：标题为空且正文过短，可能 session 已过期")


class PlaywrightBossBrowser(BossBrowserBase):
    def __init__(
        self,
        *,
        base_url: str = DEFAULT_BASE_URL,
        user_data_dir: Path,
        headless: bool = False,
        wait_seconds: float = 1.0,
        timeout_ms: int = 15_000,
    ) -> None:
        super().__init__(base_url=base_url, wait_seconds=wait_seconds, timeout_ms=timeout_ms)
        self.user_data_dir = user_data_dir
        self.headless = headless
        self._playwright = None
        self._context = None
        self._page = None

    def open(self) -> None:
        try:
            from playwright.sync_api import sync_playwright
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "缺少 playwright 依赖。请先执行 `pip install -r requirements.txt` "
                "和 `python -m playwright install chromium`。"
            ) from exc

        self.user_data_dir.mkdir(parents=True, exist_ok=True)
        self._playwright = sync_playwright().start()
        chromium = self._playwright.chromium
        self._context = chromium.launch_persistent_context(
            str(self.user_data_dir),
            headless=self.headless,
            args=["--disable-crash-reporter", "--disable-breakpad"],
        )
        self._page = self._context.new_page()
        self._page.set_default_timeout(self.timeout_ms)
        self._close_other_blank_pages()

    def close(self) -> None:
        if self._context is not None:
            try:
                self._context.close()
            except Exception:
                pass
        if self._playwright is not None:
            try:
                self._playwright.stop()
            except Exception:
                pass

    @property
    def page(self) -> Any:
        if self._page is None:
            raise RuntimeError("Browser is not open.")
        return self._page

    def _close_other_blank_pages(self) -> None:
        if self._context is None or self._page is None:
            return
        for page in list(self._context.pages):
            if page == self._page:
                continue
            try:
                if page.url == "about:blank":
                    page.close()
            except Exception:
                continue

    def prompt_manual_login(self) -> None:
        import time as _time
        import os as _os
        signal_file = _os.path.join(_os.path.dirname(_os.path.dirname(__file__)), ".login_ok")
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.bring_to_front()
        if _os.path.exists(signal_file):
            _os.remove(signal_file)
        print(f"浏览器已打开 BOSS 首页，请登录后执行：touch {signal_file}")
        while True:
            while not _os.path.exists(signal_file):
                _time.sleep(1)
            _os.remove(signal_file)
            print("检测到登录信号，验证登录状态...")
            # verify login: navigate to a search page and check we're not redirected to homepage
            test_url = f"{self.base_url}/web/geek/job?query=AI+Agent&city=101020100&page=1"
            try:
                self.page.goto(test_url, wait_until="domcontentloaded", timeout=20000)
            except Exception:
                pass
            _time.sleep(2)
            current = self.page.url
            if "/job" in current and "zhipin.com" in current and "login" not in current:
                # check page has actual job cards, not homepage nav
                has_jobs = self.page.evaluate(
                    "() => document.querySelectorAll('a[href*=\"/job_detail/\"]').length > 0"
                )
                if has_jobs:
                    print("登录验证成功，开始采集...")
                    break
            print(f"验证失败（当前URL: {current}），请确认已登录后重新执行：touch {signal_file}")

    def fetch_job_urls(self, *, keyword: str, city_code: str, page_index: int) -> list[str]:
        search_url = self.build_search_url(keyword=keyword, city_code=city_code, page_index=page_index)
        for nav_attempt in range(3):
            try:
                self.page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
                break
            except Exception as exc:
                msg = str(exc)
                if "interrupted by another navigation" in msg or "ERR_ABORTED" in msg:
                    time.sleep(2 + nav_attempt * 2)
                    try:
                        self.page.wait_for_load_state("domcontentloaded", timeout=10000)
                    except Exception:
                        pass
                    if nav_attempt < 2:
                        continue
                raise
        # wait for BOSS security-check redirect to resolve
        for _ in range(10):
            if "_security_check" not in self.page.url:
                break
            time.sleep(1)
        self._random_wait()
        last_error: Exception | None = None
        hrefs: list[str] = []
        for attempt in range(3):
            try:
                hrefs = self.page.eval_on_selector_all(
                    "a[href]",
                    """els => els
                        .map(el => el.href || el.getAttribute('href'))
                        .filter(Boolean)
                        .filter(href => href.includes('/job_detail/'))""",
                )
                last_error = None
                break
            except Exception as exc:
                last_error = exc
                message = str(exc)
                if "Execution context was destroyed" not in message:
                    break
                time.sleep(self.wait_seconds * (2 ** attempt))
        if last_error is not None:
            raise last_error
        unique: list[str] = []
        seen: set[str] = set()
        for href in hrefs:
            absolute = urljoin(self.base_url, href)
            if absolute not in seen:
                seen.add(absolute)
                unique.append(absolute)
        return unique

    def fetch_job_detail(self, job_url: str) -> JobDetailPayload:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                return self._fetch_job_detail_once(job_url)
            except Exception as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(self.wait_seconds * (2 ** attempt) + random.uniform(0.5, 2.0))
        raise last_error  # type: ignore[misc]

    def _fetch_job_detail_once(self, job_url: str) -> JobDetailPayload:
        self.page.goto(job_url, wait_until="domcontentloaded")
        self._random_wait()

        detail = self.page.evaluate(_JOB_DETAIL_JS)
        body_text = _clean_text(detail.get("body_text"))
        job_title = _clean_text(detail.get("job_title"))
        company_name = self._normalize_company_name(
            detail.get("company_name", "")
        ) or self._extract_company_from_title(detail.get("page_title", ""))
        salary_text = _clean_text(detail.get("salary_text")) or self._extract_salary_from_body(body_text)
        description_text = _clean_text(detail.get("description_text")) or body_text

        self._check_page_valid(job_title, body_text)

        meta_text = " ".join(
            self.page.evaluate(_JOB_META_JS)
        )
        experience_text = self._extract_by_patterns(meta_text or body_text, EXPERIENCE_PATTERNS)
        education_text = self._extract_by_patterns(meta_text or body_text, EDUCATION_PATTERNS)

        return JobDetailPayload(
            job_title=job_title or self._extract_title_from_body(body_text),
            company_name=company_name,
            salary_text=salary_text,
            experience_text=experience_text,
            education_text=education_text,
            job_tags=[_clean_text(item) for item in detail.get("job_tags", []) if _clean_text(item)],
            description_text=description_text,
            company_text=_clean_text(detail.get("company_text")),
        )

    def get_debug_snapshot(self) -> dict[str, str]:
        if self._page is None:
            return {}
        try:
            body_text = _clean_text(self._page.text_content("body"))
        except Exception:
            body_text = ""
        try:
            page_title = _clean_text(self._page.title())
        except Exception:
            page_title = ""
        return {
            "page_title": page_title,
            "body_text": body_text,
            "header_excerpt": self._header_excerpt(body_text),
        }


class PlaywrightCdpBrowser(BossBrowserBase):
    """Connect to an already-running Chrome via raw CDP WebSocket (no Playwright).

    Uses the same protocol as Chrome DevTools — undetectable by anti-automation.
    Reuses an existing tab to preserve the user's login session.
    """

    def __init__(
        self,
        *,
        cdp_url: str = "http://127.0.0.1:9222",
        base_url: str = DEFAULT_BASE_URL,
        wait_seconds: float = 1.0,
        timeout_ms: int = 15_000,
    ) -> None:
        super().__init__(base_url=base_url, wait_seconds=wait_seconds, timeout_ms=timeout_ms)
        self.cdp_url = cdp_url
        self._ws = None
        self._msg_id = 0

    def _get_tabs(self) -> list[dict]:
        import socket
        from urllib.parse import urlparse
        parsed = urlparse(self.cdp_url)
        host = parsed.hostname
        port = parsed.port or 80
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        addrs = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        sock.connect(addrs[0][4])
        sock.sendall(f"GET /json/list HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n".encode())
        data = b""
        while True:
            try:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                data += chunk
            except socket.timeout:
                break
        sock.close()
        body = data.split(b"\r\n\r\n", 1)[1]
        return json.loads(body)

    def open(self) -> None:
        import socket as _socket
        import struct as _struct
        import os as _os
        import base64 as _b64
        from urllib.parse import urlparse

        tabs = self._get_tabs()
        target = None
        for tab in tabs:
            if tab.get("type") != "page":
                continue
            url = tab.get("url", "")
            if "zhipin.com" in url and "socket-worker" not in url:
                target = tab
                break
        if target is None:
            for tab in tabs:
                if tab.get("type") == "page" and tab.get("url") != "about:blank":
                    target = tab
                    break
        if target is None:
            for tab in tabs:
                if tab.get("type") == "page":
                    target = tab
                    break
        if target is None:
            raise RuntimeError("No usable tab found in Chrome")

        parsed = urlparse(self.cdp_url)
        host = parsed.hostname
        port = parsed.port or 80
        ws_path = f"/devtools/page/{target['id']}"

        sock = _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM)
        sock.settimeout(self.timeout_ms / 1000)
        sock.connect((host, port))
        key = _b64.b64encode(_os.urandom(16)).decode()
        handshake = (
            f"GET {ws_path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n"
            f"\r\n"
        )
        sock.sendall(handshake.encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            resp += sock.recv(4096)
        if b"101" not in resp.split(b"\r\n")[0]:
            sock.close()
            status_line = resp.split(b"\r\n")[0]
            raise RuntimeError(f"WebSocket handshake failed: {status_line}")
        self._ws = sock
        self._msg_id = 0
        self._send("Page.enable")

    def close(self) -> None:
        if self._ws is not None:
            try:
                self._ws.close()
            except Exception:
                pass
            self._ws = None

    def _ws_send_frame(self, data: bytes) -> None:
        import struct, os
        frame = bytearray()
        frame.append(0x81)
        mask_key = os.urandom(4)
        length = len(data)
        if length < 126:
            frame.append(0x80 | length)
        elif length < 65536:
            frame.append(0x80 | 126)
            frame.extend(struct.pack(">H", length))
        else:
            frame.append(0x80 | 127)
            frame.extend(struct.pack(">Q", length))
        frame.extend(mask_key)
        frame.extend(bytes(b ^ mask_key[i % 4] for i, b in enumerate(data)))
        self._ws.sendall(frame)

    def _ws_recv_frame(self) -> str | None:
        import struct
        header = self._recv_exact(2)
        if not header:
            return None
        opcode = header[0] & 0x0F
        masked = (header[1] & 0x80) != 0
        length = header[1] & 0x7F
        if length == 126:
            length = struct.unpack(">H", self._recv_exact(2))[0]
        elif length == 127:
            length = struct.unpack(">Q", self._recv_exact(8))[0]
        if masked:
            mask_key = self._recv_exact(4)
        payload = self._recv_exact(length)
        if masked:
            payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        if opcode == 0x01:
            return payload.decode()
        return None

    def _recv_exact(self, n: int) -> bytes:
        data = b""
        while len(data) < n:
            chunk = self._ws.recv(n - len(data))
            if not chunk:
                break
            data += chunk
        return data

    def _send(self, method: str, params: dict | None = None) -> dict:
        self._msg_id += 1
        msg = {"id": self._msg_id, "method": method}
        if params:
            msg["params"] = params
        self._ws_send_frame(json.dumps(msg).encode())
        while True:
            frame = self._ws_recv_frame()
            if frame is None:
                continue
            resp = json.loads(frame)
            if resp.get("id") == self._msg_id:
                if "error" in resp:
                    raise RuntimeError(f"CDP error: {resp['error']}")
                return resp.get("result", {})

    def _navigate(self, url: str) -> None:
        result = self._send("Page.navigate", {"url": url})
        frame_id = result.get("frameId")
        deadline = time.time() + self.timeout_ms / 1000
        while time.time() < deadline:
            try:
                self._ws.settimeout(1.0)
                frame = self._ws_recv_frame()
                if frame is None:
                    continue
                msg = json.loads(frame)
                if msg.get("method") == "Page.loadEventFired":
                    break
                if msg.get("method") == "Page.frameStoppedLoading":
                    if msg.get("params", {}).get("frameId") == frame_id:
                        break
            except Exception:
                break
        self._ws.settimeout(self.timeout_ms / 1000)

    def _evaluate(self, expression: str) -> Any:
        result = self._send("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": False,
        })
        val = result.get("result", {})
        if val.get("type") == "undefined":
            return None
        return val.get("value")

    def _evaluate_async(self, expression: str) -> Any:
        result = self._send("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": True,
        })
        val = result.get("result", {})
        if val.get("type") == "undefined":
            return None
        return val.get("value")

    def _wait_for_selector(self, selector: str, timeout_s: float = 8.0) -> bool:
        js = f"""
        new Promise((resolve) => {{
            const el = document.querySelector({json.dumps(selector)});
            if (el) {{ resolve(true); return; }}
            const observer = new MutationObserver(() => {{
                if (document.querySelector({json.dumps(selector)})) {{
                    observer.disconnect();
                    resolve(true);
                }}
            }});
            observer.observe(document.body || document.documentElement, {{childList: true, subtree: true}});
            setTimeout(() => {{ observer.disconnect(); resolve(false); }}, {int(timeout_s * 1000)});
        }})
        """
        return self._evaluate_async(js) or False

    def prompt_manual_login(self) -> None:
        self._navigate(self.base_url)
        print("已在 Chrome 中打开 BOSS 直聘。若未登录，请在该页完成登录；若已登录，直接回车继续。")
        input("登录确认后按回车继续采集：")

    def fetch_job_urls(self, *, keyword: str, city_code: str, page_index: int) -> list[str]:
        search_url = self.build_search_url(keyword=keyword, city_code=city_code, page_index=page_index)
        self._navigate(search_url)
        self._random_wait()
        self._wait_for_selector("a[href*='/job_detail/']", timeout_s=8.0)
        hrefs = self._evaluate(_JOB_URLS_JS)
        if not hrefs:
            hrefs = []
        unique: list[str] = []
        seen: set[str] = set()
        for href in hrefs:
            absolute = urljoin(self.base_url, href)
            if absolute not in seen:
                seen.add(absolute)
                unique.append(absolute)
        return unique

    def fetch_job_detail(self, job_url: str) -> JobDetailPayload:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                return self._fetch_job_detail_once(job_url)
            except Exception as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(self.wait_seconds * (2 ** attempt) + random.uniform(0.5, 2.0))
        raise last_error  # type: ignore[misc]

    def _fetch_job_detail_once(self, job_url: str) -> JobDetailPayload:
        self._navigate(job_url)
        self._random_wait()
        raw = self._evaluate(_JOB_DETAIL_JS_STRINGIFIED)
        detail = json.loads(raw) if raw else {}
        body_text = _clean_text(detail.get("body_text"))
        job_title = _clean_text(detail.get("job_title"))
        company_name = self._normalize_company_name(detail.get("company_name", "")) or self._extract_company_from_title(
            detail.get("page_title", "")
        )
        salary_text = _clean_text(detail.get("salary_text")) or self._extract_salary_from_body(body_text)
        description_text = _clean_text(detail.get("description_text")) or body_text

        self._check_page_valid(job_title, body_text)

        raw_meta = self._evaluate(f"JSON.stringify({_JOB_META_JS.strip()})")
        meta_items = json.loads(raw_meta) if raw_meta else []
        meta_text = " ".join(meta_items)
        experience_text = self._extract_by_patterns(meta_text or body_text, EXPERIENCE_PATTERNS)
        education_text = self._extract_by_patterns(meta_text or body_text, EDUCATION_PATTERNS)

        return JobDetailPayload(
            job_title=job_title or self._extract_title_from_body(body_text),
            company_name=company_name,
            salary_text=salary_text,
            experience_text=experience_text,
            education_text=education_text,
            job_tags=[_clean_text(item) for item in detail.get("job_tags", []) if _clean_text(item)],
            description_text=description_text,
            company_text=_clean_text(detail.get("company_text")),
        )

    def get_debug_snapshot(self) -> dict[str, str]:
        if self._ws is None:
            return {}
        try:
            body_text = _clean_text(self._evaluate("document.body ? document.body.innerText : ''") or "")
        except Exception:
            body_text = ""
        try:
            page_title = _clean_text(self._evaluate("document.title") or "")
        except Exception:
            page_title = ""
        return {
            "page_title": page_title,
            "body_text": body_text,
            "header_excerpt": self._header_excerpt(body_text),
        }


class CdpProxyBossBrowser(BossBrowserBase):
    def __init__(
        self,
        *,
        base_url: str = DEFAULT_BASE_URL,
        proxy_url: str = "http://127.0.0.1:3456",
        target_url: str = "about:blank",
        wait_seconds: float = 1.0,
        timeout_ms: int = 15_000,
    ) -> None:
        super().__init__(base_url=base_url, wait_seconds=wait_seconds, timeout_ms=timeout_ms)
        self.proxy_url = proxy_url.rstrip("/")
        self.target_url = target_url
        self._target_id: str | None = None
        self._closed = True

    def open(self) -> None:
        if self._target_id is not None and not self._closed:
            return
        response = self._get_json(f"/new?url={quote(self.target_url, safe='')}")
        target_id = response.get("targetId")
        if not target_id:
            raise RuntimeError(f"CDP proxy 未返回 targetId: {response}")
        self._target_id = str(target_id)
        self._closed = False

    def close(self) -> None:
        if self._target_id is None or self._closed:
            return
        try:
            self._get_json(f"/close?target={quote(self._target_id, safe='')}")
        finally:
            self._closed = True

    def prompt_manual_login(self) -> None:
        self._navigate(self.base_url)
        print("已复用当前 Chrome 的固定采集页。若未登录，请在该页完成登录；若已登录，直接回车继续。")
        input("登录确认后按回车继续采集：")

    def fetch_job_urls(self, *, keyword: str, city_code: str, page_index: int) -> list[str]:
        search_url = self.build_search_url(keyword=keyword, city_code=city_code, page_index=page_index)
        self._navigate(search_url)
        self._random_wait()
        payload = self._post_json(
            f"/eval?target={self._require_target_id()}",
            _JOB_URLS_JS_STRINGIFIED,
        )
        hrefs = json.loads(payload.get("value") or "[]")

        unique: list[str] = []
        seen: set[str] = set()
        for href in hrefs:
            absolute = urljoin(self.base_url, href)
            if absolute not in seen:
                seen.add(absolute)
                unique.append(absolute)
        return unique

    def fetch_job_detail(self, job_url: str) -> JobDetailPayload:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                return self._fetch_job_detail_once(job_url)
            except Exception as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(self.wait_seconds * (2 ** attempt) + random.uniform(0.5, 2.0))
        raise last_error  # type: ignore[misc]

    def _fetch_job_detail_once(self, job_url: str) -> JobDetailPayload:
        self._navigate(job_url)
        self._random_wait()
        payload = self._post_json(
            f"/eval?target={self._require_target_id()}",
            _JOB_DETAIL_JS_STRINGIFIED,
        )
        detail = json.loads(payload.get("value") or "{}")
        body_text = _clean_text(detail.get("body_text"))
        header_text = self._header_excerpt(body_text)
        job_title = _clean_text(detail.get("job_title"))
        company_name = self._normalize_company_name(detail.get("company_name", "")) or self._extract_company_from_title(
            detail.get("page_title", "")
        )
        salary_text = _clean_text(detail.get("salary_text")) or self._extract_salary_from_body(body_text)
        description_text = _clean_text(detail.get("description_text")) or body_text

        self._check_page_valid(job_title, body_text)

        return JobDetailPayload(
            job_title=job_title or self._extract_title_from_body(body_text),
            company_name=company_name,
            salary_text=salary_text,
            experience_text=self._extract_by_patterns(header_text or body_text, EXPERIENCE_PATTERNS),
            education_text=self._extract_by_patterns(header_text or body_text, EDUCATION_PATTERNS),
            job_tags=[_clean_text(item) for item in detail.get("job_tags", []) if _clean_text(item)],
            description_text=description_text,
            company_text=_clean_text(detail.get("company_text")),
        )

    def get_debug_snapshot(self) -> dict[str, str]:
        if self._target_id is None or self._closed:
            return {}
        try:
            payload = self._post_json(
                f"/eval?target={self._require_target_id()}",
                """
JSON.stringify((() => ({
  page_title: document.title || '',
  body_text: document.body ? (document.body.innerText || '') : ''
}))())
""".strip(),
            )
            detail = json.loads(payload.get("value") or "{}")
            body_text = _clean_text(detail.get("body_text"))
            return {
                "page_title": _clean_text(detail.get("page_title")),
                "body_text": body_text,
                "header_excerpt": self._header_excerpt(body_text),
            }
        except Exception:
            return {}

    def _navigate(self, url: str) -> None:
        self._get_json(
            f"/navigate?{urlencode({'target': self._require_target_id(), 'url': url})}"
        )

    def _require_target_id(self) -> str:
        if self._target_id is None or self._closed:
            raise RuntimeError("CDP browser is not open.")
        return self._target_id

    def _get_json(self, path: str) -> dict[str, Any]:
        return self._request_json(path)

    def _post_json(self, path: str, body: str) -> dict[str, Any]:
        return self._request_json(path, data=body.encode("utf-8"))

    def _request_json(self, path: str, *, data: bytes | None = None) -> dict[str, Any]:
        request = Request(
            f"{self.proxy_url}{path}",
            data=data,
            headers={"Content-Type": "text/plain; charset=utf-8"},
            method="POST" if data is not None else "GET",
        )
        with urlopen(request, timeout=self.timeout_ms / 1000) as response:
            payload = response.read().decode("utf-8")
        if not payload:
            return {}
        return json.loads(payload)
