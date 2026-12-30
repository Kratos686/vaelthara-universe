"use strict";

const characterDataUrl = "../data/characters.json";

async function loadCharacters() {
  if (window.VaeltharaContentApi?.isConfigured()) {
    return window.VaeltharaContentApi.get("api/characters/");
  }

  const response = await fetch(characterDataUrl, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Character data request failed (${response.status}).`);
  }

  const characters = await response.json();
  const validCharacters = Array.isArray(characters) && characters.every((character) =>
    character &&
    typeof character.id === "string" &&
    /^[a-z0-9-]+$/.test(character.id) &&
    typeof character.name === "string" &&
    typeof character.title === "string" &&
    typeof character.category === "string"
  );
  if (!validCharacters) {
    throw new Error("Character data has an invalid public record.");
  }

  return characters;
}

function createCharacterCard(character) {
  const link = document.createElement("a");
  link.className = "archive-card";
  link.href = `profile.html?id=${encodeURIComponent(character.id)}`;
  link.setAttribute("aria-label", `View ${character.name}, ${character.title}`);

  const mark = document.createElement("span");
  mark.className = "archive-card__mark";
  mark.setAttribute("aria-hidden", "true");
  mark.textContent = character.name.slice(0, 1);

  const category = document.createElement("span");
  category.className = "archive-card__category";
  category.textContent = character.category;

  const name = document.createElement("span");
  name.className = "archive-card__name";
  name.textContent = character.name;

  const title = document.createElement("span");
  title.className = "archive-card__title";
  title.textContent = character.title;

  const action = document.createElement("span");
  action.className = "archive-card__action";
  action.setAttribute("aria-hidden", "true");
  action.textContent = "Open profile ↗";

  const copy = document.createElement("span");
  copy.className = "archive-card__copy";
  copy.append(category, name, title, action);
  link.append(mark, copy);
  return link;
}

function showArchiveError(error, status, grid) {
  console.error("Could not load the character archive.", error);
  status.textContent = "The character archive could not be loaded. Please try again later.";
  status.dataset.state = "error";
  grid.replaceChildren();
}

const characterList = document.querySelector("[data-character-list]");
if (characterList) {
  const search = document.querySelector("[data-character-search]");
  const category = document.querySelector("[data-character-category]");
  const count = document.querySelector("[data-archive-count]");
  const empty = document.querySelector("[data-archive-empty]");
  let characters = [];

  function renderCharacterList() {
    const query = search.value.trim().toLocaleLowerCase();
    const selectedCategory = category.value;
    const filtered = characters.filter((character) => {
      const matchesCategory = !selectedCategory || character.category === selectedCategory;
      const searchableText = `${character.name} ${character.title} ${character.category}`.toLocaleLowerCase();
      return matchesCategory && searchableText.includes(query);
    });

    characterList.replaceChildren(...filtered.map(createCharacterCard));
    count.textContent = `${filtered.length} of ${characters.length} proposed characters`;
    empty.hidden = filtered.length !== 0;
  }

  search.addEventListener("input", renderCharacterList);
  category.addEventListener("change", renderCharacterList);

  loadCharacters()
    .then((loadedCharacters) => {
      characters = loadedCharacters;
      renderCharacterList();
    })
    .catch((error) => showArchiveError(error, count, characterList));
}

const profileRoot = document.querySelector("[data-character-profile]");
if (profileRoot) {
  const profileStatus = document.querySelector("[data-profile-status]");

  function setText(selector, value, fallback = "Not yet announced.") {
    const element = profileRoot.querySelector(selector);
    if (element) {
      element.textContent = typeof value === "string" && value.trim() ? value : fallback;
    }
  }

  function setList(selector, values) {
    const list = profileRoot.querySelector(selector);
    if (!list) return;

    const items = Array.isArray(values) && values.length > 0
      ? values.filter((value) => typeof value === "string" && value.trim())
      : [];
    list.replaceChildren();

    if (items.length === 0) {
      const emptyItem = document.createElement("li");
      emptyItem.textContent = "Not yet announced.";
      list.append(emptyItem);
      return;
    }

    list.replaceChildren(...items.map((value) => {
      const item = document.createElement("li");
      item.textContent = value;
      return item;
    }));
  }

  function setPortrait(character) {
    if (typeof character.portrait !== "string" || !character.portrait.trim()) return;

    const source = window.VaeltharaContentApi
      ? window.VaeltharaContentApi.resolvePublicAsset(character.portrait, "images")
      : new URL(character.portrait, window.location.href).href;

    const portrait = profileRoot.querySelector("[data-profile-portrait]");
    const initial = profileRoot.querySelector("[data-profile-initial]");
    const caption = profileRoot.querySelector("[data-portrait-caption]");
    const image = document.createElement("img");
    image.className = "profile-portrait__image";
    image.src = source;
    image.alt = `Portrait of ${character.name}`;
    image.loading = "lazy";
    image.decoding = "async";
    image.addEventListener("error", () => {
      console.error(`Portrait failed to load for ${character.id}.`);
      image.remove();
      initial.hidden = false;
      caption.hidden = false;
      caption.textContent = "PORTRAIT COULD NOT BE LOADED";
      profileStatus.textContent = "Portrait artwork could not be loaded; the profile text is still available.";
    }, { once: true });

    initial.hidden = true;
    caption.hidden = true;
    portrait.prepend(image);
  }

  function showProfileError(error) {
    console.error("Could not load the character profile.", error);
    profileStatus.textContent = "This character profile could not be loaded. Return to the archive and try again.";
    profileStatus.dataset.state = "error";
  }

  const characterId = new URLSearchParams(window.location.search).get("id");
  loadCharacters()
    .then((characters) => {
      const character = characters.find((entry) => entry.id === characterId);
      if (!character) {
        document.title = "Character not found — Vælthara";
        setText("[data-profile-name]", "Character not found", "");
        setText(".profile-hero__note", "This character is not part of the public proposed roster.");
        profileStatus.textContent = "This proposed character was not found. Return to the archive to choose a profile.";
        profileStatus.dataset.state = "error";
        return;
      }

      document.title = `${character.name} — Vælthara`;
      setText("[data-profile-name]", character.name);
      setText("[data-profile-title]", character.title, "");
      setText("[data-profile-category]", character.category);
      setText("[data-profile-breadcrumb]", character.name);
      setText("[data-profile-initial]", character.name.slice(0, 1));
      setText('[data-field="classification"]', character.classification || character.category);
      setText('[data-field="species"]', character.species);
      setText('[data-field="origin"]', character.origin);
      setText('[data-field="faction"]', character.faction);
      setText('[data-field="current_status"]', character.current_status);
      setText('[data-field="personality"]', character.personality);
      setText('[data-field="background_story"]', character.background_story);
      setPortrait(character);
      setList('[data-list-field="abilities"]', character.abilities);
      setList('[data-list-field="relationships"]', character.relationships);
      setList('[data-list-field="historical_appearances"]', character.historical_appearances);
      profileStatus.textContent = "Proposed profile · unknown details remain unpublished.";
    })
    .catch(showProfileError);
}
