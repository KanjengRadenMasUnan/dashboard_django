from pathlib import Path
import pandas as pd
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from dashboard.models import KomoditasKurs
from dashboard.services.data_pipeline import clean_raw_dataframe


class Command(BaseCommand):
    help = "Membuat akun admin default dan mengimpor dataset_kurs_komoditas.csv ke database."

    def handle(self, *args, **options):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@example.com", "admin123")
            self.stdout.write(self.style.SUCCESS("Akun default dibuat: admin / admin123"))

        csv_path = Path("dataset_kurs_komoditas.csv")
        if not csv_path.exists():
            self.stdout.write(
                self.style.WARNING("File dataset_kurs_komoditas.csv belum ada. Jalankan fetch_data.py dulu.")
            )
            return

        if KomoditasKurs.objects.exists():
            self.stdout.write("Database sudah berisi data. Melewati impor awal.")
            return

        df_raw = pd.read_csv(csv_path)
        df_clean = clean_raw_dataframe(df_raw)

        objs = [
            KomoditasKurs(
                tanggal=row["tanggal"].date(),
                tahun=int(row["tahun"]),
                bulan=int(row["bulan"]),
                kategori=row["kategori"],
                komoditas=row["komoditas"],
                kurs_usd_idr=float(row["kurs_usd_idr"]),
                harga_usd=float(row["harga_usd"]),
                harga_idr=float(row["harga_idr"]),
            )
            for _, row in df_clean.iterrows()
        ]
        KomoditasKurs.objects.bulk_create(objs, batch_size=1000)
        self.stdout.write(self.style.SUCCESS(f"Berhasil mengimpor {len(objs)} baris ke SQLite."))
