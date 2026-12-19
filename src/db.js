const DB_NAME = "atelier_noir_db";
const DB_VER = 1;

function openDB() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VER);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains("carnet")) db.createObjectStore("carnet", { keyPath: "id" });
      if (!db.objectStoreNames.contains("drafts")) db.createObjectStore("drafts", { keyPath: "id" });
      if (!db.objectStoreNames.contains("punchlines")) db.createObjectStore("punchlines", { keyPath: "id" });
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export async function getAllCarnet() {
  const db = await openDB();
  return new Promise((resolve) => {
    const tx = db.transaction("carnet", "readonly");
    const req = tx.objectStore("carnet").getAll();
    req.onsuccess = () => resolve(req.result || []);
  });
}

export async function toggleCarnet(item) {
  const db = await openDB();
  const items = await getAllCarnet();
  const exists = items.some((x) => x.id === item.id);
  return new Promise((resolve) => {
    const tx = db.transaction("carnet", "readwrite");
    const store = tx.objectStore("carnet");
    if (exists) store.delete(item.id);
    else store.put({ ...item, savedAt: Date.now(), used: false, note: "" });
    tx.oncomplete = () => resolve(!exists);
  });
}

export async function saveDraft(text) {
  const db = await openDB();
  const tx = db.transaction("drafts", "readwrite");
  tx.objectStore("drafts").put({ id: "main", text, updatedAt: Date.now() });
}

export async function loadDraft() {
  const db = await openDB();
  return new Promise((resolve) => {
    const tx = db.transaction("drafts", "readonly");
    const req = tx.objectStore("drafts").get("main");
    req.onsuccess = () => resolve(req.result?.text || "");
  });
}

export async function exportCarnetJSON() {
  const items = await getAllCarnet();
  const draft = await loadDraft();
  return JSON.stringify({ exportedAt: new Date().toISOString(), items, draft }, null, 2);
}

export async function importCarnetJSON(raw) {
  const data = JSON.parse(raw);
  const db = await openDB();
  const tx = db.transaction("carnet", "readwrite");
  const store = tx.objectStore("carnet");
  for (const item of data.items || []) {
    if (item?.id) store.put(item);
  }
  if (typeof data.draft === "string") await saveDraft(data.draft);
}

export async function savePunchline(id, text) {
  const db = await openDB();
  const tx = db.transaction("punchlines", "readwrite");
  tx.objectStore("punchlines").put({ id, text, updatedAt: Date.now() });
}

export async function loadPunchline(id) {
  const db = await openDB();
  return new Promise((resolve) => {
    const tx = db.transaction("punchlines", "readonly");
    const req = tx.objectStore("punchlines").get(id);
    req.onsuccess = () => resolve(req.result?.text || "");
  });
}

export async function getAllPunchlines() {
  const db = await openDB();
  return new Promise((resolve) => {
    const tx = db.transaction("punchlines", "readonly");
    const req = tx.objectStore("punchlines").getAll();
    req.onsuccess = () => resolve(req.result || []);
  });
}

export async function deletePunchline(id) {
  const db = await openDB();
  const tx = db.transaction("punchlines", "readwrite");
  tx.objectStore("punchlines").delete(id);
}
