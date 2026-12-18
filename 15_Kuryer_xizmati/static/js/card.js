const API_URL = "/api/branches/?is_active=true";

function metaRow(label, value) {
  const row = el("div");
  row.append(el("dt", "", label), el("dd", "", value));
  return row;
}

function renderItem(branch) {
  const tile = el("article", "tile");
  const top = el("div", "tile-top");
  const code = `${branch.city.slice(0, 3).toUpperCase()}-${String(branch.id).padStart(3, "0")}`;
  top.append(el("span", "code", code), el("span", branch.is_open ? "state on" : "state", branch.is_open ? "Ochiq" : "Yopiq"));
  const meta = el("dl", "meta");
  meta.append(
    metaRow("Ish vaqti", `${branch.opens.slice(0, 5)} – ${branch.closes.slice(0, 5)}`),
    metaRow("Telefon", branch.phone),
  );
  tile.append(top, el("h2", "", `${branch.city} · ${branch.name}`), el("p", "addr", branch.address), meta);
  return tile;
}
