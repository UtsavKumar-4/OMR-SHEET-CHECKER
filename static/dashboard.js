const $ = (id) => document.getElementById(id);
const form = $("grade");
let records = [],
  current,
  full = false,
  sample = false;
async function api(path, body) {
  const response = await fetch(
    path,
    body
      ? {
          method: "POST",
          headers: {
            "X-OMR": "1",
            ...(typeof body === "string"
              ? { "Content-Type": "application/json" }
              : {}),
          },
          body,
        }
      : {},
  );
  const data = await response.json();
  if (!response.ok)
    throw Error(data.error || "Could not complete the request.");
  return data;
}
function render() {
  $("count").textContent = records.length;
  $("students").textContent = new Set(
    records.map((r) => r.roll.toLowerCase()),
  ).size;
  $("average").textContent = records.length
    ? Math.round(
        (records.reduce((s, r) => s + r.score / r.total, 0) * 100) /
          records.length,
      ) + "%"
    : "—";
  $("rows").replaceChildren();
  const q = $("search").value.trim().toLowerCase();
  const visible = full
    ? records.filter((r) =>
        [r.name, r.roll, r.exam].some((x) => x.toLowerCase().includes(q)),
      )
    : records.slice(0, 5);
  $("empty").hidden = !!visible.length;
  $("empty").textContent = records.length
    ? "No matching results."
    : "No results yet. Save your first graded sheet to see it here.";
  for (const r of visible) {
    const row = $("rows").insertRow();
    const cell = row.insertCell();
    cell.textContent = r.name;
    const roll = document.createElement("small");
    roll.textContent = r.roll;
    cell.append(roll);
    for (const text of [
      r.exam,
      new Date(r.date).toLocaleString("en-IN", {
        dateStyle: "medium",
        timeStyle: "short",
      }),
      r.score + " / " + r.total,
    ])
      row.insertCell().textContent = text;
    const links = row.insertCell();
    for (const fmt of ["xlsx", "pdf"]) {
      const a = document.createElement("a");
      a.href = "/report/" + r.id + "/" + fmt;
      a.textContent = fmt === "xlsx" ? "Excel ↓" : "PDF ↓";
      links.append(a);
    }
  }
}
function page(history) {
  full = history;
  $("overview").hidden = $("all").hidden = history;
  $("search").hidden = !history;
  $("heading").textContent = history ? "Student history" : "Recent results";
  $("history").classList.toggle("active", full);
  $("home").classList.toggle("active", !full);
  $("search").value = "";
  render();
  window.scrollTo(0, 0);
}
$("all").onclick = $("history").onclick = () => page(true);
$("home").onclick = () => page(false);
$("search").oninput = render;
function links() {
  const n = Number($("layout").value);
  $("sheetLink").href =
    n === 5 ? "/example/scan" : n === 11 ? "/example/eleven" : "/form/" + n;
  $("sheetLink").textContent =
    n < 50 ? "Download sample scan ↓" : "Download blank sheet ↓";
  $("keyLink").href = n === 5 ? "/example/key" : "/key/" + n;
  $("keyLink").textContent =
    n === 5 ? "Download sample key ↓" : "Download CSV template ↓";
}
$("layout").onchange = links;
for (const input of form.querySelectorAll("[type=file]")) {
  const label = input.parentElement,
    title = label.querySelector("strong"),
    initial = title.textContent;
  input.onchange = () => {
    title.textContent = input.files[0]?.name || initial;
    label.classList.toggle("ready", !!input.files.length);
  };
}
function score() {
  const a = current.answers,
    k = current.key;
  const correct = a.filter((v, i) => v === k[i]).length;
  const blank = a.filter((v) => !v).length,
    multi = a.filter((v) => v === "*").length;
  $("score").textContent =
    "Score " +
    correct +
    " / " +
    k.length +
    "  ·  " +
    Math.round((100 * correct) / k.length) +
    "%";
  $("detail").textContent =
    correct +
    " correct   ·   " +
    (k.length - correct - blank - multi) +
    " wrong   ·   " +
    blank +
    " blank   ·   " +
    multi +
    " multiple";
  [...$("answers").children].forEach((label, i) =>
    label.classList.toggle("miss", a[i] !== k[i]),
  );
}
function review(result, info, isSample) {
  sample = isSample;
  current = { ...info, ...result };
  $("answers").replaceChildren();
  $("notice").textContent =
    (sample
      ? "Sample preview · not saved"
      : info.name + " · " + info.roll + " · " + info.exam) +
    " — Check each selection against the scan.";
  result.key.forEach((k, i) => {
    const label = document.createElement("label");
    label.textContent = "Q" + (i + 1) + " · Key " + k;
    const select = document.createElement("select");
    for (const choice of result.key.length === 5 ? "ABCDE" : "ABCD")
      select.add(new Option(choice, choice));
    select.add(new Option("Blank", ""));
    select.add(new Option("Multiple", "*"));
    if (current.answers[i].length > 1) current.answers[i] = "*";
    select.value = current.answers[i];
    select.onchange = () => {
      current.answers[i] = select.value;
      score();
    };
    label.append(select);
    $("answers").append(label);
  });
  score();
  $("save").hidden = sample;
  $("back").textContent = sample ? "Close sample" : "Edit inputs";
  form.hidden = true;
  $("review").hidden = false;
}
async function run(isSample) {
  $("message").textContent = "";
  $("demo").disabled = $("check").disabled = true;
  $("check").textContent = "Reading sheet…";
  try {
    const data = isSample ? new FormData() : new FormData(form);
    if (isSample) {
      data.set("layout", "5");
      for (const [field, file] of [
        ["sheet", "scan"],
        ["key", "key"],
      ])
        data.set(field, await (await fetch("/example/" + file)).blob(), file);
    }
    const info = {};
    for (const field of ["name", "roll", "exam"]) info[field] = data.get(field);
    review(await api("/scan", data), info, isSample);
  } catch (e) {
    $("message").textContent = e.message;
  } finally {
    $("demo").disabled = $("check").disabled = false;
    $("check").textContent = "Calculate result →";
  }
}
form.onsubmit = (e) => {
  e.preventDefault();
  run(false);
};
$("demo").onclick = () => run(true);
$("back").onclick = () => {
  form.hidden = false;
  $("review").hidden = true;
  $("message").textContent = "";
  current = null;
};
$("save").onclick = async () => {
  if (!current || sample) return;
  $("save").disabled = true;
  try {
    const row = await api("/results", JSON.stringify(current));
    records.unshift(row);
    $("back").click();
    for (const name of ["name", "roll", "sheet"])
      form.elements[name].value = "";
    form.elements.sheet.onchange();
    render();
    $("records").scrollIntoView({ behavior: "smooth" });
  } catch (e) {
    $("message").textContent = e.message;
  } finally {
    $("save").disabled = false;
  }
};
api("/results")
  .then((data) => {
    records = data;
    render();
  })
  .catch(() => {
    $("message").textContent =
      "Could not load history. Restart the local server.";
  });
