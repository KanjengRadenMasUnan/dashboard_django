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
        unique_together = ("tanggal", "komoditas")

    def __str__(self):
        return f"{self.tanggal} - {self.komoditas} (Rp {self.harga_idr:,.2f})"
