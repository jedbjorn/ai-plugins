"use strict";

// The HTML includes every example, install prompt and guide without JavaScript.
const tabs = Array.from(document.querySelectorAll(".tabs a"));
const panels = tabs.map(tab => document.querySelector(tab.hash));

function showExample(selected) {
  tabs.forEach((tab, i) => {
    const active = selected === i;
    tab.tabIndex = active ? 0 : -1;
    tab.setAttribute("aria-selected", String(active));
    panels[i].hidden = !active;
  });
}

if (tabs.length) {
  tabs[0].parentNode.setAttribute("role", "tablist");
  tabs.forEach((tab, i) => {
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-controls", panels[i].id);
    panels[i].setAttribute("role", "tabpanel");
    panels[i].tabIndex = 0;
    tab.addEventListener("click", event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      showExample(i);
      history.replaceState(null, "", tab.hash);
    });
    tab.addEventListener("keydown", event => {
      const positions = {
        ArrowRight: (i + 1) % tabs.length, ArrowLeft: (i + tabs.length - 1) % tabs.length,
        Home: 0, End: tabs.length - 1,
      };
      if (!Object.hasOwn(positions, event.key)) return;
      event.preventDefault();
      tabs[positions[event.key]].focus();
      tabs[positions[event.key]].click();
    });
  });
  showExample(0);

  const editor = document.querySelector(".edit");
  const cuts = editor.querySelectorAll("[data-cut]");
  editor.querySelector(".switch").hidden = false;
  cuts.forEach(button => button.addEventListener("click", () => {
    editor.classList.toggle("raw", button.dataset.cut === "source");
    cuts.forEach(item => item.setAttribute("aria-pressed", String(item === button)));
  }));

  const scenes = Array.from(document.querySelectorAll(".scenes > div"));
  const next = document.querySelector(".step-link");
  const actions = ["See the review", "Check the correction", "Restart example"];
  let step = 0;
  function showStep() {
    scenes.forEach((scene, i) => { scene.hidden = i !== step; });
    document.querySelector(".step-number").textContent = "0" + (step + 1) + " / 03";
    next.firstChild.nodeValue = actions[step] + " ";
  }
  showStep();
  next.hidden = false;
  next.addEventListener("click", () => {
    step = (step + 1) % scenes.length;
    showStep();
  });
}

function preview(row, open) {
  const link = row.querySelector(".preview");
  link.setAttribute("aria-expanded", String(open));
  link.textContent = open ? "Hide prompt" : "View prompt";
  link.setAttribute("aria-label", link.textContent + " for " + row.querySelector(".edition").innerText.replace(/\s+/g, " "));
  row.querySelector(".prompt-row").hidden = !open;
}

document.querySelectorAll(".matrix tbody").forEach(row => {
  const link = row.querySelector(".preview");
  link.setAttribute("aria-controls", row.querySelector(".prompt").id);
  preview(row, false);
  link.addEventListener("click", event => {
    event.preventDefault();
    preview(row, link.getAttribute("aria-expanded") !== "true");
  });
});

function followHash() {
  const index = tabs.findIndex(tab => tab.hash === location.hash);
  if (index >= 0) {
    showExample(index);
    document.querySelector("#plugins").scrollIntoView({behavior: "instant"});
  }
  const row = document.getElementById(location.hash.slice(1))?.closest(".matrix tbody");
  if (row) {
    preview(row, true);
    row.scrollIntoView({behavior: "instant", block: "center"});
  }
}
window.addEventListener("hashchange", followHash);
followHash();

document.querySelectorAll("pre code.language-text").forEach((code, i) => {
  const wrapper = document.createElement("div");
  const pre = code.parentElement;
  pre.before(wrapper);
  wrapper.className = "snippet";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "copy";
  button.textContent = "Copy for agent";
  code.id = "request-" + i;
  button.dataset.copy = code.id;
  wrapper.append(pre, button);
});

const status = document.getElementById("copy-status");
let timer;
function message(text) {
  clearTimeout(timer);
  status.textContent = text;
  timer = setTimeout(() => { status.textContent = ""; }, 4200);
}

document.querySelectorAll("[data-copy]").forEach(button => {
  const target = document.getElementById(button.dataset.copy);
  const label = button.getAttribute("aria-label");
  let reset;
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(target.textContent.trim());
      button.textContent = "Copied";
      if (label) button.setAttribute("aria-label", label.replace("Copy for agent", "Copied"));
      button.classList.add("done");
      message("Prompt copied. Paste it into your local agent.");
      clearTimeout(reset);
      reset = setTimeout(() => {
        button.textContent = "Copy for agent";
        if (label) button.setAttribute("aria-label", label);
        button.classList.remove("done");
      }, 2400);
    } catch {
      const row = target.closest("tbody");
      if (row) preview(row, true);
      target.focus();
      const range = document.createRange();
      range.selectNodeContents(target);
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
      message("Clipboard access is blocked. Copy the selected prompt, then paste it into your agent.");
    }
  });
});
