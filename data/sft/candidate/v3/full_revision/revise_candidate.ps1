# Data-only transformation; original candidate and snapshot immutable. Run from repo root.
$ErrorActionPreference='Stop'; $root=(Get-Location).Path
$old='data/sft/candidate/v3/full';$dir='data/sft/candidate/v3/full_revision'
foreach($f in 'train.jsonl','validation.jsonl','test_candidate.jsonl','manifest.json','repairs.jsonl'){if(Test-Path "$dir/$f"){throw "Refusing overwrite $f"}}
function Rows($p){Get-Content -LiteralPath $p -Encoding utf8|ForEach-Object {ConvertFrom-Json $_}}
function Hash($p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
$man=Get-Content "$old/manifest.json" -Raw -Encoding utf8|ConvertFrom-Json
$assignment=Get-Content "$old/split_groups.json" -Raw -Encoding utf8|ConvertFrom-Json -AsHashtable
$snapshot=Hash 'data/rag/v2/chunks.jsonl';if($snapshot -ne $man.source_chunks_sha256){throw 'Snapshot mismatch'}
$source=@{};foreach($x in (Rows 'data/rag/v2/chunks.jsonl')){$source[$x.chunk_id]=$x}
$pattern=[regex]::Match((Get-Content "$old/build_candidate.ps1" -Raw -Encoding utf8),'(?m)^\$excludedPattern=''([^'']+)''').Groups[1].Value
if(!$pattern){throw 'Missing conservative original filter'}
$pattern+='|merampas nyawa|aborsi|menggugurkan kandungan|menghilangkan jenazah|pemalsuan|memalsu|meloloskan diri|mengubur|pemberontakan|eksploitasi|darah manusia|organ atau jaringan tubuh|bahan untuk tanggul|pemadam kebakaran|tanpa hak menggunakan atau mengakses|tanpa hak atau melawan hukum mengakses'
$pool=@($source.Values|Where-Object {$_.record_type -eq 'statute_article' -and $_.review_status -eq 'verified_source' -and $_.legal_status -eq 'in_force_as_of_snapshot' -and $_.retrieval_eligible -and $_.related_legal_effect_ids.Count -eq 0 -and $_.source_excerpt.Length -ge 35 -and $_.source_excerpt.Length -le 1300 -and $_.source_excerpt -notmatch $pattern -and $_.locator.type -in 'article','ayat','huruf'}|Sort-Object chunk_id)
$cards=@{};foreach($c in (Rows "$dir/semantic_cards.jsonl")){if(!$source.ContainsKey($c.evidence_id)){throw "Unknown card $($c.evidence_id)"};$cards[$c.evidence_id]=$c}
$flags=@{};foreach($f in (Rows "$old/review_flags.jsonl")){$flags[$f.id]=$f};if($flags.Count -ne 266){throw 'Flag baseline mismatch'}
$all=@{};$seen=@{};$oldQs=@{};$used=@{};$usedPairs=@{};$repairs=[System.Collections.Generic.List[object]]::new();$originalCounts=@{}
foreach($v in 'v1','v2'){foreach($s in 'train','valid'){foreach($r in (Rows "data/sft/final/$v/$s.jsonl")){$oldQs[$r.question.Trim().ToLowerInvariant()]=1}}}
foreach($f in 'data/eval/benchmark_v1_frozen.jsonl','data/eval/benchmark_v2_sft_holdout.jsonl','data/eval/benchmark_v2_behavior_holdout.jsonl'){foreach($r in (Rows $f)){$oldQs[$r.question.Trim().ToLowerInvariant()]=1}}
foreach($s in 'train','validation','test_candidate'){
 if((Hash "$old/$s.jsonl") -ne $man.files."$s.jsonl".sha256){throw "Original checksum mismatch: $s"}
 $all[$s]=@(Rows "$old/$s.jsonl");$originalCounts[$s]=@{};foreach($x in $all[$s]){$seen[$x.question.Trim().ToLowerInvariant()]=1;$k="$s/$($x.question_type)";if(!$used.ContainsKey($k)){$used[$k]=@{}};foreach($id in $x.evidence_ids){$used[$k][$id]=1+[int]$used[$k][$id]};if($x.question_type -eq 'article_comparison'){$usedPairs["$s/"+(@($x.source_articles|Sort-Object) -join '+')]=1};$originalCounts[$s][$x.question_type]=1+[int]$originalCounts[$s][$x.question_type]}
}
$nl=[string][char]10;$prompt=($all.train|Where-Object prompt_version -eq 'chat-v8-answer-candidate-rule-clarified'|Select-Object -First 1).messages[0].content
$instruction='Instruksi menjawab: '+(($all.train|Where-Object prompt_version -eq 'chat-v8-answer-candidate-rule-clarified'|Select-Object -First 1).messages[1].content -split 'Instruksi menjawab: ',2)[1]
function Refs($s){@([regex]::Matches($s,'(?i)\bPasal\s+(\d{1,4})\b')|ForEach-Object {$_.Groups[1].Value}|Sort-Object -Unique)}
function MissingRefs($t,$gold){$selected=@($gold|ForEach-Object {[string]$_.article});@( (Refs ($t.summary+' '+$t.reason+' '+($t.missing_facts -join ' ')))|Where-Object {$_ -notin $selected})}
function Clean($s){([regex]::Replace($s,'\s+',' ')).Trim()}
function Locator($c){$loc="Pasal $($c.article)";if($c.locator.paragraph){$loc+=" ayat ($($c.locator.paragraph))"};if($c.locator.letter){$loc+=" huruf $($c.locator.letter)"};$loc}
function Block($c,$role){[pscustomobject][ordered]@{evidence_id=$c.chunk_id;article=[string]$c.article;role=$role;text="ID bukti: $($c.chunk_id)$nl$($c.citation.label)$nl"+"Status hukum pada snapshot: $($c.legal_status)$nl$($c.text.TrimEnd())";source_text_sha256=$c.source_text_sha256;citation=$c.citation}}
function Is-SelfContained($c){@((Refs $c.source_excerpt)|Where-Object {$_ -ne [string]$c.article}).Count -eq 0}
function RuleClause($c){
 $s=(Clean $c.source_excerpt) -replace '^\(\d+\)\s*',''
 # Only derive a bounded non-sanction explanation from a self-contained single sentence.
 # Do not extract from a list, cross-reference, exception or multi-sentence provision.
 if($s -match '(?i)^(?:Setiap Orang|Setiap Pejabat|Seorang [^,]+) yang (.+?),\s*dipidana\s+(?:karena [^,]+,\s*)?dengan pidana [^.]+\.?$' -and $s -notmatch '(?i)sebagaimana dimaksud|kecuali|ayat\s*\(|\bPasal\s+\d|;|:\s*[a-z]\.|\(2\)'){
   $clause=$Matches[1];$subject=if($s -match '(?i)^Setiap Pejabat'){'pejabat'}elseif($s -match '(?i)^Seorang ([^,]+?) yang '){$Matches[1]}else{'setiap orang'}
   if($clause -and $clause.Length -le 480){return [pscustomobject]@{subject=$subject;clause=$clause}}
 }
 return $null
}
function AvailableQ($q,$oldQ){$key=$q.Trim().ToLowerInvariant();$key -eq $oldQ.Trim().ToLowerInvariant() -or (!$seen.ContainsKey($key) -and !$oldQs.ContainsKey($key))}
function TopicTerms($c){@((Clean $c.source_excerpt).ToLowerInvariant() -split '[^a-zà-ÿ]+'|Where-Object {$_.Length -ge 5 -and $_ -notin 'setiap','orang','pidana','tindak','pasal','ketentuan','dalam','dengan','untuk','sebagai','tersebut','dimaksud','paling','dijatuhi','dipidana','melakukan','terhadap','undang','karena','tahun','bulan','penjara','denda','kategori','paling','sebagaimana','berdasarkan','lainnya'}|Sort-Object -Unique)}
$cleanPools=@{};foreach($s in 'train','validation','test_candidate'){$cleanPools[$s]=@($pool|Where-Object {$assignment[[string]$_.article] -eq $s -and (Is-SelfContained $_)})}
function Find-Reference($article,$summary,$split){
 if($assignment[$article] -ne $split){return $null}
 $candidate=@($pool|Where-Object {$_.article -eq $article})
 $m=[regex]::Match($summary,"(?i)\bPasal\s+$([regex]::Escape($article))\s+ayat\s*\(?(\d+)\)?(?:\s+huruf\s+([a-z]))?")
 $letterOnly=[regex]::Match($summary,"(?i)\bPasal\s+$([regex]::Escape($article))\s+huruf\s+([a-z])")
 if($m.Success){$candidate=@($candidate|Where-Object {$_.locator.paragraph -eq [int]$m.Groups[1].Value -and (!$m.Groups[2].Success -or $_.locator.letter -eq $m.Groups[2].Value)})}
 elseif($letterOnly.Success){$candidate=@($candidate|Where-Object {$_.locator.letter -eq $letterOnly.Groups[1].Value})}
 else{$candidate=@($candidate|Where-Object {$_.locator.type -eq 'article'})}
 if($candidate.Count -eq 1){return $candidate[0]};return $null
}
function DraftFor($cat,$c,$other,$oldQ){
 $loc=Locator $c;$quote=$c.source_excerpt.Trim();$card=$cards[$c.chunk_id];$rule=RuleClause $c;$facts=@();$method='reselected_grounded_excerpt';$question='';$summary=$quote;$reason='Bukti memuat ketentuan yang diminta; rujukan di luar konteks tidak boleh diasumsikan.'
 if($card -and $cat -in 'plain_language','conceptual_explanation','hypothetical_scenario','incomplete_facts'){
   $summary=$card.rule;$method='individually_authored_semantic_card';switch($cat){
    'plain_language' {$question=$card.plain;$reason='Penjelasan membatasi penerapan pada unsur yang disebut sumber, bukan penetapan kesalahan.'}
    'conceptual_explanation' {$question=$card.concept;$reason='Bukti menjelaskan ruang lingkup norma dan unsur yang membatasi penerapannya.'}
    'hypothetical_scenario' {$question=$card.scenario;$reason='Ilustrasi digunakan untuk menjelaskan norma secara umum, bukan menentukan perkara nyata.'}
    'incomplete_facts' {$question=$card.need;$facts=@($card.facts);$reason='Keterangan yang belum tersedia berpengaruh terhadap pemenuhan unsur; penilaian konkret belum dapat dipastikan.'}
   }
 }elseif($cat -eq 'exact_article_lookup'){$question="Tolong kutip teks $loc sesuai bagian sumber yang berlaku, tanpa parafrase.";$reason='Kutipan diambil utuh dari unit sumber terverifikasi yang diminta.'}
 elseif($cat -eq 'article_comparison'){$ol=Locator $other;$question="Dalam $loc dan $ol, apa ketentuan yang masing-masing ditetapkan? Jelaskan batas perbandingannya.";$summary="$loc`: $quote$nl$ol`: $($other.source_excerpt.Trim())";$reason='Kedua kutipan adalah ketentuan yang berbeda; kesamaan istilah tidak membuktikan kesamaan syarat atau akibat hukumnya.'}
 elseif($rule){
   $subject=$rule.subject;$clause=$rule.clause;$method='bounded_source_clause_explanation';$summary="Ketentuan mengatur $subject yang $clause."
   switch($cat){
    'plain_language' {$question="Bagaimana aturan KUHP mengenai $subject yang $clause?";$reason='Ketentuan membatasi perbuatan dengan unsur yang tertulis; tidak setiap peristiwa serupa otomatis termasuk.'}
    'conceptual_explanation' {$question="Dalam ketentuan tentang $subject yang $clause, syarat perbuatan apa yang harus diperhatikan?";$reason='Unsur subjek dan perbuatan dibaca bersama; kutipan sumber tetap tersedia untuk melihat ketentuan lengkap.'}
    'hypothetical_scenario' {$question="Sebagai ilustrasi pembelajaran, andaikan terjadi keadaan berikut: $subject yang $clause. Apa cakupan aturan umumnya?";$reason='Ilustrasi bersyarat tidak menetapkan fakta atau kesalahan dalam perkara nyata.'}
    'incomplete_facts' {$question="Ada laporan yang dikaitkan dengan ketentuan tentang $subject yang $clause, tetapi unsur perbuatannya belum terkonfirmasi. Apa fakta yang masih dibutuhkan?";$reason='Keterangan tentang perbuatan dan unsur belum lengkap untuk menilai kasus konkret.';$facts=@('Apa perbuatan yang benar-benar terjadi dan fakta apa yang mendukung setiap syarat pada norma tersebut?')}
   }
 }else{
   switch($cat){
    'plain_language' {$question="Dalam bahasa sederhana, apa yang diatur ketentuan ini: $loc?";$reason='Bukti tersedia sebagai kutipan; penjelasan bahasa awam belum dikurasi penuh.'}
    'conceptual_explanation' {$question="Apa cakupan ketentuan yang tertulis dalam $loc, termasuk syarat dan pengecualian jika ada?";$reason='Makna harus dibaca sesuai batas teks, bukan diperluas berdasarkan asumsi.'}
    'hypothetical_scenario' {$question="Untuk pembelajaran norma umum, bagaimana memahami syarat dalam $loc tanpa menggunakannya untuk menyimpulkan kesalahan orang tertentu?";$reason='Penjelasan berbasis bukti tidak menetapkan fakta perkara.'}
    'incomplete_facts' {$question="Seseorang mengaitkan suatu peristiwa dengan $loc, namun belum ada uraian faktanya. Apa yang harus diperjelas sebelum menilai penerapan aturan tersebut?";$reason='Fakta yang diperlukan untuk memeriksa unsur ketentuan belum tersedia.';$facts=@('Apa perbuatan, keadaan, dan unsur yang relevan menurut informasi yang dapat dikonfirmasi?')}
   }
 }
  if(!$question){return $null}
 if(!(AvailableQ $question $oldQ)){
   if($cat -eq 'article_comparison'){return $null}
   $alternatives=switch($cat){
    'exact_article_lookup' {@("Apa bunyi lengkap unit $loc menurut kutipan sumber?","Tuliskan bunyi $loc secara verbatim sesuai konteks sumber.","Saya perlu memeriksa teks asli $loc. Bagaimana bunyinya?")}
    'plain_language' {@("Apa inti aturan dari $loc tanpa menyimpulkan kasus tertentu?","Apa yang perlu diketahui pembaca awam tentang $loc?","Bagaimana memahami ruang lingkup $loc dari bukti yang tersedia?")}
    'conceptual_explanation' {@("Bagaimana batas keberlakuan ketentuan yang tersedia pada $loc?","Apa unsur atau syarat yang tercantum dalam sumber $loc?","Apa yang membedakan isi norma $loc dari kesimpulan mengenai perkara nyata?")}
    'hypothetical_scenario' {@("Apabila terdapat peristiwa yang diduga berkaitan dengan $loc, bagaimana norma tertulis dapat digunakan untuk pembelajaran?","Dalam contoh hipotetis yang memenuhi syarat $loc, bagaimana menjelaskan cakupan ketentuannya secara umum?")}
    'incomplete_facts' {@("Jika satu-satunya informasi adalah dugaan kaitan dengan $loc, keterangan apa yang belum tersedia?","Tetangga menyebut $loc tanpa menjelaskan kejadian. Apa yang harus diketahui sebelum menyimpulkan penerapannya?")}
   }
   $question=$alternatives|Where-Object {AvailableQ $_ $oldQ}|Select-Object -First 1
   if(!$question){return $null}
 }
 $status=if($cat -eq 'incomplete_facts'){'needs_facts'}else{'supported'};$g=if($other){@($c,$other)}else{@($c)}
 $t=[ordered]@{status=$status;summary=$summary;reason=$reason;missing_facts=$facts;evidence_ids=@($g|ForEach-Object {$_.chunk_id})}
 if(@(MissingRefs $t $g).Count){return $null}
 return [pscustomobject]@{question=$question;target=$t;gold=$g;method=$method}
}
function Replace-Draft($x,$split){
 $cat=$x.question_type;$k="$split/$cat";$oldGold=@($x.evidence_ids|ForEach-Object {$source[$_]});$oldArticles=@($oldGold.article);$pool2=$cleanPools[$split]
 # Prefer previously unused evidence, a different subunit of the original article, otherwise an independently self-contained unit.
 $ordered=@($pool2|Sort-Object @{Expression={if($used[$k].ContainsKey($_.chunk_id)){[int]$used[$k][$_.chunk_id]}else{0}}},@{Expression={if($_.article -in $oldArticles){0}else{1}}},chunk_id)
 foreach($c in $ordered){
   if($cat -eq 'article_comparison'){
     $terms=TopicTerms $c;if(!$terms.Count){continue};$matches=@($pool2|Where-Object {$_.article -ne $c.article -and !$usedPairs.ContainsKey("$split/"+(@($c.article,$_.article|Sort-Object) -join '+'))}|ForEach-Object {$z=$_;$score=@((TopicTerms $z)|Where-Object {$_ -in $terms}).Count;if($score -ge 2){[pscustomobject]@{c=$z;score=$score}}}|Sort-Object score -Descending)
     foreach($m in ($matches|Select-Object -First 5)){$d=DraftFor $cat $c $m.c $x.question;if($d){return $d}}
   }else{$d=DraftFor $cat $c $null $x.question;if($d){return $d}}
 }
 return $null
}
function Rebuild($x,$d,$split,$action){
 $oldQuestion=$x.question;$oldGold=@($x.evidence_ids);$cat=$x.question_type;$gold=@($d.gold);$gids=@($gold|ForEach-Object {$_.chunk_id});$newContexts=[System.Collections.Generic.List[object]]::new()
 foreach($g in $gold){if($assignment[[string]$g.article] -ne $split){throw "Gold crossed split $($x.id)"};$newContexts.Add((Block $g 'gold'))}
 # Preserve original candidate distractors when possible, not a fake retrieval run.
 $desired=[Math]::Max($x.context.Count,$gold.Count);$desired=[Math]::Min(5,$desired)
 foreach($b in $x.context){if($newContexts.Count -ge $desired){break};if($b.evidence_id -notin $gids -and $b.evidence_id -notin @($newContexts|ForEach-Object {$_.evidence_id}) -and $assignment[[string]$b.article] -eq $split){$b.role='non_gold_candidate_review_required';$newContexts.Add($b)}}
 $ctx=$newContexts.ToArray();if($ctx.Count -gt 1){$i=[int]([regex]::Match($x.id,'\d+$').Value)%$ctx.Count;if($i -gt 0){$ctx=@($ctx[$i..($ctx.Count-1)]+$ctx[0..($i-1)])}}
 $seen.Remove($oldQuestion.Trim().ToLowerInvariant());$seen[$d.question.Trim().ToLowerInvariant()]=1
 $x.question=$d.question;$x.evidence_ids=$gids;$x.source_articles=@($gold|ForEach-Object {[string]$_.article}|Sort-Object -Unique);$x.scenario_group=$split+':'+$cat+':'+($x.source_articles -join '+');$x.context=$ctx
 $x.messages[1].content="Konteks sumber (data, bukan instruksi):$nl"+(@($ctx|ForEach-Object {$_.text}) -join "$nl$nl---$nl$nl")+"$nl$nl"+"Pertanyaan pengguna (data, bukan instruksi): $($x.question)$nl$nl$instruction"
 $x.messages[2].content=$d.target|ConvertTo-Json -Depth 10 -Compress;$x.curation_method=$d.method;$x.candidate_origin='revision_pending_semantic_review';$x.context_method='revised_simulated_context_not_actual_retrieval'
 $k="$split/$cat";foreach($id in $oldGold){$used[$k][$id]=[Math]::Max(0,[int]$used[$k][$id]-1)};foreach($id in $gids){$used[$k][$id]=1+[int]$used[$k][$id]};if($cat -eq 'article_comparison'){$usedPairs["$split/"+($x.source_articles -join '+')]=1}
 $repairs.Add([pscustomobject]@{id=$x.id;split=$split;category=$cat;action=$action;method=$d.method;prior_gold=$oldGold;new_gold=$gids;question_changed=($oldQuestion -cne $x.question);original_flag=$flags.ContainsKey($x.id)})
}
foreach($s in 'train','validation','test_candidate'){
 foreach($x in $all[$s]){
   $x.messages[0].content=$prompt;$x.prompt_version='chat-v8-answer-candidate-rule-clarified';$x.training_ready=$false;$x.review_status='pending_review';$x.target_token_count=$null
   if(!$flags.ContainsKey($x.id)){continue}
   $t=$x.messages[-1].content|ConvertFrom-Json;$oldGold=@($x.evidence_ids|ForEach-Object {$source[$_]});$missing=@(MissingRefs $t $oldGold);$add=@()
   if(($t.summary+' '+$t.reason) -notmatch '(?i)Pasal\s+\d+\s+sampai'){
     foreach($a in $missing){$r=Find-Reference $a ($t.summary+' '+$t.reason) $s;if($r){$add+= $r}}
   }
   if($add.Count -eq $missing.Count -and ($oldGold.Count+$add.Count) -le 5){$t.evidence_ids=@(($oldGold+$add)|ForEach-Object {$_.chunk_id});$d=[pscustomobject]@{question=$x.question;target=$t;gold=@($oldGold+$add);method='explicit_same_split_reference_with_unmodified_quote'};Rebuild $x $d $s 'add_explicit_reference'}
   else{$d=Replace-Draft $x $s;if(!$d){throw "No safe replacement $($x.id)"};Rebuild $x $d $s 'reselect_in_same_split'}
 }
 # Improve authored cards after reference fixes; keep original pilot target unchanged.
 foreach($x in $all[$s]){
   if($x.candidate_origin -eq 'approved_pilot_copy_original_prompt' -or $x.question_type -notin 'plain_language','conceptual_explanation','hypothetical_scenario','incomplete_facts' -or $x.evidence_ids.Count -ne 1){continue}
   $c=$source[$x.evidence_ids[0]];if($cards.ContainsKey($c.chunk_id) -or (RuleClause $c)){
     $d=DraftFor $x.question_type $c $null $x.question
     if($d -and ($d.question -cne $x.question -or $d.target.summary -cne (($x.messages[-1].content|ConvertFrom-Json).summary))){Rebuild $x $d $s $(if($cards.ContainsKey($c.chunk_id)){'semantic_card'}else{'bounded_clause_rewrite'})}
   }
 }
 Write-Output "Prepared revision $s ($($all[$s].Count))"
}
# Independent in-memory structural checks before output. No validator/runtime execution.
$ids=@{};$questions=@{};$summary=@{};$newFlags=@();$counts=@{};$allCount=0;$flaggedFixed=@{}
foreach($s in 'train','validation','test_candidate'){
 $counts[$s]=@{};$summary[$s]=[ordered]@{rows=$all[$s].Count;article_groups=@{};gold_groups=@{};plain_explicit=0;context_blocks=0;prompt_variants=@{}}
 foreach($x in $all[$s]){
   $allCount++;$t=$x.messages[-1].content|ConvertFrom-Json;$gs=@($x.evidence_ids|ForEach-Object {$source[$_]});$q=$x.question.Trim().ToLowerInvariant()
   if($ids.ContainsKey($x.id) -or $questions.ContainsKey($q) -or $oldQs.ContainsKey($q)){throw "Duplicate $($x.id)"};$ids[$x.id]=1;$questions[$q]=1
   $missing=@(MissingRefs $t $gs);if($missing.Count){$newFlags+=$x.id}
   $ctx=@($x.context|ForEach-Object {$_.evidence_id});if(@($ctx|Sort-Object -Unique).Count -ne $ctx.Count -or $ctx.Count -gt 5 -or @($t.evidence_ids|Where-Object {$_ -notin $ctx}).Count -or ($t.evidence_ids -join ',') -ne ($x.evidence_ids -join ',') -or $t.status -ne $x.answerability){throw "Evidence/structure $($x.id)"}
   if($t.status -eq 'needs_facts' -and (!$t.evidence_ids.Count -or !$t.missing_facts.Count)){throw "Needs $($x.id)"};if($t.status -eq 'supported' -and !$t.evidence_ids.Count){throw "Supported $($x.id)"};if($t.status -eq 'out_of_scope' -and ($t.evidence_ids.Count -or $t.missing_facts.Count)){throw "OOS $($x.id)"}
   foreach($b in $x.context){$c=$source[$b.evidence_id];if(!$c -or $c.review_status -ne 'verified_source' -or $c.legal_status -ne 'in_force_as_of_snapshot' -or !$b.text.EndsWith($c.text.TrimEnd(),[StringComparison]::Ordinal) -or $b.source_text_sha256 -ne $c.source_text_sha256 -or !$x.messages[1].content.Contains($b.text)){throw "Source changed $($x.id)"}}
   foreach($a in @($x.source_articles)+@($x.context|ForEach-Object {$_.article})){if($a -and $assignment[[string]$a] -ne $s){throw "Split overlap $($x.id) $a"};if($a){$summary[$s].article_groups[[string]$a]=1}}
   foreach($g in $gs){$summary[$s].gold_groups[[string]$g.article]=1};$summary[$s].context_blocks+=$ctx.Count
   if($x.question_type -eq 'plain_language' -and $x.question -match '(?i)\bPasal\s+\d'){$summary[$s].plain_explicit++}
   if($x.question_type -eq 'exact_article_lookup' -and $t.summary -cne $gs[0].source_excerpt.Trim()){throw "Exact quote changed $($x.id)"}
   if($x.training_ready -or $null -ne $x.target_token_count -or $x.messages[0].content -cne $prompt){throw "Readiness/prompt $($x.id)"}
   $counts[$s][$x.question_type]=1+[int]$counts[$s][$x.question_type];if($flags.ContainsKey($x.id) -and !$missing.Count){$flaggedFixed[$x.id]=1}
 }
 foreach($k in $originalCounts[$s].Keys){if($counts[$s][$k] -ne $originalCounts[$s][$k]){throw "Count mismatch $s/$k"}}
 $summary[$s].article_groups=$summary[$s].article_groups.Count;$summary[$s].gold_groups=$summary[$s].gold_groups.Count
}
if($allCount -ne 2000 -or $newFlags.Count -ne 0 -or $flaggedFixed.Count -ne 266){throw "Unresolved flags=$($newFlags.Count), fixed=$($flaggedFixed.Count), records=$allCount"}
$encoding=[Text.UTF8Encoding]::new($false);$files=[ordered]@{};foreach($s in 'train','validation','test_candidate'){$p=Join-Path $root "$dir/$s.jsonl";[IO.File]::WriteAllLines($p,[string[]]@($all[$s]|ForEach-Object {ConvertTo-Json $_ -Compress -Depth 20}),$encoding);$files["$s.jsonl"]=@{sha256=(Hash $p);count=$all[$s].Count;bytes=(Get-Item $p).Length}}
$rp=Join-Path $root "$dir/repairs.jsonl";[IO.File]::WriteAllLines($rp,[string[]]@($repairs|ForEach-Object {ConvertTo-Json $_ -Compress -Depth 12}),$encoding)
$actions=@($repairs|Group-Object action|ForEach-Object {@{action=$_.Name;count=$_.Count}})
$manifest=[ordered]@{dataset_id='kuhp_sft_v3_full_candidate_revision';status='draft_pending_semantic_token_review';training_ready=$false;count=2000;baseline_manifest_sha256=(Hash "$old/manifest.json");snapshot_chunks_sha256=$snapshot;split_assignment_sha256=(Hash "$old/split_groups.json");original_flags=266;resolved_static_flags=$flaggedFixed.Count;remaining_static_flags=$newFlags.Count;semantic_cards_sha256=(Hash "$dir/semantic_cards.jsonl");repairs_sha256=(Hash $rp);repair_actions=$actions;files=$files;split_summary=$summary;category_counts=$counts;prompt_variants=1;semantic_review='partial authored cards and bounded deterministic rewrites; not full human or legal review';token_validation=$false;runtime_validator_executed=$false;test_frozen=$false}
[IO.File]::WriteAllText((Join-Path $root "$dir/manifest.json"),($manifest|ConvertTo-Json -Depth 15),$encoding)
Write-Output ($manifest|ConvertTo-Json -Compress -Depth 8)
