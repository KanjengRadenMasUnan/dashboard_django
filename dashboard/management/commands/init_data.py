from pathlib import Path
import pandas as pd
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from dashboard.models import KomoditasKurs
from dashboard.services.data_pipeline import clean_raw_dataframe


class Command(BaseCommand):
    help = "Membuat akun admin default dan mengimpor CSV komoditas ke database."

    def handle(self, *args, **options):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@example.com", "admin123")
            self.stdout.write(self.style.SUCCESS("Akun default dibuat: admin / admin123"))

        primary_csv = Path(settings.BASE_DIR) / "data" / "komoditas_kurs_2021_2026.csv"
        fallback_csv = Path(settings.BASE_DIR) / "dataset_kurs_komoditas.csv"
        csv_path = primary_csv if primary_csv.exists() else fallback_csv

        if not csv_path.exists():
            self.stdout.write(
                self.style.WARNING(
                    "File data/komoditas_kurs_2021_2026.csv belum ada. Jalankan fetch_data.py dulu."
                )
            )
            return

        if KomoditasKurs.objects.exists():
            self.stdout.write("Database sudah berisi data. Melewati impor awal.")
            return

        df_raw = pd.read_csv(csv_path)
        df_clean = clean_raw_dataframe(df_raw)

        objs = []
        for _, row in df_clean.iterrows():
            dt = row["tanggal"].date()
            harga_usd = float(row["harga_usd"])
            kurs_usd_idr = float(row["kurs_usd_idr"])
            objs.append(
                KomoditasKurs(
                    tanggal=dt,
                    tahun=int(dt.year),
                    bulan=int(dt.month),
                    kategori=row["kategori"],
                    komoditas=row["komoditas"],
                    kurs_usd_idr=kurs_usd_idr,
                    harga_usd=harga_usd,
                    harga_idr=harga_usd * kurs_usd_idr,
                )
            )

        KomoditasKurs.objects.bulk_create(objs, batch_size=1000)
        self.stdout.write(
            self.style.SUCCESS(f"Berhasil mengimpor {len(objs)} baris dari {csv_path.name} ke SQLite.")
        )
