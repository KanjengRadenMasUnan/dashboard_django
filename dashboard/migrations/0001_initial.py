from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='KomoditasKurs',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tanggal', models.DateField(db_index=True)),
                ('tahun', models.IntegerField(db_index=True)),
                ('bulan', models.IntegerField()),
                ('kategori', models.CharField(db_index=True, max_length=50)),
                ('komoditas', models.CharField(db_index=True, max_length=100)),
                ('kurs_usd_idr', models.FloatField()),
                ('harga_usd', models.FloatField()),
                ('harga_idr', models.FloatField()),
            ],
            options={
                'ordering': ['tanggal', 'komoditas'],
                'unique_together': {('tanggal', 'komoditas')},
            },
        ),
    ]
