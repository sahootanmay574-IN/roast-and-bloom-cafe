"""
automation.py — The Cafe Retention Automation Engine
1. Sends welcome messages when a new customer joins.
2. Checks daily for customer birthdays and sends personalized birthday offers.
3. Broadcasts ongoing offers to all opted-in customers.

You can also run this directly from the terminal as a daily cron job:
    python3 automation.py --birthdays
"""

import argparse
from datetime import datetime
from database import get_connection, init_db
from messaging import deliver_message


def send_welcome_message(customer: dict) -> dict | None:
    if not customer.get("opt_in"):
        return None

    first_name = customer["name"].split()[0]
    subject = "Welcome to Roast & Bloom VIP Club! ☕"
    content = (
        f"Hey {first_name}! Thanks for joining Roast & Bloom's VIP Club. "
        f"Show code {customer['welcome_code']} at the counter today for 10% off your order!"
    )
    return deliver_message(customer, "Welcome", subject, content)


def run_birthday_automation() -> list[dict]:
    today = datetime.now()
    current_year = today.year
    conn = get_connection()

    matches = [
        dict(r)
        for r in conn.execute(
            """
            SELECT * FROM customers
            WHERE birth_month = ?
              AND birth_day = ?
              AND opt_in = 1
              AND (last_birthday_sent_year IS NULL OR last_birthday_sent_year != ?)
            """,
            (today.month, today.day, current_year),
        ).fetchall()
    ]
    conn.close()

    results = []
    for customer in matches:
        first_name = customer["name"].split()[0]
        clean_first = "".join(c for c in first_name.upper() if c.isalnum())[:8] or "VIP"
        bday_code = f"BDAY-{clean_first}"

        drink_note = (
            f" (maybe your favorite {customer['favorite_drink']}!)"
            if customer.get("favorite_drink")
            else ""
        )

        subject = f"Happy Birthday, {first_name}! A treat from Roast & Bloom 🎂"
        content = (
            f"Happy Birthday, {first_name}! 🎂 Celebrate your special week with us—"
            f"enjoy a FREE handcrafted drink{drink_note} or pastry on the house! "
            f"Show code {bday_code} at the counter within 7 days."
        )

        delivery = deliver_message(customer, "Birthday Offer", subject, content)
        results.append(delivery)

        update_conn = get_connection()
        update_conn.execute(
            "UPDATE customers SET last_birthday_sent_year = ? WHERE id = ?",
            (current_year, customer["id"]),
        )
        update_conn.commit()
        update_conn.close()

    return results


def send_offer_broadcast(offer_id: int) -> dict:
    conn = get_connection()
    offer_row = conn.execute("SELECT * FROM offers WHERE id = ?", (offer_id,)).fetchone()
    if not offer_row:
        conn.close()
        raise ValueError("Offer not found")

    offer = dict(offer_row)
    customers = [
        dict(r)
        for r in conn.execute("SELECT * FROM customers WHERE opt_in = 1").fetchall()
    ]
    conn.close()

    deliveries = []
    for customer in customers:
        first_name = customer["name"].split()[0]
        subject = f"Special Cafe Offer: {offer['title']} ☕"
        content = (
            f"Hi {first_name}! {offer['title']}: {offer['description']} "
            f"Use code {offer['code']} at the counter."
        )
        deliveries.append(deliver_message(customer, "Ongoing Offer", subject, content))

    return {"offer": offer, "sent_count": len(deliveries), "deliveries": deliveries}


if __name__ == "__main__":
    init_db()
    parser = argparse.ArgumentParser(description="Run Roast & Bloom Cafe automations")
    parser.add_argument("--birthdays", action="store_true", help="Run daily birthday check")
    args = parser.parse_args()

    if args.birthdays:
        sent = run_birthday_automation()
        print(f"Birthday automation complete: {len(sent)} message(s) sent.")
        for item in sent:
            print(f" - {item['customer_name']} ({item['recipient']}): {item['status']}")
    else:
        print("Use --birthdays to run the daily birthday check.")
