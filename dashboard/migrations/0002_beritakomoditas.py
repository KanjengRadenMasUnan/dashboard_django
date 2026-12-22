from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dashboard', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='BeritaKomoditas',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tanggal', models.DateField(db_index=True)),
                ('ticker', models.CharField(db_index=True, max_length=20)),
                ('komoditas', models.CharField(db_index=True, max_length=100)),
                ('judul', models.CharField(max_length=500)),
                ('ringkasan', models.TextField(blank=True, default='')),
                ('penerbit', models.CharField(blank=True, default='Yahoo Finance', max_length=150)),
                ('url', models.URLField(max_length=700)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['-tanggal', '-id'],
                'constraints': [models.UniqueConstraint(fields=('url', 'komoditas'), name='unique_berita_url_komoditas')],
            },
        ),
    ]
