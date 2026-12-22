from django.contrib import admin
from .models import BeritaKomoditas, KomoditasKurs


@admin.register(KomoditasKurs)
class KomoditasKursAdmin(admin.ModelAdmin):
    list_display = (
        "tanggal",
        "komoditas",
        "kategori",
        "kurs_usd_idr",
        "harga_usd",
        "harga_idr",
    )
    list_filter = ("kategori", "komoditas", "tahun")
    search_fields = ("komoditas", "kategori")
    date_hierarchy = "tanggal"
    ordering = ("-tanggal", "komoditas")
    list_per_page = 50


@admin.register(BeritaKomoditas)
class BeritaKomoditasAdmin(admin.ModelAdmin):
    list_display = (
        "tanggal",
        "komoditas",
        "ticker",
        "penerbit",
        "judul",
    )
    list_filter = ("komoditas", "ticker", "penerbit")
    search_fields = ("judul", "ringkasan", "komoditas", "penerbit")
    date_hierarchy = "tanggal"
    ordering = ("-tanggal", "-id")
    readonly_fields = ("created_at",)
    list_per_page = 50