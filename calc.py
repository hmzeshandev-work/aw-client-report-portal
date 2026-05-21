"""All the math from the PRD. Pure functions, easy to unit-test.

The two rules Rebecca was specific about (transcript 24:28, 26:15):
    - liabilities are NOT subtracted from net worth (they're shown separately)
    - the trust is NOT folded into the non-retirement total
"""
from __future__ import annotations


def sacs_numbers(client: dict, balances: dict) -> dict:
    """Numbers for the SACS report (cashflow)."""
    inflow = float(client["monthly_inflow"])
    outflow = float(client["monthly_outflow"])
    excess = inflow - outflow
    target = 6 * outflow + float(client["insurance_deductibles"] or 0)

    private_reserve = float(balances.get("private_reserve", 0) or 0)
    schwab_cash = float(balances.get("schwab_cash", 0) or 0)

    return {
        "inflow": inflow,
        "outflow": outflow,
        "excess": excess,
        "private_reserve_balance": private_reserve,
        "schwab_cash_balance": schwab_cash,
        "private_reserve_target": target,
        "target_gap": target - private_reserve,
    }


def tcc_numbers(client: dict, accounts: list[dict], balances: dict) -> dict:
    """Numbers for the TCC report (net worth)."""
    by_id = {a["id"]: a for a in accounts}

    def bal(aid: int) -> float:
        return float(balances.get(str(aid), 0) or 0)

    c1_ret, c2_ret, non_ret = [], [], []
    liabilities = []

    for a in accounts:
        a = {**a, "balance": bal(a["id"])}
        if a["category"] == "retirement":
            if a["owner"] == "client1":
                c1_ret.append(a)
            elif a["owner"] == "client2":
                c2_ret.append(a)
        elif a["category"] == "non_retirement":
            non_ret.append(a)
        elif a["category"] == "liability":
            liabilities.append(a)

    c1_total = sum(a["balance"] for a in c1_ret)
    c2_total = sum(a["balance"] for a in c2_ret)
    nonret_total = sum(a["balance"] for a in non_ret)
    trust_value = float(balances.get("trust_value", 0) or 0)
    liab_total = sum(a["balance"] for a in liabilities)

    # PRD: trust IS included in net worth, but separate from non-retirement total
    grand_total = c1_total + c2_total + nonret_total + trust_value

    return {
        "client1_retirement": c1_ret,
        "client2_retirement": c2_ret,
        "non_retirement": non_ret,
        "liabilities": liabilities,
        "client1_retirement_total": c1_total,
        "client2_retirement_total": c2_total,
        "non_retirement_total": nonret_total,
        "trust_value": trust_value,
        "grand_total": grand_total,
        "liabilities_total": liab_total,
    }


def money(n) -> str:
    """Display helper: $1,234 (rounded to dollar, no cents)."""
    try:
        n = float(n)
    except (TypeError, ValueError):
        return "$0"
    sign = "-" if n < 0 else ""
    return f"{sign}${abs(n):,.0f}"
