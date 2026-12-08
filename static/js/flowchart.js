document.addEventListener("DOMContentLoaded", () => {
  const chart = document.querySelector("#flowchart");
  const viewport = document.querySelector("#flow-viewport");
  if (!chart || !viewport) return;

  const nodes = [...chart.querySelectorAll(".flow-node")];
  const progressBar = document.querySelector("#flow-progress-bar");
  const progressLabel = document.querySelector("#flow-progress-label");
  const backButton = document.querySelector("#flow-back");
  const nextButton = document.querySelector("#flow-next");
  const zoomLabel = document.querySelector("#zoom-value");
  let activeIndex = 0;
  let zoom = 1;

  function showStep(index, scroll = true) {
    activeIndex = Math.max(0, Math.min(index, nodes.length - 1));
    nodes.forEach((node, nodeIndex) => {
      const active = nodeIndex === activeIndex;
      node.classList.toggle("is-current", active);
      if (active) node.setAttribute("aria-current", "step");
      else node.removeAttribute("aria-current");
    });
    progressLabel.textContent = `Step ${activeIndex + 1} of ${nodes.length}`;
    progressBar.style.width = `${((activeIndex + 1) / nodes.length) * 100}%`;
    backButton.disabled = activeIndex === 0;
    nextButton.disabled = activeIndex === nodes.length - 1;
    if (scroll) nodes[activeIndex].scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function setZoom(value) {
    zoom = Math.max(0.65, Math.min(1.35, value));
    chart.style.zoom = String(zoom);
    zoomLabel.textContent = `${Math.round(zoom * 100)}%`;
  }

  backButton.addEventListener("click", () => showStep(activeIndex - 1));
  nextButton.addEventListener("click", () => showStep(activeIndex + 1));
  document.querySelector("#zoom-out").addEventListener("click", () => setZoom(zoom - 0.1));
  document.querySelector("#zoom-in").addEventListener("click", () => setZoom(zoom + 0.1));
  document.querySelector("#fit-flow").addEventListener("click", () => {
    const width = viewport.clientWidth - 34;
    const chartWidth = chart.scrollWidth;
    setZoom(Math.min(1, width / chartWidth));
    viewport.scrollTo({ left: 0, behavior: "smooth" });
    nodes[activeIndex].scrollIntoView({ behavior: "smooth", block: "center" });
  });
  nodes.forEach((node, index) => {
    node.addEventListener("click", () => showStep(index, false));
    node.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        showStep(index, false);
      } else if (event.key === "ArrowDown" || event.key === "ArrowRight") {
        event.preventDefault();
        showStep(index + 1);
        nodes[activeIndex].focus({ preventScroll: true });
      } else if (event.key === "ArrowUp" || event.key === "ArrowLeft") {
        event.preventDefault();
        showStep(index - 1);
        nodes[activeIndex].focus({ preventScroll: true });
      }
    });
  });
  showStep(0, false);
});
