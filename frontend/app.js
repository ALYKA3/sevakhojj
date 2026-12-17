const h = React.createElement;
const { useState } = React;

const safeLink = (url, text) =>
  url && url.startsWith("https://")
    ? h("p", null, h("a", { href: url, target: "_blank", rel: "noreferrer" }, text))
    : null;

function Card({ s }) {
  const row = (label, value) =>
    h("p", null, h("strong", null, label + ": "), value || "Not verified yet. Check the official source.");
  const summary = s.summaries.en || s.description;
  return h("article", null,
    h("h2", null, s.title),
    h("p", null, s.category + ", " + s.state),
    h("p", { lang: "en" }, summary),
    h("details", null, h("summary", null, "Details"),
      row("Eligibility", s.eligibility),
      row("Benefits", s.benefits),
      row("Documents", s.documents.join(", ")),
      row("How to apply", s.application_process),
      row("Last verified", s.last_verified)),
    safeLink(s.application_url, "Apply on the official site"),
    safeLink(s.source_url, "Read the official source"));
}

function App() {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError(""); setData(null);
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

  return h("main", null,
    h("h1", null, "SevaKhoj सेवाखोज"),
    h("p", null, "Describe what you need, in your own language."),
    h("form", { onSubmit: submit },
      h("textarea", { rows: 3, maxLength: 500, value: query, "aria-label": "What do you need?",
        placeholder: "मुझे अपनी बेटी की पढ़ाई के लिए मदद चाहिए",
        onChange: e => setQuery(e.target.value) }),
      h("select", { value: category, "aria-label": "Category", onChange: e => setCategory(e.target.value) },
        h("option", { value: "" }, "All categories"),
        ["Education", "Agriculture", "Housing", "Women & Child", "Skills & Employment", "Business & Entrepreneurship"].map(c => h("option", { key: c }, c))),
      h("button", { disabled: busy || query.trim().length < 2 }, busy ? "Searching…" : "Search schemes")),
    error && h("p", { className: "notice", role: "alert" }, error),
    data && data.mode === "mock" &&
      h("p", { className: "notice" }, "Test mode: sample matching only, Param 2 is not connected."),
    data &&
      h("p", { className: "notice" }, "Scheme information is shown in English. Check the official source for authoritative details in your language."),
    data && data.total_results === 0 && h("p", null, "No schemes found. Try another category."),
    data && data.results.map(s => h(Card, { key: s.id, s })),
    h("p", null, "A match does not mean you are eligible. Confirm on the official source."));
}

ReactDOM.createRoot(document.getElementById("root")).render(h(App));
