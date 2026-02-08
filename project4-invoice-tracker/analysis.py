"""Payment analysis — match invoices to transactions, find unpaid / late."""

from collections import defaultdict
from datetime import datetime


def analyze_payments(invoices, transactions):
    tx_by_vendor = defaultdict(list)
    for tx in transactions:
        vid = tx.get("vendor_id")
        tx_by_vendor[vid].append({
            "id": tx.get("transaction_id"),
            "date": tx.get("date", ""),
            "amount": float(tx.get("amount", 0)),
        })

    unpaid = []
    late = []
    on_time = []

    for inv in invoices:
        vid = inv.get("vendor_id")
        inv_total = float(inv.get("total", 0))
        inv_num = inv.get("invoice_number")
        due_date = inv.get("due_date", "")
        inv_date = inv.get("date", "")
        vendor_txs = tx_by_vendor.get(vid, [])

        matched = False
        for tx in vendor_txs:
            if inv_total == 0 or abs(tx["amount"] - inv_total) / max(inv_total, 1) < 0.20:
                matched = True
                if due_date and tx["date"] > due_date:
                    late.append({
                        "invoice": inv_num,
                        "vendor_id": vid,
                        "total": inv_total,
                        "date": inv_date,
                        "due_date": due_date,
                        "paid_date": tx["date"],
                        "tx_id": tx["id"],
                        "days_late": (datetime.strptime(tx["date"], "%Y-%m-%d") - datetime.strptime(due_date, "%Y-%m-%d")).days if due_date and tx["date"] else 0,
                    })
                else:
                    on_time.append({"invoice": inv_num, "vendor_id": vid, "total": inv_total})
                break

        if not matched:
            unpaid.append({
                "invoice": inv_num,
                "vendor_id": vid,
                "total": inv_total,
                "date": inv_date,
                "due_date": due_date,
            })

    return unpaid, late, on_time
