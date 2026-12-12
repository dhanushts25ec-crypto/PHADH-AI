// Small quiz helper: prevent accidental double submission.
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll('form[action*="/submit"]').forEach((form) => {
    form.addEventListener("submit", () => {
      const button = form.querySelector('button[type="submit"]');
      if (button) {
        button.disabled = true;
        button.textContent = "Submitting...";
      }
    });
  });
});
