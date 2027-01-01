import { LitElement, css, html, svg } from "lit";

const pages = [
  { name: "Overview", icon: "home", group: "HOME" },
  { name: "Setup", icon: "sliders", group: "CONFIGURE" },
  { name: "Registry", icon: "registry", group: "SYSTEM" },
  { name: "Apps", icon: "apps", group: "SYSTEM" },
  { name: "Visual effects", icon: "visual-effects", group: "PERFORMANCE" },
  { name: "Power & sleep", icon: "power", group: "PERFORMANCE" },
  { name: "Services", icon: "services", group: "PERFORMANCE" },
  { name: "Startup", icon: "startup", group: "PERFORMANCE" },
  { name: "Cleanup", icon: "cleanup", group: "PERFORMANCE" },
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
  "Visual effects": "Review and change Windows rendering and animation preferences.",
  "Power & sleep": "Choose the active power plan and configure inactivity timeouts.",
  Startup: "Review startup entries and reversible startup changes.",
  Cleanup: "Review and run safe Windows-owned cleanup categories.",
  "Registry backups": "Restore, export, or import registry backups.",
  "Audit log": "Review commands executed and changes recorded locally.",
  About: "Learn about the desktop application and its safety model.",
};

const setupSteps = [
  {
    key: "use_office_365",
    title: "Microsoft 365 and Office",
    description: "Choose whether Windows Tweaks should preserve Microsoft 365, Office apps, and the Office Hub.",
    yes: "I use Office or Microsoft 365",
    no: "I do not rely on Office here",
  },
  {
    key: "use_onedrive",
    title: "OneDrive",
    description: "OneDrive backup and folder-sync settings stay protected when you answer that you use it.",
    yes: "I use OneDrive",
    no: "I do not use OneDrive backup",
  },
  {
    key: "use_teams",
    title: "Microsoft Teams",
    description: "Tell Windows Tweaks whether Teams should remain available and keep its startup behavior.",
    yes: "I use Microsoft Teams",
    no: "I do not use Teams",
  },
  {
    key: "use_windows_search",
    title: "Windows Search",
    description: "Search protects indexing and the Windows Search service. Select this if you rely on Start, Outlook, or File Explorer search.",
    yes: "I rely on Windows Search",
    no: "Basic search is enough for me",
  },
  {
    key: "use_windows_update",
    title: "Windows Update behavior",
    description: "Choose whether Windows Tweaks should leave your current update policy alone or allow its recommended download-and-notify policy.",
    yes: "Keep my current Windows Update behavior",
    no: "Use the recommended download-and-notify policy",
    inverted: true,
  },
  {
    key: "use_copilot",
    title: "Windows Copilot",
    description: "Choose whether Windows Copilot-related settings should be protected.",
    yes: "I use Copilot",
    no: "I do not use Copilot",
  },
  {
    key: "use_xbox",
    title: "Gaming and Xbox features",
    description: "Protect Xbox services, Game Bar, and gaming features if you use them.",
    yes: "I use Xbox or Game Bar",
    no: "I do not use gaming features",
  },
];

function icon(name) {
  const paths = {
    home: svg`<path d="m3 11 9-7 9 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-6h4v6"/>`,
    sliders: svg`<path d="M6 3v18M12 3v18M18 3v18"/><circle cx="6" cy="8" r="2"/><circle cx="12" cy="15" r="2"/><circle cx="18" cy="7" r="2"/>`,
    registry: svg`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M10 9v12M10 14h10"/>`,
    apps: svg`<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>`,
    services: svg`<circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3"/>`,
    "visual-effects": svg`<rect x="3" y="4" width="18" height="14" rx="2"/><path d="M8 21h8M12 18v3M7 8l2 2-2 2M12 8h5M12 12h5"/>`,
    power: svg`<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M21 10h2v4h-2M7 10v4M11 10v4M15 10v4"/>`,
    cpu: svg`<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/><rect x="9" y="9" width="6" height="6" rx="1"/>`,
    memory: svg`<rect x="3" y="7" width="18" height="10" rx="2"/><path d="M7 10v4M11 10v4M15 10v4M19 10v4M7 17v3M17 17v3"/>`,
    display: svg`<rect x="3" y="3" width="18" height="14" rx="2"/><path d="M8 21h8M12 17v4M6 7h5v4H6zM14 7h4M14 10h4"/>`,
    storage: svg`<path d="M4 6c0-2 3.6-3 8-3s8 1 8 3-3.6 3-8 3-8-1-8-3Z"/><path d="M4 6v6c0 2 3.6 3 8 3s8-1 8-3V6M4 12v6c0 2 3.6 3 8 3s8-1 8-3v-6"/>`,
    startup: svg`<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4Z"/>`,
    cleanup: svg`<path d="m5 20 7-7"/><path d="m10 11 7-7 4 4-7 7Z"/><path d="m15 6 4 4"/>`,
    files: svg`<path d="M4 7h6l2 2h8v11H4Z"/><path d="M4 7V4h7l2 3"/>`,
    windows: svg`<rect x="3" y="4" width="18" height="15" rx="2"/><path d="M12 4v15M3 11h18"/><path d="M7 7h2M15 14h2"/>`,
    trash: svg`<path d="M5 7h14M8 4h8l1 3M7 7l1 14h8l1-14"/><path d="M10 10v7M14 10v7"/>`,
    sync: svg`<path d="M5 8a8 8 0 0 1 14-1"/><path d="m16 3 3 4-5 1M19 16A8 8 0 0 1 5 17"/><path d="m8 21-3-4 5-1"/>`,
    network: svg`<circle cx="5" cy="12" r="2"/><circle cx="19" cy="6" r="2"/><circle cx="19" cy="18" r="2"/><path d="m7 11 10-4M7 13l10 4"/>`,
    shield: svg`<path d="M12 3 5 6v5c0 5 3 8 7 10 4-2 7-5 7-10V6Z"/><path d="m9 12 2 2 4-5"/>`,
    crash: svg`<path d="M6 3h9l4 4v14H6Z"/><path d="M15 3v5h4M9 11l6 6M15 11l-6 6"/>`,
    check: svg`<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 6-7"/>`,
    warning: svg`<path d="m12 3 10 18H2Z"/><path d="M12 9v5M12 18h.01"/>`,
    error: svg`<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>`,
    skipped: svg`<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>`,
    backup: svg`<path d="M4 8a8 8 0 1 1 1 9"/><path d="M4 4v5h5"/><path d="M12 8v5l3 2"/>`,
    audit: svg`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m7 8 1 1 2-3M12 8h5M7 14l1 1 2-3M12 14h5M7 19h10"/>`,
    about: svg`<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><circle cx="12" cy="7" r=".8" fill="currentColor"/>`,
    github: svg`<path fill="currentColor" stroke="none" d="M10.226 17.284c-2.965-.36-5.054-2.493-5.054-5.256 0-1.123.404-2.336 1.078-3.144-.292-.741-.247-2.314.09-2.965.898-.112 2.111.36 2.83 1.01.853-.269 1.752-.404 2.853-.404 1.1 0 1.999.135 2.807.382.696-.629 1.932-1.1 2.83-.988.315.606.36 2.179.067 2.942.72.854 1.101 2 1.101 3.167 0 2.763-2.089 4.852-5.098 5.234.763.494 1.28 1.572 1.28 2.807v2.336c0 .674.561 1.056 1.235.786 4.066-1.55 7.255-5.615 7.255-10.646C23.5 6.188 18.334 1 11.978 1 5.62 1 .5 6.188.5 12.545c0 4.986 3.167 9.12 7.435 10.669.606.225 1.19-.18 1.19-.786V20.63a2.9 2.9 0 0 1-1.078.224c-1.483 0-2.359-.808-2.987-2.313-.247-.607-.517-.966-1.034-1.033-.27-.023-.359-.135-.359-.27 0-.27.45-.471.898-.471.652 0 1.213.404 1.797 1.235.45.651.921.943 1.483.943.561 0 .92-.202 1.437-.719.382-.381.674-.718.944-.943"/>`,
    star: svg`<path fill="currentColor" stroke="none" d="M12 .25a.75.75 0 0 1 .673.418l3.058 6.197 6.839.994a.75.75 0 0 1 .415 1.279l-4.948 4.823 1.168 6.811a.751.751 0 0 1-1.088.791L12 18.347l-6.117 3.216a.75.75 0 0 1-1.088-.79l1.168-6.812-4.948-4.823a.75.75 0 0 1 .416-1.28l6.838-.993L11.328.668A.75.75 0 0 1 12 .25Zm0 2.445L9.44 7.882a.75.75 0 0 1-.565.41l-5.725.832 4.143 4.038a.748.748 0 0 1 .215.664l-.978 5.702 5.121-2.692a.75.75 0 0 1 .698 0l5.12 2.692-.977-5.702a.748.748 0 0 1 .215-.664l4.143-4.038-5.725-.831a.75.75 0 0 1-.565-.41L12 2.694Z"/>`,
    more: svg`<circle cx="12" cy="5" r="1" fill="currentColor"/><circle cx="12" cy="12" r="1" fill="currentColor"/><circle cx="12" cy="19" r="1" fill="currentColor"/>`,
    chevronUp: svg`<path d="m6 15 6-6 6 6"/>`,
    chevronDown: svg`<path d="m6 9 6 6 6-6"/>`,
    close: svg`<path d="m6 6 12 12M18 6 6 18"/>`,
  };
  return svg`<svg viewBox="0 0 24 24" aria-hidden="true">${paths[name] || paths.about}</svg>`;
}

function appNickname(app) {
  const candidates = [
    app.manifest_display_name,
    app.description,
    app.name,
  ].filter(Boolean);
  let name = String(candidates[0] || "App")
    .replace(/\s+(app|preview|beta)$/i, "")
    .replace(/^(Microsoft|Windows)\s+/i, "")
    .trim();
  const words = name.split(/[\s._-]+/).filter(Boolean);
  if (name.length > 24) name = words.slice(0, 3).join(" ");
  return name || app.name || "App";
}

function appInitials(app) {
  return appNickname(app)
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase()
    .slice(0, 2) || "A";
}

function appDisplayName(app) {
  if (app.manifest_display_name || app.description) {
    return app.manifest_display_name || app.description;
  }
  const segments = String(app.name || "")
    .split(".")
    .filter((segment) => segment
      && !/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(segment));
  return segments.slice(-1)[0] || "Application";
}

function appPublisher(app) {
  return app.manifest_publisher_display_name || app.publisher || "Unknown publisher";
}

function publisherIcon(app) {
  const publisher = appPublisher(app);
  if (/microsoft/i.test(publisher)) return icon("windows");
  return publisher
    .split(/[\s._-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase()
    .slice(0, 2) || "?";
}

function appColor(name) {
  const palette = ["#0b57d0", "#256d85", "#6d4cc3", "#a34262", "#c06b16", "#2d7d46"];
  let hash = 0;
  for (const char of name || "") hash = ((hash << 5) - hash + char.charCodeAt(0)) | 0;
  return palette[Math.abs(hash) % palette.length];
}

function formatBytes(bytes) {
  const value = Number(bytes || 0);
  if (!Number.isFinite(value) || value <= 0) return "Not reported";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const index = Math.min(Math.floor(Math.log(value) / Math.log(1024)), units.length - 1);
  return `${(value / 1024 ** index).toFixed(index > 1 ? 1 : 0)} ${units[index]}`;
}

function sparkline(values, color) {
  const validValues = values.filter((value) => Number.isFinite(value));
  if (!validValues.length) return html`<span class="muted">—</span>`;
  const width = 120;
  const height = 30;
  const max = Math.max(...validValues, 1);
  const min = Math.min(...validValues, 0);
  const range = Math.max(max - min, 1);
  const points = values.map((value, index) => {
    if (!Number.isFinite(value)) return null;
    const x = values.length === 1 ? width / 2 : index * width / (values.length - 1);
    const y = height - ((value - min) / range) * (height - 4) - 2;
    return `${x},${y}`;
  }).filter(Boolean).join(" ");
  return html`
    <svg class="sparkline" viewBox="0 0 ${width} ${height}" aria-hidden="true">
      <line x1="0" y1="1" x2="${width}" y2="1"
        stroke="currentColor" stroke-width=".5" opacity=".16"></line>
      <line x1="0" y1="${height / 2}" x2="${width}" y2="${height / 2}"
        stroke="currentColor" stroke-width=".5" opacity=".14"></line>
      <line x1="0" y1="${height - 1}" x2="${width}" y2="${height - 1}"
        stroke="currentColor" stroke-width=".5" opacity=".16"></line>
      <polyline points=${points} fill="none" stroke=${color} stroke-width="2"
        stroke-linecap="round" stroke-linejoin="round"></polyline>
    </svg>
  `;
}

function cacheLabel(cache) {
  if (!cache) return "";
  const ageSeconds = Math.max(
    0,
    Math.floor((Date.now() - new Date(cache.checked_at).getTime()) / 1000),
  );
  const age = ageSeconds < 60
    ? `${ageSeconds}s`
    : `${Math.floor(ageSeconds / 60)}m`;
  return `${cache.cached ? "Cached" : "Fresh"} · ${age} old`;
}

function metricValue(samples, field, mode) {
  const values = samples
    .map((sample) => sample?.[field] == null ? null : Number(sample[field]))
    .filter((value) => Number.isFinite(value));
  if (!values.length) return null;
  if (mode === "min") return Math.min(...values);
  if (mode === "max") return Math.max(...values);
  return values.reduce((total, value) => total + value, 0) / values.length;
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
    updateChecking: { type: Boolean },
    updateInstalling: { type: Boolean },
    setupStep: { type: Number },
    setupReview: { type: Object },
    settingsOpen: { type: Boolean },
    themeMode: { type: String },
    accent: { type: String },
    appData: { type: Object },
    appDataLoading: { type: Boolean },
    appVersion: { type: String },
    appPage: { type: Number },
    appPageSize: { type: Number },
    appDetailsLoading: { type: Boolean },
    appLiveLoading: { type: String },
    appSamples: { type: Object },
    appFirewall: { type: Object },
    appUsageDays: { type: Number },
    metricMode: { type: String },
    serviceSamples: { type: Object },
    serviceLiveLoading: { type: String },
    activityLog: { type: Array },
    activityLimit: { type: Number },
    activityOpen: { type: Boolean },
    activityActive: { type: Boolean },
    servicePage: { type: Number },
    servicePageSize: { type: Number },
    inspectorOpen: { type: Boolean },
    inspectorWidth: { type: Number },
    selectedAppName: { type: String },
    editingSetup: { type: Boolean },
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
    :host([data-theme="dark"]) {
      --bg: #111722;
      --surface: #19212e;
      --surface-soft: #222c3a;
      --surface-high: #2a3646;
      --text: #e8edf5;
      --muted: #aeb8c7;
      --danger: #ffb4ab;
      color-scheme: dark;
    }
    :host([data-theme="dark"]) aside { border-color: #2a3544; background: #151d28; }
    :host([data-theme="dark"]) table th { background: #222c3a; }
    :host([data-theme="dark"]) td { border-color: #2d3847; }
    :host([data-theme="dark"]) tbody tr:hover { background: #202b3a; }
    :host([data-theme="dark"]) tbody tr.selected { background: #203657; }
    :host([data-theme="dark"]) .card { box-shadow: 0 1px 0 rgba(0, 0, 0, .3); }
    :host([data-theme="dark"]) button.action:not(.primary) {
      color: #dce5f1; background: #1f2a39; border-color: #43536a;
      box-shadow: 0 1px 2px rgba(0, 0, 0, .22);
    }
    :host([data-theme="dark"]) button.action:not(.primary):hover:not(:disabled) {
      color: #fff; background: #29384b; border-color: color-mix(in srgb, var(--primary) 55%, #7f8da2);
    }
    :host([data-theme="dark"]) button.action:disabled {
      color: #778497; background: #202936; border-color: #2d3847;
    }
    :host([data-theme="dark"]) input, :host([data-theme="dark"]) select {
      color: var(--text); background: #1d2735; border-color: #46556b;
    }
    :host([data-theme="dark"]) .chip {
      color: #c7d1df; background: #273342;
    }
    :host([data-theme="dark"]) .settings-button {
      color: #b9c5d5; background: #1f2a39; border-color: #43536a;
    }
    :host([data-theme="dark"]) .settings-popover,
    :host([data-theme="dark"]) .service-details,
    :host([data-theme="dark"]) .wizard,
    :host([data-theme="dark"]) .palette {
      background: var(--surface);
      box-shadow: 0 18px 48px rgba(0, 0, 0, .42);
    }
    :host([data-theme="dark"]) .update-button {
      color: #ffe4a3; background: #3c3119; border-color: #665126;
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
      display: block; width: 89px; height: 89px; object-fit: contain;
      margin: 0 auto 8px;
      filter: drop-shadow(0 3px 5px rgba(3, 60, 125, .12));
    }
    .brand {
      font-size: 15px; font-weight: 750; margin: 0 10px 6px;
      text-align: center;
    }
    .preview {
      align-self: center; margin: 0 10px 18px; padding: 5px 9px;
      color: var(--accent-text);
      background: linear-gradient(
        120deg,
        var(--primary-soft),
        color-mix(in srgb, var(--primary-soft) 55%, var(--surface))
      );
      border-radius: 6px;
      font-size: 11px; font-weight: 700; letter-spacing: .05em;
    }
    .github-footer {
      display: flex; justify-content: center; gap: 8px;
      margin-top: auto; padding-top: 14px; border-top: 1px solid #e4e8ee;
    }
    .github-footer button {
      width: 34px; height: 34px; display: grid; place-items: center;
      border: 0; border-radius: 9px; color: #596579;
      background: transparent; cursor: pointer;
      transition: color .16s ease, background .16s ease, transform .16s ease;
    }
    .github-footer button:hover {
      color: var(--accent-text); background: var(--primary-soft);
      transform: translateY(-1px);
    }
    .github-footer svg {
      width: 17px; height: 17px; fill: none; stroke: currentColor;
      stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;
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
    nav button.active {
      color: var(--accent-text);
      background: linear-gradient(
        110deg,
        var(--primary-soft),
        color-mix(in srgb, var(--primary-soft) 72%, var(--surface))
      );
    }
    nav svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    main {
      min-width: 0; min-height: 0; height: 100vh; overflow: hidden;
      padding: 32px 32px 0; display: flex; flex-direction: column;
    }
    header { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; }
    .header-actions { position: relative; display: flex; align-items: center; gap: 8px; }
    .settings-button {
      width: 36px; height: 36px; border: 1px solid #cfd7e3; border-radius: 9px;
      display: grid; place-items: center; color: var(--muted); background: var(--surface);
      cursor: pointer; box-shadow: 0 1px 2px rgba(24, 34, 48, .05);
    }
    .settings-button svg {
      width: 18px; height: 18px; fill: none; stroke: currentColor;
      stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;
    }
    .settings-popover {
      position: absolute; right: 0; top: 44px; z-index: 30; width: 250px;
      padding: 16px; border-radius: 12px; color: var(--text); background: var(--surface);
      box-shadow: 0 16px 42px rgba(24, 34, 48, .2);
    }
    .settings-popover h3 { margin: 0 0 12px; font-size: 14px; }
    .settings-popover fieldset { border: 0; padding: 0; margin: 0 0 14px; }
    .settings-popover legend {
      margin-bottom: 7px; color: var(--muted); font-size: 11px; font-weight: 700;
      text-transform: uppercase; letter-spacing: .05em;
    }
    .theme-options, .accent-options { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
    .theme-options button {
      min-height: 34px; border: 1px solid #cfd7e3; border-radius: 7px;
      color: var(--text); background: var(--surface); cursor: pointer;
    }
    .theme-options button.active {
      color: var(--accent-text); border-color: var(--primary); background: var(--primary-soft);
    }
    .accent-options button {
      width: 34px; height: 34px; border-radius: 50%; border: 2px solid transparent;
      cursor: pointer; box-shadow: inset 0 0 0 3px var(--surface);
    }
    .accent-options button.active { border-color: var(--text); }
    h1 { margin: 0; font-size: 28px; letter-spacing: -.025em; }
    .description, .lede { color: var(--muted); line-height: 1.55; }
    .description { margin-top: 6px; }
    .terminal {
      flex: 0 0 auto; margin: 0 -32px; overflow: hidden;
      color: #dce5f1; background: #101722;
      border-top: 1px solid #29374a;
      box-shadow: 0 -6px 18px rgba(0, 0, 0, .08);
    }
    .terminal.collapsed { height: 42px; }
    .terminal-header {
      min-height: 42px; display: flex; align-items: center; gap: 10px;
      padding: 0 18px; border-bottom: 1px solid #29374a;
      font-size: 11px; color: #9fb0c5; cursor: pointer;
    }
    .terminal-title {
      flex: 0 0 auto; font-weight: 700; letter-spacing: .04em;
      text-transform: uppercase;
    }
    .terminal-message {
      flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis;
      white-space: nowrap; color: #c7d2e2; font-size: 12px;
    }
    .terminal-message.error { color: #fda4af; }
    .terminal-count {
      min-width: 20px; padding: 2px 6px; border-radius: 999px;
      color: #dce5f1; background: #29374a; text-align: center;
      font-size: 10px; font-weight: 700;
    }
    .terminal-dot {
      width: 7px; height: 7px; border-radius: 50%; background: #64748b;
      opacity: .28; transition: opacity .25s ease, background .25s ease;
    }
    .terminal-dot.success { background: #34d399; opacity: 1; }
    .terminal-dot.error { background: #fb7185; opacity: 1; }
    .terminal-dot.inactive { opacity: .18; }
    .terminal-header button {
      min-height: 26px; padding: 3px 8px; border: 1px solid #3a4b61;
      border-radius: 6px; color: #c7d2e2; background: #182230; cursor: pointer;
    }
    .terminal-body {
      height: 160px; overflow: auto; padding: 9px 18px 12px;
      font-family: "Cascadia Code", Consolas, monospace; font-size: 11px;
      line-height: 1.55;
    }
    .terminal.collapsed .terminal-body { display: none; }
    .terminal-toggle {
      width: 28px; height: 28px; padding: 5px !important;
      display: grid !important; place-items: center;
      border: 0 !important; background: transparent !important;
    }
    .terminal-toggle svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.8; }
    .terminal-row { display: grid; grid-template-columns: 82px 58px 1fr; gap: 9px; padding: 2px 0; }
    .terminal-row time { color: #718096; }
    .terminal-row .info { color: #93c5fd; }
    .terminal-row .success { color: #6ee7b7; }
    .terminal-row .error { color: #fda4af; }
    .section { margin-top: 28px; padding-bottom: 16px; min-height: 0; flex: 1; overflow: auto; }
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
      color: #fff;
      background: linear-gradient(
        180deg,
        color-mix(in srgb, var(--primary) 92%, white),
        var(--primary-hover)
      );
      border-color: var(--primary);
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
    .overview-grid, .cleanup-grid, .app-grid, .visual-grid {
      display: grid; gap: 16px; max-width: 1440px;
    }
    .overview-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
    .cleanup-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .app-grid { grid-template-columns: 1fr; }
    .pagination {
      display: flex; align-items: center; justify-content: center; gap: 8px;
      margin: 18px 0 0; padding-top: 12px; border-top: 1px solid #e4e8ee;
    }
    .app-store-grid {
      display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px; max-width: 1440px;
    }
    .content-inspector .app-store-grid {
      grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr));
    }
    .app-card {
      min-height: 220px; max-width: 430px; display: flex; flex-direction: column;
      cursor: pointer; position: relative;
    }
    .app-card.selected {
      border-top-color: var(--primary);
      box-shadow: 0 7px 20px color-mix(in srgb, var(--primary) 14%, transparent);
    }
    .app-card:focus-visible { outline: 3px solid color-mix(in srgb, var(--primary) 35%, transparent); outline-offset: 2px; }
    .app-identity { display: flex; gap: 12px; align-items: center; }
    .app-icon {
      width: 54px; height: 54px; border-radius: 13px; flex: 0 0 54px;
      display: grid; place-items: center; overflow: hidden;
      color: #fff; font-weight: 750; font-size: 17px;
      background: linear-gradient(145deg, var(--app-color), color-mix(in srgb, var(--app-color) 72%, #0b1a2d));
      box-shadow: 0 5px 14px color-mix(in srgb, var(--app-color) 25%, transparent);
    }
    .app-icon img { width: 100%; height: 100%; object-fit: contain; background: #fff; }
    .app-name { min-width: 0; }
    .app-name h3 {
      margin-bottom: 3px; display: -webkit-box; -webkit-line-clamp: 2;
      -webkit-box-orient: vertical; overflow: hidden; line-height: 1.25;
      overflow-wrap: anywhere;
    }
    .app-name small { color: var(--muted); display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .app-card .app-summary {
      margin: 13px 0 8px; color: var(--muted); font-size: 12px; line-height: 1.45;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
    }
    .app-card .app-stats { display: flex; gap: 8px; color: var(--muted); font-size: 11px; }
    .app-card .toolbar { margin: 14px 0 0; margin-top: auto; }
    .app-card .chip { align-self: flex-start; margin-top: 12px; }
    .new-indicator {
      position: absolute; right: 14px; top: 14px; width: 9px; height: 9px;
      border-radius: 50%; background: #dc2626; box-shadow: 0 0 0 3px color-mix(in srgb, #dc2626 14%, transparent);
    }
    .publisher-mark {
      width: 20px; height: 20px; flex: 0 0 20px; border-radius: 6px;
      display: inline-grid; place-items: center; color: var(--accent-text);
      background: var(--primary-soft); font-size: 8px; font-weight: 800;
    }
    .publisher-mark svg { width: 13px; height: 13px; fill: none; stroke: currentColor; stroke-width: 1.7; }
    .app-publisher { display: flex; align-items: center; gap: 6px; min-width: 0; }
    .app-actions {
      display: grid; grid-template-columns: repeat(5, 34px);
      justify-content: end; gap: 6px; margin-top: auto; padding-top: 12px;
    }
    .app-actions .icon-action { margin: 0; }
    .spark-grid {
      display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px; margin: 10px 0 2px;
    }
    .spark-grid div {
      min-width: 0; padding: 7px; border-radius: 7px; background: var(--surface-soft);
    }
    .spark-grid strong {
      display: block; margin-bottom: 3px; color: var(--muted);
      font-size: 10px; font-weight: 650;
    }
    .sparkline { display: block; width: 100%; height: 30px; }
    .live-sample {
      color: var(--muted); font-size: 11px; margin-top: 6px;
    }
    .visual-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .power-plan { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }
    .power-plan select { min-width: 280px; }
    .power-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
    .power-card .power-inputs {
      display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 14px 0;
    }
    .power-card label { color: var(--muted); font-size: 11px; font-weight: 600; }
    .power-card input {
      width: 100%; min-height: 36px; margin-top: 5px;
      border: 1px solid #cfd7e3; border-radius: 8px; padding: 7px 10px;
      color: var(--text); background: var(--surface);
    }
    .card {
      background: var(--surface); border-radius: 12px; padding: 20px;
      box-shadow: 0 1px 0 rgba(24, 34, 48, .05);
      border-top: 2px solid transparent;
      transition: box-shadow .18s ease, transform .18s ease;
    }
    .card:hover {
      border-top-color: color-mix(in srgb, var(--primary) 48%, transparent);
      background: linear-gradient(
        180deg,
        var(--surface),
        color-mix(in srgb, var(--surface) 96%, var(--primary-soft))
      );
      box-shadow: 0 7px 20px rgba(24, 34, 48, .08); transform: translateY(-1px);
    }
    .card h3 { margin: 0 0 7px; font-size: 15px; }
    .card p { margin: 0; color: var(--muted); line-height: 1.5; }
    .card button { margin-top: 16px; }
    .overview-card {
      min-height: 166px; padding: 16px; display: flex; flex-direction: column;
      cursor: pointer;
    }
    .overview-card .overview-icon {
      width: 30px; height: 30px; display: grid; place-items: center;
      margin-bottom: 11px; color: var(--accent-text); border-radius: 8px;
      background: linear-gradient(
        145deg,
        var(--primary-soft),
        color-mix(in srgb, var(--primary-soft) 65%, var(--surface))
      );
    }
    .overview-card .overview-icon svg {
      width: 18px; height: 18px; fill: none; stroke: currentColor;
      stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;
    }
    .overview-card h3 { margin-bottom: 5px; font-size: 14px; }
    .overview-card p { font-size: 12px; line-height: 1.42; }
    .overview-card .overview-summary { color: #344054; font-weight: 600; margin-bottom: 3px; }
    .overview-card:focus-visible { outline: 3px solid color-mix(in srgb, var(--primary) 35%, transparent); outline-offset: 2px; }
    .row-actions { display: inline-flex; gap: 6px; }
    .row-actions .action { min-width: 78px; padding-inline: 10px; }
    .icon-action {
      width: 34px; min-width: 34px !important; height: 34px;
      min-height: 34px !important; padding: 7px !important;
      display: inline-grid; place-items: center;
    }
    .icon-action svg {
      width: 17px; height: 17px; fill: none; stroke: currentColor;
      stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round;
    }
    .cleanup-card { padding: 15px; display: flex; flex-direction: column; min-height: 190px; }
    .cleanup-card {
      position: relative; height: 190px; min-height: 190px; overflow: visible;
    }
    .cleanup-card.unavailable { background: var(--surface-soft); color: var(--muted); box-shadow: none; }
    .cleanup-card .icon { width: 28px; height: 28px; color: var(--accent-text); margin-bottom: 9px; }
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
    .list-controls { display: flex; align-items: center; gap: 8px; margin-bottom: 14px; }
    .list-controls input, .list-controls select {
      min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px;
      padding: 7px 10px; color: var(--text); background: var(--surface);
    }
    .list-controls input { min-width: 260px; }
    .list-controls .count { color: var(--muted); font-size: 12px; }
    .services-table th:first-child, .services-table td:first-child {
      width: 42px; text-align: center;
    }
    .services-table tbody tr { cursor: pointer; }
    .service-details {
      margin: 0; padding: 16px 18px 20px; border-radius: 10px 0 0 10px;
      background: var(--surface);
    }
    .service-details h3 { margin: 0 0 7px; font-size: 15px; color: var(--accent-text); }
    .service-detail-header {
      display: flex; align-items: center; justify-content: space-between; gap: 16px;
    }
    .service-detail-header p { margin: 3px 0 0; }
    .service-detail-heading { min-width: 0; }
    .compact-action { min-height: 30px; padding: 5px 10px; font-size: 12px; }
    .service-details p { margin: 5px 0 0; color: var(--muted); line-height: 1.5; }
    .service-detail-grid {
      display: grid; grid-template-columns: 1fr;
      gap: 10px 16px; margin-top: 12px;
    }
    .service-detail-grid span { color: var(--muted); font-size: 11px; }
    .service-detail-grid strong { display: block; margin-top: 3px; font-size: 12px; }
    .content-inspector {
      width: 100%; min-width: 0; display: grid;
      grid-template-columns: minmax(260px, var(--inspector-width)) 6px minmax(0, 1fr);
      align-items: stretch;
    }
    .content-inspector.collapsed { grid-template-columns: 0 0 minmax(0, 1fr); }
    .content-inspector.collapsed .inspector-panel { display: none; }
    .content-inspector.collapsed .inspector-divider { display: none; }
    .inspector-panel {
      min-width: 0; border: 1px solid #e2e8f0; border-right: 0;
      border-radius: 10px 0 0 10px; background: var(--surface);
    }
    .inspector-panel-header {
      min-height: 42px; display: flex; align-items: center; justify-content: space-between;
      gap: 8px; padding: 9px 12px; border-bottom: 1px solid #e2e8f0;
      color: var(--muted); font-size: 11px; font-weight: 700; letter-spacing: .04em;
      text-transform: uppercase;
    }
    .inspector-panel-header button { border: 0; background: transparent; color: var(--muted); cursor: pointer; }
    .inspector-divider {
      width: 6px; cursor: col-resize; touch-action: none; background: var(--surface-soft);
      border-block: 1px solid #e2e8f0;
    }
    .inspector-divider::after {
      content: ""; display: block; width: 2px; height: 38px; margin: 12px 2px;
      border-radius: 999px; background: #c7d0dd;
    }
    .inspector-divider:focus-visible { outline: 2px solid var(--primary); outline-offset: -2px; }
    .inspector-content { overflow: auto; min-width: 0; }
    .app-detail-block { margin-top: 16px; }
    .app-detail-block dt { color: var(--muted); font-size: 11px; }
    .app-detail-block dd { margin: 3px 0 12px; overflow-wrap: anywhere; font-size: 12px; line-height: 1.45; }
    .inspector-reopen {
      position: absolute; left: 0; top: 8px; z-index: 3;
      writing-mode: vertical-rl; transform: rotate(180deg);
      min-height: 36px; border-radius: 8px 0 0 8px;
    }
    .registry-table { table-layout: fixed; }
    .registry-table th:nth-child(1), .registry-table td:nth-child(1) { width: 56px; text-align: center; }
    .registry-table th:nth-child(2), .registry-table td:nth-child(2) { width: 21%; }
    .registry-table th:nth-child(3), .registry-table td:nth-child(3) { width: 17%; }
    .registry-table th:nth-child(4), .registry-table td:nth-child(4) { width: 17%; }
    .registry-table th:nth-child(5), .registry-table td:nth-child(5) { width: 28%; }
    .registry-table th:nth-child(6), .registry-table td:nth-child(6) { width: 112px; text-align: center; }
    .registry-table td, .registry-table th {
      overflow: hidden; text-overflow: ellipsis;
    }
    .registry-table select { display: block; max-width: 180px; margin-top: 6px; }
    .registry-state-actions { display: flex; align-items: center; justify-content: flex-end; gap: 7px; }
    .refresh-row:hover svg, .refresh-row:focus-visible svg { animation: spin .65s linear infinite; }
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
      position: relative;
      color: #6b4f00; background: #fef3d0; border-color: #efd99b;
    }
    .update-button::before {
      content: ""; position: absolute; right: -3px; top: -4px; z-index: 1;
      width: 8px; height: 8px; border-radius: 50%;
      border: 2px solid var(--surface);
      background: #d93025; box-shadow: 0 0 0 0 rgba(217, 48, 37, .42);
      animation: update-pulse 1.8s ease-out infinite;
    }
    .button-busy {
      position: relative; min-width: 112px; pointer-events: none;
    }
    .button-busy::after {
      content: ""; display: inline-block; width: 12px; height: 12px;
      margin-left: 7px; vertical-align: -2px; border-radius: 50%;
      border: 2px solid color-mix(in srgb, currentColor 35%, transparent);
      border-top-color: currentColor; animation: spin .75s linear infinite;
    }
    @keyframes update-pulse {
      0% { box-shadow: 0 0 0 0 rgba(217, 48, 37, .42); }
      70% { box-shadow: 0 0 0 7px rgba(217, 48, 37, 0); }
      100% { box-shadow: 0 0 0 0 rgba(217, 48, 37, 0); }
    }
    table { width: 100%; border-collapse: separate; border-spacing: 0; overflow: hidden; border-radius: 10px; background: var(--surface); }
    th { padding: 10px 12px; text-align: left; color: var(--muted); background: var(--surface-soft); font-size: 12px; font-weight: 650; }
    th { border-bottom: 2px solid color-mix(in srgb, var(--primary) 28%, transparent); }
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
    .wizard {
      max-width: 760px; margin: 0 auto; padding: 26px;
      background: var(--surface); border-radius: 14px;
      box-shadow: 0 8px 28px rgba(24, 34, 48, .08);
    }
    .wizard-progress {
      display: grid; grid-template-columns: repeat(7, 1fr);
      gap: 5px; margin-bottom: 22px;
    }
    .wizard-progress span { height: 4px; border-radius: 999px; background: #dfe5ed; }
    .wizard-progress span.complete {
      background: linear-gradient(90deg, var(--primary-hover), var(--primary));
    }
    .wizard-step { color: var(--accent-text); font-size: 12px; font-weight: 650; }
    .wizard h2 { margin: 8px 0; font-size: 23px; letter-spacing: -.02em; }
    .wizard > p { color: var(--muted); line-height: 1.6; max-width: 620px; }
    .wizard-choices {
      display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px; margin: 22px 0;
    }
    .wizard-choice {
      min-height: 92px; border: 1px solid #cfd7e3; border-radius: 10px;
      padding: 16px; text-align: left; color: var(--text); background: var(--surface);
      cursor: pointer;
      transition: border-color .16s ease, background .16s ease, box-shadow .16s ease;
    }
    .wizard-choice:hover {
      border-color: #92b4ec; box-shadow: 0 4px 14px rgba(24, 34, 48, .08);
    }
    .wizard-choice.active {
      border-color: var(--primary); background: var(--primary-soft); color: var(--accent-text);
    }
    .wizard-actions {
      display: flex; justify-content: space-between; align-items: center;
      margin-top: 22px;
    }
    .wizard-review { margin-top: 18px; display: grid; gap: 8px; }
    .wizard-review div {
      padding: 10px 12px; border-radius: 8px; background: var(--surface-soft);
    }
    .setup-complete { max-width: 1100px; }
    .setup-complete-header {
      display: flex; align-items: flex-start; justify-content: space-between; gap: 18px;
      margin-bottom: 22px;
    }
    .complete-mark {
      display: inline-flex; align-items: center; gap: 8px; color: #137333;
      font-weight: 700; font-size: 13px;
    }
    .complete-mark svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.8; }
    .device-map {
      display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px;
      position: relative; margin: 22px 0; padding-top: 42px;
    }
    .device-map::before {
      content: ""; position: absolute; top: 20px; left: 12%; right: 12%;
      border-top: 2px solid color-mix(in srgb, var(--primary) 32%, #dfe5ed);
    }
    .device-node {
      min-width: 0; padding: 18px 16px; border-radius: 12px;
      background: var(--surface-soft); border: 1px solid #dfe5ed; position: relative;
    }
    .device-node::before {
      content: ""; position: absolute; top: -23px; left: 50%; height: 22px;
      border-left: 2px solid color-mix(in srgb, var(--primary) 32%, #dfe5ed);
    }
    .device-node-icon { width: 36px; height: 36px; margin-bottom: 12px; color: var(--accent-text); }
    .device-node-icon svg { width: 100%; height: 100%; fill: none; stroke: currentColor; stroke-width: 1.6; }
    .device-node h3 { margin-bottom: 5px; font-size: 13px; }
    .device-node p { font-size: 12px; overflow-wrap: anywhere; }
    .device-detail-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    .device-detail-list div { padding: 10px 12px; border-radius: 8px; background: var(--surface-soft); }
    .device-detail-list span { display: block; color: var(--muted); font-size: 11px; }
    .device-detail-list strong { display: block; margin-top: 3px; font-size: 12px; overflow-wrap: anywhere; }
    .palette-layer { position: fixed; inset: 0; z-index: 20; display: flex; justify-content: center; align-items: flex-start; padding-top: 64px; background: rgba(32, 33, 36, .04); }
    .palette {
      width: min(760px, calc(100vw - 80px)); max-height: calc(100vh - 130px);
      display: flex; flex-direction: column; padding: 20px; background: var(--surface);
      border-radius: 14px;
      border-top: 3px solid color-mix(in srgb, var(--primary) 48%, transparent);
      box-shadow: 0 22px 65px rgba(24, 34, 48, .25), 0 3px 12px rgba(24, 34, 48, .12);
    }
    .palette header { align-items: center; }
    .palette h2 { margin: 0; font-size: 17px; }
    .palette-content { margin: 14px 0; max-height: 45vh; overflow: auto; color: var(--muted); white-space: pre-wrap; line-height: 1.55; font-family: "Cascadia Code", Consolas, monospace; font-size: 12px; }
    .palette .actions { display: flex; gap: 8px; justify-content: flex-end; }
    kbd { color: var(--muted); background: var(--surface-soft); border-radius: 4px; padding: 3px 6px; font-size: 11px; }
    @media (max-width: 1050px) {
      .cleanup-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .overview-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .power-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .app-store-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .device-map { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 820px) {
      .shell { grid-template-columns: 210px minmax(0, 1fr); }
      main { padding: 24px 20px; }
      .cleanup-grid, .overview-grid, .power-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .content-inspector { grid-template-columns: minmax(240px, 42%) 6px minmax(0, 1fr); }
      .device-map, .device-detail-list { grid-template-columns: 1fr; }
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
    this.serviceQuery = localStorage.getItem("wt-filter-serviceQuery") || "";
    this.serviceState = localStorage.getItem("wt-filter-serviceState") || "";
    this.serviceSearchField = localStorage.getItem("wt-filter-serviceSearchField") || "name";
    this.selectedServiceName = "";
    this.registryQuery = localStorage.getItem("wt-filter-registryQuery") || "";
    this.registryStatus = localStorage.getItem("wt-filter-registryStatus") || "";
    this.registrySearchField = localStorage.getItem("wt-filter-registrySearchField") || "name";
    this.appQuery = localStorage.getItem("wt-filter-appQuery") || "";
    this.appCategory = localStorage.getItem("wt-filter-appCategory") || "";
    this.appSearchField = localStorage.getItem("wt-filter-appSearchField") || "name";
    this.appData = null;
    this.appDataLoading = false;
    this.appPage = 1;
    this.appPageSize = 12;
    this.appDetailsLoading = false;
    this.appLiveLoading = "";
    this.appSamples = new Map();
    this.serviceSamples = new Map();
    this.serviceLiveLoading = "";
    this.servicePage = 1;
    this.servicePageSize = 20;
    this.inspectorOpen = true;
    this.inspectorWidth = Number.parseInt(
      localStorage.getItem("wt-inspector-width") || "320",
      10,
    );
    this.selectedAppName = "";
    this.editingSetup = false;
    this.activityLimit = Number.parseInt(
      localStorage.getItem("wt-activity-limit") || "100",
      10,
    );
    this.activityOpen = false;
    this.activityActive = false;
    this.activityTimer = 0;
    try {
      this.activityLog = JSON.parse(
        localStorage.getItem("wt-activity-log") || "[]",
      );
    } catch (_error) {
      this.activityLog = [];
    }
    this.appFirewall = new Map();
    this.appUsageDays = Number.parseInt(localStorage.getItem("wt-app-usage-days") || "7", 10);
    this.metricMode = localStorage.getItem("wt-metric-mode") || "avg";
    this.updateInfo = null;
    this.updateChecking = false;
    this.updateInstalling = false;
    this.palette = null;
    this.setupStep = 0;
    this.setupReview = null;
    this.settingsOpen = false;
    this.themeMode = localStorage.getItem("wt-theme") || "system";
    this.accent = localStorage.getItem("wt-accent") || "blue";
    this.systemTheme = window.matchMedia("(prefers-color-scheme: dark)");
    this.appVersion = "";
    this.loadSequence = 0;
    this.systemThemeChanged = () => {
      if (this.themeMode === "system") this.applyAppearance();
    };
    this.handleKey = (event) => {
      if (!this.palette) return;
      if (event.key === "Escape") this.cancelPalette();
      if (event.key === "Enter") this.confirmPalette();
    };
  }

  connectedCallback() {
    super.connectedCallback();
    this.applyAppearance();
    this.systemTheme.addEventListener?.("change", this.systemThemeChanged);
    window.addEventListener("keydown", this.handleKey);
    const start = () => {
      this.load(this.page);
      window.pywebview.api.app_version()
        .then((version) => { this.appVersion = version; })
        .catch(() => {});
    };
    if (window.pywebview?.api) start();
    else window.addEventListener("pywebviewready", start, { once: true });
    const check = () => {
      if (window.pywebview?.api) this.checkForUpdates();
      else window.addEventListener("pywebviewready", () => this.checkForUpdates(), { once: true });
    };
    check();
  }

  disconnectedCallback() {
    window.clearTimeout(this.activityTimer);
    window.removeEventListener("keydown", this.handleKey);
    this.systemTheme.removeEventListener?.("change", this.systemThemeChanged);
    super.disconnectedCallback();
  }

  updated(changed) {
    if (changed.has("status") || changed.has("error")) {
      const message = this.error || this.status;
      if (
        message
        && message !== this.lastActivityMessage
      ) {
        this.lastActivityMessage = message;
        const level = this.error
          ? "error"
          : /complete|completed|saved|updated|up to date|refreshed|loaded/i.test(message)
            ? "success"
            : "info";
        this.recordActivity(message, level);
      }
    }
  }

  recordActivity(message, level) {
    const entry = {
      at: new Date().toISOString(),
      level,
      message,
    };
    this.activityLog = [...this.activityLog, entry].slice(-this.activityLimit);
    localStorage.setItem("wt-activity-log", JSON.stringify(this.activityLog));
    this.activityActive = true;
    window.clearTimeout(this.activityTimer);
    this.activityTimer = window.setTimeout(() => {
      this.activityActive = false;
    }, 1800);
  }

  setActivityLimit(limit) {
    this.activityLimit = limit;
    localStorage.setItem("wt-activity-limit", String(limit));
    this.activityLog = this.activityLog.slice(-limit);
    localStorage.setItem("wt-activity-log", JSON.stringify(this.activityLog));
  }

  showActivity() {
    this.activityOpen = !this.activityOpen;
  }

  toggleInspector() {
    this.inspectorOpen = !this.inspectorOpen;
  }

  startInspectorResize(event) {
    event.preventDefault();
    const startX = event.clientX;
    const startWidth = this.inspectorWidth;
    const move = (moveEvent) => {
      this.inspectorWidth = Math.max(260, Math.min(560, startWidth + moveEvent.clientX - startX));
      localStorage.setItem("wt-inspector-width", String(this.inspectorWidth));
    };
    const stop = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", stop);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", stop);
  }

  resizeInspectorWithKeyboard(event) {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    event.preventDefault();
    this.inspectorWidth = Math.max(
      260,
      Math.min(560, this.inspectorWidth + (event.key === "ArrowRight" ? 16 : -16)),
    );
    localStorage.setItem("wt-inspector-width", String(this.inspectorWidth));
  }

  clearActivity() {
    this.activityLog = [];
    localStorage.setItem("wt-activity-log", "[]");
  }

  clearSavedFilters() {
    for (const key of [
      "serviceQuery", "serviceState", "serviceSearchField",
      "registryQuery", "registryStatus", "registrySearchField",
      "appQuery", "appCategory", "appSearchField",
    ]) {
      localStorage.removeItem(`wt-filter-${key}`);
    }
    this.serviceQuery = "";
    this.serviceState = "";
    this.serviceSearchField = "name";
    this.registryQuery = "";
    this.registryStatus = "";
    this.registrySearchField = "name";
    this.appQuery = "";
    this.appCategory = "";
    this.appSearchField = "name";
    this.status = "Saved list filters were reset.";
    this.requestUpdate();
  }

  applyAppearance() {
    const dark = this.themeMode === "dark"
      || this.themeMode === "system" && this.systemTheme.matches;
    this.setAttribute("data-theme", dark ? "dark" : "light");
    const swatches = {
      blue: ["#0b57d0", "#0849af", "#dce8ff", "#193a68", "#8ab4f8"],
      indigo: ["#5b5bd6", "#4646b8", "#e8e8ff", "#34346f", "#b8b7ff"],
      teal: ["#087f8c", "#066772", "#dcf5f7", "#17464d", "#7bd5dc"],
    };
    const [primary, hover, lightSoft, darkSoft, darkText] = swatches[this.accent] || swatches.blue;
    this.style.setProperty("--primary", primary);
    this.style.setProperty("--primary-hover", hover);
    this.style.setProperty("--primary-soft", dark ? darkSoft : lightSoft);
    this.style.setProperty("--accent-text", dark ? darkText : primary);
  }

  setTheme(themeMode) {
    this.themeMode = themeMode;
    localStorage.setItem("wt-theme", themeMode);
    this.settingsOpen = false;
    this.applyAppearance();
  }

  setAccent(accent) {
    this.accent = accent;
    localStorage.setItem("wt-accent", accent);
    this.settingsOpen = false;
    this.applyAppearance();
  }

  setListFilter(key, value) {
    this[key] = value;
    localStorage.setItem(`wt-filter-${key}`, value);
    if (key.startsWith("app")) {
      this.appPage = 1;
      queueMicrotask(() => this.ensureAppPageDetails());
    }
    if (key.startsWith("service")) this.servicePage = 1;
    this.requestUpdate();
  }

  async load(page) {
    const sequence = ++this.loadSequence;
    this.page = page;
    this.loading = true;
    this.error = "";
    this.status = `Loading ${page}...`;
    this.selected = new Set();
    this.bulkOption = "";
    if (page === "Cleanup") this.appData = null;
    if (page === "Setup") {
      this.setupStep = 0;
      this.setupReview = null;
      this.editingSetup = false;
    }
    try {
      this.data = await window.pywebview.api.load_page(page);
      if (sequence !== this.loadSequence || this.page !== page) return;
      this.status = `Loaded ${page}.`;
      if (page === "Apps") this.ensureAppPageDetails();
      if (
        page === "Services"
        && !this.selectedServiceName
        && this.data?.items?.length
      ) {
        this.selectedServiceName = this.data.items[0].name;
      }
    } catch (error) {
      if (sequence !== this.loadSequence || this.page !== page) return;
      this.error = String(error);
      this.status = `${page} failed.`;
    } finally {
      this.loading = false;
    }
  }

  async refresh(page) {
    const sequence = ++this.loadSequence;
    this.page = page;
    this.loading = true;
    this.error = "";
    this.status = `Refreshing ${page}...`;
    try {
      this.data = await window.pywebview.api.refresh_page(page);
      if (sequence !== this.loadSequence || this.page !== page) return;
      this.status = `Refreshed ${page}.`;
      if (page === "Apps") this.ensureAppPageDetails();
    } catch (error) {
      if (sequence !== this.loadSequence || this.page !== page) return;
      this.error = String(error);
      this.status = `${page} refresh failed.`;
    } finally {
      if (sequence === this.loadSequence) this.loading = false;
    }
  }

  async loadAppDetails(apps) {
    const names = apps.map((app) => app.name);
    if (!names.length || this.appDetailsLoading) return;
    this.appDetailsLoading = true;
    try {
      const result = await window.pywebview.api.app_details(names);
      const detailed = new Map(
        (result.packages || []).map((item) => [item.name.toLowerCase(), item]),
      );
      this.data.packages = (this.data.packages || []).map((item) =>
        detailed.has(item.name.toLowerCase())
          ? { ...item, ...detailed.get(item.name.toLowerCase()) }
          : item
      );
      await this.loadAppHistories(names);
      this.requestUpdate();
    } catch (error) {
      this.error = String(error);
    } finally {
      this.appDetailsLoading = false;
    }
  }

  async loadAppHistories(names) {
    if (!names.length) return;
    const history = await window.pywebview.api.app_live_histories(
      names,
      this.appUsageDays,
    );
    for (const name of names) {
      const samples = history.samples?.[name] || [];
      if (samples.length) this.appSamples.set(name, samples);
    }
    this.appSamples = new Map(this.appSamples);
  }

  async setAppUsageDays(days) {
    this.appUsageDays = days;
    localStorage.setItem("wt-app-usage-days", String(days));
    const apps = this.data?.packages || [];
    await this.loadAppHistories(apps.slice(
      (this.appPage - 1) * this.appPageSize,
      this.appPage * this.appPageSize,
    ).map((app) => app.name));
    this.requestUpdate();
  }

  setMetricMode(mode) {
    this.metricMode = mode;
    localStorage.setItem("wt-metric-mode", mode);
    this.requestUpdate();
  }

  async sampleAppUsage(app) {
    if (this.appLiveLoading) return;
    this.appLiveLoading = app.name;
    try {
      const sample = await window.pywebview.api.app_live(app.name);
      const history = this.appSamples.get(app.name) || [];
      this.appSamples.set(app.name, [...history, sample].slice(-20));
      this.appSamples = new Map(this.appSamples);
      this.status = `${app.manifest_display_name || app.name}: sampled at ${new Date(sample.sampled_at).toLocaleTimeString()}.`;
    } catch (error) {
      this.error = String(error);
      this.status = "Live sample failed.";
    } finally {
      this.appLiveLoading = "";
    }
  }

  async sampleServiceUsage(service) {
    if (this.serviceLiveLoading) return;
    this.serviceLiveLoading = service.name;
    try {
      const sample = await window.pywebview.api.service_live(service.name);
      const history = this.serviceSamples.get(service.name) || [];
      this.serviceSamples.set(service.name, [...history, sample].slice(-20));
      this.serviceSamples = new Map(this.serviceSamples);
    } catch (error) {
      this.error = "";
      this.status = "CPU/memory sample is not currently available for this service.";
    } finally {
      this.serviceLiveLoading = "";
    }
  }

  async showAppNetwork(app) {
    try {
      let firewall = this.appFirewall.get(app.name);
      if (!firewall) {
        firewall = await window.pywebview.api.app_firewall(app.name);
        this.appFirewall.set(app.name, firewall);
      }
      const nextBlocked = !firewall.blocked;
      this.openPalette(
        `${nextBlocked ? "Block" : "Allow"} outbound network access`,
        [
          app.manifest_display_name || app.name,
          "",
          `Current state: ${firewall.blocked ? "Blocked by Windows Tweaks" : "Not blocked by Windows Tweaks"}`,
          `Executables: ${(firewall.executables || []).join(", ") || "None reported"}`,
          `Existing rules: ${(firewall.rules || []).length}`,
          "",
          nextBlocked
            ? "This creates reversible outbound-block firewall rules for the packaged executables."
            : "This removes only the outbound-block rules created by Windows Tweaks for this package.",
        ].join("\n"),
        "app_firewall",
        { name: app.name, blocked: nextBlocked },
      );
    } catch (error) {
      this.error = "";
      this.status = "Firewall details are temporarily unavailable for this package.";
    }
  }

  ensureAppPageDetails() {
    const apps = this.data?.packages || [];
    const start = (this.appPage - 1) * this.appPageSize;
    const pageApps = apps.slice(start, start + this.appPageSize);
    this.loadAppDetails(
      pageApps.filter((app) =>
        !app.manifest_display_name
        && !app.manifest_logo_base64
        && !app.install_size_bytes
      ),
    );
  }

  async perform(action, payload = {}) {
    if (action === "update") this.updateInstalling = true;
    try {
      this.loading = true;
      this.error = "";
      const result = await window.pywebview.api.perform(action, payload);
      this.status = result.message || "Operation complete.";
      if (action === "app_firewall") {
        this.appFirewall.delete(payload.name);
        this.appFirewall = new Map(this.appFirewall);
      }
      if (action === "save_setup") this.editingSetup = false;
      if (result.update_not_needed) this.updateInfo = null;
      if (result.restart_required) {
        this.status = "Update is running in the background. The GUI will close and restart shortly.";
        window.setTimeout(async () => {
          try {
            await window.pywebview.api.restart();
          } catch (error) {
            this.error = "";
            this.status = "Update completed, but the automatic restart could not be started. Reopen Windows Tweaks manually.";
          }
        }, 600);
        return result;
      }
      await this.load(this.page);
      return result;
    } catch (error) {
      if (action === "update") {
        this.error = "";
        this.status = "Update could not start automatically. Your current installation was left unchanged.";
      } else {
        this.error = String(error);
        this.status = "Operation failed.";
      }
      return null;
    } finally {
      this.loading = false;
      if (action === "update") this.updateInstalling = false;
    }
  }

  async checkForUpdates(force = false) {
    if (this.updateChecking || this.updateInstalling) return;
    this.updateChecking = true;
    if (!force) {
      try {
        const helperResult = await window.pywebview.api.update_result();
        if (helperResult) {
          this.error = "";
          this.status = helperResult.error
            ? "Update did not finish. Your current installation is still available; try again later."
            : helperResult.message || "Update completed.";
        }
      } catch (error) {
        this.error = "";
      }
    }
    try {
      const result = force
        ? await window.pywebview.api.check_update()
        : await window.pywebview.api.update_notice();
      const relationship = result?.relationship
        || (result?.revisions_differ ? "behind" : "equal");
      this.updateInfo = relationship === "behind" ? result : null;
      if (force) {
        const checkout = result?.checkout || "unknown checkout";
        const local = (result?.current_commit || "").slice(0, 8);
        const remote = (result?.remote_commit || "").slice(0, 8);
        this.status = {
          behind: `Update available on ${result?.branch}: ${local} -> ${remote}. Checkout: ${checkout}`,
          equal: "Windows Tweaks is up to date.",
          ahead: "This installation already contains local changes; no remote update is needed.",
          diverged: "This checkout cannot update automatically. Your current installation was left unchanged.",
          equivalent: "Windows Tweaks is up to date.",
        }[relationship] || `Unable to determine update status for ${checkout}.`;
      }
    } catch (error) {
      this.updateInfo = null;
      if (force) {
        this.error = "";
        this.status = "Update check is temporarily unavailable. Try again later.";
      }
    } finally {
      this.updateChecking = false;
    }
  }

  async openRepository(stargazers = false) {
    try {
      await window.pywebview.api.open_repository(stargazers);
    } catch (error) {
      this.error = String(error);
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
      ["Setup", "sliders", this.data?.setup_saved ? "Choices saved" : "Setup required", "Protect features and review optional removals."],
      ["Registry", "registry", `${this.data?.selected_tweaks || 0} tweaks selected`, "Compare current and suggested values."],
      ["Apps", "apps", `${this.data?.selected_apps || 0} apps selected`, "Keep, protect, or mark apps for removal."],
      ["Services", "services", "Inspect service state", "Review startup, dependencies, and details."],
      ["Visual effects", "visual-effects", "Tune visual performance", "Control animation, dragging, shadows, and fonts."],
      ["Power & sleep", "power", "Tune power behavior", "Choose a plan and set AC/DC inactivity timeouts."],
      ["Startup", "startup", "Review startup entries", "Separate shortcuts and scheduled tasks."],
      ["Cleanup", "cleanup", "Review cleanup categories", "Run supported cleanup operations."],
      ["Registry backups", "backup", `${this.data?.backups || 0} complete`, "Inspect and restore recovery points."],
      ["Audit log", "audit", "Review local history", "See approved operations and results."],
    ];
    return html`<div class="overview-grid">${cards.map(([page, iconName, summary, text]) => html`
      <article class="card overview-card" role="button" tabindex="0"
        aria-label=${`Open ${page}`}
        @click=${() => this.load(page)}
        @keydown=${(event) => {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            this.load(page);
          }
        }}>
        <div class="overview-icon">${icon(iconName)}</div>
        <h3>${page}</h3><p class="overview-summary">${summary}</p><p>${text}</p>
      </article>
    `)}</div>`;
  }

  renderSetup() {
    const preferences = this.data?.preferences || {};
    if (this.data?.setup_saved && !this.editingSetup) {
      const profile = this.data?.device_profile || {};
      const disks = profile.disks || [];
      const selectedPreferences = setupSteps
        .map((step) => `${step.title}: ${Boolean(preferences[step.key]) !== Boolean(step.inverted) ? step.yes : step.no}`);
      return html`
        <div class="wizard setup-complete">
          <div class="setup-complete-header">
            <div>
              <div class="complete-mark">${icon("check")} Setup complete</div>
              <h2>${profile.computer_name || "Your computer"} is ready</h2>
              <p class="muted">Your preferences are saved. Review the device profile below or revisit setup to adjust choices.</p>
            </div>
            <button class="action" @click=${() => {
              this.editingSetup = true;
              this.setupStep = 0;
            }}>Edit setup</button>
          </div>
          <div class="device-map">
            <div class="device-node">
              <div class="device-node-icon">${icon("windows")}</div>
              <h3>Operating system</h3>
              <p>${profile.operating_system || "Windows"}${profile.operating_system_build
                ? ` · build ${profile.operating_system_build}`
                : ""}</p>
            </div>
            <div class="device-node">
              <div class="device-node-icon">${icon("cpu")}</div>
              <h3>Processor</h3>
              <p>${profile.processor || "Not reported"}</p>
              <p>${profile.processor_cores || "—"} cores · ${profile.logical_processors || "—"} threads</p>
            </div>
            <div class="device-node">
              <div class="device-node-icon">${icon("memory")}</div>
              <h3>Memory</h3>
              <p>${formatBytes(profile.memory_bytes)}</p>
            </div>
            <div class="device-node">
              <div class="device-node-icon">${icon("display")}</div>
              <h3>Graphics</h3>
              <p>${(profile.graphics || []).join(", ") || "Not reported"}</p>
            </div>
          </div>
          <div class="device-detail-list">
            <div><span>Manufacturer</span><strong>${profile.manufacturer || "Not reported"}</strong></div>
            <div><span>Model</span><strong>${profile.model || "Not reported"}</strong></div>
            <div><span>Storage</span><strong>${disks.length
              ? disks.map((disk) => `${disk.name || "Drive"} · ${formatBytes(disk.size_bytes)}${disk.media_type ? ` ${disk.media_type}` : ""}`).join(", ")
              : "Not reported"}</strong></div>
            <div><span>Inventory</span><strong>${cacheLabel(profile.inventory_cache) || "Device profile loaded"}</strong></div>
          </div>
          <h3 style="margin: 24px 0 10px">Saved protection choices</h3>
          <div class="wizard-review">${selectedPreferences.map((item) => html`<div>${item}</div>`)}</div>
        </div>
      `;
    }
    if (this.setupStep >= setupSteps.length) {
      return html`
        <div class="wizard">
          <div class="wizard-step">Step ${setupSteps.length + 1} of ${setupSteps.length + 1}</div>
          <h2>Review your setup</h2>
          <p>These choices protect features and select defaults. Nothing changes until you review and apply the resulting tweaks later.</p>
          <div class="wizard-review">
            ${setupSteps.map((step) => {
              const stored = Boolean(preferences[step.key]);
              const yes = step.inverted ? !stored : stored;
              return html`<div><strong>${step.title}</strong><br>${yes ? step.yes : step.no}</div>`;
            })}
            <div><strong>Registry defaults</strong><br>${this.setupReview?.registry_defaults ?? "Reviewing..."} suggested tweaks</div>
            <div><strong>App removals</strong><br>${(this.data.selected_apps || []).length} preserved selections</div>
          </div>
          <div class="wizard-actions">
            <button class="action" @click=${() => { this.setupStep -= 1; }}>Back</button>
            <button class="action primary" @click=${() => this.perform("save_setup", {
              preferences: this.data.preferences,
              selected_apps: this.data.selected_apps || [],
            })}>Save setup</button>
          </div>
        </div>`;
    }
    const step = setupSteps[this.setupStep];
    const stored = Boolean(preferences[step.key]);
    const yesSelected = step.inverted ? !stored : stored;
    const choose = (yes) => {
      this.data.preferences[step.key] = step.inverted ? !yes : yes;
      this.requestUpdate();
    };
    const next = async () => {
      if (this.setupStep < setupSteps.length - 1) {
        this.setupStep += 1;
        return;
      }
      try {
        this.setupReview = await window.pywebview.api.setup_preview(this.data.preferences);
        this.setupStep += 1;
      } catch (error) {
        this.error = String(error);
      }
    };
    return html`
      <div class="wizard">
        <div class="wizard-progress">${setupSteps.map((_item, index) => html`
          <span class=${index <= this.setupStep ? "complete" : ""}></span>
        `)}</div>
        <div class="wizard-step">Step ${this.setupStep + 1} of ${setupSteps.length + 1}</div>
        <h2>${step.title}</h2>
        <p>${step.description}</p>
        <div class="wizard-choices">
          <button class="wizard-choice ${yesSelected ? "active" : ""}" @click=${() => choose(true)}>
            ${step.yes}
          </button>
          <button class="wizard-choice ${!yesSelected ? "active" : ""}" @click=${() => choose(false)}>
            ${step.no}
          </button>
        </div>
        <div class="wizard-actions">
          <button class="action" ?disabled=${this.setupStep === 0}
            @click=${() => { this.setupStep -= 1; }}>Back</button>
          <button class="action primary" @click=${next}>
            ${this.setupStep === setupSteps.length - 1 ? "Review choices" : "Continue"}
          </button>
        </div>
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
      const fields = {
        name: `${row.item.description || ""} ${row.item.id}`,
        description: row.item.description || "",
        id: row.item.id || "",
        value: row.value.name || "",
        path: `${row.item.hive || ""} ${row.item.subkey || ""}`,
        all: `${row.item.description || ""} ${row.item.id || ""} ${row.value.name || ""} ${row.item.hive || ""} ${row.item.subkey || ""}`,
      };
      const text = fields[this.registrySearchField].toLowerCase();
      return (!query || text.includes(query))
        && (!this.registryStatus || row.value.status === this.registryStatus);
    });
    const selectableRows = visibleRows.filter(
      (row) => !(row.item.protected_by || []).length,
    );
    const selectedRows = rows.filter((row) => this.selected.has(row.key));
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
    };
    const setAllIncluded = (selected) => {
      const next = new Set(this.selected);
      for (const row of selectableRows) {
        if (selected) next.add(row.key);
        else next.delete(row.key);
      }
      this.selected = next;
      this.bulkOption = "";
    };
    const setRowValue = async (row, value) => {
      row.value.desired = value;
      this.requestUpdate();
      try {
        await window.pywebview.api.perform("set_registry_values", {
          values: [{
            tweak_id: row.item.id,
            name: row.value.name,
            value,
          }],
        });
        this.status = `Saved option for ${row.item.id}.`;
      } catch (error) {
        this.error = String(error);
        await this.load("Registry");
      }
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
      <div class="toolbar list-controls">
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Registry")}>Refresh</button>
        <input
          type="search"
          placeholder="Filter tweaks or values"
          value=${this.registryQuery}
          @input=${(event) => this.setListFilter("registryQuery", event.target.value)}
          style="min-width: 220px; min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px; padding: 7px 10px;"
        >
        <select @change=${(event) => this.setListFilter("registrySearchField", event.target.value)}>
          <option value="name" ?selected=${this.registrySearchField === "name"}>Name</option>
          <option value="description" ?selected=${this.registrySearchField === "description"}>Description</option>
          <option value="id" ?selected=${this.registrySearchField === "id"}>Tweak ID</option>
          <option value="value" ?selected=${this.registrySearchField === "value"}>Value name</option>
          <option value="path" ?selected=${this.registrySearchField === "path"}>Registry path</option>
          <option value="all" ?selected=${this.registrySearchField === "all"}>All fields</option>
        </select>
        <select @change=${(event) => this.setListFilter("registryStatus", event.target.value)}>
          <option value="">All states</option>
          <option value="differs">Differs</option>
          <option value="already_set">Already set</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </select>
        <span class="muted">${selectedIds.length} tweak${selectedIds.length === 1 ? "" : "s"} selected</span>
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
            <td><div class="registry-state-actions">
              ${stateIcon(row.value.status)}
              <button class="action icon-action refresh-row" aria-label=${`Reset ${row.value.name || "default"} to configured value`}
                title=${`Reset ${row.value.name || "default"} to the configured default`}
                @click=${() => this.perform("reset_registry_value", {
                  tweak_id: row.item.id,
                  name: row.value.name,
                })}>
                ${icon("sync")}
              </button>
            </div></td></tr>
        `)}</tbody>
      </table>`;
  }

  renderInspectorShell(kind, content) {
    return html`
      <aside class="inspector-panel" aria-label=${`${kind} details`}>
        <div class="inspector-panel-header">
          <span>${kind} details</span>
          <button aria-label="Collapse details" title="Collapse details"
            @click=${() => this.toggleInspector()}>${icon("close")}</button>
        </div>
        ${content}
      </aside>
      <div class="inspector-divider" role="separator" tabindex="0"
        aria-label="Resize details panel"
        aria-orientation="vertical"
        aria-valuemin="260" aria-valuemax="560" aria-valuenow=${this.inspectorWidth}
        @pointerdown=${(event) => this.startInspectorResize(event)}
        @keydown=${(event) => this.resizeInspectorWithKeyboard(event)}></div>
    `;
  }

  renderAppInspector(app) {
    if (!app) {
      return html`<div class="service-details"><p>Select an app to inspect its package details.</p></div>`;
    }
    return html`
      <div class="service-details">
        <div class="service-detail-header">
          <div class="service-detail-heading">
            <h3>${appDisplayName(app)}</h3>
            <p>${app.manifest_description || app.description || "No description reported."}</p>
          </div>
        </div>
        <dl class="app-detail-block">
          <dt>Package</dt><dd>${app.name}</dd>
          <dt>Full package name</dt><dd>${app.package_full_name || "Unknown"}</dd>
          <dt>Publisher</dt><dd>${appPublisher(app)}</dd>
          <dt>Version</dt><dd>${app.version || "Unknown"} · ${app.architecture || "Unknown architecture"}</dd>
          <dt>Installed</dt><dd>${app.installed_at || "Unknown"}</dd>
          <dt>Storage</dt><dd>${formatBytes((app.install_size_bytes || 0) + (app.data_size_bytes || 0))}
            across ${app.install_file_count || 0} files</dd>
          <dt>Applications</dt><dd>${(app.applications || []).map((entry) =>
            entry.id || entry.executable).filter(Boolean).join(", ") || "None reported"}</dd>
          <dt>Capabilities</dt><dd>${(app.capabilities || []).join(", ") || "None reported"}</dd>
          <dt>Extensions</dt><dd>${(app.extensions || []).join(", ") || "None reported"}</dd>
          <dt>Dependencies</dt><dd>${(app.dependencies || []).map((entry) =>
            entry.name).join(", ") || "None reported"}</dd>
          <dt>Supported OS</dt><dd>${app.os_min_version || "Unknown"} – ${app.os_max_version_tested || "Unknown"}</dd>
          <dt>Install state</dt><dd>${(app.package_users || []).map((entry) =>
            `${entry.user}: ${entry.state}`).join(", ") || app.package_status || "Unknown"}</dd>
          <dt>Data locations</dt><dd>${(app.data_locations || []).map((entry) =>
            `${entry.name}: ${formatBytes(entry.size_bytes)}, ${entry.file_count || 0} files — ${entry.path}`
          ).join(" · ") || "None reported"}</dd>
        </dl>
      </div>
    `;
  }

  renderApps() {
    const apps = this.data?.packages || [];
    const cache = this.data?.inventory_cache;
    const cacheAge = cache?.checked_at
      ? Math.max(0, Math.floor((Date.now() - new Date(cache.checked_at).getTime()) / 1000))
      : 0;
    const query = this.appQuery.trim().toLowerCase();
    const visible = apps.filter((app) => {
      const fields = {
        name: app.manifest_display_name || app.name || "",
        package: app.name || "",
        description: app.manifest_description || app.description || "",
        publisher: app.manifest_publisher_display_name || app.publisher || "",
        identity: app.package_full_name || app.family || "",
        all: [
          app.manifest_display_name,
          app.name,
          app.manifest_description,
          app.description,
          app.manifest_publisher_display_name,
          app.publisher,
          app.package_full_name,
          app.family,
          app.version,
          ...(app.capabilities || []),
          ...(app.extensions || []),
          ...(app.dependencies || []).map((item) => item.name),
        ].filter(Boolean).join(" "),
      };
      const text = fields[this.appSearchField].toLowerCase();
      return (!query || text.includes(query))
        && (!this.appCategory
          || app.is_new && this.appCategory === "new"
          || !app.is_new && app.classification === this.appCategory);
    });
    const pageCount = Math.max(1, Math.ceil(visible.length / this.appPageSize));
    this.appPage = Math.min(this.appPage, pageCount);
    const start = (this.appPage - 1) * this.appPageSize;
    const pageApps = visible.slice(start, start + this.appPageSize);
    const selectedApp = pageApps.find((app) => app.name === this.selectedAppName)
      || pageApps[0];
    return html`
      <div class="list-controls">
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Apps")}>Refresh</button>
        <input type="search" placeholder="Search apps" value=${this.appQuery}
          @input=${(event) => this.setListFilter("appQuery", event.target.value)}>
        <select @change=${(event) => this.setListFilter("appSearchField", event.target.value)}>
          <option value="name" ?selected=${this.appSearchField === "name"}>Display name</option>
          <option value="package" ?selected=${this.appSearchField === "package"}>Package name</option>
          <option value="description" ?selected=${this.appSearchField === "description"}>Description</option>
          <option value="publisher" ?selected=${this.appSearchField === "publisher"}>Publisher</option>
          <option value="identity" ?selected=${this.appSearchField === "identity"}>Package identity</option>
          <option value="all" ?selected=${this.appSearchField === "all"}>All fields</option>
        </select>
        <select @change=${(event) => this.setListFilter("appCategory", event.target.value)}>
          <option value="">All categories</option>
          <option value="new">New</option>
          <option value="recommended">Recommended</option>
          <option value="candidate">Candidate</option>
          <option value="protected">Protected</option>
          <option value="other">Other</option>
        </select>
        <select aria-label="Usage history range"
          @change=${(event) => this.setAppUsageDays(Number.parseInt(event.target.value, 10))}>
          <option value="7" ?selected=${this.appUsageDays === 7}>Usage: 7 days</option>
          <option value="30" ?selected=${this.appUsageDays === 30}>Usage: 30 days</option>
          <option value="90" ?selected=${this.appUsageDays === 90}>Usage: 90 days</option>
        </select>
        <select aria-label="Metric aggregation"
          @change=${(event) => this.setMetricMode(event.target.value)}>
          <option value="avg" ?selected=${this.metricMode === "avg"}>Metrics: Average</option>
          <option value="min" ?selected=${this.metricMode === "min"}>Metrics: Minimum</option>
          <option value="max" ?selected=${this.metricMode === "max"}>Metrics: Maximum</option>
        </select>
        <span class="count">${visible.length} of ${apps.length} apps</span>
        <span class="count">Page ${this.appPage} of ${pageCount}</span>
        <button class="action" ?disabled=${this.appPage <= 1 || this.appDetailsLoading}
          @click=${async () => { this.appPage -= 1; await this.loadAppDetails(
            visible.slice((this.appPage - 1) * this.appPageSize, this.appPage * this.appPageSize)
          ); }}>
          Previous
        </button>
        <button class="action" ?disabled=${this.appPage >= pageCount || this.appDetailsLoading}
          @click=${async () => { this.appPage += 1; await this.loadAppDetails(
            visible.slice((this.appPage - 1) * this.appPageSize, this.appPage * this.appPageSize)
          ); }}>
          Next
        </button>
        ${this.appDetailsLoading ? html`<span class="count">Loading page details...</span>` : ""}
        ${cache ? html`
          <span class="count">
            ${cache.cached ? "Cached" : "Fresh"} · ${cacheAge < 60
              ? `${cacheAge}s`
              : `${Math.floor(cacheAge / 60)}m`} old
            · refreshes after ${cache.ttl_seconds / 60}m
          </span>
        ` : ""}
      </div>
      <div class="content-inspector ${this.inspectorOpen ? "" : "collapsed"}"
        style=${`--inspector-width: ${this.inspectorWidth}px; position: relative`}>
        ${this.renderInspectorShell("App", this.renderAppInspector(selectedApp))}
        <div class="inspector-content">
          ${this.inspectorOpen ? "" : html`
            <button class="action inspector-reopen" @click=${() => this.toggleInspector()}>
              Details
            </button>`}
      <div class="app-store-grid">${pageApps.map((app) => {
        const display = appDisplayName(app);
        const samples = this.appSamples.get(app.name) || [];
        const latest = samples.at(-1);
        const cpuMetric = metricValue(samples, "cpu_percent", this.metricMode);
        const memoryMetric = metricValue(samples, "memory_bytes", this.metricMode);
        return html`
      <article class="card app-card ${selectedApp?.name === app.name ? "selected" : ""}"
        tabindex="0" aria-label=${`Inspect ${display}`}
        @click=${() => { this.selectedAppName = app.name; this.inspectorOpen = true; }}
        @keydown=${(event) => {
          if (event.target === event.currentTarget
            && (event.key === "Enter" || event.key === " ")) {
            event.preventDefault();
            this.selectedAppName = app.name;
            this.inspectorOpen = true;
          }
        }}>
        ${app.is_new ? html`<span class="new-indicator" title="New since the previous app inventory"
          aria-label="New app"></span>` : ""}
        <div class="app-identity">
          <div class="app-icon" style=${`--app-color: ${appColor(app.name)}`}>
            ${app.manifest_logo_base64
              ? html`<img src=${`data:${app.manifest_logo_mime || "image/png"};base64,${app.manifest_logo_base64}`} alt="">`
              : appInitials(app)}
          </div>
          <div class="app-name">
            <h3>${display}</h3>
            <small class="app-publisher">
              <span class="publisher-mark" title=${appPublisher(app)} aria-label=${`Publisher: ${appPublisher(app)}`}>
                ${publisherIcon(app)}
              </span>
              ${app.classification === "protected" ? "Protected" : app.classification}
            </small>
          </div>
        </div>
        <p class="app-summary">${app.manifest_description || app.description || "No description reported."}</p>
        <div class="app-stats">
          <span>${formatBytes((app.install_size_bytes || 0) + (app.data_size_bytes || 0))}</span>
          <span>${latest?.running ? `${latest.process_count} running` : "Idle"}</span>
          <span>${cpuMetric === null ? "No CPU history" : `${cpuMetric.toFixed(1)}% CPU`}</span>
          <span>${memoryMetric === null ? "No memory history" : `${Math.round(memoryMetric / 1048576)} MB`}</span>
        </div>
        <div class="app-actions">
          <button class="action icon-action ${this.appLiveLoading === app.name ? "button-busy" : ""}"
            ?disabled=${Boolean(this.appLiveLoading)}
            aria-label="Sample app usage" title="Sample CPU, memory, and disk usage"
            @click=${(event) => { event.stopPropagation(); this.sampleAppUsage(app); }}>
            ${icon("sync")}
          </button>
          <button class="action icon-action" aria-label="Network access" title="Review network access"
            @click=${(event) => { event.stopPropagation(); this.showAppNetwork(app); }}>
            ${icon("network")}
          </button>
          <button class="action icon-action" aria-label="Keep app" title="Keep app"
            @click=${(event) => { event.stopPropagation(); this.perform("app_decision", { names: [app.name], decision: "deselect" }); }}>
            ${icon("check")}
          </button>
          <button class="action icon-action" aria-label="Always keep app" title="Always keep app"
            @click=${(event) => { event.stopPropagation(); this.perform("app_decision", { names: [app.name], decision: "protect" }); }}>
            ${icon("shield")}
          </button>
          <button class="action icon-action" aria-label="Mark app for removal"
            title=${app.protected_by ? `Protected: ${app.protected_by}` : "Mark for removal"}
            ?disabled=${Boolean(app.protected_by)}
            @click=${(event) => { event.stopPropagation(); this.perform("app_decision", { names: [app.name], decision: "select" }); }}>
            ${icon("trash")}
          </button>
        </div>
      </article>
      `})}</div>
        </div>
      </div>
      <div class="pagination">
        <button class="action" ?disabled=${this.appPage <= 1 || this.appDetailsLoading}
          @click=${async () => { this.appPage -= 1; await this.loadAppDetails(
            visible.slice((this.appPage - 1) * this.appPageSize, this.appPage * this.appPageSize)
          ); }}>
          Previous
        </button>
        <span class="muted">Page ${this.appPage} of ${pageCount} · Showing ${start + 1}-${Math.min(start + this.appPageSize, visible.length)} of ${visible.length}</span>
        <button class="action" ?disabled=${this.appPage >= pageCount || this.appDetailsLoading}
          @click=${async () => { this.appPage += 1; await this.loadAppDetails(
            visible.slice((this.appPage - 1) * this.appPageSize, this.appPage * this.appPageSize)
          ); }}>
          Next
        </button>
      </div>`;
  }

  renderServices() {
    const items = this.data?.items || [];
    const query = this.serviceQuery.trim().toLowerCase();
    const visible = items.filter((item) => {
      const fields = {
        name: item.display_name || item.name || "",
        service: item.name || "",
        description: item.description || "",
        dependencies: (item.dependencies || []).join(" "),
        all: [
          item.display_name,
          item.name,
          item.description,
          ...(item.dependencies || []),
        ].filter(Boolean).join(" "),
      };
      const text = fields[this.serviceSearchField].toLowerCase();
      return (!query || text.includes(query))
        && (!this.serviceState || item.state?.toLowerCase() === this.serviceState);
    });
    const pageCount = Math.max(1, Math.ceil(visible.length / this.servicePageSize));
    this.servicePage = Math.min(this.servicePage, pageCount);
    const start = (this.servicePage - 1) * this.servicePageSize;
    const pageItems = visible.slice(start, start + this.servicePageSize);
    const selected = visible.find((item) => item.name === this.selectedServiceName);
    const selectedSamples = selected
      ? this.serviceSamples.get(selected.name) || []
      : [];
    const latestServiceSample = selectedSamples.at(-1);
    const serviceDetail = selected ? html`
      <article class="service-details">
        <div class="service-detail-header">
          <div class="service-detail-heading">
            <h3>${selected.display_name || selected.name}</h3>
            <p>${selected.description || "No description reported."}</p>
          </div>
          <button class="action compact-action ${this.serviceLiveLoading === selected.name ? "button-busy" : ""}"
            ?disabled=${Boolean(this.serviceLiveLoading)}
            @click=${() => this.sampleServiceUsage(selected)}>
            ${this.serviceLiveLoading === selected.name ? "Sampling" : "Sample CPU"}
          </button>
        </div>
        <div class="service-detail-grid">
          <div><span>Name</span><strong>${selected.name}</strong></div>
          <div><span>Type</span><strong>${selected.service_type || "Unknown"}</strong></div>
          <div><span>Dependencies</span><strong>${(selected.dependencies || []).join(", ") || "None"}</strong></div>
          <div><span>Compatibility</span><strong>${selected.compatibility?.reason || "Available"}</strong></div>
          <div><span>Process</span><strong>${selected.process_id
            ? `${selected.process_id}${selected.shared_process ? " · shared host" : ""}`
            : "Not running"}</strong></div>
          <div><span>Memory</span><strong>${Math.round((selected.memory_bytes || 0) / 1048576)} MB</strong></div>
          <div><span>Executable</span><strong>${selected.executable_bytes
            ? `${Math.round(selected.executable_bytes / 1048576)} MB`
            : "Not reported"}</strong></div>
        </div>
        <p class="muted">${latestServiceSample
          ? latestServiceSample.shared_process
            ? "Shared host process: CPU/memory may include other services."
            : "Process usage sampled."
          : "CPU requires a one-second on-demand sample."}</p>
        ${latestServiceSample ? html`
          <div class="spark-grid">
            <div>
              <strong>CPU ${latestServiceSample.cpu_percent == null ? "—" : `${latestServiceSample.cpu_percent.toFixed(1)}%`}</strong>
              ${sparkline(selectedSamples.map((item) => item.cpu_percent), "#0b57d0")}
            </div>
            <div>
              <strong>Memory ${latestServiceSample.memory_bytes == null ? "—" : `${Math.round(latestServiceSample.memory_bytes / 1048576)} MB`}</strong>
              ${sparkline(selectedSamples.map((item) => item.memory_bytes), "#087f8c")}
            </div>
            <div>
              <strong>Executable ${latestServiceSample.executable_bytes == null ? "—" : `${Math.round(latestServiceSample.executable_bytes / 1048576)} MB`}</strong>
              ${sparkline(selectedSamples.map((item) => item.executable_bytes), "#7c3aed")}
            </div>
          </div>
        ` : ""}
      </article>
    ` : html``;
    return html`
      <div class="service-controls list-controls">
        <input type="search" placeholder="Search services" value=${this.serviceQuery}
          @input=${(event) => this.setListFilter("serviceQuery", event.target.value)}>
        <select @change=${(event) => this.setListFilter("serviceSearchField", event.target.value)}>
          <option value="name" ?selected=${this.serviceSearchField === "name"}>Display name</option>
          <option value="service" ?selected=${this.serviceSearchField === "service"}>Service name</option>
          <option value="description" ?selected=${this.serviceSearchField === "description"}>Description</option>
          <option value="dependencies" ?selected=${this.serviceSearchField === "dependencies"}>Dependencies</option>
          <option value="all" ?selected=${this.serviceSearchField === "all"}>All fields</option>
        </select>
        <select @change=${(event) => this.setListFilter("serviceState", event.target.value)}>
          <option value="">All states</option>
          <option value="running">Running</option>
          <option value="stopped">Stopped</option>
        </select>
        <select aria-label="Metric aggregation"
          @change=${(event) => this.setMetricMode(event.target.value)}>
          <option value="avg" ?selected=${this.metricMode === "avg"}>Metrics: Average</option>
          <option value="min" ?selected=${this.metricMode === "min"}>Metrics: Minimum</option>
          <option value="max" ?selected=${this.metricMode === "max"}>Metrics: Maximum</option>
        </select>
        <span class="muted">${visible.length} of ${items.length} services</span>
        <span class="muted">Page ${this.servicePage} of ${pageCount}</span>
        <button class="action" ?disabled=${this.servicePage <= 1}
          @click=${() => { this.servicePage -= 1; }}>Previous</button>
        <button class="action" ?disabled=${this.servicePage >= pageCount}
          @click=${() => { this.servicePage += 1; }}>Next</button>
        <span class="spacer"></span>
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Services")}>Refresh</button>
      </div>
      <div class="content-inspector ${this.inspectorOpen ? "" : "collapsed"}"
        style=${`--inspector-width: ${this.inspectorWidth}px; position: relative`}>
        ${this.renderInspectorShell("Service", serviceDetail)}
        <div class="inspector-content">
          ${this.inspectorOpen ? "" : html`
            <button class="action inspector-reopen" @click=${() => this.toggleInspector()}>
              Details
            </button>`}
      <table class="services-table"><thead><tr><th></th><th>Service</th><th>Startup</th><th>State</th><th>CPU ${this.metricMode}</th><th>Memory ${this.metricMode}</th><th>Dependencies</th><th></th></tr></thead>
      <tbody>${pageItems.map((item) => {
        const samples = this.serviceSamples.get(item.name) || [];
        const cpuMetric = metricValue(samples, "cpu_percent", this.metricMode);
        const memoryMetric = metricValue(samples, "memory_bytes", this.metricMode)
          ?? item.memory_bytes;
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
        <tr class=${selected?.name === item.name ? "selected" : ""}
          @click=${() => {
            this.selectedServiceName = item.name;
            this.inspectorOpen = true;
            this.requestUpdate();
          }}>
          <td><input type="radio" name="selected-service" .checked=${selected?.name === item.name}
            aria-label=${`Select ${item.display_name || item.name}`}></td>
          <td>${item.display_name || item.name}</td>
          <td>${item.start_mode}</td><td>${item.state}${item.delayed_auto ? " · delayed auto" : ""}</td>
          <td>${cpuMetric === null ? "—" : `${cpuMetric.toFixed(1)}%`}</td>
          <td>${memoryMetric ? `${Math.round(memoryMetric / 1048576)} MB` : "—"}</td>
          <td>${(item.dependencies || []).join(", ") || "None"}</td>
          <td>
            <span class="row-actions">
              <button class="action" ?disabled=${protectedByPreference && running}
                @click=${() => action(running ? "stop" : "start", running ? "Stop" : "Start")}>
                ${running ? "Stop" : "Start"}
              </button>
              <button class="action" ?disabled=${protectedByPreference && !disabled}
                @click=${() => action(disabled ? "enable" : "disable", disabled ? "Enable startup for" : "Disable")}>
                ${disabled ? "Enable" : "Disable"}
              </button>
            </span>
          </td></tr>`;
      })}</tbody></table>
        </div>
      </div>`;
  }

  renderStartup() {
    const items = this.data?.items || [];
    const groups = [
      ["Startup items", items.filter((item) => item.provider !== "task")],
      ["Task Scheduler", items.filter((item) => item.provider === "task")],
    ];
    return html`
      <div class="toolbar">
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Startup")}>Refresh</button>
        <span class="count">${cacheLabel(this.data?.inventory_cache)}</span>
      </div>
      ${groups.map(([title, group]) => html`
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
              )}>${item.enabled ? "Disable" : "Enable"}</button>` : html`
                <span class="chip" tabindex="0"
                  title="Startup-folder shortcuts are shown for inspection. This release cannot safely toggle the shortcut provider without moving or deleting the shortcut file.">
                  Read only
                </span>
              `}</td></tr>
          `)}</tbody>
        </table>
      </section>
    `)}`;
  }

  renderVisualEffects() {
    const items = this.data?.items || [];
    return html`
      <div class="visual-grid">${items.map((item) => html`
        <article class="card">
          <span class="chip">${item.enabled ? "Enabled" : "Disabled"}</span>
          <h3 style="margin-top: 10px">${item.name}</h3>
          <p>${item.description}</p>
          <button
            class="action ${item.enabled ? "" : "primary"}"
            @click=${() => this.openPalette(
              `${item.enabled ? "Disable" : "Enable"} ${item.name}`,
              `${item.description}\n\nThis changes the current Windows visual effect and is reversible.`,
              "visual_effect",
              { id: item.id, enabled: !item.enabled },
            )}
          >${item.enabled ? "Disable" : "Enable"}</button>
        </article>
      `)}</div>`;
  }

  renderPower() {
    const plans = this.data?.plans || [];
    const settings = this.data?.settings || [];
    return html`
      <div class="toolbar">
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Power & sleep")}>Refresh</button>
        <span class="count">${cacheLabel(this.data?.inventory_cache)}</span>
      </div>
      <div class="card power-plan">
        <div>
          <h3>Active power plan</h3>
          <select value=${this.data?.active_plan || ""}
            @change=${(event) => { this.data.active_plan = event.target.value; this.requestUpdate(); }}>
            ${plans.map((plan) => html`
              <option value=${plan.id} ?selected=${plan.id === this.data?.active_plan}>${plan.name}</option>
            `)}
          </select>
        </div>
        <span class="spacer"></span>
        <button class="action primary" @click=${() => this.openPalette(
          "Change active power plan",
          `Activate ${plans.find((plan) => plan.id === this.data.active_plan)?.name || this.data.active_plan}?`,
          "power_plan",
          { plan: this.data.active_plan },
        )}>Apply plan</button>
      </div>
      <div class="power-grid">${settings.map((item) => html`
        <article class="card power-card">
          <h3>${item.name}</h3>
          <p>${item.description}</p>
          <div class="power-inputs">
            <label>Plugged in (minutes)
              <input type="number" min="0" step="1" value=${item.ac_minutes}
                @input=${(event) => { item.ac_minutes = Number.parseInt(event.target.value, 10) || 0; }}>
            </label>
            <label>On battery (minutes)
              <input type="number" min="0" step="1" value=${item.dc_minutes}
                @input=${(event) => { item.dc_minutes = Number.parseInt(event.target.value, 10) || 0; }}>
            </label>
          </div>
          <button class="action" @click=${() => this.openPalette(
            `Update ${item.name}`,
            `Plugged in: ${item.ac_minutes} minute(s)\nOn battery: ${item.dc_minutes} minute(s)\n\nUse 0 for never.`,
            "power_timeout",
            { id: item.id, ac_minutes: item.ac_minutes, dc_minutes: item.dc_minutes },
          )}>Apply</button>
        </article>
      `)}</div>`;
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
    const analyze = async () => {
      this.appDataLoading = true;
      this.error = "";
      try {
        this.appData = await window.pywebview.api.analyze_app_data();
      } catch (error) {
        this.error = String(error);
      } finally {
        this.appDataLoading = false;
      }
    };
    return html`
      <div class="toolbar"><button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Cleanup")}>Refresh</button>
        <button class="action primary" ?disabled=${!compatible.length} @click=${() => run(compatible)}>Run all</button>
        <button class="action" ?disabled=${this.appDataLoading} @click=${analyze}>
          ${this.appDataLoading ? "Analyzing..." : "Analyze app data"}
        </button>
        <span>${compatible.length} compatible categories · ${cacheLabel(this.data?.inventory_cache)}</span>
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
      `)}</div>
      ${this.appData ? html`
        <section style="margin-top: 22px">
          <h2>App data inspection</h2>
          <p class="lede">
            ${Math.round(this.appData.summary.total_bytes / 1048576)} MB across the largest app folders;
            ${Math.round(this.appData.summary.known_cache_bytes / 1048576)} MB is in identified caches.
            This report does not delete anything.
          </p>
          <table><thead><tr><th>Owner / cache</th><th>Location</th><th>Type</th><th>Size</th><th>Files</th></tr></thead>
            <tbody>${this.appData.items.map((item) => html`
              <tr><td>${item.name}</td><td class="muted">${item.path}</td>
                <td><span class="chip">${item.kind === "known-cache" ? "Regenerable cache" : "Application data"}</span></td>
                <td>${Math.round(item.size_bytes / 1048576)} MB</td><td>${item.file_count}</td>
              </tr>
            `)}</tbody>
          </table>
        </section>
      ` : ""}`;
  }

  renderBackups() {
    const backups = this.data?.backups || [];
    return html`
      <div class="toolbar">
        <button class="action" @click=${() => this.openPalette(
          "Import registry backup",
          "Choose a portable Windows Tweaks backup archive. Import validates and stores it; it does not apply registry values.",
          "backup_import",
          {},
        )}>Import backup</button>
      </div>
      <table><thead><tr><th>Created</th><th>Source</th><th>Values</th><th>Complete</th><th>Path</th><th></th></tr></thead>
      <tbody>${backups.map((item) => html`<tr><td>${item.created_at}</td><td>${item.source}</td>
        <td>${item.value_count ?? "-"}</td><td>${item.complete ? "yes" : "no"}</td><td class="muted">${item.path}</td>
        <td><span class="row-actions">
          <button class="action" ?disabled=${!item.complete} @click=${() => this.openPalette(
            "Restore registry backup",
            `Restore ${item.value_count || 0} values from ${item.created_at}? Current values are captured into a new backup first.`,
            "backup_restore",
            { path: item.path },
          )}>Restore</button>
          <button class="action" ?disabled=${!item.complete} @click=${() => this.perform(
            "backup_export",
            { path: item.path },
          )}>Export</button>
        </span></td></tr>`)}</tbody></table>`;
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
    if (this.page === "Visual effects") return this.renderVisualEffects();
    if (this.page === "Power & sleep") return this.renderPower();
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
          <div class="brand">Windows Tweaks</div>
          <div class="preview">
            DESKTOP PREVIEW${this.appVersion ? ` · v${this.appVersion}` : ""}
          </div>
          ${this.renderNavigation()}
          <div class="github-footer">
            <button type="button" aria-label="Open Windows Tweaks on GitHub"
              title="Open project on GitHub" @click=${() => this.openRepository(false)}>
              ${icon("github")}
            </button>
            <button type="button" aria-label="Open GitHub stargazers page"
              title="Open the page where you can star the project" @click=${() => this.openRepository(true)}>
              ${icon("star")}
            </button>
          </div>
        </aside>
        <main>
          <header>
            <div><h1>${this.page}</h1><div class="description">${pageDescriptions[this.page]}</div></div>
            ${this.updateInfo ? html`
              <button class="action update-button ${this.updateInstalling ? "button-busy" : ""}"
                ?disabled=${this.updateInstalling || this.updateChecking}
                @click=${() => this.openPalette(
                this.updateInfo.worktree_clean ? "Install update and restart" : "Update available",
                [
                  `An update is available on ${this.updateInfo.branch || "the current branch"}.`,
                  "",
                  `Current: ${(this.updateInfo.current_commit || "").slice(0, 12)}`,
                  `Available: ${(this.updateInfo.remote_commit || "").slice(0, 12)}`,
                  `Commits: ${(this.updateInfo.commits || []).length}`,
                  this.updateInfo.worktree_clean
                    ? "The checkout is clean and the update is a verified fast-forward."
                    : "The checkout has local changes; resolve them before updating.",
                  "",
                  ...((this.updateInfo.commits || []).map((commit, index) =>
                    `${index + 1}. ${commit.subject} (${commit.commit.slice(0, 8)}, ${commit.author})`
                  )),
                  "",
                  "The running GUI will close before pip refreshes the editable installation.",
                  "After a successful install, Windows Tweaks will restart automatically.",
                  "If pip fails, the helper records the error and restarts the previous GUI.",
                ].join("\n"),
                this.updateInfo.worktree_clean ? "update" : null,
                { expected: this.updateInfo },
              )}>${this.updateInstalling ? "Updating..." : "Update available"}</button>
            ` : html`
              <button class="action ${this.updateChecking ? "button-busy" : ""}"
                ?disabled=${this.updateChecking || this.updateInstalling}
                @click=${() => this.checkForUpdates(true)}>
                ${this.updateChecking ? "Checking..." : "Check updates"}
              </button>
            `}
            <div class="header-actions">
              <button
                class="settings-button"
                aria-label="Appearance settings"
                aria-expanded=${this.settingsOpen ? "true" : "false"}
                @click=${() => { this.settingsOpen = !this.settingsOpen; }}
              >${icon("more")}</button>
              ${this.settingsOpen ? html`
                <div class="settings-popover">
                  <h3>Appearance</h3>
                  <fieldset>
                    <legend>Theme</legend>
                    <div class="theme-options">
                      ${["system", "light", "dark"].map((mode) => html`
                        <button class=${this.themeMode === mode ? "active" : ""}
                          @click=${() => this.setTheme(mode)}>
                          ${mode === "system" ? "Auto" : mode[0].toUpperCase() + mode.slice(1)}
                        </button>
                      `)}
                    </div>
                  </fieldset>
                  <fieldset>
                    <legend>Accent</legend>
                    <div class="accent-options">
                      ${[
                        ["blue", "#0b57d0"],
                        ["indigo", "#5b5bd6"],
                        ["teal", "#087f8c"],
                      ].map(([name, color]) => html`
                        <button class=${this.accent === name ? "active" : ""}
                          style="background: ${color}"
                          aria-label=${`${name} accent`}
                          title=${name}
                          @click=${() => this.setAccent(name)}></button>
                      `)}
                    </div>
                  </fieldset>
                  <fieldset>
                    <legend>Usage history</legend>
                    <select @change=${(event) => this.setAppUsageDays(
                      Number.parseInt(event.target.value, 10)
                    )}>
                      <option value="7" ?selected=${this.appUsageDays === 7}>7 days</option>
                      <option value="30" ?selected=${this.appUsageDays === 30}>30 days</option>
                      <option value="90" ?selected=${this.appUsageDays === 90}>90 days</option>
                    </select>
                  </fieldset>
                  <fieldset>
                    <legend>Activity history</legend>
                    <select @change=${(event) => this.setActivityLimit(
                      Number.parseInt(event.target.value, 10)
                    )}>
                      ${[25, 50, 100, 250].map((limit) => html`
                        <option value=${limit} ?selected=${this.activityLimit === limit}>
                          ${limit} entries
                        </option>
                      `)}
                    </select>
                  </fieldset>
                  <button class="action" @click=${() => this.clearSavedFilters()}>
                    Reset list filters
                  </button>
                </div>
              ` : ""}
            </div>
          </header>
          <section class="section">${this.loading ? html`
            <div class="loader" role="status" aria-live="polite">
              Loading ${this.page}...
            </div>
          ` : this.renderPage()}</section>
          <div class="terminal ${this.activityOpen ? "" : "collapsed"}">
            <div class="terminal-header" role="button" tabindex="0"
              aria-expanded=${this.activityOpen ? "true" : "false"}
              aria-label=${this.activityOpen ? "Collapse notifications" : "Expand notifications"}
              @click=${() => this.showActivity()}
              @keydown=${(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  this.showActivity();
                }
              }}>
              <span class="terminal-dot ${this.error ? "error" : this.status ? "success" : ""} ${this.activityActive ? "" : "inactive"}"></span>
              <span class="terminal-title">Notifications</span>
              <span
                class="terminal-message ${this.error ? "error" : ""}"
                role="status"
                aria-live="polite"
              >${this.error || this.status || this.activityLog[this.activityLog.length - 1]?.message || "No recent activity."}</span>
              ${this.activityLog.length
                ? html`<span class="terminal-count" title="Recorded notifications">${this.activityLog.length}</span>`
                : ""}
              ${this.activityOpen ? html`
                <button @click=${(event) => {
                  event.stopPropagation();
                  this.clearActivity();
                }}
                  @keydown=${(event) => event.stopPropagation()}
                  ?disabled=${!this.activityLog.length}>Clear</button>
              ` : ""}
              <span class="terminal-toggle" aria-hidden="true">
                ${this.activityOpen ? icon("chevronDown") : icon("chevronUp")}
              </span>
            </div>
            <div class="terminal-body">
              ${this.activityLog.length
                ? [...this.activityLog].reverse().map((entry) => html`
                  <div class="terminal-row">
                    <time>${new Date(entry.at).toLocaleTimeString()}</time>
                    <span class=${entry.level === "error" ? "error" : entry.level === "success" ? "success" : "info"}>
                      ${entry.level}
                    </span>
                    <span>${entry.message}</span>
                  </div>
                `)
                : html`<span class="muted">No notifications recorded yet.</span>`}
            </div>
          </div>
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
