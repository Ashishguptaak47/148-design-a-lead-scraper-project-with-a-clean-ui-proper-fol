import csv
import io
import json
from typing import Dict, List, Optional
from lead_scraper.models import Lead

class LeadRepository:
    def __init__(self):
        self._storage: Dict[str, Lead] = {}

    def add(self, lead: Lead) -> None:
        self._storage[lead.id] = lead

    def get_all(self) -> List[Lead]:
        return sorted(list(self._storage.values()), key=lambda l: l.created_at, reverse=True)

    def get_by_id(self, lead_id: str) -> Optional[Lead]:
        return self._storage.get(lead_id)

    def clear(self) -> None:
        self._storage.clear()

    def export_csv(self) -> str:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['ID', 'Company Name', 'Domain', 'Emails', 'Phones', 'Socials', 'Score', 'Pages Scanned'])
        for lead in self.get_all():
            writer.writerow([
                lead.id,
                lead.company_name,
                lead.domain,
                '; '.join(lead.emails),
                '; '.join(lead.phones),
                '; '.join(f"{k}:{v}" for k, v in lead.social_links.items()),
                lead.confidence_score,
                lead.pages_visited
            ])
        return output.getvalue()

    def export_json(self) -> str:
        leads = [lead.model_dump(mode='json') for lead in self.get_all()]
        return json.dumps(leads, indent=2)

repo = LeadRepository()
