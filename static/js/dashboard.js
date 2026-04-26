'use strict';

// ── STATE ───────────────────────────────────────────────────
let revenueChart = null;
let prevKpis = {};
let failCount = 0;
const MAX_ACTIVITY = 20;

// ── FORMAT HELPERS ──────────────────────────────────────────
function fmtMoney(n) {
  if (n >= 1_000_000) return '$' + (n / 1_000_000).toFixed(2) + 'M';
  if (n >= 1_000)     return '$' + (n / 1_000).toFixed(0) + 'K';
  return '$' + n;
}

function fmtPct(n) { return n.toFixed(1) + '%'; }
function fmtMonths(n) { return n.toFixed(1) + ' mo'; }

function delta(curr, prev, formatter, invert = false) {
  if (prev === undefined) return '';
  const diff = curr - prev;
  if (diff === 0) return '';
  const sign = diff > 0 ? '+' : '';
  const cls  = (diff > 0) !== invert ? 'kpi-up' : 'kpi-down';
  return `<span class="${cls}">${sign}${formatter(Math.abs(diff))}</span>`;
}

// ── CLOCK ───────────────────────────────────────────────────
function startClock() {
  const clockEl = document.getElementById('header-clock');
  const dateEl  = document.getElementById('header-date');
  function tick() {
    const now = new Date();
    clockEl.textContent = now.toLocaleTimeString('en-US', { hour12: false });
    dateEl.textContent  = now.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
  }
  tick();
  setInterval(tick, 1000);
}

// ── CONNECTION INDICATOR ────────────────────────────────────
function setConn(ok) {
  const dot = document.querySelector('.conn-dot');
  if (ok) { dot.classList.remove('error'); failCount = 0; }
  else     { failCount++; if (failCount >= 3) dot.classList.add('error'); }
}

// ── TOAST ───────────────────────────────────────────────────
function showToast(msg, type = 'approve') {
  const c = document.getElementById('toast-container');
  const t = document.createElement('div');
  t.className = `toast ${type}`;
  t.textContent = msg;
  c.appendChild(t);
  setTimeout(() => { t.style.opacity = '0'; t.style.transform = 'translateY(8px)'; t.style.transition = '.3s'; }, 2500);
  setTimeout(() => t.remove(), 2900);
}

// ── KPI UPDATER ─────────────────────────────────────────────
function updateKpis(data) {
  document.getElementById('kpi-arr').textContent     = fmtMoney(data.arr);
  document.getElementById('kpi-growth').textContent  = fmtPct(data.growth);
  document.getElementById('kpi-burn').textContent    = fmtMoney(data.burn);
  document.getElementById('kpi-runway').textContent  = fmtMonths(data.runway);

  document.getElementById('kpi-arr-delta').innerHTML    = delta(data.arr,    prevKpis.arr,    fmtMoney);
  document.getElementById('kpi-growth-delta').innerHTML = delta(data.growth, prevKpis.growth, fmtPct);
  document.getElementById('kpi-burn-delta').innerHTML   = delta(data.burn,   prevKpis.burn,   fmtMoney, true);
  document.getElementById('kpi-cash-delta').innerHTML   = fmtMoney(data.cash);

  prevKpis = { ...data };
}

// ── AGENT FLEET ─────────────────────────────────────────────
function renderAgents(agents) {
  const grid = document.getElementById('agent-grid');
  const active = agents.filter(a => a.status === 'active').length;
  document.getElementById('agents-active-count').textContent =
    `${active} active · ${agents.length} total`;

  grid.innerHTML = agents.map(a => `
    <div class="agent-card">
      <div class="agent-header">
        <div class="agent-status-dot ${a.status}"></div>
        <span class="agent-dept-tag">${a.dept}</span>
      </div>
      <div class="agent-name">${a.name}</div>
      <div class="agent-action">${a.last_action || 'Standby...'}</div>
      <div class="agent-stats">
        <div class="agent-stat">
          <div class="agent-stat-val">${a.tasks_done}</div>
          <div class="agent-stat-lbl">Done</div>
        </div>
        <div class="agent-stat">
          <div class="agent-stat-val">${a.tasks_active}</div>
          <div class="agent-stat-lbl">Active</div>
        </div>
        <div class="agent-stat">
          <div class="agent-stat-val">${a.efficiency}%</div>
          <div class="agent-stat-lbl">Efficiency</div>
        </div>
      </div>
      <div class="efficiency-bar-bg">
        <div class="efficiency-bar-fill" style="width:${a.efficiency}%"></div>
      </div>
    </div>
  `).join('');
}

// ── DECISION QUEUE ──────────────────────────────────────────
function renderDecisions(decisions) {
  const list = document.getElementById('decision-list');
  const badge = document.getElementById('decision-count');
  badge.textContent = `${decisions.length} pending`;

  if (decisions.length === 0) {
    list.innerHTML = `<div class="empty-state"><span>✅</span>All decisions resolved</div>`;
    return;
  }

  list.innerHTML = decisions.map(d => `
    <div class="decision-item" data-id="${d.id}" data-impact="${d.impact}">
      <div class="decision-top">
        <div class="decision-title">${d.title}</div>
        <span class="impact-badge ${d.impact}">${d.impact}</span>
      </div>
      <div class="decision-rec"><strong>AI:</strong> ${d.recommendation}</div>
      <div class="decision-meta">
        <span class="decision-value">${d.value}</span>
        <span class="confidence-badge">${d.confidence}% confidence</span>
      </div>
      <div class="decision-actions">
        <button class="btn-approve" onclick="resolveDecision('${d.id}','approve')">Approve</button>
        <button class="btn-reject"  onclick="resolveDecision('${d.id}','reject')">Reject</button>
      </div>
    </div>
  `).join('');
}

window.resolveDecision = async function(id, action) {
  const item = document.querySelector(`.decision-item[data-id="${id}"]`);
  if (item) item.classList.add('fade-out');

  try {
    const res = await fetch(`/api/decisions/${id}/${action}`, { method: 'POST' });
    const data = await res.json();
    if (data.ok) {
      setTimeout(() => item && item.remove(), 400);
      const badge = document.getElementById('decision-count');
      const cur = parseInt(badge.textContent) || 0;
      badge.textContent = `${Math.max(0, cur - 1)} pending`;
      showToast(action === 'approve' ? '✅ Decision approved' : '❌ Decision rejected', action === 'approve' ? 'approve' : 'reject');
    } else {
      item && item.classList.remove('fade-out');
      showToast('Action failed — try again', 'error');
    }
  } catch {
    item && item.classList.remove('fade-out');
    showToast('Network error', 'error');
  }
};

// ── ACTIVITY FEED ───────────────────────────────────────────
let lastActivityText = '';
function renderActivity(items) {
  const feed = document.getElementById('activity-feed');
  const newest = items[0];
  const isNew = newest && newest.text !== lastActivityText;
  if (isNew) lastActivityText = newest ? newest.text : '';

  feed.innerHTML = items.slice(0, MAX_ACTIVITY).map((item, i) => `
    <div class="activity-item ${i === 0 && isNew ? 'new-item' : ''}">
      <span class="activity-icon">${item.icon}</span>
      <div class="activity-body">
        <div class="activity-text">${item.text}</div>
        <div class="activity-time">${item.time} · ${item.dept}</div>
      </div>
    </div>
  `).join('');
}

// ── INTELLIGENCE FEED ───────────────────────────────────────
function renderIntelligence(insights) {
  const depts = ['Sales', 'Finance', 'Operations', 'Marketing', 'R&D', 'HR'];
  document.getElementById('intel-list').innerHTML = insights.map((text, i) => `
    <div class="intel-card">
      <div class="intel-text">${text}</div>
      <div class="intel-meta">${depts[i % depts.length]} Intelligence</div>
    </div>
  `).join('');
}

// ── REVENUE CHART ───────────────────────────────────────────
function initRevenueChart() {
  const ctx = document.getElementById('chart-revenue').getContext('2d');
  const grad = ctx.createLinearGradient(0, 0, 0, 180);
  grad.addColorStop(0, 'rgba(0,212,255,0.25)');
  grad.addColorStop(1, 'rgba(0,212,255,0)');

  revenueChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: [],
      datasets: [{
        label: 'ARR',
        data: [],
        borderColor: '#00d4ff',
        backgroundColor: grad,
        borderWidth: 2,
        pointRadius: 3,
        pointBackgroundColor: '#00d4ff',
        tension: 0.4,
        fill: true,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: {
        callbacks: { label: ctx => ' ' + fmtMoney(ctx.raw) },
        backgroundColor: '#141d2e',
        borderColor: '#1e2d45',
        borderWidth: 1,
        titleColor: '#7a8ba8',
        bodyColor: '#dde4f0',
      }},
      scales: {
        x: { grid: { color: '#1e2d45' }, ticks: { color: '#3d506b', font: { size: 10 } } },
        y: {
          grid: { color: '#1e2d45' },
          ticks: { color: '#3d506b', font: { size: 10 }, callback: v => fmtMoney(v) }
        }
      }
    }
  });
}

function updateRevenueChart(data) {
  if (!revenueChart) return;
  revenueChart.data.labels = data.labels;
  revenueChart.data.datasets[0].data = data.values;
  revenueChart.update('none');
}

// ── FETCH ALL ───────────────────────────────────────────────
async function fetchAll() {
  try {
    const [kpis, agents, decisions, activity, intel, rev] = await Promise.all([
      fetch('/api/kpis').then(r => r.json()),
      fetch('/api/agents').then(r => r.json()),
      fetch('/api/decisions').then(r => r.json()),
      fetch('/api/activity').then(r => r.json()),
      fetch('/api/intelligence').then(r => r.json()),
      fetch('/api/chart/revenue').then(r => r.json()),
    ]);
    setConn(true);
    updateKpis(kpis);
    renderAgents(agents);
    renderDecisions(decisions);
    renderActivity(activity);
    renderIntelligence(intel);
    updateRevenueChart(rev);
  } catch (err) {
    setConn(false);
  }
}

// ── INIT ────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  startClock();
  initRevenueChart();
  fetchAll();
  setInterval(fetchAll, 5000);
});
