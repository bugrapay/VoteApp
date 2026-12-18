# VoteApp

*[English](README.md)*

Sosyal bir oylama uygulamasının backend temeli: Flask ve SQLite ile yazılmış, kullanıcı hesapları ve takip ağı sunan bir REST API. **Oylama kısmı hiç yapılmadı.** 2023'te backend öğrenirken başladım, 2026'da hatalarını ve güvenlik sorunlarını gidermek için yeniden düzenledim.

## Özellikler

- JSON Web Token ile kayıt ve giriş
- Özetlenerek (hash) saklanan parolalar; herkes yalnızca kendi hesabını değiştirebilir veya silebilir
- Takip etme, takipten çıkma ve takipçi sayıları

## Çalıştırma

```sh
pip install -r requirements.txt
python main.py
```

API `http://localhost:5000` adresinde çalışır. Veritabanı ilk çalıştırmada oluşur.

Uç noktalar ve ayarlar için [İngilizce README](README.md#endpoints) dosyasındaki tablolara bakabilirsin.

## Testler

```sh
pip install pytest
pytest
```

## Lisans

[MIT](LICENSE)
