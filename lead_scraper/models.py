from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, HttpUrl

class Lead(BaseModel):
    id: str
    domain: str
    company_name: str
    emails: List[str] = Field(default_factory=list)
    phones: List[str] = Field(default_factory=list)
    social_links: dict = Field(default_factory=dict)
    page_title: Optional[str] = None
    meta_description: Optional[str] = None
    pages_visited: int = 1
    confidence_score: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ScrapeRequest(BaseModel):
    targets: List[str]
    deep_crawl: bool = True
    max_pages: int = Field(default=4, ge=1, le=10)
    request_timeout: int = Field(default=8, ge=3, le=20)

class ScrapeTaskStatus(BaseModel):
    task_id: str
    status: str
    total_targets: int
    processed: int
    leads_found: int
    error: Optional[str] = None
