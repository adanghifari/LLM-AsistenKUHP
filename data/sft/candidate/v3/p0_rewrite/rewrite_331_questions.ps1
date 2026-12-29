param([switch]$PreviewOnly)
# Source-grounded P0 rewrite. Creates a separate candidate; reads no model/project runtime.
$ErrorActionPreference='Stop'
$srcDir='data/sft/candidate/v3/full_revision';$outDir='data/sft/candidate/v3/p0_rewrite'
$existingManifest=Join-Path (Get-Location) "$outDir/manifest.json";$allowRefresh=$false
if(Test-Path $existingManifest){$prior=Get-Content -LiteralPath $existingManifest -Raw -Encoding utf8|ConvertFrom-Json;if($prior.dataset_id -eq 'kuhp_sft_v3_p0_source_grounded_rewrite' -and $prior.source_manifest_sha256 -eq (Get-FileHash "$srcDir/manifest.json" -Algorithm SHA256).Hash.ToLowerInvariant()){$allowRefresh=$true}else{throw 'Refusing to replace a different candidate'}}
foreach($f in 'train.jsonl','validation.jsonl','test_candidate.jsonl','manifest.json','question_changes.jsonl'){
 if((Test-Path "$outDir/$f") -and !$allowRefresh){throw "Refusing to overwrite $f"}
}
function Rows($p){Get-Content -LiteralPath $p -Encoding utf8|ForEach-Object {ConvertFrom-Json $_}}
function Hash($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Clean([string]$s){([regex]::Replace($s,'\s+',' ')).Trim()}
function Locator($c){$v="Pasal $($c.article)";if($c.locator.paragraph){$v+=" ayat ($($c.locator.paragraph))"};if($c.locator.letter){$v+=" huruf $($c.locator.letter)"};return $v}
$definitionPattern='^(Korporasi|Harta Kekayaan|Masuk|Kapal Indonesia|Ternak|Hari|Waktu Tindak Pidana|Tempat Tindak Pidana|Tindakan perbaikan akibat Tindak Pidana|Tindak Pidana|Setiap Orang|Barang|Surat|Korban|Anak|Orang Tua|Ayah|Kekuasaan Ayah|Di Muka Umum|Memanjat|Bangunan Listrik|Komputer|Informasi Elektronik|Kode Akses|Kapal|Penumpang|Anak Buah Kapal|Awak Kapal|Nakhoda|Pesawat Udara|Dalam Penerbangan|Dalam Dinas Penerbangan|Malam|Pejabat|Ruang|Pengusaha|Maksimum pidana untuk perbarengan Tindak Pidana sebagaimana dimaksud pada ayat \(1\))\s+(?:adalah|merupakan)\s+(.{3,})'
function Source-Topic([string]$s){
 $v=Clean $s;$v=$v -replace '^\(\d+\)\s*',''
 if($v -match '(?i)^Tidak ada satu perbuatan pun.*telah ada sebelum perbuatan dilakukan'){return 'syarat bahwa dasar pidana sudah ada sebelum perbuatan dilakukan'}
 if($v -match '(?i)^Tenggang waktu masa percobaan'){return 'awal penghitungan masa percobaan'}
 if($v -match '(?i)wajib diupayakan diversi'){return 'syarat diversi bagi Anak'}
 if($v -match '(?i)^Pidana untuk pembantuan'){return 'batas pidana untuk pembantuan'}
 if($v -match '(?i)^Waktu Tindak Pidana'){return 'waktu tindak pidana'}
 if($v -match '(?i)^Tempat Tindak Pidana'){return 'tempat tindak pidana'}
 $m=[regex]::Match($v,$definitionPattern,'IgnoreCase');if($m.Success){return (Clean $m.Groups[1].Value).TrimEnd(':','.',',',';')}
 $m=[regex]::Match($v,'^(.{3,120}?)(?:\s+terdiri atas|\s+dapat dikenai (?:tindakan|pidana)|\s+wajib mempertimbangkan|\s+berupa)\s*:?', 'IgnoreCase');if($m.Success){return (Clean $m.Groups[1].Value).TrimEnd(':','.',',',';')}
 $v=$v -replace '^Dipidana(?: karena [^,]+)? dengan .+?,\s*','' -replace '^Dipidana karena [^,]+,\s*',''
 $v=$v -replace '^Setiap Orang yang\s+','perbuatan berupa ' -replace '^Setiap Anak\s+','ketentuan terhadap Anak yang ' -replace '^Setiap Korporasi\s+','ketentuan terhadap Korporasi yang ' -replace '^Setiap Pejabat yang\s+','perbuatan pejabat berupa ' -replace '^Seorang ([^,]+?) yang\s+','$1 yang '
 $v=$v -replace ',?\s*dipidana\b.*$','' -replace ',?\s*dikenai pidana\b.*$','' -replace '\s+dipidana karena\b.*$',''
 $v=$v.TrimEnd(':','.',',',';');if($v.Length -gt 78){$first=($v -split '[;:]|,\s+(?=[a-z])',2)[0].Trim();if($first.Length -ge 12 -and $first.Length -le 78){$v=$first}else{$v='aturan tentang '+$first.Substring(0,[Math]::Min(62,$first.Length)).TrimEnd()}}
 if($v.Length -lt 10){$v=Clean $s;$v=$v.Substring(0,[Math]::Min(95,$v.Length))}
 return $v
}
function Concept-Question($c,$loc,$topic){
 $s=(Clean $c.source_excerpt) -replace '^\(\d+\)\s*',''
 if($s -match '(?i)^Suatu perbuatan yang memenuhi lebih dari 1 \(satu\) ketentuan pidana') {return "Bagaimana pidana ditentukan jika satu perbuatan memenuhi beberapa ketentuan dengan ancaman yang sama atau berbeda menurut ${loc}?"}
 if($s -match '(?i)^Permufakatan jahat melakukan Tindak Pidana dipidana jika ditentukan secara tegas') {return "Kapan permufakatan jahat melakukan Tindak Pidana dapat dipidana menurut ${loc}?"}
 if($s -match '(?i)^Seseorang tidak dapat dituntut untuk kedua kalinya') {return "Kapan seseorang tidak dapat dituntut kembali untuk perkara yang sama menurut ${loc}?"}
 if($s -match '(?i)^\(?.{0,4}Pengulangan Tindak Pidana terjadi jika') {return "Dalam keadaan apa suatu Tindak Pidana dianggap sebagai pengulangan menurut ${loc}?"}
 if($s -match '(?i)^Percobaan melakukan Tindak Pidana terjadi jika') {return "Unsur apa yang menentukan adanya percobaan Tindak Pidana menurut ${loc}?"}
 if($s -match '(?i)^Kewenangan penuntutan terhadap Korporasi tidak gugur jika terjadi:') {return "Perubahan atau peristiwa apa pada Korporasi yang tidak menggugurkan kewenangan penuntutan menurut ${loc}?"}
 if($s -match '(?i)^Kewenangan pelaksanaan pidana dinyatakan gugur, jika:') {return "Keadaan apa saja yang menggugurkan kewenangan pelaksanaan pidana menurut ${loc}?"}
 if($s -match '(?i)^Jika terpidana meninggal dunia, pidana perampasan Barang tertentu') {return "Apakah pidana perampasan Barang tertentu atau tagihan yang telah disita tetap dapat dilaksanakan jika terpidana meninggal dunia menurut ${loc}?"}
 if($s -match '(?i)^Dalam hal perbuatan yang terjadi tidak lagi merupakan Tindak Pidana') {return "Apa yang harus dilakukan terhadap proses hukum jika perbuatan tidak lagi merupakan Tindak Pidana menurut peraturan baru berdasarkan ${loc}?"}
 if($s -match '(?i)^Setiap Orang hanya dapat dimintai pertanggungjawaban atas Tindak Pidana') {return "Atas dasar bentuk kesalahan apa seseorang dapat dimintai pertanggungjawaban menurut ${loc}?"}
 if($s -match '(?i)^Persiapan melakukan Tindak Pidana dipidana, jika ditentukan secara tegas') {return "Dalam keadaan apa persiapan melakukan Tindak Pidana dapat dipidana menurut ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang pada waktu melakukan Tindak Pidana menyandang disabilitas mental') {return "Kapan disabilitas mental atau intelektual dapat memengaruhi pidana atau tindakan yang dikenakan menurut ${loc}?"}
 if($s -match '(?i)^Pertanggungjawaban pidana tidak dapat dikenakan terhadap anak yang pada waktu melakukan Tindak Pidana belum berumur') {return "Pada batas usia berapa pertanggungjawaban pidana tidak dapat dikenakan kepada Anak menurut ${loc}?"}
 if($s -match '(?i)^Petugas yang berwenang sebagaimana dimaksud pada ayat \(1\) termasuk relawan') {return "Siapa yang termasuk petugas berwenang menurut ${loc}?"}
 if($s -match '(?i)^Pembuktian kebenaran tuduhan sebagaimana dimaksud pada ayat \(1\), hanya dapat dilakukan') {return "Dalam keadaan apa kebenaran tuduhan boleh dibuktikan menurut ${loc}?"}
 if($s -match '(?i)^Pengaduan dilakukan dengan cara menyampaikan pemberitahuan dan permohonan') {return "Bagaimana pengaduan disampaikan agar seseorang dapat dituntut menurut ${loc}?"}
 if($s -match '(?i)^Tindak Pidana sebagaimana dimaksud pada ayat \(1\) huruf b hanya dapat dituntut atas pengaduan') {return "Atas pengaduan siapa Tindak Pidana yang dimaksud dapat dituntut menurut ${loc}?"}
 if($s -match '(?i)^Alasan pembenar dan alasan pemaaf yang dapat diajukan oleh pengurus') {return "Alasan apa yang dapat diajukan oleh pengurus atau pihak terkait Korporasi, dan apa hubungannya dengan dakwaan menurut ${loc}?"}
 if($s -match '(?i)^Ketentuan dalam Bab I sampai dengan Bab V Buku Kesatu berlaku juga') {return "Dalam keadaan apa ketentuan Bab I sampai dengan Bab V Buku Kesatu berlaku pada Tindak Pidana dalam undang-undang lain menurut ${loc}?"}
 if($s -match '(?i)^Ketentuan pidana dalam Undang-Undang berlaku bagi Setiap Orang di luar wilayah') {return "Dalam keadaan apa ketentuan pidana Indonesia berlaku bagi perbuatan yang dilakukan di luar wilayah Indonesia menurut ${loc}?"}
 if($s -match '(?i)^Ketentuan pidana dalam Undang-Undang berlaku bagi Setiap Orang yang melakukan:') {return "Di wilayah atau dalam keadaan apa ketentuan pidana dalam Undang-Undang berlaku menurut ${loc}?"}
 if($s -match '(?i)^Barang yang digunakan untuk melakukan atau yang berhubungan dengan Tindak Pidana') {return "Apa yang dapat dilakukan terhadap Barang yang digunakan untuk atau berhubungan dengan Tindak Pidana yang dirujuk pada ${loc}?"}
 if($s -match '(?i)^Jika pidana denda sebagaimana dimaksud pada ayat \(1\) tidak dibayar') {return "Apa akibat jika denda Korporasi tidak dibayar dalam jangka waktu yang ditentukan menurut ${loc}?"}
 if($s -match '(?i)^Tindak Pidana sebagaimana dimaksud pada ayat \(1\) tidak dapat dipidana, jika perintah') {return "Dalam keadaan apa perintah merahasiakan menjadi pengecualian pemidanaan menurut ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang menyatakan dirinya mempunyai kekuatan gaib') {return "Perbuatan apa yang dilarang pada ${loc}, dan dalam keadaan apa pidananya dapat ditambah?"}
 if($s -match '(?i)^Setiap Orang yang dengan maksud untuk menghalang-halangi, mengintimidasi, atau memengaruhi') {return "Perbuatan apa yang dilarang jika ditujukan untuk menghalangi atau memengaruhi Pejabat menurut ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang secara melawan hukum tidak datang pada saat dipanggil') {return "Perbuatan apa terkait panggilan sebagai saksi, ahli, atau juru bahasa yang diatur pada ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang telah dinyatakan pailit') {return "Perbuatan apa yang diatur bagi orang yang dinyatakan pailit atau tidak mampu membayar utang menurut ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang mengurangi nilai mata uang') {return "Perbuatan dan maksud apa yang dirumuskan sebagai perusakan mata uang pada ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang tanpa izin Pejabat yang berwenang menyimpan atau memasukkan') {return "Perbuatan apa terkait keping atau lembaran perak tanpa izin Pejabat yang diatur pada ${loc}?"}
 if($s -match '(?i)^Penghinaan yang tidak bersifat pencemaran') {return "Bentuk penghinaan apa yang diatur pada ${loc}, dan bagaimana cara penyampaiannya disebut dalam sumber?"}
 if($s -match '(?i)^Ketentuan pidana sebagaimana dimaksud pada ayat \(1\), ayat \(2\), dan ayat \(3\) berlaku juga bagi orang yang memberi tempat') {return "Siapa yang dikenai ketentuan pidana yang sama karena memberi tempat atau meneruskan perampasan kemerdekaan menurut ${loc}?"}
 if($s -match '(?i)^Jika perbuatan sebagaimana dimaksud pada ayat \(1\) huruf e disertai') {return "Keadaan apa yang memperberat pidana untuk perbuatan pada huruf e menurut ${loc}?"}
 if($s -match '(?i)^Dalam pemidanaan terhadap Korporasi wajib dipertimbangkan') {return "Faktor apa saja yang wajib dipertimbangkan hakim saat menjatuhkan pidana kepada Korporasi menurut ${loc}?"}
 if($s -match '(?i)^Hukum yang hidup dalam masyarakat sebagaimana dimaksud pada ayat \(1\) berlaku dalam tempat') {return "Di mana hukum yang hidup dalam masyarakat dapat berlaku, dan batas apa yang harus dipenuhi menurut ${loc}?"}
 if($s -match '(?i)^Dalam hal Korban Tindak Pidana aduan meninggal dunia') {return "Siapa yang dapat mengajukan pengaduan setelah Korban meninggal, dan apa pengecualiannya menurut ${loc}?"}
 if($s -match '(?i)^Percobaan melakukan Tindak Pidana yang hanya diancam dengan pidana denda paling banyak kategori II, tidak dipidana') {return "Apakah percobaan Tindak Pidana yang hanya diancam denda paling banyak kategori II dipidana menurut ${loc}?"}
 if($s -match '(?i)^Percobaan melakukan Tindak Pidana sebagaimana dimaksud pada ayat \(1\), tidak dipidana') {return "Apakah percobaan Tindak Pidana sebagaimana dimaksud pada ayat (1) dipidana menurut ${loc}?"}
 if($s -match '(?i)^Pemimpin atau pengatur pemberontakan sebagaimana dimaksud pada ayat \(1\), dipidana') {return "Apa ancaman pidana bagi pemimpin atau pengatur pemberontakan menurut ${loc}?"}
 if($s -match '(?i)^Dipidana dengan pidana denda paling banyak kategori II, Setiap Orang yang menodai atau menghina lagu kebangsaan') {return "Perbuatan apa terhadap lagu kebangsaan yang dipidana pada ${loc}, dan tujuan apa yang harus menyertainya?"}
 if($s -match '(?i)^Setiap Orang yang tanpa izin mengadakan pesta atau keramaian untuk umum') {return "Perbuatan pesta atau keramaian apa yang dipidana tanpa izin menurut ${loc}, dan di mana perbuatan itu berlangsung?"}
 if($s -match '(?i)^Setiap Orang yang membuat gaduh di dekat Ruang sidang pengadilan') {return "Apa syarat pada ${loc} untuk memidana orang yang membuat gaduh di dekat ruang sidang saat sidang berlangsung?"}
 if($s -match '(?i)^Setiap Orang dengan maksud untuk menghalang-halangi, mengintimidasi, atau memengaruhi Pejabat') {return "Perbuatan dan maksud apa yang dilarang ketika seseorang menghalangi atau memengaruhi Pejabat menurut ${loc}?"}
 if($s -match '(?i)^Dipidana dengan pidana penjara paling lama 4 \(empat\) tahun.*Setiap Orang yang merusak, menghancurkan, membuat tidak dapat dipakai lagi, atau menghilangkan') {return "Barang, akta, Surat, atau register apa yang dilindungi dari perusakan atau penghilangan menurut ${loc}?"}
 if($s -match '(?i)^Dipidana dengan pidana penjara paling lama 3 \(tiga\) tahun.*Setiap Orang yang: a\. menghilangkan tanda yang gunanya untuk menunjukkan suatu meterai') {return "Perbuatan apa terhadap meterai yang sudah dipakai dilarang pada ${loc}, dan maksud apa yang disyaratkan sumber?"}
 if($s -match '(?i)^Setiap perempuan yang melakukan aborsi, dipidana') {return "Apa ancaman pidana menurut ${loc} bagi perempuan yang melakukan aborsi?"}
 if($s -match '(?i)^Setiap Anak dapat dikenai tindakan berupa:') {return "Tindakan apa saja yang dapat dikenakan kepada Anak menurut ${loc}?"}
 if($s -match '(?i)^Pidana yang dapat dijatuhkan terhadap Anak berupa:') {return "Jenis pidana apa yang dapat dijatuhkan kepada Anak menurut ${loc}?"}
 if($s -match '(?i)^Kepala Lembaga Pemasyarakatan, Kepala Rumah Tahanan Negara, Kepala Lembaga Pembinaan Khusus Anak') {return "Kapan penolakan Kepala lembaga pemasyarakatan atau rumah tahanan atas permintaan Pejabat diatur pada ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang menerima anak untuk dimanfaatkan') {return "Apa akibat hukum bagi orang yang menerima Anak untuk dimanfaatkan sebagaimana dirujuk pada ${loc}?"}
 if($s -match '(?i)^dilakukan dengan menjanjikan Anak memperoleh pekerjaan') {return "Apa janji yang disebut sebagai cara melakukan perbuatan menurut ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang melakukan komersialisasi dalam pelaksanaan transplantasi') {return "Perbuatan komersial apa terkait transplantasi atau transfusi yang diatur pada ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang mabuk di tempat umum') {return "Perbuatan apa yang dapat dikenai denda ketika seseorang mabuk di tempat umum menurut ${loc}?"}
 if($s -match '(?i)^Perintah jabatan yang diberikan tanpa wewenang') {return "Dalam keadaan apa orang yang menjalankan perintah jabatan tanpa wewenang tetap dapat dibebaskan dari pidana menurut ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang menggabungkan diri dalam organisasi') {return "Perbuatan apa terkait keanggotaan organisasi yang diatur pada ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang telah dinyatakan pailit') {return "Perbuatan apa yang diatur bagi orang yang dinyatakan pailit atau tidak mampu membayar utang menurut ${loc}?"}
 if($s -match '(?i)^Tindakan perawatan di rumah sakit jiwa dikenakan terhadap terdakwa') {return "Syarat apa yang harus dipenuhi untuk mengenakan tindakan perawatan di rumah sakit jiwa menurut ${loc}?"}
 if($s -match '(?i)^Alasan pembenar dan alasan pemaaf yang dapat diajukan oleh pengurus') {return "Siapa yang dapat mengajukan alasan pembenar atau pemaaf bagi Korporasi, dan bagaimana hubungannya dengan dakwaan menurut ${loc}?"}
 if($s -match '(?i)^Setiap Orang yang menyatakan dirinya mempunyai kekuatan gaib') {return "Perbuatan apa yang dilarang pada ${loc}, dan dalam keadaan apa pidananya dapat ditambah?"}
 if($s -match '(?i)^Tindak Pidana yang dilakukan di wilayah Negara Kesatuan Republik Indonesia') {return "Bagaimana cakupan berlakunya ketentuan pidana menurut ${loc}?"}
 $definition=[regex]::Match($s,$definitionPattern,'IgnoreCase')
 if($definition.Success){$term=$definition.Groups[1].Value.Trim();return "Apa yang dimaksud dengan $term menurut ${loc}?"}
 if($s -match '(?i)^Tindak Pidana aduan harus ditentukan secara tegas'){return "Bagaimana suatu Tindak Pidana aduan harus ditetapkan menurut ${loc}?"}
 if($s -match '(?i)^Pelaksanaan pidana penjara pengganti tidak menghapuskan kewajiban pelaksanaan tindakan'){return "Apakah pidana penjara pengganti menghapus kewajiban menjalankan tindakan yang dijatuhkan menurut ${loc}?"}
 if($s -match '(?i)^Tindakan perawatan di lembaga dikenakan berdasarkan'){return "Keadaan dan kepentingan siapa yang menjadi dasar pengenaan tindakan perawatan di lembaga menurut ${loc}?"}
 if($s -match '(?i)^Tindakan penyerahan terdakwa kepada pemerintah atau seseorang dikenakan'){return "Untuk kepentingan siapa tindakan penyerahan terdakwa dapat dikenakan menurut ${loc}?"}
 if($s -match '(?i)^Pidana denda untuk Korporasi dijatuhi paling sedikit'){return "Berapa batas minimum denda bagi Korporasi menurut ${loc}, dan apa pengecualiannya?"}
 if($s -match '(?i)^Tindakan yang dapat dikenakan bagi Korporasi:'){return "Tindakan apa saja yang dapat dikenakan kepada Korporasi menurut ${loc}?"}
 if($s -match '(?i)^Tindakan penuntutan Tindak Pidana menghentikan tenggang waktu kedaluwarsa'){return "Bagaimana tindakan penuntutan memengaruhi tenggang waktu kedaluwarsa menurut ${loc}?"}
 if($s -match '(?i)^Ketentuan mengenai lamanya pidana pengganti bagi pidana perampasan Barang'){return "Ketentuan apa yang dipakai untuk menentukan lamanya pidana pengganti atas perampasan Barang menurut ${loc}?"}
 if($s -match '(?i)^Tenggang waktu kedaluwarsa pelaksanaan pidana harus melebihi'){return "Bagaimana lama kedaluwarsa pelaksanaan pidana ditentukan, dan apa pengecualiannya menurut ${loc}?"}
 if($s -match '(?i)^Tenggang waktu kedaluwarsa pelaksanaan pidana dihitung'){return "Sejak kapan tenggang waktu kedaluwarsa pelaksanaan pidana mulai dihitung menurut ${loc}?"}
 if($s -match '(?i)^Jika putusan sebagaimana dimaksud dalam Pasal 134 berasal dari pengadilan luar negeri'){
   return "Dalam kondisi apa penuntutan terhadap tindak pidana yang sama tidak boleh dilakukan setelah putusan pengadilan luar negeri menurut ${loc}?"
 }
 if($s -match '(?i)^Jika (.+?)(?:,\s*|$)'){$condition=$Matches[1].Trim().TrimEnd(',','.');return "Apa akibat hukum yang disebut pada ${loc} ketika ${condition}?"}
 if($s -match '(?i)^Apabila (.+?)(?:,\s*|$)'){$condition=$Matches[1].Trim().TrimEnd(',','.');return "Apa akibat hukum yang disebut pada ${loc} ketika ${condition}?"}
 if($s -match '(?i)^Dalam hal (.+?)(?:,\s*|$)'){$condition=$Matches[1].Trim().TrimEnd(',','.');return "Apa akibat hukum yang disebut pada ${loc} ketika ${condition}?"}
 if($s -match '(?i)^Dipidana(?: karena .+?)? dengan .+?,\s*(?:Setiap Orang|Pejabat|Nakhoda|Anak|Korporasi)') {return "Perbuatan dan syarat apa yang diancam pidana menurut ${loc}?"}
 if($s -match '(?i)tidak dipidana\s*,?\s*jika'){return "Dalam keadaan apa seseorang tidak dipidana menurut ${loc}?"}
 if($s -match '(?i)tidak berlaku bagi|tidak berlaku jika'){return "Dalam keadaan apa ketentuan pada ${loc} tidak berlaku?"}
 if($s -match '(?i)wajib mempertimbangkan\s*:'){$head=($s -split '(?i)wajib mempertimbangkan',2)[0].Trim().TrimEnd(':','.',',',';');return "Faktor apa saja yang harus dipertimbangkan pada ${loc} saat $($head.ToLowerInvariant())?"}
 if($s -match '(?i)^Tidak ada satu perbuatan pun.*telah ada sebelum perbuatan dilakukan'){return "Apa yang harus sudah ada sebelum suatu perbuatan dapat dikenai sanksi menurut ${loc}?"}
 if($s -match '(?i)^Tenggang waktu masa percobaan.*dimulai'){return "Sejak kapan masa percobaan mulai dihitung menurut ${loc}?"}
 if($s -match '(?i)wajib diupayakan diversi'){return "Syarat apa yang menentukan kewajiban mengupayakan diversi bagi Anak menurut ${loc}?"}
 if($s -match '(?i)^Pidana untuk pembantuan.*paling banyak'){return "Bagaimana batas maksimum pidana untuk pembantuan dirumuskan pada ${loc}?"}
 $m=[regex]::Match($s,'^(.{2,100}?)\s+(?:adalah|merupakan)\b','IgnoreCase')
 if($m.Success){$term=$m.Groups[1].Value.Trim();return "Apa yang dimaksud dengan $term menurut ketentuan KUHP pada ${loc}?"}
 if($s -match '(?i)^(.{2,110}?)(?:terdiri atas|berupa|dapat dikenai tindakan berupa)\s*:'){
   $head=$Matches[1].Trim().TrimEnd(':','.',',',';');return "Pilihan atau unsur apa saja yang dicantumkan pada ${loc} mengenai ${head}?"
 }
 if($s -match '(?i)wajib mempertimbangkan\s*:'){
   $head=($s -split '(?i)wajib mempertimbangkan',2)[0].Trim().TrimEnd(':','.',',',';');return "Faktor apa saja yang harus dipertimbangkan pada ${loc} saat $($head.ToLowerInvariant())?"
 }
 if($s -match '(?i)^Jika putusan sebagaimana dimaksud dalam Pasal 134 berasal dari pengadilan luar negeri'){
   return "Dalam kondisi apa penuntutan terhadap tindak pidana yang sama tidak boleh dilakukan setelah putusan pengadilan luar negeri menurut ${loc}?"
 }
 if($s -match '(?i)\b(?:Jika|Apabila|Dalam hal)\b'){
   $cm=[regex]::Match($s,'(?i)^(?:Jika|Apabila|Dalam hal)\s+(.{1,120}?)(?:,|$)')
   if($cm.Success){$condition=$cm.Groups[1].Value.Trim();return "Apa ketentuan yang berlaku ketika $condition menurut ${loc}?"}
   return "Apa syarat atau akibat hukum yang ditetapkan pada ${loc} untuk keadaan yang disebut dalam sumber?"
 }
 if($s -match '(?i)^(.{2,100}?)\s*:'){
   $head=$Matches[1].Trim().TrimEnd(':','.',',',';');return "Apa rincian yang termasuk dalam ketentuan ${loc} tentang ${head}?"
 }
 if($s -match '(?i)\bdipidana\b|\bdapat dipidana\b|\btidak dipidana\b'){
   return "Perbuatan dan unsur apa yang dapat dikenai pidana menurut ${loc}?"
 }
 return "Apa aturan yang dijelaskan dalam kutipan ${loc} mengenai $($topic.ToLowerInvariant())?"
}
function Plain-Question($c,$loc){
 $s=Clean $c.source_excerpt
 if($s -match '(?i)tindakan yang dapat dikenakan bersama-sama dengan pidana pokok'){
  return "Dalam bahasa sederhana, tindakan apa saja yang dapat menyertai pidana pokok menurut ${loc}?"
 }
 if($s -match '(?i)komandan Tentara Nasional Indonesia.*menolak atau mengabaikan permintaan pemberian bantuan'){
  return "Apa aturan sederhana tentang penolakan permintaan bantuan resmi oleh komandan TNI menurut ${loc}?"
 }
 if($s -match '(?i)Nakhoda Kapal Indonesia.*membiarkan lari atau melepaskan'){
  return "Perbuatan apa yang diatur mengenai nakhoda dan orang yang diangkut atas permintaan resmi pada ${loc}?"
 }
 if($s -match '(?i)menjadikan kebiasaan.*benda yang diperoleh dari Tindak Pidana'){
  return "Dalam bahasa sederhana, kebiasaan apa terhadap benda hasil tindak pidana yang dibahas pada ${loc}?"
 }
 return "Dengan bahasa sederhana, apa inti aturan pada ${loc} tentang $(Source-Topic $s)?"
}
function Missing-Gap($c,$topic){
 $s=(Clean $c.source_excerpt) -replace '^\(\d+\)\s*',''
 if($s -match '(?i)^Dalam mengenakan tindakan pelatihan kerja, hakim wajib mempertimbangkan') {return 'manfaat pelatihan bagi terdakwa, kemampuan terdakwa, dan jenis pelatihan kerja yang dipertimbangkan hakim'}
 if($s -match '(?i)^Rehabilitasi sebagaimana dimaksud pada ayat \(1\) terdiri atas') {return 'jenis rehabilitasi yang dimaksud: medis, sosial, atau psikososial'}
 if($s -match '(?i)^Tindakan yang dapat dikenakan bagi Korporasi:') {return 'tindakan Korporasi yang dimaksud: pengambilalihan, pengawasan, atau pengampuan'}
 if($s -match '(?i)^Dipidana dengan pidana penjara paling lama 3 \(tiga\) tahun.*Pejabat yang:.*melampaui kewenangannya') {return 'apakah pihaknya seorang Pejabat, tindakan apa yang diminta atau dilakukan, dan apakah tindakan itu melampaui kewenangannya'}
 if($s -match '(?i)tidak diketahui atau pada teguran pertama setelah dimulai penuntutan tidak diberitahukan') {return 'apakah orang yang meminta penerbitan atau pencetakan diketahui atau diberitahukan pada teguran pertama, atau apakah penerbit/pencetak mengetahui orang itu tidak dapat dituntut atau tinggal di luar negeri saat penerbitan'}
 if($s -match '(?i)diketahui atau patut diduga\s+(?:bahwa\s+)?([^,.;]+)') {return "apakah pihak yang dimaksud mengetahui atau patut menduga bahwa $($Matches[1].Trim())"}
 if($s -match '(?i)(?:\bdiketahui\b|\bdiketahuinya\b|\bmengetahui\b)\s+(?:bahwa\s+)?(.+?)(?=,?\s*(?:dipidana|dapat dipidana|dikenai pidana)\b|[.;]|$)') {return "apakah pihak yang dimaksud mengetahui bahwa $($Matches[1].Trim())"}
 if($s -match '(?i)\bdengan maksud(?:\s+untuk)?\s+(.+?)(?:\s*,?\s*(?:dipidana|dikenai pidana)\b|[.;]|$)') {$motive=$Matches[1].Trim().TrimEnd(',');if($motive.Length -gt 180){$motive=$motive.Substring(0,180).TrimEnd()};return "tujuan perbuatan tersebut, khususnya apakah dilakukan $motive"}
 if($s -match '(?i)^Dalam hal Tindak Pidana dilakukan oleh Anak') {return 'apakah pelaku masih berstatus Anak pada saat tindak pidana dilakukan'}
 if($s -match '(?i)^Tindak Pidana oleh Korporasi merupakan Tindak Pidana yang dilakukan') {return 'peran pihak yang melakukan, hubungan kerja atau hubungan lain dengan Korporasi, dan tindakan yang dilakukan untuk atau atas nama Korporasi'}
 if($s -match '(?i)^Dalam pemidanaan terhadap Korporasi wajib dipertimbangkan') {return 'tingkat kerugian atau dampak, keterlibatan pengurus, lama atau frekuensi perbuatan, dan kerja sama Korporasi setelah perbuatan'}
 if($s -match '(?i)^Tindak Pidana sebagaimana dimaksud pada ayat \(1\) berlaku juga terhadap Setiap Orang yang memberikan tiket perjalanan') {return 'isi tiket perjalanan yang diberikan dan ketentuan perjalanan yang berlaku'}
 if($s -match '(?i)^Kewenangan penuntutan terhadap Korporasi tidak gugur jika terjadi:') {return 'perubahan atau peristiwa yang dialami Korporasi, seperti kepailitan, perubahan nama, penggabungan, peleburan, pengambilalihan, pemisahan, atau pembubaran'}
 if($s -match '(?i)^Dalam hal Korban Tindak Pidana aduan meninggal dunia') {return 'siapa dari keluarga yang dapat mengadu, hubungan mereka dengan Korban, dan apakah Korban sebelumnya tegas menolak penuntutan'}
 if($s -match '(?i)wajib diupayakan diversi') {return 'usia Anak, ancaman pidana penjara untuk tindak pidana yang dilakukan, dan apakah tindak pidana itu merupakan pengulangan'}
 if($s -match '(?i)^Dalam hal perbuatan yang terjadi tidak lagi merupakan Tindak Pidana') {return 'apakah peraturan baru masih menyatakan perbuatan sebagai Tindak Pidana dan apakah proses hukum terhadap tersangka atau terdakwa masih berlangsung'}
 if($s -match '(?i)^\(1\) Setiap Anak dapat dikenai tindakan berupa:') {return 'usia dan keadaan Anak serta tindakan yang sedang dipertimbangkan dari daftar sumber'}
 if($s -match '(?i)^Pidana yang dapat dijatuhkan terhadap Anak berupa:') {return 'usia Anak, tahap perkara, dan jenis pidana pokok atau tambahan yang sedang dipertimbangkan'}
 if($s -match '(?i)^Kepala Lembaga Pemasyarakatan, Kepala Rumah Tahanan Negara') {return 'kedudukan pihak yang diminta, keabsahan permintaan Pejabat, orang atau dokumen yang diminta, dan apakah permintaan itu ditolak'}
 if($s -match '(?i)^Ketentuan pidana dalam Undang-Undang berlaku bagi Setiap Orang yang melakukan:') {return 'lokasi perbuatan, apakah dilakukan di Kapal atau Pesawat Udara Indonesia, dan di mana akibat tindak pidana teknologi informasi terjadi'}
 if($s -match '(?i)^Ketentuan pidana dalam Undang-Undang berlaku bagi Setiap Orang di luar wilayah') {return 'kepentingan Indonesia yang menjadi sasaran perbuatan dan apakah termasuk salah satu bidang yang dirinci dalam sumber'}
 if($s -match '(?i)^\(1\) dilakukan dengan menjanjikan Anak memperoleh pekerjaan') {return 'tindakan yang dilakukan, janji pekerjaan atau janji lain yang diberikan kepada Anak, dan keadaan Anak yang dimaksud'}
 if($s -match '(?i)^\(2\) Setiap Orang yang menerima anak untuk dimanfaatkan') {return 'siapa yang menerima Anak, tindakan pemanfaatan yang dimaksud dalam ayat (1), dan tujuan penerimaannya'}
 if($s -match '(?i)^Dalam hal anak yang belum berumur 12') {return 'usia Anak pada saat perbuatan dan apakah keputusan yang dipilih berupa pengembalian kepada Orang Tua/wali atau program pembinaan'}
 if($s -match '(?i)^\(1\) Pidana penjara dan pidana tutupan bagi terpidana yang sudah berada di dalam tahanan mulai berlaku') {return 'tanggal putusan memperoleh kekuatan hukum tetap dan apakah terpidana sudah berada dalam tahanan'}
 if($s -match '(?i)tidak dipidana\s*,?\s*jika\s+(.+?)(?:[.;]|$)') {return "apakah perbuatan dilakukan dalam keadaan berikut: $($Matches[1].Trim())"}
 $def=[regex]::Match($s,$definitionPattern,'IgnoreCase')
 if($def.Success){$term=$def.Groups[1].Value.Trim();switch -Regex ($term){
  '^Korporasi$' {return 'bentuk badan hukum atau usaha, atau susunan orang dan/atau kekayaan yang dimaksud'}
  '^Harta Kekayaan$' {return 'apakah benda bergerak atau tidak bergerak, berwujud atau tidak berwujud, dan memiliki nilai ekonomi'}
  '^Masuk$' {return 'apakah tindakan berupa mengakses Komputer atau masuk ke dalam sistem Komputer'}
  '^Kapal Indonesia$' {return 'apakah Kapal terdaftar di Indonesia dan memiliki Surat tanda kebangsaan Kapal Indonesia'}
  '^Ternak$' {return 'jenis hewan dan apakah hewan itu dipelihara sebagai sumber pangan atau mata pencaharian'}
  '^Hari$' {return 'berapa lama waktu yang dimaksud dan apakah mencapai 24 jam'}
  '^Waktu Tindak Pidana$' {return 'kapan perbuatan yang dapat dipidana dilakukan'}
  '^Tempat Tindak Pidana$' {return 'di mana perbuatan yang dapat dipidana dilakukan'}
  '^Tindakan perbaikan akibat Tindak Pidana$' {return 'kerusakan yang terjadi akibat tindak pidana dan hal yang perlu dipulihkan'}
  '^Tindak Pidana$' {return 'apakah peristiwa berupa tindak pidana selesai, permufakatan, persiapan, percobaan, atau pembantuan, serta pengecualian yang mungkin berlaku'}
  '^Setiap Orang$' {return 'apakah pihak yang dimaksud orang perseorangan atau Korporasi'}
  '^Barang$' {return 'wujud dan sifat benda, termasuk apakah bergerak atau tidak, serta apakah berupa data, program, listrik, gas, atau uang giral'}
  '^Surat$' {return 'bentuk dokumen atau media tempat informasi ditulis atau disimpan'}
  '^Korban$' {return 'penderitaan fisik atau mental maupun kerugian ekonomi yang dialami, serta kaitannya dengan tindak pidana'}
  '^Anak$' {return 'usia pihak yang dimaksud saat perbuatan dilakukan dan apakah belum mencapai 18 tahun'}
  '^Orang Tua$' {return 'hubungan pihak tersebut dengan anak atau kedudukannya sebagai kepala keluarga'}
  '^Ayah$' {return 'apakah pihak tersebut menjalankan kekuasaan yang sama dengan Ayah'}
  '^Kekuasaan Ayah$' {return 'siapa yang menjalankan kekuasaan kepala keluarga dalam peristiwa tersebut'}
  '^Di Muka Umum$' {return 'apakah tempat atau media dapat dilihat, didatangi, diketahui, atau diakses publik'}
  '^Memanjat$' {return 'jalur masuk yang digunakan dan apakah jalur itu termasuk lubang, galian, selokan, atau parit yang disebut sumber'}
  '^Bangunan Listrik$' {return 'fungsi bangunan atau alat dan hubungannya dengan pembangkitan, penyaluran, perubahan, atau penyerahan tenaga listrik'}
  '^Komputer$' {return 'fungsi alat atau sistem untuk memproses data dan melakukan fungsi logika, aritmatika, atau penyimpanan'}
  '^Informasi Elektronik$' {return 'bentuk data elektronik yang dimaksud, seperti tulisan, suara, gambar, peta, foto, atau surat elektronik'}
  '^Kode Akses$' {return 'angka, huruf, simbol, atau kombinasinya yang dipakai sebagai kunci akses ke sistem atau media elektronik'}
  '^Kapal$' {return 'jenis kendaraan air dan tenaga atau cara yang menggerakkannya'}
  '^Penumpang$' {return 'apakah orang itu berada di Kapal atau Pesawat Udara dan bukan Nakhoda, kapten penerbang, atau awak'}
  '^Anak Buah Kapal$' {return 'apakah orang tersebut merupakan Awak Kapal selain Nakhoda'}
  '^Awak Kapal$' {return 'apakah orang tersebut bekerja atau dipekerjakan oleh pemilik atau operator Kapal dan tugasnya di kapal'}
  '^Nakhoda$' {return 'kedudukan orang tersebut sebagai Awak Kapal yang memimpin Kapal serta kewenangannya'}
  '^Pesawat Udara$' {return 'ciri alat yang dimaksud dan apakah alat itu terbang karena gaya angkat udara untuk penerbangan'}
  '^Dalam Penerbangan$' {return 'waktu pintu Pesawat Udara ditutup setelah penumpang naik dan dibuka untuk turun, termasuk jika ada pendaratan darurat'}
  '^Dalam Dinas Penerbangan$' {return 'waktu pesawat disiapkan dan lama waktu setelah pendaratan'}
  '^Malam$' {return 'waktu kejadian terhadap matahari terbenam dan matahari terbit'}
  '^Pejabat$' {return 'kewarganegaraan pihak, pemenuhan syarat jabatan, dan kedudukannya sebagai Pejabat'}
  '^Ruang$' {return 'ciri tempat atau terminal Komputer yang dimaksud dan apakah tempat itu terbuka untuk umum'}
  '^Pengusaha$' {return 'apakah pihak yang dimaksud menjalankan perusahaan atau usaha dagang'}
  '^Maksimum pidana untuk perbarengan Tindak Pidana sebagaimana dimaksud pada ayat \(1\)$' {return 'jumlah tindak pidana yang diperbarengkan dan ancaman pidana pokok masing-masing, khususnya ancaman yang paling berat'}
  default {return "ciri konkret dari $term yang perlu dibandingkan dengan rumusan definisi sumber"}
 }}
 if($s -match '(?i)^Dalam mengenakan tindakan pelatihan kerja, hakim wajib mempertimbangkan') {return 'manfaat pelatihan bagi terdakwa, kemampuan terdakwa, dan jenis pelatihan kerja yang dipertimbangkan hakim'}
 if($s -match '(?i)^Tindakan yang dapat dikenakan bagi Korporasi:') {return 'tindakan Korporasi yang dimaksud: pengambilalihan, pengawasan, atau pengampuan'}
 if($s -match '(?i)\bAnak\b') {$age=[regex]::Match($s,'(?i)(?:belum berumur|berumur|berusia|di bawah usia)\s+(\d+)\s*\(([^)]*)\)');if($age.Success){return "usia pihak yang dimaksud pada saat perbuatan, dan apakah melewati batas $($age.Groups[1].Value) ($($age.Groups[2].Value)) tahun yang disebut sumber"};return 'usia pihak yang dimaksud pada saat perbuatan atau tahapan hukum yang diatur, serta kedudukannya sebagai Anak'}
 if($s -match '(?i)tidak dipidana\s*,?\s*jika\s+(.+?)(?:[.;]|$)') {return "apakah perbuatan dilakukan dalam keadaan berikut: $($Matches[1].Trim())"}
 $def=[regex]::Match($s,$definitionPattern,'IgnoreCase')
 if($def.Success){$term=$def.Groups[1].Value.Trim();$body=$def.Groups[2].Value.Trim().TrimEnd('.');switch -Regex ($term){
  '^Korporasi$' {return 'bentuk badan hukum atau usaha, atau susunan orang dan/atau kekayaan yang dimaksud'}
  '^Harta Kekayaan$' {return 'apakah benda bergerak atau tidak bergerak, berwujud atau tidak berwujud, dan memiliki nilai ekonomi'}
  '^Masuk$' {return 'apakah tindakan berupa mengakses Komputer atau masuk ke dalam sistem Komputer'}
  '^Kapal Indonesia$' {return 'apakah Kapal terdaftar di Indonesia dan memiliki Surat tanda kebangsaan Kapal Indonesia'}
  '^Ternak$' {return 'jenis hewan dan apakah hewan itu dipelihara sebagai sumber pangan atau mata pencaharian'}
  '^Hari$' {return 'berapa lama waktu yang dimaksud dan apakah mencapai 24 jam'}
  '^Waktu Tindak Pidana$' {return 'kapan perbuatan yang dapat dipidana dilakukan'}
  '^Tempat Tindak Pidana$' {return 'di mana perbuatan yang dapat dipidana dilakukan'}
  '^Tindakan perbaikan akibat Tindak Pidana$' {return 'kerusakan yang terjadi akibat tindak pidana dan hal yang perlu dipulihkan'}
  '^Tindak Pidana$' {return 'apakah peristiwa berupa tindak pidana selesai, permufakatan, persiapan, percobaan, atau pembantuan, serta pengecualian yang mungkin berlaku'}
  '^Setiap Orang$' {return 'apakah pihak yang dimaksud orang perseorangan atau Korporasi'}
  '^Barang$' {return 'wujud dan sifat benda, termasuk apakah bergerak atau tidak, serta apakah berupa data, program, listrik, gas, atau uang giral'}
  '^Surat$' {return 'bentuk dokumen atau media tempat informasi ditulis atau disimpan'}
  '^Korban$' {return 'penderitaan fisik atau mental maupun kerugian ekonomi yang dialami, serta kaitannya dengan tindak pidana'}
  '^Anak$' {return 'usia pihak yang dimaksud saat perbuatan dilakukan dan apakah belum mencapai 18 tahun'}
  '^Orang Tua$' {return 'hubungan pihak tersebut dengan anak atau kedudukannya sebagai kepala keluarga'}
  '^Ayah$' {return 'apakah pihak tersebut menjalankan kekuasaan yang sama dengan Ayah'}
  '^Kekuasaan Ayah$' {return 'siapa yang menjalankan kekuasaan kepala keluarga dalam peristiwa tersebut'}
  '^Di Muka Umum$' {return 'apakah tempat atau media dapat dilihat, didatangi, diketahui, atau diakses publik'}
  '^Memanjat$' {return 'jalur masuk yang digunakan dan apakah jalur itu termasuk lubang, galian, selokan, atau parit yang disebut sumber'}
  '^Bangunan Listrik$' {return 'fungsi bangunan atau alat dan hubungannya dengan pembangkitan, penyaluran, perubahan, atau penyerahan tenaga listrik'}
  '^Komputer$' {return 'fungsi alat atau sistem untuk memproses data dan melakukan fungsi logika, aritmatika, atau penyimpanan'}
  '^Informasi Elektronik$' {return 'bentuk data elektronik yang dimaksud, seperti tulisan, suara, gambar, peta, foto, atau surat elektronik'}
  '^Kode Akses$' {return 'angka, huruf, simbol, atau kombinasinya yang dipakai sebagai kunci akses ke sistem atau media elektronik'}
  '^Kapal$' {return 'jenis kendaraan air dan tenaga atau cara yang menggerakkannya'}
  '^Penumpang$' {return 'apakah orang itu berada di Kapal atau Pesawat Udara dan bukan Nakhoda, kapten penerbang, atau awak'}
  '^Anak Buah Kapal$' {return 'apakah orang tersebut merupakan Awak Kapal selain Nakhoda'}
  '^Awak Kapal$' {return 'apakah orang tersebut bekerja atau dipekerjakan oleh pemilik atau operator Kapal dan tugasnya di kapal'}
  '^Nakhoda$' {return 'kedudukan orang tersebut sebagai Awak Kapal yang memimpin Kapal serta kewenangannya'}
  '^Pesawat Udara$' {return 'ciri alat yang dimaksud dan apakah alat itu terbang karena gaya angkat udara untuk penerbangan'}
  '^Dalam Penerbangan$' {return 'waktu pintu Pesawat Udara ditutup setelah penumpang naik dan dibuka untuk turun, termasuk jika ada pendaratan darurat'}
  '^Dalam Dinas Penerbangan$' {return 'waktu pesawat disiapkan dan lama waktu setelah pendaratan'}
  '^Malam$' {return 'waktu kejadian terhadap matahari terbenam dan matahari terbit'}
  default {return "ciri konkret dari $term yang perlu dibandingkan dengan rumusan definisi sumber"}
 }}
 if($s -match '(?i)^Tidak ada satu perbuatan pun.*telah ada sebelum perbuatan dilakukan') {return 'apakah ketentuan pidana yang relevan sudah ada sebelum perbuatan itu dilakukan'}
 if($s -match '(?i)^Tenggang waktu masa percobaan.*dimulai') {return 'tanggal putusan memperoleh kekuatan hukum tetap dan hari pertama penghitungan masa percobaan'}
 if($s -match '(?i)wajib diupayakan diversi') {return 'usia Anak, ancaman pidana untuk perbuatannya, dan apakah perbuatan itu merupakan pengulangan'}
 if($s -match '(?i)^Pidana untuk pembantuan') {return 'ketentuan tindak pidana yang dibantu dan ancaman maksimum pidana pokoknya'}
 if($s -match '(?i)waktu tindak pidana merupakan saat') {return 'kapan perbuatan yang dimaksud benar-benar dilakukan'}
 if($s -match '(?i)tempat tindak pidana merupakan tempat') {return 'di mana perbuatan yang dimaksud benar-benar terjadi'}
 if($s -match '(?i)^Tindakan perbaikan akibat Tindak Pidana adalah') {return 'kerusakan yang terjadi, hubungannya dengan tindak pidana, dan hal yang perlu dipulihkan'}
 if($s -match '(?i)^Permufakatan jahat melakukan Tindak Pidana dipidana jika ditentukan secara tegas') {return 'apakah Undang-Undang secara tegas menentukan pemidanaan untuk permufakatan yang dimaksud'}
 if($s -match '(?i)^Tindakan penuntutan Tindak Pidana menghentikan tenggang waktu') {return 'apakah tindakan penuntutan telah dilakukan dan kapan tindakan tersebut berlangsung'}
 if($s -match '(?i)^Permufakatan jahat melakukan Tindak Pidana tidak dipidana, jika pelaku:') {return 'apakah pelaku menarik diri dari kesepakatan atau melakukan tindakan untuk mencegah tindak pidana'}
 if($s -match '(?i)^Tindak Pidana adalah termasuk juga') {return 'apakah perbuatan yang ditanyakan berupa permufakatan, persiapan, percobaan, atau pembantuan dan apakah Undang-Undang menentukan pengecualian'}
 if($s -match '(?i)^Setiap Orang adalah orang perseorangan') {return 'apakah pihak yang dimaksud merupakan orang perseorangan atau Korporasi'}
 if($s -match '(?i)^Barang adalah benda berwujud') {return 'sifat benda yang ditanyakan, termasuk wujud, sifat bergerak, dan kategori lain dalam definisi sumber'}
 if($s -match '(?i)^Surat adalah dokumen') {return 'bentuk dokumen dan apakah informasi ditulis, disimpan, atau dapat dilihat dalam media yang disebut sumber'}
 if($s -match '(?i)^Korban adalah orang yang mengalami') {return 'apakah penderitaan atau kerugian yang dialami disebabkan oleh tindak pidana'}
 if($s -match '(?i)^Orang Tua adalah termasuk juga kepala keluarga') {return 'hubungan pihak yang dimaksud dengan anak atau kedudukannya sebagai kepala keluarga'}
 if($s -match '(?i)^Ayah adalah termasuk juga orang') {return 'apakah pihak yang dimaksud menjalankan kekuasaan yang sama dengan Ayah'}
 if($s -match '(?i)^Kekuasaan Ayah adalah termasuk juga kekuasaan kepala keluarga') {return 'siapa yang menjalankan kekuasaan kepala keluarga dalam keadaan yang ditanyakan'}
 if($s -match '(?i)harus bersifat melawan hukum atau bertentangan dengan hukum yang hidup') {return 'fakta mengenai sifat melawan hukum perbuatan dan hukum yang hidup yang relevan menurut sumber'}
 if($s -match '(?i)bertentangan dengan hukum yang hidup dalam masyarakat') {return 'apakah hukum yang hidup dalam masyarakat yang dirujuk memang berlaku pada tempat dan keadaan tersebut'}
 if($s -match '(?i)terdakwa dan masyarakat') {return 'keadaan pribadi terdakwa dan kepentingan yang disebut dalam ketentuan'}
 if($s -match '(?i)tidak menghapuskan kewajiban pelaksanaan tindakan') {return 'apakah tindakan yang dijatuhkan sudah dilaksanakan selain pidana penjara pengganti'}
 if($s -match '(?i)keadaan pribadi terdakwa.*demi kepentingan terdakwa dan masyarakat') {return 'keadaan pribadi terdakwa dan bagaimana tindakan yang dipertimbangkan berhubungan dengan kepentingan terdakwa serta masyarakat'}
 if($s -match '(?i)Tindakan penyerahan terdakwa.*dikenakan demi kepentingan') {return 'siapa pihak atau lembaga yang menjadi tujuan penyerahan dan keadaan yang mendasarinya'}
 if($s -match '(?i)Pidana denda untuk Korporasi.*kecuali ditentukan lain') {return 'apakah ada Undang-Undang lain yang menentukan aturan berbeda untuk denda Korporasi'}
 if($s -match '(?i)Tindakan yang dapat dikenakan bagi Korporasi:') {return 'tindakan mana dalam daftar sumber yang menjadi pokok pertanyaan'}
 if($s -match '(?i)memenuhi lebih dari 1.*ketentuan pidana.*ancaman pidana yang sama') {return 'berapa ketentuan pidana yang relevan dan apakah ancaman pidananya sama atau berbeda'}
 if($s -match '(?i)perbarengan beberapa Tindak Pidana.*berdiri sendiri') {return 'jumlah tindak pidana yang dimaksud, hubungan antarperbuatan, dan jenis ancaman pidananya'}
 if($s -match '(?i)lamanya pidana pengganti bagi pidana perampasan Barang') {return 'jenis barang yang dirampas dan aturan pidana pengganti yang dirujuk oleh sumber'}
 if($s -match '(?i)Kewenangan penuntutan terhadap Korporasi tidak gugur jika terjadi:') {return 'peristiwa yang terjadi pada Korporasi, seperti perubahan bentuk, penggabungan, atau pembubaran'}
 if($s -match '(?i)tidak dapat dituntut untuk kedua kalinya.*putusan pengadilan.*kekuatan hukum tetap') {return 'apakah perkara dan perbuatan yang dimaksud sama serta apakah telah ada putusan berkekuatan hukum tetap'}
 if($s -match '(?i)putusan.*pengadilan luar negeri.*tidak boleh diadakan penuntutan') {return 'jenis putusan luar negeri dan apakah pidana yang dijatuhkan telah dijalani, diampuni, atau kedaluwarsa'}
 if($s -match '(?i)penuntutan dihentikan.*sengketa hukum.*mendapatkan putusan') {return 'apakah sengketa hukum yang mendasari penghentian sementara sudah diputus'}
 if($s -match '(?i)Kewenangan pelaksanaan pidana dinyatakan gugur, jika:') {return 'keadaan yang menjadi alasan berakhirnya kewenangan pelaksanaan pidana menurut daftar sumber'}
 if($s -match '(?i)terpidana meninggal dunia.*Barang tertentu.*telah disita') {return 'apakah barang atau tagihan tertentu telah disita sebelum terpidana meninggal dunia'}
 if($s -match '(?i)Tenggang waktu kedaluwarsa pelaksanaan pidana harus melebihi lama pidana') {return 'lama pidana yang dijatuhkan dan apakah pidananya penjara seumur hidup'}
 if($s -match '(?i)Percobaan melakukan Tindak Pidana terjadi jika niat pelaku') {return 'niat yang tampak, permulaan pelaksanaan, hasil yang terjadi, dan alasan pelaksanaan tidak selesai'}
 if($s -match '(?i)Percobaan melakukan Tindak Pidana yang hanya diancam dengan pidana denda') {return 'ancaman pidana untuk tindak pidana yang dimaksud dan kategori dendanya'}
 if($s -match '(?i)Barang yang digunakan untuk melakukan atau yang berhubungan dengan Tindak Pidana') {return 'hubungan barang yang dimaksud dengan tindak pidana yang dirujuk oleh sumber'}
 if($s -match '(?i)tidak berlaku bagi anggota Tentara Nasional Indonesia dan Kepolisian.*persetujuan Pemerintah') {return 'status pihak yang dimaksud dan apakah persetujuan Pemerintah Indonesia telah diberikan'}
 if($s -match '(?i)Hukum yang hidup dalam masyarakat.*berlaku dalam tempat hukum itu hidup') {return 'tempat hukum yang hidup itu berlaku dan apakah syarat batasan dalam sumber terpenuhi'}
 if($s -match '(?i)menyatakan dirinya mempunyai kekuatan gaib') {return 'pernyataan atau layanan yang diberikan dan apakah ada tujuan mencari keuntungan atau menjadikannya kebiasaan'}
 if($s -match '(?i)mendengarkan, merekam, membelokkan.*Informasi Elektronik') {return 'jenis informasi yang ditangani, apakah bersifat publik, dan tindakan yang dilaporkan'}
 if($s -match '(?i)keluarga sedarah dalam garis lurus.*pengaduan dilakukan oleh keluarga sedarah') {return 'apakah pasangan atau keluarga dalam garis lurus ada, dan hubungan keluarga pihak yang mengadu'}
 if($s -match '(?i)Pengaduan dilakukan dengan cara menyampaikan pemberitahuan dan permohonan') {return 'apakah pemberitahuan dan permohonan untuk dituntut sudah disampaikan'}
 if($s -match '(?i)dimintai pertanggungjawaban.*dengan sengaja atau karena kealpaan') {return 'fakta yang menunjukkan kesengajaan atau kealpaan dalam perbuatan yang ditanyakan'}
 if($s -match '(?i)disabilitas mental.*keadaan kekambuhan akut.*penilaian dokter') {return 'keadaan yang disebut sumber pada waktu perbuatan dan hasil penilaian yang dipersyaratkan'}
 if($s -match '(?i)hukum yang hidup dalam masyarakat|wilayah Negara Kesatuan Republik Indonesia') {return 'lokasi perbuatan dan dasar cakupan wilayah yang dirujuk dalam sumber'}
 if($s -match '(?i)termasuk relawan yang kompeten.*ditugaskan oleh Pejabat') {return 'kompetensi relawan dan penugasan resmi yang diterimanya'}
 if($s -match '(?i)Pembuktian kebenaran tuduhan.*hakim memandang perlu') {return 'apakah salah satu keadaan yang membolehkan pembuktian kebenaran tuduhan terjadi'}
 if($s -match '(?i)penuntutan pidana terhadap yang dihina telah dimulai') {return 'apakah penuntutan atas perkara yang menjadi dasar tuduhan sudah dimulai dan bagaimana hasilnya'}
 if($s -match '(?i)penghinaan yang tidak bersifat pencemaran') {return 'isi, cara, dan keadaan penyampaian yang disebut dalam ketentuan'}
 if($s -match '(?i)memberi tempat untuk melakukan Tindak Pidana') {return 'peran pemberi tempat dan tindak pidana yang dilakukan di tempat tersebut'}
 if($s -match '(?i)hanya dapat dituntut atas pengaduan dari Korban') {return 'apakah pengaduan dari Korban yang disyaratkan sudah disampaikan'}
 if($s -match '(?i)alasan pembenar dan alasan pemaaf.*berhubungan langsung') {return 'alasan pembenar atau pemaaf yang diajukan dan hubungannya langsung dengan dakwaan Korporasi'}
 if($s -match '(?i)Pemegang konosemen.*perjanjian timbal balik') {return 'isi perjanjian timbal balik dan pihak penerima Barang yang tercantum'}
 if($s -match '(?i)neraca yang tidak benar') {return 'informasi dalam neraca yang diumumkan dan dasar untuk memeriksanya'}
 if($s -match '(?i)Pejabat sipil yang meminta bantuan.*untuk melawan') {return 'tujuan permintaan bantuan dan perintah atau tindakan resmi yang menjadi objeknya'}
 if($s -match '(?i)memaksa seseorang untuk mengaku atau memberi keterangan') {return 'tindakan yang dilakukan, kedudukan pihak yang melakukannya, dan keterangan yang diminta'}
 if($s -match '(?i)hakim wajib menegakkan hukum dan keadilan') {return 'perkara dan keadaan yang perlu dijelaskan agar pertanyaan tentang penerapan kewajiban hakim dapat dipahami'}
 if($s -match '(?i)bertujuan untuk memperoleh informasi atau pengakuan') {return 'tindakan, tujuan, pihak yang terlibat, serta keadaan yang disebut dalam sumber'}
 if($s -match '(?i)Ringannya perbuatan, keadaan pribadi pelaku') {return 'tingkat keseriusan perbuatan, keadaan pribadi, waktu kejadian, dan keadaan setelahnya'}
 if($s -match '(?i)Nakhoda Kapal Indonesia yang mengambil alih atau menarik Kapal') {return 'kepemilikan Kapal, kewenangan pihak terkait, dan tujuan pengambilalihan atau penarikan'}
 if($s -match '(?i)menghasut orang lain supaya melakukan pemberontakan') {return 'perkataan atau tindakan yang dilaporkan dan apakah dilakukan di atas Kapal Indonesia'}
 if($s -match '(?i)penyerangan di Kapal tidak terjadi') {return 'apakah penyerangan di Kapal benar-benar terjadi'}
 if($s -match '(?i)Dalam pemidanaan terhadap Korporasi wajib dipertimbangkan:') {return 'fakta tentang dampak, keterlibatan pengurus, lama atau frekuensi perbuatan, dan kerja sama Korporasi'}
 if($s -match '(?i)tidak dalam keadaan terpaksa dan tanpa sepengetahuan Nakhoda') {return 'apakah ada keadaan terpaksa dan apakah Nakhoda mengetahui perbuatan tersebut'}
 if($s -match '(?i)tidak memberi sesuatu yang wajib diberikan kepada Penumpang') {return 'apa yang wajib diberikan kepada Penumpang dan apakah hal itu telah diberikan'}
 if($s -match '(?i)membuang Barang muatan Kapalnya') {return 'apakah pembuangan dilakukan dalam keadaan terpaksa atau bertentangan dengan hukum yang berlaku'}
 if($s -match '(?i)pidana pokok secara alternatif.*tujuan pemidanaan') {return 'pilihan pidana pokok yang tersedia dan apakah pidana yang lebih ringan sesuai dengan tujuan pemidanaan'}
 if($s -match '(?i)memberikan tiket perjalanan Penumpang Kapal.*tidak sesuai') {return 'isi tiket yang diberikan dan ketentuan yang harus dipatuhinya'}
 if($s -match '(?i)menimbulkan bahaya bagi keamanan lalu lintas udara') {return 'apakah bahaya bagi keamanan lalu lintas udara terjadi sebagai akibat perbuatan'}
 if($s -match '(?i)perawatan di rumah sakit jiwa.*dilepaskan dari segala tuntutan hukum.*penilaian dokter') {return 'status putusan terhadap terdakwa dan hasil penilaian dokter jiwa tentang keadaan berbahaya'}
 if($s -match '(?i)perbuatan berlanjut.*ancaman pidana yang sama') {return 'apakah beberapa perbuatan saling berhubungan dan apakah ancaman pidananya sama'}
 if($s -match '(?i)Bab I sampai dengan Bab V Buku Kesatu berlaku juga') {return 'apakah perbuatan diatur dalam Undang-Undang lain dan apakah ada ketentuan pengecualian'}
 if($s -match '(?i)Orang Tua atau wali.*tidak ada') {return 'apakah Orang Tua atau wali tersedia, apakah mereka sendiri yang harus diadukan, dan siapa keluarga yang mengadu'}
 if($s -match '(?i)menggabungkan diri dalam organisasi yang bertujuan melakukan Tindak Pidana') {return 'keanggotaan atau peran yang dimaksud dan tujuan atau status organisasi menurut sumber'}
 if($s -match '(?i)komersialisasi dalam pelaksanaan transplantasi') {return 'apakah kegiatan yang dimaksud bersifat komersial dan tujuan tindakan menurut sumber'}
 if($s -match '(?i)melakukan pembelaan terpaksa yang melampaui batas') {return 'apakah ada serangan atau ancaman seketika yang melawan hukum dan keadaan keguncangan jiwa yang disebut sumber'}
 if($s -match '(?i)yang tidak bersifat pencemaran|menyebarluaskan hasil pembicaraan') {return 'isi perbuatan yang dilaporkan dan keadaan penyampaiannya sebagaimana dibatasi sumber'}
 if($s -match '(?i)tidak lagi merupakan Tindak Pidana menurut peraturan perundang-undangan') {return 'perubahan peraturan yang berlaku pada saat perbuatan dan akibat hukum perubahan tersebut terhadap peristiwa'}
 if($s -match '(?i)Pengaduan yang ditarik kembali tidak dapat diajukan lagi') {return 'apakah pengaduan pernah ditarik kembali dan kapan penarikan itu dilakukan'}
 if($s -match '(?i)tidak dipidana,? jika\s+(.+?)(?:;|$)') {return "apakah keadaan pengecualian berikut benar terjadi: $($Matches[1].Trim().TrimEnd('.'))"}
 if($s -match '(?i)tidak berlaku jika\s+(.+?)(?:;|$)') {return "apakah keadaan yang membuat ketentuan ini tidak berlaku terjadi: $($Matches[1].Trim().TrimEnd('.'))"}
 if($s -match '(?i)tidak dapat dipidana,? jika\s+(.+?)(?:;|$)') {return "apakah keadaan yang menjadi syarat pengecualian terjadi: $($Matches[1].Trim().TrimEnd('.'))"}
 if($s -match '(?i)harus ditentukan secara tegas dalam Undang-Undang') {return 'apakah Undang-Undang secara tegas menyebut tindak pidana atau persiapan yang ditanyakan'}
 if($s -match '(?i)hanya dapat dipidana semata-mata karena terjadinya suatu akibat') {return 'apakah akibat yang disebut terjadi dan hubungan akibat itu dengan perbuatan menurut sumber'}
 if($s -match '(?i)menyandang disabilitas mental.*kekambuhan akut') {return 'keadaan yang dialami pada waktu perbuatan dan hasil penilaian profesional yang disebut sumber'}
 if($s -match '(?i)Korporasi merupakan subjek Tindak Pidana') {return 'apakah pihak yang dimaksud memenuhi pengertian Korporasi dalam sumber'}
 if($s -match '(?i)Tindak Pidana oleh Korporasi merupakan Tindak Pidana yang dilakukan') {return 'hubungan pengurus atau pihak lain dengan tindakan Korporasi yang ditanyakan'}
 if($s -match '(?i)percobaan melakukan Tindak Pidana.*tidak dipidana') {return 'apakah perbuatan yang ditanyakan merupakan percobaan yang dikecualikan oleh sumber'}
 if($s -match '(?i)Pejabat adalah setiap warga negara Indonesia') {return 'kewarganegaraan, pemenuhan syarat jabatan, dan kedudukan pihak yang dimaksud'}
 if($s -match '(?i)Ruang adalah termasuk bentangan atau terminal Komputer') {return 'apakah tempat atau sistem yang dimaksud memenuhi ciri ruang dalam definisi sumber'}
 if($s -match '(?i)Pengusaha adalah orang yang menjalankan perusahaan') {return 'apakah pihak yang dimaksud menjalankan perusahaan atau usaha dagang'}
 if($s -match '(?i)^Di Muka Umum adalah') {return 'apakah tempat, ruang, atau media dalam peristiwa dapat dilihat, didatangi, atau diketahui umum'}
 if($s -match '(?i)^Memanjat adalah termasuk Masuk') {return 'cara masuk yang terjadi dan apakah memakai lubang atau jalur yang disebut definisi'}
 if($s -match '(?i)^Bangunan Listrik adalah') {return 'fungsi bangunan yang dimaksud menurut ciri dalam definisi sumber'}
 if($s -match '(?i)^Komputer adalah alat untuk memproses data') {return 'fungsi dan ciri perangkat yang dimaksud menurut definisi sumber'}
 if($s -match '(?i)^Informasi Elektronik adalah') {return 'bentuk data elektronik yang dimaksud dan ciri yang dicantumkan pada definisi'}
 if($s -match '(?i)^Kode Akses adalah') {return 'angka, huruf, simbol, atau kombinasi yang menjadi identitas untuk mengakses sistem'}
 if($s -match '(?i)^Kapal adalah kendaraan air') {return 'bentuk kendaraan air dan cara penggerakannya menurut definisi sumber'}
 if($s -match '(?i)^Awak Kapal adalah orang yang bekerja') {return 'pekerjaan pihak yang dimaksud dan hubungannya dengan pemilik atau operator Kapal'}
 if($s -match '(?i)^Nakhoda adalah salah seorang Awak Kapal') {return 'kedudukan pihak yang dimaksud sebagai pemimpin tertinggi di Kapal'}
 if($s -match '(?i)^Pesawat Udara adalah setiap mesin') {return 'ciri alat yang dimaksud dan bagaimana alat itu dapat terbang di atmosfer'}
 if($s -match '(?i)^Malam adalah waktu di antara') {return 'waktu peristiwa dan posisi waktunya terhadap matahari terbenam atau terbit'}
 if($s -match '(?i)^Dalam hal ditentukan oleh Undang-Undang.*dipidana semata-mata') {return 'apakah Undang-Undang secara tegas menetapkan pertanggungjawaban berdasarkan keadaan yang ditanyakan'}
 if($s -match '(?i)tidak dipidana.*jika.*dilakukan dengan tulisan atau gambar') {return 'cara penyampaian yang terjadi dan apakah syarat pengecualian yang disebut sumber terpenuhi'}
 if($s -match '(?i)tidak dipidana.*dipaksa oleh kekuatan') {return 'apakah paksaan atau keadaan darurat yang disebut dalam sumber terjadi'}
 if($s -match '(?i)Pemimpin atau pengatur pemberontakan sebagaimana dimaksud pada ayat') {return 'apakah pihak yang dimaksud memimpin atau mengatur perbuatan yang dirujuk pada ayat sebelumnya'}
 if($s -match '(?i)melakukan pemalsuan Surat terhadap:') {return 'keaslian Surat yang dimaksud dan apakah surat itu termasuk kategori yang tercantum dalam sumber'}
 if($s -match '(?i)perbuatan.*dilakukan dengan tulisan atau gambar yang disiarkan') {return 'bentuk tulisan atau gambar, serta apakah disiarkan, dipertunjukkan, atau ditempelkan di tempat umum'}
 if($s -match '(?i)memberi tempat untuk perampasan kemerdekaan') {return 'peran pihak yang memberi tempat dan apakah perampasan kemerdekaan dilakukan secara melawan hukum'}
 if($s -match '(?i)^Setiap perempuan yang melakukan aborsi') {return 'fakta yang diperlukan untuk mencocokkan peristiwa dengan rumusan pada ketentuan dan pasal terkait'}
 if($s -match '(?i)perbuatan sebagaimana dimaksud pada ayat \(1\).*huruf e disertai') {return 'apakah perbuatan pada huruf e dilakukan bersama cara yang tercantum pada huruf f atau huruf g'}
 if($s -match '(?i)menarik sebagian atau seluruh Barang miliknya.*hak gadai') {return 'hak yang melekat pada Barang, pihak yang memegang hak itu, tujuan penarikan, dan kerugian yang terjadi'}
 if($s -match '(?i)Pejabat atau orang lain yang bertindak dalam suatu kapasitas Pejabat resmi') {return 'kedudukan atau hubungan pihak dengan Pejabat resmi, tujuan tindakan, dan keadaan yang disyaratkan sumber'}
 if($s -match '(?i)Pejabat yang melampaui kewenangannya meminta orang memperlihatkan') {return 'batas kewenangan Pejabat, jenis dokumen atau informasi yang diminta, serta dasar permintaannya'}
 if($s -match '(?i)Pejabat suatu lembaga yang bertugas di bidang pengangkutan Surat atau Barang') {return 'kedudukan Pejabat, hak penerima atas kiriman, dan tindakan yang terjadi terhadap Surat atau Barang'}
 if($s -match '(?i)Barang dan/atau tagihan tersebut sudah tidak berada dalam kekuasaan terpidana') {return 'jenis Barang atau tagihan, apakah masih dalam kekuasaan terpidana, dan taksiran Pejabat yang berwenang'}
 if($s -match '(?i)Persiapan melakukan Tindak Pidana dipidana, jika ditentukan secara tegas') {return 'apakah Undang-Undang secara tegas menentukan pemidanaan atas persiapan yang ditanyakan'}
 if($s -match '(?i)memakai bendera negara|mengibarkan bendera negara yang rusak') {return 'cara bendera digunakan atau kondisinya, serta keadaan yang disebut pada butir sumber'}
 if($s -match '(?i)merusak, menghancurkan, membuat tidak dapat dipakai lagi') {return 'jenis Barang atau dokumen, fungsi pembuktiannya, dan apakah disimpan atau digunakan untuk kepentingan jabatan'}
 if($s -match '(?i)menyandang disabilitas mental dan/atau disabilitas intelektual') {return 'keadaan yang dialami pada waktu perbuatan dan fakta yang diperlukan untuk memahami ketentuan tersebut'}
 $def=[regex]::Match($s,$definitionPattern,'IgnoreCase')
 if($def.Success){return "apakah fakta kejadian sesuai dengan definisi $($def.Groups[1].Value.Trim()) dalam ketentuan ini"}
 if($s -match '(?i)\bdengan maksud\s+([^,.;]+)') {return "apa tujuan atau maksud dari perbuatan yang dilaporkan ($($Matches[1].Trim()))"}
 if($s -match '(?i)(?:diketahui|diketahuinya|mengetahui)\s+(?:bahwa\s+)?([^,.;]+)') {return "apakah pihak yang dimaksud mengetahui keadaan berikut: $($Matches[1].Trim())"}
 if($s -match '(?i)(?:\bmengakibatkan|\bmenyebabkan)\s+([^,.;]+)') {return "apakah akibat yang disebut sumber benar-benar terjadi dan berkaitan dengan perbuatan yang dilaporkan ($($Matches[1].Trim()))"}
 if($s -match '(?i)\btanpa\s+(?:izin|hak|persetujuan|wewenang)\b') {return 'apakah izin, hak, persetujuan, atau kewenangan yang disyaratkan memang tidak ada dalam keadaan tersebut'}
 if($s -match '(?i)\b(?:Anak|berusia|umur)\b') {$age=[regex]::Match($s,'(?i)(?:belum berumur|berumur|berusia|di bawah usia)\s+(\d+)\s*\(([^)]*)\)');if($age.Success){return "usia pihak yang dimaksud saat perbuatan dan apakah belum mencapai batas $($age.Groups[1].Value) tahun yang disebut sumber"};return 'usia pihak yang dimaksud pada saat perbuatan atau tahapan hukum yang diatur, serta kedudukannya sebagai Anak'}
 if($s -match '(?i)\bwajib mempertimbangkan\s*:') {return "fakta tentang faktor yang disebut sumber, seperti $($topic.ToLowerInvariant())"}
 if($s -match '(?i)(?:terdiri atas|berupa)\s*:') {return "jenis atau keadaan mana yang dimaksud dalam peristiwa terkait $($topic.ToLowerInvariant())"}
 if($s -match '(?i)^\(1\) Pidana penjara dan pidana tutupan bagi terpidana yang sudah berada di dalam tahanan mulai berlaku') {return 'tanggal putusan memperoleh kekuatan hukum tetap dan apakah terpidana sudah berada dalam tahanan'}
 if($s -match '(?i)\b(?:dalam jangka waktu|sejak|sebelum|sesudah|setelah|pada saat)\b') {return 'tanggal atau waktu kejadian serta urutannya terhadap peristiwa pemicu yang disebut dalam kutipan'}
 return 'perbuatan, pihak, objek, kewenangan, dan keadaan khusus yang disebut dalam rumusan sumber'
}
function Fact-Question([string]$gap){
 $v=$gap.Trim();if($v -match '^(?i)(apakah|kapan|di mana|berapa|siapa|apa)\b'){$v=$v.Substring(0,1).ToUpperInvariant()+$v.Substring(1);return "${v}?"}
 return "Fakta apa yang perlu diketahui tentang ${v}?"
}
function Needs-Question($c,$loc,$topic,$gap,$variant){
 $stems=@(
  "Untuk menilai penerapan ${loc}, belum diketahui $gap. Fakta apa yang perlu dipastikan terlebih dahulu?",
  "Dalam peristiwa yang ditanyakan, belum jelas $gap. Informasi apa yang diperlukan untuk menilai ketentuan ${loc}?",
  "Sebelum menilai ${loc}, perlu dipastikan: $gap. Fakta apa yang belum tersedia?",
  "Sebelum menjelaskan penerapan ${loc}, perlu dipastikan $gap. Fakta apa yang masih belum tersedia?"
 )
 return $stems[$variant % $stems.Count]
}
$baseManifest=Get-Content "$srcDir/manifest.json" -Raw -Encoding utf8|ConvertFrom-Json
$sourceManifestHash=Hash "$srcDir/manifest.json"
$source=@{};foreach($c in (Rows 'data/rag/v2/chunks.jsonl')){$source[$c.chunk_id]=$c}
if((Hash 'data/rag/v2/chunks.jsonl') -ne $baseManifest.snapshot_chunks_sha256){throw 'Snapshot hash does not match candidate'}
$parts=@{};$records=@{};$p0=@{};$seen=@{}
foreach($split in 'train','validation','test_candidate'){
 $file="$split.jsonl";if((Hash "$srcDir/$file") -ne $baseManifest.files.$file.sha256){throw "Input checksum mismatch: $split"}
 $parts[$split]=@(Rows "$srcDir/$file");foreach($x in $parts[$split]){
  $q=$x.question.TrimEnd();$isP0=$q -match ':$|\byang$';$records[$x.id]=[pscustomobject]@{x=$x;split=$split;p0=$isP0}
  if(!$isP0){$seen[$q.ToLowerInvariant()]=1}
 }
}
$p0Rows=@($records.Values|Where-Object p0);if($p0Rows.Count -ne 331){throw "Expected exactly 331 P0, got $($p0Rows.Count)"}
$changes=[System.Collections.Generic.List[object]]::new();$examples=[System.Collections.Generic.List[object]]::new()
foreach($item in ($p0Rows|Sort-Object split,@{Expression={$_.x.id}})){
 $x=$item.x;$split=$item.split;$oldQ=$x.question;$target=$x.messages[-1].content|ConvertFrom-Json;$oldFacts=@($target.missing_facts)
 $evidence=@($x.evidence_ids|ForEach-Object {$source[$_]});if(!$evidence.Count -or @($evidence|Where-Object {$_ -eq $null}).Count){throw "P0 source unavailable: $($x.id)"}
 $c=$evidence[0];$loc=(@($evidence|ForEach-Object {Locator $_}|Sort-Object -Unique) -join ' dan ');$topic=Source-Topic $c.source_excerpt;$cat=$x.question_type
 if($cat -eq 'conceptual_explanation'){$newQ=Concept-Question $c $loc $topic}
 elseif($cat -eq 'plain_language'){$newQ=Plain-Question $c $loc}
 elseif($cat -eq 'incomplete_facts'){
  $gap=Missing-Gap $c $topic;$variant=[int]([regex]::Match($x.id,'\d+$').Value);$newQ=Needs-Question $c $loc $topic $gap $variant
  $target.missing_facts=@((Fact-Question $gap))
  $target.reason="Penerapan ketentuan ini bergantung pada fakta berikut: $gap. Tanpa keterangan itu, norma belum dapat diterapkan pada peristiwa yang ditanyakan."
  $x.messages[-1].content=$target|ConvertTo-Json -Compress -Depth 10
 }else{throw "Unexpected P0 category $cat ($($x.id))"}
 $newQ=Clean $newQ;$candidate=$newQ
 for($i=0;$i -lt 4 -and $seen.ContainsKey($candidate.ToLowerInvariant());$i++){
  if($cat -eq 'incomplete_facts'){$candidate=Needs-Question $c $loc $topic $gap ($variant+$i+1)}
  else{$candidate="Berdasarkan rumusan sumber pada $loc, $($newQ.Substring(0,1).ToLowerInvariant()+$newQ.Substring(1))"}
  $candidate=Clean $candidate
 }
 if(!$candidate -or $seen.ContainsKey($candidate.ToLowerInvariant())){throw "Could not create unique question $($x.id)"}
 $seen[$candidate.ToLowerInvariant()]=1
 if([regex]::Matches($x.messages[1].content,[regex]::Escape($oldQ)).Count -ne 1){throw "Question not unique in user message $($x.id)"}
 $x.question=$candidate;$x.messages[1].content=$x.messages[1].content.Replace($oldQ,$candidate)
 $normalizedSource=Clean $c.source_excerpt
 if($cat -eq 'conceptual_explanation' -and !$normalizedSource){throw "No source for concept $($x.id)"}
 if($cat -eq 'incomplete_facts' -and (!$target.missing_facts.Count -or !$target.missing_facts[0].ToLowerInvariant().Contains($gap.ToLowerInvariant()))){throw "Need-facts mismatch $($x.id): gap=[$gap], facts=[$($target.missing_facts -join '|')]"}
 $changes.Add([pscustomobject]@{id=$x.id;split=$split;category=$cat;method=if($cat -eq 'incomplete_facts'){'source_element_scenario'}else{'source_topic_question'};evidence_ids=@($evidence.chunk_id);source_locators=$loc;source_excerpts=@($evidence.source_excerpt);old_question=$oldQ;new_question=$candidate;old_missing_facts=$oldFacts;new_missing_facts=@($target.missing_facts);source_topic=$topic;missing_dimension=if($cat -eq 'incomplete_facts'){$gap}else{$null}})
 if($examples.Count -lt 12){$examples.Add([pscustomobject]@{id=$x.id;category=$cat;source=$c.source_excerpt;question=$candidate;target_summary=$target.summary;missing_facts=$target.missing_facts})}
}
foreach($split in 'train','validation','test_candidate'){
 foreach($x in $parts[$split]){
  if($x.question.TrimEnd() -match ':$|\byang$'){throw "P0 remains: $($x.id)"}
  if($records[$x.id].p0 -and $x.question.TrimEnd() -notmatch '[?]$'){throw "Question is not complete: $($x.id) [$($x.question)]"}
  if($records[$x.id].p0 -and $x.question.Length -gt 420){throw "Question length needs manual review: $($x.id)"}
  if(!$x.messages[1].content.Contains($x.question)){throw "User message and question mismatch: $($x.id)"}
  if($records[$x.id].p0 -and !$x.question.Contains('Pasal ')){throw "Rewritten question lacks source locator: $($x.id)"}
 }
}
if($PreviewOnly){$examples|ConvertTo-Json -Depth 6;return}
$encoding=[Text.UTF8Encoding]::new($false);$files=[ordered]@{}
foreach($split in 'train','validation','test_candidate'){
 $file="$split.jsonl";$path=Join-Path (Get-Location) "$outDir/$file"
 [IO.File]::WriteAllLines($path,[string[]]@($parts[$split]|ForEach-Object {ConvertTo-Json $_ -Compress -Depth 20}),$encoding)
 $files[$file]=@{sha256=(Hash $path);count=$parts[$split].Count;bytes=(Get-Item $path).Length}
}
$changePath=Join-Path (Get-Location) "$outDir/question_changes.jsonl"
[IO.File]::WriteAllLines($changePath,[string[]]@($changes|ForEach-Object {ConvertTo-Json $_ -Compress -Depth 10}),$encoding)
$changeHash=Hash $changePath
$manifest=[ordered]@{dataset_id='kuhp_sft_v3_p0_source_grounded_rewrite';status='draft_pending_semantic_review';training_ready=$false;count=2000;source_manifest_sha256=$sourceManifestHash;source_chunks_sha256=$baseManifest.snapshot_chunks_sha256;rewritten_p0=331;remaining_p0=0;question_only_rewrites=148;conceptual_question_rewrites=144;plain_language_question_rewrites=4;needs_facts_question_and_missing_facts_rewrites=183;pilot_targets_changed=0;token_validation=$false;runtime_validator_executed=$false;human_or_legal_review=$false;files=$files;change_ledger_sha256=$changeHash;notes=@('331 P0 questions rewritten from selected RAG evidence and article locators, with source-specific concepts and fact gaps.','The 183 needs_facts questions also received source-derived missing_facts and reason to align the question with the existing needs_facts label.','The other 148 P0 records are question-only rewrites: 144 conceptual and 4 plain-language questions.','All non-P0 questions and all other target fields are preserved.','This is a candidate iteration, not final/v3; no tokenizer, model, retrieval, runtime or project test was run.')}
[IO.File]::WriteAllText((Join-Path (Get-Location) "$outDir/manifest.json"),($manifest|ConvertTo-Json -Depth 10),$encoding)
$manifest|ConvertTo-Json -Depth 10 -Compress
