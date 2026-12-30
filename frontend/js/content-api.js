"use strict";

const apiMeta = document.querySelector('meta[name="content-api-base"]');
const configuredValue = apiMeta?.content.trim() || "";
let apiOrigin = "";

if (configuredValue) {
  const parsedApiUrl = new URL(configuredValue, window.location.href);
  if (!["http:", "https:"].includes(parsedApiUrl.protocol) || parsedApiUrl.pathname !== "/" || parsedApiUrl.search || parsedApiUrl.hash) {
    throw new Error("The content API base must be an HTTP(S) origin without a path.");
  }
  apiOrigin = parsedApiUrl.origin;
}

async function getPublicJson(path) {
  if (!apiOrigin) throw new Error("The content API has not been configured.");

  const url = new URL(path.replace(/^\/+/, ""), `${apiOrigin}/`);
  const response = await fetch(url, {
    headers: { Accept: "application/json" },
    credentials: "omit",
    redirect: "error",
    cache: "no-store",
  });
  return readJsonResponse(response);
}

async function getSessionJson(path) {
  if (!apiOrigin) throw new Error("The content API has not been configured.");

  const url = new URL(path.replace(/^\/+/, ""), `${apiOrigin}/`);
  const response = await fetch(url, {
    headers: { Accept: "application/json" },
    credentials: "include",
    redirect: "error",
    cache: "no-store",
  });
  return readJsonResponse(response);
}

async function postJson(path, data) {
  if (!apiOrigin) throw new Error("The content API has not been configured.");

  const csrf = await getSessionJson("api/auth/csrf/");
  if (typeof csrf.csrf_token !== "string" || !csrf.csrf_token) {
    throw new Error("The server did not provide a CSRF token.");
  }
  const url = new URL(path.replace(/^\/+/, ""), `${apiOrigin}/`);
  const response = await fetch(url, {
    method: "POST",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      "X-CSRFToken": csrf.csrf_token,
    },
    credentials: "include",
    redirect: "error",
    cache: "no-store",
    body: JSON.stringify(data),
  });
  return readJsonResponse(response);
}

async function readJsonResponse(response) {
  if (!response.headers.get("content-type")?.includes("application/json")) {
    throw new Error(`The content API returned an unexpected response (${response.status}).`);
  }
  const result = await response.json();
  if (!response.ok) {
    const error = new Error(typeof result.detail === "string" ? result.detail : `Content request failed (${response.status}).`);
    error.status = response.status;
    throw error;
  }
  return result;
}

function resolvePublicAsset(path, assetDirectory) {
  if (typeof path !== "string" || !path.trim()) {
    throw new Error("The public asset URL is empty or invalid.");
  }

  const assetUrl = new URL(path, window.location.href);
  const allowedDirectories = ["images", "previews", "video"];
  if (!allowedDirectories.includes(assetDirectory) || !["http:", "https:"].includes(assetUrl.protocol)) {
    throw new Error("The public asset location is not allowed.");
  }

  const staticDirectory = new URL(`../assets/${assetDirectory}/`, window.location.href);
  const isStaticAsset = assetUrl.origin === window.location.origin &&
    assetUrl.pathname.startsWith(staticDirectory.pathname);
  const isCmsAsset = apiOrigin &&
    assetUrl.origin === apiOrigin &&
    assetUrl.pathname.startsWith("/media/");
  if (!isStaticAsset && !isCmsAsset) {
    throw new Error(`Public ${assetDirectory} assets must come from the configured site or CMS media origin.`);
  }
  return assetUrl.href;
}

window.VaeltharaContentApi = Object.freeze({
  isConfigured: () => Boolean(apiOrigin),
  get: getPublicJson,
  getSession: getSessionJson,
  post: postJson,
  resolvePublicAsset,
});
