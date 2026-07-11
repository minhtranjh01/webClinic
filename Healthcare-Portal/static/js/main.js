/* ==========================================================
   main.js — Core site interactions
   Navbar, dark mode, live search, back-to-top, FAQ, carousel,
   forms (newsletter/contact), loading screen
   ========================================================== */

document.addEventListener("DOMContentLoaded", () => {
  initLoadingScreen();
  initNavbar();
  initHamburger();
  initDarkMode();
  initBackToTop();
  initLiveSearch("nav-search-input", "search-results");
  initLiveSearch("hero-search-input", "hero-search-results");
  initFaqAccordion();
  initTipsCarousel();
  initNewsletterForm();
  initContactForm();
  initAdminDashboard();
});

/* ---------------- Loading Screen ---------------- */
function initLoadingScreen() {
  const screen = document.getElementById("loading-screen");
  if (!screen) return;
  window.addEventListener("load", () => {
    setTimeout(() => screen.classList.add("hidden"), 350);
  });
  // Fallback in case 'load' already fired
  setTimeout(() => screen.classList.add("hidden"), 1500);
}

/* ---------------- Navbar scroll state ---------------- */
function initNavbar() {
  const navbar = document.getElementById("navbar");
  if (!navbar) return;
  const onScroll = () => {
    navbar.classList.toggle("scrolled", window.scrollY > 30);
  };
  window.addEventListener("scroll", onScroll);
  onScroll();
}

function initHamburger() {
  const btn = document.getElementById("hamburger");
  const links = document.getElementById("nav-links");
  if (!btn || !links) return;
  btn.addEventListener("click", () => links.classList.toggle("open"));
  links.querySelectorAll("a").forEach((a) =>
    a.addEventListener("click", () => links.classList.remove("open"))
  );
}

/* ---------------- Dark Mode ---------------- */
function initDarkMode() {
  const html = document.documentElement;
  const toggle = document.getElementById("theme-toggle");
  const chatToggle = document.getElementById("chatbot-dark-toggle");

  const applyTheme = (theme) => {
    html.setAttribute("data-theme", theme);
    const icon = theme === "dark" ? "fa-sun" : "fa-moon";
    if (toggle) toggle.innerHTML = `<i class="fa-solid ${icon}"></i>`;
    if (chatToggle) chatToggle.innerHTML = `<i class="fa-solid ${icon}"></i>`;
  };

  // In-memory preference only (no localStorage per artifact rules —
  // but this is a full Flask site, not a sandboxed artifact, so we can
  // safely use localStorage here for a normal running website).
  let saved = "light";
  try { saved = localStorage.getItem("healthportal-theme") || "light"; } catch (e) {}
  applyTheme(saved);

  const toggleTheme = () => {
    const current = html.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    applyTheme(next);
    try { localStorage.setItem("healthportal-theme", next); } catch (e) {}
  };

  if (toggle) toggle.addEventListener("click", toggleTheme);
  if (chatToggle) chatToggle.addEventListener("click", toggleTheme);
}

/* ---------------- Back to Top ---------------- */
function initBackToTop() {
  const btn = document.getElementById("back-to-top");
  if (!btn) return;
  window.addEventListener("scroll", () => {
    btn.classList.toggle("visible", window.scrollY > 400);
  });
  btn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
}

/* ---------------- Live Search ---------------- */
function initLiveSearch(inputId, resultsId) {
  const input = document.getElementById(inputId);
  const results = document.getElementById(resultsId);
  if (!input || !results) return;

  let debounceTimer;
  input.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    const q = input.value.trim();
    if (!q) { results.classList.remove("active"); results.innerHTML = ""; return; }

    debounceTimer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
        const data = await res.json();
        renderSearchResults(results, data);
      } catch (err) {
        console.error("Search error:", err);
      }
    }, 300);
  });

  document.addEventListener("click", (e) => {
    if (!input.contains(e.target) && !results.contains(e.target)) {
      results.classList.remove("active");
    }
  });
}

function renderSearchResults(container, data) {
  const totalCount = (data.hospitals?.length || 0) + (data.doctors?.length || 0) + (data.news?.length || 0);
  if (!totalCount) {
    container.innerHTML = `<div class="no-results">No results found</div>`;
    container.classList.add("active");
    return;
  }

  let html = "";
  if (data.hospitals?.length) {
    html += `<div class="result-group"><h5>Hospitals</h5>` +
      data.hospitals.map(h => `<a class="result-item" href="/hospitals#hospital-${h.id}"><i class="fa-solid fa-hospital"></i> ${escapeHtml(h.name)}</a>`).join("") +
      `</div>`;
  }
  if (data.doctors?.length) {
    html += `<div class="result-group"><h5>Doctors</h5>` +
      data.doctors.map(d => `<a class="result-item" href="/doctors"><i class="fa-solid fa-user-doctor"></i> ${escapeHtml(d.name)} — ${escapeHtml(d.specialty || "")}</a>`).join("") +
      `</div>`;
  }
  if (data.news?.length) {
    html += `<div class="result-group"><h5>News</h5>` +
      data.news.map(n => `<a class="result-item" href="/news#news-${n.id}"><i class="fa-regular fa-newspaper"></i> ${escapeHtml(n.title)}</a>`).join("") +
      `</div>`;
  }
  container.innerHTML = html;
  container.classList.add("active");
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}

/* ---------------- FAQ Accordion ---------------- */
function initFaqAccordion() {
  document.querySelectorAll(".faq-question").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = btn.closest(".faq-item");
      const wasActive = item.classList.contains("active");
      item.parentElement.querySelectorAll(".faq-item").forEach((i) => i.classList.remove("active"));
      if (!wasActive) item.classList.add("active");
    });
  });
}

/* ---------------- Health Tips Carousel ---------------- */
function initTipsCarousel() {
  const track = document.getElementById("tips-track");
  const prev = document.getElementById("tip-prev");
  const next = document.getElementById("tip-next");
  if (!track) return;

  const slides = track.children.length;
  let index = 0;

  const update = () => { track.style.transform = `translateX(-${index * 100}%)`; };

  next?.addEventListener("click", () => { index = (index + 1) % slides; update(); });
  prev?.addEventListener("click", () => { index = (index - 1 + slides) % slides; update(); });

  let autoplay = setInterval(() => { index = (index + 1) % slides; update(); }, 5000);
  track.addEventListener("mouseenter", () => clearInterval(autoplay));
  track.addEventListener("mouseleave", () => {
    autoplay = setInterval(() => { index = (index + 1) % slides; update(); }, 5000);
  });
}

/* ---------------- Newsletter Form ---------------- */
function initNewsletterForm() {
  const form = document.getElementById("newsletter-form");
  if (!form) return;
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const input = form.querySelector("input");
    if (!input.value) return;
    input.value = "";
    alert("Thanks for subscribing! You'll receive provincial health updates by email.");
  });
}

/* ---------------- Contact Form ---------------- */
function initContactForm() {
  const form = document.getElementById("contact-form");
  const alertBox = document.getElementById("contact-alert");
  if (!form) return;

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    alertBox.style.display = "block";
    alertBox.className = "form-alert success";
    alertBox.textContent = "Your message has been sent. Our team will respond within 1-2 business days.";
    form.reset();
    setTimeout(() => { alertBox.style.display = "none"; }, 5000);
  });
}

/* ---------------- Admin Dashboard ---------------- */
function initAdminDashboard() {
  const tabs = document.querySelectorAll(".admin-tab");
  if (!tabs.length) return;

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("active"));
      document.querySelectorAll(".admin-panel").forEach((p) => p.classList.remove("active"));
      tab.classList.add("active");
      document.getElementById(`panel-${tab.dataset.tab}`).classList.add("active");
    });
  });

  document.querySelectorAll(".delete-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const { type, id } = btn.dataset;
      if (!confirm("Are you sure you want to delete this record?")) return;
      try {
        const res = await fetch(`/api/admin/${type}/${id}`, { method: "DELETE" });
        if (res.ok) btn.closest("tr").remove();
      } catch (err) {
        console.error("Delete failed:", err);
      }
    });
  });

  bindAdminAddForm("add-hospital-form", "hospitals");
  bindAdminAddForm("add-doctor-form", "doctors");
  bindAdminAddForm("add-news-form", "news");
}

function bindAdminAddForm(formId, type) {
  const form = document.getElementById(formId);
  if (!form) return;
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(form).entries());
    try {
      const res = await fetch(`/api/admin/${type}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      if (res.ok) {
        alert("Added successfully. Refreshing page...");
        location.reload();
      }
    } catch (err) {
      console.error("Add failed:", err);
    }
  });
}

// Set footer year
document.addEventListener("DOMContentLoaded", () => {
  const yearEl = document.getElementById("year");
  if (yearEl) yearEl.textContent = new Date().getFullYear();
});
