import { LitElement, css, html, svg } from "lit";

const pages = [
  { name: "Overview", icon: "home", group: "HOME" },
  { name: "Setup", icon: "sliders", group: "CONFIGURE" },
  { name: "Registry", icon: "registry", group: "REVIEW" },
  { name: "Apps", icon: "apps", group: "REVIEW" },
  { name: "Services", icon: "services", group: "REVIEW" },
  { name: "Startup", icon: "startup", group: "REVIEW" },
  { name: "Cleanup", icon: "cleanup", group: "REVIEW" },
  { name: "Registry backups", icon: "backup", group: "RECOVERY" },
  { name: "Audit log", icon: "audit", group: "RECOVERY" },
  { name: "About", icon: "about", group: "HELP" },
];

const pageDescriptions = {
  Overview: "Review saved choices, planned changes, and recovery options.",
  Setup: "Choose what to preserve, then review suggested changes.",
  Registry: "Review human-readable registry changes and their technical values.",
  Apps: "Decide which installed apps to keep, protect, or remove.",
  Services: "Inspect installed Windows services without changing them.",
  Startup: "Review startup entries and reversible startup changes.",
  Cleanup: "Review and run safe Windows-owned cleanup categories.",
  "Registry backups": "Restore, export, or import registry backups.",
  "Audit log": "Review commands executed and changes recorded locally.",
  About: "Learn about the desktop application and its safety model.",
};

function icon(name) {
  const paths = {
    home: svg`<path d="m3 11 9-7 9 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-6h4v6"/>`,
    sliders: svg`<path d="M6 3v18M12 3v18M18 3v18"/><circle cx="6" cy="8" r="2"/><circle cx="12" cy="15" r="2"/><circle cx="18" cy="7" r="2"/>`,
    registry: svg`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M10 9v12M10 14h10"/>`,
    apps: svg`<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>`,
    services: svg`<circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3"/>`,
    startup: svg`<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4Z"/>`,
    cleanup: svg`<path d="m5 20 7-7"/><path d="m10 11 7-7 4 4-7 7Z"/><path d="m15 6 4 4"/>`,
    files: svg`<path d="M4 7h6l2 2h8v11H4Z"/><path d="M4 7V4h7l2 3"/>`,
    windows: svg`<rect x="3" y="4" width="18" height="15" rx="2"/><path d="M12 4v15M3 11h18"/><path d="M7 7h2M15 14h2"/>`,
    trash: svg`<path d="M5 7h14M8 4h8l1 3M7 7l1 14h8l1-14"/><path d="M10 10v7M14 10v7"/>`,
    sync: svg`<path d="M5 8a8 8 0 0 1 14-1"/><path d="m16 3 3 4-5 1M19 16A8 8 0 0 1 5 17"/><path d="m8 21-3-4 5-1"/>`,
    crash: svg`<path d="M6 3h9l4 4v14H6Z"/><path d="M15 3v5h4M9 11l6 6M15 11l-6 6"/>`,
    check: svg`<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 6-7"/>`,
    warning: svg`<path d="m12 3 10 18H2Z"/><path d="M12 9v5M12 18h.01"/>`,
    error: svg`<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>`,
    skipped: svg`<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>`,
    backup: svg`<path d="M4 8a8 8 0 1 1 1 9"/><path d="M4 4v5h5"/><path d="M12 8v5l3 2"/>`,
    audit: svg`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m7 8 1 1 2-3M12 8h5M7 14l1 1 2-3M12 14h5M7 19h10"/>`,
    about: svg`<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><circle cx="12" cy="7" r=".8" fill="currentColor"/>`,
  };
  return svg`<svg viewBox="0 0 24 24" aria-hidden="true">${paths[name] || paths.about}</svg>`;
}

class WindowsTweaksApp extends LitElement {
  static properties = {
    page: { type: String },
    data: { type: Object },
    loading: { type: Boolean },
    error: { type: String },
    selected: { type: Object },
    palette: { type: Object },
    status: { type: String },
    updateInfo: { type: Object },
  };

  static styles = css`
    :host {
      --bg: #f5f7fa;
      --surface: #fff;
      --surface-soft: #edf1f6;
      --surface-high: #e4e9f0;
      --text: #202124;
      --muted: #68707d;
      --primary: #0b57d0;
      --primary-hover: #0849af;
      --primary-soft: #dce8ff;
      --danger: #b3261e;
      display: block;
      color: var(--text);
      min-height: 100vh;
      background: var(--bg);
      font-family: Inter, "Segoe UI Variable", "Segoe UI", sans-serif;
      font-size: 14px;
      letter-spacing: .005em;
    }
    * { box-sizing: border-box; }
    button, input, select { font: inherit; }
    .shell {
      display: grid; grid-template-columns: 248px minmax(0, 1fr);
      height: 100vh; overflow: hidden;
    }
    aside {
      display: flex; flex-direction: column; padding: 22px 20px 18px;
      background: rgba(255, 255, 255, .96); border-right: 1px solid #e4e8ee;
      overflow-y: auto;
    }
    .brand-icon {
      display: block; width: 74px; height: 74px; object-fit: contain;
      margin: 0 auto 8px;
      filter: drop-shadow(0 3px 5px rgba(3, 60, 125, .12));
    }
    .brand {
      font-size: 15px; font-weight: 750; margin: 0 10px 6px;
      text-align: center;
    }
    .preview {
      align-self: center; margin: 0 10px 18px; padding: 5px 9px;
      color: var(--primary); background: var(--primary-soft); border-radius: 6px;
      font-size: 11px; font-weight: 700; letter-spacing: .05em;
    }
    .nav-group { margin: 8px 10px 4px; color: #78818e; font-size: 10px; letter-spacing: .08em; }
    nav button {
      width: 100%; display: flex; align-items: center; gap: 11px;
      border: 0; border-radius: 8px; padding: 9px 12px; margin: 2px 0;
      color: var(--text); background: transparent; cursor: pointer; text-align: left;
      transition: background .16s ease, color .16s ease, box-shadow .16s ease, transform .16s ease;
    }
    nav button:hover {
      background: var(--surface-high);
      box-shadow: 0 2px 7px rgba(27, 39, 57, .08);
      transform: translateY(-1px);
    }
    nav button.active { color: var(--primary); background: var(--primary-soft); }
    nav svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    main {
      min-width: 0; min-height: 0; height: 100vh; overflow: hidden;
      padding: 32px 32px 24px; display: flex; flex-direction: column;
    }
    header { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; }
    h1 { margin: 0; font-size: 28px; letter-spacing: -.025em; }
    .description, .lede { color: var(--muted); line-height: 1.55; }
    .description { margin-top: 6px; }
    .status {
      margin: 22px 0 0; padding: 12px 15px; border-radius: 8px;
      background: var(--surface-soft); min-height: 44px; display: flex; align-items: center;
    }
    .status.error { color: var(--danger); background: #fce8e6; }
    .section { margin-top: 28px; min-height: 0; flex: 1; overflow: auto; }
    .section h2 { margin: 0 0 8px; font-size: 18px; }
    .lede { margin: 0 0 20px; }
    .toolbar { display: flex; gap: 8px; align-items: center; margin-bottom: 14px; }
    .spacer { flex: 1; }
    button.action {
      min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px;
      padding: 8px 14px; font-weight: 600; cursor: pointer;
      color: #344054; background: var(--surface);
      box-shadow: 0 1px 2px rgba(27, 39, 57, .05);
      transition:
        box-shadow .16s ease, transform .16s ease, background .16s ease,
        border-color .16s ease, color .16s ease;
    }
    button.action.primary {
      color: #fff; background: var(--primary); border-color: var(--primary);
      box-shadow: 0 2px 5px rgba(11, 87, 208, .2);
    }
    button.action:hover:not(:disabled) {
      color: var(--text); border-color: #aeb9c8; background: #f8faff;
      transform: translateY(-1px); box-shadow: 0 5px 13px rgba(27, 39, 57, .12);
    }
    button.action.primary:hover:not(:disabled) {
      color: #fff; background: var(--primary-hover); border-color: var(--primary-hover);
      box-shadow: 0 6px 16px rgba(11, 87, 208, .24);
    }
    button.action:active:not(:disabled) {
      transform: translateY(0); box-shadow: 0 2px 4px rgba(27, 39, 57, .1);
    }
    button.action:focus-visible {
      outline: 3px solid rgba(11, 87, 208, .24);
      outline-offset: 2px;
    }
    button.action:disabled {
      color: #929aa7; background: #e9edf3; border-color: #e1e6ed;
      cursor: default; box-shadow: none; transform: none;
    }
    .overview-grid, .cleanup-grid, .app-grid { display: grid; gap: 16px; }
    .overview-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .cleanup-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .app-grid { grid-template-columns: 1fr; }
    .card {
      background: var(--surface); border-radius: 12px; padding: 20px;
      box-shadow: 0 1px 0 rgba(24, 34, 48, .05);
      transition: box-shadow .18s ease, transform .18s ease;
    }
    .card:hover { box-shadow: 0 7px 20px rgba(24, 34, 48, .08); transform: translateY(-1px); }
    .card h3 { margin: 0 0 7px; font-size: 15px; }
    .card p { margin: 0; color: var(--muted); line-height: 1.5; }
    .card button { margin-top: 16px; }
    .cleanup-card { padding: 15px; display: flex; flex-direction: column; min-height: 190px; }
    .cleanup-card {
      position: relative; height: 190px; min-height: 190px; overflow: visible;
    }
    .cleanup-card.unavailable { background: var(--surface-soft); color: var(--muted); box-shadow: none; }
    .cleanup-card .icon { width: 28px; height: 28px; color: var(--primary); margin-bottom: 9px; }
    .cleanup-card .icon svg { width: 28px; height: 28px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    .cleanup-card.unavailable .icon { color: var(--muted); }
    .cleanup-card .details { margin-top: 9px; color: var(--muted); font-size: 12px; }
    .cleanup-card h3 { min-height: 36px; line-height: 1.3; }
    .cleanup-card button { margin-top: auto; align-self: flex-end; }
    .cleanup-info {
      position: absolute; top: 13px; right: 13px; width: 20px; height: 20px;
      display: grid; place-items: center; border-radius: 50%; border: 1px solid #cfd7e3;
      color: var(--muted); background: var(--surface); font-size: 11px; font-weight: 700;
      cursor: help;
    }
    .cleanup-info .tooltip {
      position: absolute; right: 0; bottom: calc(100% + 8px); z-index: 4;
      width: 210px; padding: 9px 10px; border-radius: 8px;
      color: #fff; background: #243247; box-shadow: 0 8px 22px rgba(24, 34, 48, .2);
      font-size: 11px; font-weight: 450; line-height: 1.45;
      opacity: 0; transform: translateY(4px); pointer-events: none;
      transition: opacity .14s ease, transform .14s ease;
    }
    .cleanup-info:hover .tooltip, .cleanup-info:focus-visible .tooltip {
      opacity: 1; transform: translateY(0);
    }
    .service-controls { display: flex; align-items: center; gap: 8px; margin-bottom: 14px; }
    .service-controls input, .service-controls select {
      min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px;
      padding: 7px 10px; color: var(--text); background: var(--surface);
    }
    .service-controls input { min-width: 260px; }
    .registry-table { table-layout: fixed; }
    .registry-table th:nth-child(1), .registry-table td:nth-child(1) { width: 56px; text-align: center; }
    .registry-table th:nth-child(2), .registry-table td:nth-child(2) { width: 21%; }
    .registry-table th:nth-child(3), .registry-table td:nth-child(3) { width: 17%; }
    .registry-table th:nth-child(4), .registry-table td:nth-child(4) { width: 17%; }
    .registry-table th:nth-child(5), .registry-table td:nth-child(5) { width: 28%; }
    .registry-table th:nth-child(6), .registry-table td:nth-child(6) { width: 72px; text-align: center; }
    .registry-table td, .registry-table th {
      overflow: hidden; text-overflow: ellipsis;
    }
    .registry-table select { display: block; max-width: 180px; margin-top: 6px; }
    .state-mark {
      width: 22px; height: 22px; display: inline-flex; align-items: center;
      justify-content: center; color: var(--muted); border-radius: 50%;
    }
    .state-mark svg {
      width: 19px; height: 19px; fill: none; stroke: currentColor;
      stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round;
    }
    .state-mark.good { color: #137333; background: #e9f7ef; }
    .state-mark.attention { color: #9a6700; background: #fff4ce; }
    .state-mark.failed { color: var(--danger); background: #fce8e6; }
    .loader {
      display: flex; align-items: center; gap: 10px; color: var(--muted);
      min-height: 120px;
    }
    .loader::before {
      content: ""; width: 20px; height: 20px; border-radius: 50%;
      border: 2px solid #d7e0eb; border-top-color: var(--primary);
      animation: spin .8s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    .update-button {
      color: #6b4f00; background: #fef3d0; border-color: #efd99b;
    }
    table { width: 100%; border-collapse: separate; border-spacing: 0; overflow: hidden; border-radius: 10px; background: var(--surface); }
    th { padding: 10px 12px; text-align: left; color: var(--muted); background: var(--surface-soft); font-size: 12px; font-weight: 650; }
    td { padding: 10px 12px; border-top: 1px solid #edf0f4; vertical-align: top; font-size: 13px; }
    tbody tr:hover { background: #f8faff; }
    tbody tr.selected { background: #eef4ff; }
    input[type="checkbox"], select { accent-color: var(--primary); }
    select {
      max-width: 180px; border: 1px solid #d8dee8; border-radius: 6px;
      padding: 6px 8px; color: var(--text); background: var(--surface);
    }
    .muted { color: var(--muted); }
    .chip { display: inline-block; border-radius: 999px; padding: 3px 8px; background: var(--surface-soft); color: var(--muted); font-size: 11px; font-weight: 650; }
    .setup-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    label.preference { display: flex; align-items: center; gap: 10px; padding: 14px; border-radius: 10px; background: var(--surface-soft); }
    label.preference span { flex: 1; }
    label.preference input { accent-color: var(--primary); width: 18px; height: 18px; }
    .palette-layer { position: fixed; inset: 0; z-index: 20; display: flex; justify-content: center; align-items: flex-start; padding-top: 64px; background: rgba(32, 33, 36, .04); }
    .palette {
      width: min(760px, calc(100vw - 80px)); max-height: calc(100vh - 130px);
      display: flex; flex-direction: column; padding: 20px; background: var(--surface);
      border-radius: 14px; box-shadow: 0 22px 65px rgba(24, 34, 48, .25), 0 3px 12px rgba(24, 34, 48, .12);
    }
    .palette header { align-items: center; }
    .palette h2 { margin: 0; font-size: 17px; }
    .palette-content { margin: 14px 0; max-height: 45vh; overflow: auto; color: var(--muted); white-space: pre-wrap; line-height: 1.55; font-family: "Cascadia Code", Consolas, monospace; font-size: 12px; }
    .palette .actions { display: flex; gap: 8px; justify-content: flex-end; }
    kbd { color: var(--muted); background: var(--surface-soft); border-radius: 4px; padding: 3px 6px; font-size: 11px; }
    @media (max-width: 1050px) {
      .cleanup-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    }
    @media (max-width: 820px) {
      .shell { grid-template-columns: 210px minmax(0, 1fr); }
      main { padding: 24px 20px; }
      .cleanup-grid, .overview-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
  `;

  constructor() {
    super();
    this.page = "Overview";
    this.data = null;
    this.loading = true;
    this.error = "";
    this.status = "";
    this.selected = new Set();
    this.bulkOption = "";
    this.serviceQuery = "";
    this.serviceState = "";
    this.registryQuery = "";
    this.registryStatus = "";
    this.updateInfo = null;
    this.palette = null;
    this.handleKey = (event) => {
      if (!this.palette) return;
      if (event.key === "Escape") this.cancelPalette();
      if (event.key === "Enter") this.confirmPalette();
    };
  }

  connectedCallback() {
    super.connectedCallback();
    window.addEventListener("keydown", this.handleKey);
    if (window.pywebview?.api) this.load(this.page);
    else window.addEventListener("pywebviewready", () => this.load(this.page), { once: true });
    const check = () => {
      if (window.pywebview?.api) this.checkForUpdates();
      else window.addEventListener("pywebviewready", () => this.checkForUpdates(), { once: true });
    };
    check();
  }

  disconnectedCallback() {
    window.removeEventListener("keydown", this.handleKey);
    super.disconnectedCallback();
  }

  async load(page) {
    this.page = page;
    this.loading = true;
    this.error = "";
    this.status = `Loading ${page}...`;
    this.selected = new Set();
    this.bulkOption = "";
    try {
      this.data = await window.pywebview.api.load_page(page);
      this.status = `Loaded ${page}.`;
    } catch (error) {
      this.error = String(error);
      this.status = `${page} failed.`;
    } finally {
      this.loading = false;
    }
  }

  async perform(action, payload = {}) {
    const selected = new Set(this.selected);
    const preserveSelection = action === "registry_selection"
      || action === "set_registry_values";
    try {
      this.loading = true;
      this.error = "";
      const result = await window.pywebview.api.perform(action, payload);
      this.status = result.message || "Operation complete.";
      await this.load(this.page);
      if (preserveSelection) this.selected = selected;
      return result;
    } catch (error) {
      this.error = String(error);
      this.status = "Operation failed.";
      return null;
    } finally {
      this.loading = false;
    }
  }

  async checkForUpdates() {
    try {
      const result = await window.pywebview.api.update_notice();
      this.updateInfo = result?.revisions_differ ? result : null;
    } catch (_error) {
      this.updateInfo = null;
    }
  }

  openPalette(title, text, action = null, payload = {}) {
    this.palette = { title, text, action, payload };
  }

  cancelPalette() {
    this.palette = null;
  }

  async confirmPalette() {
    if (!this.palette) return;
    const { action, payload } = this.palette;
    this.palette = null;
    if (!action) return;
    await this.perform(action, payload);
  }

  renderNavigation() {
    let lastGroup = "";
    return html`<nav>${pages.map((page) => {
      const heading = page.group !== lastGroup ? html`<div class="nav-group">${page.group}</div>` : "";
      lastGroup = page.group;
      return html`
        ${heading}
        <button
          class=${this.page === page.name ? "active" : ""}
          aria-current=${this.page === page.name ? "page" : "false"}
          @click=${() => this.load(page.name)}
        >${icon(page.icon)}<span>${page.name}</span></button>
      `;
    })}</nav>`;
  }

  renderOverview() {
    const cards = [
      ["Setup", this.data?.setup_saved ? "Choices saved" : "Setup required", "Protect the features you use and choose optional app removals."],
      ["Registry", `${this.data?.selected_tweaks || 0} tweaks selected`, "Compare current values with configured changes."],
      ["Apps", `${this.data?.selected_apps || 0} apps selected`, "Keep, protect, or mark removable apps for review."],
      ["Registry backups", `${this.data?.backups || 0} complete`, "Inspect recovery points and restore when needed."],
    ];
    return html`<div class="overview-grid">${cards.map(([page, summary, text]) => html`
      <article class="card"><h3>${page}</h3><p class="muted">${summary}</p><p>${text}</p>
        <button class="action" @click=${() => this.load(page)}>Open</button>
      </article>
    `)}</div>`;
  }

  renderSetup() {
    const preferences = this.data?.preferences || {};
    return html`
      <div class="setup-list">
        ${Object.entries(preferences).map(([key, value]) => html`
          <label class="preference"><span>${key.replaceAll("_", " ")}</span>
            <input type="checkbox" ?checked=${value}
              @change=${(event) => { this.data.preferences[key] = event.target.checked; this.requestUpdate(); }}>
          </label>
        `)}
      </div>
      <div class="toolbar"><span class="spacer"></span><button class="action" @click=${() => this.load("Setup")}>Reload</button>
        <button class="action primary" @click=${() => this.perform("save_setup", {
          preferences: this.data.preferences,
          selected_tweaks: this.data.selected_tweaks || [],
          selected_apps: this.data.selected_apps || [],
        })}>Save choices</button>
      </div>`;
  }

  renderRegistry() {
    const results = this.data?.results || [];
    const rows = results.flatMap((item) =>
      (item.values || []).map((value) => ({
        key: `${item.id}\u0000${value.name}`,
        item,
        value,
      })),
    );
    const query = this.registryQuery.trim().toLowerCase();
    const visibleRows = rows.filter((row) => {
      const text = `${row.item.description || ""} ${row.item.id} ${row.value.name || ""}`.toLowerCase();
      return (!query || text.includes(query))
        && (!this.registryStatus || row.value.status === this.registryStatus);
    });
    const selectableRows = visibleRows.filter(
      (row) => !(row.item.protected_by || []).length,
    );
    const selectedRows = rows.filter((row) => this.selected.has(row.key));
    const commonOptions = selectedRows.length
      ? (selectedRows[0].value.options || []).filter((option) =>
          selectedRows.every((row) =>
            (row.value.options || []).some(
              (candidate) => JSON.stringify(candidate.value) === JSON.stringify(option.value),
            ),
          ),
        )
      : [];
    const selectedIds = [...new Set(selectedRows.map((row) => row.item.id))];
    const setIncluded = (item, selected) => {
      const next = new Set(this.selected);
      for (const row of rows) {
        if (row.item.id !== item.id) continue;
        if (selected) next.add(row.key);
        else next.delete(row.key);
      }
      this.selected = next;
      this.bulkOption = "";
      this.perform("registry_selection", { ids: [item.id], selected });
    };
    const setAllIncluded = (selected) => {
      const next = new Set(this.selected);
      for (const row of selectableRows) {
        if (selected) next.add(row.key);
        else next.delete(row.key);
      }
      this.selected = next;
      this.bulkOption = "";
      this.perform("registry_selection", {
        ids: [...new Set(selectableRows.map((row) => row.item.id))],
        selected,
      });
    };
    const setRowValue = (row, value) => {
      this.perform("set_registry_values", {
        values: [{
          tweak_id: row.item.id,
          name: row.value.name,
          value,
        }],
      });
    };
    const stateIcon = (state) => {
      if (state === "already_set") {
        return html`<span class="state-mark good" title=${state} aria-label=${state}>${icon("check")}</span>`;
      }
      if (state === "failed") {
        return html`<span class="state-mark failed" title=${state} aria-label=${state}>${icon("error")}</span>`;
      }
      if (state === "differs" || state === "pending") {
        return html`<span class="state-mark attention" title=${state} aria-label=${state}>${icon("warning")}</span>`;
      }
      return html`<span class="state-mark" title=${state} aria-label=${state}>${icon("skipped")}</span>`;
    };
    return html`
      <div class="toolbar">
        <button class="action" @click=${() => this.load("Registry")}>Refresh</button>
        <input
          type="search"
          placeholder="Filter tweaks or values"
          value=${this.registryQuery}
          @input=${(event) => { this.registryQuery = event.target.value; this.requestUpdate(); }}
          style="min-width: 220px; min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px; padding: 7px 10px;"
        >
        <select @change=${(event) => { this.registryStatus = event.target.value; this.requestUpdate(); }}>
          <option value="">All states</option>
          <option value="differs">Differs</option>
          <option value="already_set">Already set</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </select>
        ${selectedRows.length ? html`
          <span class="muted">${selectedIds.length} tweak${selectedIds.length === 1 ? "" : "s"} selected</span>
          <select ?disabled=${!commonOptions.length}
            @change=${(event) => { this.bulkOption = event.target.value; this.requestUpdate(); }}>
            <option value="">Choose common option</option>
            ${commonOptions.map((option) => html`
              <option value=${JSON.stringify(option.value)}>${option.label}</option>
            `)}
          </select>
          <button class="action" ?disabled=${!this.bulkOption} @click=${() => this.perform(
            "set_registry_values",
            {
              values: selectedRows.map((row) => ({
                tweak_id: row.item.id,
                name: row.value.name,
                value: JSON.parse(this.bulkOption),
              })),
            },
          )}>Apply option</button>
        ` : ""}
        <span class="spacer"></span>
        <button class="action primary" ?disabled=${!selectedIds.length} @click=${() => this.openPalette(
          "Apply selected registry changes",
          results
            .filter((item) => selectedIds.includes(item.id))
            .map((item) => `${item.id}: ${item.status}`)
            .join("\n"),
          "apply_registry",
          { ids: selectedIds },
        )}>Review selected</button>
      </div>
      <table class="registry-table"><thead><tr>
        <th><input type="checkbox"
          .checked=${selectableRows.length > 0 && selectableRows.every((row) => this.selected.has(row.key))}
          aria-label="Apply all registry tweaks"
          @change=${(event) => setAllIncluded(event.target.checked)}> Apply</th>
        <th>Tweak</th><th>Value</th><th>Current</th><th>Suggested</th><th>State</th>
      </tr></thead>
        <tbody>${visibleRows.map((row) => html`
          <tr class=${this.selected.has(row.key) ? "selected" : ""}>
            <td><input type="checkbox" .checked=${this.selected.has(row.key)}
              ?disabled=${Boolean((row.item.protected_by || []).length)}
              title=${(row.item.protected_by || []).length
                ? `Protected by: ${row.item.protected_by.join(", ")}`
                : ""}
              aria-label=${`Include ${row.item.id} in apply plan`}
              @change=${(event) => setIncluded(row.item, event.target.checked)}></td>
            <td>${row.item.description || row.item.id}</td><td>${row.value.name || "(Default)"}</td>
            <td>${JSON.stringify(row.value.current)}</td>
            <td>
              ${JSON.stringify(row.value.desired)}
              ${row.value.options?.length ? html`
              <select @change=${(event) => setRowValue(row, JSON.parse(event.target.value))}>
                ${row.value.options.map((option) => html`
                  <option value=${JSON.stringify(option.value)}
                    ?selected=${JSON.stringify(option.value) === JSON.stringify(row.value.desired)}>
                    ${option.label}
                  </option>
                `)}
              </select>
              ` : ""}
            </td>
            <td>${stateIcon(row.value.status)}</td></tr>
        `)}</tbody>
      </table>`;
  }

  renderApps() {
    return html`<div class="app-grid">${(this.data?.packages || []).map((app) => html`
      <article class="card"><h3>${app.manifest_display_name || app.name}</h3>
        <p>${app.manifest_description || app.description || app.name}</p>
        <span class="chip">${app.classification}</span>
        <div class="toolbar"><span class="spacer"></span>
          <button class="action" @click=${() => this.perform("app_decision", { names: [app.name], decision: "deselect" })}>Keep</button>
          <button class="action" @click=${() => this.perform("app_decision", { names: [app.name], decision: "select" })}>Mark for removal</button>
          <button class="action" @click=${() => this.perform("app_decision", { names: [app.name], decision: "protect" })}>Always keep</button>
        </div>
      </article>
    `)}</div>`;
  }

  renderServices() {
    const items = this.data?.items || [];
    const query = this.serviceQuery.trim().toLowerCase();
    const visible = items.filter((item) => {
      const text = `${item.display_name || ""} ${item.name || ""} ${item.description || ""}`.toLowerCase();
      return (!query || text.includes(query))
        && (!this.serviceState || item.state?.toLowerCase() === this.serviceState);
    });
    return html`
      <div class="service-controls">
        <input type="search" placeholder="Search services" value=${this.serviceQuery}
          @input=${(event) => { this.serviceQuery = event.target.value; this.requestUpdate(); }}>
        <select @change=${(event) => { this.serviceState = event.target.value; this.requestUpdate(); }}>
          <option value="">All states</option>
          <option value="running">Running</option>
          <option value="stopped">Stopped</option>
        </select>
        <span class="muted">${visible.length} of ${items.length} services</span>
        <span class="spacer"></span>
        <button class="action" @click=${() => this.load("Services")}>Refresh</button>
      </div>
      <table><thead><tr><th>Service</th><th>Description</th><th>Startup</th><th>State</th><th>Dependencies</th><th></th></tr></thead>
      <tbody>${visible.map((item) => {
        const running = item.state?.toLowerCase() === "running";
        const disabled = item.start_mode?.toLowerCase() === "disabled";
        const protectedByPreference = item.compatibility?.state === "not_applicable";
        const action = (name, details) => this.openPalette(
          `${details} ${item.display_name || item.name}`,
          `Service: ${item.name}\nCurrent state: ${item.state}\nStartup: ${item.start_mode}`,
          "service",
          { name: item.name, action: name },
        );
        return html`
        <tr><td>${item.display_name || item.name}</td><td>${item.description || "No description reported."}</td>
          <td>${item.start_mode}</td><td>${item.state}${item.delayed_auto ? " · delayed auto" : ""}</td>
          <td>${(item.dependencies || []).join(", ") || "None"}</td>
          <td>
            <button class="action" ?disabled=${protectedByPreference && running}
              @click=${() => action(running ? "stop" : "start", running ? "Stop" : "Start")}>
              ${running ? "Stop" : "Start"}
            </button>
            <button class="action" ?disabled=${protectedByPreference && !disabled}
              @click=${() => action(disabled ? "enable" : "disable", disabled ? "Enable startup for" : "Disable")}>
              ${disabled ? "Enable" : "Disable"}
            </button>
            <button class="action" @click=${() => this.openPalette(
              item.display_name || item.name,
              [
                `Name: ${item.name}`,
                `Type: ${item.service_type || "Unknown"}`,
                `State: ${item.state}`,
                `Startup: ${item.start_mode}${item.delayed_auto ? " · delayed auto" : ""}`,
                `Dependencies: ${(item.dependencies || []).join(", ") || "None"}`,
                `Compatibility: ${item.compatibility?.reason || "No compatibility notes."}`,
                "",
                item.description || "No description reported.",
              ].join("\n"),
            )}>Details</button>
          </td></tr>`;
      })}</tbody></table>`;
  }

  renderStartup() {
    const items = this.data?.items || [];
    const groups = [
      ["Startup items", items.filter((item) => item.provider !== "task")],
      ["Task Scheduler", items.filter((item) => item.provider === "task")],
    ];
    return html`${groups.map(([title, group]) => html`
      <section style="margin-bottom: 24px">
        <h2>${title}</h2>
        <table><thead><tr><th>Item</th><th>Context</th><th>State</th><th>Source</th><th></th></tr></thead>
          <tbody>${group.map((item) => html`
            <tr><td>${item.name}</td><td>${item.target_exists === false ? "Broken reference" : "Available"}</td>
              <td>${item.enabled ? "Enabled" : "Disabled"}</td><td>${item.source}</td>
              <td>${item.can_toggle ? html`<button class="action" @click=${() => this.openPalette(
                `${item.enabled ? "Disable" : "Enable"} ${item.name}`,
                `${item.command || ""}\nSource: ${item.source}`,
                "startup",
                { id: item.id, enabled: !item.enabled },
              )}>${item.enabled ? "Disable" : "Enable"}</button>` : html`<span class="chip">Read only</span>`}</td></tr>
          `)}</tbody>
        </table>
      </section>
    `)}`;
  }

  renderCleanup() {
    const items = this.data?.items || [];
    const compatible = items.filter((item) => item.supported);
    const run = (chosen) => this.openPalette(
      `Run ${chosen.length} cleanup action${chosen.length === 1 ? "" : "s"}`,
      chosen.map((item) => `${item.name}\n  ${item.description}`).join("\n\n")
        + "\n\nRecent and locked files are excluded.",
      "cleanup",
      { ids: chosen.map((item) => item.id) },
    );
    return html`
      <div class="toolbar"><button class="action" @click=${() => this.load("Cleanup")}>Refresh</button>
        <button class="action primary" ?disabled=${!compatible.length} @click=${() => run(compatible)}>Run all</button>
        <span>${compatible.length} compatible categories</span>
      </div>
      <div class="cleanup-grid">${items.map((item) => html`
        <article class="card cleanup-card ${item.supported ? "" : "unavailable"}">
          <span class="cleanup-info" tabindex="0" aria-label=${item.description}>i
            <span class="tooltip">${item.description}</span>
          </span>
          <div class="icon">${icon(
            item.id === "recycle-bin"
              ? "trash"
              : item.id === "delivery-optimization"
                ? "sync"
                : item.id === "old-windows-temp"
                  ? "windows"
                  : item.id === "old-crash-dumps"
                    ? "crash"
                    : "files",
          )}</div>
          <h3>${item.name}</h3>
          <div class="details">${item.item_count == null ? "Size reported during cleanup" : `${item.item_count} items`}
            ${item.size_bytes == null ? "" : ` · ${Math.round(item.size_bytes / 1048576)} MB`}</div>
          <button class="action primary" ?disabled=${!item.supported} @click=${() => run([item])}>Run</button>
        </article>
      `)}</div>`;
  }

  renderBackups() {
    const backups = this.data?.backups || [];
    return html`<table><thead><tr><th>Created</th><th>Source</th><th>Values</th><th>Complete</th><th>Path</th></tr></thead>
      <tbody>${backups.map((item) => html`<tr><td>${item.created_at}</td><td>${item.source}</td>
        <td>${item.value_count ?? "-"}</td><td>${item.complete ? "yes" : "no"}</td><td class="muted">${item.path}</td></tr>`)}</tbody></table>`;
  }

  renderAudit() {
    return html`<table><thead><tr><th>Time</th><th>Operation</th><th>Result</th><th>Changes</th></tr></thead>
      <tbody>${(this.data?.entries || []).map((item) => html`<tr><td>${item.timestamp}</td><td>${item.operation}</td>
        <td>${item.result}</td><td class="muted">${JSON.stringify(item.changes)}</td></tr>`)}</tbody></table>`;
  }

  renderAbout() {
    return html`<article class="card"><h3>Windows Tweaks</h3>
      <p>Lit Web Components hosted in a native pywebview window, with all Windows operations kept in the Python service layer.</p>
      <p>Nothing is changed until an action is explicitly reviewed and confirmed.</p>
    </article>`;
  }

  renderPage() {
    if (this.page === "Overview") return this.renderOverview();
    if (this.page === "Setup") return this.renderSetup();
    if (this.page === "Registry") return this.renderRegistry();
    if (this.page === "Apps") return this.renderApps();
    if (this.page === "Services") return this.renderServices();
    if (this.page === "Startup") return this.renderStartup();
    if (this.page === "Cleanup") return this.renderCleanup();
    if (this.page === "Registry backups") return this.renderBackups();
    if (this.page === "Audit log") return this.renderAudit();
    return this.renderAbout();
  }

  render() {
    return html`
      <div class="shell">
        <aside>
          <img class="brand-icon" src="./brand-icon.png" alt="">
          <div class="brand">Windows Tweaks</div><div class="preview">DESKTOP PREVIEW</div>
          ${this.renderNavigation()}
        </aside>
        <main>
          <header>
            <div><h1>${this.page}</h1><div class="description">${pageDescriptions[this.page]}</div></div>
            ${this.updateInfo ? html`
              <button class="action update-button" @click=${() => this.openPalette(
                "Update available",
                [
                  `An update is available on ${this.updateInfo.branch || "the current branch"}.`,
                  "",
                  `Current: ${(this.updateInfo.current_commit || "").slice(0, 12)}`,
                  `Available: ${(this.updateInfo.remote_commit || "").slice(0, 12)}`,
                  "",
                  `Review it with: wintweaks update --branch ${this.updateInfo.branch || "dev"} --dry-run`,
                  "Nothing is downloaded or installed automatically.",
                ].join("\n"),
              )}>Update available</button>
            ` : ""}
          </header>
          <div class="status ${this.error ? "error" : ""}">${this.error || this.status || "Ready."}</div>
          <section class="section">${this.loading ? html`
            <div class="loader" role="status" aria-live="polite">
              Loading ${this.page}...
            </div>
          ` : this.renderPage()}</section>
        </main>
      </div>
      ${this.palette ? html`<div class="palette-layer">
        <div class="palette" role="dialog" aria-modal="true">
          <header><h2>${this.palette.title}</h2><kbd>Esc cancel</kbd></header>
          <div class="palette-content">${this.palette.text}</div>
          <div class="actions">
            ${this.palette.action ? html`
              <button class="action" @click=${() => this.cancelPalette()}>Cancel</button>
              <button class="action primary" @click=${() => this.confirmPalette()}>Confirm</button>
            ` : html`
              <button class="action primary" @click=${() => this.cancelPalette()}>Close</button>
            `}
          </div>
        </div>
      </div>` : ""}
    `;
  }
}

customElements.define("windows-tweaks-app", WindowsTweaksApp);
