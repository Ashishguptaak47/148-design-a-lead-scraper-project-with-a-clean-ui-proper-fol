import uuid
import httpx
from bs4 import BeautifulSoup
from typing import Optional
from lead_scraper.models import Lead
from lead_scraper.extractor import LeadExtractor

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) LeadPulseScraper/1.0'
}

class LeadCrawler:
    def __init__(self, timeout: int = 8, max_pages: int = 4):
        self.timeout = timeout
        self.max_pages = max_pages

    async def _fetch_html(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            resp = await client.get(url, headers=HEADERS, timeout=self.timeout, follow_redirects=True)
            if resp.status_code == 200 and 'text/html' in resp.headers.get('Content-Type', ''):
                return resp.text
        except Exception:
            return None
        return None

    async def crawl_domain(self, target_url: str, deep: bool = True) -> Optional[Lead]:
        if not target_url.startswith(('http://', 'https://')):
            target_url = 'https://' + target_url

        async with httpx.AsyncClient(verify=False) as client:
            html = await self._fetch_html(client, target_url)
            if not html:
                return None

            soup = BeautifulSoup(html, 'html.parser')
            domain = target_url.replace('https://', '').replace('http://', '').rstrip('/')
            
            company_name = LeadExtractor.extract_company_name(domain, soup)
            emails = LeadExtractor.extract_emails(html, soup)
            phones = LeadExtractor.extract_phones(html, soup)
            socials = LeadExtractor.extract_socials(soup)

            page_title = soup.title.string.strip() if (soup.title and soup.title.string) else None
            meta_desc = None
            desc_tag = soup.find('meta', attrs={'name': 'description'}) or soup.find('meta', attrs={'property': 'og:description'})
            if desc_tag and desc_tag.get('content'):
                meta_desc = desc_tag['content'].strip()

            pages_visited = 1
            if deep:
                subpages = LeadExtractor.find_internal_links(target_url, soup, max_links=self.max_pages - 1)
                for sub_url in subpages:
                    sub_html = await self._fetch_html(client, sub_url)
                    if sub_html:
                        pages_visited += 1
                        sub_soup = BeautifulSoup(sub_html, 'html.parser')
                        emails.update(LeadExtractor.extract_emails(sub_html, sub_soup))
                        phones.update(LeadExtractor.extract_phones(sub_html, sub_soup))
                        for k, v in LeadExtractor.extract_socials(sub_soup).items():
                            if k not in socials:
                                socials[k] = v

            lead_emails = sorted(list(emails))
            lead_phones = sorted(list(phones))
            score = LeadExtractor.calculate_confidence(lead_emails, lead_phones, socials)

            return Lead(
                id=str(uuid.uuid4())[:8],
                domain=domain,
                company_name=company_name,
                emails=lead_emails,
                phones=lead_phones,
                social_links=socials,
                page_title=page_title,
                meta_description=meta_desc,
                pages_visited=pages_visited,
                confidence_score=score
            )
