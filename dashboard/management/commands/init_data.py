import os
import pandas as pd
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone as dj_timezone
from dashboard.models import KomoditasKurs
from dashboard.services.data_pipeline import clean_raw_dataframe
from dashboard.services.market_common import DEFAULT_CSV_PATH
from dashboard.services.repository import upsert_komoditas_dataframe


class Command(BaseCommand):
    help = "Membuat akun superuser dari environment variable dan mengimpor CSV komoditas ke database."

    def handle(self, *args, **options):
        admin_username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        admin_email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        admin_password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")

        if admin_username and admin_password:
            user_model = get_user_model()
            if not user_model.objects.filter(username=admin_username).exists():
                candidate = user_model(username=admin_username, email=admin_email)
                try:
                    validate_password(admin_password, user=candidate)
                except ValidationError as exc:
                    raise CommandError(" ".join(exc.messages))
                user_model.objects.create_superuser(admin_username, admin_email, admin_password)
                self.stdout.write(
                    self.style.SUCCESS(f"Akun superuser '{admin_username}' berhasil dibuat.")
                )
        elif admin_username or admin_password:
            raise CommandError(
                "Set kedua variabel DJANGO_SUPERUSER_USERNAME dan DJANGO_SUPERUSER_PASSWORD."
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    "Akun admin default tidak dibuat otomatis. Set DJANGO_SUPERUSER_USERNAME dan DJANGO_SUPERUSER_PASSWORD atau jalankan 'python manage.py createsuperuser'."
                )
            )

        csv_path = DEFAULT_CSV_PATH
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

        df_raw = pd.read_csv(csv_path, encoding="utf-8-sig")
        df_clean = clean_raw_dataframe(df_raw)
        if df_clean.empty:
            raise CommandError(f"Tidak ada baris valid yang dapat diimpor dari {csv_path.name}.")

        try:
            processed, _, skipped_future, _ = upsert_komoditas_dataframe(
                df_clean,
                update_conflicts=False,
                max_date=dj_timezone.localdate(),
            )
        except ValueError as exc:
            raise CommandError(str(exc))

        if processed == 0:
            raise CommandError(f"Tidak ada baris bertanggal valid (maksimal hari ini) di {csv_path.name}.")

        if skipped_future > 0:
            self.stdout.write(
                self.style.WARNING(f"{skipped_future} baris bertanggal masa depan dilewati.")
            )

        self.stdout.write(
            self.style.SUCCESS(f"Berhasil mengimpor {processed} baris dari {csv_path.name} ke database.")
        )