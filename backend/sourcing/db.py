"""SQLite-opslag voor de sourcing-tool."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from typing import Any

import config

_lock = threading.RLock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS zoekopdrachten (
    id INTEGER PRIMARY KEY,
    titel TEXT NOT NULL,
    vakgebied TEXT,
    ervaring TEXT,
    landen TEXT,          -- JSON-lijst
    talen TEXT,           -- JSON-lijst
    tekst TEXT,
    eisen TEXT,           -- JSON-lijst
    wensen TEXT,          -- JSON-lijst
    zoekplan TEXT,        -- JSON-object (zie zoekplan.py)
    instellingen TEXT,    -- JSON-object
    zoektermen TEXT,      -- JSON-lijst (door AI of regels bepaald)
    status TEXT DEFAULT 'wachtrij',   -- wachtrij | bezig | klaar | fout | gestopt
    fase TEXT DEFAULT '',
    voortgang TEXT DEFAULT '{}',      -- JSON met tellers
    fout TEXT,
    aangemaakt REAL,
    gestart REAL,
    afgerond REAL
);
CREATE TABLE IF NOT EXISTS kandidaten (
    id INTEGER PRIMARY KEY,
    zoekopdracht_id INTEGER NOT NULL,
    slug TEXT,
    bron_url TEXT,
    bron_type TEXT,
    naam TEXT,
    headline TEXT,
    stad TEXT,
    land TEXT,
    over TEXT,
    ervaring TEXT,        -- JSON
    opleiding TEXT,       -- JSON
    vaardigheden TEXT,    -- JSON
    talen TEXT,           -- JSON
    open_voor_werk INTEGER,
    email TEXT,
    prive INTEGER DEFAULT 0,
    html_hash TEXT,
    opgehaald REAL,
    score INTEGER,
    eis_resultaten TEXT,  -- JSON: [{eis, status, uitleg}]
    reden TEXT,
    samenvatting TEXT,
    beoordeeld_door TEXT, -- 'ai' of 'regels'
    status TEXT DEFAULT 'Nieuw',   -- Nieuw | Goedgekeurd | Twijfel | Afgewezen
    notitie TEXT DEFAULT '',
    mail_taal TEXT DEFAULT 'en',
    mail_toon TEXT DEFAULT 'pers',
    mail_onderwerp TEXT DEFAULT '',
    mail_tekst TEXT DEFAULT '',
    mail_gecontroleerd INTEGER DEFAULT 0,
    bijgewerkt REAL,
    UNIQUE(zoekopdracht_id, slug)
);
CREATE TABLE IF NOT EXISTS scrape_log (
    id INTEGER PRIMARY KEY,
    zoekopdracht_id INTEGER,
    ts REAL,
    niveau TEXT,     -- info | ok | waarschuwing | fout
    bericht TEXT,
    url TEXT,
    status INTEGER,
    ms REAL
);
CREATE TABLE IF NOT EXISTS sessies (
    id TEXT PRIMARY KEY,  -- sha256 van de sessiecookie
    oid TEXT,             -- vaste gebruikers-ID in Entra ID
    naam TEXT,
    email TEXT,
    aangemaakt REAL,
    verloopt REAL
);
CREATE INDEX IF NOT EXISTS idx_log_zoek ON scrape_log(zoekopdracht_id, id);
CREATE INDEX IF NOT EXISTS idx_kand_zoek ON kandidaten(zoekopdracht_id);
"""

JSON_VELDEN = {
    "landen", "talen", "eisen", "wensen", "zoekplan", "instellingen", "zoektermen", "voortgang",
    "ervaring", "opleiding", "vaardigheden", "eis_resultaten",
}


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.SOURCING_DB, check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init() -> None:
    with _lock:
        conn = connect()
        conn.executescript(SCHEMA)
        # Migratie: kolommen die in oudere databases nog ontbreken.
        kolommen = {r[1] for r in conn.execute("PRAGMA table_info(zoekopdrachten)")}
        for kolom in ("wensen", "zoekplan"):
            if kolom not in kolommen:
                conn.execute(f"ALTER TABLE zoekopdrachten ADD COLUMN {kolom} TEXT")
        # Een zoekopdracht die 'bezig' was toen de server stopte, is afgebroken.
        conn.execute("UPDATE zoekopdrachten SET status='gestopt', fase='onderbroken' WHERE status IN ('bezig','wachtrij')")
        conn.commit()
        conn.close()
    opschonen()


def rij_naar_dict(rij: sqlite3.Row | None) -> dict | None:
    if rij is None:
        return None
    d = dict(rij)
    for k, v in d.items():
        if k in JSON_VELDEN and isinstance(v, str):
            try:
                d[k] = json.loads(v)
            except json.JSONDecodeError:
                pass
    return d


def query(sql: str, params: tuple | list = ()) -> list[dict]:
    with _lock:
        conn = connect()
        rijen = conn.execute(sql, params).fetchall()
        conn.close()
    return [rij_naar_dict(r) for r in rijen]


def query_een(sql: str, params: tuple | list = ()) -> dict | None:
    r = query(sql, params)
    return r[0] if r else None


def uitvoeren(sql: str, params: tuple | list = ()) -> int:
    with _lock:
        conn = connect()
        cur = conn.execute(sql, params)
        conn.commit()
        rid = cur.lastrowid
        conn.close()
    return rid


def _waarde(k: str, v: Any) -> Any:
    if k in JSON_VELDEN and not isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, bool):
        return int(v)
    return v


def invoegen(tabel: str, data: dict) -> int:
    kolommen = list(data)
    sql = f"INSERT INTO {tabel} ({', '.join(kolommen)}) VALUES ({', '.join('?' for _ in kolommen)})"
    return uitvoeren(sql, [_waarde(k, data[k]) for k in kolommen])


def bijwerken(tabel: str, rid: int, data: dict) -> None:
    if not data:
        return
    sets = ", ".join(f"{k} = ?" for k in data)
    uitvoeren(f"UPDATE {tabel} SET {sets} WHERE id = ?", [_waarde(k, v) for k, v in data.items()] + [rid])


def log(zoek_id: int, niveau: str, bericht: str, url: str | None = None, status: int | None = None, ms: float | None = None) -> None:
    uitvoeren(
        "INSERT INTO scrape_log (zoekopdracht_id, ts, niveau, bericht, url, status, ms) VALUES (?,?,?,?,?,?,?)",
        (zoek_id, time.time(), niveau, bericht, url, status, ms),
    )


def opschonen() -> int:
    """Verwijdert zoekopdrachten (met kandidaten en log) ouder dan de bewaartermijn."""
    grens = time.time() - config.BEWAARTERMIJN_DAGEN * 86400
    oud = query("SELECT id FROM zoekopdrachten WHERE aangemaakt < ? AND status NOT IN ('bezig','wachtrij')", (grens,))
    for z in oud:
        uitvoeren("DELETE FROM kandidaten WHERE zoekopdracht_id=?", (z["id"],))
        uitvoeren("DELETE FROM scrape_log WHERE zoekopdracht_id=?", (z["id"],))
        uitvoeren("DELETE FROM zoekopdrachten WHERE id=?", (z["id"],))
    return len(oud)
