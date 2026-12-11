# Speed of ONE model under FIXED conditions - a measurement of its own, separate from the quality runs.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File bench\bench_speed.ps1 -Model <ollama tag>
#   powershell -NoProfile -ExecutionPolicy Bypass -File bench\bench_speed.ps1 -Model <label> -Gguf <first shard .gguf>
# Add -DryRun: it prints the device decision and the three requests and touches nothing (no GPU needed).
#
# STATUS: written on 2026-12-07 and tested against mocked servers and with -DryRun only. IT HAS NEVER
# RUN ON A MODEL. What the engines really report in the counters it reads is listed as "not verified"
# in DEPLOY.md, section 8.
# Since 2026-12-11 (external audit 2.5.m / 2.5.n) one unmeasured warm-up generation comes before
# repetition 1 (meta.warmup says whether it went through); a llama.cpp row with a placement warning is
# not valid, as an Ollama row with one was not; an Ollama row with part of the model on the CPU says so
# (meta.speed_condition) and stays valid - it is a condition of the measurement, not an error in it.
# The definition is "speed-2" since 2026-12-08 (fourth external review, 3.5). What changed against
# "speed-1" is the decode test: llama.cpp is told to ignore the end-of-text token, a repetition counts
# when 504 to 516 tokens were generated and the engine says the token limit ended it (speed-1 asked for
# exactly 512 and nothing else), and the prompt names a length. No row of speed-1 was ever written.
#
# Why it exists (third external review, 2026-12-06, question 9). The tok/s of the quality tables is
# what each quality run happened to measure: the prompt lengths differ from test to test, the answers
# end where the model ends them, the context differs by suite and the cards by model. Those numbers are
# shown as a reference and must not be compared across rows that ran under different conditions. This
# script measures three things that are the same for every model:
#
#   test_id       what is timed                                     how
#   prefill_2k    reading a prompt of about  2,000 tokens           1 token is generated
#   prefill_32k   reading a prompt of about 32,000 tokens           1 token is generated
#   decode_512    generating 512 tokens, ended by the token limit   a short prompt that asks for a long neutral text
#
# each of them -Repeats times (3), in the order 2k, 32k, decode, and again. The reported figure of a
# test is the MEDIAN of its repetitions. All numbers are the ENGINE's own counters, not a stop-watch of
# this script:
#   prefill   prompt tokens per second = prompt_eval_count / prompt_eval_duration      (Ollama)
#                                      = timings.prompt_n / timings.prompt_ms           (llama.cpp)
#   decode    tokens per second        = eval_count / eval_duration                     (Ollama)
#                                      = timings.predicted_n / timings.predicted_ms     (llama.cpp)
#
# The fixed conditions (changing one of them is another measurement; every row records them):
#   context     40960 tokens for all three tests, so the model is loaded once and every repetition meets
#               the same server. (A 32,000-token prompt does not fit a 32,768 context with an answer.)
#   prompts     built by this script from a fixed word list with a fixed pseudo-random sequence: the same
#               characters for every model, on every machine (meta.prompt_sha256). "About 2,000 / 32,000
#               tokens" is an ESTIMATE of this script - one token per word and per full stop - and was
#               not checked against any tokenizer; how many tokens the engine counted is in the row
#               (prompt_tokens) and differs from model to model with the tokenizer.
#   no cache    every prefill request begins with a line that is new for that request, and that line
#               begins with a letter no other request of the run begins with ("A [run ...]", "B [run
#               ...]", in the order of the requests). Two prompts of one run therefore differ at their
#               first character: what the engine may still hold from an earlier request shares with
#               the new one only what the chat template puts in front of the prompt. llama.cpp is also
#               told "cache_prompt": false. Ollama has no such field: there the first line is the whole
#               protection, and whether it is enough has not been seen on hardware (DEPLOY.md, section 8).
#   sampling    temperature 0 is sent and nothing else: the same tokens in every repetition, so three
#               repetitions measure the machine and not three different texts. The row records it like
#               any other row (meta.sampler_*), and says sampling = "speed" - it is a row of neither
#               sampling arm of the quality runs.
#   decode      the request asks for 512 tokens, and the measurement is of a generation that the TOKEN
#               LIMIT ended. llama.cpp is sent "ignore_eos": true with the decode request (not with the
#               prefill requests), so the model cannot end its text before the limit; the row says so
#               (meta.ignore_eos). Ollama has no such field. There the prompt is the whole protection:
#               it asks for at least 2,000 words - five times what 512 tokens hold - and tells the model
#               not to conclude. A model that ends its answer earlier all the same has no decode figure
#               on Ollama: the repetition is marked not valid with the reason, and because temperature 0
#               gives the same text three times, the set ends as SPEED INCOMPLETE (below). How often
#               that happens is not known - no model has been measured.
#   placement   the shared logic (repro_meta.ps1): -Devices auto = the 32 GB card alone when the model
#               plus the margin for a 40960-token context fits what is free on it, both cards otherwise;
#               bench\device_overrides.json; an explicit list is taken literally. Decided ONCE, before
#               the first request. On Ollama the model is loaded first and looked at: if auto chose one
#               card and layers were left on the CPU, the daemon is restarted on both cards before
#               anything is timed. After that nothing is moved or repeated: a call that fails ends the
#               measurement (SPEED ABORTED) - a set timed partly on one placement and partly on another
#               is no set.
#               Every row says where it ran: meta.devices (what the server was given), meta.placement
#               ("one card" / "both cards given"), meta.vram_idle, meta.vram_after_load, meta.gpu_pct,
#               and meta.cards_holding_model - the cards whose memory rose by a model's worth over the
#               idle reading, which is where the model SAT (with both cards given, a model that fits one
#               may sit on one).
#
# Rows: bench\results_speed.jsonl, one row per repetition, tier = "speed", sample = 1..-Repeats:
#   measure        "prefill" or "decode" - which of the two rates this row is a measurement of
#   prompt_tok_s   prefill rate, from the engine's counters (the measurement of a prefill row)
#   tok_s          decode rate, from the engine's counters (the measurement of a decode row)
#   prompt_tokens  prompt tokens the engine counted;  eval_count: tokens it generated
#   meta           the provenance every row of the set has (engine and version, weights, devices, VRAM,
#                  sampler record, the stamp of the runner set) and: speed_run (one id per invocation),
#                  speed_set (the name of this definition), speed_valid / speed_note, the counters as the
#                  engine sent them, the prompt's size and hash. A decode row also: decode_tokens (the
#                  number of tokens its rate was measured over), decode_stop (the word the engine gave
#                  for why the generation ended), decode_window ("504..516").
# A repetition is VALID when the call succeeded, the engine sent the counters, and
#   prefill:  the engine counted at least half the estimated tokens (fewer means it did not read the
#             prompt: a cache, or a prompt cut to fit the context), and fewer than the context; on
#             llama.cpp also: it evaluated at least 90% of the tokens it counted (the rest came from a cache);
#   decode:   504 to 516 tokens were generated AND the engine reported that the token limit ended the
#             generation: Ollama's done_reason, llama.cpp's finish_reason (or stop_type) is one of
#             length, max_tokens, limit. The rate of 511 or 513 tokens is as good a measurement as that
#             of 512 (an engine may count a token more or less than it was asked for); a text the model
#             ended by itself is not, however close to 512 it came. The count is the one the rate was
#             computed from (meta.decode_tokens); it must be the row's eval_count as well - a llama.cpp
#             reply whose usage and timings name two different counts is no measurement, and neither
#             is one that names no count of its own next to its timings (no usage, or usage 0): its
#             row would say eval_count 0.
# The log ends with one line "SPEED <model> ..." that gives the three medians and every repetition, and
# with "ALL DONE speed <model>" only when every test has -Repeats valid repetitions; otherwise
# "SPEED INCOMPLETE !! ..." and no ALL DONE.
# The repetitions of a test are NOT checked against each other for validity: a prefill reply that
# reports the full prompt count next to almost no evaluation time is a valid repetition by the rules
# above, however fast. What the script does is say it: when the fastest valid repetition of a test is
# 3 times the slowest or more, a line "WARNING: speed spread - <test>: ..." stands before the SPEED line
# (and before it again when a stored set is reported). Three repetitions that are all too fast alike
# raise no such line; for the two prefill tests a second line looks at that: when, by the medians, the
# engine spent less than twice as long on the prompt of prefill_32k as on the prompt of prefill_2k -
# although it counted at least 4 times the tokens - "WARNING: speed prefill - ..." says so. Nothing
# follows from either line: the median is reported as computed and ALL DONE is said. The factors (3;
# twice the time for 4 times the tokens) are this script's choice and were not calibrated on hardware.
# A model that already has a complete set under the same
# conditions - the engine, the devices asked for, and on Ollama the KV cache type (-KvType), on
# llama.cpp the GGUF file - is not measured again without -Force.
# The medians are NOT written as rows: a reader takes, per model and placement, the latest speed_run
# with a complete set and the median of its rows - among the rows of ONE definition (meta.speed_set).
# Rows of two definitions are two measurements and are never pooled, compared or put into one column:
# this script counts only rows of its own definition, measures a model again that has a set under
# another one, and says in the log when the file holds such rows (NOTE: ... another definition).
param(
  [Parameter(Mandatory=$true)][string]$Model,
  [string]$Gguf = "",                                        # given: the model is served by llama.cpp from this file
  [string]$Devices = "auto",
  [string]$KvType = "q8_0",                                  # Ollama only (llama.cpp runs q8_0 KV, as its runners always did)
  [ValidateRange(1,9)][int]$Repeats = 3,
  [switch]$Force,                                            # measure again although a complete set exists
  [switch]$DryRun
)
$ErrorActionPreference = "Continue"
$Devices = (($Devices.Trim() -replace '[\s,;]+', ',').Trim(',')).ToLowerInvariant()

# ---- the definition of the measurement. Change anything here and SpeedSet must get a new name.
$SpeedSet     = "speed-2"
$SpeedCtx     = 40960
$SpeedDecode  = 512
# a decode repetition is a measurement when this many tokens were generated and the token limit ended it
$SpeedDecodeMin = 504; $SpeedDecodeMax = 516
$SpeedLengthStops = @("length", "max_tokens", "limit")
$SpeedTimeout = 1800
$SpeedTests   = @(
  [ordered]@{ id = "prefill_2k";  measure = "prefill"; target = 2000;  predict = 1 },
  [ordered]@{ id = "prefill_32k"; measure = "prefill"; target = 32000; predict = 1 },
  [ordered]@{ id = "decode_512";  measure = "decode";  target = 0;     predict = $SpeedDecode }
)
$SpeedWords = @("the","river","valley","morning","people","market","bridge","garden","window","letter","season","winter","summer","story","village",
  "mountain","forest","road","school","music","paper","water","stone","light","evening","children","teacher","farmer","doctor","kitchen",
  "table","bread","coffee","train","station","harbor","island","captain","sailor","weather","cloud","rain","snow","wind","field",
  "horse","house","door","street","city","and","of","in","on","with","near","under","over","after","before",
  "a","was","were","had","has","is","are","that","which","every","some","many","old","new","small",
  "large","quiet","long","short","green","white","early","late","walked","carried","opened","found","built","watched","crossed",
  "followed","reached","left","kept","sold","bought","made","wrote","read","then","there","here","again","always","never")
$SpeedDecodePrompt = "Write a long, neutral, factual description of how a public library works: the building, the catalogue, the lending rules, the reading rooms, the staff and the opening hours. Write at least 2,000 words of plain prose in full sentences, no lists and no headings. Do not summarise and do not conclude: keep adding detail until you are stopped."

$bench   = Join-Path $HOME "bench"
$engine  = if ($Gguf) { "llama.cpp" } else { "ollama" }
$resF    = Join-Path $bench "results_speed.jsonl"
$logF    = Join-Path $bench "run_speed.log"
$statusF = Join-Path $bench "status_speed.json"
function Say([string]$m) { if ($DryRun) { Write-Output ("DRYRUN " + $m) } else { Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss), $m) -Encoding utf8 } }
function Log($m) { if ($DryRun) { return }; Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss), $m) -Encoding utf8 }
function Flush($s) { if ($DryRun) { return }; ($s | ConvertTo-Json -Compress) | Set-Content $statusF -Encoding utf8 }

# The shared library: placement, provenance, the row writer. An old copy is refused before anything is touched.
try { . (Join-Path $bench "repro_meta.ps1") } catch {}
if (-not ($script:ReproMetaVersion -ge 10)) { Say "REPRO_META_STALE: bench\repro_meta.ps1 is missing or older than this runner needs - aborting (no rows written)"; return }
if ($Devices -ne "auto" -and $Devices -notmatch '^\d+(,\d+)*$') { Say "BAD_DEVICES '$Devices' - must be auto or a list like 0,1; aborting (no rows written)"; return }

# ---- the fixed prompts -----------------------------------------------------------------------------
# Sentences of 8 to 14 words drawn from $SpeedWords with a linear congruential sequence that starts at
# the same value every time; the first word of a sentence is capitalised, a full stop ends it. The text
# grows until words + sentences reaches the target: the estimate "one token per word and per full stop".
# -> @{ text; words; sentences; estimate }
function New-SpeedText([int]$Target) {
  $sb = New-Object System.Text.StringBuilder
  $x = [long]20261207; $words = 0; $sentences = 0; $n = $SpeedWords.Count
  while (($words + $sentences) -lt $Target) {
    $x = ($x * 1103515245 + 12345) % 2147483648
    $len = 8 + [int](($x -shr 16) % 7)
    for ($i = 0; $i -lt $len; $i++) {
      $x = ($x * 1103515245 + 12345) % 2147483648
      $w = [string]$SpeedWords[[int](($x -shr 16) % $n)]
      if ($i -eq 0) { $w = $w.Substring(0, 1).ToUpperInvariant() + $w.Substring(1) } else { $null = $sb.Append(" ") }
      $null = $sb.Append($w); $words++
    }
    $null = $sb.Append(". "); $sentences++
  }
  return @{ text = $sb.ToString().TrimEnd(); words = $words; sentences = $sentences; estimate = ($words + $sentences) }
}
function Get-SpeedSha([string]$Text) {
  $sha = [System.Security.Cryptography.SHA256]::Create()
  try { return (([System.BitConverter]::ToString($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($Text)))) -replace '-', '').ToLowerInvariant() } finally { $sha.Dispose() }
}
# The prompt of one request. A prefill prompt begins with a line that is new for every request: a
# letter that is the request's place in the run (-Ordinal 1, 2, 3 ... -> A, B, C ...; 27 requests at
# most, 52 letters), then the run id, the test and the repetition. The letter comes FIRST so that two
# prompts of a run differ at their first character - nothing the engine still holds from an earlier
# request can stand in for reading this one. The hash is of the part that is the same for every model
# and request.
$script:speedTexts = @{}
$SpeedLetters = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
function New-SpeedPrompt($T, [string]$RunId, [int]$Rep, [int]$Ordinal = 1) {
  if ($T.measure -eq "decode") { return @{ prompt = $SpeedDecodePrompt; fixed = $SpeedDecodePrompt; words = @($SpeedDecodePrompt -split '\s+').Count; estimate = 0; nonce = "" } }
  if (-not $script:speedTexts.ContainsKey($T.id)) { $script:speedTexts[$T.id] = New-SpeedText ([int]$T.target) }
  $st = $script:speedTexts[$T.id]
  $fixed = "Read the text below. When you have read it, reply with the single word OK.`n`n" + $st.text
  $nonce = ("{0} [run {1} {2} {3}]" -f $SpeedLetters[(($Ordinal - 1) % $SpeedLetters.Length)], $RunId, $T.id, $Rep)
  return @{ prompt = ($nonce + "`n" + $fixed); fixed = $fixed; words = $st.words; estimate = $st.estimate; nonce = $nonce }
}
# The request body. Ollama: /api/generate, temperature 0, the fixed context, the fixed token count.
# llama.cpp: /v1/chat/completions, temperature 0, the token count, no prompt cache, and - for the decode
# test only - "ignore_eos": the model cannot end the text before the token limit does. (Ollama has no
# such field; see "decode" in the header.)
function New-SpeedBody($T, [string]$Prompt) {
  if ($engine -eq "ollama") {
    return [ordered]@{ model = $Model; prompt = $Prompt; stream = $false; options = [ordered]@{ temperature = 0; num_ctx = $SpeedCtx; num_predict = [int]$T.predict } }
  }
  $b = [ordered]@{ model = "m"; messages = @(@{ role = "user"; content = $Prompt }); temperature = 0; max_tokens = [int]$T.predict; stream = $false; cache_prompt = $false }
  if ($T.measure -eq "decode") { $b["ignore_eos"] = $true }
  return $b
}
# The word the engine gave for why a generation ended: Ollama's done_reason; llama.cpp's finish_reason
# of the choice, or stop_type where a reply carries that instead. "" when the reply holds none.
function Get-SpeedStop($Reply) {
  $w = $null
  if ($engine -eq "ollama") { try { $w = $Reply.done_reason } catch {} }
  else {
    try { $w = $Reply.choices[0].finish_reason } catch {}
    if ([string]::IsNullOrWhiteSpace([string]$w)) { try { $w = $Reply.stop_type } catch {} }
  }
  return ([string]$w).Trim()
}
# Why a decode repetition is no measurement: "" or the reason. $Tokens is the count the rate was
# measured over, $Stop the word of Get-SpeedStop.
function Test-SpeedDecode([int]$Tokens, [string]$Stop) {
  $said = $(if ($Stop) { "the engine's stop reason: " + $Stop } else { "the engine gave no stop reason" })
  $atLimit = ($SpeedLengthStops -contains $Stop)
  if (($Tokens -ge $SpeedDecodeMin) -and ($Tokens -le $SpeedDecodeMax)) {
    if ($atLimit) { return "" }
    return ("{0} tokens were generated, but the engine did not report that the token limit ended the generation ({1}): a text that ended for another reason is not a measurement of {2} tokens, however close it came" -f $Tokens, $said, $SpeedDecode)
  }
  $what = ("{0} tokens were generated, not {1} to {2} ({3})" -f $Tokens, $SpeedDecodeMin, $SpeedDecodeMax, $said)
  if ($atLimit) { return ($what + (": the engine reports the token limit, but its count is not near the {0} tokens that were asked for" -f $SpeedDecode)) }
  if ($Tokens -gt $SpeedDecodeMax) { return ($what + (": the engine did not keep to the token limit of {0}" -f $SpeedDecode)) }
  return ($what + ": the text ended before the token limit" + $(if ($engine -eq "ollama") { " - Ollama has no request field that keeps a model generating (llama.cpp is sent ignore_eos), so a model that ends its answer by itself has no decode figure under this definition on Ollama" } else { ", although ignore_eos was sent" }))
}
function Get-SpeedMedian($Values) {
  $v = @($Values | ForEach-Object { [double]$_ } | Sort-Object)
  if ($v.Count -eq 0) { return $null }
  if ($v.Count % 2) { return $v[($v.Count - 1) / 2] }
  return (($v[$v.Count / 2 - 1] + $v[$v.Count / 2]) / 2.0)
}
function Format-Speed($Value) { if ($null -eq $Value) { return "-" }; return [string]::Format([System.Globalization.CultureInfo]::InvariantCulture, "{0:0.0}", [double]$Value) }
# Cards whose memory in use rose by a model's worth over the idle reading: where the model sits.
# "?" when one of the two readings is missing.
function Get-SpeedCardsHolding($GpuIdle, $GpuNow) {
  if (-not ($GpuIdle -and $GpuIdle.ok -and $GpuNow -and $GpuNow.ok)) { return "?" }
  $held = @()
  foreach ($k in @($GpuNow.cards.Keys | Sort-Object)) {
    $base = 0; if ($GpuIdle.cards.ContainsKey($k)) { $base = [int]$GpuIdle.cards[$k].used }
    if (([int]$GpuNow.cards[$k].used - $base) -ge $script:BenchModelHeldMiB) { $held += $k }
  }
  return $(if ($held.Count) { $held -join "," } else { "none" })
}
# The usable rows of one speed_run of this model, by test: @{ run -> @{ test -> @(rows) } } for rows of
# this definition, this engine, this device request and - what else a command line can change about
# the conditions - this KV cache type (Ollama) / this GGUF file (llama.cpp). Read-only.
# Rows of this model under ANOTHER definition are never part of a set: they are counted in
# $script:speedOther (definition -> rows) so that the log can say that they are there.
$SpeedSame = $(if ($engine -eq "ollama") { "KV cache " + $KvType } else { "GGUF " + (Split-Path $Gguf -Leaf) })
$script:speedOther = [ordered]@{}
function Read-SpeedSets([string]$Path) {
  $sets = [ordered]@{}; $script:speedOther = [ordered]@{}
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $sets }
  foreach ($ln in (Get-Content -LiteralPath $Path -Encoding UTF8)) {
    if (-not $ln.Trim()) { continue }
    try { $o = $ln | ConvertFrom-Json } catch { continue }
    if (($o.tier -ne "speed") -or ([string]$o.model -cne $Model) -or ($null -eq $o.meta)) { continue }
    if ([string]$o.meta.speed_set -cne $SpeedSet) {
      $other = $(if ([string]$o.meta.speed_set) { [string]$o.meta.speed_set } else { "(none named)" })
      if (-not $script:speedOther.Contains($other)) { $script:speedOther[$other] = 0 }
      $script:speedOther[$other]++
      continue
    }
    if (([string]$o.meta.engine -ne $engine) -or ([string]$o.meta.devices_requested -ne $Devices)) { continue }
    if ($engine -eq "ollama") { if ([string]$o.meta.kv_cache -ne $KvType) { continue } } elseif ([string]$o.meta.gguf -ne (Split-Path $Gguf -Leaf)) { continue }
    if ($o.meta.speed_valid -ne $true) { continue }
    $run = [string]$o.meta.speed_run
    if (-not $sets.Contains($run)) { $sets[$run] = @{} }
    if (-not $sets[$run].ContainsKey([string]$o.test_id)) { $sets[$run][[string]$o.test_id] = @() }
    $sets[$run][[string]$o.test_id] += $o
  }
  return $sets
}
# One line per other definition this model has rows under in the file (after Read-SpeedSets).
function Get-SpeedOtherLines([string]$Path) {
  $out = @()
  foreach ($k in @($script:speedOther.Keys)) {
    $out += ("NOTE: {0} holds {1} row(s) of {2} under another definition of the measurement ({3}). They are not rows of {4}: they are not counted here, and no reader may put the two into one median or one column" -f (Split-Path $Path -Leaf), $script:speedOther[$k], $Model, $k, $SpeedSet)
  }
  return $out
}
# The rows a set holds for one test (an empty list for a test it has none of).
function Get-SpeedRows($Set, [string]$Id) {
  if (($null -ne $Set) -and $Set.ContainsKey($Id)) { return ,@($Set[$Id]) }
  return ,@()
}
function Test-SpeedSetComplete($Set) {
  foreach ($t in $SpeedTests) { if ((Get-SpeedRows $Set $t.id).Count -lt $Repeats) { return $false } }
  return $true
}
# "prefill_2k median 1234.5 tok/s (n=3: 1200.1 1234.5 1250.0; prompt tokens 2011) | ..." for one set of rows
function Format-SpeedSummary($Set) {
  $parts = @()
  foreach ($t in $SpeedTests) {
    $rows = Get-SpeedRows $Set $t.id
    $key = $(if ($t.measure -eq "prefill") { "prompt_tok_s" } else { "tok_s" })
    $vals = @($rows | ForEach-Object { [double]$_.$key })
    $extra = $(if ($t.measure -eq "prefill") { "prompt tokens " + ((@($rows | ForEach-Object { [string]$_.prompt_tokens } | Select-Object -Unique)) -join "/") } else { "tokens " + ((@($rows | ForEach-Object { [string]$_.meta.decode_tokens } | Select-Object -Unique)) -join "/") })
    $parts += ("{0} median {1} tok/s (n={2}: {3}; {4})" -f $t.id, (Format-Speed (Get-SpeedMedian $vals)), $vals.Count, ((@($vals | ForEach-Object { Format-Speed $_ })) -join " "), $extra)
  }
  return ($parts -join " | ")
}

# What the valid repetitions of a set say about each other (header) - log lines, none when nothing is
# found. They decide nothing: no row is marked, no median withheld.
#   speed spread   per test: its fastest repetition is $SpeedSpread times its slowest or more
#   speed prefill  the two prefill tests: by the medians of the rates and of the prompt tokens the
#                  engine counted, the long prompt took less than $SpeedLongTime times the time of the
#                  short one, though it holds at least $SpeedLongTokens times the tokens. An engine
#                  that reads both prompts spends several times longer on the long one; counters like
#                  these are what a prompt that was not read again looks like when EVERY repetition
#                  looks that way (which the spread cannot see) - or a fixed cost that outweighs the
#                  reading, with a very small model.
# The three numbers are not part of the definition of the measurement: changing one changes a log
# line, not a row. (The text of the second line says "twice": change it with $SpeedLongTime.)
$SpeedSpread = 3.0; $SpeedLongTime = 2.0; $SpeedLongTokens = 4.0
function Get-SpeedSpreadLines($Set, [string]$Run) {
  $out = @()
  foreach ($t in $SpeedTests) {
    $key = $(if ($t.measure -eq "prefill") { "prompt_tok_s" } else { "tok_s" })
    $vals = @((Get-SpeedRows $Set $t.id) | ForEach-Object { [double]$_.$key } | Where-Object { $_ -gt 0 } | Sort-Object)
    if ($vals.Count -lt 2) { continue }
    $slow = [double]$vals[0]; $fast = [double]$vals[$vals.Count - 1]
    if (($fast / $slow) -lt $SpeedSpread) { continue }
    $out += ("WARNING: speed spread - {0}: the fastest valid repetition ({1} tok/s) is {2} times the slowest ({3} tok/s). Nothing is decided from this: every repetition stays valid and the median is reported as computed. {4}Look at meta.counters in the rows of speed_run {5} before the median is used" -f $t.id, (Format-Speed $fast), (Format-Speed ($fast / $slow)), (Format-Speed $slow), $(if ($t.measure -eq "prefill") { "For a prefill test a repetition that much faster is what the counters look like when the engine did not read the prompt again (a cache). " } else { "" }), $Run)
  }
  # the two prefill tests against each other, by their medians
  $ra = Get-SpeedMedian @((Get-SpeedRows $Set "prefill_2k") | ForEach-Object { [double]$_.prompt_tok_s } | Where-Object { $_ -gt 0 })
  $rb = Get-SpeedMedian @((Get-SpeedRows $Set "prefill_32k") | ForEach-Object { [double]$_.prompt_tok_s } | Where-Object { $_ -gt 0 })
  $na = Get-SpeedMedian @((Get-SpeedRows $Set "prefill_2k") | ForEach-Object { [double]$_.prompt_tokens } | Where-Object { $_ -gt 0 })
  $nb = Get-SpeedMedian @((Get-SpeedRows $Set "prefill_32k") | ForEach-Object { [double]$_.prompt_tokens } | Where-Object { $_ -gt 0 })
  if (($null -ne $ra) -and ($null -ne $rb) -and ($null -ne $na) -and ($null -ne $nb) -and ($nb -ge ($SpeedLongTokens * $na))) {
    $ta = $na / $ra; $tb = $nb / $rb
    if ($tb -lt ($SpeedLongTime * $ta)) {
      $sec = { param($x) [string]::Format([System.Globalization.CultureInfo]::InvariantCulture, "{0:0.000}", [double]$x) }
      $out += ("WARNING: speed prefill - by the medians the engine spent {0} s on the {1} prompt tokens of prefill_32k and {2} s on the {3} of prefill_2k: less than twice the time for {4} times the tokens. Nothing is decided from this: every repetition stays valid and the medians are reported as computed. An engine that reads both prompts spends several times longer on the long one; these counters are what a prompt that was not read again (a cache) looks like, or a fixed cost that outweighs the reading. Look at meta.counters in the rows of speed_run {5} before a prefill median is used" -f (& $sec $tb), [int]$nb, (& $sec $ta), [int]$na, (Format-Speed ($nb / $na)), $Run)
    }
  }
  return $out
}

# One results file holds one layout and one spelling of a model, as everywhere in the set: every speed
# row has a sample index. Looked at before anything is started.
$resume = Get-BenchResume -ResFile $resF -Sampling "speed" -Sampled $true -Tier "speed" -Model $Model
$refuse = Get-BenchResumeRefusal $resF $resume $true $Model
if ($refuse) { Say ($refuse + $(if ($DryRun) { "; a run would not start" } else { "; nothing was started" })); return }

$srvFile = Join-Path $bench "llamacpp_path.txt"
$srv = if (Test-Path $srvFile) { ([string](Get-Content $srvFile -Raw)).Trim() } else { "" }
$srvArgs = @("-m", $Gguf, "--ctx-size", "$SpeedCtx", "--flash-attn", "on", "--cache-type-k", "q8_0", "--cache-type-v", "q8_0",
  "--n-gpu-layers", "99", "--host", "127.0.0.1", "--port", "8080", "--jinja", "--reasoning-format", "none", "-np", "1")
$ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
# one id per invocation: the time it started and six random hex digits (two runs can start in the same second)
$runId = (Get-Date -Format "yyyyMMdd-HHmmss") + "-" + [guid]::NewGuid().ToString("N").Substring(0, 6)

if ($DryRun) {
  $gpu = Get-BenchGpuState
  $bytes = if ($Devices -ne "auto") { [double]0 } elseif ($engine -eq "ollama") { Get-OllamaModelBytes $Model } else { Get-GgufBytes $Gguf }
  $sel = Select-BenchDevices $Devices $bytes $SpeedCtx $(if ($engine -eq "ollama") { $KvType } else { "q8_0" }) $gpu -Nominal -Model $Model -BenchDir $bench
  Write-Output ("DRYRUN bench_speed.ps1  model={0}  engine={1}  definition={2}  context={3}  repetitions={4}" -f $Model, $engine, $SpeedSet, $SpeedCtx, $Repeats)
  Write-Output "DRYRUN nothing is started, stopped, requested or written in this mode"
  Write-Output ("DRYRUN rows -> {0}   log -> {1}   ALL DONE line: 'ALL DONE speed {2}'" -f $resF, (Split-Path $logF -Leaf), $Model)
  Write-Output ("DRYRUN gpu now: {0}" -f $(if ($gpu.ok) { $gpu.vram + "  (nvidia-smi index, MiB used)" } else { "nvidia-smi unavailable - nominal $($script:BenchBigCardNominalFreeMiB) MiB free on GPU 1 assumed for this printout only; a real run that cannot read nvidia-smi uses both cards" }))
  Write-Output ("DRYRUN devices for context {0}: requested={1} -> CUDA_VISIBLE_DEVICES={2} [{3}] - {4}" -f $SpeedCtx, $Devices, $sel.devices, (Get-BenchGpuLabel $sel.devices), $sel.why)
  $have = Read-SpeedSets $resF
  $doneRun = @($have.Keys | Where-Object { Test-SpeedSetComplete $have[$_] }) | Select-Object -Last 1
  if ($doneRun -and (-not $Force)) { Write-Output ("DRYRUN a complete set for this model under these conditions (engine {2}, devices asked for {3}, {4}) is in {0} (speed_run {1}); a run would measure nothing without -Force" -f (Split-Path $resF -Leaf), $doneRun, $engine, $Devices, $SpeedSame) }
  foreach ($w in @(Get-SpeedOtherLines $resF)) { Write-Output ("DRYRUN " + $w) }
  $ord = 0
  foreach ($t in $SpeedTests) {
    $ord++
    $pp = New-SpeedPrompt $t $runId 1 $ord
    $body = New-SpeedBody $t "(the prompt described on the line above)"
    Write-Output ("DRYRUN {0}: {1} x POST {2} (timeout {3} s) - prompt of {4} words, {5} characters{6}, sha256 of its fixed part {7}; begins: {8}" -f $t.id, $Repeats, $(if ($engine -eq "ollama") { "http://127.0.0.1:11434/api/generate" } else { "http://127.0.0.1:8080/v1/chat/completions" }), $SpeedTimeout, $pp.words, $pp.prompt.Length, $(if ($t.measure -eq "prefill") { ", estimated $($pp.estimate) tokens" } else { "" }), (Get-SpeedSha $pp.fixed), (($pp.prompt.Substring(0, [Math]::Min(110, $pp.prompt.Length))) -replace "`n", " / "))
    Write-Output ($body | ConvertTo-Json -Compress -Depth 6)
    if ($t.measure -eq "decode") { Write-Output ("DRYRUN {0}: a repetition counts when {1} to {2} tokens were generated and the engine reports that the token limit ended the generation ({3}){4}" -f $t.id, $SpeedDecodeMin, $SpeedDecodeMax, ($SpeedLengthStops -join " / "), $(if ($engine -eq "ollama") { "; Ollama has no ignore_eos - a model that ends its answer earlier has no decode figure" } else { "; ignore_eos is sent" })) }
  }
  return
}

# A model that already has a complete set under these conditions is not measured again.
$have = Read-SpeedSets $resF
$doneRun = @($have.Keys | Where-Object { Test-SpeedSetComplete $have[$_] }) | Select-Object -Last 1
if ($doneRun -and (-not $Force)) {
  Log ("ALREADY MEASURED {0}: {1} holds a complete set (speed_run {2}, engine {3}, devices asked for {4}, {5}); nothing was started. -Force measures again" -f $Model, (Split-Path $resF -Leaf), $doneRun, $engine, $Devices, $SpeedSame)
  foreach ($w in @(Get-SpeedOtherLines $resF)) { Log $w }
  foreach ($w in @(Get-SpeedSpreadLines $have[$doneRun] $doneRun)) { Log $w }
  Log ("SPEED {0} [speed_run {1}]: {2}" -f $Model, $doneRun, (Format-SpeedSummary $have[$doneRun]))
  Log ("ALL DONE speed {0}" -f $Model)
  return
}
if ($engine -eq "llama.cpp") {
  if ((-not $srv) -or (-not (Test-Path $srv))) { Log "LCPP_MISSING: llama-server path not found (run install_llamacpp.ps1)"; return }
  if (-not (Test-Path $Gguf)) { Log "GGUF_MISSING $Gguf"; return }
}

$T0 = Get-Date
# GPU lock (audit #16): record this process as the owner of the lock it runs under, before the stand is touched.
Log (Register-BenchLockOwner $bench ("bench_speed.ps1 " + $Model))
Log ("run mode: runner_set={0} speed definition={1} engine={2} context={3} repetitions={4} speed_run={5} results={6}" -f $script:BenchRunnerSet, $SpeedSet, $engine, $SpeedCtx, $Repeats, $runId, (Split-Path $resF -Leaf))
foreach ($w in @(Get-SpeedOtherLines $resF)) { Log $w }

# ---- place the model once ---------------------------------------------------------------------------
$loadS = $null
if ($engine -eq "ollama") {
  $P = New-BenchOllamaPlacement -Model $Model -Requested $Devices -KvType $KvType -BenchDir $bench -OllamaExe $ollama -Log ${function:Log}
  $sel0 = Enter-BenchOllamaPlacement $P $SpeedCtx
  if (-not $P.up) { Log "SERVE_FAILED: ollama serve did not answer within 60 s - aborting (no rows written)"; $null = Reset-BenchOllama $P; return }   # 2.5.t: not reported as PULL_FAILED any more
  Log ("devices: requested={0} using={1} [{2}] - {3}; idle vram(MiB): {4}" -f $Devices, $P.cur, (Get-BenchGpuLabel $P.cur), $sel0.why, $P.vramIdle)
  function Has-Model($have, $m){ $b = $m -replace ':latest$',''; foreach ($h in $have) { if (($h -eq $m) -or (($h -replace ':latest$','') -eq $b)) { return $true } }; return $false }
  $tags = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
  if (-not (Has-Model $tags $Model)) {
    Flush ([ordered]@{ phase="pull"; model=$Model; updated=(Get-Date -Format HH:mm:ss) }); Log "pulling $Model"
    try { Invoke-RestMethod "http://127.0.0.1:11434/api/pull" -Method Post -Body ((@{ name = $Model; stream = $false }) | ConvertTo-Json) -ContentType "application/json" -TimeoutSec $script:BenchPullTimeoutSec | Out-Null } catch { Log ("pull ERROR: " + $_.Exception.Message) }
    $tags = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
  }
  if (-not (Has-Model $tags $Model)) { Log "PULL_FAILED $Model - not in tags after pull; aborting (no rows written)"; Flush ([ordered]@{ phase="pull_failed"; model=$Model }); $null = Reset-BenchOllama $P; return }   # Reset: 2.5.s
  Sync-BenchOllamaModelSize $P
  Update-BenchOllamaPlacement $P $SpeedCtx
  # An empty prompt loads the model at the context every request will name, and generates nothing.
  function Load-Model {
    $m = [ordered]@{}; $r = $null; $err = $null
    try { $r = Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body ((@{ model = $Model; stream = $false; keep_alive = "15m"; options = @{ num_ctx = $SpeedCtx } }) | ConvertTo-Json -Depth 4) -ContentType "application/json" -TimeoutSec 1800 } catch { $err = Get-BenchCallError $_ }
    $fin = Complete-BenchOllamaCall -P $P -Meta $m -Reply ([pscustomobject]@{ done_reason = "load"; eval_count = 1 }) -CallErr $err -TimedOut $false -Raw ""
    $ls = $null; try { if ($r -and $r.load_duration) { $ls = [math]::Round($r.load_duration / 1e9, 1) } } catch {}
    return @{ err = $err; meta = $m; giveUp = $fin.giveUp; after = $fin.after; load_s = $ls }
  }
  Flush ([ordered]@{ phase="loading"; model=$Model; updated=(Get-Date -Format HH:mm:ss) })
  $ld = Load-Model
  if ($ld.giveUp) {
    # auto put the model on one card and it does not sit there in full: both cards, before anything is timed
    $P.fallbackWhy = "load: " + $ld.giveUp; $P.forceBoth = $true
    Log ("AUTO-FALLBACK load: {0} with devices={1}; restarting on {2} (nothing had been timed)" -f $ld.giveUp, $P.cur, $script:BenchBothCards)
    Stop-BenchServers; Start-BenchOllamaServe $P $script:BenchBothCards
    $ld = Load-Model
  }
  if ($null -ne $ld.err) { Log ("LOAD_FAILED $Model - " + $ld.err + "; aborting (no rows written)"); Log (Format-BenchVramFreed (Reset-BenchOllama $P)); return }
  if ($ld.after.placement) { Log ("WARNING: " + $ld.after.placement) }
  $loadS = $ld.load_s
  Log ("model loaded; vram(MiB): {0}; on GPU: {1}%{2}" -f $ld.meta["vram_after_load"], $ld.meta["gpu_pct"], $(if ($null -ne $loadS) { "; load " + (Format-Speed $loadS) + " s" } else { "" }))
} else {
  $P = New-BenchLcppPlacement -Model $Model -Gguf $Gguf -Requested $Devices -Ctx $SpeedCtx -SrvExe $srv -SrvArgs $srvArgs -BenchDir $bench -Log ${function:Log} -What "speed" -Polls 300
  $P.ggufDecl = Get-BenchGgufSampling $Gguf
  Flush ([ordered]@{ phase="loading"; model=$Model; updated=(Get-Date -Format HH:mm:ss) })
  $null = Enter-BenchLcppPlacement $P
  if (-not $P.up) { Log "SERVER_FAILED to start (see lcpp_err.log)"; return }
}
$rel = if ($srv) { try { Split-Path (Split-Path $srv -Parent) -Leaf } catch { "?" } } else { "?" }
# One generation before anything is timed (external audit 2.5.m, 2026-12-11): the first request a freshly
# loaded model serves pays for one-time work - kernels compiled or chosen, buffers allocated, caches
# filled - and until then that cost went into repetition 1 of the first test. The warm-up asks for a
# few tokens on a short prompt of its own (no measured prompt is cached by it), is never stored, and
# every row says whether it went through (meta.warmup).
$SpeedWarmupPrompt = "WARM-UP request before the measurement. Reply with one short sentence about libraries."
$warmBody = $(if ($engine -eq "ollama") { @{ model = $Model; prompt = $SpeedWarmupPrompt; stream = $false; options = @{ temperature = 0; num_ctx = $SpeedCtx; num_predict = 8 } } }
              else { @{ messages = @(@{ role = "user"; content = $SpeedWarmupPrompt }); max_tokens = 8; temperature = 0 } })
$warmed = $false
try {
  $wu = $(if ($engine -eq "ollama") { "http://127.0.0.1:11434/api/generate" } else { "http://127.0.0.1:8080/v1/chat/completions" })
  $wr = Invoke-RestMethod $wu -Method Post -Body (ConvertTo-BenchAsciiJson ($warmBody | ConvertTo-Json -Depth 6)) -ContentType "application/json" -TimeoutSec $SpeedTimeout
  $warmed = (-not (Get-BenchReplyProblem $wr $engine))
} catch { Log ("WARM-UP failed: {0} - the measurement goes on; its rows say meta.warmup = false" -f $_.Exception.Message) }
Log ("warm-up before the measurement: {0}" -f $(if ($warmed) { "done (8 tokens, not stored)" } else { "FAILED" }))
# the devices the measurement runs on - kept aside: after the measurement the stand is reset, and
# what the idle daemon is left on (both cards) is not where anything was timed
$devUsed = [string]$P.cur
$placement = $(if (@($devUsed -split ",").Count -eq 1) { "one card" } else { "both cards given" })

# ---- the measurement --------------------------------------------------------------------------------
$aborted = ""
$total = $Repeats * $SpeedTests.Count; $n = 0
for ($rep = 1; ($rep -le $Repeats) -and (-not $aborted); $rep++) {
  foreach ($t in $SpeedTests) {
    $n++
    Flush ([ordered]@{ phase="measure"; model=$Model; test_id=$t.id; sample=$rep; idx=$n; total=$total; speed_run=$runId; updated=(Get-Date -Format HH:mm:ss) })
    $pp = New-SpeedPrompt $t $runId $rep $n
    $bh = New-SpeedBody $t $pp.prompt
    $sent = Read-BenchSent $bh
    if ($engine -eq "ollama") {
      $meta = Repro-Meta $Model $SpeedCtx ([int]$t.predict) $sent.temp -TopP $sent.top_p -TopK $sent.top_k -Devices $P.cur -DevicesRequested $Devices -VramIdle $P.vramIdle -ProtocolVersion $script:BenchRunnerSet -Samples $Repeats
      Add-BenchPlacementMeta $P $meta
    } else {
      $meta = New-BenchLcppMeta -P $P -Release $rel -NumPredict ([int]$t.predict) -Sent $sent -Samples $Repeats
    }
    $meta["sampling"] = "speed"
    $meta["speed_set"] = $SpeedSet; $meta["speed_run"] = $runId; $meta["measure"] = $t.measure; $meta["speed_ctx"] = $SpeedCtx; $meta["timeout_s"] = $SpeedTimeout
    $meta["placement"] = $placement
    $meta["prompt_words"] = $pp.words; $meta["prompt_chars"] = $pp.prompt.Length; $meta["prompt_sha256"] = (Get-SpeedSha $pp.fixed)
    if ($t.measure -eq "prefill") { $meta["prompt_tokens_estimated"] = $pp.estimate; $meta["nonce"] = $pp.nonce }
    else { $meta["decode_window"] = ("{0}..{1}" -f $SpeedDecodeMin, $SpeedDecodeMax); if ($bh.Contains("ignore_eos")) { $meta["ignore_eos"] = [bool]$bh["ignore_eos"] } }
    if ($null -ne $loadS) { $meta["load_s"] = $loadS }
    $meta["warmup"] = $warmed
    $rec = [ordered]@{ tier = "speed"; model = $Model; test_id = $t.id; sampling = "speed"; sample = $rep; measure = $t.measure; ok_http = $false
                       prompt_tok_s = 0; tok_s = 0; prompt_tokens = 0; eval_count = 0; total_s = 0; response = ""; meta = $meta }
    $r = $null; $callErr = $null; $raw = ""; $timedOut = $false
    $body = ConvertTo-BenchAsciiJson ($bh | ConvertTo-Json -Depth 6)
    try {
      if ($engine -eq "ollama") {
        $r = Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body $body -ContentType "application/json" -TimeoutSec $SpeedTimeout
        $raw = [string]$(if ([string]::IsNullOrWhiteSpace($r.response)) { $r.thinking } else { $r.response })
      } else {
        $r = Invoke-RestMethod -Uri "http://127.0.0.1:8080/v1/chat/completions" -Method Post -Body $body -ContentType "application/json" -TimeoutSec $SpeedTimeout
        $msg = $r.choices[0].message
        $raw = [string](Get-BenchLcppText $msg).text   # blank content is no content (2.5.c)
      }
    } catch { $callErr = Get-BenchCallError $_; $timedOut = Test-BenchTimeout $_ }
    $note = @(); $pEval = $null     # $pEval: prompt tokens the engine EVALUATED (llama.cpp reports them apart from the count)
    $decN = $null                   # $decN: the tokens the decode rate was measured over (the numerator of tok_s)
    if ($null -ne $callErr) { $rec.response = "ERROR: " + $callErr; $note += "the call failed" }
    else {
      $rec.ok_http = $true; $rec.response = $raw
      if ($engine -eq "ollama") {
        try { $rec.prompt_tokens = [int]$r.prompt_eval_count } catch {}
        try { $rec.eval_count = [int]$r.eval_count } catch {}
        try { if ($r.prompt_eval_duration -gt 0) { $rec.prompt_tok_s = [math]::Round($r.prompt_eval_count / ($r.prompt_eval_duration / 1e9), 1) } } catch {}
        try { if ($r.eval_duration -gt 0) { $rec.tok_s = [math]::Round($r.eval_count / ($r.eval_duration / 1e9), 1); $decN = [int]$r.eval_count } } catch {}
        try { $rec.total_s = [math]::Round($r.total_duration / 1e9, 1) } catch {}
        $meta["counters"] = [ordered]@{ prompt_eval_count = $r.prompt_eval_count; prompt_eval_duration_ns = $r.prompt_eval_duration; eval_count = $r.eval_count; eval_duration_ns = $r.eval_duration; load_duration_ns = $r.load_duration; total_duration_ns = $r.total_duration }
      } else {
        try { $rec.prompt_tokens = [int]$r.usage.prompt_tokens } catch {}
        try { $rec.eval_count = [int]$r.usage.completion_tokens } catch {}
        try { if ($r.timings.prompt_ms -gt 0) { $rec.prompt_tok_s = [math]::Round($r.timings.prompt_n / ($r.timings.prompt_ms / 1000.0), 1) } } catch {}
        try { if ($r.timings.predicted_ms -gt 0) { $rec.tok_s = [math]::Round($r.timings.predicted_n / ($r.timings.predicted_ms / 1000.0), 1); $decN = [int]$r.timings.predicted_n } } catch {}
        try { $rec.total_s = [math]::Round((($r.timings.prompt_ms + $r.timings.predicted_ms) / 1000), 1) } catch {}
        try { if ($null -ne $r.timings.prompt_n) { $pEval = [int]$r.timings.prompt_n } } catch {}
        $meta["counters"] = [ordered]@{ prompt_tokens = $r.usage.prompt_tokens; prompt_n = $r.timings.prompt_n; prompt_ms = $r.timings.prompt_ms; completion_tokens = $r.usage.completion_tokens; predicted_n = $r.timings.predicted_n; predicted_ms = $r.timings.predicted_ms }
      }
    }
    # where it ran, measured while the model is still loaded
    if ($engine -eq "ollama") {
      $fin = Complete-BenchOllamaCall -P $P -Meta $meta -Reply $r -CallErr $callErr -TimedOut $timedOut -Raw $raw
      $meta["cards_holding_model"] = (Get-SpeedCardsHolding $P.idle $fin.after.gpu)
      if ($fin.after.placement) { $note += $fin.after.placement }
      # part of the model on the CPU is a condition of the measurement, not an error in it: the row is
      # labelled, not invalidated (external audit 2.5.n, 2026-12-11)
      try { $gp = [int]$meta["gpu_pct"]; if (($gp -ge 0) -and ($gp -lt 100)) { $meta["speed_condition"] = ("cpu_offload: {0}% of the model on GPU" -f $gp) } } catch {}
    } else {
      if ($null -eq $callErr) { $am = Get-BenchLcppAfterCall -Reply $r -Text $raw; foreach ($k in @($am.Keys)) { $meta[$k] = $am[$k] } }
      # memory of another server on a card this one was not given: the same warning as an Ollama row
      # gets from Complete-BenchOllamaCall, which until 2026-12-11 a llama.cpp row did not (2.5.n)
      if ($P.placementNote) { $note += $P.placementNote }
      if (-not $meta.Contains("done_reason")) { $meta["done_reason"] = "" }
      $gNow = Get-BenchGpuState
      $meta["cards_holding_model"] = (Get-SpeedCardsHolding $P.idle $gNow)
    }
    # is this repetition a measurement?
    if ($null -eq $callErr) {
      if ($t.measure -eq "prefill") {
        if (-not ($rec.prompt_tok_s -gt 0)) { $note += "the engine sent no prompt counters" }
        if ($rec.prompt_tokens -lt (0.5 * $pp.estimate)) { $note += ("the engine counted {0} prompt tokens for a prompt estimated at {1}: it did not read the whole prompt (a cache, or a prompt cut to fit the context)" -f $rec.prompt_tokens, $pp.estimate) }
        if ($rec.prompt_tokens -ge ($SpeedCtx - [int]$t.predict)) { $note += ("the engine counted {0} prompt tokens in a context of {1}: the prompt may have been cut" -f $rec.prompt_tokens, $SpeedCtx) }
        if (($null -ne $pEval) -and ($rec.prompt_tokens -gt 0) -and ($pEval -lt (0.9 * $rec.prompt_tokens))) { $note += ("the engine evaluated {0} of {1} prompt tokens: the rest came from a cache" -f $pEval, $rec.prompt_tokens) }
      } else {
        # the count the rate is of (where the engine sent no generation timing: the count of the reply),
        # and the engine's word for why it stopped - both go into the row, valid or not
        if ($null -eq $decN) { $decN = [int]$rec.eval_count }
        $stop = Get-SpeedStop $r
        $meta["decode_tokens"] = $decN; $meta["decode_stop"] = $stop
        if (-not ($rec.tok_s -gt 0)) { $note += "the engine sent no generation counters" }
        $bad = Test-SpeedDecode $decN $stop
        if ($bad) { $note += $bad }
        # the row's eval_count and the count the rate is of must be one number: the window is a statement about both.
        # A reply that names no count of its own (llama.cpp without usage, or with usage 0) is no exception: its
        # row would say eval_count 0 next to a rate measured over 512 tokens.
        if ($decN -ne [int]$rec.eval_count) {
          if ($rec.eval_count -gt 0) { $note += ("the engine gave two token counts for one generation: {0} as the reply's token count and {1} in the timings the rate is computed from" -f $rec.eval_count, $decN) }
          else { $note += ("the reply carries no token count of its own: the row's eval_count is 0, next to {0} in the timings the rate is computed from" -f $decN) }
        }
      }
    }
    $meta["speed_valid"] = ($note.Count -eq 0)
    if ($note.Count) { $meta["speed_note"] = ($note -join "; ") }
    if (-not (Add-BenchRow $resF $rec)) { Log ("ROW NOT WRITTEN !! {0} - {1} could not be opened; the row is in {1}.unwritten" -f $t.id, (Split-Path $resF -Leaf)) }
    Log (("[{0}/{1}] {2} {3} rep {4}/{5}: " -f $n, $total, $Model, $t.id, $rep, $Repeats) + $(if ($t.measure -eq "prefill") { "prefill {0} tok/s, {1} prompt tokens" -f (Format-Speed $rec.prompt_tok_s), $rec.prompt_tokens } else { "decode {0} tok/s, {1} tokens" -f (Format-Speed $rec.tok_s), $(if ($null -ne $decN) { $decN } else { $rec.eval_count }) }) + $(if ($note.Count) { " - NOT VALID: " + ($note -join "; ") } else { "" }))
    if ($null -ne $callErr) {
      # nothing is moved or repeated after a failed call: what was timed so far stays as it is, the set is not complete
      $aborted = ("{0} repetition {1}: {2}" -f $t.id, $rep, $callErr)
      Log ("SPEED ABORTED {0} - {1}. A measurement is one uninterrupted set on one placement; the rows written so far stay in {2} (speed_run {3}) and are no complete set. Run the same command again" -f $Model, $aborted, (Split-Path $resF -Leaf), $runId)
      break
    }
  }
}

Flush ([ordered]@{ phase="done"; model=$Model; speed_run=$runId; elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1); updated=(Get-Date -Format HH:mm:ss) })
$vfin = if ($engine -eq "ollama") { Reset-BenchOllama $P } else { Reset-BenchLcpp $P }   # release GPU memory before signalling ALL DONE
Log (Format-BenchVramFreed $vfin)

# ---- the medians, from the rows this run left in the file --------------------------------------------
$mine = (Read-SpeedSets $resF)[$runId]
if ($null -eq $mine) { $mine = @{} }
$missing = @($SpeedTests | Where-Object { (Get-SpeedRows $mine $_.id).Count -lt $Repeats } | ForEach-Object { "{0} {1}/{2}" -f $_.id, (Get-SpeedRows $mine $_.id).Count, $Repeats })
if ($missing.Count) {
  Log ("SPEED INCOMPLETE !! {0} [speed_run {1}] - valid repetitions: {2}. No median is reported for an incomplete set; NOT signalling ALL DONE" -f $Model, $runId, ($missing -join ", "))
  return
}
$summary = Format-SpeedSummary $mine
$med = [ordered]@{}
foreach ($t in $SpeedTests) { $key = $(if ($t.measure -eq "prefill") { "prompt_tok_s" } else { "tok_s" }); $med[$t.id] = Get-SpeedMedian @((Get-SpeedRows $mine $t.id) | ForEach-Object { [double]$_.$key }) }
Flush ([ordered]@{ phase="done"; model=$Model; speed_run=$runId; engine=$engine; devices=$devUsed; placement=$placement; median_tok_s=$med; elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1); updated=(Get-Date -Format HH:mm:ss) })
foreach ($w in @(Get-SpeedSpreadLines $mine $runId)) { Log $w }
Log ("SPEED {0} [speed_run {1}, {2}, devices={3} ({4}), context {5}]: {6}" -f $Model, $runId, $engine, $devUsed, $placement, $SpeedCtx, $summary)
Log ("ALL DONE speed {0}" -f $Model)
