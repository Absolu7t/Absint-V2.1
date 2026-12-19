#!/usr/bin/env python3
import sys
from absint_core import *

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
                    self.app.d_holehe(e); self.app.d_hibp(e)
            elif c in ("3", "03", "user", "username"):
                u = self.ask("Username: ")
                if u: self.app.d_maigret(u)
            elif c in ("4", "04", "harv"):
                d = self.ask("Domínio: ")
                if d: self.app.d_harv(d)
            elif c in ("5", "05", "ip", "shodan"):
                ip = self.ask("IP: ")
                if ip: self.app.d_shodan(ip)
            elif c in ("6", "06", "urlscan"):
                d = self.ask("Domínio: ")
                if d: self.app.d_urlscan(d)
            elif c in ("7", "07", "vt", "virustotal"):
                t = self.ask("Domínio/IP: ")
                if t: self.app.d_virustotal(t)
            elif c in ("8", "08", "censys"):
                t = self.ask("Domínio: ")
                if t: self.app.d_censys(t)
            elif c in ("9", "09", "show"):
                v = self.ask("Valor (parcial): ")
                if v: self.app.show(v)
            elif c in ("10", "stats"):
                self.app.stats()
            elif c in ("11", "dump"):
                self.app.dump(self.ask("json/csv: ", "json").lower())
            elif c in ("12", "manual", "add"):
                ta = self.ask("Tipo A: "); va = self.ask("Valor A: ")
                rel = self.ask("Relação: ", "associated_with")
                tb = self.ask("Tipo B: "); vb = self.ask("Valor B: ")
                if ta and va and tb and vb:
                    UI.ok("OK") if self.app.add_relation(ta, va, tb, vb, rel) else UI.warn("Duplicado")
            elif c in ("13", "clear"):
                self.app.clear()
            elif c in ("0", "00", "exit", "sair"):
                UI.info("Saindo...")
                return
            else:
                UI.warn("Inválido")

def cli():
    p = argparse.ArgumentParser(description="Absint")
    s = p.add_subparsers(dest="cmd")
    for name in ["crtsh", "dns", "whois", "harvester"]:
        sp = s.add_parser(name); sp.add_argument("domain")
    for name in ["holehe", "maigret", "urlscan", "censys"]:
        sp = s.add_parser(name); sp.add_argument("value")
    sp = s.add_parser("hibp"); sp.add_argument("email")
    sp = s.add_parser("shodan"); sp.add_argument("ip")
    sp = s.add_parser("vt"); sp.add_argument("target")
    sp = s.add_parser("show"); sp.add_argument("value")
    s.add_parser("stats")
    sp = s.add_parser("dump"); sp.add_argument("fmt", nargs="?", default="json")
    a = p.parse_args()
    app = Absint()
    if a.cmd == "crtsh": app.d_crtsh(a.domain)
    elif a.cmd == "dns": app.d_dns(a.domain)
    elif a.cmd == "whois": app.d_whois(a.domain)
    elif a.cmd == "harvester": app.d_harv(a.domain)
    elif a.cmd == "holehe": app.d_holehe(a.value)
    elif a.cmd == "maigret": app.d_maigret(a.value)
    elif a.cmd == "hibp": app.d_hibp(a.email)
    elif a.cmd == "shodan": app.d_shodan(a.ip)
    elif a.cmd == "urlscan": app.d_urlscan(a.value)
    elif a.cmd == "censys": app.d_censys(a.value)
    elif a.cmd == "vt": app.d_virustotal(a.target)
    elif a.cmd == "show": app.show(a.value)
    elif a.cmd == "stats": app.stats()
    elif a.cmd == "dump": app.dump(a.fmt)
    else: p.print_help()

def main():
    if len(sys.argv) > 1:
        cli()
    else:
        Menu().run()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        UI.warn("Saindo")
    sys.exit(0)
