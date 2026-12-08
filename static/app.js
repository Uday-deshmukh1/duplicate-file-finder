let token = "";
let state = {};
const $ = (selector) => document.querySelector(selector);
const el = (tag, value, className) => {
  const n = document.createElement(tag);
  if (value !== undefined) n.textContent = value;
  if (className) n.className = className;
  return n;
};
function notice(message, error = false) {
  $("#notice").textContent = message;
  $("#notice").className = error ? "error" : "";
}
function button(label, action, className = "secondary") {
  const b = el("button", label, className);
  b.type = "button";
  b.onclick = async () => {
    b.disabled = true;
    try {
      await action();
    } catch (e) {
      notice(e.message, true);
    } finally {
      b.disabled = false;
    }
  };
  return b;
}
function item(title, detail, tag = "") {
  const n = el("article", undefined, "item");
  n.append(el("h3", title));
  if (tag) n.append(el("span", tag, "tag"));
  n.append(el("p", detail));
  return n;
}
function empty(target, message) {
  target.replaceChildren(el("p", message, "empty"));
}
function stats(values) {
  const target = $("#stats");
  target.replaceChildren();
  for (const [label, value] of values) {
    const n = el("div", undefined, "stat");
    n.append(el("strong", String(value)), el("span", label));
    target.append(n);
  }
}
function download(name, value) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], { type: "application/json" }),
  );
  const a = el("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function api(payload) {
  const response = await fetch("/api/action", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-App-Token": token },
    body: JSON.stringify(payload),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Request failed");
  state = body.data;
  render();
  return body.result;
}
function form(selector, action) {
  $(selector).onsubmit = async (event) => {
    event.preventDefault();
    const f = event.currentTarget;
    const submit = f.querySelector("[type=submit]");
    submit.disabled = true;
    try {
      await action(Object.fromEntries(new FormData(f)));
      notice("Done.");
    } catch (e) {
      notice(e.message, true);
    } finally {
      submit.disabled = false;
    }
  };
}
async function start() {
  try {
    const response = await fetch("/api/state");
    if (!response.ok) throw new Error("Could not load local data.");
    const body = await response.json();
    token = body.token;
    state = body.data;
    render();
  } catch (e) {
    notice(e.message, true);
  }
}

let report = null;
function render() {
  stats([
    ["Duplicate groups", report?.groups.length || 0],
    ["Redundant bytes", report?.redundant_bytes || 0],
  ]);
}
$("#scan").onclick = async () => {
  const files = [...$("#files").files];
  if (files.length < 2) {
    notice("Choose at least two files.", true);
    return;
  }
  if (files.some((f) => f.size > 100 * 1024 * 1024)) {
    notice(
      "One file exceeds 100 MB. Use the Python scanner for large files.",
      true,
    );
    return;
  }
  $("#scan").disabled = true;
  $("#files").disabled = true;
  $("#export").disabled = true;
  report = null;
  render();
  $("#list").replaceChildren();
  try {
    const sizes = new Map();
    for (const f of files) {
      if (!sizes.has(f.size)) sizes.set(f.size, []);
      sizes.get(f.size).push(f);
    }
    const groups = [];
    let hashed = 0;
    for (const [size, candidates] of sizes) {
      if (candidates.length < 2) continue;
      const hashes = new Map();
      for (const f of candidates) {
        $("#progress").textContent = "Reading " + f.name;
        const buffer = await f.arrayBuffer();
        const digest = await crypto.subtle.digest("SHA-256", buffer);
        const hash = [...new Uint8Array(digest)]
          .map((b) => b.toString(16).padStart(2, "0"))
          .join("");
        if (!hashes.has(hash)) hashes.set(hash, []);
        hashes.get(hash).push(f.name);
        hashed++;
      }
      for (const [sha256, names] of hashes)
        if (names.length > 1) groups.push({ sha256, size, files: names });
    }
    report = {
      groups,
      hashed_files: hashed,
      redundant_bytes: groups.reduce(
        (sum, g) => sum + g.size * (g.files.length - 1),
        0,
      ),
      errors: [],
    };
    render();
    const list = $("#list");
    list.replaceChildren();
    if (!groups.length)
      empty(list, "No duplicate contents found in your selection.");
    for (const [i, g] of groups.entries())
      list.append(
        item(
          "Group " + (i + 1) + " · " + g.size + " bytes each",
          g.files.join("\n") + "\nSHA-256: " + g.sha256,
          g.files.length + " copies",
        ),
      );
    $("#progress").textContent =
      "Scan complete. " + hashed + " candidate files hashed.";
    $("#export").disabled = false;
    notice("Finished. Your original files remain unchanged.");
  } catch (e) {
    notice("Could not read a file: " + e.message, true);
    $("#progress").textContent = "Scan stopped. Select files and try again.";
  } finally {
    $("#scan").disabled = false;
    $("#files").disabled = false;
  }
};
$("#files").onchange = () => {
  report = null;
  $("#export").disabled = true;
  $("#list").replaceChildren();
  $("#progress").textContent = "";
  render();
};
$("#export").onclick = () => {
  if (report) download("duplicate-report.json", report);
};
start();
