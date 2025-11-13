# enhanced_scraper.py
"""
Enhanced web scraper to extract structured information from CSE department pages.
Extracts: faculty details, labs, courses, achievements, recruiters, events, etc.
"""
import requests
from bs4 import BeautifulSoup
import json
import re
from urllib.parse import urljoin

urls = [
    "https://sece.ac.in/department-computer-science-engineering-2/",
    "https://sece.ac.in/computing-labs/",
    "https://sece.ac.in/cse-lab-equipments/",
    "https://sece.ac.in/cse-student-achievements/",
    "https://sece.ac.in/events/",
    "https://sece.ac.in/cse-research/",
    "https://sece.ac.in/recruiters/",
]


def clean_text(text):
    """Clean and normalize text."""
    if not text:
        return ""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def extract_faculty_info(soup):
    """Extract faculty members from the page."""
    faculty = []
    
    # Look for faculty sections
    faculty_sections = soup.find_all(['div', 'section'], class_=re.compile(r'faculty|team|staff', re.I))
    
    for section in faculty_sections:
        # Find individual faculty cards/entries
        members = section.find_all(['div', 'article'], class_=re.compile(r'member|card|profile', re.I))
        
        for member in members:
            name_tag = member.find(['h3', 'h4', 'h5', 'p'], class_=re.compile(r'name|title', re.I))
            position_tag = member.find(['p', 'span', 'div'], class_=re.compile(r'position|designation|role', re.I))
            
            if name_tag:
                faculty.append({
                    'name': clean_text(name_tag.get_text()),
                    'position': clean_text(position_tag.get_text()) if position_tag else '',
                })
    
    # Also look for text-based faculty listings
    text_content = soup.get_text()
    
    # Extract HOD
    hod_match = re.search(r'Head of (?:the )?Department[:\s-]*([A-Za-z.\s]{3,50})', text_content, re.I)
    if hod_match:
        faculty.append({
            'name': clean_text(hod_match.group(1)),
            'position': 'Head of Department'
        })
    
    # Extract professors with titles
    prof_patterns = [
        r'(Dr\.|Prof\.|Mr\.|Ms\.|Mrs\.)\s*([A-Za-z.\s]{3,40})\s*(Professor|Associate Professor|Assistant Professor)',
        r'([A-Za-z.\s]{3,40})\s*\n\s*(Professor|Associate Professor|Assistant Professor)'
    ]
    
    for pattern in prof_patterns:
        matches = re.finditer(pattern, text_content, re.I | re.M)
        for match in matches:
            if len(match.groups()) == 3:
                title, name, position = match.groups()
                faculty.append({
                    'name': clean_text(f"{title} {name}"),
                    'position': clean_text(position)
                })
            elif len(match.groups()) == 2:
                name, position = match.groups()
                faculty.append({
                    'name': clean_text(name),
                    'position': clean_text(position)
                })
    
    # Deduplicate faculty by name
    seen = set()
    unique_faculty = []
    for f in faculty:
        if f['name'] and f['name'] not in seen:
            seen.add(f['name'])
            unique_faculty.append(f)
    
    return unique_faculty


def extract_labs_info(soup, url):
    """Extract laboratory information."""
    labs = []
    text_content = soup.get_text()
    
    # Extract lab names from headings and text
    lab_pattern = r'([A-Za-z\s&]+?)\s*(?:Laboratory|Lab)\s*(?:is|has|equipped|facilitated)?'
    matches = re.finditer(lab_pattern, text_content, re.I)
    
    for match in matches:
        lab_name = clean_text(match.group(1))
        if lab_name and len(lab_name) > 5:  # Filter out noise
            labs.append({
                'name': f"{lab_name} Laboratory",
                'url': url
            })
    
    # Also look for structured lab listings
    lab_headings = soup.find_all(['h2', 'h3', 'h4'], string=re.compile(r'lab', re.I))
    for heading in lab_headings:
        lab_name = clean_text(heading.get_text())
        if 'lab' in lab_name.lower():
            labs.append({
                'name': lab_name,
                'url': url
            })
    
    # Deduplicate
    seen = set()
    unique_labs = []
    for lab in labs:
        if lab['name'] not in seen:
            seen.add(lab['name'])
            unique_labs.append(lab)
    
    return unique_labs


def extract_achievements(soup, url):
    """Extract student achievements."""
    achievements = []
    text_content = soup.get_text()
    
    # Look for achievement patterns
    patterns = [
        r'([A-Za-z\s,&]+?)\s*(?:won|secured|achieved|received)\s*([^.\n]{10,100})',
        r'([A-Za-z\s]+?)\s*-\s*([^.\n]{10,100})',
    ]
    
    for pattern in patterns:
        matches = re.finditer(pattern, text_content, re.M)
        for match in matches:
            title, desc = match.groups()
            if len(title) > 5 and len(desc) > 10:
                achievements.append({
                    'title': clean_text(title),
                    'description': clean_text(desc),
                    'url': url
                })
    
    return achievements[:50]  # Limit to top 50


def extract_statistics(soup):
    """Extract key statistics from the page."""
    stats = {}
    text_content = soup.get_text()
    
    # Extract highest package
    package_match = re.search(r'(\d+)\s*LPA\s*(?:HIGHEST SALARY PACKAGE|highest package)', text_content, re.I)
    if package_match:
        stats['highest_package_lpa'] = package_match.group(1)
    
    # Extract number of recruiters
    recruiters_match = re.search(r'(\d+)\s*\+?\s*RECRUITERS', text_content, re.I)
    if recruiters_match:
        stats['recruiters_count'] = recruiters_match.group(1)
    
    # Extract publications
    pub_match = re.search(r'(\d+)\s*\+?\s*PUBLICATIONS', text_content, re.I)
    if pub_match:
        stats['publications_count'] = pub_match.group(1)
    
    # Extract patents
    patents_match = re.search(r'(\d+)\s*\+?\s*PATENTS', text_content, re.I)
    if patents_match:
        stats['patents_count'] = patents_match.group(1)
    
    return stats


def extract_programs_and_courses(soup):
    """Extract program details and courses."""
    programs = {
        'vision': '',
        'mission': [],
        'peos': [],
        'pos': [],
        'psos': []
    }
    
    text_content = soup.get_text()
    
    # Extract Vision
    vision_match = re.search(r'VISION\s*(.{50,300}?)(?:MISSION|$)', text_content, re.I | re.S)
    if vision_match:
        programs['vision'] = clean_text(vision_match.group(1))
    
    # Extract Mission points
    mission_section = re.search(r'MISSION\s*(.{50,800}?)(?:PROGRAMME|PEO|$)', text_content, re.I | re.S)
    if mission_section:
        mission_text = mission_section.group(1)
        # Split by newlines or bullet points
        points = re.split(r'\n|\.(?=\s*[A-Z])', mission_text)
        programs['mission'] = [clean_text(p) for p in points if len(clean_text(p)) > 20]
    
    # Extract PEOs
    peo_pattern = r'PEO\d+:\s*(.{30,300}?)(?=PEO\d+:|Programme Outcomes|$)'
    peo_matches = re.finditer(peo_pattern, text_content, re.I | re.S)
    for match in peo_matches:
        programs['peos'].append(clean_text(match.group(1)))
    
    return programs


def extract_events(soup, url):
    """Extract events information."""
    events = []
    text_content = soup.get_text()
    
    # Look for date patterns followed by event names
    event_pattern = r'((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}[,\s-]+\d{4})\s*\n*\s*([A-Za-z\s:–-]{10,150})'
    matches = re.finditer(event_pattern, text_content, re.I | re.M)
    
    for match in matches:
        date, title = match.groups()
        events.append({
            'date': clean_text(date),
            'title': clean_text(title),
            'url': url
        })
    
    return events


def extract_text_from_page(url):
    """Extract raw text from page."""
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    # Remove scripts/styles and nav/footers
    for s in soup(["script", "style", "noscript", "svg", "header", "footer", "nav"]):
        s.extract()

    # Prefer main content
    main = soup.find(["main", "article"])
    if main:
        text = main.get_text(separator="\n")
    else:
        content_div = soup.find(id="content") or soup.find(class_="content") or soup
        text = content_div.get_text(separator="\n")

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines), soup


def scrape_all():
    """Main scraping function to extract all structured data."""
    dataset = []
    all_faculty = []
    all_labs = []
    all_achievements = []
    all_events = []
    dept_stats = {}
    dept_programs = {}
    
    for url in urls:
        try:
            print(f"Fetching {url}")
            text, soup = extract_text_from_page(url)
            
            # Store raw text
            dataset.append({"url": url, "text": text})
            
            # Extract structured data
            if "department-computer-science" in url:
                faculty = extract_faculty_info(soup)
                all_faculty.extend(faculty)
                
                stats = extract_statistics(soup)
                dept_stats.update(stats)
                
                programs = extract_programs_and_courses(soup)
                dept_programs.update(programs)
            
            if "labs" in url or "equipment" in url:
                labs = extract_labs_info(soup, url)
                all_labs.extend(labs)
            
            if "achievements" in url:
                achievements = extract_achievements(soup, url)
                all_achievements.extend(achievements)
            
            if "events" in url:
                events = extract_events(soup, url)
                all_events.extend(events)
            
        except Exception as e:
            print(f"Error processing {url}: {e}")
    
    # Save everything
    with open("sece_cse_pages_raw.json", "w", encoding="utf8") as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)
    
    structured_data = {
        "faculty": all_faculty,
        "labs": all_labs,
        "achievements": all_achievements,
        "events": all_events,
        "statistics": dept_stats,
        "programs": dept_programs,
    }
    
    with open("structured_data.json", "w", encoding="utf8") as f:
        json.dump(structured_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Scraping Complete!")
    print(f"   - Pages: {len(dataset)}")
    print(f"   - Faculty: {len(all_faculty)}")
    print(f"   - Labs: {len(all_labs)}")
    print(f"   - Achievements: {len(all_achievements)}")
    print(f"   - Events: {len(all_events)}")
    print(f"   - Statistics: {len(dept_stats)} metrics")
    
    return structured_data


if __name__ == "__main__":
    scrape_all()
