// Shared browser-side helpers for PHADH.
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".flash").forEach((message) => {
    window.setTimeout(() => message.remove(), 5000);
  });

  // Highlight the active navigation destination.
  const currentPath = window.location.pathname;
  document.querySelectorAll(".nav-links a").forEach((link) => {
    try {
      if (new URL(link.href).pathname === currentPath) link.classList.add("active-nav-link");
    } catch (_) { /* Ignore malformed or non-navigation links. */ }
  });
});
