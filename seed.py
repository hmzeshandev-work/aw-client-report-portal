"""Seed one demo client: the Hartleys. Run once: `python seed.py`."""
import db


def run():
    db.init()
    with db.conn() as c:
        # idempotent: skip if we already have a client
        existing = c.execute("SELECT COUNT(*) AS n FROM clients").fetchone()
        if existing["n"] > 0:
            print("clients table already populated — skipping seed")
            return

        cur = c.execute(
            """
            INSERT INTO clients (
                name1, dob1, ssn4_1,
                name2, dob2, ssn4_2,
                monthly_inflow, monthly_outflow, insurance_deductibles, trust_address
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "James Hartley", "1978-03-12", "4421",
                "Diana Hartley", "1980-09-04", "7732",
                18500.0, 13000.0, 8500.0,
                "412 Peachtree Ln, Atlanta GA",
            ),
        )
        cid = cur.lastrowid

        accounts = [
            # James — retirement
            (cid, "client1", "retirement", "401(k) — Fidelity", "8801", None, 1),
            (cid, "client1", "retirement", "Roth IRA", "2210", None, 2),
            (cid, "client1", "retirement", "Traditional IRA", "5563", None, 3),
            # Diana — retirement
            (cid, "client2", "retirement", "403(b) — TIAA", "1188", None, 1),
            (cid, "client2", "retirement", "Roth IRA", "6604", None, 2),
            # Joint — non-retirement
            (cid, "joint", "non_retirement", "Schwab Brokerage", "9921", None, 1),
            (cid, "joint", "non_retirement", "Schwab Joint Checking", "3340", None, 2),
            # Liabilities
            (cid, "joint", "liability", "Mortgage", "0042", 5.875, 1),
            (cid, "joint", "liability", "Auto Loan (Tesla)", "1190", 7.25, 2),
        ]
        c.executemany(
            """
            INSERT INTO accounts (client_id, owner, category, name, last4, interest_rate, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            accounts,
        )
        print(f"seeded client #{cid} (the Hartleys) with {len(accounts)} accounts")


if __name__ == "__main__":
    run()
