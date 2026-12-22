from django.db import models


class KomoditasKurs(models.Model):
    tanggal = models.DateField(db_index=True)
    tahun = models.IntegerField(db_index=True)
    bulan = models.IntegerField()
    kategori = models.CharField(max_length=50, db_index=True)
    komoditas = models.CharField(max_length=100, db_index=True)
    kurs_usd_idr = models.FloatField()
    harga_usd = models.FloatField()
    harga_idr = models.FloatField()

    class Meta:
        ordering = ["tanggal", "komoditas"]
        constraints = [
            models.UniqueConstraint(
                fields=["tanggal", "komoditas"],
                name="unique_komoditas_kurs_tanggal_komoditas",
            )
        ]
        indexes = [
            models.Index(
                fields=["komoditas", "tanggal"],
                name="idx_komkurs_kom_tgl",
            )
        ]

    def __str__(self):
        return f"{self.tanggal} - {self.komoditas} (Rp {self.harga_idr:,.2f})"


class BeritaKomoditas(models.Model):
    tanggal = models.DateField(db_index=True)
    ticker = models.CharField(max_length=20, db_index=True)
    komoditas = models.CharField(max_length=100, db_index=True)
    judul = models.CharField(max_length=500)
    ringkasan = models.TextField(blank=True, default="")
    penerbit = models.CharField(max_length=150, blank=True, default="Yahoo Finance")
    url = models.URLField(max_length=700)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-tanggal", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["url", "komoditas"],
                name="unique_berita_url_komoditas",
            )
        ]
        indexes = [
            models.Index(
                fields=["komoditas", "-tanggal", "-id"],
                name="idx_berita_kom_tgl_id",
            )
        ]

    def __str__(self):
        return f"[{self.tanggal}] {self.komoditas}: {self.judul[:60]}"