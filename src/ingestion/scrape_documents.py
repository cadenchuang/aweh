"""
Web Scraper for Immigration Documents
======================================

Fetches USCIS and ICE web pages, extracts the main content,
strips navigation/footer/noise, and preserves heading structure
for better chunking.

WHY THIS IS BETTER THAN PRINT-TO-PDF:
1. No browser noise (nav bars, cookie banners, timestamps)
2. Preserves heading hierarchy (h1, h2, h3) as chunk boundaries
3. Captures content inside tabs and accordions
4. Stores the exact URL for each section for precise citations
5. Reproducible — run the script again to get fresh content

USAGE:
    python -m src.ingestion.scrape_documents

PREREQUISITES:
    pip install requests beautifulsoup4
"""

import os
import sys
import json
import time
import requests
from bs4 import BeautifulSoup

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.config import RAW_DATA_DIR, PROCESSED_DATA_DIR


# ============================================================
# DOCUMENT SOURCES — Tier 1
# ============================================================
# Each entry is a webpage to scrape. The scraper will fetch the HTML,
# extract the main content, and save it as clean text with section markers.

TIER_1_SOURCES = [
    {
        "url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors/students-and-employment",
        "source_name": "USCIS - Students and Employment",
        "document_type": "uscis_guidance",
        "filename": "uscis_students_employment.json",
    },
    {
        "url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors/optional-practical-training-opt-for-f-1-students",
        "source_name": "USCIS - Optional Practical Training (OPT)",
        "document_type": "uscis_guidance",
        "filename": "uscis_opt.json",
    },
    {
        "url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors/optional-practical-training-extension-for-stem-students-stem-opt",
        "source_name": "USCIS - STEM OPT Extension",
        "document_type": "uscis_guidance",
        "filename": "uscis_stem_opt.json",
    },
    {
        "url": "https://www.ice.gov/sevis/practical-training",
        "source_name": "ICE SEVP - Practical Training (OPT and CPT)",
        "document_type": "sevp_guidance",
        "filename": "ice_practical_training.json",
    },
    {
        "url": "https://www.ice.gov/sevis/employment",
        "source_name": "ICE SEVP - F-1 Student Employment",
        "document_type": "sevp_guidance",
        "filename": "ice_f1_employment.json",
    },
    {
        "url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors/curricular-practical-training",
        "source_name": "USCIS - Curricular Practical Training (CPT)",
        "document_type": "uscis_guidance",
        "filename": "uscis_cpt.json",
    },
    {
        "url": "https://studyinthestates.dhs.gov/students/training-opportunities-in-the-united-states",
        "source_name": "Study in the States - Training Opportunities",
        "document_type": "dhs_guidance",
        "filename": "studyinstates_training.json",
    },
    {
        "url": "https://www.ice.gov/sevis/travel",
        "source_name": "ICE SEVP - Travel for F-1 Students",
        "document_type": "sevp_guidance",
        "filename": "ice_travel.json",
    },
    {
        "url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors/employment-information-for-former-students",
        "source_name": "USCIS - Employment Information for Former Students",
        "document_type": "uscis_guidance",
        "filename": "uscis_former_students.json",
    },
    {
        "url": "https://www.ice.gov/sevis/employment",
        "source_name": "ICE SEVP - F-1 Employment Overview",
        "document_type": "sevp_guidance",
        "filename": "ice_employment_overview.json",
    },
    {
        "url": "https://www.uscis.gov/working-in-the-united-states/temporary-workers/h-1b-specialty-occupations-and-fashion-models/h-1b-cap-season",
        "source_name": "USCIS - H-1B Cap Season and Cap-Gap",
        "document_type": "uscis_guidance",
        "filename": "uscis_h1b_capgap.json",
    },
    {
        "url": "https://studyinthestates.dhs.gov/students/working-in-the-united-states",
        "source_name": "Study in the States - Working in the US",
        "document_type": "dhs_guidance",
        "filename": "studyinstates_working.json",
    },
    {
        "url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors/optional-practical-training-opt-for-f-1-students",
        "source_name": "USCIS - OPT Self-Employment and Freelance Guidance",
        "document_type": "uscis_guidance",
        "filename": "uscis_opt_selfemployment.json",
    },
    {
        "url": "https://www.ice.gov/sevis/f-1-frequently-asked-questions",
        "source_name": "ICE SEVP - F-1 Frequently Asked Questions",
        "document_type": "sevp_guidance",
        "filename": "ice_f1_faq.json",
    },
    {
        "url": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors/students-and-employment",
        "source_name": "USCIS - Complete Students and Employment Guide",
        "document_type": "uscis_guidance",
        "filename": "uscis_complete_employment.json",
    },
    {
        "url": "https://studyinthestates.dhs.gov/students/on-campus-employment",
        "source_name": "Study in the States - On-Campus Employment",
        "document_type": "dhs_guidance",
        "filename": "studyinstates_oncampus.json",
    },
    {
        "url": "https://www.uscis.gov/green-card/green-card-eligibility/green-card-for-employment-based-immigrants",
        "source_name": "USCIS - Employment-Based Green Cards Overview",
        "document_type": "uscis_guidance",
        "filename": "uscis_green_card_overview.json",
    },
]


# ============================================================
# HTML EXTRACTION
# ============================================================

def fetch_page(url):
    """
    Downloads a webpage and returns the HTML.

    WHY WE SET A USER-AGENT:
    Some government sites block requests that don't look like a real browser.
    Setting a User-Agent header makes our request look like Chrome.
    This is standard practice and not deceptive — we're just reading
    public government information.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"  ⚠ Failed to fetch {url}: {e}")
        return None


def extract_content(html, url):
    """
    Extracts the main content from HTML, stripping navigation,
    footers, sidebars, and other noise.

    Returns a list of sections, each with a heading and body text:
    [
        {
            "heading": "Optional Practical Training",
            "text": "OPT is temporary employment...",
            "level": 2,
        },
        ...
    ]

    WHY WE EXTRACT SECTIONS NOT JUST TEXT:
    Sections map to natural chunk boundaries. A section titled
    "Eligibility Requirements" should stay together as one chunk
    rather than being split across chunks. The heading also gives
    context that improves retrieval — a chunk with "Eligibility
    Requirements: You must have been in F-1 status for one academic
    year" retrieves better than just "You must have been in F-1
    status for one academic year" with no heading.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Remove elements that are never content
    # These are navigation, scripts, styles, footers, sidebars
    for tag in soup.find_all([
        "nav", "footer", "header", "script", "style", "noscript",
        "aside", "iframe", "form", "button",
    ]):
        tag.decompose()

    # Remove common noise by class/id patterns
    noise_patterns = [
        "nav", "menu", "sidebar", "footer", "header", "breadcrumb",
        "cookie", "banner", "social", "share", "comment", "related",
        "search", "skip-link", "usa-banner", "back-to-top",
    ]
    for pattern in noise_patterns:
        for tag in soup.find_all(class_=lambda c: c and pattern in str(c).lower()):
            tag.decompose()
        for tag in soup.find_all(id=lambda i: i and pattern in str(i).lower()):
            tag.decompose()

    # Find the main content area
    # Government sites typically use <main>, <article>, or a div with
    # a class like "content", "main-content", "field-content"
    main_content = (
        soup.find("main")
        or soup.find("article")
        or soup.find("div", class_=lambda c: c and "content" in str(c).lower())
        or soup.find("div", id=lambda i: i and "content" in str(i).lower())
        or soup.body  # fallback to entire body
    )

    if not main_content:
        print("  ⚠ Could not find main content area")
        return []

    # Extract sections based on headings
    sections = []
    current_heading = "Introduction"
    current_level = 1
    current_text = []

    for element in main_content.descendants:
        if element.name in ["h1", "h2", "h3", "h4"]:
            # Save the previous section if it has content
            text = " ".join(current_text).strip()
            if text and len(text) > 30:
                sections.append({
                    "heading": current_heading,
                    "text": text,
                    "level": current_level,
                })

            # Start a new section
            current_heading = element.get_text(strip=True)
            current_level = int(element.name[1])
            current_text = []

        elif element.name in ["p", "li", "td", "dd", "dt"]:
            text = element.get_text(strip=True)
            if text and len(text) > 10:
                current_text.append(text)

    # Don't forget the last section
    text = " ".join(current_text).strip()
    if text and len(text) > 30:
        sections.append({
            "heading": current_heading,
            "text": text,
            "level": current_level,
        })

    return sections


# ============================================================
# SAVE EXTRACTED CONTENT
# ============================================================

def save_scraped_content(sections, source_info):
    """
    Saves extracted sections as a JSON file in data/processed/.

    WHY JSON NOT PDF:
    The scraped content is already clean text with structure.
    Saving as JSON preserves the section headings and hierarchy
    so the ingestion pipeline can use them as chunk boundaries.
    PDF would lose this structure and we'd have to re-extract it.
    """
    output_path = os.path.join(PROCESSED_DATA_DIR, source_info["filename"])

    data = {
        "url": source_info["url"],
        "source_name": source_info["source_name"],
        "document_type": source_info["document_type"],
        "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "num_sections": len(sections),
        "sections": sections,
    }

    os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"  Saved {len(sections)} sections to {output_path}")
    return output_path


# ============================================================
# MAIN: Scrape all Tier 1 sources
# ============================================================

def scrape_all():
    """Fetches and extracts content from all Tier 1 sources."""
    print("=" * 60)
    print("F1 VISA ASSISTANT — WEB SCRAPER")
    print("=" * 60)

    results = []

    for source in TIER_1_SOURCES:
        print(f"\n{'─' * 60}")
        print(f"Scraping: {source['source_name']}")
        print(f"URL: {source['url']}")
        print(f"{'─' * 60}")

        # Step 1: Fetch the page
        print("→ Fetching page...")
        html = fetch_page(source["url"])
        if not html:
            continue

        # Step 2: Extract content
        print("→ Extracting content...")
        sections = extract_content(html, source["url"])

        if not sections:
            print("  ⚠ No content extracted — page may use JavaScript rendering")
            continue

        # Step 3: Save to disk
        print("→ Saving...")
        filepath = save_scraped_content(sections, source)

        # Print a preview
        total_text = sum(len(s["text"]) for s in sections)
        print(f"  ✓ {len(sections)} sections, ~{total_text // 4} tokens")

        results.append({
            "source": source["source_name"],
            "sections": len(sections),
            "filepath": filepath,
        })

        # Be polite to government servers — wait between requests
        time.sleep(2)

    print(f"\n{'=' * 60}")
    print(f"COMPLETE: {len(results)}/{len(TIER_1_SOURCES)} sources scraped")
    print(f"{'=' * 60}")

    return results


if __name__ == "__main__":
    scrape_all()
