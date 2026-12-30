"use strict";

const publicationDataUrl = "../data/publications.json";

async function loadPublications() {
  if (window.VaeltharaContentApi?.isConfigured()) {
    return window.VaeltharaContentApi.get("api/publications/");
  }

  const response = await fetch(publicationDataUrl, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Publication data request failed (${response.status}).`);
  }

  const publications = await response.json();
  const validPublications = Array.isArray(publications) && publications.every((publication) =>
    publication &&
    typeof publication.id === "string" &&
    /^[a-z0-9-]+$/.test(publication.id) &&
    typeof publication.title === "string" &&
    typeof publication.description === "string" &&
    typeof publication.publication_status === "string" &&
    Array.isArray(publication.preview_pages) &&
    Number.isFinite(publication.planned_price_inr)
  );
  if (!validPublications) {
    throw new Error("Publication data has an invalid public record.");
  }

  return publications;
}

function resolvePublicAsset(path, assetDirectory) {
  if (window.VaeltharaContentApi) {
    return window.VaeltharaContentApi.resolvePublicAsset(path, assetDirectory);
  }

  const assetUrl = new URL(path, window.location.href);
  const allowedDirectory = new URL(`../assets/${assetDirectory}/`, window.location.href);
  if (assetUrl.origin !== window.location.origin || !assetUrl.pathname.startsWith(allowedDirectory.pathname)) {
    throw new Error(`Publication asset must be served from the public ${assetDirectory} directory.`);
  }
  return assetUrl.href;
}

function makeTextElement(tagName, className, value) {
  const element = document.createElement(tagName);
  element.className = className;
  element.textContent = value;
  return element;
}

const publicationList = document.querySelector("[data-publication-list]");
if (publicationList) {
  const publicationStatus = document.querySelector("[data-publication-status]");

  function createPublicationCard(publication) {
    const article = document.createElement("article");
    article.className = "publication-card";

    const artwork = document.createElement("div");
    artwork.className = "publication-card__art";
    const cover = document.createElement("img");
    cover.src = resolvePublicAsset(publication.cover, "images");
    cover.alt = "Provisional title artwork, not a final comic cover";
    cover.width = 1280;
    cover.height = 720;
    cover.loading = "lazy";
    cover.decoding = "async";
    const caption = makeTextElement("span", "publication-card__caption", "TITLE ARTWORK · NOT A FINAL COVER");
    artwork.append(cover, caption);

    const content = document.createElement("div");
    content.className = "publication-card__content";
    const status = makeTextElement("p", "publication-card__status", publication.publication_status);
    const title = makeTextElement("h2", "publication-card__title", publication.title);
    const description = makeTextElement("p", "publication-card__description", publication.description);

    const facts = document.createElement("dl");
    facts.className = "publication-card__facts";
    const factValues = [
      ["Edition", publication.edition || "To be announced"],
      ["Release", publication.release_date || "To be announced"],
      ["Planned price", `₹${publication.planned_price_inr} · not available for purchase`],
    ];
    for (const [label, value] of factValues) {
      const row = document.createElement("div");
      row.append(makeTextElement("dt", "", label), makeTextElement("dd", "", value));
      facts.append(row);
    }

    const actions = document.createElement("div");
    actions.className = "publication-card__actions";
    const previewLink = document.createElement("a");
    previewLink.className = "button button--gold";
    previewLink.href = `reader.html?id=${encodeURIComponent(publication.id)}`;
    previewLink.textContent = "Open preview reader";
    const purchaseButton = document.createElement("button");
    purchaseButton.className = "button button--outline";
    purchaseButton.type = "button";
    purchaseButton.disabled = true;
    purchaseButton.textContent = "Not available for purchase";
    actions.append(previewLink, purchaseButton);

    const note = makeTextElement(
      "p",
      "publication-card__note",
      "The comic is in development. Preview pages and any future purchase will be offered only after the finished edition and provider are configured."
    );
    content.append(status, title, description, facts, actions, note);
    article.append(artwork, content);
    return article;
  }

  loadPublications()
    .then((publications) => {
      publicationList.replaceChildren(...publications.map(createPublicationCard));
      publicationStatus.textContent = `${publications.length} publication${publications.length === 1 ? "" : "s"}`;
    })
    .catch((error) => {
      console.error("Could not load the publication catalogue.", error);
      publicationStatus.textContent = "The publication catalogue could not be loaded. Please try again later.";
      publicationStatus.dataset.state = "error";
      publicationList.replaceChildren();
    });
}

const readerRoot = document.querySelector("[data-comic-reader]");
if (readerRoot) {
  const readerTitle = document.querySelector("[data-reader-title]");
  const readerStatus = document.querySelector("[data-reader-status]");
  const readerHelp = document.querySelector("[data-reader-help]");
  const readerShell = document.querySelector("[data-reader-shell]");
  const readerStage = document.querySelector("[data-reader-stage]");
  const readerPageList = document.querySelector("[data-reader-page-list]");
  const readerEmpty = document.querySelector("[data-reader-empty]");
  const progressContainer = document.querySelector("[data-reader-progress-container]");
  const progress = document.querySelector("[data-reader-progress]");
  const progressLabel = document.querySelector("[data-reader-progress-label]");
  const previousButton = document.querySelector("[data-previous-page]");
  const nextButton = document.querySelector("[data-next-page]");
  const zoomOutButton = document.querySelector("[data-zoom-out]");
  const zoomInButton = document.querySelector("[data-zoom-in]");
  const zoomLevel = document.querySelector("[data-zoom-level]");
  const readingModeButton = document.querySelector("[data-reading-mode]");
  const fullscreenButton = document.querySelector("[data-fullscreen]");
  const readerControls = [
    previousButton,
    nextButton,
    zoomOutButton,
    zoomInButton,
    readingModeButton,
    fullscreenButton,
  ];

  let previewPages = [];
  let currentPage = 0;
  let zoom = 1;
  let verticalMode = false;
  let pageObserver = null;

  function setControlsEnabled(enabled) {
    readerControls.forEach((control) => {
      control.disabled = !enabled;
    });
  }

  function showUnavailable(message, isError = false) {
    setControlsEnabled(false);
    readerStatus.textContent = message;
    readerStatus.dataset.state = isError ? "error" : "notice";
    readerEmpty.hidden = false;
    progressContainer.hidden = true;
    readerHelp.textContent = "Reader controls activate when public preview pages are available.";
  }

  function updateProgress() {
    const percentage = Math.round(((currentPage + 1) / previewPages.length) * 100);
    progress.value = percentage;
    progressLabel.textContent = `Page ${currentPage + 1} of ${previewPages.length} · ${percentage}%`;
    previousButton.disabled = currentPage === 0;
    nextButton.disabled = currentPage === previewPages.length - 1;
    zoomOutButton.disabled = zoom <= .5;
    zoomInButton.disabled = zoom >= 2;
  }

  function updateZoom() {
    readerPageList.querySelectorAll("img").forEach((image) => {
      image.style.width = `${zoom * 100}%`;
    });
    zoomLevel.textContent = `${Math.round(zoom * 100)}%`;
    if (previewPages.length > 0) updateProgress();
  }

  function observeVerticalPages() {
    pageObserver?.disconnect();
    pageObserver = null;
    if (!verticalMode || !("IntersectionObserver" in window)) return;

    pageObserver = new IntersectionObserver((entries) => {
      const visiblePage = entries
        .filter((entry) => entry.isIntersecting)
        .sort((left, right) => right.intersectionRatio - left.intersectionRatio)[0];
      if (visiblePage) {
        currentPage = Number(visiblePage.target.dataset.pageIndex);
        updateProgress();
      }
    }, { root: readerStage, threshold: [.35, .6, .85] });

    readerPageList.querySelectorAll("[data-page-index]").forEach((page) => pageObserver.observe(page));
  }

  function createPreviewPage(page, index, loadEagerly) {
    const figure = document.createElement("figure");
    figure.className = "reader-page";
    figure.dataset.pageIndex = String(index);

    const image = document.createElement("img");
    image.className = "reader-page__image";
    image.src = resolvePublicAsset(page.src, "previews");
    image.alt = typeof page.alt === "string" && page.alt.trim()
      ? page.alt
      : `Comic preview page ${index + 1}`;
    image.loading = loadEagerly ? "eager" : "lazy";
    image.decoding = "async";
    image.addEventListener("error", () => {
      console.error(`Public preview page ${index + 1} failed to load.`);
      readerStatus.textContent = `Preview page ${index + 1} could not be loaded.`;
      readerStatus.dataset.state = "error";
    }, { once: true });

    figure.append(image);
    return figure;
  }

  function renderPages() {
    pageObserver?.disconnect();
    readerPageList.replaceChildren();
    readerPageList.classList.toggle("reader-page-list--vertical", verticalMode);
    readerStage.classList.toggle("reader-stage--vertical", verticalMode);

    if (verticalMode) {
      const figures = previewPages.map((page, index) => createPreviewPage(page, index, index === 0));
      readerPageList.replaceChildren(...figures);
      observeVerticalPages();
      readerPageList.querySelector(`[data-page-index="${currentPage}"]`)
        ?.scrollIntoView({ block: "start", behavior: "auto" });
    } else {
      readerPageList.append(createPreviewPage(previewPages[currentPage], currentPage, true));
    }

    readerEmpty.hidden = true;
    progressContainer.hidden = false;
    readerHelp.textContent = "Use the left and right arrow keys to change pages. Zoom and reading mode controls are available above.";
    updateZoom();
    updateProgress();
  }

  function moveToPage(nextPage) {
    if (nextPage < 0 || nextPage >= previewPages.length) return;
    currentPage = nextPage;
    if (verticalMode) {
      readerPageList.querySelector(`[data-page-index="${currentPage}"]`)
        ?.scrollIntoView({
          block: "start",
          behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
        });
      updateProgress();
    } else {
      renderPages();
    }
  }

  previousButton.addEventListener("click", () => moveToPage(currentPage - 1));
  nextButton.addEventListener("click", () => moveToPage(currentPage + 1));
  zoomOutButton.addEventListener("click", () => {
    zoom = Math.max(.5, Math.round((zoom - .1) * 10) / 10);
    updateZoom();
  });
  zoomInButton.addEventListener("click", () => {
    zoom = Math.min(2, Math.round((zoom + .1) * 10) / 10);
    updateZoom();
  });
  readingModeButton.addEventListener("click", () => {
    verticalMode = !verticalMode;
    readingModeButton.setAttribute("aria-pressed", String(verticalMode));
    readingModeButton.textContent = verticalMode ? "Paged mode" : "Vertical scroll";
    renderPages();
  });
  fullscreenButton.addEventListener("click", async () => {
    try {
      if (document.fullscreenElement) {
        await document.exitFullscreen();
      } else {
        await readerShell.requestFullscreen();
      }
    } catch (error) {
      console.error("Could not change reader full-screen mode.", error);
      readerStatus.textContent = "Full-screen mode is unavailable in this browser.";
      readerStatus.dataset.state = "error";
    }
  });

  document.addEventListener("fullscreenchange", () => {
    const fullscreen = document.fullscreenElement === readerShell;
    fullscreenButton.setAttribute("aria-pressed", String(fullscreen));
    fullscreenButton.textContent = fullscreen ? "Exit full screen" : "Full screen";
  });

  window.addEventListener("keydown", (event) => {
    if (previewPages.length === 0 || event.altKey || event.ctrlKey || event.metaKey || event.defaultPrevented) return;
    if (event.target instanceof HTMLElement && event.target.closest("a, button, input, select, textarea, [contenteditable='true']")) return;
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      moveToPage(currentPage - 1);
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      moveToPage(currentPage + 1);
    }
  });

  const publicationId = new URLSearchParams(window.location.search).get("id");
  loadPublications()
    .then((publications) => {
      const publication = publications.find((entry) => entry.id === publicationId);
      if (!publication) {
        readerTitle.textContent = "Publication not found";
        showUnavailable("This publication could not be found in the public catalogue.", true);
        return;
      }

      document.title = `Preview Reader — ${publication.title}`;
      readerTitle.textContent = publication.title;
      if (!publication.preview_pages.every((page) =>
        page &&
        typeof page.src === "string" &&
        (page.alt === undefined || typeof page.alt === "string")
      )) {
        throw new Error("Publication preview pages have an invalid public record.");
      }

      previewPages = publication.preview_pages;
      if (previewPages.length === 0) {
        readerStatus.textContent = `${publication.publication_status}. No public preview pages have been released.`;
        readerEmpty.querySelector("h2").textContent = "No pages have been published.";
        readerEmpty.querySelector("p:last-child").textContent =
          "The comic is still in development. Preview pages will appear here only after they are approved for public release.";
        setControlsEnabled(false);
        readerHelp.textContent = "Page controls, zoom, full-screen, and keyboard navigation activate when public preview pages are available.";
        return;
      }

      readerStatus.textContent = "Public preview pages · not a full digital edition.";
      readerStatus.dataset.state = "notice";
      setControlsEnabled(true);
      renderPages();
    })
    .catch((error) => {
      console.error("Could not load the comic preview reader.", error);
      showUnavailable("The preview reader could not be loaded. Please try again later.", true);
    });
}
