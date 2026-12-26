from django.db import migrations


LEGACY_KATEGORI = [
    ("Logam", "Emas", "Logam Mulia"),
    ("Logam", "Tembaga", "Logam Industri"),
]


def normalize_legacy_kategori(apps, schema_editor):
    KomoditasKurs = apps.get_model("dashboard", "KomoditasKurs")
    for old, komoditas, new in LEGACY_KATEGORI:
        KomoditasKurs.objects.filter(kategori=old, komoditas=komoditas).update(kategori=new)


class Migration(migrations.Migration):

    dependencies = [
        ("dashboard", "0003_alter_komoditaskurs_unique_together_and_more"),
    ]

    operations = [
        migrations.RunPython(normalize_legacy_kategori, migrations.RunPython.noop),
    ]
