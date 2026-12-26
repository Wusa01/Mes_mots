let player;

function browserSay(text) {
  if (!window.speechSynthesis) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "fr-FR";
  u.rate = 0.85;
  speechSynthesis.speak(u);
}

function say(text) {
  if (player) player.pause();
  player = new Audio("/tts?text=" + encodeURIComponent(text));
  player.onerror = () => browserSay(text);
  player.play().catch(() => {});
}

document.querySelectorAll("[data-say]").forEach(b => {
  b.onclick = () => say(b.dataset.say);
  if (b.hasAttribute("data-auto")) say(b.dataset.say);
});

document.querySelectorAll(".acc").forEach(b => {
  b.onclick = () => {
    const a = document.getElementById("answer");
    a.setRangeText(b.textContent, a.selectionStart, a.selectionEnd, "end");
    a.focus();
  };
});
