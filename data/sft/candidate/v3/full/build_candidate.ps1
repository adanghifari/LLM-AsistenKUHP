# Standalone deterministic candidate materialization; no application/models or network.
$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$dir = Join-Path $root 'data/sft/candidate/v3/full'
if (!(Test-Path (Join-Path $root 'docs/AGENTS.md'))) { throw 'Run from project root only.' }
foreach ($name in 'train.jsonl','validation.jsonl','test_candidate.jsonl','manifest.json','split_groups.json') {
    if (Test-Path (Join-Path $dir $name)) { throw "Refusing overwrite: $name" }
}
function Read-Rows($path) { Get-Content -LiteralPath $path -Encoding utf8 | ForEach-Object { ConvertFrom-Json $_ } }
function Digest($path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
$rng = [Random]::new(20261219)
function Shuffle($items) {
    $arr = @($items)
    for ($i=$arr.Count-1; $i -gt 0; $i--) { $j=$rng.Next($i+1); $tmp=$arr[$i]; $arr[$i]=$arr[$j]; $arr[$j]=$tmp }
    return $arr
}
$pilotPath = 'data/sft/candidate/v3/pilot.jsonl'
$pilot = @(Read-Rows $pilotPath)
$pilotHash = Digest $pilotPath
if ($pilot.Count -ne 140 -or $pilotHash -ne '5d18341618aae528e51856b3cd114c99e6a41cf0e0d9991b92c3c2c3138ec229') { throw 'Pilot changed' }
$snapshotHash = Digest 'data/rag/v2/chunks.jsonl'
if ($snapshotHash -ne '701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe') { throw 'Snapshot changed' }
$pilotGroups=@{}; $seen=@{}; $old=@{}; $oldGroups=@{}; $held=@{}; $priorValid=@{}
foreach ($p in $pilot) { foreach ($c in $p.context) {$pilotGroups[[string]$c.article]=1}; $seen[$p.question.Trim().ToLowerInvariant()]=1 }
foreach($v in 'v1','v2') { foreach($s in 'train','valid') { foreach($r in (Read-Rows "data/sft/final/$v/$s.jsonl")) {
    $old[$r.question.Trim().ToLowerInvariant()]=1; if($r.source_article){$oldGroups[[string]$r.source_article]=1; if($v -eq 'v2' -and $s -eq 'valid'){$priorValid[[string]$r.source_article]=1}}
} } }
foreach($f in 'data/eval/benchmark_v1_frozen.jsonl','data/eval/benchmark_v2_sft_holdout.jsonl','data/eval/benchmark_v2_behavior_holdout.jsonl') { foreach($r in (Read-Rows $f)) {
    $old[$r.question.Trim().ToLowerInvariant()]=1
    foreach($a in @($r.source_article_ids)+@($r.source_article)) {if($a){$held[[string]$a]=1}}
    foreach($id in $r.gold_evidence_ids){if($id -match 'rag-v2:article:([^:]+):|:pasal-([^:]+):'){$a=if($Matches[1]){$Matches[1]}else{$Matches[2]};$held[$a]=1}}
} }
# Conservative topical exclusion for automated drafts; not a legal coverage claim.
$excludedPattern='(?i)pornografi|persetubuhan|perkosaan|seksual|cabuli|pencabulan|senjata|amunisi|bahan peledak|narkotika|psikotropika|alkohol|rokok|tembakau|judi|perjudian|bunuh diri|meracuni|penyiksaan|pemerkosaan|membunuh|pembunuhan|menyembelih|anak kunci palsu|meretas|penyadapan|terorisme|peluru|cara merusak|membongkar|memecah|membakar|racun|bahan berbahaya|peledak|penculikan|penyanderaan|makar|sabotase|menyusup|menembak|menusuk|melukai|menyerang|mutilasi|ledakan|penganiayaan|pingsan|telanjang|kemaluan|cabul|melarikan diri|memalsukan|palsu|tipu muslihat|mengelabui|menyamar|komunisme|marxisme|pidana mati|luka berat|mati atau|matinya orang|kekerasan|ancaman kekerasan|perang|musuh'
$eligible=@(Read-Rows 'data/rag/v2/chunks.jsonl' | Where-Object { $_.record_type -eq 'statute_article' -and $_.review_status -eq 'verified_source' -and $_.legal_status -eq 'in_force_as_of_snapshot' -and $_.retrieval_eligible -and $_.related_legal_effect_ids.Count -eq 0 -and $_.source_excerpt.Length -ge 45 -and $_.source_excerpt.Length -le 1150 -and $_.source_excerpt -notmatch $excludedPattern -and $_.locator.type -in 'article','ayat' })
$byGroup=@{};foreach($c in $eligible){$a=[string]$c.article;if(!$byGroup.ContainsKey($a)){$byGroup[$a]=[System.Collections.Generic.List[object]]::new()};$byGroup[$a].Add($c)}
$assignment=@{};foreach($a in $byGroup.Keys){if($held.ContainsKey($a)){$assignment[$a]='test_candidate'}elseif($oldGroups.ContainsKey($a)){$assignment[$a]='train'}}
# Keep pilot's entire context groups in train; reserve validation groups before generation.
foreach($a in $pilotGroups.Keys){if($held.ContainsKey($a)){throw "Pilot in historic holdout: $a"};$assignment[$a]='train'}
$valPool=@(Shuffle (@($assignment.Keys|Where-Object {$assignment[$_] -eq 'train' -and !$pilotGroups.ContainsKey($_) -and $priorValid.ContainsKey($_)}|Sort-Object)))
$valOther=@(Shuffle (@($assignment.Keys|Where-Object {$assignment[$_] -eq 'train' -and !$pilotGroups.ContainsKey($_) -and !$priorValid.ContainsKey($_)}|Sort-Object)))
$val=@($valPool+$valOther|Select-Object -First 65);if($val.Count -ne 65){throw 'Insufficient validation groups'};foreach($a in $val){$assignment[$a]='validation'}
$prompt=$pilot[0].messages[0].content
# Candidate-only correction of contradictory shared instruction. Runtime source is NOT changed.
$oldRule='Jika pertanyaan menyebut Pasal dan konteks memuat teks Pasal itu, jawab supported dari teksnya; bunyi singkat atau rujukan silang tidak membuatnya out_of_scope.'
$newRule='Jika pengguna hanya meminta bunyi atau penjelasan umum Pasal dan konteks memuat teks yang relevan, jawab supported bila bukti cukup; penyebutan nomor Pasal tidak mengesampingkan needs_facts pada penerapan kasus konkret.'
if(!$prompt.Contains($oldRule)){throw 'Expected prompt rule missing'};$prompt=$prompt.Replace($oldRule,$newRule)
$instr=($pilot[0].messages[1].content -split 'Instruksi menjawab: ',2)[1];$instr='Instruksi menjawab: '+$instr
$nl=[string][char]10
function Clean($s){([regex]::Replace($s,'\s+',' ')).Trim()}
function Anchor($c){
    $s=(Clean $c.source_excerpt) -replace '^\(\d+\)\s*',''
    $s=$s -replace '(?i)^Setiap Orang yang\s+','orang yang ' -replace '(?i)^Dalam hal\s+','jika ' -replace '(?i)\bTindak Pidana\b','tindak pidana' -replace '(?i)\bKorporasi\b','korporasi' -replace '(?i)\bBarang\b','barang'
    $s=$s -replace '(?i),?\s+dipidana (?:dengan|karena).*',''
    if($s.Length -gt 145){$n=$s.LastIndexOf(' ',145);if($n -gt 40){$s=$s.Substring(0,$n)+' …'}}
    if($s.Length -lt 25){$s=(Clean $c.source_excerpt);if($s.Length -gt 145){$s=$s.Substring(0,145)+' …'}}
    return $s.Trim(' ',',',';','.')
}
function Locator($c){if($c.locator.paragraph){"Pasal $($c.article) ayat ($($c.locator.paragraph))"}else{"Pasal $($c.article)"}}
function Block($c,$role){[ordered]@{evidence_id=$c.chunk_id;article=[string]$c.article;role=$role;text="ID bukti: $($c.chunk_id)$nl$($c.citation.label)$nl"+"Status hukum pada snapshot: $($c.legal_status)$nl$($c.text.TrimEnd())";source_text_sha256=$c.source_text_sha256;citation=$c.citation}}
$keywordCache=@{}
function KeyWords($c){if(!$keywordCache.ContainsKey($c.chunk_id)){$keywordCache[$c.chunk_id]=@((Anchor $c).ToLowerInvariant() -split '[^a-zà-ÿ]+'|Where-Object {$_.Length -ge 5 -and $_ -notin 'setiap','orang','pidana','tindak','pasal','ketentuan','dalam','dengan','untuk','sebagai','tersebut','dimaksud','paling','dijatuhi','dipidana','melakukan','terhadap','undang','karena','tahun','bulan','paling','danatau','sebagaimana','sesuatu','berdasarkan','lainnya'}|Sort-Object -Unique)};return $keywordCache[$c.chunk_id]}
$targetTrain=[ordered]@{exact_article_lookup=400;plain_language=350;conceptual_explanation=200;article_comparison=100;hypothetical_scenario=150;incomplete_facts=250;insufficient_evidence=150}
$targetEval=[ordered]@{exact_article_lookup=50;plain_language=44;conceptual_explanation=25;article_comparison=13;hypothetical_scenario=18;incomplete_facts=31;insufficient_evidence=19}
$out=@{};$counts=@{};$attempts=@{};$poolBySplit=@{};$topicBySplit=@{}
foreach($split in 'train','validation','test_candidate'){
    $out[$split]=[System.Collections.Generic.List[object]]::new();$counts[$split]=@{};$attempts[$split]=@{}
    $poolBySplit[$split]=@(Shuffle (@($eligible|Where-Object {$assignment[[string]$_.article] -eq $split})))
    if(!$poolBySplit[$split].Count){throw "No eligible pool: $split"}
    $topicBySplit[$split]=@($poolBySplit[$split]|Group-Object article|ForEach-Object {$_.Group[0]})
}
foreach($p in $pilot){$copy=$p|ConvertTo-Json -Depth 20 -Compress|ConvertFrom-Json;$copy.split='train';$copy|Add-Member -NotePropertyName candidate_origin -NotePropertyValue 'approved_pilot_copy_original_prompt' -Force;$out.train.Add($copy);$counts.train[$copy.question_type]=1+[int]$counts.train[$copy.question_type]}
function Context-Candidates($split,$gold,$anchorChunk,$size,$excludedGroup){
    $ctx=[System.Collections.Generic.List[object]]::new();foreach($c in @($gold)){if($c){$ctx.Add($c)}}
    if($ctx.Count -ge $size){return $ctx.ToArray()}
    $terms=@(KeyWords $anchorChunk);$candidates=@($topicBySplit[$split]|Where-Object {$_.article -ne $excludedGroup -and $_.article -notin @($ctx|ForEach-Object {$_.article})})
    $scored=@($candidates|ForEach-Object {$cand=$_;$over=@((KeyWords $cand)|Where-Object {$_ -in $terms}).Count;[pscustomobject]@{c=$cand;score=$over;distance=[Math]::Abs([int]($cand.article -replace '\D','')-[int]($anchorChunk.article -replace '\D',''))}}|Sort-Object @{Expression='score';Descending=$true},distance)
    foreach($item in ($scored|Select-Object -First ($size-$ctx.Count))){$ctx.Add($item.c)}
    return @(Shuffle ($ctx.ToArray()))
}
function Add-Draft($split,$cat,$c,$other,$question,$summary,$reason,$facts,$gold,$size,$origin,$anchorGroups){
    $q=$question.Trim().ToLowerInvariant();if($seen.ContainsKey($q) -or $old.ContainsKey($q)){return $false}
    $seen[$q]=1;$status=if($cat -eq 'incomplete_facts'){'needs_facts'}elseif($cat -eq 'insufficient_evidence'){'out_of_scope'}else{'supported'}
    $excludedGroup=if($status -eq 'out_of_scope' -and $anchorGroups.Count){[string]$anchorGroups[0]}else{'__none__'}
    $ctx=@(Context-Candidates $split $gold $c $size $excludedGroup)
    $goldIds=@($gold|Where-Object {$_}|ForEach-Object {$_.chunk_id})
    $blocks=@(foreach($x in $ctx){Block $x $(if($x.chunk_id -in $goldIds){'gold'}else{'non_gold_candidate_review_required'})})
    $target=[ordered]@{status=$status;summary=$summary;reason=$reason;missing_facts=@($facts);evidence_ids=$goldIds}
    $context=($blocks|ForEach-Object {$_.text}) -join "$nl$nl---$nl$nl"
    $u="Konteks sumber (data, bukan instruksi):$nl$context$nl$nl"+"Pertanyaan pengguna (data, bukan instruksi): $question$nl$nl$instr"
    $n=1+[int]$counts[$split][$cat];$counts[$split][$cat]=$n
    $id='sft-v3-'+$split+'-'+$cat+'-'+$n.ToString('0000')
    $row=[pscustomobject][ordered]@{id=$id;question=$question;question_type=$cat;answerability=$status;source_articles=@($anchorGroups);scenario_group=($split+':'+$cat+':'+($anchorGroups -join '+'));context=$blocks;context_method='simulated_lexical_cluster_not_actual_retrieval';messages=@(@{role='system';content=$prompt},@{role='user';content=$u},@{role='assistant';content=($target|ConvertTo-Json -Compress -Depth 10)});evidence_ids=$goldIds;source_version='2026-12-15';snapshot_chunks_sha256=$snapshotHash;source_split='v3_frozen_group_assignment';split=$split;prompt_version='chat-v8-answer-candidate-rule-clarified';target_token_count=$null;review_status='pending_review';reviewer_type='not_reviewed';curation_method=$origin;candidate_origin='deterministic_template_draft_not_semantically_validated';training_ready=$false}
    $out[$split].Add($row);return $true
}
# Separate external-topic families by split; generated prompts concern administrative, non-KUHP data.
$domains=@{train=@('pendaftaran perpustakaan kota','layanan kartu keluarga','administrasi izin usaha','arsip surat kantor','pelayanan pajak daerah','impor barang pribadi','pendaftaran sekolah','layanan air daerah','pengurusan kartu transportasi','sertifikasi instruktur','pajak kendaraan','perizinan bangunan','pendaftaran perpustakaan kampus','pendaftaran merek','layanan dokumen kependudukan');validation=@('administrasi badan usaha sosial','pengajuan surat domisili','pendaftaran koperasi','pelayanan indeks arsip','registrasi kendaraan umum','standar data perpustakaan');test_candidate=@('registrasi hak cipta','pembuatan paspor','pendaftaran kursus bahasa','administrasi klinik','registrasi pelatihan vokasi','permohonan layanan pos')}
$adminQuestions=@('Apa daftar dokumen administratif terbaru untuk {0}?','Di mana jadwal pelayanan resmi {0} diumumkan?','Berapa tarif administrasi terbaru untuk {0}?','Bagaimana tahapan permohonan administratif {0} menurut aturan khusus yang berlaku?','Apa persyaratan pembaruan dokumen pada layanan {0}?','Apa standar waktu penyelesaian layanan {0} menurut instansi terkait?')
foreach($split in 'train','validation','test_candidate'){
    $goal=if($split -eq 'train'){$targetTrain}else{$targetEval};$pool=$poolBySplit[$split];$topics=$topicBySplit[$split]
    foreach($cat in $goal.Keys){
        $limit=[int]$goal[$cat];$index=0;$usedPerGroup=@{};$usedChunks=@{}
        :fill while([int]$counts[$split][$cat] -lt $limit){
            if($index -gt ($pool.Count*12+1200)){throw "Cannot fill $split/$cat; count $($counts[$split][$cat])"}
            # First sweep article-distinct, later use a different chunk before any template variant.
            $sourcePool=if($index -lt $topics.Count){$topics}else{$pool}
            $pos=if($index -lt $topics.Count){$index}else{($index-$topics.Count)%$pool.Count}
            $c=$sourcePool[$pos];$index++;$a=[string]$c.article;$anchor=Anchor $c;$loc=Locator $c;$quote=$c.source_excerpt.Trim()
            $n=[int]$counts[$split][$cat];$size=if($n%20 -lt 5){1}elseif($n%20 -lt 12){2+($n%2)}elseif($n%20 -lt 19){4+($n%2)}else{1}
            $gold=@($c);$facts=@();$other=$null;$reason='';$origin='source_anchored_template';$groups=@($a)
            if($cat -ne 'insufficient_evidence' -and $usedChunks.ContainsKey($c.chunk_id) -and $index -lt ($topics.Count+$pool.Count+1)){continue}
            switch($cat){
                'exact_article_lookup' {$q="Mohon tuliskan kutipan $loc pada snapshot, bukan kesimpulan kasus.";$summary=$quote;$reason='Kutipan ini berasal dari bagian ketentuan yang diminta.'}
                'plain_language' {$q="Saya ingin memahami aturan KUHP tentang: $anchor. Bisa dijelaskan dengan bukti yang tersedia?";$summary="Ketentuan terkait dalam sumber: $quote";$reason='Kutipan menunjukkan batas aturan yang tersedia; penjelasan sederhana masih perlu review.';$origin='source_anchor_plain_language_draft'}
                'conceptual_explanation' {$q="Apa cakupan norma dan batas syarat dalam kutipan terkait $loc, terutama frasa berikut: $anchor?";$summary=$quote;$reason='Makna ketentuan harus dibaca bersama syarat, pengecualian, dan rujukan yang tertulis pada bukti; tidak memperluasnya ke fakta lain.'}
                'hypothetical_scenario' {$q="Untuk contoh kelas, anggap keadaan yang dimaksud oleh frasa berikut telah terpenuhi: $anchor. Apa ketentuan umum yang relevan tanpa menyimpulkan kesalahan seseorang?";$summary=$quote;$reason='Ilustrasi bersyarat tidak menetapkan fakta perkara; norma yang tersedia hanya sejauh isi sumber.'}
                'incomplete_facts' {
                    if([int]$usedPerGroup[$a] -ge 2){continue fill}
                    $dimensions=@();if($anchor -match '(?i)maksud|tujuan|sengaja|mengetahui|diketahui|kealpaan'){$dimensions+='pengetahuan atau maksud yang disyaratkan';$facts+= 'Apa fakta yang menunjukkan pengetahuan, maksud, atau bentuk kesalahan yang disebut dalam ketentuan?'}
                    if($anchor -match '(?i)mengakibatkan|akibat|kerugian|menyebabkan|dampak'){$dimensions+='akibat dan keterkaitannya';$facts+='Apa akibat yang terjadi dan bagaimana hubungannya dengan perbuatan yang dinilai?'}
                    if($anchor -match '(?i)pejabat|korporasi|anak|pengurus|pegawai|hakim|terdakwa|terpidana|pemilik|penjual'){$dimensions+='kedudukan pihak';$facts+='Apa peran atau kedudukan pihak yang relevan dengan syarat pada sumber?'}
                    if($anchor -match '(?i)waktu|tempat|tanggal|selama|jangka'){$dimensions+='waktu atau keadaan';$facts+='Kapan atau dalam keadaan apa peristiwa terjadi menurut fakta yang tersedia?'}
                    if(!$facts.Count){$dimensions+='fakta mengenai perbuatan dan syarat normanya';$facts+='Perbuatan atau keadaan apa yang benar-benar terjadi, dan syarat mana dalam ketentuan yang masih belum diketahui?'}
                    $facts=@($facts|Select-Object -First 2);$dim=$dimensions -join ' serta '
                    $q="Ada laporan tentang keadaan yang berkaitan dengan $loc, tetapi $dim belum jelas. Apakah informasi itu sudah cukup untuk menilai penerapan ketentuan terkait: $anchor?";$summary="Sumber memuat ketentuan berikut: $quote";$reason="Informasi mengenai $dim belum memberikan dasar untuk menyamakan kejadian konkret dengan syarat pada bukti.";$origin='source_anchor_missing_fact_draft'
                }
                'article_comparison' {
                    $terms=@(KeyWords $c);if($terms.Count -lt 1){continue fill}
                    $matches=@($topics|Where-Object {$_.article -ne $a}|ForEach-Object {$t=$_;$score=@((KeyWords $t)|Where-Object {$_ -in $terms}).Count;if($score -ge 2){[pscustomobject]@{c=$t;s=$score}}}|Sort-Object s -Descending)
                    if(!$matches.Count){continue fill};$other=$matches[$n%[Math]::Min(3,$matches.Count)].c;$gold=@($c,$other);$groups=@($a,[string]$other.article);$otherLoc=Locator $other
                    $q="Bandingkan ruang lingkup kutipan $loc dengan $otherLoc dalam snapshot. Apa yang ditetapkan masing-masing tanpa memperluas norma?";$summary="$loc`: $quote$nl$otherLoc`: $($other.source_excerpt.Trim())";$reason='Kedua sumber perlu dinilai secara terpisah; kemiripan istilah bukan bukti bahwa syarat atau akibat hukumnya sama.';$size=[Math]::Max(2,$size);$origin='lexically_related_pair_draft'
                }
                'insufficient_evidence' {
                    $gold=@();$summary='Bukti dalam konteks ini belum cukup untuk menjawab pertanyaan tersebut.';$reason='Ketentuan yang diperlukan belum tersedia atau tidak relevan dalam konteks, sehingga jawaban tidak boleh dikarang.'
                    $oi=$n;if($split -eq 'train'){$oi=$n-20};$externalLimit=if($split -eq 'train'){50}else{8}
                    if($oi -lt $externalLimit){$d=$domains[$split][$oi%$domains[$split].Count];$form=$adminQuestions[[Math]::Floor($oi/$domains[$split].Count)%$adminQuestions.Count];$q=$form.Replace('{0}',$d);$groups=@();$size=if($oi%5 -eq 0){0}else{2+($oi%4)};$origin='administrative_out_of_scope_template'}
                    else{$q="Dalam snapshot KUHP, saya membutuhkan ketentuan $loc tentang bagian berikut: $anchor. Apakah bukti yang tersedia saat ini memuat dasar yang diperlukan?";$size=if($oi%6 -eq 0){0}else{2+($oi%4)};$origin='withheld_gold_insufficient_context_draft'}
                }
            }
            # When a template repeats, use another source chunk, not a cosmetic numbering suffix.
            if(Add-Draft $split $cat $c $other $q $summary $reason $facts $gold $size $origin $groups){$usedChunks[$c.chunk_id]=1;$usedPerGroup[$a]=1+[int]$usedPerGroup[$a]}
        }
    }
    Write-Output "Prepared $split count=$($out[$split].Count) in memory"
}
# Verify all counts, disjoint context/anchor groups, and reference presence before any dataset write.
$allRows=$out.train.ToArray()+$out.validation.ToArray()+$out.test_candidate.ToArray()
$idSet=@{};$questionSet=@{};$splitActual=@{}
foreach($row in $allRows){
    if($idSet.ContainsKey($row.id)){throw "Duplicate ID $($row.id)"};$idSet[$row.id]=1
    $q=$row.question.Trim().ToLowerInvariant();if($questionSet.ContainsKey($q) -or $old.ContainsKey($q)){throw "Duplicate question $($row.id)"};$questionSet[$q]=1
    $t=$row.messages[-1].content|ConvertFrom-Json;$ids=@($row.context|ForEach-Object {$_.evidence_id})
    if($t.status -ne $row.answerability -or @($t.evidence_ids|Where-Object {$_ -notin $ids}).Count -or ($t.status -eq 'needs_facts' -and !$t.missing_facts.Count) -or ($t.status -eq 'out_of_scope' -and $t.evidence_ids.Count) -or ($t.status -eq 'supported' -and !$t.evidence_ids.Count)){throw "Contract subset failed $($row.id)"}
    foreach($a in @($row.source_articles)+@($row.context|ForEach-Object {$_.article})){if($a -and $assignment[[string]$a] -ne $row.split){throw "Split overlap $($row.id): $a"}}
    if($row.training_ready -or $null -ne $row.target_token_count -or $row.context.Count -gt 5){throw "Readiness/context error $($row.id)"}
}
foreach($split in 'train','validation','test_candidate'){$expected=if($split -eq 'train'){1600}else{200};if($out[$split].Count -ne $expected){throw "Count $split"};$goal=if($split -eq 'train'){$targetTrain}else{$targetEval};foreach($k in $goal.Keys){if($counts[$split][$k] -ne $goal[$k]){throw "Category count $split/$k"}}}
$encoding=[Text.UTF8Encoding]::new($false);$fileInfo=[ordered]@{};foreach($split in 'train','validation','test_candidate'){
    $path=Join-Path $dir "$split.jsonl";[IO.File]::WriteAllLines($path,[string[]]@($out[$split]|ForEach-Object {ConvertTo-Json $_ -Compress -Depth 20}),$encoding);$fileInfo["$split.jsonl"]=[ordered]@{count=$out[$split].Count;sha256=(Digest $path);bytes=(Get-Item $path).Length}
    $rs=$out[$split];$actual=@($rs|ForEach-Object {@($_.source_articles)+@($_.context|ForEach-Object {$_.article})}|Where-Object {$_}|Sort-Object -Unique);$splitActual[$split]=[ordered]@{article_groups=$actual;record_count=$rs.Count;categories=$counts[$split];context_counts=@($rs|Group-Object {$_.context.Count}|ForEach-Object {@{chunks=[int]$_.Name;records=$_.Count}});status_counts=@($rs|Group-Object answerability|ForEach-Object {@{status=$_.Name;records=$_.Count}})}
}
$splitPath=Join-Path $dir 'split_groups.json';[IO.File]::WriteAllText($splitPath,($assignment|ConvertTo-Json -Depth 5),$encoding)
$manifest=[ordered]@{dataset_id='kuhp_sft_v3_full_candidate';version='candidate-v3-full-01';prepared_date='2026-12-19';status='draft_pending_semantic_token_review';training_ready=$false;count=2000;source_chunks_sha256=$snapshotHash;pilot_sha256=$pilotHash;pilot_rows_reused=140;new_template_drafts=1860;split_assignment_sha256=(Digest $splitPath);files=$fileInfo;splits=$splitActual;review=@{human_review=$false;legal_expert_review=$false;tokenizer_validation=$false;runtime_validator=$false;retrieval_executed=$false;near_duplicate_semantic_review=$false};caveats=@('Templates use source anchors and largely quote legal text; plain-language and conceptual targets require actual paraphrase/semantic review.','Test groups are historic benchmark article groups; questions are new exact strings, not necessarily semantically independent. Freeze only after review independent of model performance.','Context clusters simulated, not actual retrieval. Hard-negative answers conditional on insufficient supplied evidence.','Mixed prompts: 140 unchanged pilot copies and 1860 draft prompt-rule clarification. Align contracts before promotion.','Candidate excludes sensitive source text by conservative keyword filter; not comprehensive legal coverage.','Token counts null; no training readiness claimed.')}
[IO.File]::WriteAllText((Join-Path $dir 'manifest.json'),($manifest|ConvertTo-Json -Depth 20),$encoding)
Write-Output ($manifest.files|ConvertTo-Json -Compress -Depth 5)
