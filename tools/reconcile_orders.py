#!/usr/bin/env python3
"""Deterministic Purchase Order vs. Reservation Sheet reconciliation CLI."""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import sys
from typing import Dict, List, Optional, Tuple

REQUIRED_COLUMNS = ("sku", "item_name", "qty", "unit_price", "line_total")
CENT = Decimal("0.01")


@dataclass(frozen=True)
class OrderLine:
    sku: str
    item_name: str
    qty: Decimal
    unit_price: Decimal
    line_total: Decimal

    @property
    def expected_total(self) -> Decimal:
        return (self.qty * self.unit_price).quantize(CENT, rounding=ROUND_HALF_UP)

    @property
    def has_arithmetic_error(self) -> bool:
        return self.expected_total != self.line_total.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass
class ReconcileRow:
    sku: str
    item_name: str
    status: str
    po_qty: Optional[str]
    res_qty: Optional[str]
    po_unit_price: Optional[str]
    res_unit_price: Optional[str]
    po_line_total: Optional[str]
    res_line_total: Optional[str]
    notes: str


def _parse_decimal(raw: str, field: str, sku: str, source: str) -> Decimal:
    try:
        return Decimal(raw.strip())
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(f"Invalid decimal for {field!r} on SKU {sku!r} in {source}: {raw!r}") from exc


def load_sheet(path: Path, source: str) -> Tuple[Dict[str, OrderLine], List[str]]:
    if not path.is_file():
        raise FileNotFoundError(f"{source} file not found: {path}")

    rows: Dict[str, OrderLine] = {}
    duplicates: List[str] = []

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"{source} CSV is empty: {path}")

        missing = [col for col in REQUIRED_COLUMNS if col not in reader.fieldnames]
        if missing:
            raise ValueError(f"{source} CSV missing columns {missing}: {path}")

        for line_no, raw in enumerate(reader, start=2):
            sku = (raw.get("sku") or "").strip()
            if not sku:
                raise ValueError(f"{source} CSV missing sku at line {line_no}")
            if sku in rows:
                duplicates.append(sku)
                continue

            item_name = (raw.get("item_name") or "").strip()
            qty = _parse_decimal(raw["qty"], "qty", sku, source)
            unit_price = _parse_decimal(raw["unit_price"], "unit_price", sku, source)
            line_total = _parse_decimal(raw["line_total"], "line_total", sku, source)
            rows[sku] = OrderLine(
                sku=sku,
                item_name=item_name,
                qty=qty,
                unit_price=unit_price,
                line_total=line_total,
            )

    return rows, duplicates


def _fmt_dec(value: Optional[Decimal]) -> Optional[str]:
    if value is None:
        return None
    if value == value.to_integral_value():
        return str(value.quantize(Decimal("1")))
    return f"{value.normalize()}"


def _fmt_money(value: Optional[Decimal]) -> Optional[str]:
    if value is None:
        return None
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP)}"


def reconcile(po_path: Path, reservation_path: Path) -> Dict[str, object]:
    po_rows, po_dups = load_sheet(po_path, "PO")
    res_rows, res_dups = load_sheet(reservation_path, "Reservation")

    all_skus = sorted(set(po_rows.keys()) | set(res_rows.keys()))
    results: List[ReconcileRow] = []

    counts: Dict[str, int] = {
        "MATCHED": 0,
        "QTY_MISMATCH": 0,
        "PRICE_MISMATCH": 0,
        "ARITHMETIC_ERROR": 0,
        "PO_ONLY": 0,
        "RESERVATION_ONLY": 0,
        "DUPLICATE_SKU": len(po_dups) + len(res_dups),
    }

    po_grand_total = Decimal("0.00")
    res_grand_total = Decimal("0.00")

    for sku in all_skus:
        po = po_rows.get(sku)
        res = res_rows.get(sku)

        if po is not None:
            po_grand_total += po.line_total
        if res is not None:
            res_grand_total += res.line_total

        notes: List[str] = []
        if sku in po_dups:
            notes.append("Duplicate SKU ignored in PO")
        if sku in res_dups:
            notes.append("Duplicate SKU ignored in Reservation")

        if po is not None and po.has_arithmetic_error:
            notes.append(
                f"PO math error: {_fmt_dec(po.qty)} * {_fmt_money(po.unit_price)} = "
                f"{_fmt_money(po.expected_total)} != {_fmt_money(po.line_total)}"
            )
        if res is not None and res.has_arithmetic_error:
            notes.append(
                f"Reservation math error: {_fmt_dec(res.qty)} * {_fmt_money(res.unit_price)} = "
                f"{_fmt_money(res.expected_total)} != {_fmt_money(res.line_total)}"
            )

        if po is not None and res is None:
            status = "PO_ONLY"
            notes.append("Missing from Reservation sheet")
        elif res is not None and po is None:
            status = "RESERVATION_ONLY"
            notes.append("Missing from Purchase Order")
        else:
            assert po is not None and res is not None
            diffs: List[str] = []
            if po.item_name != res.item_name:
                diffs.append(f"Name diff ({po.item_name!r} vs {res.item_name!r})")
            if po.qty != res.qty:
                diffs.append(f"Qty diff ({_fmt_dec(po.qty)} vs {_fmt_dec(res.qty)})")
            if po.unit_price != res.unit_price:
                diffs.append(
                    f"Unit price diff ({_fmt_money(po.unit_price)} vs {_fmt_money(res.unit_price)})"
                )
            if po.line_total != res.line_total and not (
                po.has_arithmetic_error or res.has_arithmetic_error
            ):
                diffs.append(
                    f"Total diff ({_fmt_money(po.line_total)} vs {_fmt_money(res.line_total)})"
                )

            if po.has_arithmetic_error or res.has_arithmetic_error:
                status = "ARITHMETIC_ERROR"
            elif po.unit_price != res.unit_price:
                status = "PRICE_MISMATCH"
            elif po.qty != res.qty:
                status = "QTY_MISMATCH"
            elif diffs:
                status = "FIELD_DIFF"
            else:
                status = "MATCHED"

            notes.extend(diffs)

        counts[status] = counts.get(status, 0) + 1
        item_name = po.item_name if po is not None else (res.item_name if res is not None else "")
        results.append(
            ReconcileRow(
                sku=sku,
                item_name=item_name,
                status=status,
                po_qty=_fmt_dec(po.qty) if po else None,
                res_qty=_fmt_dec(res.qty) if res else None,
                po_unit_price=_fmt_money(po.unit_price) if po else None,
                res_unit_price=_fmt_money(res.unit_price) if res else None,
                po_line_total=_fmt_money(po.line_total) if po else None,
                res_line_total=_fmt_money(res.line_total) if res else None,
                notes="; ".join(notes) if notes else "OK",
            )
        )

    variance = (res_grand_total - po_grand_total).quantize(CENT, rounding=ROUND_HALF_UP)
    return {
        "summary": {
            "total_skus": len(all_skus),
            "matched": counts["MATCHED"],
            "discrepancies": len(all_skus) - counts["MATCHED"],
            "counts_by_status": counts,
            "po_grand_total": _fmt_money(po_grand_total),
            "reservation_grand_total": _fmt_money(res_grand_total),
            "net_variance": _fmt_money(variance),
        },
        "rows": [asdict(row) for row in results],
    }


def render_markdown(report: Dict[str, object]) -> str:
    summary = report["summary"]
    rows = report["rows"]
    assert isinstance(summary, dict) and isinstance(rows, list)

    lines = [
        "# Order Reconciliation Report",
        "",
        f"- **Total SKUs**: {summary['total_skus']}",
        f"- **Matched**: {summary['matched']}",
        f"- **Discrepancies**: {summary['discrepancies']}",
        f"- **PO Grand Total**: {summary['po_grand_total']}",
        f"- **Reservation Grand Total**: {summary['reservation_grand_total']}",
        f"- **Net Variance (Reservation - PO)**: {summary['net_variance']}",
        "",
        "| SKU | Item | Status | PO Qty | Res Qty | PO Price | Res Price | PO Total | Res Total | Notes |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['sku']} | {row['item_name']} | {row['status']} | "
            f"{row['po_qty'] or '-'} | {row['res_qty'] or '-'} | "
            f"{row['po_unit_price'] or '-'} | {row['res_unit_price'] or '-'} | "
            f"{row['po_line_total'] or '-'} | {row['res_line_total'] or '-'} | {row['notes']} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Reconcile a Purchase Order CSV against a Reservation CSV using Decimal arithmetic."
    )
    parser.add_argument("--po", required=True, type=Path, help="Path to Purchase Order CSV")
    parser.add_argument(
        "--reservation", required=True, type=Path, help="Path to Reservation Sheet CSV"
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument("--out", type=Path, help="Optional output file path")
    args = parser.parse_args(argv)

    try:
        report = reconcile(args.po, args.reservation)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    rendered = (
        json.dumps(report, indent=2) + "\n" if args.format == "json" else render_markdown(report)
    )

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
        print(f"Wrote {args.format} report to {args.out}")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
