document.addEventListener("DOMContentLoaded", () => {
  loadActiveOffers();

  const form = document.getElementById("vip-signup-form");
  const resultBox = document.getElementById("welcome-result");
  const codeDisplay = document.getElementById("welcome-code-display");
  const msgNote = document.getElementById("welcome-msg-note");
  const submitBtn = document.getElementById("submit-signup-btn");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    submitBtn.disabled = true;
    submitBtn.textContent = "Saving...";

    const payload = {
      name: document.getElementById("cust-name").value,
      phone: document.getElementById("cust-phone").value,
      email: document.getElementById("cust-email").value,
      birth_month: document.getElementById("birth-month").value,
      birth_day: document.getElementById("birth-day").value,
      favorite_drink: document.getElementById("fav-drink").value,
      opt_in: document.getElementById("opt-in").checked,
    };

    try {
      const res = await fetch("/api/customers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();

      if (!res.ok) {
        alert(data.error || "Could not save your details. Please check the form.");
        return;
      }

      codeDisplay.textContent = data.customer.welcome_code;
      msgNote.textContent = data.customer.opt_in
        ? `We also logged your automated welcome message to ${data.customer.phone}.`
        : "Saved to our VIP list (you opted out of promotional messages).";
      resultBox.style.display = "block";
      form.reset();
      document.getElementById("opt-in").checked = true;
    } catch (err) {
      alert("Network error — make sure the cafe server is running.");
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Unlock My Welcome Offer";
    }
  });
});

async function loadActiveOffers() {
  const container = document.getElementById("active-offers-list");
  try {
    const res = await fetch("/api/offers/active");
    const data = await res.json();
    const offers = data.offers || [];

    if (offers.length === 0) {
      container.innerHTML = `<p class="offer-desc">No active promos right now — join the VIP list to be notified first!</p>`;
      return;
    }

    container.innerHTML = offers
      .map(
        (offer) => `
        <div class="offer-item">
          <div class="offer-header">
            <span class="offer-title">${escapeHtml(offer.title)}</span>
            <span class="code-tag">${escapeHtml(offer.code)}</span>
          </div>
          <p class="offer-desc">${escapeHtml(offer.description)}</p>
        </div>
      `
      )
      .join("");
  } catch (err) {
    container.innerHTML = `<p class="offer-desc">Could not load offers.</p>`;
  }
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
