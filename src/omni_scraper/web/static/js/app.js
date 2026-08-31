/**
 * Omni-Scraper-Engine Interactive Frontend Controller
 */

document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const kpiTotalItems = document.getElementById('kpi-total-items');
    const kpiActiveJobs = document.getElementById('kpi-active-jobs');
    const kpiJobsStatus = document.getElementById('kpi-jobs-status');
    const jobsList = document.getElementById('jobs-list');
    const jobsCountBadge = document.getElementById('jobs-count-badge');
    const dataTableBody = document.getElementById('data-table-body');
    const scrapeForm = document.getElementById('scrape-form');
    const btnSubmit = document.getElementById('btn-submit');
    const btnRefresh = document.getElementById('btn-refresh');

    // 1. Fetch & Render Jobs
    async function loadJobs() {
        try {
            const res = await fetch('/api/v1/jobs');
            if (res.ok) {
                const jobs = await res.json();
                jobsCountBadge.textContent = `${jobs.length} Missions`;

                const runningCount = jobs.filter(j => j.status === 'RUNNING').length;
                kpiActiveJobs.textContent = runningCount;
                if (runningCount > 0) {
                    kpiJobsStatus.textContent = 'Active Workers';
                    kpiJobsStatus.className = 'kpi-badge text-cyan';
                } else {
                    kpiJobsStatus.textContent = 'Idle';
                    kpiJobsStatus.className = 'kpi-badge text-dim';
                }

                renderJobsList(jobs);
            }
        } catch (err) {
            console.error('Failed to load jobs:', err);
        }
    }

    // 2. Render Jobs List
    function renderJobsList(jobs) {
        if (!jobs || jobs.length === 0) {
            jobsList.innerHTML = '<div style="text-align:center; padding:16px; color:var(--text-dim); font-size:12px;">No scraping missions launched yet.</div>';
            return;
        }

        jobsList.innerHTML = '';
        jobs.forEach(j => {
            const item = document.createElement('div');
            item.className = 'job-item';
            const statusColor = j.status === 'COMPLETED' ? 'var(--accent-emerald)' : (j.status === 'RUNNING' ? 'var(--accent-cyan)' : 'var(--accent-rose)');
            item.style.borderLeftColor = statusColor;

            item.innerHTML = `
                <div class="job-item-header">
                    <span>${j.name}</span>
                    <span style="color:${statusColor}; font-size:11px;">${j.status}</span>
                </div>
                <div class="job-item-sub">
                    <span>URLs: <strong>${j.processed_urls}/${j.total_urls}</strong></span>
                    <span>Items: <strong>${j.items_extracted}</strong></span>
                </div>
            `;
            jobsList.appendChild(item);
        });
    }

    // 3. Fetch & Render Extracted Data Lake
    async function loadData() {
        try {
            const res = await fetch('/api/v1/data?limit=50');
            if (res.ok) {
                const result = await res.json();
                kpiTotalItems.textContent = result.total_items;
                renderDataTable(result.items);
            }
        } catch (err) {
            console.error('Failed to load data:', err);
        }
    }

    // 4. Render Data Table
    function renderDataTable(items) {
        if (!items || items.length === 0) {
            dataTableBody.innerHTML = '<tr><td colspan="4" style="text-align:center; padding:24px; color:var(--text-dim);">No extracted items in database. Launch a mission above.</td></tr>';
            return;
        }

        dataTableBody.innerHTML = '';
        items.forEach(it => {
            const tr = document.createElement('tr');
            const payloadStr = JSON.stringify(it.data);
            const timeFormatted = it.extracted_at ? it.extracted_at.replace('T', ' ').substring(0, 19) : '-';

            tr.innerHTML = `
                <td><code style="color:var(--text-muted); font-size:11px;">${it.id}</code></td>
                <td><a href="${it.url}" target="_blank" style="color:var(--accent-cyan); text-decoration:none;">${it.url}</a></td>
                <td><div class="payload-preview" title='${payloadStr}'>${payloadStr}</div></td>
                <td style="color:var(--text-dim); font-size:11px;">${timeFormatted}</td>
            `;
            dataTableBody.appendChild(tr);
        });
    }

    // 5. Submit Scraping Form
    scrapeForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        btnSubmit.disabled = true;
        btnSubmit.textContent = 'Launching Mission...';

        const name = document.getElementById('mission-name').value.trim();
        const schemaPreset = document.getElementById('schema-preset').value;
        const rawUrls = document.getElementById('target-urls').value.trim().split('\n');
        const targetUrls = rawUrls.map(u => u.trim()).filter(u => u.length > 0);
        const concurrency = parseInt(document.getElementById('concurrency').value, 10);
        const delaySeconds = parseFloat(document.getElementById('delay-seconds').value);

        if (targetUrls.length === 0) {
            alert('Please enter at least one target URL.');
            btnSubmit.disabled = false;
            btnSubmit.textContent = '🚀 Start Scraping Mission';
            return;
        }

        try {
            const res = await fetch('/api/v1/jobs', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    name: name,
                    target_urls: targetUrls,
                    schema_preset: schemaPreset,
                    concurrency: concurrency,
                    delay_seconds: delaySeconds
                })
            });

            if (res.ok) {
                // Refresh after 1 second
                setTimeout(() => {
                    loadJobs();
                    loadData();
                }, 1200);
            } else {
                const err = await res.json();
                alert('Job failed: ' + (err.detail || 'Unknown error'));
            }
        } catch (err) {
            alert('Network error: ' + err.message);
        } finally {
            btnSubmit.disabled = false;
            btnSubmit.textContent = '🚀 Start Scraping Mission';
        }
    });

    btnRefresh.addEventListener('click', () => {
        loadJobs();
        loadData();
    });

    // Initial Load
    loadJobs();
    loadData();

    // Periodic Polling (every 5 seconds)
    setInterval(() => {
        loadJobs();
        loadData();
    }, 5000);
});
