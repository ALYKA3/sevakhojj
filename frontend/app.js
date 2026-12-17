const h = React.createElement;
const { useState } = React;

const safeLink = (url, text) =>
  url && url.startsWith("https://")
    ? h("p", null, h("a", { href: url, target: "_blank", rel: "noreferrer" }, text))
    : null;

function Card({ s, selected, onToggle, selectionLimitReached }) {
  const row = (label, value) =>
    h("p", null, h("strong", null, label + ": "), value || "Not verified yet. Check the official source.");
  const summary = s.summaries.en || s.description;
  return h("article", null,
    h("h2", null, s.title),
    h("p", null, s.category + ", " + s.state),
    h("p", { lang: "en" }, summary),
    h("button", {
      type: "button",
      className: "compare-toggle",
      "aria-pressed": selected,
      disabled: !selected && selectionLimitReached,
      onClick: () => onToggle(s.id),
    }, selected ? "Remove from comparison" : "Compare this scheme"),
    h("details", null, h("summary", null, "Details"),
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

  return h("main", null,
    h("h1", null, "SevaKhoj सेवाखोज"),
    h("p", null, "Describe what you need, in your own language."),
    h("form", { onSubmit: submit },
      h("textarea", { rows: 3, maxLength: 500, value: query, "aria-label": "What do you need?",
        placeholder: "मुझे अपनी बेटी की पढ़ाई के लिए मदद चाहिए",
        onChange: e => setQuery(e.target.value) }),
      h("select", { value: category, "aria-label": "Category", onChange: e => setCategory(e.target.value) },
        h("option", { value: "" }, "All categories"),
        ["Education", "Agriculture", "Housing", "Women & Child", "Skills & Employment", "Business & Entrepreneurship", "Health"].map(c => h("option", { key: c }, c))),
      h("button", { disabled: busy || query.trim().length < 2 }, busy ? "Searching…" : "Search schemes")),
    error && h("p", { className: "notice", role: "alert" }, error),
    data && data.mode === "mock" &&
      h("p", { className: "notice" }, "Test mode: sample matching only, Param 2 is not connected."),
    data &&
      h("p", { className: "notice" }, "Scheme information is shown in English. Check the official source for authoritative details in your language."),
    data && data.total_results === 0 && h("p", null, "No schemes found. Try another category."),
    data && data.results.map(s => h(Card, {
      key: s.id,
      s,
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
