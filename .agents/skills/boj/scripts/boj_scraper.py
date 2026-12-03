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
from typing import Optional, List, Tuple

BASE_URL = "https://acmicpc.net"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"


def fetch_page(problem_id: int) -> str:
    result = subprocess.run(
        ["curl", "-fsSL", "-A", USER_AGENT, f"{BASE_URL}/problem/{problem_id}"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"curl failed: {result.stderr}")
    return result.stdout


def download_image(url: str, save_path: str) -> bool:
    result = subprocess.run(
        ["curl", "-fsSL", "-A", USER_AGENT, "-o", save_path, url],
        capture_output=True,
    )
    return result.returncode == 0 and os.path.exists(save_path)


def extract_images(section_html: str, save_dir: Optional[str]) -> Tuple[str, List[str]]:
    """img 태그를 찾아 이미지를 다운로드하고, 마크다운 참조로 치환한다.

    Returns:
        (치환된 HTML, 다운로드된 파일명 리스트)
    """
    downloaded = []
    img_tags = re.finditer(r'<img[^>]+src="([^"]+)"[^>]*/?\s*>', section_html)

    for i, match in enumerate(img_tags, 1):
        src = match.group(1)
        # 로고 등 무관한 이미지 제외
        if "logo" in src or "facebook" in src or "startlink" in src:
            continue

        url = src if src.startswith("http") else BASE_URL + src
        ext = os.path.splitext(src)[1] or ".png"
        filename = f"img_{i}{ext}"

        if save_dir:
            os.makedirs(save_dir, exist_ok=True)
            filepath = os.path.join(save_dir, filename)
            if download_image(url, filepath):
                downloaded.append(filename)
                section_html = section_html.replace(
                    match.group(0), f'![그림 {i}]({filename})'
                )
        else:
            # 저장경로 없으면 URL만 마크다운으로 변환
            section_html = section_html.replace(
                match.group(0), f'![그림 {i}]({url})'
            )
            downloaded.append(url)

    return section_html, downloaded


def clean_html(text: str) -> str:
    """HTML 태그 제거 + 엔티티 디코딩."""
    text = re.sub(r"<sup\b[^>]*>(.*?)</sup>", r"^\1", text, flags=re.DOTALL)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<p>", "\n", text)
    text = re.sub(r"</p>", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = text.replace("\u00a0", " ")  # &nbsp;
    lines = [line.rstrip() for line in text.splitlines()]
    text = "\n".join(lines).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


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

    # 섹션 파싱 (이미지 처리 포함)
    section_map = {
        "problem_description": "description",
        "problem_input": "input",
        "problem_output": "output",
    }
    for html_id, key in section_map.items():
        match = re.search(
            rf'id="{html_id}"[^>]*>(.*?)</div>', page_html, re.DOTALL
        )
        if match:
            raw = match.group(1)
            raw, images = extract_images(raw, save_dir)
            all_images.extend(images)
            data[key] = clean_html(raw)

    # 예제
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
