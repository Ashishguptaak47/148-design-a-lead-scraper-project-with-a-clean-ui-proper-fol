# LeadPulse - Automated Business Lead Scraper & Dashboard

A modern, asynchronous lead extraction system with a clean web interface. LeadPulse crawls target domains, identifies contact pages, and extracts high-confidence contact data (emails, phone numbers, social media handles, and executive metadata).

## Features

- **Deep Crawling**: Automatically detects and follows `/about`, `/contact`, `/team`, and `/company` subpages.
- **Heuristic Data Extraction**: Regex and DOM parsers for emails, phone numbers, LinkedIn, Twitter/X, and company metadata.
- **Confidence Scoring**: Dynamically calculates lead reliability based on extracted signals.
- **Real-Time Web Dashboard**: Clean UI built with Tailwind CSS, supporting live task progress, search, filtering, and table views.
- **Export Capabilities**: Direct CSV and JSON data export.
- **Modular Architecture**: Separate modules for extraction, storage, and presentation.

## Quick Start

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the server**:
   ```bash
   python main.py
   ```

3. **Access the UI**:
   Open `http://localhost:8000` in your web browser.

## Running Tests

```bash
pytest
```
