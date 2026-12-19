#!/usr/bin/env python3
import argparse
import csv
import json
import os
import re
import socket
import sqlite3
import subprocess
import sys
import time

try:
    import requests
except ImportError:
    requests = None

try:
    from colorama import Fore, Style, init as c_init
    c_init(autoreset=True)
except ImportError:
    class _D:
        def __getattr__(self, n): return ""
    Fore = Style = _D()

VERSION = "2.1"
CREATOR = "Absolut"
BASE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
DB = os.path.join(BASE, "data", "absint.db")
SCHEMA = os.path.join(BASE, "schema.sql")
LOG = os.path.join(BASE, "absint.log")

DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USER_RE = re.compile(r"^[a-zA-Z0-9_.-]{2,64}$")
IP_RE = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")

def log(m):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {m}\n")
    except Exception:
        pass

class UI:
    info = staticmethod(lambda m: print(Fore.CYAN + f"[*] {m}"))
    ok = staticmethod(lambda m: print(Fore.GREEN + f"[+] {m}"))
    warn = staticmethod(lambda m: print(Fore.YELLOW + f"[!] {m}"))
    err = staticmethod(lambda m: print(Fore.RED + f"[-] {m}"))

class Banner:
    @staticmethod
    def show():
        art = r"""
   ╔══════════════════════════════════════════════════════════════╗
   ║                                                              ║
   ║      ▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄      ║
   ║     ██  ▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄  ██     ║
   ║     ██ ██                                            ██ ██    ║
   ║     ██ ██   ▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄    ██ ██    ║
   ║     ██ ██  ██  ▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄  ██  ██ ██    ║
   ║     ██ ██  ██ ██  ▄▄▄▄▄▄▄▄  ▄▄▄▄▄▄▄▄  ██  ██  ██ ██ ██    ║
   ║     ██ ██  ██ ██ ██  ▀▀▀▀  ██  ▀▀▀▀  ██ ██  ██  ██ ██ ██    ║
   ║     ██ ██  ██ ██ ██  ▄▄▄▄  ██  ▄▄▄▄  ██ ██  ██  ██ ██ ██    ║
   ║     ██ ██  ██ ██  ▀▀▀▀▀▀▀▀  ▀▀▀▀▀▀▀▀  ██  ██  ██ ██ ██    ║
   ║     ██ ██  ██  ██                    ██  ██  ██  ██ ██    ║
   ║     ██ ██  ██   ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀   ██  ██ ██    ║
   ║     ██ ██   ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀    ██ ██    ║
   ║     ██ ██                                            ██ ██    ║
   ║     ██  ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀  ██     ║
   ║      ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀      ║
   ║                                                              ║
   ║            A B S I N T   //   GHOST PROTOCOL                 ║
   ║                                                              ║
   ╚══════════════════════════════════════════════════════════════╝
        """
        print(Fore.MAGENTA + art)
        print(Fore.YELLOW + f"   Absint v{VERSION} | OSINT Ingest & Correlation")
        print(Fore.CYAN + f"   Creator: {CREATOR}\n")

class Absint:
    def __init__(self):
        os.makedirs(os.path.dirname(DB), exist_ok=True)
        self.conn = sqlite3.connect(DB)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        if not os.path.exists(SCHEMA):
            UI.err("schema.sql não encontrado.")
            sys.exit(1)
        with open(SCHEMA, "r", encoding="utf-8") as f:
            self.conn.executescript(f.read())
        self.conn.commit()

    def add_entity(self, etype, value, source="manual"):
        value = value.strip().lower()
        if not value:
            return None
        row = self.conn.execute("SELECT id FROM entities WHERE type=? AND value=?", (etype, value)).fetchone()
        if row:
            return row["id"]
        cur = self.conn.execute("INSERT INTO entities(type, value, source) VALUES (?, ?, ?)", (etype, value, source))
        self.conn.commit()
        return cur.lastrowid

    def add_relation(self, ta, va, tb, vb, rel, source="manual"):
        id_a = self.add_entity(ta, va, source)
        id_b = self.add_entity(tb, vb, source)
        if not id_a or not id_b:
            return False
        try:
            self.conn.execute("INSERT OR IGNORE INTO relations(entity_a, entity_b, relation, source) VALUES (?, ?, ?, ?)", (id_a, id_b, rel, source))
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            UI.err(f"Erro relação: {e}")
            return False
