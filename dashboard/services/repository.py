from django.db import transaction
import pandas as pd
from dashboard.models import KomoditasKurs

MAX_KATEGORI_LEN = 50
MAX_KOMODITAS_LEN = 100


def upsert_komoditas_dataframe(
    df_clean: pd.DataFrame,
    *,
    update_conflicts: bool = True,
    max_date=None,
) -> tuple[int, int, int, str | None]:
    if df_clean is None or df_clean.empty:
        return 0, 0, 0, None

    work = df_clean
    skipped_future = 0
    if max_date is not None:
        max_ts = pd.Timestamp(max_date).normalize()
        skipped_future = int((work["tanggal"] > max_ts).sum())
        work = work[work["tanggal"] <= max_ts]

    if work.empty:
        return 0, 0, skipped_future, None

    if (
        (work["kategori"].str.len() > MAX_KATEGORI_LEN).any()
        or (work["komoditas"].str.len() > MAX_KOMODITAS_LEN).any()
    ):
        raise ValueError(
            f"Panjang nilai kategori maksimal {MAX_KATEGORI_LEN} karakter "
            f"dan komoditas maksimal {MAX_KOMODITAS_LEN} karakter."
        )

    objs = []
    for tanggal, kategori, komoditas, kurs_usd_idr, harga_usd in work[
        ["tanggal", "kategori", "komoditas", "kurs_usd_idr", "harga_usd"]
    ].itertuples(index=False, name=None):
        dt = tanggal.date()
        harga_val = float(harga_usd)
        kurs_val = float(kurs_usd_idr)
        objs.append(
            KomoditasKurs(
                tanggal=dt,
                tahun=int(dt.year),
                bulan=int(dt.month),
                kategori=kategori,
                komoditas=komoditas,
                kurs_usd_idr=kurs_val,
                harga_usd=harga_val,
                harga_idr=harga_val * kurs_val,
            )
        )

    with transaction.atomic():
        before_count = KomoditasKurs.objects.count()
        if update_conflicts:
            KomoditasKurs.objects.bulk_create(
                objs,
                batch_size=1000,
                update_conflicts=True,
                unique_fields=["tanggal", "komoditas"],
                update_fields=["tahun", "bulan", "kategori", "kurs_usd_idr", "harga_usd", "harga_idr"],
            )
        else:
            KomoditasKurs.objects.bulk_create(objs, batch_size=1000)
        added_count = max(0, KomoditasKurs.objects.count() - before_count)

    latest_date_iso = work["tanggal"].max().strftime("%Y-%m-%d")
    return len(objs), added_count, skipped_future, latest_date_iso