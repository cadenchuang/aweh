"""
Notre Dame ISSA Scraper
========================

Scrapes the Notre Dame International Student and Scholar Affairs 
website for ND-specific immigration guidance.

This creates your university tier — ND-specific processes, deadlines,
contacts, and contextual guidance that makes Aweh feel like it was 
built specifically for Notre Dame students.

USAGE:
    python -m src.ingestion.scrape_nd

PREREQUISITES:
    pip install requests beautifulsoup4
"""

import os
import sys
import json
import time
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.config import PROCESSED_DATA_DIR


BASE_URL = "https://issa.nd.edu"

SEED_URLS = [
    "https://issa.nd.edu/about/",
    "https://issa.nd.edu/students/",
    "https://issa.nd.edu/departments/",
    "https://issa.nd.edu/life-in-the-u-s/",
]

SKIP_PATTERNS = [
    "/news",
    "/stories",
    "/scholars-employees",
    "/scholars",
    "/events",
    "/issalink",
    "/newsletter",
    "/archive",
    "/feed",
    "/wp-",
    "/tag/",
    "/category/",
    "#",
    ".pdf",
    ".jpg",
    ".png",
    "mailto:",
    "tel:",
    "javascript:",
    "facebook.com",
    "twitter.com",
    "instagram.com",
    "youtube.com",
    "linkedin.com",
]

MAX_PAGES = 60

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def should_skip(url):
    url_lower = url.lower()
    for pattern in SKIP_PATTERNS:
        if pattern in url_lower:
            return True
    return False


def discover_pages(seed_urls):
    visited = set()
    to_visit = list(seed_urls)
    discovered = []

    print(f"Discovering pages from {len(seed_urls)} seed URLs...")

    while to_visit and len(visited) < MAX_PAGES:
        url = to_visit.pop(0)
        url = url.rstrip("/") + "/"

        if url in visited:
            continue
        if should_skip(url):
            continue

        parsed = urlparse(url)
        if "issa.nd.edu" not in parsed.netloc:
            continue

        visited.add(url)

        try:
            response = requests.get(url, headers=HEADERS, timeout=15)
            if response.status_code != 200:
                continue

            soup = BeautifulSoup(response.text, "html.parser")

            # Check if page has content — use body text as fallback
            body = soup.find("body")
            if body:
                text_length = len(body.get_text(strip=True))
                if text_length > 500:
                    discovered.append(url)
                    print(f"  ✓ {url}")

            # Find new links
            for link in soup.find_all("a", href=True):
                href = link["href"]
                full_url = urljoin(url, href)
                full_url = full_url.split("?")[0]
                full_url = full_url.split("#")[0]
                full_url = full_url.rstrip("/") + "/"

                if full_url not in visited and not should_skip(full_url):
                    parsed_link = urlparse(full_url)
                    if "issa.nd.edu" in parsed_link.netloc:
                        to_visit.append(full_url)

            time.sleep(1)

        except requests.RequestException as e:
            print(f"  ⚠ Failed: {url} — {e}")
            continue

    print(f"\nDiscovered {len(discovered)} pages to scrape")
    return discovered


def extract_page_content(url):
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"  ⚠ Failed to fetch {url}: {e}")
        return None

    soup = BeautifulSoup(response.text, "html.parser")

    # Step 1: Remove only specific HTML tags that are never content
    for tag in soup.find_all(["script", "style", "noscript", "iframe"]):
        tag.decompose()

    # Step 2: Remove specific ND noise by exact class names
    # These are precise — they won't accidentally match content elements
    exact_noise_classes = [
        "site-header",
        "site-footer", 
        "breadcrumbs",
        "social-share",
        "search-form",
        "skip-link",
        "alert-banner",
        "utility-nav",
        "sub-nav",
    ]
    for class_name in exact_noise_classes:
        for tag in soup.find_all(class_=class_name):
            tag.decompose()

    # Step 3: Remove nav, header, footer TAGS (not classes)
    # This targets the actual <nav>, <header>, <footer> HTML elements
    # but NOT divs that happen to have "nav" in a class name
    for tag in soup.find_all(["nav", "footer", "header"]):
        tag.decompose()

    # Step 4: Find main content area
    # Try multiple selectors in order of specificity
    main_content = None

    # Try ND-specific selectors first
    main_content = soup.find("main", class_="site-content")
    
    if not main_content:
        main_content = soup.find("div", class_="wrapper")

    if not main_content:
        main_content = soup.find("main")

    if not main_content:
        main_content = soup.find("article")

    if not main_content:
        # Broader search — any div with substantial content
        for div in soup.find_all("div"):
            text = div.get_text(strip=True)
            if len(text) > 300:
                main_content = div
                break

    if not main_content:
        main_content = soup.find("body")

    if not main_content:
        return None

    # Step 5: Get page title
    page_title = ""
    title_tag = soup.find("title")
    if title_tag:
        page_title = title_tag.get_text(strip=True)
        page_title = re.sub(r"\s*\|.*$", "", page_title)
        page_title = re.sub(r"\s*-\s*International Student.*$", "", page_title)
        page_title = re.sub(r"\s*–\s*International Student.*$", "", page_title)
        page_title = page_title.strip()

    # Step 6: Extract sections based on headings
    sections = []
    current_heading = page_title or "General Information"
    current_level = 1
    current_text = []

    for element in main_content.descendants:
        if element.name in ["h1", "h2", "h3", "h4"]:
            # Save previous section
            text = " ".join(current_text).strip()
            if text and len(text) > 30:
                sections.append({
                    "heading": current_heading,
                    "text": text,
                    "level": current_level,
                })
            current_heading = element.get_text(strip=True)
            current_level = int(element.name[1])
            current_text = []

        elif element.name in ["p", "li", "td", "dd", "dt", "th", "span", "strong", "em", "a"]:
            # Only get direct text, not nested element text
            if element.string:
                text = element.string.strip()
                if text and len(text) > 5:
                    current_text.append(text)
            elif element.name in ["p", "li", "td", "dd"]:
                text = element.get_text(strip=True)
                if text and len(text) > 10:
                    current_text.append(text)

    # Last section
    text = " ".join(current_text).strip()
    if text and len(text) > 30:
        sections.append({
            "heading": current_heading,
            "text": text,
            "level": current_level,
        })

    # If no headings were found, treat entire content as one section
    if not sections:
        all_text = main_content.get_text(separator=" ", strip=True)
        if len(all_text) > 100:
            sections.append({
                "heading": page_title or "General Information",
                "text": all_text,
                "level": 1,
            })

    return {
        "title": page_title,
        "sections": sections,
    }


def categorize_url(url):
    url_lower = url.lower()

    if "/student" in url_lower:
        if any(w in url_lower for w in ["employ", "opt", "cpt", "work", "training"]):
            return "nd_employment"
        elif "travel" in url_lower:
            return "nd_travel"
        elif any(w in url_lower for w in ["maintain", "status", "full-time", "enrollment"]):
            return "nd_status"
        elif any(w in url_lower for w in ["new", "arrival", "orientation", "check-in"]):
            return "nd_onboarding"
        else:
            return "nd_student_general"
    elif "/life" in url_lower:
        return "nd_life_in_us"
    elif "/about" in url_lower or "/department" in url_lower:
        return "nd_office_info"
    else:
        return "nd_general"


def scrape_nd():
    print("=" * 60)
    print("AWEH — NOTRE DAME ISSA SCRAPER")
    print("=" * 60)

    # Step 1: Discover pages
    pages = discover_pages(SEED_URLS)

    if not pages:
        print("⚠ No pages discovered.")
        return

    # Step 2: Extract content
    all_results = []

    for i, url in enumerate(pages):
        print(f"\n[{i + 1}/{len(pages)}] Scraping: {url}")

        result = extract_page_content(url)

        if not result or not result["sections"]:
            print("  ⚠ No content extracted")
            continue

        doc_type = categorize_url(url)

        path = urlparse(url).path.strip("/").replace("/", "_")
        filename = f"nd_{path}.json" if path else "nd_home.json"

        data = {
            "url": url,
            "source_name": f"Notre Dame ISSA - {result['title']}",
            "document_type": doc_type,
            "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "num_sections": len(result["sections"]),
            "sections": result["sections"],
        }

        os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)
        filepath = os.path.join(PROCESSED_DATA_DIR, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        total_text = sum(len(s["text"]) for s in result["sections"])
        print(f"  ✓ {len(result['sections'])} sections, ~{total_text // 4} tokens → {filename}")

        all_results.append({
            "url": url,
            "title": result["title"],
            "sections": len(result["sections"]),
            "doc_type": doc_type,
        })

        time.sleep(1)

    # Summary
    print(f"\n{'=' * 60}")
    print(f"COMPLETE: {len(all_results)}/{len(pages)} pages scraped")
    print(f"{'=' * 60}")

    categories = {}
    for r in all_results:
        cat = r["doc_type"]
        categories[cat] = categories.get(cat, 0) + 1

    print("\nBy category:")
    for cat, count in sorted(categories.items()):
        print(f"  {cat}: {count} pages")


if __name__ == "__main__":
    scrape_nd()