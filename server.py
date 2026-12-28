"""
server.py — Zero-dependency Python Web Server for Roast & Bloom Cafe
Serves:
  - /          -> Customer Front Page (QR signup + ongoing offers)
  - /admin     -> Cafe Owner Customer Sheet & Automation Hub
  - /api/*     -> JSON APIs & CSV Customer Sheet export
"""

import csv
import io
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from database import (
    add_customer,
    add_offer,
    delete_customer,
    increment_visit,
    init_db,
    list_customers,
    list_logs,
    list_offers,
    toggle_offer,
)
from automation import (
    run_birthday_automation,
    send_offer_broadcast,
    send_welcome_message,
)

STATIC_DIR = Path(__file__).parent / "static"


class CafeHandler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        payload = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _send_file(self, filepath: Path):
        if not filepath.exists() or not filepath.is_file():
            self.send_error(404, "File not found")
            return
        mime_type, _ = mimetypes.guess_type(str(filepath))
        data = filepath.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if path == "/" or path == "/index.html":
            return self._send_file(STATIC_DIR / "index.html")
        if path == "/admin" or path == "/admin.html":
            return self._send_file(STATIC_DIR / "admin.html")
        if path.startswith("/static/"):
            rel = path[len("/static/"):]
            safe_path = (STATIC_DIR / rel).resolve()
            if str(safe_path).startswith(str(STATIC_DIR.resolve())):
                return self._send_file(safe_path)
            return self.send_error(403, "Forbidden")

        if path == "/api/customers":
            return self._send_json({"customers": list_customers()})

        if path == "/api/offers":
            return self._send_json({"offers": list_offers()})

        if path == "/api/offers/active":
            return self._send_json({"offers": list_offers(active_only=True)})

        if path == "/api/logs":
            return self._send_json({"logs": list_logs()})

        if path == "/api/export/csv":
            customers = list_customers()
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                "ID", "Name", "Phone", "Email", "Birth Month", "Birth Day",
                "Favorite Drink", "Opt-In", "Welcome Code", "Visits",
                "Last Birthday Sent Year", "Joined At"
            ])
            for c in customers:
                writer.writerow([
                    c["id"], c["name"], c["phone"], c["email"],
                    c["birth_month"], c["birth_day"], c["favorite_drink"],
                    "Yes" if c["opt_in"] else "No", c["welcome_code"],
                    c["visits"], c["last_birthday_sent_year"] or "", c["created_at"]
                ])
            csv_bytes = output.getvalue().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="cafe_customers_sheet.csv"')
            self.send_header("Content-Length", str(len(csv_bytes)))
            self.end_headers()
            self.wfile.write(csv_bytes)
            return

        self.send_error(404, "Endpoint not found")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except json.JSONDecodeError:
            return self._send_json({"error": "Invalid JSON"}, status=400)

        if path == "/api/customers":
            name = (body.get("name") or "").strip()
            phone = (body.get("phone") or "").strip()
            email = (body.get("email") or "").strip()
            birth_month = body.get("birth_month")
            birth_day = body.get("birth_day")
            favorite_drink = (body.get("favorite_drink") or "").strip()
            opt_in = bool(body.get("opt_in", True))

            if not name or not phone or not birth_month or not birth_day:
                return self._send_json(
                    {"error": "Name, phone number, and birthday (month & day) are required."},
                    status=400,
                )

            customer = add_customer(name, phone, email, birth_month, birth_day, favorite_drink, opt_in)
            welcome_delivery = send_welcome_message(customer)
            return self._send_json(
                {"customer": customer, "welcome_delivery": welcome_delivery},
                status=201,
            )

        if path.startswith("/api/customers/") and path.endswith("/visit"):
            parts = path.strip("/").split("/")
            try:
                customer_id = int(parts[2])
            except (IndexError, ValueError):
                return self._send_json({"error": "Invalid customer ID"}, status=400)
            updated = increment_visit(customer_id)
            if not updated:
                return self._send_json({"error": "Customer not found"}, status=404)
            return self._send_json({"customer": updated})

        if path == "/api/offers":
            title = (body.get("title") or "").strip()
            description = (body.get("description") or "").strip()
            code = (body.get("code") or "").strip()
            if not title or not description or not code:
                return self._send_json({"error": "Title, description, and promo code are required."}, status=400)
            offer = add_offer(title, description, code)
            return self._send_json({"offer": offer}, status=201)

        if path.startswith("/api/offers/") and path.endswith("/toggle"):
            parts = path.strip("/").split("/")
            try:
                offer_id = int(parts[2])
            except (IndexError, ValueError):
                return self._send_json({"error": "Invalid offer ID"}, status=400)
            offer = toggle_offer(offer_id)
            if not offer:
                return self._send_json({"error": "Offer not found"}, status=404)
            return self._send_json({"offer": offer})

        if path == "/api/automations/birthdays":
            sent = run_birthday_automation()
            return self._send_json({"sent_count": len(sent), "deliveries": sent})

        if path == "/api/automations/broadcast":
            offer_id = body.get("offer_id")
            if not offer_id:
                return self._send_json({"error": "offer_id is required"}, status=400)
            try:
                result = send_offer_broadcast(int(offer_id))
            except ValueError as exc:
                return self._send_json({"error": str(exc)}, status=404)
            return self._send_json(result)

        self.send_error(404, "Endpoint not found")

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path.startswith("/api/customers/"):
            parts = path.strip("/").split("/")
            try:
                customer_id = int(parts[2])
            except (IndexError, ValueError):
                return self._send_json({"error": "Invalid customer ID"}, status=400)
            delete_customer(customer_id)
            return self._send_json({"deleted": customer_id})
        self.send_error(404, "Endpoint not found")

    def log_message(self, format, *args):
        print(f"[CafeServer] {self.address_string()} - {format % args}")


def run_server(port=8080):
    init_db()
    server = ThreadingHTTPServer(("0.0.0.0", port), CafeHandler)
    print(f"Roast & Bloom Cafe Automation running on http://localhost:{port}")
    print(f" - Customer Front Page: http://localhost:{port}/")
    print(f" - Customer Sheet & Admin: http://localhost:{port}/admin")
    server.serve_forever()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    run_server(port)
