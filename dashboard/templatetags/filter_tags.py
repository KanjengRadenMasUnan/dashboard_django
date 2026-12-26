from urllib.parse import urlencode

from django import template

register = template.Library()


RANGE_KEYS = {"1W", "1M", "3M", "6M", "1Y", "3Y", "5Y", "ALL"}


@register.simple_tag
def filter_query(filters, **overrides):
    """Bangun query string filter secara terpusat.

    Mempertahankan state filter aktif (rentang/tahun, kategori, komoditas)
    lalu menerapkan override. URL yang dihasilkan memakai satu-satunya
    bentuk kanonik yang dipahami `_get_filtered_dataframe`:

    - tahun terpilih  -> tahun=<YYYY>
    - rentang preset  -> range=<1M|3M|6M|1Y|3Y|ALL>
    - custom          -> start_date=<..>&end_date=<..>
    """
    if not filters:
        return ""

    params = {}
    range_override = overrides.get("range")
    tahun_override = overrides.get("tahun")
    tanggal_override = overrides.get("start_date") or overrides.get("end_date")

    if range_override in RANGE_KEYS:
        params["range"] = range_override
    elif tahun_override or filters.get("range_key") == "YEAR":
        tahun = tahun_override or filters.get("tahun")
        if tahun and tahun != "Semua":
            params["tahun"] = tahun
        else:
            params["range"] = "ALL"
    elif range_override == "CUSTOM" or tanggal_override or filters.get("range_key") == "CUSTOM":
        start = overrides.get("start_date", filters.get("start_date", ""))
        end = overrides.get("end_date", filters.get("end_date", ""))
        if start:
            params["start_date"] = start
        if end:
            params["end_date"] = end
    else:
        current = filters.get("range_key") or "ALL"
        params["range"] = current if current in RANGE_KEYS else "ALL"

    params["kategori"] = overrides.get("kategori", filters.get("kategori", "Semua"))
    params["komoditas"] = overrides.get("komoditas", filters.get("komoditas", "Semua"))

    return "?" + urlencode(params)
