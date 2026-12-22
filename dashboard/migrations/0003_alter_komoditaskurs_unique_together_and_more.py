from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dashboard', '0002_beritakomoditas'),
    ]

    operations = [
        migrations.AlterUniqueTogether(
            name='komoditaskurs',
            unique_together=set(),
        ),
        migrations.AddIndex(
            model_name='beritakomoditas',
            index=models.Index(fields=['komoditas', '-tanggal', '-id'], name='idx_berita_kom_tgl_id'),
        ),
        migrations.AddIndex(
            model_name='komoditaskurs',
            index=models.Index(fields=['komoditas', 'tanggal'], name='idx_komkurs_kom_tgl'),
        ),
        migrations.AddConstraint(
            model_name='komoditaskurs',
            constraint=models.UniqueConstraint(fields=('tanggal', 'komoditas'), name='unique_komoditas_kurs_tanggal_komoditas'),
        ),
    ]
