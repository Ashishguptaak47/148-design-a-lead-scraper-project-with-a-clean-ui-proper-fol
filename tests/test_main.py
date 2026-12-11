import pytest
from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
from lead_scraper.extractor import LeadExtractor
from lead_scraper.models import Lead
from lead_scraper.storage import LeadRepository
from main import app

client = TestClient(app)

SAMPLE_HTML = """
<html>
<head>
  <title>Acme Global - Leading Enterprise Solutions</title>
  <meta name="description" content="Acme provides high-tech enterprise solutions worldwide.">
</head>
<body>
  <header><h1>Welcome to Acme</h1></header>
  <p>Reach us at contact@acmecorp.com or support@acmecorp.com.</p>
  <p>Call us today at +1 800-555-0199 or (555) 123-4567.</p>
  <a href="mailto:sales@acmecorp.com">Sales Team</a>
  <a href="https://www.linkedin.com/company/acme-corp">LinkedIn</a>
  <a href="https://twitter.com/acme_corp">Twitter</a>
  <a href="/about-us">About Us</a>
  <a href="/contact-sales">Contact Sales</a>
</body>
</html>
"""

def test_lead_extractor_emails():
    soup = BeautifulSoup(SAMPLE_HTML, 'html.parser')
    emails = LeadExtractor.extract_emails(SAMPLE_HTML, soup)
    assert "contact@acmecorp.com" in emails
    assert "support@acmecorp.com" in emails
    assert "sales@acmecorp.com" in emails

def test_lead_extractor_phones():
    soup = BeautifulSoup(SAMPLE_HTML, 'html.parser')
    phones = LeadExtractor.extract_phones(SAMPLE_HTML, soup)
    assert len(phones) >= 1
    assert any("555" in p for p in phones)

def test_lead_extractor_socials():
    soup = BeautifulSoup(SAMPLE_HTML, 'html.parser')
    socials = LeadExtractor.extract_socials(soup)
    assert "linkedin" in socials
    assert "twitter" in socials

def test_lead_extractor_links():
    soup = BeautifulSoup(SAMPLE_HTML, 'html.parser')
    links = LeadExtractor.find_internal_links("https://acmecorp.com", soup)
    assert any("contact" in link or "about" in link for link in links)

def test_repository_lifecycle():
    repo = LeadRepository()
    lead = Lead(
        id="test1234",
        domain="testcorp.org",
        company_name="Test Corp",
        emails=["info@testcorp.org"],
        phones=["123-456-7890"],
        social_links={"twitter": "https://twitter.com/test"},
        confidence_score=85
    )
    repo.add(lead)
    assert len(repo.get_all()) == 1
    assert repo.get_by_id("test1234").domain == "testcorp.org"
    csv_data = repo.export_csv()
    assert "testcorp.org" in csv_data
    repo.clear()
    assert len(repo.get_all()) == 0

def test_api_endpoints():
    # Test root dashboard HTML response
    resp = client.get("/")
    assert resp.status_code == 200
    assert "LeadPulse" in resp.text

    # Test leads list endpoint
    resp = client.get("/api/leads")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)

    # Test scrape trigger
    payload = {
        "targets": ["example.com"],
        "deep_crawl": False,
        "max_pages": 1
    }
    resp = client.post("/api/scrape", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "task_id" in data

    # Test task status endpoint
    task_id = data["task_id"]
    resp = client.get(f"/api/tasks/{task_id}")
    assert resp.status_code == 200
