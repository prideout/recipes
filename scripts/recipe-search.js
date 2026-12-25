(() => {
  const search = document.querySelector("#recipe-search");
  const input = document.querySelector("#recipe-query");
  const status = document.querySelector("#recipe-search-status");
  const results = document.querySelector("#recipe-results");
  const arrowKeys = new Set(["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"]);
  let searchText = history.state?.recipeSearch ?? input.value;

  function normalize(text) {
    return text.normalize("NFD")
      .replace(/\p{M}/gu, "")
      .toLowerCase()
      .replace(/['’]/g, "")
      .replace(/[^\p{L}\p{N}]+/gu, " ")
      .trim();
  }

  const recipes = Array.from(results.children, (item) => {
    const link = item.querySelector("a");
    const tags = item.dataset.tags.split(",").map(normalize);
    const text = normalize(link.textContent + " " + item.dataset.tags);
    return { item, link, tags, text };
  });
  const knownTags = new Set(recipes.flatMap((recipe) => recipe.tags));

  function filter() {
    const query = normalize(input.value);
    const terms = query.split(" ");
    const isTag = knownTags.has(query);
    let shown = 0;

    for (const { item, tags, text } of recipes) {
      const matches = isTag ? tags.includes(query) : terms.every((term) => text.includes(term));
      item.hidden = !matches;
      if (matches) shown += 1;
    }

    if (!query) {
      status.textContent = `${recipes.length} recipes`;
    } else if (shown) {
      status.textContent = `${shown} of ${recipes.length} recipes`;
    } else {
      status.textContent = "No matching recipes.";
    }
  }

  function restoreSearch() {
    input.value = searchText;
    filter();
    input.focus({ preventScroll: true });
  }

  function nextRecipe(current, key) {
    // Measure the rendered columns so wrapped titles and narrower screens work the same way.
    const bounds = current.getBoundingClientRect();
    const center = bounds.top + bounds.height / 2;
    const vertical = key === "ArrowUp" || key === "ArrowDown";
    const direction = key === "ArrowUp" || key === "ArrowLeft" ? -1 : 1;

    const candidates = recipes
      .filter(({ item, link }) => !item.hidden && link !== current)
      .map(({ link }) => {
        const { left, top, height } = link.getBoundingClientRect();
        return { link, x: left - bounds.left, y: top + height / 2 - center };
      })
      .filter(({ x, y }) => vertical ? x === 0 && y * direction > 0 : x * direction > 0);

    candidates.sort((a, b) => {
      const distanceY = Math.abs(a.y) - Math.abs(b.y);
      return vertical ? distanceY : Math.abs(a.x) - Math.abs(b.x) || distanceY;
    });
    return candidates[0]?.link;
  }

  input.addEventListener("input", () => {
    searchText = input.value;
    filter();
  });
  document.addEventListener("keydown", (event) => {
    const { key, target } = event;
    if (event.isComposing || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;

    if (target === input && key === "ArrowDown") {
      const first = recipes.find(({ item }) => !item.hidden);
      if (first) {
        event.preventDefault();
        first.link.focus();
      }
      return;
    }

    const current = target.closest?.("#recipe-results a");
    if (!current) return;

    if (key === "Escape") {
      event.preventDefault();
      input.focus();
    } else if (arrowKeys.has(key)) {
      event.preventDefault();
      nextRecipe(current, key)?.focus();
    }
  });
  results.addEventListener("click", (event) => {
    if (event.target.closest("a") && history.state?.recipeSearch !== searchText) {
      history.replaceState({ ...history.state, recipeSearch: searchText }, "");
    }
  });
  window.addEventListener("pageshow", () => {
    // Restore the search after the browser has restored form fields and focus.
    window.setTimeout(restoreSearch, 0);
  });
  search.hidden = false;
  restoreSearch();
})();
