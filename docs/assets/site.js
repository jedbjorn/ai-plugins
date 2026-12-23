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

  // The three sample pages have a round button for light and dark, like the real ones.
  document.querySelectorAll(".theme").forEach(button => {
    const sheet = button.closest(".sheet");
    function label() {
      button.title = sheet.classList.contains("dark") ? "Switch to light mode" : "Switch to dark mode";
      button.setAttribute("aria-label", button.title);
    }
    label();
    button.hidden = false;
    button.addEventListener("click", () => {
      sheet.classList.toggle("dark");
      label();
    });
  });
  function restart(sheet, show) {
    sheet.querySelectorAll("input").forEach(input => { input.checked = false; });
    sheet.querySelectorAll(".go, .again").forEach(button => { button.hidden = button.matches(".again"); });
    show();
    sheet.querySelector("input").focus();
  }

  const ask = document.querySelector(".ask");
  const questions = Array.from(ask.querySelectorAll("fieldset"));
  const [said, sendAnswers, rest, askAgain] = ask.querySelectorAll(".said, .go, .note, .again");
  const answered = () => questions.filter(question => !question.hidden && question.querySelector(":checked"));
  let open;
  function showAnswers() {
    const ready = answered().length;
    sendAnswers.disabled = !ready;
    sendAnswers.textContent = ready ? "Send " + ready + (ready === 1 ? " answer" : " answers") : "Send answers";
    rest.textContent = ready ? "The other " + (open - ready) + " stay here." : "Answer what you like. The rest stays.";
  }
  function askFromStart() {
    questions.forEach(question => { question.hidden = false; });
    open = Number(ask.dataset.open);
    said.textContent = "";
    showAnswers();
  }
  askFromStart();
  sendAnswers.hidden = false;
  ask.addEventListener("change", showAnswers);
  sendAnswers.addEventListener("click", () => {
    const ready = answered();
    ready.forEach(question => { question.hidden = true; });
    open -= ready.length;
    said.textContent = (ready.length === 1 ? "1 answer" : ready.length + " answers") + " sent. Your agent reads them and carries on.";
    showAnswers();
    askAgain.hidden = false;
    askAgain.focus();
  });
  askAgain.addEventListener("click", () => restart(ask, askFromStart));

  const settle = document.querySelector(".settle");
  const stages = settle.querySelector(".stages");
  const [conflict, cleanup] = stages.children;
  const sides = Array.from(settle.querySelectorAll("input"));
  const clashes = Array.from(settle.querySelectorAll(".clash"));
  const skipped = () => clashes.filter(clash => !clash.querySelector(":checked")).length;
  const [sendMarks, marks, settleAgain] = settle.querySelectorAll(".go, .note, .again");
  function showMarks() {
    conflict.hidden = false;
    cleanup.hidden = true;
    stages.style.minHeight = "";
    const left = skipped();
    marks.textContent = (left ? left + (left === 1 ? " conflict" : " conflicts") + " without an answer." : clashes.length + " marks.") + " The rest counts as right.";
  }
  showMarks();
  sendMarks.hidden = false;
  settle.addEventListener("change", showMarks);
  sendMarks.addEventListener("click", () => {
    // Each side has its line in the cleanup, in the same order.
    cleanup.querySelectorAll("[data-side]").forEach((file, i) => {
      const settled = sides[i].closest(".clash").querySelector(":checked");
      file.classList.toggle("gone", Boolean(settled) && !sides[i].checked);
      file.lastElementChild.textContent = !settled ? "Untouched" : sides[i].checked ? "Kept" : "Removed";
    });
    cleanup.querySelector(".about").textContent = [
      "Both conflicts are settled. Each decision now lives in one place.",
      "One conflict is settled. The one you skipped stays untouched.",
      "You skipped both conflicts, so their lines stay untouched."][skipped()];
    const height = settle.offsetHeight;
    conflict.hidden = true;
    cleanup.hidden = false;
    marks.textContent = "Batch 1 of 2 sent.";
    sendMarks.hidden = true;
    settleAgain.hidden = false;
    // The cleanup is shorter. Keep the height so the page below stays where it was.
    stages.style.minHeight = stages.offsetHeight + height - settle.offsetHeight + "px";
    settleAgain.focus();
  });
  settleAgain.addEventListener("click", () => restart(settle, showMarks));

  // A chip shows only its part, and Done unfolds. The same chip again, or All, brings everything back.
  const track = document.querySelector(".track");
  const chips = Array.from(track.querySelectorAll(".chips button"));
  track.querySelector(".chips").hidden = false;
  chips.forEach(chip => chip.addEventListener("click", () => {
    const only = chip.getAttribute("aria-pressed") === "true" ? "" : chip.dataset.show;
    chips.forEach(item => item.setAttribute("aria-pressed", String(item.dataset.show === only)));
    Array.from(track.querySelector(".states").children).forEach(part => {
      part.hidden = only !== "" && part.dataset.state !== only;
      if (part.open !== undefined) part.open = part.dataset.state === only;
    });
  }));
}

function preview(row, open) {
  const link = row.querySelector(".preview");
  link.setAttribute("aria-expanded", String(open));
  link.textContent = open ? "Hide prompt" : "View prompt";
  link.setAttribute("aria-label", link.textContent + " for " + row.dataset.edition);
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
