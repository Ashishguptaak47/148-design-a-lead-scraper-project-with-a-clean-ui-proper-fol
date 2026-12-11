import asyncio
import uuid
from typing import Dict
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, Response
from lead_scraper.models import ScrapeRequest, ScrapeTaskStatus
from lead_scraper.crawler import LeadCrawler
from lead_scraper.storage import repo

app = FastAPI(title="LeadPulse Lead Scraper", version="1.0.0")
tasks: Dict[str, ScrapeTaskStatus] = {}

async def run_scraper_task(task_id: str, request: ScrapeRequest):
    crawler = LeadCrawler(timeout=request.request_timeout, max_pages=request.max_pages)
    task = tasks[task_id]
    task.status = "running"
    
    for target in request.targets:
        clean_target = target.strip()
        if not clean_target:
            continue
        try:
            lead = await crawler.crawl_domain(clean_target, deep=request.deep_crawl)
            if lead:
                repo.add(lead)
                task.leads_found += 1
        except Exception as exc:
            task.error = str(exc)
        task.processed += 1
    
    task.status = "completed"

@app.post("/api/scrape", response_model=ScrapeTaskStatus)
async def start_scrape(request: ScrapeRequest, background_tasks: BackgroundTasks):
    targets = [t.strip() for t in request.targets if t.strip()]
    if not targets:
        raise HTTPException(status_code=400, detail="No targets provided")
    
    task_id = str(uuid.uuid4())[:8]
    task_status = ScrapeTaskStatus(
        task_id=task_id,
        status="pending",
        total_targets=len(targets),
        processed=0,
        leads_found=0
    )
    tasks[task_id] = task_status
    background_tasks.add_task(run_scraper_task, task_id, request)
    return task_status

@app.get("/api/tasks/{task_id}", response_model=ScrapeTaskStatus)
async def get_task_status(task_id: str):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks[task_id]

@app.get("/api/leads")
async def get_leads():
    return repo.get_all()

@app.delete("/api/leads")
async def clear_leads():
    repo.clear()
    return {"status": "cleared"}

@app.get("/api/export/csv")
async def export_csv():
    csv_data = repo.export_csv()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads.csv"}
    )

@app.get("/api/export/json")
async def export_json():
    json_data = repo.export_json()
    return Response(
        content=json_data,
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=leads.json"}
    )

@app.get("/", response_class=HTMLResponse)
async def index():
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LeadPulse - Smart Lead Scraper</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" />
</head>
<body class="bg-slate-900 text-slate-100 min-h-screen font-sans antialiased">
  <div class="max-w-7xl mx-auto p-6">
    <!-- Header -->
    <header class="flex justify-between items-center mb-8 border-b border-slate-800 pb-4">
      <div class="flex items-center space-x-3">
        <div class="p-2.5 bg-indigo-600 rounded-xl shadow-lg shadow-indigo-500/30 text-white">
          <i class="fa-solid fa-bolt text-2xl"></i>
        </div>
        <div>
          <h1 class="text-2xl font-bold tracking-tight text-white">LeadPulse</h1>
          <p class="text-sm text-slate-400">Automated Business Lead Intelligence & Scraping</p>
        </div>
      </div>
      <div class="flex gap-3">
        <a href="/api/export/csv" class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg text-sm font-medium flex items-center gap-2 transition">
          <i class="fa-solid fa-file-csv text-green-400"></i> Export CSV
        </a>
        <a href="/api/export/json" class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-lg text-sm font-medium flex items-center gap-2 transition">
          <i class="fa-solid fa-code text-amber-400"></i> Export JSON
        </a>
      </div>
    </header>

    <!-- Main Grid -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
      <!-- Input Panel -->
      <div class="bg-slate-800/60 border border-slate-700/60 p-6 rounded-2xl shadow-xl backdrop-blur-sm lg:col-span-1">
        <h2 class="text-lg font-semibold text-white mb-4 flex items-center gap-2">
          <i class="fa-solid fa-globe text-indigo-400"></i> Target Domains
        </h2>
        <textarea id="targetsInput" rows="6" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono placeholder-slate-500" placeholder="example.com&#10;openai.com&#10;stripe.com"></textarea>
        
        <div class="mt-4 space-y-3">
          <label class="flex items-center space-x-2 text-sm text-slate-300 cursor-pointer">
            <input type="checkbox" id="deepCrawl" checked class="rounded bg-slate-900 border-slate-700 text-indigo-600 focus:ring-indigo-500 h-4 w-4">
            <span>Deep Crawl (About & Contact pages)</span>
          </label>
          <div class="flex justify-between items-center text-sm text-slate-400">
            <span>Pages per target:</span>
            <input type="number" id="maxPages" value="3" min="1" max="6" class="w-16 bg-slate-950 border border-slate-700 rounded-lg px-2 py-1 text-center text-white focus:outline-none focus:ring-1 focus:ring-indigo-500">
          </div>
        </div>

        <button id="startBtn" onclick="startScraping()" class="mt-6 w-full py-2.5 px-4 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl font-medium text-sm flex items-center justify-center gap-2 transition shadow-lg shadow-indigo-600/30">
          <i class="fa-solid fa-play"></i> Start Extraction
        </button>
      </div>

      <!-- Summary & Active Progress -->
      <div class="bg-slate-800/60 border border-slate-700/60 p-6 rounded-2xl shadow-xl flex flex-col justify-between lg:col-span-2">
        <div>
          <div class="flex justify-between items-center mb-4">
            <h2 class="text-lg font-semibold text-white flex items-center gap-2">
              <i class="fa-solid fa-chart-line text-indigo-400"></i> Extraction Status
            </h2>
            <button onclick="clearAllLeads()" class="text-xs text-rose-400 hover:text-rose-300 flex items-center gap-1 transition">
              <i class="fa-solid fa-trash"></i> Clear Data
            </button>
          </div>
          <div class="grid grid-cols-3 gap-4 mb-6">
            <div class="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
              <span class="text-xs text-slate-400 uppercase tracking-wider">Total Leads</span>
              <p id="totalLeadsCount" class="text-2xl font-bold text-white mt-1">0</p>
            </div>
            <div class="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
              <span class="text-xs text-slate-400 uppercase tracking-wider">Emails Found</span>
              <p id="totalEmailsCount" class="text-2xl font-bold text-indigo-400 mt-1">0</p>
            </div>
            <div class="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
              <span class="text-xs text-slate-400 uppercase tracking-wider">Phones Found</span>
              <p id="totalPhonesCount" class="text-2xl font-bold text-emerald-400 mt-1">0</p>
            </div>
          </div>
        </div>

        <!-- Progress Bar -->
        <div id="progressContainer" class="hidden">
          <div class="flex justify-between text-xs text-slate-400 mb-1">
            <span id="progressStatus">Processing...</span>
            <span id="progressPercent">0%</span>
          </div>
          <div class="w-full bg-slate-950 rounded-full h-2.5 overflow-hidden">
            <div id="progressBar" class="bg-indigo-500 h-2.5 rounded-full transition-all duration-300" style="width: 0%"></div>
          </div>
        </div>
      </div>
    </div>

    <!-- Leads Table -->
    <div class="bg-slate-800/60 border border-slate-700/60 rounded-2xl shadow-xl overflow-hidden">
      <div class="p-4 border-b border-slate-700/60 flex flex-wrap justify-between items-center gap-3">
        <h3 class="text-base font-semibold text-white">Discovered Leads</h3>
        <input type="text" id="searchInput" oninput="filterTable()" placeholder="Search leads..." class="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:ring-1 focus:ring-indigo-500 w-64">
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-left text-sm text-slate-300">
          <thead class="bg-slate-900/70 text-xs uppercase text-slate-400">
            <tr>
              <th class="py-3 px-4">Company / Domain</th>
              <th class="py-3 px-4">Emails</th>
              <th class="py-3 px-4">Phones</th>
              <th class="py-3 px-4">Social Profiles</th>
              <th class="py-3 px-4 text-center">Pages</th>
              <th class="py-3 px-4 text-center">Score</th>
            </tr>
          </thead>
          <tbody id="leadsTableBody" class="divide-y divide-slate-800">
            <tr>
              <td colspan="6" class="text-center py-8 text-slate-500">No leads scraped yet. Add domains above and start extraction.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    let allLeads = [];
    let activePollInterval = null;

    async function loadLeads() {
      const res = await fetch('/api/leads');
      allLeads = await res.json();
      renderTable(allLeads);
      updateStats();
    }

    function updateStats() {
      document.getElementById('totalLeadsCount').innerText = allLeads.length;
      const emails = allLeads.reduce((acc, l) => acc + l.emails.length, 0);
      const phones = allLeads.reduce((acc, l) => acc + l.phones.length, 0);
      document.getElementById('totalEmailsCount').innerText = emails;
      document.getElementById('totalPhonesCount').innerText = phones;
    }

    function renderTable(leads) {
      const tbody = document.getElementById('leadsTableBody');
      if (!leads.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-8 text-slate-500">No leads found.</td></tr>';
        return;
      }
      tbody.innerHTML = leads.map(l => {
        const emails = l.emails.map(e => `<span class="inline-block bg-slate-900 border border-slate-700 rounded px-1.5 py-0.5 text-xs text-indigo-300 mr-1 mb-1">${e}</span>`).join('') || '<span class="text-slate-600 text-xs">None</span>';
        const phones = l.phones.map(p => `<span class="inline-block bg-slate-900 border border-slate-700 rounded px-1.5 py-0.5 text-xs text-emerald-300 mr-1 mb-1">${p}</span>`).join('') || '<span class="text-slate-600 text-xs">None</span>';
        const socials = Object.entries(l.social_links).map(([k, v]) => `<a href="${v}" target="_blank" class="text-slate-400 hover:text-white mr-2 text-sm"><i class="fa-brands fa-${k}"></i></a>`).join('') || '<span class="text-slate-600 text-xs">None</span>';
        const badge = l.confidence_score >= 70 ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' : (l.confidence_score >= 40 ? 'bg-amber-500/10 text-amber-400 border-amber-500/20' : 'bg-rose-500/10 text-rose-400 border-rose-500/20');
        return `
          <tr class="hover:bg-slate-800/40 transition">
            <td class="py-3 px-4 font-medium text-white">
              <div>${l.company_name}</div>
              <a href="https://${l.domain}" target="_blank" class="text-xs text-slate-500 hover:text-indigo-400 transition">${l.domain}</a>
            </td>
            <td class="py-3 px-4">${emails}</td>
            <td class="py-3 px-4">${phones}</td>
            <td class="py-3 px-4">${socials}</td>
            <td class="py-3 px-4 text-center text-xs text-slate-400">${l.pages_visited}</td>
            <td class="py-3 px-4 text-center">
              <span class="px-2 py-0.5 text-xs font-semibold rounded-full border ${badge}">${l.confidence_score}%</span>
            </td>
          </tr>
        `;
      }).join('');
    }

    function filterTable() {
      const q = document.getElementById('searchInput').value.toLowerCase();
      const filtered = allLeads.filter(l => 
        l.company_name.toLowerCase().includes(q) || 
        l.domain.toLowerCase().includes(q) ||
        l.emails.some(e => e.toLowerCase().includes(q))
      );
      renderTable(filtered);
    }

    async function startScraping() {
      const raw = document.getElementById('targetsInput').value;
      const targets = raw.split('\n').map(s => s.trim()).filter(Boolean);
      if (!targets.length) {
        alert('Please enter at least one target URL or domain.');
        return;
      }
      const deep = document.getElementById('deepCrawl').checked;
      const maxPages = parseInt(document.getElementById('maxPages').value) || 3;

      const btn = document.getElementById('startBtn');
      btn.disabled = true;
      btn.classList.add('opacity-50');

      const prog = document.getElementById('progressContainer');
      prog.classList.remove('hidden');

      const res = await fetch('/api/scrape', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ targets, deep_crawl: deep, max_pages: maxPages })
      });
      const data = await res.json();
      pollTask(data.task_id);
    }

    function pollTask(taskId) {
      if (activePollInterval) clearInterval(activePollInterval);
      activePollInterval = setInterval(async () => {
        const res = await fetch(`/api/tasks/${taskId}`);
        const task = await res.json();
        const pct = task.total_targets > 0 ? Math.round((task.processed / task.total_targets) * 100) : 0;
        document.getElementById('progressBar').style.width = pct + '%';
        document.getElementById('progressPercent').innerText = pct + '%';
        document.getElementById('progressStatus').innerText = `Processed ${task.processed} of ${task.total_targets} (${task.leads_found} leads)`;
        
        await loadLeads();

        if (task.status === 'completed') {
          clearInterval(activePollInterval);
          document.getElementById('startBtn').disabled = false;
          document.getElementById('startBtn').classList.remove('opacity-50');
          setTimeout(() => {
            document.getElementById('progressContainer').classList.add('hidden');
          }, 3000);
        }
      }, 1000);
    }

    async function clearAllLeads() {
      if (confirm('Clear all collected leads?')) {
        await fetch('/api/leads', { method: 'DELETE' });
        loadLeads();
      }
    }

    window.onload = loadLeads;
  </script>
</body>
</html>"""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main.py:app", host="127.0.0.1", port=8000, reload=True)
