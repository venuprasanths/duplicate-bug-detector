// BugGroup frontend — multi-page app talking to the FastAPI backend over /api/*
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const scoreClass = (score) => (score >= 55 ? "hi" : score >= 32 ? "mid" : "lo");

async function api(path, options) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);
  return res.json();
}

function toast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  setTimeout(() => t.classList.add("hidden"), 2600);
}

/* ---------------- navigation ---------------- */
const PAGES = {
  dashboard: ["Dashboard", "Similar bug reports, grouped automatically."],
  report: ["Report Bug", "Submit a report — duplicates are checked live as you type."],
  bugs: ["Bug Reports", "Every report in the system. Click a bug to see its matches."],
  groups: ["Duplicate Groups", "One group = one real issue, however many times it was reported."],
  analytics: ["Analytics", "What the duplicate detection is saving your team."],
  how: ["How It Works", "TF-IDF + Cosine Similarity, step by step."],
};

window.showPage = (page) => {
  document.querySelectorAll(".page").forEach((p) =>
    p.classList.toggle("active", p.id === "page-" + page));
  document.querySelectorAll(".nav-item").forEach((n) =>
    n.classList.toggle("active", n.dataset.page === page));
  $("pageTitle").textContent = PAGES[page][0];
  $("pageSub").textContent = PAGES[page][1];
  window.scrollTo({ top: 0 });
};
document.querySelectorAll(".nav-item").forEach((n) =>
  n.addEventListener("click", () => showPage(n.dataset.page)));

/* ---------------- rendering ---------------- */
function bugCard(b, score) {
  return `<article class="bug" onclick="openBug(${b.id})">
    <div class="bug-head">
      <span class="bug-id">#${b.id}</span>
      <span class="bug-title">${esc(b.title)}</span>
      <span class="badge module">${esc(b.module)}</span>
      <span class="badge sev-${esc(b.severity)}">${esc(b.severity)}</span>
      <span class="badge status-${esc(b.status)}">${esc(b.status)}</span>
      <span class="badge group">Group ${b.group_id}</span>
      ${score !== undefined ? `<span class="score-badge ${scoreClass(score)}">${score}% similar</span>` : ""}
    </div>
    <p class="bug-desc">${esc(b.description)}</p>
    <p class="bug-meta">Reported by ${esc(b.reporter || "Anonymous")} · ${esc(b.created_at)}</p>
  </article>`;
}

function bars(rows, colorFor) {
  if (!rows.length) return `<p class="empty">No data yet.</p>`;
  const max = Math.max(...rows.map((r) => r.value));
  return rows.map((r) => `<div class="bar-row">
      <span class="bar-label">${esc(r.label)}</span>
      <div class="bar-track"><div class="bar-fill ${colorFor ? colorFor(r.label) : ""}"
        style="width:${Math.round((r.value / max) * 100)}%"></div></div>
      <span class="bar-value">${r.value}</span>
    </div>`).join("");
}

async function loadDashboard() {
  const [stats, bugs, analytics] = await Promise.all([
    api("/api/stats"), api("/api/bugs"), api("/api/analytics"),
  ]);
  $("statTotal").textContent = stats.total_bugs;
  $("statGroups").textContent = stats.duplicate_groups;
  $("statDupes").textContent = stats.duplicates_caught;
  $("statOpen").textContent = stats.open_bugs;
  $("sideDupes").textContent = stats.duplicates_caught;
  $("navBugCount").textContent = stats.total_bugs;
  $("navGroupCount").textContent = stats.duplicate_groups;
  $("recentBugs").innerHTML = bugs.slice(0, 5).map((b) => bugCard(b)).join("")
    || `<p class="empty">No bugs yet. Report the first one!</p>`;
  $("dashModuleBars").innerHTML = bars(analytics.by_module);
  renderAnalytics(analytics);
}

async function loadBugs() {
  const q = new URLSearchParams();
  if ($("search").value.trim()) q.set("search", $("search").value.trim());
  if ($("moduleFilter").value) q.set("module", $("moduleFilter").value);
  let bugs = await api("/api/bugs?" + q);
  if ($("statusFilter").value) bugs = bugs.filter((b) => b.status === $("statusFilter").value);
  if ($("severityFilter").value) bugs = bugs.filter((b) => b.severity === $("severityFilter").value);
  $("bugCountLine").textContent = `Showing ${bugs.length} bug report(s)`;
  $("bugList").innerHTML = bugs.length
    ? bugs.map((b) => bugCard(b)).join("")
    : `<p class="empty">No bugs match these filters.</p>`;
}

async function loadGroups() {
  const groups = await api("/api/groups");
  $("groupList").innerHTML = groups.length
    ? groups.map((g) => `<div class="group-box">
        <h3>🗂 Group ${g.group_id} — ${g.bugs.length} reports of the same issue</h3>
        ${g.bugs.map((b) => bugCard(b)).join("")}
      </div>`).join("")
    : `<p class="empty">No duplicate groups yet. Submit two similar bugs to see grouping.</p>`;
}

function renderAnalytics(a) {
  $("anaRate").textContent = a.duplicate_rate + "%";
  $("anaDupes").textContent = a.duplicates_caught;
  $("anaHours").textContent = a.time_saved_hours + "h";
  $("anaModule").innerHTML = bars(a.by_module);
  $("anaSeverity").innerHTML = bars(a.by_severity, (label) =>
    label === "Critical" || label === "High" ? "red" : label === "Medium" ? "amber" : "green");
  $("anaStatus").innerHTML = bars(a.by_status, (label) =>
    label === "Duplicate" ? "red" : label === "Fixed" ? "green" : "");
  $("anaPairs").innerHTML = a.top_pairs.length
    ? a.top_pairs.map((p) => `<div class="pair">
        <div class="pair-titles"><b>#${p.bug_a} ${esc(p.title_a)}</b>
          <small>matches #${p.bug_b} ${esc(p.title_b)}</small></div>
        <span class="score-badge ${scoreClass(p.score)}">${p.score}% similar</span>
      </div>`).join("")
    : `<p class="empty">No similar pairs yet.</p>`;
}

async function refresh() {
  await Promise.all([loadDashboard(), loadBugs(), loadGroups()]);
}

/* ---------------- bug detail modal ---------------- */
window.openBug = async (id) => {
  const d = await api(`/api/bugs/${id}`);
  const b = d.bug;
  $("modalBody").innerHTML = `
    <span class="bug-id">Bug #${b.id}</span>
    <h3>${esc(b.title)}</h3>
    <div class="bug-head">
      <span class="badge module">${esc(b.module)}</span>
      <span class="badge sev-${esc(b.severity)}">${esc(b.severity)}</span>
      <span class="badge status-${esc(b.status)}">${esc(b.status)}</span>
      <span class="badge group">Group ${b.group_id}</span>
    </div>
    <p class="body-text" style="margin-top:14px">${esc(b.description)}</p>
    <p class="bug-meta">Reported by ${esc(b.reporter || "Anonymous")} · ${esc(b.created_at)}</p>

    <p class="section-title">Same group (${d.group_members.length} other report${d.group_members.length === 1 ? "" : "s"})</p>
    ${d.group_members.length
      ? `<div class="bug-list">${d.group_members.map((m) => bugCard(m)).join("")}</div>`
      : `<p class="hint">This is the only report in its group.</p>`}

    <p class="section-title">Most similar reports</p>
    ${d.similar.length
      ? `<div class="bug-list">${d.similar.map((s) => bugCard(s, s.score)).join("")}</div>`
      : `<p class="hint">No similar reports found.</p>`}

    <div class="modal-actions">
      <label style="font-weight:700;font-size:14px">Status
        <select id="modalStatus">
          ${["Open", "Fixed", "Duplicate"].map((s) =>
            `<option ${s === b.status ? "selected" : ""}>${s}</option>`).join("")}
        </select>
      </label>
      <button class="btn" onclick="saveStatus(${b.id})">Save status</button>
      <button class="btn danger" onclick="deleteBug(${b.id})">Delete bug</button>
    </div>`;
  $("modal").classList.remove("hidden");
};
window.closeModal = () => $("modal").classList.add("hidden");
$("modal").addEventListener("click", (e) => { if (e.target.id === "modal") closeModal(); });

window.saveStatus = async (id) => {
  await api(`/api/bugs/${id}/status`, {
    method: "PATCH", body: JSON.stringify({ status: $("modalStatus").value }),
  });
  closeModal(); toast(`Bug #${id} status updated`); refresh();
};
window.deleteBug = async (id) => {
  if (!confirm(`Delete bug #${id}?`)) return;
  await api(`/api/bugs/${id}`, { method: "DELETE" });
  closeModal(); toast(`Bug #${id} deleted`); refresh();
};

/* ---------------- filters ---------------- */
["search", "moduleFilter", "statusFilter", "severityFilter"].forEach((id) =>
  $(id).addEventListener("input", loadBugs));

$("resetBtn").addEventListener("click", async () => {
  if (!confirm("Restore the original sample bugs?")) return;
  await api("/api/reset", { method: "POST" });
  $("result").className = "result hidden";
  toast("Demo data reset");
  refresh();
});

/* ---------------- live duplicate check ---------------- */
let liveTimer;
async function liveCheck() {
  const title = $("fTitle").value, description = $("fDesc").value;
  if ((title + description).trim().length < 8) {
    $("liveCheck").innerHTML = `<p class="empty">Type a title or description to see matching bugs here.</p>`;
    return;
  }
  const r = await api("/api/check", {
    method: "POST", body: JSON.stringify({ title, description }),
  });
  if (!r.matches.length) {
    $("liveCheck").innerHTML = `<div class="result new" style="margin:0">🟢 <b>No matches.</b>
      This looks like a new bug.</div>`;
    return;
  }
  const banner = r.verdict === "duplicate"
    ? `<div class="result duplicate" style="margin:0 0 14px">🔴 <b>Likely a duplicate!</b>
       Submitting will group it with the bug below.</div>`
    : r.verdict === "possible"
      ? `<div class="result possible" style="margin:0 0 14px">🟡 <b>Possible duplicate.</b>
         Check the matches below before submitting.</div>`
      : `<div class="result new" style="margin:0 0 14px">🟢 <b>Probably new.</b>
         Closest matches are weak.</div>`;
  $("liveCheck").innerHTML = banner + r.matches.map((m) => `<div class="match">
      <div class="match-head">
        <span class="bug-id">#${m.id}</span>
        <span class="match-title">${esc(m.title)}</span>
        <span class="score-badge ${scoreClass(m.score)}">${m.score}%</span>
      </div>
      <div class="sim-track"><div class="sim-fill ${scoreClass(m.score)}" style="width:${m.score}%"></div></div>
      <p class="bug-meta">${esc(m.module)} · Group ${m.group_id}</p>
    </div>`).join("");
}
["fTitle", "fDesc"].forEach((id) => $(id).addEventListener("input", () => {
  clearTimeout(liveTimer);
  liveTimer = setTimeout(liveCheck, 450);
}));

/* ---------------- submit ---------------- */
$("bugForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = $("submitBtn");
  btn.disabled = true; btn.textContent = "Checking similarity…";
  try {
    const data = Object.fromEntries(new FormData(e.target).entries());
    const r = await api("/api/bugs", { method: "POST", body: JSON.stringify(data) });
    const box = $("result");
    box.className = "result " + r.verdict;
    if (r.verdict === "duplicate") {
      box.innerHTML = `🔴 <b>Duplicate detected!</b><br>
        <b class="score">${r.best_match.score}%</b> similar to Bug #${r.best_match.id}
        “${esc(r.best_match.title)}”.<br>
        Added to <b>Group ${r.bug.group_id}</b> — developers review it once, not twice.`;
    } else if (r.verdict === "possible") {
      box.innerHTML = `🟡 <b>Possible duplicate.</b><br>
        <b class="score">${r.best_match.score}%</b> similar to Bug #${r.best_match.id}
        “${esc(r.best_match.title)}”.<br>
        Grouped with it in <b>Group ${r.bug.group_id}</b> for a developer to review.`;
    } else {
      box.innerHTML = `🟢 <b>New bug.</b> No close match found` +
        (r.best_match ? ` (closest was ${r.best_match.score}%)` : "") +
        `.<br>Created <b>Group ${r.bug.group_id}</b>.`;
    }
    e.target.reset();
    $("liveCheck").innerHTML = `<p class="empty">Type a title or description to see matching bugs here.</p>`;
    toast("Bug report submitted");
    await refresh();
  } catch (err) {
    alert("Could not submit: " + err.message);
  } finally {
    btn.disabled = false; btn.textContent = "Submit & check for duplicates";
  }
});

refresh();
