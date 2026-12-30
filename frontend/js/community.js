"use strict";

const api = window.VaeltharaContentApi;
const communityStatus = document.querySelector("[data-community-status]");
const authForms = document.querySelector("[data-auth-forms]");
const profilePanel = document.querySelector("[data-profile-panel]");
const readerDirectory = document.querySelector("[data-reader-directory]");
const communityFeed = document.querySelector("[data-community-feed]");
const pollList = document.querySelector("[data-poll-list]");
const characterVoteResults = document.querySelector("[data-character-vote-results]");
let currentProfile = null;

function setFormStatus(form, message, isError = false) {
  const status = form.querySelector("[data-form-status]");
  status.textContent = message;
  status.dataset.state = isError ? "error" : "notice";
}

async function submitForm(form, path, payload, successMessage) {
  const submitButton = form.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  setFormStatus(form, "Submitting…");
  try {
    const result = await api.post(path, payload);
    setFormStatus(form, successMessage(result));
    return result;
  } catch (error) {
    console.error(`Community request failed: ${path}`, error);
    setFormStatus(form, error.message || "The request could not be completed.", true);
    return null;
  } finally {
    submitButton.disabled = false;
  }
}

function createText(tag, className, value) {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = value;
  return element;
}

function renderDirectory(profiles) {
  if (!Array.isArray(profiles)) return;
  if (profiles.length === 0) {
    readerDirectory.replaceChildren(
      createText("p", "community-empty", "No readers have chosen to appear publicly yet.")
    );
    return;
  }
  readerDirectory.replaceChildren(...profiles.map((profile) => {
    const card = document.createElement("article");
    card.className = "reader-card";
    card.append(
      createText("p", "reader-card__meta", "Reader"),
      createText("h3", "", profile.display_name),
      createText("p", "", profile.biography || "A quiet presence in the Vælthara readership.")
    );
    return card;
  }));
}

async function loadDirectory() {
  const profiles = await api.get("api/community/profiles/");
  renderDirectory(profiles);
}

function renderComments(comments, list) {
  if (!Array.isArray(comments) || comments.length === 0) {
    list.replaceChildren(createText("li", "", "No approved comments yet."));
    return;
  }
  list.replaceChildren(...comments.map((comment) => {
    const item = document.createElement("li");
    item.append(
      createText("strong", "", comment.author),
      createText("p", "", comment.body)
    );
    return item;
  }));
}

function renderFeed(posts) {
  if (!Array.isArray(posts) || posts.length === 0) return;
  communityFeed.replaceChildren(...posts.map((post) => {
    const card = document.createElement("article");
    card.className = "community-card";
    const kind = post.kind === "FAN_THEORY" ? "Fan theory" : "Discussion";
    card.append(
      createText("p", "community-card__meta", `${kind} · ${post.author}`),
      createText("h3", "", post.title),
      createText("p", "community-card__body", post.body)
    );

    const comments = document.createElement("details");
    comments.className = "community-card__comments";
    const summary = document.createElement("summary");
    summary.textContent = `${post.comment_count} approved comments · open discussion`;
    const list = document.createElement("ol");
    list.className = "community-comment-list";
    comments.append(summary, list);
    let loaded = false;
    comments.addEventListener("toggle", async () => {
      if (!comments.open || loaded) return;
      loaded = true;
      try {
        const records = await api.get(`api/community/posts/${encodeURIComponent(post.id)}/comments/`);
        renderComments(records, list);
      } catch (error) {
        console.error("Could not load approved comments.", error);
        renderComments([], list);
      }
    });

    const commentForm = document.createElement("form");
    commentForm.className = "community-comment-form community-form";
    const label = document.createElement("label");
    label.textContent = "Add a comment";
    const textarea = document.createElement("textarea");
    textarea.name = "body";
    textarea.maxLength = 2000;
    textarea.required = true;
    textarea.rows = 3;
    label.append(textarea);
    const fieldset = document.createElement("fieldset");
    fieldset.disabled = !currentProfile;
    const submit = document.createElement("button");
    submit.type = "submit";
    submit.className = "button button--outline";
    submit.textContent = "Send for review";
    fieldset.append(label, submit);
    const status = createText("p", "form-status", currentProfile ? "" : "Sign in to add a comment.");
    status.setAttribute("role", "status");
    commentForm.append(fieldset, status);
    commentForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const result = await submitForm(
        commentForm,
        `api/community/posts/${encodeURIComponent(post.id)}/comments/new/`,
        { body: textarea.value.trim() },
        () => "Your comment is held for moderator review."
      );
      if (result) textarea.value = "";
    });
    card.append(comments, commentForm);
    return card;
  }));
}

function renderPolls(polls) {
  if (!Array.isArray(polls) || polls.length === 0) return;
  pollList.replaceChildren(...polls.map((poll) => {
    const card = document.createElement("article");
    card.className = "poll-card";
    card.append(
      createText("p", "poll-card__state", poll.is_open ? "Open poll" : "Poll closed"),
      createText("h3", "", poll.title),
      createText("p", "poll-card__description", poll.question)
    );
    if (poll.description) card.append(createText("p", "poll-card__description", poll.description));

    const form = document.createElement("form");
    const options = document.createElement("div");
    options.className = "poll-card__options";
    for (const option of poll.options) {
      const label = document.createElement("label");
      label.className = `poll-card__option${poll.my_vote === option.id ? " poll-card__option--selected" : ""}`;
      const input = document.createElement("input");
      input.type = "radio";
      input.name = "option_id";
      input.value = String(option.id);
      input.checked = poll.my_vote === option.id;
      input.disabled = !currentProfile || !poll.is_open || poll.my_vote !== null;
      input.required = true;
      const text = document.createElement("strong");
      text.textContent = option.label;
      const count = document.createElement("span");
      count.textContent = String(option.votes);
      label.append(input, text, count);
      options.append(label);
    }
    form.append(options);
    if (poll.is_open && currentProfile && poll.my_vote === null) {
      const button = document.createElement("button");
      button.className = "button button--gold";
      button.type = "submit";
      button.textContent = "Cast vote";
      form.append(button);
    }
    const status = createText(
      "p",
      "form-status",
      currentProfile ? "" : "Sign in to vote in this poll."
    );
    status.setAttribute("role", "status");
    form.append(status);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const selected = form.elements.namedItem("option_id");
      const optionId = Number(selected.value);
      const result = await submitForm(
        form,
        `api/community/polls/${encodeURIComponent(poll.id)}/votes/`,
        { option_id: optionId },
        () => "Your vote is recorded."
      );
      if (result) await loadPolls();
    });
    card.append(form);
    return card;
  }));
}

async function loadPolls() {
  try {
    const polls = await api.getSession("api/community/polls/");
    renderPolls(polls);
  } catch (error) {
    console.error("Could not load reader polls.", error);
    pollList.replaceChildren(createText("p", "community-empty", "Polls could not be loaded."));
  }
}

async function loadCharacterVotes() {
  try {
    const results = await api.getSession("api/community/character-votes/");
    if (!Array.isArray(results.characters)) throw new Error("Character vote data is invalid.");
    const form = document.querySelector("[data-character-vote-form]");
    const select = form.elements.namedItem("character_id");
    const options = results.characters.map((character) => {
      const option = document.createElement("option");
      option.value = character.id;
      option.textContent = `${character.name} — ${character.title}`;
      option.selected = results.my_vote === character.id;
      return option;
    });
    select.replaceChildren(createText("option", "", "Choose a character"), ...options);
    select.querySelector("option").value = "";
    characterVoteResults.replaceChildren(...results.characters.map((character) => {
      const item = document.createElement("li");
      item.append(
        createText("span", "", character.name),
        createText("strong", "", String(character.votes))
      );
      return item;
    }));
  } catch (error) {
    console.error("Could not load character voting.", error);
    characterVoteResults.replaceChildren(createText("li", "", "Character vote totals could not be loaded."));
  }
}

async function loadFeed() {
  try {
    const posts = await api.get("api/community/feed/");
    renderFeed(posts);
  } catch (error) {
    console.error("Could not load the moderated community feed.", error);
    communityFeed.replaceChildren(createText("p", "community-empty", "The community feed could not be loaded."));
  }
}

async function refreshAccount() {
  try {
    const result = await api.getSession("api/auth/me/");
    currentProfile = result.authenticated ? result.profile : null;
    authForms.hidden = Boolean(result.authenticated);
    profilePanel.hidden = !result.authenticated;
    if (currentProfile) {
      document.querySelector("[data-profile-greeting]").textContent = `Welcome, ${currentProfile.display_name}`;
      const profileForm = document.querySelector("[data-profile-form]");
      profileForm.elements.namedItem("display_name").value = currentProfile.display_name;
      profileForm.elements.namedItem("biography").value = currentProfile.biography;
      profileForm.elements.namedItem("is_public").checked = currentProfile.is_public;
    } else if (result.authenticated) {
      document.querySelector("[data-profile-greeting]").textContent =
        "Your reader profile needs administrator setup.";
    }
  } catch (error) {
    console.error("Could not check the reader session.", error);
    communityStatus.dataset.state = "error";
    communityStatus.textContent = "The account service could not be reached.";
  }
}

document.querySelectorAll("[data-community-controls]").forEach((fieldset) => {
  fieldset.disabled = !api?.isConfigured();
});

if (api?.isConfigured()) {
  communityStatus.textContent = "Submissions are moderated. Email is private and account verification is required.";
  refreshAccount().then(() => Promise.all([loadFeed(), loadPolls(), loadCharacterVotes()]));
  loadDirectory()
    .catch((error) => {
      console.error("Could not load the public reader directory.", error);
      readerDirectory.replaceChildren(createText("p", "community-empty", "The reader directory could not be loaded."));
    });
}

document.querySelector("[data-register-form]").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const result = await submitForm(
    form,
    "api/auth/register/",
    {
      username: form.elements.namedItem("username").value,
      email: form.elements.namedItem("email").value,
      password: form.elements.namedItem("password").value,
    },
    (result) => result.detail
  );
  if (result) form.reset();
});

document.querySelector("[data-resend-form]").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const result = await submitForm(
    form,
    "api/auth/resend-verification/",
    { email: form.elements.namedItem("email").value },
    (response) => response.detail
  );
  if (result) form.reset();
});

document.querySelector("[data-login-form]").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const result = await submitForm(
    form,
    "api/auth/login/",
    {
      username: form.elements.namedItem("username").value,
      password: form.elements.namedItem("password").value,
    },
    () => "Signed in."
  );
  if (result) {
    form.reset();
    await refreshAccount();
    await Promise.all([loadFeed(), loadPolls(), loadCharacterVotes()]);
  }
});

document.querySelector("[data-profile-form]").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const result = await submitForm(
    form,
    "api/auth/profile/",
    {
      display_name: form.elements.namedItem("display_name").value,
      biography: form.elements.namedItem("biography").value,
      is_public: form.elements.namedItem("is_public").checked,
    },
    () => "Profile saved."
  );
  if (result) {
    await refreshAccount();
    await Promise.all([loadDirectory(), loadFeed()]);
  }
});

document.querySelector("[data-sign-out]").addEventListener("click", async () => {
  try {
    await api.post("api/auth/logout/", {});
    currentProfile = null;
    await refreshAccount();
    await Promise.all([loadFeed(), loadPolls(), loadCharacterVotes()]);
  } catch (error) {
    console.error("Could not sign out.", error);
    communityStatus.dataset.state = "error";
    communityStatus.textContent = error.message || "Sign out could not be completed.";
  }
});

document.querySelector("[data-post-form]").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const result = await submitForm(
    form,
    "api/community/posts/",
    {
      kind: form.elements.namedItem("kind").value,
      title: form.elements.namedItem("title").value,
      body: form.elements.namedItem("body").value,
    },
    () => "Your post is held for moderator review."
  );
  if (result) form.reset();
});

document.querySelector("[data-character-vote-form]").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const result = await submitForm(
    form,
    "api/community/character-votes/new/",
    { character_id: form.elements.namedItem("character_id").value },
    () => "Your character vote is saved."
  );
  if (result) await loadCharacterVotes();
});
