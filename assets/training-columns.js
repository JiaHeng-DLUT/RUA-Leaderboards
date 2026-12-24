const training = {
  "libero": {
    "captain-4b": {
      "sft": true,
      "rl": true
    },
    "neso-4b": {
      "sft": true,
      "rl": true
    },
    "fast-rua-4b-sft": {
      "sft": true,
      "rl": false
    },
    "pear-27b": {
      "sft": false,
      "rl": true
    },
    "turborua-4b-rl": {
      "sft": true,
      "rl": true
    },
    "turborua-4b-sft": {
      "sft": true,
      "rl": false
    },
    "guava-4b": {
      "sft": true,
      "rl": false
    },
    "tinyastral-4b": {
      "sft": true,
      "rl": false
    },
    "pyrua-lean-coder-4b": {
      "sft": false,
      "rl": true
    },
    "spar-9b-rl-libero-fast": {
      "sft": true,
      "rl": true
    },
    "pyrua-coder-1-0": {
      "sft": true,
      "rl": true
    },
    "smolrua-omni-2b-sft": {
      "sft": true,
      "rl": false
    },
    "smolrua-vl-2b-sft": {
      "sft": true,
      "rl": false
    },
    "pear-go-27b": {
      "sft": false,
      "rl": true
    }
  },
  "robodojo": {}
};

// Enhance the published table after hydration, including client-side navigation.
const stages = { sft: "Supervised fine-tuning", rl: "Reinforcement learning" };

function addColumns() {
  const table = document.querySelector("main table");
  const header = table?.tHead?.rows[0];
  if (header?.cells[1]?.textContent !== "Agent") return;
  const bench = location.pathname.split("/").filter(Boolean).pop();
  const agents = training[bench] ?? training.libero;
  if (!agents || !Object.keys(agents).length) return;

  for (const row of table.rows) {
    const id = row.cells[1]?.querySelector("a")?.pathname.split("/").filter(Boolean).pop();
    if (row !== header && !id) continue;
    const key = row === header ? "header" : id;
    if (row.cells[2]?.dataset.agentTraining === key) continue;
    row.querySelectorAll("[data-agent-training]").forEach(cell => cell.remove());
    const average = row.cells[2];
    for (const [stage, label] of Object.entries(stages)) {
      const cell = document.createElement(row === header ? "th" : "td");
      cell.dataset.agentTraining = key;
      cell.style.textAlign = "center";
      cell.style.paddingInline = "7px";
      if (row === header) {
        cell.scope = "col";
        cell.className = "font-normal text-ink-3";
        cell.textContent = stage.toUpperCase();
        cell.title = label;
      } else {
        const used = agents[id]?.[stage];
        cell.className = used ? "font-semibold text-ink" : "text-ink-3";
        cell.textContent = used == null ? "?" : used ? "✓" : "";
        cell.title = label + ": " + (used == null ? "Unknown" : used ? "Yes" : "No");
        cell.setAttribute("aria-label", cell.title);
      }
      row.insertBefore(cell, average);
    }
  }
}

function start() {
  addColumns();
  new MutationObserver(records => {
    if (records.some(record => Array.from(record.addedNodes).some(node =>
      node.matches?.("table, thead, tbody, tr") || node.querySelector?.("table, tr")
    ))) addColumns();
  }).observe(document.getElementById("root"), { childList: true, subtree: true });
}

if (document.readyState === "complete") start();
else window.addEventListener("load", start, { once: true });
