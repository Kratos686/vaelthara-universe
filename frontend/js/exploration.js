"use strict";

async function loadPublicData(url, resourceName, apiPath) {
  if (window.VaeltharaContentApi?.isConfigured()) {
    return window.VaeltharaContentApi.get(apiPath);
  }

  const response = await fetch(url, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`${resourceName} request failed (${response.status}).`);
  }
  return response.json();
}

function renderList(list, values, emptyMessage) {
  list.replaceChildren();
  const entries = Array.isArray(values)
    ? values.filter((value) => typeof value === "string" && value.trim())
    : [];

  if (entries.length === 0) {
    const item = document.createElement("li");
    item.textContent = emptyMessage;
    list.append(item);
    return;
  }

  list.replaceChildren(...entries.map((value) => {
    const item = document.createElement("li");
    item.textContent = value;
    return item;
  }));
}

const mapRoot = document.querySelector("[data-map-markers]");
if (mapRoot) {
  const mapStatus = document.querySelector("[data-map-status]");
  const locationName = document.querySelector("[data-location-name]");
  const locationDescription = document.querySelector("[data-location-description]");
  const locationTerritory = document.querySelector("[data-location-territory]");
  const locationIndexLabel = document.querySelector("[data-location-index-label]");
  const siteList = document.querySelector("[data-location-sites]");
  const eventList = document.querySelector("[data-location-events]");
  const factionList = document.querySelector("[data-location-factions]");
  const locationIndex = document.querySelector("[data-location-index]");

  function showLocation(location, position) {
    locationName.textContent = location.name;
    locationDescription.textContent = location.description;
    locationIndexLabel.textContent = `LOCATION ${String(position + 1).padStart(2, "0")}`;
    locationTerritory.textContent = location.territory_description || "No approved territorial details.";
    renderList(siteList, location.important_locations, "Not announced.");
    renderList(eventList, location.historical_events, "Not announced.");
    renderList(factionList, location.faction_territories, "Not announced.");
    mapStatus.textContent = `Selected ${location.name}. Marker placement is illustrative only.`;

    [...mapRoot.querySelectorAll("button"), ...locationIndex.querySelectorAll("button")].forEach((button) => {
      button.setAttribute("aria-pressed", String(button.dataset.locationId === location.id));
    });
  }

  loadPublicData("../data/locations.json", "Location data", "api/locations/")
    .then((locations) => {
      const validLocations = Array.isArray(locations) && locations.length > 0 && locations.every((location) =>
        location &&
        typeof location.id === "string" &&
        /^[a-z0-9-]+$/.test(location.id) &&
        typeof location.name === "string" &&
        typeof location.description === "string" &&
        location.map_position &&
        Number.isFinite(location.map_position.x) &&
        Number.isFinite(location.map_position.y) &&
        location.map_position.x >= 0 &&
        location.map_position.x <= 100 &&
        location.map_position.y >= 0 &&
        location.map_position.y <= 100
      );
      if (!validLocations) {
        throw new Error("Location data has an invalid public record or placeholder position.");
      }

      locations.forEach((location, position) => {
        const marker = document.createElement("button");
        marker.className = "atlas-marker";
        marker.type = "button";
        marker.style.left = `${location.map_position.x}%`;
        marker.style.top = `${location.map_position.y}%`;
        marker.dataset.locationId = location.id;
        marker.setAttribute("aria-label", `Show ${location.name}: ${location.description}`);
        marker.setAttribute("aria-pressed", "false");
        marker.textContent = String(position + 1).padStart(2, "0");

        const indexButton = document.createElement("button");
        indexButton.className = "location-index__button";
        indexButton.type = "button";
        indexButton.dataset.locationId = location.id;
        indexButton.setAttribute("aria-pressed", "false");
        indexButton.textContent = location.name;

        const selectLocation = () => showLocation(location, position);
        marker.addEventListener("click", selectLocation);
        indexButton.addEventListener("click", selectLocation);
        mapRoot.append(marker);
        locationIndex.append(indexButton);
      });

      showLocation(locations[0], 0);
    })
    .catch((error) => {
      console.error("Could not load the world atlas.", error);
      mapStatus.textContent = "The proposed locations could not be loaded. Please try again later.";
      mapStatus.dataset.state = "error";
      mapRoot.replaceChildren();
      locationIndex.replaceChildren();
    });
}

const loreList = document.querySelector("[data-lore-list]");
if (loreList) {
  const search = document.querySelector("[data-lore-search]");
  const category = document.querySelector("[data-lore-category]");
  const count = document.querySelector("[data-lore-count]");
  const empty = document.querySelector("[data-lore-empty]");
  let publicEntries = [];

  function createLoreEntry(entry) {
    const details = document.createElement("details");
    details.className = "lore-entry";

    const summary = document.createElement("summary");
    const categoryLabel = document.createElement("span");
    categoryLabel.className = "lore-entry__category";
    categoryLabel.textContent = entry.category;
    const title = document.createElement("span");
    title.className = "lore-entry__title";
    title.textContent = entry.title;
    const mark = document.createElement("span");
    mark.className = "lore-entry__mark";
    mark.setAttribute("aria-hidden", "true");
    mark.textContent = "+";
    summary.append(categoryLabel, title, mark);

    const content = document.createElement("div");
    content.className = "lore-entry__content";
    const description = document.createElement("p");
    description.textContent = entry.content;
    content.append(description);
    details.append(summary, content);
    return details;
  }

  function renderLoreEntries() {
    const query = search.value.trim().toLocaleLowerCase();
    const selectedCategory = category.value;
    const filtered = publicEntries.filter((entry) => {
      const matchesCategory = !selectedCategory || entry.category === selectedCategory;
      const searchableText = `${entry.title} ${entry.category} ${entry.summary} ${entry.content}`.toLocaleLowerCase();
      return matchesCategory && searchableText.includes(query);
    });

    loreList.replaceChildren(...filtered.map(createLoreEntry));
    count.textContent = `${filtered.length} public ${filtered.length === 1 ? "record" : "records"}`;
    empty.hidden = filtered.length !== 0;
  }

  search.addEventListener("input", renderLoreEntries);
  category.addEventListener("change", renderLoreEntries);

  loadPublicData("../data/lore.json", "Lore data", "api/lore/")
    .then((entries) => {
      const validEntries = Array.isArray(entries) && entries.every((entry) =>
        entry &&
        typeof entry.id === "string" &&
        /^[a-z0-9-]+$/.test(entry.id) &&
        typeof entry.title === "string" &&
        typeof entry.category === "string" &&
        typeof entry.summary === "string" &&
        typeof entry.content === "string" &&
        entry.visibility === "public"
      );
      if (!validEntries) {
        throw new Error("Lore data must contain only well-formed public entries.");
      }

      publicEntries = entries;
      renderLoreEntries();
    })
    .catch((error) => {
      console.error("Could not load the public lore archive.", error);
      count.textContent = "The public archive could not be loaded. Please try again later.";
      count.dataset.state = "error";
      loreList.replaceChildren();
    });
}
