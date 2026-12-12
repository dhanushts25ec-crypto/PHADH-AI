// Client-side upload feedback. Server-side validation remains authoritative.
document.addEventListener("DOMContentLoaded", () => {
  const input = document.querySelector('input[name="pdf"]');
  if (!input) return;
  input.addEventListener("change", () => {
    const file = input.files[0];
    if (file && file.size > 500 * 1024 * 1024) {
      alert("Please choose a PDF no larger than 500 MB.");
      input.value = "";
    }
  });
});
