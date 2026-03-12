#!/usr/bin/env python3
"""
╔══════════════════════════════════════╗
║   Imane Taj — Calculatrice Backend   ║
║   Serveur HTTP Python (sans lib)     ║
╚══════════════════════════════════════╝

Lancement :
    python3 app.py

Le serveur démarre sur : http://localhost:5000
"""

import json
import math
import os
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

# ─── Fichier de sauvegarde JSON ──────────────────────────────────────────────
FICHIER_JSON = "historique.json"

def charger_historique():
    """Charger l'historique depuis le fichier JSON au démarrage."""
    if os.path.exists(FICHIER_JSON):
        try:
            with open(FICHIER_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
                print(f"   ✅ Historique chargé : {len(data)} calcul(s) trouvé(s)")
                return data
        except Exception as e:
            print(f"   ⚠️  Erreur lecture historique : {e}")
    return []

def sauvegarder_historique():
    """Sauvegarder l'historique dans le fichier JSON après chaque calcul."""
    try:
        with open(FICHIER_JSON, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"   ⚠️  Erreur sauvegarde : {e}")

# ─── Historique chargé depuis le fichier JSON ────────────────────────────────
history = charger_historique()

# ─── Logique de calcul ───────────────────────────────────────────────────────
def calculate(a, operator, b):
    steps = []
    try:
        a = float(a)
        b = float(b)
    except (ValueError, TypeError):
        return {"error": "Nombres invalides"}, []

    steps.append({"label": "Premier nombre", "value": fmt(a)})
    steps.append({"label": "Deuxième nombre", "value": fmt(b)})

    op_symbols = {"+": "+", "-": "−", "*": "×", "/": "÷"}
    sym = op_symbols.get(operator, operator)

    if operator == "+":
        result = a + b
        steps.append({"label": "Opération", "value": f"{fmt(a)} + {fmt(b)}"})
    elif operator == "-":
        result = a - b
        steps.append({"label": "Opération", "value": f"{fmt(a)} − {fmt(b)}"})
    elif operator == "*":
        result = a * b
        steps.append({"label": "Opération", "value": f"{fmt(a)} × {fmt(b)}"})
    elif operator == "/":
        if b == 0:
            steps.append({"label": "Erreur", "value": "Division par zéro impossible !"})
            return {"error": "Division par zéro"}, steps
        result = a / b
        steps.append({"label": "Opération", "value": f"{fmt(a)} ÷ {fmt(b)}"})
    elif operator == "%":
        result = (a / 100) * b
        steps.append({"label": "Calcul %", "value": f"({fmt(a)} ÷ 100) × {fmt(b)}"})
        steps.append({"label": "Intermédiaire", "value": f"{fmt(a/100)} × {fmt(b)}"})
    elif operator == "sqrt":
        if a < 0:
            return {"error": "Racine carrée d'un nombre négatif"}, steps
        result = math.sqrt(a)
        steps = [
            {"label": "Nombre", "value": fmt(a)},
            {"label": "Opération", "value": f"√{fmt(a)}"},
        ]
    elif operator == "pow2":
        result = a ** 2
        steps = [
            {"label": "Nombre", "value": fmt(a)},
            {"label": "Opération", "value": f"{fmt(a)}²"},
        ]
    else:
        return {"error": f"Opérateur inconnu : {operator}"}, steps

    steps.append({"label": "Résultat", "value": fmt(result)})

    # Sauvegarder dans l'historique avec date et heure
    entry = {
        "id":         len(history) + 1,
        "expression": steps[-2]["value"] if len(steps) >= 2 else "",
        "result":     fmt(result),
        "date":       datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "steps":      steps
    }
    history.append(entry)
    if len(history) > 100:
        history.pop(0)

    # ✅ Sauvegarder dans le fichier JSON immédiatement
    sauvegarder_historique()
    print(f"   💾 Sauvegardé : {entry['expression']} = {entry['result']}")

    return {"result": fmt(result), "steps": steps, "id": entry["id"]}, steps


def fmt(n):
    if n == int(n):
        return str(int(n))
    s = f"{round(n, 10):.10f}".rstrip('0')
    return s if '.' in s else s


# ─── Gestionnaire HTTP ───────────────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        print(f"  → {self.command} {self.path} [{args[1]}]")

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, DELETE")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, DELETE")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/api/history":
            self.send_json({"history": list(reversed(history[-20:]))})

        elif path == "/api/status":
            self.send_json({
                "status":   "ok",
                "name":     "Imane Taj Calculator API",
                "version":  "1.0",
                "calculs":  len(history),
                "fichier":  FICHIER_JSON
            })

        else:
            self.send_json({"error": "Route non trouvée"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)

        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            self.send_json({"error": "JSON invalide"}, 400)
            return

        if path == "/api/calculate":
            a        = data.get("a")
            operator = data.get("operator")
            b        = data.get("b", 0)

            if a is None or operator is None:
                self.send_json({"error": "Paramètres manquants : a, operator requis"}, 400)
                return

            result, steps = calculate(a, operator, b)
            if "error" in result:
                self.send_json(result, 422)
            else:
                self.send_json(result)

        elif path == "/api/history/clear":
            history.clear()
            sauvegarder_historique()
            print("   🗑️  Historique effacé et fichier JSON mis à jour")
            self.send_json({"message": "Historique effacé"})

        else:
            self.send_json({"error": "Route non trouvée"}, 404)

    def do_DELETE(self):
        path = urlparse(self.path).path
        if path == "/api/history":
            history.clear()
            self.send_json({"message": "Historique effacé"})
        else:
            self.send_json({"error": "Route non trouvée"}, 404)


# ─── Démarrage ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    HOST, PORT = "0.0.0.0", 5000
    server = HTTPServer((HOST, PORT), Handler)
    print("\n" + "═" * 46)
    print("   ✦  Imane Taj — Calculatrice Backend  ✦")
    print("═" * 46)
    print(f"   Serveur démarré sur http://localhost:{PORT}")
    print(f"   Sauvegarde JSON  : {FICHIER_JSON}")
    print(f"   Calculs en mémoire : {len(history)}")
    print(f"   Routes disponibles :")
    print(f"     POST  /api/calculate")
    print(f"     GET   /api/history")
    print(f"     POST  /api/history/clear")
    print(f"     GET   /api/status")
    print("   Ctrl+C pour arrêter")
    print("═" * 46 + "\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        sauvegarder_historique()
        print("\n   💾 Historique sauvegardé automatiquement !")
        print("   Au revoir ! ✦\n")
