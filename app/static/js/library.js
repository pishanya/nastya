(() => {
  "use strict";

  const majorGrid = document.querySelector("#major-grid");
  const courtPrimary = document.querySelector("#court-primary");
  const courtGrid = document.querySelector("#court-grid");
  const dialog = document.querySelector("#card-dialog");
  const closeButton = document.querySelector("#dialog-close");
  const dialogVisual = document.querySelector("#dialog-visual");
  const dialogTitle = document.querySelector("#dialog-title");
  const dialogCategory = document.querySelector("#dialog-category");
  const dialogDescription = document.querySelector("#dialog-description");
  const errorMessage = document.querySelector("#library-error");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const courtOrder = [
    "wands-page", "wands-knight", "wands-queen", "wands-king",
    "cups-page", "cups-knight", "cups-queen", "cups-king",
    "pentacles-page", "pentacles-knight", "pentacles-queen", "pentacles-king",
    "swords-page", "swords-knight", "swords-queen", "swords-king",
  ];
  const courtOrderIndex = new Map(courtOrder.map((slug, index) => [slug, index]));
  let opener = null;

  const categoryLabel = (card) => card.category === "major"
    ? `Старший аркан · ${card.number}`
    : "Придворный аркан";

  function makeVisual(card, className = "") {
    if (card.image) {
      const image = document.createElement("img");
      image.src = `/media/${card.image}`;
      image.alt = card.alt;
      image.width = 1100;
      image.height = 1885;
      image.loading = "lazy";
      image.className = className;
      return image;
    }

    const placeholder = document.createElement("span");
    placeholder.className = `major-placeholder ${className}`.trim();
    placeholder.setAttribute("role", "img");
    placeholder.setAttribute("aria-label", card.alt);
    const number = document.createElement("span");
    number.className = "placeholder-number";
    number.textContent = String(card.number).padStart(2, "0");
    const name = document.createElement("span");
    name.className = "placeholder-name";
    name.textContent = card.name;
    placeholder.append(number, name);
    return placeholder;
  }

  function openCard(card, button) {
    opener = button;
    dialogTitle.textContent = card.name;
    dialogCategory.textContent = categoryLabel(card);
    dialogDescription.textContent = card.full_description;
    dialogVisual.replaceChildren(makeVisual(card, "dialog-card-image"));
    document.body.classList.add("modal-open");
    dialog.showModal();
    closeButton.focus();
  }

  function makeCard(card) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `tarot-card ${card.category}-card`;
    button.setAttribute("aria-label", `Открыть карту «${card.name}»`);
    const visual = makeVisual(card, "card-image");
    const label = document.createElement("span");
    label.className = "card-label";
    label.textContent = card.name;
    button.append(visual, label);
    button.addEventListener("click", () => openCard(card, button));
    return button;
  }

  async function loadCards() {
    try {
      const response = await fetch("/api/cards");
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const cards = await response.json();
      const majors = cards.filter((card) => card.category === "major");
      const courts = cards
        .filter((card) => card.category === "court")
        .sort((left, right) => courtOrderIndex.get(left.slug) - courtOrderIndex.get(right.slug));
      majorGrid.replaceChildren(...majors.map(makeCard));
      courtPrimary.replaceChildren(...courts.slice(0, 4).map(makeCard));
      courtGrid.replaceChildren(...courts.slice(4).map(makeCard));
      [majorGrid, courtPrimary, courtGrid].forEach((grid) => grid.setAttribute("aria-busy", "false"));
    } catch (error) {
      errorMessage.hidden = false;
      errorMessage.textContent = "Не удалось загрузить карты. Попробуйте обновить страницу.";
      [majorGrid, courtPrimary, courtGrid].forEach((grid) => grid.setAttribute("aria-busy", "false"));
    }
  }

  document.querySelectorAll("[data-scroll-to]").forEach((button) => {
    button.addEventListener("click", () => {
      document.getElementById(button.dataset.scrollTo)?.scrollIntoView({
        behavior: reduceMotion ? "auto" : "smooth",
      });
    });
  });

  closeButton.addEventListener("click", () => dialog.close());
  dialog.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      event.preventDefault();
      dialog.close();
    }
  });
  dialog.addEventListener("click", (event) => {
    const panel = dialog.querySelector(".dialog-panel").getBoundingClientRect();
    const outside = event.clientX < panel.left || event.clientX > panel.right
      || event.clientY < panel.top || event.clientY > panel.bottom;
    if (outside) dialog.close();
  });
  dialog.addEventListener("close", () => {
    document.body.classList.remove("modal-open");
    opener?.focus();
  });

  loadCards();
})();
