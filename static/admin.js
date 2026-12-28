const MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
let allCustomers = [];

document.addEventListener("DOMContentLoaded", () => {
  refreshAll();

  document.getElementById("customer-search").addEventListener("input", renderCustomerTable);
  document.getElementById("customer-filter").addEventListener("change", renderCustomerTable);

  document.getElementById("run-bday-btn").addEventListener("click", async () => {
    const btn = document.getElementById("run-bday-btn");
    btn.disabled = true;
    btn.textContent = "Checking birthdays...";
    try {
      const res = await fetch("/api/automations/birthdays", { method: "POST" });
      const data = await res.json();
      showToast(
        data.sent_count > 0
          ? `Sent ${data.sent_count} personalized birthday message(s)!`
          : "No un-messaged birthdays left for today."
      );
      await refreshAll();
    } finally {
      btn.disabled = false;
      btn.textContent = "🎂 Run Birthday Check Now";
    }
  });

  document.getElementById("add-offer-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      title: document.getElementById("offer-title").value,
      code: document.getElementById("offer-code").value,
      description: document.getElementById("offer-desc").value,
    };
    const res = await fetch("/api/offers", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      e.target.reset();
      showToast("New offer added to the front page!");
      await loadOffers();
    }
  });
});

async function refreshAll() {
  await Promise.all([loadCustomers(), loadOffers(), loadLogs()]);
}

async function loadCustomers() {
  const res = await fetch("/api/customers");
  const data = await res.json();
  allCustomers = data.customers || [];

  const today = new Date();
  const m = today.getMonth() + 1;
  const d = today.getDate();

  const optInCount = allCustomers.filter((c) => c.opt_in).length;
  const bdayTodayCount = allCustomers.filter((c) => c.birth_month === m && c.birth_day === d).length;

  document.getElementById("stat-total").textContent = allCustomers.length;
  document.getElementById("stat-optin").textContent = optInCount;
  document.getElementById("stat-birthdays").textContent = bdayTodayCount;

  renderCustomerTable();
}

function renderCustomerTable() {
  const tbody = document.getElementById("customer-table-body");
  const query = document.getElementById("customer-search").value.toLowerCase().trim();
  const filter = document.getElementById("customer-filter").value;

  const today = new Date();
  const m = today.getMonth() + 1;
  const d = today.getDate();

  const filtered = allCustomers.filter((c) => {
    if (filter === "birthday_today" && !(c.birth_month === m && c.birth_day === d)) return false;
    if (filter === "opted_in" && !c.opt_in) return false;
    if (!query) return true;
    return (
      c.name.toLowerCase().includes(query) ||
      c.phone.toLowerCase().includes(query) ||
      (c.email || "").toLowerCase().includes(query) ||
      (c.favorite_drink || "").toLowerCase().includes(query)
    );
  });

  if (filtered.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; color: var(--ink-muted);">No matching customers found.</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered
    .map((c) => {
      const isBdayToday = c.birth_month === m && c.birth_day === d;
      const bdayLabel = `${MONTHS[c.birth_month] || c.birth_month} ${c.birth_day}`;
      return `
        <tr>
          <td><strong>${escapeHtml(c.name)}</strong></td>
          <td>
            <div>${escapeHtml(c.phone)}</div>
            ${c.email ? `<div style="font-size:0.78rem; color:var(--ink-muted);">${escapeHtml(c.email)}</div>` : ""}
          </td>
          <td>
            ${bdayLabel}
            ${isBdayToday ? `<span class="badge badge-warm" style="margin-left:6px;">Today!</span>` : ""}
          </td>
          <td>${escapeHtml(c.favorite_drink || "—")}</td>
          <td>
            <strong>${c.visits}</strong>
            <button class="btn btn-outline btn-sm" style="margin-left:6px;" onclick="addVisit(${c.id})">+1</button>
          </td>
          <td><span class="code-tag">${escapeHtml(c.welcome_code)}</span></td>
          <td>
            ${
              c.opt_in
                ? `<span class="badge badge-sage">Yes</span>`
                : `<span class="badge badge-muted">No</span>`
            }
          </td>
          <td>
            <button class="btn btn-outline btn-sm" onclick="removeCustomer(${c.id}, '${escapeHtml(c.name)}')">Delete</button>
          </td>
        </tr>
      `;
    })
    .join("");
}

async function addVisit(id) {
  await fetch(`/api/customers/${id}/visit`, { method: "POST" });
  showToast("Visit count updated!");
  await loadCustomers();
}

async function removeCustomer(id, name) {
  if (!confirm(`Remove ${name} from the customer sheet?`)) return;
  await fetch(`/api/customers/${id}`, { method: "DELETE" });
  showToast("Customer removed.");
  await loadCustomers();
}

async function loadOffers() {
  const res = await fetch("/api/offers");
  const data = await res.json();
  const offers = data.offers || [];
  const container = document.getElementById("admin-offers-list");

  if (offers.length === 0) {
    container.innerHTML = `<p class="offer-desc">No offers yet. Add your first offer above.</p>`;
    return;
  }

  container.innerHTML = offers
    .map(
      (o) => `
      <div class="offer-item">
        <div class="offer-header">
          <div>
            <span class="offer-title">${escapeHtml(o.title)}</span>
            <span class="code-tag" style="margin-left:8px;">${escapeHtml(o.code)}</span>
          </div>
          <span class="badge ${o.is_active ? "badge-sage" : "badge-muted"}">
            ${o.is_active ? "Active" : "Paused"}
          </span>
        </div>
        <p class="offer-desc" style="margin-bottom: 10px;">${escapeHtml(o.description)}</p>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button class="btn btn-primary btn-sm" onclick="broadcastOffer(${o.id})">📣 Send to Opted-In Customers</button>
          <button class="btn btn-outline btn-sm" onclick="toggleOffer(${o.id})">${o.is_active ? "Pause" : "Activate"}</button>
        </div>
      </div>
    `
    )
    .join("");
}

async function toggleOffer(id) {
  await fetch(`/api/offers/${id}/toggle`, { method: "POST" });
  showToast("Offer status updated.");
  await loadOffers();
}

async function broadcastOffer(id) {
  const res = await fetch("/api/automations/broadcast", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ offer_id: id }),
  });
  const data = await res.json();
  showToast(`Broadcast sent to ${data.sent_count} opted-in customer(s)!`);
  await loadLogs();
}

async function loadLogs() {
  const res = await fetch("/api/logs");
  const data = await res.json();
  const logs = data.logs || [];

  document.getElementById("stat-messages").textContent = logs.length;

  const container = document.getElementById("message-logs-list");
  if (logs.length === 0) {
    container.innerHTML = `<p class="offer-desc">No messages sent yet. Try signing up on the front page or clicking "Run Birthday Check Now".</p>`;
    return;
  }

  container.innerHTML = logs
    .map(
      (log) => `
      <div class="log-item">
        <div class="log-meta">
          <span><strong>${escapeHtml(log.message_type)}</strong> → ${escapeHtml(log.customer_name)} (${escapeHtml(log.recipient)})</span>
          <span>${escapeHtml(log.sent_at)}</span>
        </div>
        <div>${escapeHtml(log.content)}</div>
        <div style="margin-top:4px;"><span class="badge badge-sage">${escapeHtml(log.status)}</span></div>
      </div>
    `
    )
    .join("");
}

function showToast(msg) {
  const toast = document.getElementById("toast");
  toast.textContent = msg;
  toast.style.display = "block";
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => {
    toast.style.display = "none";
  }, 3200);
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
