import re
from urllib.parse import urlparse, urljoin
from typing import Set, Dict
from bs4 import BeautifulSoup

EMAIL_REGEX = re.compile(
    r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+',
    re.IGNORECASE
)

PHONE_REGEX = re.compile(
    r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}'
)

SOCIAL_PLATFORMS = {
    'linkedin': re.compile(r'https?:\/\/(?:www\.)?linkedin\.com\/(?:company|in)\/[a-zA-Z0-9_-]+', re.IGNORECASE),
    'twitter': re.compile(r'https?:\/\/(?:www\.)?(?:twitter\.com|x\.com)\/[a-zA-Z0-9_]+', re.IGNORECASE),
    'facebook': re.compile(r'https?:\/\/(?:www\.)?facebook\.com\/[a-zA-Z0-9_.-]+', re.IGNORECASE),
    'github': re.compile(r'https?:\/\/(?:www\.)?github\.com\/[a-zA-Z0-9_-]+', re.IGNORECASE),
}

IGNORED_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.svg', '.gif', '.pdf', '.css', '.js')

class LeadExtractor:
    @staticmethod
    def extract_emails(html_text: str, soup: BeautifulSoup) -> Set[str]:
        emails = set(EMAIL_REGEX.findall(html_text))
        for mailto in soup.select('a[href^="mailto:"]'):
            href = mailto.get('href', '')
            raw = href.replace('mailto:', '').split('?')[0].strip()
            if EMAIL_REGEX.match(raw):
                emails.add(raw.lower())
        valid = set()
        for email in emails:
            clean = email.lower().strip('.')
            if not clean.endswith(IGNORED_EXTENSIONS) and '@' in clean:
                valid.add(clean)
        return valid

    @staticmethod
    def extract_phones(html_text: str, soup: BeautifulSoup) -> Set[str]:
        phones = set()
        for tel in soup.select('a[href^="tel:"]'):
            raw = tel.get('href', '').replace('tel:', '').strip()
            if len(re.sub(r'\D', '', raw)) >= 7:
                phones.add(raw)
        for match in PHONE_REGEX.findall(html_text):
            digits = re.sub(r'\D', '', match)
            if 8 <= len(digits) <= 15:
                phones.add(match.strip())
        return set(list(phones)[:5])

    @staticmethod
    def extract_socials(soup: BeautifulSoup) -> Dict[str, str]:
        results = {}
        for a in soup.find_all('a', href=True):
            href = a['href']
            for platform, pattern in SOCIAL_PLATFORMS.items():
                if platform not in results and pattern.search(href):
                    results[platform] = href
        return results

    @staticmethod
    def extract_company_name(domain: str, soup: BeautifulSoup) -> str:
        og_site = soup.find('meta', property='og:site_name')
        if og_site and og_site.get('content'):
            return og_site['content'].strip()
        if soup.title and soup.title.string:
            title_part = soup.title.string.split('|')[0].split('-')[0].strip()
            if title_part and len(title_part) < 40:
                return title_part
        clean_domain = domain.replace('http://', '').replace('https://', '').split('/')[0]
        parts = clean_domain.split('.')
        return parts[0].capitalize() if parts else domain

    @staticmethod
    def find_internal_links(base_url: str, soup: BeautifulSoup, max_links: int = 5) -> Set[str]:
        domain = urlparse(base_url).netloc
        discovered = set()
        candidate_keywords = ['contact', 'about', 'team', 'staff', 'company', 'touch']

        for a in soup.find_all('a', href=True):
            href = a['href'].strip()
            resolved = urljoin(base_url, href)
            parsed = urlparse(resolved)
            if parsed.netloc == domain and not parsed.path.lower().endswith(IGNORED_EXTENSIONS):
                if any(keyword in parsed.path.lower() for keyword in candidate_keywords):
                    discovered.add(resolved)
            if len(discovered) >= max_links:
                break
        return discovered

    @staticmethod
    def calculate_confidence(emails: list, phones: list, socials: dict) -> int:
        score = 20
        if emails:
            score += 40
        if phones:
            score += 25
        if socials:
            score += min(len(socials) * 10, 15)
        return min(score, 100)
