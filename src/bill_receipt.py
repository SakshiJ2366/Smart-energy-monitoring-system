"""Builds the printable bill as HTML. The page and the downloaded file use the same design."""
from html import escape

STYLE = """<style>
.bill{max-width:960px;margin:0 auto;background:#fff;color:#14233b;border:1px solid #dbe3ee;border-radius:14px;
 overflow:hidden;font-family:"Segoe UI",Arial,sans-serif;font-size:15px;line-height:1.45;
 -webkit-print-color-adjust:exact;print-color-adjust:exact}
.bill *{box-sizing:border-box}
.bill p{margin:0}
.bill-top{background:#10213d;color:#fff;padding:24px 32px;display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
.bill-name{font-size:22px;font-weight:700}
.bill-top small{color:#c9d8ee;font-size:13px}
.bill-ref{text-align:right}
.bill-note{background:#fff5d6;color:#664700;padding:9px 32px;font-size:13px;font-weight:600}
.bill-body{padding:26px 32px}
.bill-info{display:flex;align-items:flex-start;justify-content:space-between;gap:24px;flex-wrap:wrap;margin-bottom:24px}
.bill-label{color:#5a6b84;font-size:13px}
.bill-info b{font-size:17px}
.bill-due{background:#eaf3fe;border-radius:10px;padding:14px 22px;text-align:right}
.bill-due strong{display:block;font-size:32px;line-height:1.2;color:#1558a6}
.bill table{width:100%;border-collapse:collapse;margin:0 0 20px}
.bill th,.bill td{border:0;border-bottom:1px solid #e4eaf2;padding:9px 8px;text-align:right;font-variant-numeric:tabular-nums}
.bill th{color:#5a6b84;font-size:13px;font-weight:600;border-bottom:2px solid #10213d}
.bill th:first-child,.bill td:first-child{text-align:left}
.bill tfoot td{font-weight:700;font-size:17px;border-bottom:0;border-top:2px solid #10213d}
.bill-facts{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:20px}
.bill-facts div{flex:1 1 150px;background:#f4f7fb;border-radius:10px;padding:11px 14px}
.bill-facts b{display:block;font-size:17px}
.bill-foot{color:#5a6b84;font-size:13px}
@media (max-width:560px){.bill-top,.bill-body,.bill-note{padding-left:16px;padding-right:16px}
 .bill-ref,.bill-due{text-align:left}.bill-due{width:100%}}
@media print{@page{margin:12mm}.bill{border:0}.bill tr{break-inside:avoid}}
</style>"""


def build_receipt(home, totals, daily, start, end, rate, prepared):
    """Return the bill as an HTML fragment.

    home: household row. totals: energy and cost per appliance. daily: energy and cost per day.
    start, end and prepared are dates already written as text.
    """
    units, amount = totals["energy_kwh"].sum(), totals["cost"].sum()
    top = daily.loc[daily["energy_kwh"].idxmax()]
    rows = "".join(
        f"<tr><td>{escape(r.appliance_name)}</td><td>{r.energy_kwh:,.2f}</td><td>₹{rate:,.2f}</td><td>₹{r.cost:,.2f}</td></tr>"
        for r in totals.itertuples())
    return f"""{STYLE}<div class="bill">
<div class="bill-top"><div><p class="bill-name">⚡ Electricity Bill</p><small>Smart Energy Monitoring System</small></div>
<div class="bill-ref"><small>Prepared on</small><p>{escape(prepared)}</p></div></div>
<div class="bill-note">Estimate from simulated readings. Not an official bill, and no payment is due.</div>
<div class="bill-body">
<div class="bill-info"><div><p class="bill-label">Bill for</p><p><b>{escape(home['household_name'])}</b></p>
<p>Flat {escape(home['flat_number'])}</p><p>Household ID: {escape(home['household_id'])}</p>
<p class="bill-label" style="margin-top:10px">Billing period</p><p>{escape(start)} to {escape(end)}</p></div>
<div class="bill-due"><span class="bill-label">Estimated amount</span><strong>₹{amount:,.2f}</strong>
<span>{units:,.2f} units × ₹{rate:,.2f}</span></div></div>
<table><thead><tr><th>Appliance</th><th>Units (kWh)</th><th>Rate</th><th>Amount</th></tr></thead>
<tbody>{rows}</tbody>
<tfoot><tr><td>Total</td><td>{units:,.2f}</td><td></td><td>₹{amount:,.2f}</td></tr></tfoot></table>
<div class="bill-facts"><div><span class="bill-label">Days with readings</span><b>{len(daily)}</b></div>
<div><span class="bill-label">Highest day</span><b>{top['summary_date'].day} {top['summary_date']:%b %Y}</b></div>
<div><span class="bill-label">Used that day</span><b>{top['energy_kwh']:,.2f} units</b></div></div>
<p class="bill-foot">1 unit = 1 kWh. Fixed charges, taxes and slab rates are not included.
Each amount is rounded, so the rows may differ from the total by a few paise.</p>
</div></div>"""


def as_document(receipt):
    """Wrap the bill in a complete HTML file for downloading and printing."""
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Electricity bill (estimate)</title>'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'</head><body style="margin:24px 12px">{receipt}</body></html>')
