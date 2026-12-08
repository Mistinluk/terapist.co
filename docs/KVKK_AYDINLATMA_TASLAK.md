# Terapist.co kişisel verilerin işlenmesine ilişkin aydınlatma metni — taslak

> **Yayıma hazır değildir.** Köşeli ayraçlı alanlar gerçek işleyişe göre doldurulmalı; metin hukuk incelemesinden sonra üretim ayarlarına aktarılmalıdır. Bu metin açık rıza beyanı değildir.

## Veri sorumlusu ve hizmetin kapsamı

Terapist.co platformunun veri sorumlusu AET Danışmanlık'tır. İş adresi: Osmanağa Mahallesi, General Asım Gündüz Caddesi, No: 6, Kat: 6, Daire: 610, Kadıköy/İstanbul. AET Danışmanlık bu platform üzerinden sağlık hizmeti sunmaz; uzman profillerinin yayımlanması, randevu taleplerinin ve bekleme listesi kayıtlarının iletilmesi için dijital altyapı sağlar. Uzmanların kendi profillerine eklediği dış bağlantılardaki içerik ve bu bağlantıların açıldığı sitelerdeki veri işleme faaliyetleri ayrıca değerlendirilir.

## İşlenen veriler ve amaçlar

Uzman hesabı açıldığında kimlik, mesleki yeterlilik, iletişim ve profil bilgileri; hesabın oluşturulması, uzman bilgilerinin incelenmesi, profilin yayımlanması ve hesabın güvenliği amaçlarıyla işlenir. Uzmanın kendi isteğiyle yayımladığı profil alanları ve bağlantılar ziyaretçilere gösterilir.

Randevu talebinde adınız, telefon numaranız, seçtiğiniz uzman ve istediğiniz görüşme zamanı; talebin ilgili uzmana iletilmesi ve durumunun yönetilmesi amacıyla işlenir. Bekleme listesine katıldığınızda adınız, telefon numaranız, varsa e-posta adresiniz, seçtiğiniz uzman ve zaman/görüşme tercihleriniz aynı amaçla işlenir. Bu formlar tanı, şikâyet açıklaması, terapi öyküsü, seans notu veya ödeme bilgisi istemez. Bununla birlikte bir uzmana randevu talep etmiş olmanızın mahremiyet açısından hassas bir bilgi olduğunu gözetiriz.

Hesap ve platform güvenliği için giriş ve işlem kayıtları; hizmetin çalışması ve kötüye kullanımın önlenmesi için teknik kayıtlar işlenebilir. Herkese açık sayfalarda toplulaştırılmış ziyaret ve tıklama ölçümü yapılabilir. [ETKİN ANALİTİK ARAÇLARI VE TOPLANAN TEKNİK VERİLER DOĞRULANACAK.]

## Toplama yöntemi ve hukuki sebepler

Veriler, platformdaki başvuru, profil, randevu ve bekleme listesi formlarından elektronik ortamda elde edilir. [HER İŞLEME AMACI İÇİN UYGULANAN 6698 SAYILI KANUN MADDE 5 VE GEREKİRSE MADDE 6 İŞLEME ŞARTI SOMUT OLARAK BELİRLENECEK.] Aydınlatma ile açık rıza birbirinden ayrı süreçlerdir; açık rızanın gerekli olduğu bir işlem varsa ayrıca istenir.

## Aktarım ve saklama

Randevu ve bekleme listesi talepleriniz, talep gönderdiğiniz uzmanın hesabına açılır. PostgreSQL veritabanının Türkiye'deki bir hizmet sağlayıcıda barındırılması planlanmaktadır; sağlayıcı ve fiilî veri merkezi henüz belirlenmemiştir. Railway yalnızca uygulama hizmeti için planlanmaktadır; Railway veritabanı kullanılmayacaktır. Ancak mevcut uygulama akışında formlardan gelen kişisel veriler Railway'deki web ve API servislerinden geçer. Veritabanının Türkiye'de olması, bu işlemenin veya teknik kayıtlardaki kişisel verilerin yurt dışında işlenmesini ortadan kaldırmaz. [WEB, API, REDIS, MEDYA DEPOLAMA, YEDEKLER, KÜTÜKLER VE YURT DIŞI AKTARIMIN HUKUKİ DAYANAĞI KESİNLEŞTİRİLECEK.] Hostinger alan adı ve DNS hizmeti için planlanmaktadır. [E-POSTA VE ETKİN ANALİTİK SAĞLAYICILARI DOĞRULANACAK.] Dış bağlantılara tıkladığınızda ilgili üçüncü tarafın veri işleme koşulları geçerli olabilir.

**Önerilen saklama politikası (uygulama tamamlanmadan yayımlanmayacak):** Randevu taleplerindeki danışan kimlik ve iletişim bilgileri, talebin sonuçlanmasından itibaren en fazla 12 ay; bekleme listesi kayıtlarındaki danışan kimlik ve iletişim bilgileri, kaydın kapatılmasından itibaren en fazla 6 ay saklanır. Açık kalan talepler düzenli olarak gözden geçirilir; ihtiyaç kalmadığında kapatılır. Daha uzun saklama gerektiren somut bir hukuki yükümlülük veya uyuşmazlık bulunursa yalnızca ilgili kayıt, bu gerekçeyle sınırlı olarak ayrıca değerlendirilir. Süresi dolan kişisel veriler silinir, yok edilir veya anonim hâle getirilir. [OTOMATİK İMHA, YEDEKLER VE İLGİLİ DİĞER KAYITLAR İÇİN UYGULAMA KONTROLÜ GEREKİR.]

## Haklarınız ve başvuru

6698 sayılı Kanun'un 11. maddesi kapsamındaki taleplerinizi **talep@terapist.co** adresine veya Osmanağa Mahallesi, General Asım Gündüz Caddesi, No: 6, Kat: 6, Daire: 610, Kadıköy/İstanbul adresine iletebilirsiniz. Başvurunuz, kimlik doğrulaması ve uygulanabilir mevzuattaki usule göre değerlendirilir.

Metin sürümü: 2026-12-07-taslak

## Yayımdan önce doğrulanacak işlemler

- Railway ile KVKK madde 9 kapsamında bir aktarım mekanizması henüz kurulmamış ve standart sözleşme imzalanmamıştır. Mevcut Railway web/API akışı gerçek kişisel verilerle üretime alınmamalıdır. Railway kullanılacaksa yurt dışı işleme için uygulanabilir aktarım dayanağı tamamlanmalı; varsa standart sözleşmenin imza ve Kuruma bildirim kayıtları saklanmalıdır.
- Alternatif olarak kişisel veri alan API, Redis, medya ve ilgili kayıtlar Türkiye'de barındırılmalı; web arayüzünün Railway'den sunulması halinde ziyaretçi IP adresi ve erişim kayıtları bakımından yurt dışı işleme ayrıca değerlendirilmelidir. Bu seçenek mevcut `/api` proxy ve istemci yapılandırmasının değiştirilmesini gerektirir.
- Türkiye'deki veritabanı sağlayıcısı, veri merkezi, yedek konumu ve veri işleyen sözleşmesi belirlenmelidir. Railway veritabanı üretimde kullanılmamalıdır.
- E-posta ve isteğe bağlı analitik sağlayıcılarının kullanımı ve veri konumları doğrulanmalıdır.
- Randevu ve bekleme listesi için açıklanan saklama sürelerini uygulayan imha akışı ve yedek politikası tamamlanmalıdır.
- İşleme faaliyetleri ve hukuki sebepler, işletmenin gerçek akışına göre hukuk incelemesinden geçirilmelidir.
