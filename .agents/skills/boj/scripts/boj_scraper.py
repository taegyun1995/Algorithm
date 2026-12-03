"""백준 문제 페이지 스크래퍼.

Usage:
    python3 .agents/skills/boj/scripts/boj_scraper.py <문제번호> [저장경로]

    저장경로를 주면 이미지를 해당 폴더에 다운로드하고,
    문제 설명의 이미지 참조를 로컬 경로로 변환한다.

출력: JSON 형태로 문제 정보 반환
"""

import sys
import json
import os
import re
import html
import subprocess
from html.parser import HTMLParser
from typing import Optional, List, Tuple
from urllib.parse import urljoin, urlparse

BASE_URL = "https://acmicpc.net"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"


def fetch_page(problem_id: int) -> str:
    try:
        result = subprocess.run(
            ["curl", "-fsSL", "-A", USER_AGENT, f"{BASE_URL}/problem/{problem_id}"],
            capture_output=True, text=True, timeout=30,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Baekjoon page request timed out") from exc
    if result.returncode != 0:
        raise RuntimeError(f"curl failed: {result.stderr}")
    return result.stdout


def download_image(url: str, save_path: str) -> bool:
    try:
        result = subprocess.run(
            ["curl", "-fsSL", "-A", USER_AGENT, "-o", save_path, url],
            capture_output=True, timeout=20,
        )
    except subprocess.TimeoutExpired:
        return False
    return result.returncode == 0 and os.path.exists(save_path)


def extract_images(
    section_html: str, save_dir: Optional[str], section_name: str
) -> Tuple[str, List[str]]:
    """Replace section images with unique local references or source URLs."""
    image_pattern = re.compile(r'<img[^>]+src="([^"]+)"[^>]*/?\s*>')
    matches = list(image_pattern.finditer(section_html))
    downloaded = []
    pieces = []
    cursor = 0

    for i, match in enumerate(matches, 1):
        pieces.append(section_html[cursor:match.start()])
        src = html.unescape(match.group(1).strip())
        lower_src = src.lower()
        if any(marker in lower_src for marker in ("logo", "facebook", "startlink")):
            pieces.append(match.group(0))
            cursor = match.end()
            continue

        url = urljoin(f"{BASE_URL}/", src)
        ext = os.path.splitext(urlparse(url).path)[1].lower()
        if not re.fullmatch(r"\.[a-z0-9]{1,8}", ext):
            ext = ".png"

        image_ref = url
        if save_dir:
            os.makedirs(save_dir, exist_ok=True)
            filename = f"img_{section_name}_{i}{ext}"
            filepath = os.path.join(save_dir, filename)
            if download_image(url, filepath):
                image_ref = filename
                downloaded.append(filename)
            else:
                downloaded.append(url)
        else:
            downloaded.append(url)

        pieces.append(f"![그림 {i}]({image_ref})")
        cursor = match.end()

    pieces.append(section_html[cursor:])
    return "".join(pieces), downloaded


def clean_html(text: str) -> str:
    """HTML 태그 제거 + 엔티티 디코딩."""
    text = re.sub(r"<sup\b[^>]*>(.*?)</sup>", r"^\1", text, flags=re.DOTALL)
    text = re.sub(r"<sub\b[^>]*>(.*?)</sub>", r"_\1", text, flags=re.DOTALL)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<p\b[^>]*>", "\n", text)
    text = re.sub(r"</p>", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = text.replace("\u00a0", " ")
    lines = [line.rstrip() for line in text.splitlines()]
    text = "\n".join(lines).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


class ProblemSectionParser(HTMLParser):
    """Extract problem sections while preserving nested markup for cleanup."""

    SECTION_IDS = {"problem_description", "problem_input", "problem_output"}

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.sections = {}
        self.current_id = None
        self.div_depth = 0
        self.parts = []

    def _finish_section(self):
        if self.current_id is not None:
            self.sections[self.current_id] = "".join(self.parts)
            self.current_id = None
            self.div_depth = 0
            self.parts = []

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        if self.current_id is None and tag == "div" and attr_map.get("id") in self.SECTION_IDS:
            self.current_id = attr_map["id"]
            self.div_depth = 1
            return
        if self.current_id is not None:
            if tag == "div":
                self.div_depth += 1
            self.parts.append(self.get_starttag_text() or f"<{tag}>")

    def handle_startendtag(self, tag, attrs):
        if self.current_id is not None:
            self.parts.append(self.get_starttag_text() or f"<{tag}/>")

    def handle_endtag(self, tag):
        if self.current_id is None:
            return
        if tag == "div":
            self.div_depth -= 1
            if self.div_depth <= 0:
                self._finish_section()
                return
        self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        if self.current_id is not None:
            self.parts.append(data)

    def handle_entityref(self, name):
        if self.current_id is not None:
            self.parts.append(f"&{name};")

    def handle_charref(self, name):
        if self.current_id is not None:
            self.parts.append(f"&#{name};")

    def close(self):
        super().close()
        self._finish_section()


def parse(page_html: str, save_dir: Optional[str] = None) -> dict:
    data = {}
    all_images = []

    # 시간 제한 / 메모리 제한 — problem-info 테이블의 첫 두 td
    info_match = re.search(r"problem-info.*?</table>", page_html, re.DOTALL)
    if info_match:
        tds = re.findall(r"<td[^>]*>(.*?)</td>", info_match.group(0))
        if len(tds) >= 2:
            data["time_limit"] = clean_html(tds[0])
            data["memory_limit"] = clean_html(tds[1])

    section_map = {
        "problem_description": "description",
        "problem_input": "input",
        "problem_output": "output",
    }
    section_parser = ProblemSectionParser()
    section_parser.feed(page_html)
    section_parser.close()
    for html_id, key in section_map.items():
        raw = section_parser.sections.get(html_id)
        if raw is not None:
            raw, images = extract_images(raw, save_dir, key)
            all_images.extend(images)
            data[key] = clean_html(raw)

    examples = []
    for i in range(1, 20):
        inp = re.search(
            rf'id="sample-input-{i}"[^>]*>(.*?)</pre>', page_html, re.DOTALL
        )
        out = re.search(
            rf'id="sample-output-{i}"[^>]*>(.*?)</pre>', page_html, re.DOTALL
        )
        if inp and out:
            examples.append({
                "input": inp.group(1).strip(),
                "output": out.group(1).strip(),
            })
        else:
            break
    data["examples"] = examples

    if all_images:
        data["images"] = all_images

    return data


def main():
    if len(sys.argv) < 2:
        print(
            "Usage: python3 .agents/skills/boj/scripts/boj_scraper.py <문제번호> [저장경로]",
            file=sys.stderr,
        )
        sys.exit(1)

    problem_id = int(sys.argv[1])
    save_dir = sys.argv[2] if len(sys.argv) >= 3 else None

    page_html = fetch_page(problem_id)
    data = parse(page_html, save_dir)
    required = ("time_limit", "memory_limit", "description", "input", "output")
    missing = [key for key in required if not data.get(key)]
    if missing:
        raise RuntimeError(
            "Could not parse required problem fields: " + ", ".join(missing)
        )
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
