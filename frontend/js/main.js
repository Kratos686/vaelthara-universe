"use strict";

const trailerDialog = document.querySelector("[data-trailer-dialog]");
const trailerVideo = trailerDialog?.querySelector("video");
const openTrailerButton = document.querySelector("[data-open-trailer]");
const closeTrailerButton = document.querySelector("[data-close-trailer]");

if (trailerVideo && window.VaeltharaContentApi?.isConfigured()) {
  window.VaeltharaContentApi.get("api/trailer/")
    .then((trailer) => {
      if (typeof trailer.video_url !== "string" || !trailer.title) {
        throw new Error("The public trailer record is invalid.");
      }
      trailerVideo.src = window.VaeltharaContentApi.resolvePublicAsset(trailer.video_url, "video");
      trailerVideo.load();
    })
    .catch((error) => {
      if (error.status !== 404) {
        console.error("The CMS trailer could not be loaded; the original preview remains available.", error);
      }
    });
}

openTrailerButton?.addEventListener("click", () => {
  trailerDialog?.showModal();
});

closeTrailerButton?.addEventListener("click", () => {
  trailerDialog?.close();
});

trailerDialog?.addEventListener("close", () => {
  trailerVideo?.pause();
});

trailerDialog?.addEventListener("click", (event) => {
  if (event.target === trailerDialog) {
    trailerDialog.close();
  }
});

document.querySelector("[data-newsletter-form]")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const status = document.querySelector("[data-newsletter-status]");
  const form = event.currentTarget;
  if (!(form instanceof HTMLFormElement) || !status) return;
  if (!window.VaeltharaContentApi?.isConfigured()) {
    status.textContent = "The mailing list is not connected in this preview. Nothing was sent or stored.";
    return;
  }

  const submitButton = form.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  status.dataset.state = "notice";
  status.textContent = "Sending a confirmation request…";
  try {
    await window.VaeltharaContentApi.post("api/newsletter/subscribe/", {
      email: form.elements.email.value.trim(),
      receive_newsletter: form.elements.receive_newsletter.checked,
      release_notifications: form.elements.release_notifications.checked,
    });
    status.textContent = "If the address can be used, a confirmation email will be sent.";
  } catch (error) {
    console.error("Could not submit the newsletter request.", error);
    status.dataset.state = "error";
    status.textContent = error.message || "The subscription request could not be completed.";
  } finally {
    submitButton.disabled = false;
  }
});
