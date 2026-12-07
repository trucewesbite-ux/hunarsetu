// Scroll reveal: elements with .reveal fade in once visible.
const io = new IntersectionObserver((entries) => {
  for (const e of entries) {
    if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
  }
}, { threshold: 0.15 });
document.querySelectorAll(".reveal").forEach((el) => io.observe(el));

document.getElementById("status-badge").textContent = "App running";
document.getElementById("hello-btn").addEventListener("click", () => {
  document.getElementById("hello-result").textContent = "Yes. The local server is working.";
});
