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

    def d_crtsh(self, domain):
        if not requests:
            return UI.err("Instala requests: pip install requests")
        if not DOMAIN_RE.match(domain):
            return UI.err("Domínio inválido")
        UI.info(f"crt.sh -> {domain}")
        try:
            r = requests.get(f"https://crt.sh/?q=%25.{domain}&output=json", timeout=25)
            if r.status_code != 200:
                return UI.err(f"Status {r.status_code}")
            subs = set()
            for item in r.json():
                for name in str(item.get("name_value", "")).split("\n"):
                    name = name.strip().lower().lstrip("*.")
                    if name.endswith(domain) and DOMAIN_RE.match(name):
                        subs.add(name)
            for s in subs:
                self.add_relation("domain", domain, "domain", s, "has_subdomain", "crt.sh")
            UI.ok(f"{len(subs)} subdomínios")
        except Exception as e:
            UI.err(f"crt.sh: {e}")

    def d_dns(self, domain):
        if not DOMAIN_RE.match(domain):
            return UI.err("Domínio inválido")
        UI.info(f"DNS -> {domain}")
        ips = set()
        try:
            _, _, addrs = socket.gethostbyname_ex(domain)
            ips.update(addrs)
        except Exception:
            pass
        if not ips:
            try:
                out = subprocess.check_output(["nslookup", domain], stderr=subprocess.DEVNULL, timeout=10).decode(errors="ignore")
                ips.update([ip for ip in re.findall(r"Address:\s*([0-9.]+)", out) if not ip.startswith("127.")])
            except Exception:
                pass
        for ip in ips:
            self.add_relation("domain", domain, "ip", ip, "resolves_to", "dns")
        UI.ok(f"{len(ips)} IPs" if ips else "Nenhum IP")

    def d_whois(self, domain):
        if not DOMAIN_RE.match(domain):
            return UI.err("Domínio inválido")
        UI.info(f"WHOIS -> {domain}")
        try:
            out = subprocess.check_output(["whois", domain], stderr=subprocess.DEVNULL, timeout=20).decode(errors="ignore")
        except FileNotFoundError:
            return UI.warn("Instala: pkg install whois")
        except Exception as e:
            return UI.err(f"whois: {e}")
        emails = set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", out))
        for em in emails:
            self.add_relation("domain", domain, "email", em.lower(), "whois_contact", "whois")
        UI.ok(f"{len(emails)} emails")

    def d_holehe(self, email):
        email = email.strip().lower()
        if not EMAIL_RE.match(email):
            return UI.err("Email inválido")
        UI.info(f"Holehe -> {email}")
        out = None
        for cmd in (["holehe", email], ["python", "-m", "holehe", email]):
            try:
                out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=180).decode(errors="ignore")
                break
            except FileNotFoundError:
                continue
            except Exception:
                break
        if not out:
            return UI.err("Holehe não rodou")
        c = 0
        for line in out.splitlines():
            m = re.search(r"\[\+\]\s+(\S+)", line)
            if m:
                self.add_relation("email", email, "service", m.group(1).lower(), "registered_on", "holehe")
                c += 1
        UI.ok(f"{c} serviços")

    def d_maigret(self, username):
        u = username.strip()
        if not USER_RE.match(u):
            return UI.err("Username inválido")
        UI.info(f"Maigret -> {u}")
        cmds = []
        p = os.path.expanduser("~/tools/maigret/maigret.py")
        if os.path.exists(p):
            cmds.append(["python", p, u, "--json", "ndjson"])
        cmds.append(["maigret", u, "--json", "ndjson"])
        out = None
        for cmd in cmds:
            try:
                out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=240).decode(errors="ignore")
                break
            except FileNotFoundError:
                continue
            except Exception:
                break
        if not out:
            return UI.err("Maigret não rodou")
        c = 0
        for line in out.splitlines():
            try:
                o = json.loads(line)
            except Exception:
                continue
            if (o.get("status") or {}).get("status") == "Claimed" and (o.get("url_user") or o.get("url")):
                if self.add_relation("username", u.lower(), "url", o.get("url_user") or o.get("url"), "profile", "maigret"):
                    c += 1
        UI.ok(f"{c} perfis")

    def d_harv(self, domain):
        if not DOMAIN_RE.match(domain):
            return UI.err("Domínio inválido")
        UI.info(f"theHarvester -> {domain}")
        h = os.path.expanduser("~/tools/theHarvester/theHarvester.py")
        cmds = [["python", h, "-d", domain, "-b", "all"]] if os.path.exists(h) else []
        cmds.append(["theHarvester", "-d", domain, "-b", "all"])
        out = None
        for cmd in cmds:
            try:
                out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=240).decode(errors="ignore")
                break
            except FileNotFoundError:
                continue
            except Exception:
                break
        if not out:
            return UI.err("theHarvester não rodou")
        ems = set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", out))
        for e in ems:
            self.add_relation("domain", domain, "email", e.lower(), "harvester_email", "theHarvester")
        UI.ok(f"{len(ems)} emails")

    def d_hibp(self, email):
        email = email.strip().lower()
        if not EMAIL_RE.match(email):
            return UI.err("Email inválido")
        if not requests:
            return UI.err("Instala requests")
        UI.info(f"HIBP -> {email}")
        try:
            r = requests.get(f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}?truncateResponse=true",
                             headers={"User-Agent": "Absint/2.1"}, timeout=20)
            if r.status_code == 200:
                for breach in r.json():
                    self.add_relation("email", email, "service", breach.get("Name", "").lower(), "breached", "hibp")
                UI.ok(f"{len(r.json())} vazamentos")
            elif r.status_code == 404:
                UI.ok("Nenhum vazamento encontrado")
            else:
                UI.warn(f"Status {r.status_code}")
        except Exception as e:
            UI.err(f"HIBP: {e}")

    def d_shodan(self, ip):
        ip = ip.strip()
        if not IP_RE.match(ip):
            return UI.err("IP inválido")
        if not requests:
            return UI.err("Instala requests")
        UI.info(f"Shodan InternetDB -> {ip}")
        try:
            r = requests.get(f"https://internetdb.shodan.io/{ip}", timeout=20)
            if r.status_code != 200:
                return UI.warn(f"Status {r.status_code}")
            data = r.json()
            for port in data.get("ports", []):
                self.add_relation("ip", ip, "port", str(port), "open_port", "shodan")
            for host in data.get("hostnames", []):
                self.add_relation("ip", ip, "domain", host.lower(), "hostname", "shodan")
            for vuln in data.get("vulns", []):
                self.add_relation("ip", ip, "cve", vuln.lower(), "vulnerable", "shodan")
            UI.ok(f"{len(data.get('ports', []))} portas, {len(data.get('vulns', []))} vulns")
        except Exception as e:
            UI.err(f"Shodan: {e}")

    def d_urlscan(self, domain):
        if not DOMAIN_RE.match(domain):
            return UI.err("Domínio inválido")
        if not requests:
            return UI.err("Instala requests")
        UI.info(f"URLScan -> {domain}")
        try:
            r = requests.get("https://urlscan.io/api/v1/search/", params={"q": f"domain:{domain}", "size": 20}, timeout=25)
            if r.status_code != 200:
                return UI.warn(f"Status {r.status_code}")
            results = r.json().get("results", [])
            for item in results:
                page = item.get("page", {})
                url = page.get("url")
                server = page.get("server")
                if url:
                    self.add_relation("domain", domain, "url", url, "scanned_url", "urlscan")
                if server:
                    self.add_relation("domain", domain, "service", server.lower(), "server", "urlscan")
            UI.ok(f"{len(results)} resultados")
        except Exception as e:
            UI.err(f"URLScan: {e}")

    def d_virustotal(self, target):
        target = target.strip().lower()
        if not requests:
            return UI.err("Instala requests")
        UI.info(f"VirusTotal -> {target}")
        api_key = os.environ.get("VT_API_KEY")
        if not api_key:
            return UI.warn("Define VT_API_KEY no ambiente (export VT_API_KEY=...)")
        headers = {"x-apikey": api_key}
        try:
            if DOMAIN_RE.match(target):
                r = requests.get(f"https://www.virustotal.com/api/v3/domains/{target}", headers=headers, timeout=20)
            elif IP_RE.match(target):
                r = requests.get(f"https://www.virustotal.com/api/v3/ip_addresses/{target}", headers=headers, timeout=20)
            else:
                return UI.err("Alvo inválido (domínio ou IP)")
            if r.status_code != 200:
                return UI.warn(f"Status {r.status_code}")
            attrs = r.json().get("data", {}).get("attributes", {})
            stats = attrs.get("last_analysis_stats", {})
            for k, v in stats.items():
                if v:
                    self.add_relation("domain" if DOMAIN_RE.match(target) else "ip", target, "vt_stat", f"{k}:{v}", "virustotal", "virustotal")
            UI.ok(f"Stats: {stats}")
        except Exception as e:
            UI.err(f"VirusTotal: {e}")

    def d_censys(self, target):
        if not requests:
            return UI.err("Instala requests")
        UI.info(f"Censys -> {target}")
        api_id = os.environ.get("CENSYS_API_ID")
        api_secret = os.environ.get("CENSYS_API_SECRET")
        if not api_id or not api_secret:
            return UI.warn("Define CENSYS_API_ID e CENSYS_API_SECRET")
        try:
            r = requests.post("https://search.censys.io/api/v2/hosts/search",
                              auth=(api_id, api_secret),
                              json={"q": target, "per_page": 20}, timeout=25)
            if r.status_code != 200:
                return UI.warn(f"Status {r.status_code}")
            hits = r.json().get("result", {}).get("hits", [])
            for hit in hits:
                ip = hit.get("ip")
                if ip:
                    self.add_relation("domain", target, "ip", ip, "censys_host", "censys")
            UI.ok(f"{len(hits)} hosts")
        except Exception as e:
            UI.err(f"Censys: {e}")

    def show(self, v):
        v = v.strip().lower()
        rows = self.conn.execute("SELECT * FROM entities WHERE value LIKE ?", (f"%{v}%",)).fetchall()
        if not rows:
            return UI.warn("Nada encontrado")
        for r in rows:
            print(Fore.YELLOW + f"[{r['type']}] {r['value']} ({r['source']})")
            for rel in self.conn.execute("SELECT e2.type, e2.value, r.relation, r.source FROM relations r JOIN entities e2 ON e2.id=r.entity_b WHERE r.entity_a=?", (r["id"],)).fetchall():
                print(Fore.CYAN + f"  -> {rel['relation']}: [{rel['type']}] {rel['value']} ({rel['source']})")

    def stats(self):
        print(Fore.YELLOW + "\n=== STATS ===")
        for r in self.conn.execute("SELECT type, COUNT(*) n FROM entities GROUP BY type ORDER BY n DESC"):
            print(Fore.CYAN + f"{r['type']:12s} {r['n']}")
        print(Fore.GREEN + f"Total: {self.conn.execute('SELECT COUNT(*) FROM entities').fetchone()[0]} | Relações: {self.conn.execute('SELECT COUNT(*) FROM relations').fetchone()[0]}")

    def dump(self, fmt="json"):
        ts = time.strftime("%Y%m%d_%H%M%S")
        if fmt == "csv":
            out = os.path.join(BASE, f"absint_{ts}.csv")
            with open(out, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["type", "value", "source", "first_seen"])
                for r in self.conn.execute("SELECT type, value, source, first_seen FROM entities"):
                    w.writerow([r["type"], r["value"], r["source"], r["first_seen"]])
            UI.ok(f"CSV: {out}")
        else:
            out = os.path.join(BASE, f"absint_{ts}.json")
            data = {"entities": [dict(r) for r in self.conn.execute("SELECT * FROM entities")],
                    "relations": [dict(r) for r in self.conn.execute("SELECT * FROM relations")]}
            with open(out, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            UI.ok(f"JSON: {out}")

    def clear(self):
        if input(Fore.RED + "Apaga TUDO. Digita CONFIRMAR: " + Style.RESET_ALL).strip() == "CONFIRMAR":
            self.conn.execute("DELETE FROM relations")
            self.conn.execute("DELETE FROM entities")
            self.conn.commit()
            UI.ok("Limpo")
        else:
            UI.warn("Cancelado")

class Menu:
    def __init__(self):
        self.app = Absint()

    def ask(self, p, d=None):
        v = input(Fore.CYAN + p + Style.RESET_ALL).strip()
        return v if v else d

    def run(self):
        while True:
            Banner.show()
            print(Fore.YELLOW + "┌──────────────────────────────────────────────┐")
            print(Fore.YELLOW + "│                 M E N U   A B S I N T        │")
            print(Fore.YELLOW + "├──────────────────────────────────────────────┤")
            print(Fore.CYAN +   "│ 01  Domínio completo (crt.sh+DNS+WHOIS)      │")
            print(Fore.CYAN +   "│ 02  Email (Holehe + HIBP)                    │")
            print(Fore.CYAN +   "│ 03  Username (Maigret)                       │")
            print(Fore.CYAN +   "│ 04  Domínio (theHarvester)                   │")
            print(Fore.CYAN +   "│ 05  IP (Shodan InternetDB)                   │")
            print(Fore.CYAN +   "│ 06  Domínio (URLScan)                        │")
            print(Fore.CYAN +   "│ 07  Domínio/IP (VirusTotal)                  │")
            print(Fore.CYAN +   "│ 08  Domínio (Censys)                         │")
            print(Fore.CYAN +   "│ 09  Consultar valor                          │")
            print(Fore.CYAN +   "│ 10  Estatísticas                             │")
            print(Fore.CYAN +   "│ 11  Exportar (JSON/CSV)                      │")
            print(Fore.CYAN +   "│ 12  Adicionar manual                         │")
            print(Fore.CYAN +   "│ 13  Limpar banco                             │")
            print(Fore.CYAN +   "│ 00  Sair                                     │")
            print(Fore.YELLOW + "└──────────────────────────────────────────────┘")
            c = self.ask("Escolha: ")
            if c in ("1", "01", "dom"):
                d = self.ask("Domínio: ")
                if d:
                    self.app.d_crtsh(d); self.app.d_dns(d); self.app.d_whois(d)
            elif c in ("2", "02", "email"):
                e = self.ask("Email: ")
                if e:
                    self.app.d_holehe(e); 
