const h = React.createElement;
const { useState } = React;

const QUICK_SEARCHES = [
  ["College scholarship", "My daughter needs a scholarship for college"],
  ["Help with farming", "मुझे खेती के लिए सरकारी सहायता चाहिए"],
  ["Cooking gas connection", "गरीब परिवार को नया LPG गैस कनेक्शन चाहिए"],
  ["Health cover for seniors", "मेरे माता-पिता 70 वर्ष से अधिक उम्र के हैं और इलाज के लिए मदद चाहिए"],
];

const CATEGORIES = [
  "Education", "Agriculture", "Housing", "Women & Child",
  "Skills & Employment", "Business & Entrepreneurship", "Health",
];

function SearchIcon({ className = "" }) {
  return h("svg", {
    className,
    viewBox: "0 0 24 24",
    width: 22,
    height: 22,
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.8,
    strokeLinecap: "round",
    "aria-hidden": "true",
  },
  h("circle", { cx: 10.8, cy: 10.8, r: 6.8 }),
  h("path", { d: "m16 16 4.4 4.4" }));
}

const safeLink = (url, text) =>
  url && url.startsWith("https://")
    ? h("a", { href: url, target: "_blank", rel: "noreferrer" }, text)
    : null;

function Card({ s, language, selected, onToggle, selectionLimitReached }) {
  const localized = s.localized?.[language];
  const summary = localized?.summary || s.summaries.en || s.description;
  const title = localized?.title || s.title;
  const summaryLanguage = localized?.summary ? language : "en";
  const similarity = Number.isFinite(Number(s.score)) ? Number(s.score) : null;
  const row = (label, value) => h("p", null,
    h("strong", null, `${label}: `),
    Array.isArray(value) ? value.join(", ") : value || "Check the official source for details.");

  return h("article", { className: "scheme-card" },
    h("div", { className: "scheme-card__heading" },
      h("div", null,
        h("p", { className: "scheme-card__category" }, `${s.category} · ${s.state}`),
        h("h2", { lang: localized?.title ? language : "en" }, title)),
      h("span", { className: "match-score", title: "Similarity is a ranking signal, not a probability." },
        similarity === null ? "Meaning match" : `Similarity ${similarity.toFixed(3)}`)),
    h("details", { className: "match-explanation" },
      h("summary", null, "Why am I seeing this?"),
      h("p", null, "Param 2 Embedding placed this scheme near your search by comparing meaning across languages. This score only helps rank results; it is not a probability, an eligibility check, or a generated explanation."),
      h("p", null, `This record is listed under ${s.category} and covers ${s.state}. Check the official source below for current rules.`)),
    h("p", { className: "scheme-card__summary", lang: summaryLanguage }, summary),
    language === "hi" && !localized?.summary &&
      h("p", { className: "language-fallback" }, "No official Hindi summary yet; showing the English summary."),
    language === "hi" && localized?.summary && safeLink(localized.source_url, "Official Hindi source ↗"),
    h("div", { className: "scheme-card__actions" },
      h("button", {
        type: "button",
        className: `compare-toggle${selected ? " is-selected" : ""}`,
        "aria-pressed": selected,
        disabled: !selected && selectionLimitReached,
        onClick: () => onToggle(s.id),
      }, selected ? "✓ Added to compare" : "+ Compare scheme"),
      safeLink(s.application_url, "Official application ↗")),
    h("details", { className: "scheme-details" },
      h("summary", null, "Eligibility, benefits and application details (English)"),
      row("Eligibility", s.eligibility),
      row("Benefits", s.benefits),
      row("Documents", s.documents),
      row("How to apply", s.application_process),
      row("Last checked", s.last_verified),
      safeLink(s.source_url, "Read the official scheme source ↗")));
}

function Comparison({ schemes, onClear }) {
  const fields = [
    ["Category and scope", s => `${s.category}, ${s.state}`],
    ["Eligibility", s => s.eligibility],
    ["Benefits", s => s.benefits],
    ["Documents", s => (s.documents || []).join("; ")],
    ["How to apply", s => s.application_process],
    ["Last checked", s => s.last_verified],
  ];
  const fill = value => value || "Check the official source.";

  return h("section", { className: "comparison", "aria-labelledby": "compare-heading" },
    h("div", { className: "comparison__heading" },
      h("div", null,
        h("p", { className: "eyebrow" }, "SIDE-BY-SIDE VIEW"),
        h("h2", { id: "compare-heading" }, "Compare schemes")),
      h("button", { type: "button", className: "text-button", onClick: onClear }, "Clear comparison")),
    h("p", { className: "comparison__note" }, "Uses catalog information and does not determine eligibility."),
    h("div", { className: "table-scroll", tabIndex: 0, role: "region", "aria-label": "Scheme comparison table" },
      h("table", null,
        h("thead", null, h("tr", null,
          h("th", { scope: "col" }, "Information"),
          schemes.map(s => h("th", { scope: "col", key: s.id }, s.title)))),
        h("tbody", null,
          fields.map(([label, getValue]) => h("tr", { key: label },
            h("th", { scope: "row" }, label),
            schemes.map(s => h("td", { key: s.id }, fill(getValue(s)))))),
          [
            ["Application", s => safeLink(s.application_url, "Open application ↗")],
            ["Official source", s => safeLink(s.source_url, "Open source ↗")],
          ].map(([label, getValue]) => h("tr", { key: label },
            h("th", { scope: "row" }, label),
            schemes.map(s => h("td", { key: s.id }, getValue(s) || "Check the official source."))))))));
}

function App() {
  const [query, setQuery] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [category, setCategory] = useState("");
  const [languagePreference, setLanguagePreference] = useState("auto");
  const [selectedIds, setSelectedIds] = useState([]);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function searchFor(value) {
    const cleaned = value.trim();
    if (cleaned.length < 2) {
      setError("Enter at least two characters to search.");
      return;
    }
    setQuery(value);
    setSubmittedQuery(cleaned);
    setBusy(true);
    setError("");
    setData(null);
    setSelectedIds([]);
    try {
      const response = await fetch("/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: cleaned, category: category || null }),
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(response.status === 422
          ? "Search text must be between 2 and 500 characters."
          : body.detail || "Search is unavailable right now. Please try again.");
      }
      setData(await response.json());
    } catch (err) {
      setError(err.message || "Could not reach the search service.");
    } finally {
      setBusy(false);
    }
  }

  function submit(event) {
    event.preventDefault();
    searchFor(query);
  }

  function toggleCompare(id) {
    setSelectedIds(current => current.includes(id)
      ? current.filter(item => item !== id)
      : current.length < 3 ? [...current, id] : current);
  }

  const selectedSchemes = (data?.results || []).filter(s => selectedIds.includes(s.id));
  const displayLanguage = languagePreference === "auto"
    ? (/\p{Script=Devanagari}/u.test(submittedQuery) ? "hi" : "en")
    : languagePreference;

  return h("div", { className: "app-shell" },
    h("header", { className: "topbar" },
      h("a", { className: "brand", href: "/", "aria-label": "SevaKhoj home", onClick: event => {
        event.preventDefault(); setData(null); setQuery(""); setSubmittedQuery(""); setError("");
      } },
        h("span", { className: "brand__mark", "aria-hidden": "true" }, "s"),
        h("span", null, "SevaKhoj")),
      h("span", { className: "topbar__caption" }, "Government scheme search")),
    h("main", { className: `main-content${data || submittedQuery ? " has-results" : ""}` },
      h("section", { className: "search-hero", "aria-labelledby": "page-title" },
        h("div", { className: "hero-mark", "aria-hidden": "true" },
          h("span", null, "seva"), h("span", { className: "hero-mark__dot" }, ".")),
        h("h1", { id: "page-title" }, "Find schemes that may fit your needs"),
        h("p", { className: "hero-copy" }, "Search government support in your own words and language."),
        h("form", { className: "search-form", onSubmit: submit, role: "search" },
          h("div", { className: "search-field" },
            h(SearchIcon, { className: "search-field__icon" }),
            h("input", {
              type: "search",
              value: query,
              maxLength: 500,
              autoComplete: "off",
              enterKeyHint: "search",
              "aria-label": "Describe what support you need",
              placeholder: "Try: मुझे खेती के लिए मदद चाहिए",
              onChange: event => setQuery(event.target.value),
            }),
            query && h("button", {
              type: "button",
              className: "clear-query",
              "aria-label": "Clear search text",
              onClick: () => { setQuery(""); setError(""); },
            }, "×")),
          h("div", { className: "search-actions" },
            h("button", { type: "submit", className: "primary-button", disabled: busy || query.trim().length < 2 },
              busy ? h(React.Fragment, null, h("span", { className: "spinner", "aria-hidden": "true" }), "Searching") : "Search schemes")),
          h("div", { className: "search-options" },
            h("label", null, h("span", null, "Result language"),
              h("select", { value: languagePreference, "aria-label": "Result language", onChange: event => setLanguagePreference(event.target.value) },
                h("option", { value: "auto" }, "Auto"),
                h("option", { value: "en" }, "English"),
                h("option", { value: "hi" }, "Hindi"))),
            h("label", null, h("span", null, "Category"),
              h("select", { value: category, "aria-label": "Category", onChange: event => setCategory(event.target.value) },
                h("option", { value: "" }, "All categories"),
                CATEGORIES.map(name => h("option", { value: name, key: name }, name))))),
          error && h("p", { className: "error-message", role: "alert" }, error)),
        !data && h("div", { className: "quick-searches" },
          h("p", { className: "quick-searches__label" }, "Popular searches"),
          h("div", { className: "quick-searches__items" }, QUICK_SEARCHES.map(([label, text]) =>
            h("button", { type: "button", className: "query-chip", key: label, onClick: () => searchFor(text) },
              h(SearchIcon, { className: "query-chip__icon" }), label))))),
      data && h("section", { className: "results-area", "aria-labelledby": "results-title" },
        h("div", { className: "results-heading" },
          h("div", null,
            h("p", { className: "eyebrow" }, "SEARCH RESULTS"),
            h("h2", { id: "results-title" }, `${data.total_results} scheme${data.total_results === 1 ? "" : "s"} to explore`),
            h("p", { className: "results-query" }, "Results for ", h("strong", null, `“${submittedQuery}”`))),
          h("span", { className: `mode-pill mode-pill--${data.mode}` }, data.mode === "live" ? "Param 2 live search" : "Demo mode")),
        data.mode === "mock" && h("p", { className: "info-banner" }, "Demo mode uses sample matching; Param 2 is not connected."),
        displayLanguage === "hi" && h("p", { className: "info-banner" }, "Hindi excerpts from official sources appear where available. Full scheme details are currently in English."),
        data.total_results === 0
          ? h("div", { className: "empty-state" },
              h("span", { className: "empty-state__icon", "aria-hidden": "true" }, "⌕"),
              h("h3", null, "No matching schemes found"),
              h("p", null, "Try describing the support you need in a few different words, or remove the category filter. Similarity cutoffs can hide a relevant scheme, so check the full catalog categories too."),
              h("button", { type: "button", className: "text-button", onClick: () => { setCategory(""); setQuery(""); setSubmittedQuery(""); setData(null); setError(""); } }, "Clear search and filters"))
          : h("div", { className: "scheme-list" }, data.results.map(s => h(Card, {
            key: s.id,
            s,
            language: displayLanguage,
            selected: selectedIds.includes(s.id),
            onToggle: toggleCompare,
            selectionLimitReached: selectedIds.length >= 3,
          }))),
        selectedSchemes.length === 1 && h("p", { className: "selection-hint", "aria-live": "polite" }, "Choose one more scheme to compare, up to three."),
        selectedSchemes.length >= 2 && h(Comparison, { schemes: selectedSchemes, onClear: () => setSelectedIds([]) })),
      h("footer", { className: "site-footer" },
        h("p", null, "SevaKhoj searches its government-scheme catalog with Param 2 Embedding."),
        h("p", null, "A match is not an eligibility decision. Check the official source before applying."))));
}

ReactDOM.createRoot(document.getElementById("root")).render(h(App));
