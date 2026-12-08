document.addEventListener("DOMContentLoaded", () => {
  const menuToggle = document.querySelector(".menu-toggle");
  const navigation = document.querySelector(".top-nav");
  if (menuToggle && navigation) {
    menuToggle.addEventListener("click", () => {
      const open = navigation.classList.toggle("is-open");
      menuToggle.setAttribute("aria-expanded", String(open));
      menuToggle.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
    });
  }

  const globe = document.querySelector("#career-globe");
  if (globe && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    globe.addEventListener("pointermove", (event) => {
      const bounds = globe.getBoundingClientRect();
      const x = (event.clientX - bounds.left) / bounds.width - 0.5;
      const y = (event.clientY - bounds.top) / bounds.height - 0.5;
      globe.style.setProperty("--globe-tilt-x", `${-y * 9}deg`);
      globe.style.setProperty("--globe-tilt-y", `${x * 12}deg`);
    });
    globe.addEventListener("pointerleave", () => {
      globe.style.setProperty("--globe-tilt-x", "0deg");
      globe.style.setProperty("--globe-tilt-y", "0deg");
    });
  }

  document.querySelectorAll(".password-toggle").forEach((toggle) => {
    toggle.addEventListener("click", () => {
      const input = toggle.closest(".password-wrap").querySelector("input");
      const reveal = input.type === "password";
      input.type = reveal ? "text" : "password";
      toggle.textContent = reveal ? "Hide" : "Show";
      toggle.setAttribute("aria-label", reveal ? "Hide password" : "Show password");
    });
  });

  const search = document.querySelector("#career-search");
  const careerCards = [...document.querySelectorAll(".career-directory-card")];
  if (search && careerCards.length) {
    const emptyState = document.querySelector("#no-careers");
    search.addEventListener("input", () => {
      const query = search.value.trim().toLocaleLowerCase();
      let visible = 0;
      careerCards.forEach((card) => {
        const matches = card.dataset.search.includes(query);
        card.hidden = !matches;
        if (matches) visible += 1;
      });
      if (emptyState) emptyState.hidden = visible !== 0;
    });
  }
});
