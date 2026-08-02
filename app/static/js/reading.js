(() => {
  "use strict";

  const button = document.querySelector("#draw-card");
  const cardElement = document.querySelector("#reading-card");
  const cardFront = document.querySelector("#reading-card-front");
  const liveRegion = document.querySelector("#reading-live");
  const errorMessage = document.querySelector("#reading-error");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function cardVisual(card) {
    if (card.image) {
      const image = document.createElement("img");
      image.src = `/media/${card.image}`;
      image.alt = card.alt;
      image.width = 1100;
      image.height = 1885;
      return image;
    }
    const placeholder = document.createElement("span");
    placeholder.className = "major-placeholder reading-placeholder";
    placeholder.setAttribute("role", "img");
    placeholder.setAttribute("aria-label", card.alt);
    placeholder.innerHTML = `<span class="placeholder-number">${String(card.number).padStart(2, "0")}</span>`;
    const name = document.createElement("span");
    name.className = "placeholder-name";
    name.textContent = card.name;
    placeholder.append(name);
    return placeholder;
  }

  async function requestCard(excludeId) {
    const suffix = excludeId ? `?exclude_id=${encodeURIComponent(excludeId)}` : "";
    const response = await fetch(`/api/cards/random${suffix}`);
    if (response.status === 404 && excludeId) {
      sessionStorage.removeItem("taroshki:last-card-id");
      return requestCard(null);
    }
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return response.json();
  }

  function showResult(card) {
    cardFront.replaceChildren(cardVisual(card));
    const category = card.category === "major"
      ? `Старший аркан · ${card.number}`
      : "Придворный аркан";
    const eyebrow = document.createElement("p");
    eyebrow.className = "eyebrow";
    eyebrow.textContent = category;
    const title = document.createElement("h2");
    title.textContent = card.name;
    const description = document.createElement("p");
    description.textContent = card.short_description;
    liveRegion.replaceChildren(eyebrow, title, description);
    cardElement.setAttribute("aria-hidden", "false");
    requestAnimationFrame(() => cardElement.classList.add("is-flipped"));
    button.textContent = "Вытянуть ещё одну карту";
  }

  async function drawCard() {
    button.disabled = true;
    errorMessage.hidden = true;
    cardElement.classList.remove("is-flipped");
    if (!reduceMotion && cardFront.hasChildNodes()) {
      await new Promise((resolve) => window.setTimeout(resolve, 260));
    }
    try {
      const previousId = sessionStorage.getItem("taroshki:last-card-id");
      const card = await requestCard(previousId);
      sessionStorage.setItem("taroshki:last-card-id", card.id);
      showResult(card);
    } catch (error) {
      errorMessage.hidden = false;
      errorMessage.textContent = "Карта не загрузилась. Попробуйте ещё раз.";
    } finally {
      button.disabled = false;
    }
  }

  button.addEventListener("click", drawCard);
})();
