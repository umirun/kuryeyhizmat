// Umumiy CSR kodi. Har bir loyihaning card.js fayli API_URL va renderItem(item) ni yozadi.
// card.js ichida renderList(box, items) bo'lsa, ro'yxat o'sha funksiya bilan chiziladi.

// Element yaratadi. textContent ishlatiladi: foydalanuvchi matni HTML sifatida bajarilmaydi (XSS himoyasi)
function el(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined && text !== null) element.textContent = String(text);
  return element;
}

function money(value) {
  return `${Number(value).toLocaleString("uz-UZ")} so'm`;
}

function dateText(value, withTime = true) {
  const options = withTime ? { dateStyle: "short", timeStyle: "short" } : { dateStyle: "short" };
  return new Date(value).toLocaleString("uz-UZ", options);
}

function start() {
  const list = document.getElementById("list");
  const statusText = document.getElementById("status");
  const prev = document.getElementById("prev");
  const next = document.getElementById("next");
  document.getElementById("api-url").textContent = API_URL;

  function draw(items) {
    if (typeof renderList === "function") renderList(list, items);
    else list.replaceChildren(...items.map(renderItem));
  }

  async function load(url) {
    statusText.textContent = "Yuklanmoqda...";
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error(`Server javobi: ${response.status}`);
      const data = await response.json();
      draw(data.results);
      statusText.textContent = `Topildi: ${data.count} ta`;
      prev.disabled = !data.previous;
      next.disabled = !data.next;
      prev.onclick = () => load(data.previous);
      next.onclick = () => load(data.next);
    } catch (error) {
      statusText.textContent = `Ma'lumotni olib bo'lmadi. ${error.message}`;
    }
  }

  document.getElementById("search-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const query = document.getElementById("search").value.trim();
    const glue = API_URL.includes("?") ? "&" : "?";
    load(query ? `${API_URL}${glue}search=${encodeURIComponent(query)}` : API_URL);
  });

  load(API_URL);
}

