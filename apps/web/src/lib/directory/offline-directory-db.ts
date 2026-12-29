import type { DirectoryContact } from "@/lib/directory/directory-types";
import { VERIFIED_PUBLIC_HELPLINES } from "@/lib/directory/verified-helplines";

const DB_NAME = "thor-solutions-directory";
const DB_VERSION = 1;
const CONTACTS_STORE = "contacts";
const META_STORE = "meta";

function openDirectoryDb(): Promise<IDBDatabase | null> {
  if (typeof window === "undefined" || !("indexedDB" in window)) {
    return Promise.resolve(null);
  }
  return new Promise((resolve) => {
    const req = window.indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(CONTACTS_STORE)) {
        db.createObjectStore(CONTACTS_STORE, { keyPath: "id" });
      }
      if (!db.objectStoreNames.contains(META_STORE)) {
        db.createObjectStore(META_STORE, { keyPath: "key" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => resolve(null);
  });
}

export interface DirectorySnapshot {
  contacts: DirectoryContact[];
  lastSyncedAt: string | null;
  storageBackend: "indexeddb" | "memory";
}

export async function loadOfflineContacts(): Promise<DirectorySnapshot> {
  const db = await openDirectoryDb();
  if (!db) {
    return {
      contacts: [...VERIFIED_PUBLIC_HELPLINES],
      lastSyncedAt: null,
      storageBackend: "memory",
    };
  }

  return new Promise((resolve) => {
    const tx = db.transaction([CONTACTS_STORE, META_STORE], "readwrite");
    const cStore = tx.objectStore(CONTACTS_STORE);
    const mStore = tx.objectStore(META_STORE);

    const getAllReq = cStore.getAll();
    const metaReq = mStore.get("lastSyncedAt");

    getAllReq.onsuccess = () => {
      const existing = (getAllReq.result as DirectoryContact[]) || [];
      const existingIds = new Set(existing.map((item) => item.id));
      const merged = [...existing];
      // Always ensure published national helplines are present offline without overwriting admin edits
      for (const seed of VERIFIED_PUBLIC_HELPLINES) {
        if (!existingIds.has(seed.id)) {
          cStore.put(seed);
          merged.push(seed);
        }
      }
      const metaVal = (metaReq.result as { value?: string } | undefined)?.value ?? null;
      resolve({
        contacts: merged,
        lastSyncedAt: metaVal,
        storageBackend: "indexeddb",
      });
    };
    getAllReq.onerror = () =>
      resolve({
        contacts: [...VERIFIED_PUBLIC_HELPLINES],
        lastSyncedAt: null,
        storageBackend: "memory",
      });
  });
}

export async function upsertOfflineContact(contact: DirectoryContact): Promise<void> {
  const db = await openDirectoryDb();
  if (!db) return;
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(CONTACTS_STORE, "readwrite");
    tx.objectStore(CONTACTS_STORE).put(contact);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error ?? new Error("Failed to save contact in IndexedDB."));
  });
}

export async function deleteOfflineContact(id: string): Promise<void> {
  const db = await openDirectoryDb();
  if (!db) return;
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(CONTACTS_STORE, "readwrite");
    tx.objectStore(CONTACTS_STORE).delete(id);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error ?? new Error("Failed to delete contact from IndexedDB."));
  });
}

export async function recordDirectorySync(timestampIso: string): Promise<void> {
  const db = await openDirectoryDb();
  if (!db) return;
  await new Promise<void>((resolve) => {
    const tx = db.transaction(META_STORE, "readwrite");
    tx.objectStore(META_STORE).put({ key: "lastSyncedAt", value: timestampIso });
    tx.oncomplete = () => resolve();
    tx.onerror = () => resolve();
  });
}
