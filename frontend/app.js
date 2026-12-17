const h = React.createElement;
const { useState } = React;

const safeLink = (url, text) =>
  url && url.startsWith("https://")
    ? h("p", null, h("a", { href: url, target: "_blank", rel: "noreferrer" }, text))
    : null;

function Card({ s, language, selected, onToggle, selectionLimitReached }) {
  const row = (label, value) =>
    h("p", null, h("strong", null, label + ": "), value || "Not verified yet. Check the official source.");
  const localized = s.localized?.[language];
  const summary = localized?.summary || s.summaries.en || s.description;
  const title = localized?.title || s.title;
  const summaryLanguage = localized?.summary ? language : "en";
  return h("article", null,
    h("h2", { lang: localized?.title ? language : "en" }, title),
    h("p", null, s.category + ", " + s.state),
    h("p", { lang: summaryLanguage }, summary),
    language === "hi" && !localized?.summary &&
      h("p", { className: "notice" }, "No official Hindi summary is available for this scheme yet; the English summary is shown."),
    language === "hi" && localized?.summary &&
      safeLink(localized.source_url, "Open official Hindi source"),
    h("button", {
      type: "button",
      className: "compare-toggle",
      "aria-pressed": selected,
      disabled: !selected && selectionLimitReached,
      onClick: () => onToggle(s.id),
    }, selected ? "Remove from comparison" : "Compare this scheme"),
    h("details", null, h("summary", null, "Details (English)"),
      row("Eligibility", s.eligibility),
      row("Benefits", s.benefits),
      row("Documents", s.documents.join(", ")),
      row("How to apply", s.application_process),
      row("Last verified", s.last_verified)),
    safeLink(s.application_url, "Apply on the official site"),
    safeLink(s.source_url, "Read the official source"));
}

function Comparison({ schemes, onClear }) {
  const fields = [
    ["Category and scope", s => `${s.category}, ${s.state}`],
    ["Eligibility", s => s.eligibility],
    ["Benefits", s => s.benefits],
    ["Documents", s => s.documents.join("; ")],
    ["How to apply", s => s.application_process],
    ["Last checked", s => s.last_verified],
  ];
  const cellValue = value => value || "Not verified yet. Check the official source.";
  const sourceLink = (url, label) => url && url.startsWith("https://")
    ? h("a", { href: url, target: "_blank", rel: "noreferrer" }, label)
    : "Not verified yet. Check the official source.";

  return h("section", { className: "comparison", "aria-labelledby": "compare-heading" },
    h("div", { className: "comparison-heading" },
      h("h2", { id: "compare-heading" }, "Compare schemes"),
      h("button", { type: "button", className: "compare-clear", onClick: onClear }, "Clear comparison")),
    h("p", null, "Comparison uses catalog information only; it does not determine eligibility."),
    h("div", { className: "table-scroll", tabIndex: 0, role: "region", "aria-label": "Scheme comparison table" },
      h("table", null,
        h("thead", null, h("tr", null,
          h("th", { scope: "col" }, "Information"),
          schemes.map(s => h("th", { scope: "col", key: s.id }, s.title)))),
        h("tbody", null,
          fields.map(([label, getValue]) => h("tr", { key: label },
            h("th", { scope: "row" }, label),
            schemes.map(s => h("td", { key: s.id }, cellValue(getValue(s)))))),
          [
            ["Application", s => sourceLink(s.application_url, "Open application site")],
            ["Official source", s => sourceLink(s.source_url, "Open source")],
          ].map(([label, getValue]) => h("tr", { key: label },
            h("th", { scope: "row" }, label),
            schemes.map(s => h("td", { key: s.id }, getValue(s)))))))));
}

function App() {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [languagePreference, setLanguagePreference] = useState("auto");
  const [selectedIds, setSelectedIds] = useState([]);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError(""); setData(null); setSelectedIds([]);
    try {
      const res = await fetch("/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, category: category || null }),
      });
      if (!res.ok) throw new Error(res.status === 422
        ? "Write at least 2 characters, up to 500."
        : (await res.json()).detail);
      setData(await res.json());
    } catch (err) {
      setError(err.message || "Could not reach the server.");
    }
    setBusy(false);
  }

  function toggleCompare(id) {
    setSelectedIds(current => current.includes(id)
      ? current.filter(item => item !== id)
      : current.length < 3 ? [...current, id] : current);
  }

  const selectedSchemes = (data?.results || []).filter(s => selectedIds.includes(s.id));
  const displayLanguage = languagePreference === "auto"
    ? (/\p{Script=Devanagari}/u.test(query) ? "hi" : "en")
    : languagePreference;

  return h("main", null,
    h("h1", null, "SevaKhoj सेवाखोज"),
    h("p", null, "Describe what you need, in your own language."),
    h("form", { onSubmit: submit },
      h("textarea", { rows: 3, maxLength: 500, value: query, "aria-label": "What do you need?",
        placeholder: "मुझे अपनी बेटी की पढ़ाई के लिए मदद चाहिए",
        onChange: e => setQuery(e.target.value) }),
      h("label", { className: "language-choice" }, "Result language ",
        h("select", { value: languagePreference, "aria-label": "Result language", onChange: e => setLanguagePreference(e.target.value) },
          h("option", { value: "auto" }, "Auto (Devanagari → Hindi)"),
          h("option", { value: "en" }, "English"),
          h("option", { value: "hi" }, "Hindi"))),
      h("select", { value: category, "aria-label": "Category", onChange: e => setCategory(e.target.value) },
        h("option", { value: "" }, "All categories"),
        ["Education", "Agriculture", "Housing", "Women & Child", "Skills & Employment", "Business & Entrepreneurship", "Health"].map(c => h("option", { key: c }, c))),
      h("button", { disabled: busy || query.trim().length < 2 }, busy ? "Searching…" : "Search schemes")),
    error && h("p", { className: "notice", role: "alert" }, error),
    data && data.mode === "mock" &&
      h("p", { className: "notice" }, "Test mode: sample matching only, Param 2 is not connected."),
    data &&
      h("p", { className: "notice" }, displayLanguage === "hi"
        ? "Param 2 finds matching schemes; it does not write or translate answers. Official Hindi excerpts are shown where available. Detailed eligibility and application fields are currently in English."
        : "Param 2 finds matching schemes; it does not write or translate answers. Scheme details are available in English; check official sources for authoritative information."),
    data && data.total_results === 0 && h("p", null, "No schemes found. Try another category."),
    data && data.results.map(s => h(Card, {
      key: s.id,
      s,
      language: displayLanguage,
      selected: selectedIds.includes(s.id),
      onToggle: toggleCompare,
      selectionLimitReached: selectedIds.length >= 3,
    })),
    data && selectedSchemes.length === 1 &&
      h("p", { className: "notice", "aria-live": "polite" }, "Select one more scheme to compare (up to three)."),
    data && selectedSchemes.length >= 2 && h(Comparison, {
      schemes: selectedSchemes,
      onClear: () => setSelectedIds([]),
    }),
    h("p", null, "A match does not mean you are eligible. Confirm on the official source."));
}

ReactDOM.createRoot(document.getElementById("root")).render(h(App));
