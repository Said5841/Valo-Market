(() => {
  const state = {
    lang: "tr",
    view: "store",
    authUrl: "",
    authenticated: false,
    storeData: null,
    loadoutData: null,
    collectionData: null,
    staleTabs: { store: false, loadout: false, collection: false },
    collectionFilter: "ALL",
    collectionSearch: "",
    storeRemaining: 0,
    bundleRemaining: 0,
    accessoryRemaining: 0,
    timerId: null,
  };

  const t = (key) => {
    const dict = window.VM_I18N[state.lang] || window.VM_I18N.tr;
    return dict[key] || window.VM_I18N.en[key] || key;
  };

  const el = (id) => document.getElementById(id);

  function showToast(message) {
    const toast = el("toast");
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(toast._hideTimer);
    toast._hideTimer = setTimeout(() => toast.classList.remove("show"), 2600);
  }

  function setRefreshing(active) {
    const btn = el("btn-refresh");
    const icon = el("refresh-icon");
    btn.disabled = active;
    icon.classList.toggle("spinning", active);
  }

  function formatDuration(totalSeconds) {
    const sec = Math.max(0, Math.floor(Number(totalSeconds) || 0));
    const d = Math.floor(sec / 86400);
    const h = Math.floor((sec % 86400) / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = sec % 60;
    const pad = (n) => String(n).padStart(2, "0");
    return d > 0 ? `${d}d ${pad(h)}:${pad(m)}:${pad(s)}` : `${pad(h)}:${pad(m)}:${pad(s)}`;
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function fmtNum(n) {
    if (n === null || n === undefined) return "—";
    return Number(n).toLocaleString(state.lang === "tr" ? "tr-TR" : "en-US");
  }

  function applyTranslations() {
    document.documentElement.lang = state.lang;
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      node.textContent = t(node.getAttribute("data-i18n"));
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
      node.placeholder = t(node.getAttribute("data-i18n-placeholder"));
    });
    document.querySelectorAll(".lang-pill").forEach((pill) => {
      pill.classList.toggle("active", pill.getAttribute("data-lang") === state.lang);
    });
    updateSessionIndicator();
    if (state.storeData) renderStoreViews();
    if (state.loadoutData) renderLoadout();
    if (state.collectionData) renderCollection();
  }

  function updateSessionIndicator() {
    el("status-dot").classList.toggle("online", state.authenticated);
    el("session-label").textContent = state.authenticated
      ? t("session_connected")
      : t("session_disconnected");
  }

  function showAuthScreen(show) {
    el("auth-screen").classList.toggle("hidden", !show);
    el("app-shell").classList.toggle("hidden", show);
  }

  function showError(res) {
    const banner = el("error-banner");
    const reloginBtn = el("btn-error-relogin");
    if (!res) {
      banner.classList.add("hidden");
      return;
    }
    let msg = res.message || t("error_generic");
    if (res.code === "AUTH_EXPIRED") msg = t("error_auth_expired");
    if (res.code === "NO_PROFILE") msg = t("error_no_profile");
    el("error-text").textContent = msg;
    reloginBtn.classList.toggle("hidden", res.code !== "AUTH_EXPIRED");
    banner.classList.remove("hidden");
  }

  function renderSkeletons(targetId, count = 4) {
    const container = el(targetId);
    container.innerHTML = Array.from({ length: count })
      .map(() => '<div class="skeleton"></div>')
      .join("");
  }

  function startTimers() {
    if (state.timerId) clearInterval(state.timerId);
    state.timerId = setInterval(() => {
      if (state.storeRemaining > 0) state.storeRemaining -= 1;
      if (state.bundleRemaining > 0) state.bundleRemaining -= 1;
      if (state.accessoryRemaining > 0) state.accessoryRemaining -= 1;
      el("store-timer").textContent = state.storeData ? formatDuration(state.storeRemaining) : "—";
      el("accessory-timer").textContent = state.storeData ? formatDuration(state.accessoryRemaining) : "—";
      const bundleTimer = el("bundle-timer");
      if (bundleTimer) bundleTimer.textContent = formatDuration(state.bundleRemaining);
    }, 1000);
  }

  function renderStoreViews() {
    const data = state.storeData;
    if (!data) return;

    if (data.player_name) el("topbar-player").textContent = data.player_name;
    const shardEl = el("topbar-shard");
    shardEl.textContent = (data.shard || "EU").toUpperCase();
    shardEl.classList.remove("hidden");
    if (data.wallet) {
      el("wallet-vp").textContent = fmtNum(data.wallet.vp);
      el("wallet-rp").textContent = fmtNum(data.wallet.radianite);
      el("wallet-kc").textContent = fmtNum(data.wallet.kingdom_credits);
    }

    el("store-timer").textContent = formatDuration(state.storeRemaining);
    el("accessory-timer").textContent = formatDuration(state.accessoryRemaining);

    const bundleContainer = el("bundle-container");
    if (data.bundle) {
      bundleContainer.innerHTML = `
        <div class="bundle-hero">
          ${data.bundle.icon_url ? `<img src="${escapeHtml(data.bundle.icon_url)}" alt="">` : ""}
          <div class="bundle-hero-overlay">
            <div>
              <div class="bundle-kicker">${escapeHtml(t("bundle_label"))}</div>
              <div class="bundle-title">${escapeHtml(data.bundle.name)}</div>
            </div>
            <div class="bundle-meta">
              <div class="price-tag">${fmtNum(data.bundle.price)} <span class="unit">VP</span></div>
              <div style="font-size:12px;color:#8b95a7;margin-top:2px;">
                <span id="bundle-timer">${formatDuration(state.bundleRemaining)}</span>
              </div>
            </div>
          </div>
        </div>`;
    } else {
      bundleContainer.innerHTML = "";
    }

    el("store-grid").innerHTML = (data.items || [])
      .map(
        (item) => `
        <article class="skin-card">
          <div class="skin-img-wrap">
            ${item.icon_url ? `<img src="${escapeHtml(item.icon_url)}" alt="">` : ""}
          </div>
          <div>
            <div class="skin-name">${escapeHtml(item.name)}</div>
            <div class="skin-price-row">
              <span class="price-tag">${fmtNum(item.price)} <span class="unit">VP</span></span>
            </div>
          </div>
        </article>`
      )
      .join("");

    const nmContainer = el("night-market-container");
    if (data.night_market && data.night_market.length > 0) {
      nmContainer.innerHTML = `<div class="store-grid">${data.night_market
        .map(
          (item) => `
          <article class="skin-card">
            <span class="discount-badge">-${escapeHtml(item.discount_percent)}%</span>
            <div class="skin-img-wrap">
              ${item.icon_url ? `<img src="${escapeHtml(item.icon_url)}" alt="">` : ""}
            </div>
            <div>
              <div class="skin-name">${escapeHtml(item.name)}</div>
              <div class="skin-price-row">
                <span class="price-tag">${fmtNum(item.discounted_price)} <span class="unit">VP</span></span>
                <span class="orig-price">${fmtNum(item.original_price)} VP</span>
              </div>
            </div>
          </article>`
        )
        .join("")}</div>`;
    } else {
      nmContainer.innerHTML = `
        <div class="empty-state">
          <h3>${escapeHtml(t("night_market_inactive"))}</h3>
          <p>${escapeHtml(t("night_market_inactive_desc"))}</p>
        </div>`;
    }

    const accContainer = el("accessory-container");
    if (data.accessory_store && data.accessory_store.length > 0) {
      accContainer.innerHTML = `<div class="store-grid">${data.accessory_store
        .map(
          (item) => `
          <article class="skin-card">
            <div class="skin-type">${escapeHtml(item.item_type_name)}</div>
            <div class="skin-img-wrap">
              ${item.icon_url
                ? `<img src="${escapeHtml(item.icon_url)}" alt="">`
                : `<div class="title-preview">${escapeHtml(item.name)}</div>`}
            </div>
            <div>
              <div class="skin-name">${escapeHtml(item.name)}</div>
              <div class="skin-price-row">
                <span class="price-tag kc">${fmtNum(item.price)} <span class="unit">KC</span></span>
              </div>
            </div>
          </article>`
        )
        .join("")}</div>`;
    } else {
      accContainer.innerHTML = `
        <div class="empty-state">
          <p>${escapeHtml(t("accessories_empty"))}</p>
        </div>`;
    }
  }

  function renderLoadout() {
    const data = state.loadoutData;
    const container = el("loadout-container");
    if (!data) return;

    el("topbar-player").textContent = data.player_name || el("topbar-player").textContent;
    const gunsHtml = (data.guns || [])
      .map(
        (g) => `
        <article class="gun-card">
          <div class="gun-card-top"><span>${escapeHtml(g.weapon_name)}</span></div>
          ${g.icon_url ? `<img src="${escapeHtml(g.icon_url)}" alt="">` : ""}
          <div class="gun-skin-name">${escapeHtml(g.skin_name)}</div>
          ${g.charm_name ? `<div class="gun-charm">${escapeHtml(t("label_charm"))}: ${escapeHtml(g.charm_name)}</div>` : ""}
        </article>`
      )
      .join("");

    container.innerHTML = `
      <div class="profile-banner">
        ${data.player_card_image ? `<img class="profile-card-img" src="${escapeHtml(data.player_card_image)}" alt="">` : ""}
        <div>
          <h3>${escapeHtml(data.player_name)}</h3>
          ${data.player_title ? `<div style="color:#8b95a7;font-size:12.5px;">${escapeHtml(data.player_title)}</div>` : ""}
          <div class="profile-stats">
            <span class="stat-chip">${escapeHtml(t("label_level"))}<strong>${fmtNum(data.account_level)}</strong></span>
            <span class="stat-chip">${escapeHtml(t("label_owned_skins"))}<strong>${fmtNum(data.total_owned_skins)}</strong></span>
            <span class="stat-chip">${escapeHtml((data.shard || "EU").toUpperCase())}</span>
          </div>
        </div>
      </div>
      <div class="loadout-grid">${gunsHtml}</div>`;
  }

  function renderCollection() {
    const data = state.collectionData;
    const container = el("collection-container");
    const filtersEl = el("collection-filters");
    if (!data) return;

    const weapons = data.weapons || [];
    filtersEl.innerHTML = [
      `<button class="filter-pill ${state.collectionFilter === "ALL" ? "active" : ""}" data-weapon="ALL" type="button">${escapeHtml(t("filter_all"))} (${fmtNum(data.total_skins)})</button>`,
      ...weapons.map(
        (w) => `<button class="filter-pill ${state.collectionFilter === w.weapon ? "active" : ""}" data-weapon="${escapeHtml(w.weapon)}" type="button">${escapeHtml(w.weapon)}</button>`
      ),
    ].join("");

    filtersEl.querySelectorAll(".filter-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.collectionFilter = btn.getAttribute("data-weapon");
        renderCollection();
      });
    });

    const query = state.collectionSearch.trim().toLowerCase();
    const groupsHtml = weapons
      .filter((w) => state.collectionFilter === "ALL" || w.weapon === state.collectionFilter)
      .map((w) => {
        const matched = w.skins.filter(
          (s) => !query || s.toLowerCase().includes(query) || w.weapon.toLowerCase().includes(query)
        );
        if (matched.length === 0) return "";
        return `
          <div class="collection-group">
            <div class="collection-group-header">
              <span>${escapeHtml(w.weapon)}</span>
              <span>${matched.length}</span>
            </div>
            <div class="skin-chips">
              ${matched.map((s) => `<span class="skin-chip">${escapeHtml(s)}</span>`).join("")}
            </div>
          </div>`;
      })
      .filter(Boolean)
      .join("");

    container.innerHTML = groupsHtml || `<div class="empty-state"><p>${escapeHtml(t("collection_empty"))}</p></div>`;
  }

  async function loadStore(force = false, silent = false) {
    if (state.storeData && !force && !state.staleTabs.store) return;
    showError(null);
    if (!silent && !state.storeData) {
      renderSkeletons("store-grid", 4);
      el("bundle-container").innerHTML = "";
    }
    const showSpin = force || !state.storeData;
    if (showSpin) setRefreshing(true);
    try {
      const res = await window.pywebview.api.get_store_data(force);
      if (!res.ok) {
        if (!state.storeData) el("store-grid").innerHTML = "";
        showError(res);
        return;
      }
      state.storeData = res.data;
      state.staleTabs.store = false;
      if (force || !state.storeRemaining) {
        state.storeRemaining = res.data.remaining_seconds || 0;
        state.bundleRemaining = res.data.bundle ? res.data.bundle.remaining_seconds || 0 : 0;
        state.accessoryRemaining = res.data.accessory_remaining_seconds || 0;
      }
      renderStoreViews();
    } finally {
      if (showSpin) setRefreshing(false);
    }
  }

  async function loadLoadout(force = false, silent = false) {
    if (state.loadoutData && !force && !state.staleTabs.loadout) return;
    showError(null);
    if (!silent && !state.loadoutData) {
      el("loadout-container").innerHTML = `<div class="empty-state"><p>${escapeHtml(t("loading"))}</p></div>`;
    }
    const showSpin = force || !state.loadoutData;
    if (showSpin) setRefreshing(true);
    try {
      const res = await window.pywebview.api.get_loadout_data(force);
      if (!res.ok) {
        if (!state.loadoutData) el("loadout-container").innerHTML = "";
        showError(res);
        return;
      }
      state.loadoutData = res.data;
      state.staleTabs.loadout = false;
      renderLoadout();
    } finally {
      if (showSpin) setRefreshing(false);
    }
  }

  async function loadCollection(force = false, silent = false) {
    if (state.collectionData && !force && !state.staleTabs.collection) return;
    showError(null);
    if (!silent && !state.collectionData) {
      el("collection-container").innerHTML = `<div class="empty-state"><p>${escapeHtml(t("loading"))}</p></div>`;
    }
    const showSpin = force || !state.collectionData;
    if (showSpin) setRefreshing(true);
    try {
      const res = await window.pywebview.api.get_collection_data(force);
      if (!res.ok) {
        if (!state.collectionData) el("collection-container").innerHTML = "";
        showError(res);
        return;
      }
      state.collectionData = res.data;
      state.staleTabs.collection = false;
      renderCollection();
    } finally {
      if (showSpin) setRefreshing(false);
    }
  }

  function switchView(viewName) {
    state.view = viewName;
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-view") === viewName);
    });
    document.querySelectorAll(".view").forEach((section) => {
      section.classList.toggle("hidden", section.id !== `view-${viewName}`);
    });
    if (viewName === "store" || viewName === "night-market" || viewName === "accessories") {
      loadStore(false, true);
    } else if (viewName === "loadout") {
      loadLoadout(false, false);
    } else if (viewName === "collection") {
      loadCollection(false, false);
    }
  }

  async function changeLanguage(lang) {
    if (!lang || lang === state.lang) return;
    const res = await window.pywebview.api.set_language(lang);
    if (!res.ok) return;
    state.lang = res.language;
    // Instant UI update without wiping existing screen data or showing skeletons
    applyTranslations();
    state.staleTabs = { store: true, loadout: true, collection: true };
    if (!state.authenticated) return;

    // Only re-localize the currently visible tab (uses backend per-language cache / local catalog)
    if (state.view === "loadout") {
      await loadLoadout(false, true);
    } else if (state.view === "collection") {
      await loadCollection(false, true);
    } else {
      await loadStore(false, true);
    }
  }

  async function submitRedirectUrl(rawUrl) {
    const url = String(rawUrl || "").trim();
    if (!url) {
      showToast(t("clipboard_empty"));
      return;
    }
    const res = await window.pywebview.api.submit_redirect_url(url);
    if (!res.ok) {
      showToast(res.message || t("error_generic"));
      return;
    }
    el("manual-url-input").value = "";
    await window.__onRiotLoginSuccess();
  }

  window.__onRiotLoginSuccess = async () => {
    state.authenticated = true;
    state.storeData = null;
    state.loadoutData = null;
    state.collectionData = null;
    state.staleTabs = { store: true, loadout: true, collection: true };
    updateSessionIndicator();
    showAuthScreen(false);
    showToast(t("auth_success"));
    await loadStore(true, false);
  };

  window.__onRiotLoginError = (message) => {
    showToast(message || t("error_generic"));
  };

  function bindEvents() {
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.addEventListener("click", () => switchView(btn.getAttribute("data-view")));
    });

    document.querySelectorAll(".lang-pill").forEach((pill) => {
      pill.addEventListener("click", () => changeLanguage(pill.getAttribute("data-lang")));
    });

    el("btn-refresh").addEventListener("click", () => {
      if (state.view === "loadout") loadLoadout(true, false);
      else if (state.view === "collection") loadCollection(true, false);
      else loadStore(true, false);
    });

    el("btn-login-riot").addEventListener("click", async () => {
      showToast(t("auth_opening"));
      const res = await window.pywebview.api.open_riot_login();
      if (!res.ok) showToast(res.message || t("error_generic"));
    });

    el("btn-error-relogin").addEventListener("click", async () => {
      showToast(t("auth_opening"));
      const res = await window.pywebview.api.open_riot_login();
      if (!res.ok) showToast(res.message || t("error_generic"));
    });

    el("btn-open-auth-browser").addEventListener("click", () => {
      if (state.authUrl) window.pywebview.api.open_external_url(state.authUrl);
    });

    el("btn-submit-manual-url").addEventListener("click", () => {
      submitRedirectUrl(el("manual-url-input").value);
    });

    el("btn-paste-connect").addEventListener("click", async () => {
      let clipText = "";
      try {
        if (navigator.clipboard && navigator.clipboard.readText) {
          clipText = await navigator.clipboard.readText();
        }
      } catch {
        clipText = "";
      }
      if (!clipText) {
        const clipRes = await window.pywebview.api.read_clipboard_text();
        if (clipRes && clipRes.ok) clipText = clipRes.text || "";
      }
      clipText = String(clipText || "").trim();
      if (!clipText || !clipText.includes("access_token=")) {
        showToast(t("clipboard_empty"));
        return;
      }
      el("manual-url-input").value = clipText;
      await submitRedirectUrl(clipText);
    });

    el("btn-logout").addEventListener("click", async () => {
      await window.pywebview.api.logout();
      state.authenticated = false;
      state.storeData = null;
      state.loadoutData = null;
      state.collectionData = null;
      state.staleTabs = { store: false, loadout: false, collection: false };
      el("topbar-player").textContent = "—";
      el("topbar-shard").classList.add("hidden");
      el("wallet-vp").textContent = "—";
      el("wallet-rp").textContent = "—";
      el("wallet-kc").textContent = "—";
      updateSessionIndicator();
      showAuthScreen(true);
      showToast(t("logged_out"));
    });

    el("btn-open-data-dir").addEventListener("click", () => {
      window.pywebview.api.open_data_folder();
    });

    el("btn-open-github").addEventListener("click", () => {
      window.pywebview.api.open_external_url("https://github.com/Said5841/Valo-Market");
    });

    el("collection-search").addEventListener("input", (event) => {
      state.collectionSearch = event.target.value;
      renderCollection();
    });
  }

  async function init() {
    bindEvents();
    startTimers();
    const res = await window.pywebview.api.get_initial_state();
    state.lang = res.language || "tr";
    state.authenticated = Boolean(res.authenticated);
    state.authUrl = res.auth_url || "";
    el("about-version").textContent = res.version || "1.1.2";
    el("about-data-dir").textContent = res.data_dir || "—";
    applyTranslations();

    if (state.authenticated) {
      showAuthScreen(false);
      await loadStore(true, false);
    } else {
      showAuthScreen(true);
    }
  }

  if (window.pywebview && window.pywebview.api) {
    init();
  } else {
    window.addEventListener("pywebviewready", init, { once: true });
  }
})();
