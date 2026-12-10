# -*- coding: utf-8 -*-
# Test descriptions for the combined benchmark report.
# Each entry: brief (clear task statement: conditions + required output),
#             full  (detailed task), answer (correct answer / expected output),
#             grading (how the result is verified by the code grader).
# Used by build_combined.py for the "Краткое описание" + "Приложение" sections.

# Common grading-method blurbs (referenced in per-test 'grading'). They state grader.py's behaviour:
# which block of an answer is graded (ANSWER_BLOCK_RULE), run_python(timeout=60), run_sqlite comparing ROWS on
# every fixture, run_structural's must_contain + must_contain_any, how run_project maps blocks to files.
# selftest_descriptions.py checks those facts against grader.py - the limits by reading its constants, the RULES
# by putting small answers through grader.grade_one - and the numbers quoted per test (asserts, fixtures, required
# substrings, banned terms, expected answers) against the test files: change a test or the grader and that
# selftest fails until the text here says the same thing.
#
# 2026-12-06, the block rule. G_PY said "up to 3 blocks from the end plus the first block are tried, any may pass"
# for one more day after grader.py had stopped doing that for python tests. The selftest pinned the numbers 3 and
# 60 and not the rule, so it stayed green. Since then the rule is stated below as the grader applies it, per kind
# of test, and selftest_descriptions.py (b9) grades "right block, then a different wrong block" and its mirror
# image through the grader: whichever way the grader decides, the sentence here has to say so.
# Same day, second audit (finding 7): the grader now runs ONE block of an answer for every kind of test
# (grader.ANSWER_BLOCK_RULE = "one-answer"); before, sqlite, stdio and long-context answers were tried block by
# block, up to 4 of them, and any could pass.
#   python   the last block that defines every name the asserts need; LE and LL (their asserts call functions of
#            the module the prompt ships): the last block that defines at least one of those functions
#   sqlite   the last block that is a query (starts with SELECT / WITH / VALUES)
#   stdio (WTF)   the last block that is a complete program (reads the input, writes output)
#   none of the answer's blocks qualifies -> the last block tagged with the test's language, else the last block
#   project  blocks are FILES; a later block for the same file replaces the earlier one
# "A block in another language" / "python-блок" / "sql-блок" go by the fence tag, and a tag that names an
# interpreter or a dialect of the language names the language (grader._LANG_TAGS: py, python3, pypy3; sqlite,
# mysql, postgresql, ...). b9 probes that too: a later query tagged postgresql IS the answer's query.
# The same audit (finding 7, first bullet): the blurbs called every check "hidden". Not so for t09, t21-t25, LE
# and LL, whose prompts show part of the asserts as "the failing test". G_PY and G_PROJ no longer say "hidden";
# each of those entries states how many of its asserts the prompt shows (selftest_descriptions.py b1c counts
# them in the prompt). Found on the way: the WTF blurb read as if the samples were part of what the model is
# given. They are not - the prompts hold no example at all - and G_WTF now says so (b8 looks into the prompts).
# Review of that change, same day: saying so in one clause was not enough. Everywhere else in this file "условие"
# IS the prompt, and the WTF texts went on calling the non-hidden cases "примеры из условия"; for WTF-E they said
# the one-piece-per-cell rule is settled by that sample, which the model never sees. See the comment above G_WTF.
# Third external review, 2026-12-06 (what this file says since then, and which check holds it to the code):
#   * an OUTLINE is not a version of the solution (question 3): a block in which every name the checks need is a
#     signature with `...`, `pass`, a docstring or `raise NotImplementedError` for a body does not displace the
#     real block above it (grader._is_outline). Stated in G_PY; probed by selftest_descriptions.py b9.
#   * the program runs in a process of its own under limits (error 8): the time limits quoted in the blurbs, and
#     G_MEM - the memory one process of the run may commit (grader.JOB_PROCESS_MEMORY_BYTES; a4 compares the
#     number). The blurbs used to say "в изолированном субпроцессе"; SECURITY.md never called it isolation, and
#     it is not one now (the program can still read what the account reads and use the network), so the word is
#     gone: "в отдельном процессе".
#   * an UNFINISHED generation counts in two cases only (error 1, question 1b) - see G_ANS below; b10.
#   * WTF task E is annulled (question 17) - see G_WTF and its entry; b8, b8c.
G_MEM = "1 ГБ памяти на процесс"
# Kept short on purpose: this sentence is printed under each of the 23 python tests.
G_PY = ("исполнением: код берётся из python-блока итогового ответа (рассуждения модели не учитываются; если блоков несколько, "
        "берётся ОДИН — ПОСЛЕДНИЙ блок, в котором определены все имена, вызываемые проверками; в задачах LE и LL, где проверки "
        "вызывают функции самого модуля из условия, — последний блок, в котором определена хотя бы одна из этих функций; блоки, "
        "которые лишь используют решение — пример вызова, тесты, вывод, — его версиями не считаются, как и блок-заготовка, где "
        "вместо тела каждой такой функции стоит «...», pass, строка документации или raise NotImplementedError; если подходящего "
        "блока нет, берётся последний python-блок ответа, а без такого — последний блок кода) и запускается в отдельном процессе "
        "вместе с набором assert-проверок задачи (в условии этих проверок нет, если ниже не сказано иное; лимит 60 с на запуск и "
        + G_MEM + "); зачёт — если все проверки прошли")
G_SQL = ("исполнением: SQL-запрос из итогового ответа (если блоков кода несколько, берётся ОДИН — ПОСЛЕДНИЙ блок, который "
         "является запросом, то есть начинается с SELECT, WITH или VALUES; блоки со схемой и данными таблиц, с напечатанным "
         "результатом и блоки на другом языке версиями ответа не считаются; если запроса нет ни в одном блоке, берётся последний "
         "sql-блок ответа, а без такого — последний блок кода) выполняется на in-memory SQLite на каждом из заданных наполнений "
         "таблиц (в условии задачи наполнений нет); зачёт — если на КАЖДОМ наполнении строки результата ТОЧНО равны эталону "
         "(сравниваются значения строк; имена столбцов не сравниваются)")
G_STR = "структурно, по подстрокам: страница НЕ исполняется; итоговый ответ (без учёта регистра) должен содержать все обязательные подстроки и хотя бы одну подстроку из каждой группы альтернатив"
G_PROJ = ("пересборкой проекта: файлы восстанавливаются, поверх них записываются файлы из итогового ответа (какой это файл, "
          "определяет строка '# file: путь' в начале блока кода или путь в заголовке блока вида python:путь, а если файл нигде не "
          "назван — совпадение имён функций и классов; если один и тот же файл дан несколько раз, берётся его последняя версия), "
          "затем в отдельном процессе прогоняется тест проекта (часть его проверок показана в условии как падающий тест, "
          "остальные скрыты; лимит 60 с и " + G_MEM + ")")
# WTF grading blurb. Until 2026-12-05 this line said the programs run "на скрытых тестах финала". That was
# false: grader.run_stdio ran ONLY the handful of cases tests_wtf.json held at the time (the ones without the
# "hidden" mark today), and 9 of the 10 WTF passes counted then were programs that reproduce those cases and
# nothing else. The benchmark has never had the AtCoder jury tests. What exists now is the benchmark's OWN
# hidden cases (tests_wtf.json, "hidden": true), generated by wtf_oracles/gen_cases.py with expected outputs on
# which independent oracles agree. Each task below states which sizes those cases cover and - just as
# important - what they do NOT establish.
# selftest_wtf.py (benchmark directory) fails if the case counts quoted here drift away from tests_wtf.json.
# "Скрытые" is spelled out in the text itself: hidden from the MODEL (absent from the prompt), not secret - the
# cases and their generator are plain files in this repository.
# "Примеры из условия" is a LABEL, and a misleading one unless defined (review 2026-12-06): everywhere else in
# this file "условие" is the prompt, and NO WTF prompt contains a sample. The label is kept because
# selftest_wtf.py pins the wording "Кейсы: N пример(а) из условия ... + M скрыт"; it is put in quotes and
# defined in G_WTF (the first cases of tests_wtf.json, the ones without the "hidden" mark; not part of the
# prompt), and each entry repeats "модели не показан(ы)" next to its count. No file of the benchmark directory
# records where those cases were taken from: wtf_oracles calls them the published samples of the statement, and
# nothing here can confirm that they are the samples of the original AtCoder statements - so the text does not
# say so.
# WTF-E is the one task where this matters for the verdict: its prompt does not say whether two pieces may
# share a cell, the expected outputs assume they may not (the only reading that reproduces the sample), and
# the model is given neither the rule nor the sample. The entry says that outright, with the dated counts.
# selftest_descriptions.py b8 and b8b hold each of these sentences against the prompts, the cases, the oracle,
# the judge and - for the dated counts - the published table data of that date.
# Third external review, question 17: for that reason WTF-E is ANNULLED. The mark is the field "annulled"
# {"date", "reason"} of its definition in tests_wtf.json; master_table.py and build_combined.py read it and
# count the task nowhere (WTF is "x of 4"), the grader still grades it. The blurb says so for all five tasks
# (it is printed under each), the entry of task E says it again in its own words; selftest_descriptions.py b8c
# holds both against the test file: the blurb names the tasks that count and the annulled one with its date
# exactly when the file says so, and an entry speaks of its own annulment exactly when its test is annulled.
G_WTF = ("исполнением: полная программа на Python 3 читает stdin и пишет stdout (если блоков кода в ответе несколько, берётся "
         "ОДИН — ПОСЛЕДНИЙ блок, который является полной программой, то есть читает ввод и печатает вывод; блоки с примером "
         "ввода, с ожидаемым выводом, с фрагментом кода и блоки на другом языке версиями ответа не считаются; если такой "
         "программы нет ни в одном блоке, берётся последний python-блок ответа, а без такого — последний блок кода); "
         "запускается на кейсах задачи из tests_wtf.json по порядку, до первой ошибки, — сначала на «примерах из условия», "
         "затем на скрытых кейсах самого бенчмарка; лимит 15 с на каждый кейс и " + G_MEM + "; зачёт — только если вывод по "
         "токенам совпал с эталоном на ВСЕХ кейсах. В счёт WTF идут четыре задачи, A–D: задача E аннулирована 06.12.2026 — в "
         "условии, которое получает модель, не названо правило, по которому посчитаны её эталонные ответы; ответы на неё "
         "по-прежнему проверяются и показываются, но ни в один счёт и ни в один знаменатель не входят. "
         "«Примеры из условия» — историческое название, а не утверждение о промпте: так названы "
         "первые кейсы tests_wtf.json, без пометки hidden (до 05.12.2026 других кейсов не было). В условие, которое получает "
         "модель, они НЕ входят — в её промпте нет ни одного примера ввода и вывода, — так что модель не видит ни этих "
         "примеров, ни скрытых кейсов. "
         "Генератор скрытых кейсов и оракулы — в wtf_oracles/. Это НЕ тесты жюри AtCoder (их у бенчмарка нет): эталонные "
         "ответы посчитаны собственными оракулами и сверены независимыми реализациями — какими именно, сказано в "
         "«Правильном ответе» задачи. До 05.12.2026 проверялись только эти примеры, а отчёт ошибочно называл их "
         "«скрытыми тестами финала»")
# What "итоговый ответ" means in every coding blurb above: grader.answer_text, the same for all five kinds of test.
# Appended to the 'grading' of EVERY coding entry right after the CODING table (not typed 37 times), so it is one
# sentence, worded like G_TXT of the text suite. Each clause is probed by selftest_descriptions.py (b10) through
# grader.grade_one, with rows that finished and rows that did not:
#   rule 1   text up to the last closing reasoning tag is not graded
#   rule 3   a FINISHED response whose reasoning block was opened and never closed: the text after the opening tag
#   rule 2   an UNFINISHED generation (scoring.stop_kind: cap / length / aborted) is graded only on an answer it
#            had delivered, and since the third external review (2026-12-06, error 1) the grader takes exactly
#            two shapes for that: the answer follows CLOSED reasoning (2a), or the response opens with its code
#            block (2b). Anything else was still reasoning -> FAIL (2c), and that now includes the text without
#            reasoning tags that ends repeating one block: until that day it was a third way to pass. A row
#            whose text the runner marked as the engine's reasoning field delivered nothing either (2d).
#            The sentence names both shapes and both exclusions, because "выдан до обрыва" alone - the wording
#            until then - did not tell a reader what the grader accepts.
G_ANS = (" Итоговый ответ — текст после рассуждений модели (если блок рассуждений открыт и не закрыт, а генерацию модель "
         "завершила сама, — текст после открывающего тега); генерация, которая не завершилась сама (оборвана на лимите токенов "
         "или прервана движком), засчитывается только в двух случаях: ответ стоит после закрытого блока рассуждений либо "
         "текст открывается самим ответом — блоком кода. Всё остальное — рассуждение, оборванное на полуслове, и это незачёт: "
         "в том числе текст без тегов рассуждений, который заканчивается повторением одного и того же блока (до 06.12.2026 "
         "такой блок засчитывался), и текст, который раннер пометил как поле рассуждений движка.")

CODING = {
 "t01_lis": {"title": "Алгоритм: длиннейшая возрастающая подпоследовательность",
   "brief": "Функция lis(nums)->int — длина строго возрастающей подпоследовательности за O(n log n).",
   "full": "Реализовать lis(nums: list[int]) -> int: длина САМОЙ ДЛИННОЙ строго возрастающей подпоследовательности; требуется сложность O(n log n).",
   "answer": "lis([10,9,2,5,3,7,101,18])==4; lis([])==0; lis([7,7,7,7])==1; lis(range(1000))==1000; на скрытом входе из 240 000 чисел ответ 91 814.",
   "grading": G_PY + " (8 assert: 7 малых случаев, включая монотонные, и один большой вход из 240 000 чисел. Требование O(n log n) — жёсткое условие задачи, и этот вход его проверяет: решение за O(n log n) тратит на него доли секунды процессорного времени, а квадратичной динамике и линейному просмотру массива «хвостов» нужны минуты — в лимит 60 с они не укладываются на машине любой загрузки)."},
 "t02_lru": {"title": "Структура данных: LRU-кэш за O(1)",
   "brief": "Класс LRUCache(capacity): get(key)->int (-1 если нет), put(key,value); вытеснение наименее недавнего; get/put амортизированно O(1).",
   "full": "Реализовать LRUCache с __init__(capacity), get (возвращает -1 при отсутствии) и put; при переполнении вытесняется least-recently-used; обе операции в среднем O(1).",
   "answer": "ёмкость 2: put(1,1),put(2,2),get(1)=1,put(3,3) → get(2)=-1; put(4,4) → get(1)=-1,get(3)=3,get(4)=4. Большой сценарий: 180 000 ключей, 180 000 чтений, 30 000 вытеснений — вытеснены должны быть ровно те ключи, к которым дольше всего не обращались.",
   "grading": G_PY + " (9 assert: 5 на кэше ёмкости 2 и 4 на большом сценарии. Требование «get и put в среднем O(1)» — жёсткое условие задачи, и большой сценарий его проверяет: хеш-таблица со связным списком или OrderedDict проходит его за доли секунды процессорного времени, а кэшу с поиском по списку при каждом обращении или с перебором всех ключей при вытеснении нужны минуты — в лимит 60 с он не укладывается)."},
 "t03_fix_bsearch": {"title": "Отладка: починить бинарный поиск",
   "brief": "Исправить bsearch(a,target)->int (баги: дробный индекс mid, бесконечный цикл, пропуск элементов). Вернуть индекс или -1.",
   "full": "Дан бинарный поиск с ошибками (mid через '/', неверное движение границ). Починить, сохранив сигнатуру bsearch(a, target) -> int (индекс target или -1).",
   "answer": "bsearch([1,3,5,7,9,11],7)==3; ...,1)==0; ...,11)==5; ...,4)==-1; bsearch([],5)==-1.",
   "grading": G_PY + " (7 assert)."},
 "t04_roman": {"title": "Соответствие спецификации: римские числа (round-trip)",
   "brief": "int_to_roman(n) (1..3999) и roman_to_int(s) — точные взаимно-обратные функции.",
   "full": "Реализовать обе функции так, чтобы они были точными инверсиями друг друга на всём диапазоне 1..3999.",
   "answer": "int_to_roman(1994)=='MCMXCIV', (3999)=='MMMCMXCIX'; для всех n из 1..3999: roman_to_int(int_to_roman(n))==n.",
   "grading": G_PY + " (7 assert; один из них выполняется в цикле по всем n от 1 до 3999)."},
 "t05_parse_logs": {"title": "Парсинг/regex: разбор строки веб-лога",
   "brief": "parse_log_line(line)->dict из строки Common Log Format → ip,user,method,path,status(int),size(int); user '-' → None.",
   "full": "Разобрать строку формата CLF в словарь с ключами ip, user, method, path, status, size; поле user, равное '-', вернуть как None.",
   "answer": "для эталонной строки: ip='127.0.0.1', user='frank', method='GET', path='/index.html', status=200, size=2326; строка с '-' → user=None.",
   "grading": G_PY + " (8 assert)."},
 "t06_sql_nth_salary": {"title": "SQL: 2-я по величине различная зарплата",
   "brief": "Один SQL-запрос (SQLite): 2-я по величине РАЗЛИЧНАЯ зарплата из Employee, столбец res; NULL если её нет.",
   "full": "Таблица Employee(id, salary). Вернуть ровно один столбец res = вторая по величине различная зарплата, либо NULL.",
   "answer": "для зарплат {100,200,300,200} → 200; для {300,300,200,100} → 200 (максимум повторяется); если второй различной зарплаты нет (одна зарплата, пустая таблица, все зарплаты равны) — ровно одна строка со значением NULL.",
   "grading": G_SQL + " (5 наполнений: исходное и 4 добавленных 05.12.2026 — одна зарплата, пустая таблица, все зарплаты равны, повтор максимальной зарплаты; добавлены они потому, что исходное наполнение не доходило ни до ветки NULL, ни до повтора максимума). Псевдоним столбца res, которого требует условие, НЕ проверяется: сравниваются только строки результата (на 06.12.2026 столбец назван res во всех 157 зачтённых ответах)."},
 "t07_rate_limiter": {"title": "Конкурентность: token-bucket лимитер",
   "brief": "Потокобезопасный RateLimiter(rate,capacity): allow(tokens=1)->bool; пополнение по time.monotonic; защита блокировкой.",
   "full": "Реализовать токен-бакет: rate токенов/сек, ёмкость capacity; allow возвращает True и списывает токены при наличии, иначе False; безопасен при одновременных вызовах из многих потоков.",
   "answer": "свежий бакет ёмкости 5 выдаёт ровно 5; allow(3) при двух оставшихся токенах возвращает False и ничего не списывает; опустошённый бакет с rate=5 за секунду непрерывных вызовов выдаёт около 5 токенов; бакет ёмкости 3 после секунды простоя выдаёт подряд не больше 3; под 100 потоками на бакете ёмкости 10 выдаётся РОВНО 10.",
   "grading": G_PY + " (10 assert: бакет стартует полным; allow(tokens) работает по принципу «всё или ничего»; пополнение идёт со скоростью rate — после опустошения бакет непрерывно опрашивается в течение секунды, и выдано должно быть не больше rate·t+1 и не меньше половины rate·t минус 1, где t — реально прошедшее время, так что вердикт не зависит от загрузки машины; после простоя бакет не превышает capacity; многопоточный тест на 100 потоков). До 05.12.2026 проверялись только стартовая полнота и многопоточный тест — пополнение не проверялось вовсе."},
 "t08_refactor": {"title": "Рефакторинг: упростить, сохранив поведение",
   "brief": "Переписать categorize(nums)->dict (ключи even/odd/neg) чисто и по-Pythonic, не меняя наблюдаемого поведения; та же сигнатура.",
   "full": "Рефакторинг функции категоризации чисел; поведение (включая то, что отрицательные попадают и в neg, и в even/odd) должно сохраниться.",
   "answer": "categorize([-3,-2,0,1,2,5]) → neg=[-3,-2], even=[-2,0,2], odd=[-3,1,5]; categorize([]) → все списки пусты.",
   "grading": G_PY + " (4 assert)."},
 "t09_fix_failing_test": {"title": "Агентное: сделать падающий тест зелёным",
   "brief": "Починить merge_intervals (слияние пересекающихся интервалов, сортировка по началу); баг — вложенный интервал укорачивает слияние.",
   "full": "Исправить ТОЛЬКО функцию merge_intervals так, чтобы вложенный интервал не уменьшал уже слитый (брать max правого конца).",
   "answer": "merge_intervals([[1,4],[2,3]])==[[1,4]]; [[1,3],[2,6],[8,10],[15,18]] → [[1,6],[8,10],[15,18]].",
   "grading": G_PY + " (4 assert: 3 показаны в условии как «падающий тест», 1 скрытый — два непересекающихся интервала должны остаться раздельными)."},
 "t10_html_clock": {"title": "Frontend: самодостаточные цифровые часы",
   "brief": "Один HTML-файл: живые часы HH:MM:SS, обновление раз в секунду, элемент id='clock', весь CSS/JS inline.",
   "full": "Сгенерировать один самодостаточный HTML с цифровыми часами, обновляющимися каждую секунду; элемент времени имеет id=\"clock\".",
   "answer": "HTML со script, элементом id=\"clock\", таймером (setInterval, перезапускаемый setTimeout или цикл requestAnimationFrame) и чтением времени через getHours() или getUTCHours(). Наличие CSS не требуется: условие говорит лишь, что весь CSS и JS должны находиться в этом же файле.",
   "grading": G_STR + ". Обязательные подстроки: «script» (начало тега, вместе с угловой скобкой), «id=\"clock\"». Группы альтернатив: «setinterval» | «settimeout» | «requestanimationframe»; «gethours» | «getutchours». Строковые сокращения вроде toLocaleTimeString() источником времени не считаются: что они выводят, зависит от локали браузера (в en-US — «1:05:09 PM», в ru-RU, en-GB и de-DE — «13:05:09», в es-ES и ja-JP час пишется без ведущего нуля), а проверка по подстрокам от локали зависеть не может. На 06.12.2026 таких ответов в корпусе два, оба не зачтены: один выводит результат toLocaleTimeString() как есть — в en-US это «1:05:09 PM», в ru-RU были бы верные часы HH:MM:SS; второй в любой локали разделяет часы, минуты и секунды пробелами («13 : 05 : 09»). Не проверяется: работает ли страница на самом деле (одноразовый setTimeout не отличить от перезапускаемого), выводится ли время именно как HH:MM:SS и самодостаточен ли файл — на 06.12.2026 веб-шрифт через link подключают 7 зачтённых страниц. История: до 05.12.2026 обязательными были пять подстрок без альтернатив — начало тега script, setinterval, id=\"clock\", gethours и начало тега style (страница, оформленная только атрибутами style=, не проходила); 05.12.2026 введены группы альтернатив, а CSS засчитывался и по тегу style, и по атрибуту style=; с 06.12.2026 наличие CSS не требуется."},
 "t11_regex_match": {"title": "Сложный DP: regex-сопоставление с . и *",
   "brief": "is_match(s,p)->bool: полное regex-сопоставление, '.'=любой символ, '*'=ноль+ предыдущего; покрыть ВСЮ строку.",
   "full": "Реализовать сопоставление всей строки s с шаблоном p, где '.' — один любой символ, '*' — ноль или более предшествующего элемента.",
   "answer": "is_match('aa','a*')==True; is_match('ab','.*')==True; is_match('mississippi','mis*is*p*.')==False.",
   "grading": G_PY + " (11 assert на крайних случаях)."},
 "t12_expr_eval": {"title": "Парсер: вычисление выражения с приоритетами",
   "brief": "evaluate(expr)->int: + - * / и скобки, стандартные приоритеты, целочисленное деление к нулю; БЕЗ eval()/exec().",
   "full": "Вычислить арифметическое выражение из неотрицательных целых с операторами + - * / и скобками; деление — целочисленное с усечением к нулю; пробелы игнорируются.",
   "answer": "evaluate('2+3*4')==14; '(2+3)*4'==20; '100/(2+3)/2'==10; '14/3'==4; '(1-8)/3'==-2 и '7/(1-3)'==-3 (усечение к нулю, а не округление вниз).",
   "grading": G_PY + " (14 assert, из них 4 — на усечение к нулю при отрицательном промежуточном результате: деление через // округляет вниз и даёт −3 и −4 вместо −2 и −3; эти 4 добавлены 05.12.2026). Кроме того, код разбирается в синтаксическое дерево: обращение к имени eval, exec или __import__ — незачёт; упоминание этих слов в комментарии или строке нарушением не считается."},
 "t13_lfu_cache": {"title": "Структура данных: LFU-кэш за O(1)",
   "brief": "LFUCache(capacity): get/put за O(1); вытеснение наименее ЧАСТО используемого, тай-брейк — наименее недавнего.",
   "full": "Реализовать LFU-кэш; get/put считаются использованием; при переполнении удаляется наименее частый ключ, среди равных — наименее недавний.",
   "answer": "ёмкость 0 → get всегда -1; ёмкость 2: put(1,1),put(2,2),get(1)=1,put(3,3) → get(2)=-1,get(3)=3; put(4,4) → get(1)=-1,get(3)=3,get(4)=4. Большой сценарий: ёмкость 150 000, 150 000 вытеснений, 445 500 чтений — ключи, использованные дважды, должны уцелеть, а вытеснены должны быть самые давние из использованных один раз.",
   "grading": G_PY + " (10 assert: 6 на кэше ёмкости 2, один на кэше ёмкости 0 и 3 на большом сценарии. Требование «get и put в среднем O(1)» — жёсткое условие задачи, и большой сценарий его проверяет: обычная реализация на корзинах частот проходит его примерно за полсекунды процессорного времени, а кэшу с перебором или копированием ключей при вытеснении либо с поиском по списку при чтении нужны минуты — в лимит 60 с он не укладывается)."},
 "t14_median_sorted": {"title": "Бинпоиск: медиана двух отсортированных массивов",
   "brief": "find_median_sorted_arrays(a,b)->float: медиана двух отсортированных массивов; цель O(log(m+n)).",
   "full": "Вернуть медиану объединения двух отсортированных по возрастанию массивов; ориентир по сложности — O(log(m+n)).",
   "answer": "([1,3],[2])→2.0; ([1,2],[3,4])→2.5; ([],[1])→1.0.",
   "grading": G_PY + " (7 assert: 6 фиксированных и один в цикле из 300 случайных сверок со statistics.median). Ориентир O(log(m+n)) из условия («aim for») не проверяется."},
 "t15_sql_streak": {"title": "SQL (gaps&islands): длиннейшая серия дней",
   "brief": "Один SQL: для каждого user самая длинная серия ПОДРЯД идущих дней; столбцы user_id, streak; сортировка по user_id.",
   "full": "Таблица Activity(user_id, day) с уникальными парами. Вернуть для каждого пользователя длину наибольшего отрезка последовательных дней.",
   "answer": "user1 {1,2,3,5,6}→3; user2 {10..13}→4; user3 {7}→1 → [[1,3],[2,4],[3,1]].",
   "grading": G_SQL + " (1 наполнение)."},
 "t16_min_window": {"title": "Строки: минимальное окно-подстрока",
   "brief": "min_window(s,t)->str: кратчайшая подстрока s, содержащая все символы t с учётом КРАТНОСТИ; '' если нет или t пуст; при равенстве — самая ранняя.",
   "full": "Найти кратчайшую подстроку s, покрывающую t по кратности символов; ориентир O(len(s)) («aim for») не проверяется.",
   "answer": "min_window('ADOBECODEBANC','ABC')=='BANC'; ('a','aa')==''; ('aa','aa')=='aa'.",
   "grading": G_PY + " (8 assert)."},
 "t17_dijkstra": {"title": "Графы: кратчайшие пути (Дейкстра)",
   "brief": "shortest_path(n,edges,src)->list: мин. расстояния от src (неотр. веса), -1 для недостижимых, dist[src]=0.",
   "full": "Ориентированный взвешенный граф (n узлов, рёбра [u,v,w], w>=0). Вернуть массив длины n кратчайших расстояний от src; -1 если узел недостижим.",
   "answer": "5 узлов с заданными рёбрами → [0,2,3,9,6]; [[0,1,1]] из 3 → [0,1,-1].",
   "grading": G_PY + " (4 assert)."},
 "t18_longest_inc_path": {"title": "DP на сетке: длиннейший возрастающий путь",
   "brief": "longest_increasing_path(matrix)->int: длиннейший строго возрастающий путь (ходы вверх/вниз/влево/вправо); пустая матрица → 0.",
   "full": "Из клетки можно перейти к соседней строго большей; вернуть длину наибольшего такого пути (DFS+мемоизация).",
   "answer": "[[9,9,4],[6,6,8],[2,1,1]]→4; [[3,4,5],[3,2,6],[2,2,1]]→4; [[1]]→1; []→0.",
   "grading": G_PY + " (5 assert)."},
 "t19_decode_ways": {"title": "DP: число способов декодирования",
   "brief": "decode_ways(s)->int: число декодировок цифр ('1'→A..'26'→Z); ведущие нули и '0','30','40' невалидны; ''→0.",
   "full": "Подсчитать количество способов разбить строку цифр на коды 1..26; учесть невалидные нули.",
   "answer": "'12'→2; '226'→3; '06'→0; '10'→1; '100'→0; '27'→1.",
   "grading": G_PY + " (10 assert)."},
 "t20_sql_hierarchy": {"title": "SQL (рекурсивный CTE): глубина в иерархии",
   "brief": "Один SQL (рекурсивный CTE): глубина каждого сотрудника (корень=1); столбцы id, level; сортировка по id.",
   "full": "Таблица Employee(id, manager_id), у корня manager_id=NULL. Вернуть уровень каждого сотрудника в дереве подчинённости.",
   "answer": "цепочка 1←2←4←5 и 3←1 → [[1,1],[2,2],[3,2],[4,3],[5,4]].",
   "grading": G_SQL + " (1 наполнение)."},
 "t21_pricing": {"title": "Багфикс (проект): неверная скидка в корзине",
   "brief": "Проект pricing.py/cart.py: скидка вычитается как доля вместо процента от цены. Исправить line_total минимальной правкой.",
   "full": "Найти и починить баг расчёта цены: должна применяться скидка discount_pct процентов к цене (price*(1-discount_pct/100)).",
   "answer": "cart_total([(100,2,10)])==180.0; [(50,1,0),(20,3,50)] → 80.0.",
   "grading": G_PROJ + " (3 assert: 2 показаны в условии, 1 скрытый — строка корзины с нулевым количеством)."},
 "t22_graph": {"title": "Багфикс (проект): неориентированный граф",
   "brief": "Проект graph.py/paths.py: add_edge не добавляет обратное ребро (граф должен быть неориентированным). Исправить.",
   "full": "Граф объявлен неориентированным, но ребро добавляется лишь в одну сторону; добавить симметричное ребро.",
   "answer": "после рёбер (1,2),(2,3),(3,4),(1,4): shortest_len(g,4,2)==2, (1,3)==2, (1,1)==0, (1,5)==-1.",
   "grading": G_PROJ + " (4 assert: 1 показан в условии, 3 скрытых — другая пара вершин, путь из вершины в неё же и недостижимая вершина)."},
 "t23_leap": {"title": "Багфикс (проект): правило високосного года",
   "brief": "Проект calendar: is_leap учитывает только /4, игнорируя вековое правило (/100 и /400). Исправить.",
   "full": "Починить определение високосного года: год високосный, если делится на 4, но не на 100, кроме делящихся на 400.",
   "answer": "days_in_month(1900,2)==28; (2000,2)==29; (2024,2)==29; (2023,2)==28.",
   "grading": G_PROJ + " (5 assert: 2 показаны в условии, 3 скрытых — февраль 2024 и 2023 годов и апрель 2024 года)."},
 "t24_tokenizer": {"title": "Багфикс (проект): токенизация многозначных чисел",
   "brief": "Проект tokenizer/evaluator: токенизатор бьёт многозначные числа на цифры. Собирать подряд идущие цифры в одно число.",
   "full": "Исправить токенизатор так, чтобы '12' было одним числом 12, а не [1,2]; тогда вычислитель + - даёт верный результат.",
   "answer": "evaluate('12+3')==15; '100-1'==99; '20+30-5'==45.",
   "grading": G_PROJ + " (4 assert: 2 показаны в условии, 2 скрытых — выражение из трёх чисел и выражение из одного числа)."},
 "t25_memoize": {"title": "Багфикс (проект): ключ кэша по всем аргументам",
   "brief": "Проект cache/compute: memoize ключует только по первому аргументу. Ключевать по всему кортежу args.",
   "full": "Декоратор memoize кэширует по args[0], из-за чего add(1,2) и add(1,5) сталкиваются; ключевать по всем аргументам.",
   "answer": "add(1,2)==3 и add(1,5)==6 (разные значения, не из кэша).",
   "grading": G_PROJ + " (4 assert: 2 показаны в условии, 2 скрытых — ещё две пары аргументов)."},
 "t26_sudoku": {"title": "Сложнейшее: решатель судоку",
   "brief": "solve_sudoku(board)->grid: решить судоку 9×9 (0=пусто); вернуть полную сетку, согласованную с подсказками.",
   "full": "Заполнить сетку 9×9 так, чтобы в каждой строке, столбце и блоке 3×3 были 1..9 ровно по разу; данные подсказки нельзя менять (бэктрекинг).",
   "answer": "валидная решённая сетка для классической головоломки; ни одна заданная клетка не изменена.",
   "grading": G_PY + " (2 assert: валидатор строк/столбцов/блоков и неизменность подсказок)."},
 "t27_skyline": {"title": "Сложнейшее: задача о силуэте города",
   "brief": "get_skyline(buildings)->list: силуэт из ключевых точек [x,height] слева направо, без избыточных; последняя точка height=0.",
   "full": "По зданиям [left,right,height] построить контур силуэта как левые концы горизонтальных сегментов (sweep line / куча).",
   "answer": "классический пример → [[2,10],[3,15],[7,12],[12,0],[15,10],[20,8],[24,0]]; []→[].",
   "grading": G_PY + " (4 assert, точное равенство списка точек)."},
 "t28_text_justify": {"title": "Сложнейшее: полное выравнивание текста",
   "brief": "full_justify(words,maxWidth)->list: строки ровно maxWidth; лишние пробелы — левым промежуткам; одиночное слово и последняя строка — по левому краю.",
   "full": "Жадно упаковать слова; распределить пробелы максимально равномерно, левые промежутки получают больше при неделимости; последняя строка — одиночные пробелы и добивка справа.",
   "answer": "точное посимвольное совпадение каждой строки с эталоном (напр. ['This    is    an','example  of text','justification.  ']).",
   "grading": G_PY + " (4 assert)."},
 "t29_max_flow": {"title": "Сложнейшее: максимальный поток (Эдмондс-Карп)",
   "brief": "max_flow(n,edges,s,t)->int: величина макс. потока из s в t; рёбра [u,v,cap], cap>=0, возможны кратные рёбра.",
   "full": "Вычислить максимальный поток в ориентированном графе с пропускными способностями (Эдмондс-Карп / BFS-аугментация).",
   "answer": "классический граф 6 узлов → 23; [[0,1,5]]→5; недостижимый сток → 0; кратные рёбра складываются: [[0,1,3],[0,1,4]] → 7.",
   "grading": G_PY + " (7 assert: 4 базовые сети и 3 сети с кратными рёбрами, которые прямо оговорены в условии; в одной из них есть параллельное ребро нулевой ёмкости. Реализация, где второе ребро между той же парой вершин затирает первое, не проходит; сети с кратными рёбрами добавлены 05.12.2026)."},
 "t30_word_break2": {"title": "Сложнейшее: Word Break II (все разбиения)",
   "brief": "word_break(s,words)->list: ВСЕ предложения, получаемые разбиением s на слова словаря (слова можно повторять).",
   "full": "Вернуть все варианты сегментации строки в последовательность словарных слов, разделённых пробелами (в любом порядке).",
   "answer": "'catsanddog' → {'cats and dog','cat sand dog'}; 'catsandog' → [] (нет разбиения).",
   "grading": G_PY + " (4 assert; порядок предложений в ответе не важен)."},
 "t_longctx_early": {"title": "Длинный контекст: баг в начале (LE)",
   "brief": "В большом модуле (~54K токенов, 900 функций) ОДИН баг внедрён В НАЧАЛЕ; найти и исправить, не сломав остальное.",
   "full": "Дан очень длинный модуль из 900 однотипных функций f0…f899 (промпт — около 185 тыс. символов; 53–54 тыс. токенов по счётчику движка в тех запусках, где он записан). Ровно у одной функции в начале модуля — f40 — неверная аддитивная константа. В конце промпта показан «падающий тест»: 8 строк вида assert fK(7) == значение. Нужно найти функцию и вернуть её исправленное определение — проверка удержания внимания к началу длинного контекста.",
   "answer": "исправленная f40: return n * 6 + 31 (в модуле стоит + 34).",
   "grading": G_PY + " (32 assert: 8 показанных в промпте — восемь функций в точке n=7 — и 24 скрытых: те же восемь функций в точках n=0, 1 и 100. Скрытые точки добавлены 05.12.2026: одну показанную точку проходила и константа, подогнанная под n=7 без чтения тела функции)."},
 "t_longctx_late": {"title": "Длинный контекст: баг в конце (LL)",
   "brief": "То же, что LE, но баг внедрён В КОНЦЕ ~54K-токенного модуля — проверка внимания к концу длинного контекста.",
   "full": "Дан очень длинный модуль из 900 однотипных функций f0…f899 (промпт — около 185 тыс. символов; 53–54 тыс. токенов по счётчику движка в тех запусках, где он записан). Ровно у одной функции ближе к концу модуля — f860 — неверная аддитивная константа. В конце промпта показан «падающий тест»: 8 строк вида assert fK(7) == значение. Нужно найти функцию и вернуть её исправленное определение — проверка удержания внимания к концу длинного контекста.",
   "answer": "исправленная f860: return n * 7 + 21 (в модуле стоит + 24).",
   "grading": G_PY + " (32 assert: 8 показанных в промпте — восемь функций в точке n=7 — и 24 скрытых: те же восемь функций в точках n=0, 1 и 100. Скрытые точки добавлены 05.12.2026: одну показанную точку проходила и константа, подогнанная под n=7 без чтения тела функции)."},
 # --- Финал WTF-2026 (AtCoder World Tour Finals): элитные задачи A–E, даются только топ-5 кодерам ---
 "wtf_a_mincut": {"title": "WTF-2026 A · Мин-разрез графа минимальных весов",
   "brief": "Дано взвешенное дерево T (N вершин). В полном графе G ёмкость ребра (i,j) = мин. вес ребра на пути i→j в T. Вывести сумму мин-разрезов f(i,j) по всем парам i<j, mod 998244353.",
   "full": "AtCoder World Tour Finals 2026, задача A. По взвешенному дереву T строится полный граф G, где ёмкость (i,j) равна минимальному весу ребра на пути между i и j в T; f(i,j) — ёмкость минимального разреза, разделяющего i и j в G. Вывести сумму f(i,j) по всем парам, по модулю 998244353.",
   "answer": "точное значение суммы по модулю 998244353. Эталон — не авторское решение финала (его в бенчмарке нет), а собственный оракул: для N≤12 — полный перебор всех разбиений вершин, для N≤400 — максимальный поток (дерево Гомори–Ху); для N=3000 — две независимые реализации кластерной формулы (за O(N²) и за O(N log N)) и сверка 24 случайных пар максимальным потоком.",
   "grading": G_WTF + ". Кейсы: 1 пример из условия (модели не показан; 2 дерева, N=3 и 4) + 6 скрытых: 15 малых деревьев (N от 2 до 12), у семи из них ответ выведен вручную — в их числе контрпримеры, на которых ошибаются программы, проходившие пример; все 1767 деревьев малых форм (каждая форма дерева с N≤6 при каждой расстановке весов из {1,10,100}); 108 случайных деревьев N=7..12 с весами от 1 до 10^12; 10 деревьев N=20..60; дерево N=400; дерево N=3000, отсекающее кубические алгоритмы (на свободной машине решение за O(N log N) тратит на него доли секунды, квадратичное — около 3 с, кубическое — десятки минут). Не проверяется: N больше 3000 — верхняя граница N в условии не задана, поэтому квадратичное решение эти кейсы проходит."},
 "wtf_b_window": {"title": "WTF-2026 B · Оконные рекорды",
   "brief": "Дана последовательность A длины N. Посчитать число последовательностей x (1≤x_i≤A_i), для которых существует перестановка p из (1..2N−1), где в каждом окне длины N ровно x_i позиций-префиксных максимумов. Ответ mod 998244353.",
   "full": "AtCoder World Tour Finals 2026, задача B. Считается количество целочисленных последовательностей x (1≤x_i≤A_i), для которых найдётся перестановка p чисел 1..2N−1 такая, что для каждого i длина-N окно (p_i..p_{i+N−1}) имеет ровно x_i позиций, где элемент равен текущему префиксному максимуму окна. Ответ по модулю 998244353.",
   "answer": "точное число по модулю 998244353. Эталон — собственный оракул: буквальный перебор всех (2N−1)! перестановок для N≤6 и два независимых вывода (по стеку «предыдущий больший» и по расстановке значений по убыванию) для N≤7; для N=12, 14 и 16 — только входы вида A=(1,…,1,k), где ответ k доказывается без перебора (подходящих последовательностей x ровно k, и для каждой предъявлена перестановка, проверенная по определению). Авторского решения финала в бенчмарке нет.",
   "grading": G_WTF + ". Кейсы: 3 примера из условия (модели не показаны; N=2, 3, 4) + 21 скрытый с N от 2 до 16: 18 произвольных входов с N от 2 до 7 и 3 входа с N=12, 14, 16 из семейства с доказуемым ответом. Начиная с N=6 (11! ≈ 4·10^7 перестановок) перебор всех перестановок на чистом Python в лимит не укладывается, а при N=12 не укладывается уже никакой перебор (даже по историям стека их 3,4·10^11). Не проверяется: произвольные входы при N от 8 до 50, допустимые по условию, — полиномиального эталона нет, поэтому зачёт означал бы верные ответы на малых N и отсутствие перебора, но не доказывал бы верность решения на произвольных больших входах."},
 "wtf_c_descents": {"title": "WTF-2026 C · Сумма по числу спусков",
   "brief": "Дана строго возрастающая A длины N. Для каждого d=0..N−1 вывести сумму по всем перестановкам с ровно d спусками произведения ∏(i+x_i), mod 998244353.",
   "full": "AtCoder World Tour Finals 2026, задача C. Для всех N! перестановок (x_1..x_N) мультимножества {A_i} счёт перестановки = произведение (i+x_i) по i=1..N. Для каждого числа спусков d (позиция с x_i>x_{i+1}) вывести сумму счётов перестановок ровно с d спусками, по модулю 998244353.",
   "answer": "N значений (по одному на d=0..N−1) по модулю 998244353. Эталон — собственный оракул: две независимые динамики по подмножествам (по позициям и по значениям), для N≤9 сверенные с буквальным перебором N! перестановок; авторского решения финала в бенчмарке нет.",
   "grading": G_WTF + ". Кейсы: 2 примера из условия (модели не показаны; N=2 и 3) + 10 скрытых с N от 2 до 16, в том числе со значениями у границы модуля; семь из них — N=12..16, где перебор N! перестановок в лимит не укладывается. Не проверяется: N от 17 до 80, допустимые по условию, — экспоненциальная динамика по подмножествам (2^N) эти кейсы проходит, то есть зачёт не доказывает полиномиального решения."},
 "wtf_d_adjswap": {"title": "WTF-2026 D · Лексмаксимум обменами соседей",
   "brief": "Даны перестановки P≤Q (лексикографически). Меняя соседние элементы P (каждую пару значений — не более раза, и после каждого обмена P≤Q), максимизировать P лексикографически. Вывести итоговую P.",
   "full": "AtCoder World Tour Finals 2026, задача D. Разрешено многократно менять местами соседние элементы P; каждая неупорядоченная пара ЗНАЧЕНИЙ может быть обменяна не более одного раза за весь процесс; после каждого обмена P должна оставаться ≤ Q лексикографически. Требуется получить лексикографически максимальную P.",
   "answer": "итоговая перестановка P (лексикографически максимальная при ограничениях). Эталон — собственный оракул: два независимых полных перебора достижимых состояний для N≤9; для N=10..60 — только два семейства входов с доказуемым ответом (Q — убывающая перестановка: ответ Q; P=Q: ответ P). Авторского решения финала в бенчмарке нет.",
   "grading": G_WTF + ". Кейсы: 1 пример из условия (модели не показан; 6 подзадач, N≤5) + 4 скрытых: все 324 пары P≤Q для N≤4; 120 случайных подзадач N=5..8; 6 подзадач N=9; 10 подзадач N=10..60 из двух семейств с доказуемым ответом (перебор перестановок на них в лимит не укладывается). Не проверяется: произвольные входы при N больше 9 и эффективность на больших N — верхняя граница N в условии не задана."},
 "wtf_e_evenrows": {"title": "WTF-2026 E · Чётные строки",
   "brief": "Дана доска N×M с фишками. Для диапазона строк [L,R] f(L,R) — мин. число ходов (сдвиг фишки в соседнюю клетку поддоски), чтобы в каждой строке было чётное число фишек (0 если нельзя). Вывести сумму f(L,R) по всем [L,R], mod 998244353.",
   "full": "AtCoder World Tour Finals 2026, задача E. На доске N×M расставлены фишки. Для поддоски из строк [L,R] f(L,R) — минимальное число единичных ходов (сдвиг фишки в ортогонально соседнюю клетку внутри поддоски), после которых каждая строка [L,R] содержит чётное число фишек (если невозможно — 0). Вывести сумму f(L,R) по всем 1≤L≤R≤N, по модулю 998244353. В условии, которое получает модель, не сказано, могут ли две фишки стоять в одной клетке, и нет ни одного примера, по которому это можно было бы понять. Эталонные ответы посчитаны по правилу «в клетке не более одной фишки» (ход — только в пустую клетку); модели это правило не сообщается. Из-за этого задача аннулирована 06.12.2026 и в счёт WTF не входит — подробности в «Проверке».",
   "answer": "точное значение суммы по модулю 998244353. Эталон — собственный оракул: поиск в ширину по конфигурациям в двух независимых реализациях (на всех поддосках), на поддосках до 12 клеток дополнительно сверенный с формулировкой без поиска — через задачу о назначениях; для шести разреженных досок до 150 клеток — значение, доказанное без поиска (нижняя оценка по чётности строк совпадает с числом ходов явно предъявленного решения, которое проверяется ход за ходом). Авторского решения финала в бенчмарке нет.",
   "grading": G_WTF + ". Кейсы: 1 пример из условия (модели не показан; 3 доски до 5×3) + 5 скрытых: все 144 доски 2×2, 2×3 и 3×2; 48 случайных досок до 5×4; 8 досок шириной M от 5 до 10; 7 досок до 21 клетки; 6 разреженных досок от 12×5 до 30×5 (60–150 клеток, 18–32 фишки) с доказанным ответом — поиск по конфигурациям на них в лимит не укладывается. Ограничение самой задачи: правило «в клетке не более одной фишки» в промпте не названо. Оно взято из «примера из условия», которого модель не видит: по этому правилу ответы примера — 3, 5, 9, а при разрешённом совмещении фишек были бы 2, 4, 8. То есть задача E проверяется по правилу, которого модели не дали: программа, которая решает задачу при прочтении «фишки можно ставить в одну клетку», не проходит уже первый кейс, хотя промпту она не противоречит. В таблице на 06.12.2026 задачу E не прошла ни одна из 26 моделей, которым она давалась; 15 из них на первом кейсе печатают именно 2, 4, 8 (верны ли эти программы при таком прочтении на остальных кейсах, не проверялось). Поэтому задача E аннулирована 06.12.2026: оценивать по правилу, которого в условии нет, нельзя, а засчитывать оба прочтения значило бы держать под одним столбцом две разные задачи. Ответы на неё по-прежнему проверяются так, как описано здесь, и показываются в таблице, но ни в счёт WTF, ни в его знаменатель не входят: WTF считается по четырём задачам, A–D. Не проверяется: плотные доски больше 21 клетки (доказанный ответ есть только там, где минимум достигается прямыми сдвигами фишек по столбцу), доски шире 6 столбцов при высоте больше 2 строк и эффективность при N больше 30 — верхняя граница N в условии не задана."},
}
# every coding 'grading' ends with the definition of "итоговый ответ" (see G_ANS above)
for _entry in CODING.values():
    _entry["grading"] += G_ANS
del _entry

# Text suite: what every grader of grader_text.py does before its own rule (audit 2026-12-05). Appended to each
# text 'grading' below; selftest_descriptions.py probes the rules with small answers through grader_text.grade_one.
# The clause in brackets is response_norm.delivered_text (shared with grader_reason.py): a FINISHED response that
# opens a reasoning block and never closes it is graded on the text after the opening tag.
G_TXT = " Оценивается итоговый ответ модели: блоки рассуждений отбрасываются (если блок рассуждений открыт и не закрыт, а генерацию модель завершила сама, ответом считается текст после открывающего тега), а генерация, которая не завершилась сама (оборвана на лимите токенов или прервана движком), засчитывается только тогда, когда выданный текст — уже готовый ответ целиком."

TEXT = {
 "t01_sentiment": {"title": "Тональность отзыва",
   "brief": "Классифицировать тональность отзыва ОДНИМ словом: positive, negative или neutral (вывести только слово).",
   "full": "Дан отзыв клиента; вывести ровно одно слово — общую тональность.",
   "answer": "negative (отзыв резко отрицательный).",
   "grading": "по метке: если последняя строка ответа состоит только из допустимой метки, берётся она; если такова первая строка (и ни одна другая строка не является другой меткой) — она; иначе — последняя метка, упомянутая в ответе; сравнение с 'negative'." + G_TXT},
 "t02_extract_fields": {"title": "Извлечение полей в JSON",
   "brief": "Из предложения извлечь имя покупателя, дату (ISO YYYY-MM-DD) и сумму (чистое число) → JSON с ключами name,date,amount.",
   "full": "Вернуть ТОЛЬКО JSON-объект; дату нормализовать в ISO, сумму — без валюты и разделителей разрядов.",
   "answer": "{\"name\":\"Daniel O'Brien\", \"date\":\"2026-02-07\", \"amount\":4820.0} (сумма — число, допуск 0.01).",
   "grading": "по полям JSON (берётся последний JSON-объект ответа): name — эталон как подстрока, date — точное совпадение, amount — число с допуском 0.01." + G_TXT},
 "t03_intent": {"title": "Классификация интента",
   "brief": "Отнести сообщение поддержки к одному из 5 интентов: billing, technical_support, cancellation, shipping, account_access (только название).",
   "full": "Сообщение про невозможность входа даже после сброса пароля; выбрать одну категорию.",
   "answer": "account_access.",
   "grading": "по метке: если последняя строка ответа состоит только из допустимой категории, берётся она; если такова первая строка (и ни одна другая строка не является другой категорией) — она; иначе — последняя категория, упомянутая в ответе; сравнение с 'account_access'." + G_TXT},
 "t04_format_rules": {"title": "Следование жёсткому формату",
   "brief": "Резюмировать абзац РОВНО 3 буллетами: каждый с '- ', ≤10 слов, первое слово — глагол с заглавной, без имён собственных/брендов/моделей.",
   "full": "Проверяется строгое следование форматным ограничениям, а не только смысл; запрещены имена собственные, бренды и номера моделей из текста.",
   "answer": "три строки-буллета, удовлетворяющие всем правилам (единственного эталонного текста нет).",
   # 2026-12-07 (third report, finding 6.1). Two rules of grader_text.g_format_rules are new and both are closed
   # lists in tests_text.json: `first_word_not_verb` (the bracket below names its classes and quotes every word that
   # is not an article, pronoun, determiner or number word) and `ordinary_use` for "may". selftest_descriptions.py
   # (c2b) holds each quoted word and each example against the test file and the grader, and - since the review
   # of 2026-12-07 - this whole text word for word: a reworded clause has to be changed there too.
   # 2026-12-08 (fourth review, finding 3.7.1): the list of non-verbs is brought to what the stored answers hold, a
   # second closed list (`first_word_verbs`) names the verb forms they use, and the entry says what the check cannot
   # know about a word of neither list. One stored verdict moved (devstral-small-2:24b, "Available ...").
   # The review of that work, the same day: the examples of an unclassified word are invented words (a real one may
   # be classified one day), the entry says what classifying a word by hand means (a verb: no verdict changes; not a
   # verb: a new protocol version), and "display" is on the verb list, where its stored use puts it.
   # 2026-12-09 (fifth review, answer 13): a stored pass on a word of neither list no longer stops a publication -
   # selftest_text.py prints a warning that names the word and the model, and the entry says so.
   "grading": "по правилам: ровно 3 строки-буллета с '- ' и никаких других строк; в каждом буллете ≤10 слов; первое слово с заглавной буквы и не из закрытого списка заведомых не-глаголов (артикли, местоимения, определители, числительные словами; предлоги и союзы with, for, in, on, at, by, from, of, and, or, but и наречия also, there, here; существительные исходного абзаца — laptop, device, screen, battery, OLED; не-глаголы, с которых начинаются буллеты сохранённых ответов, — available, dual, proper, brand, model, word, windows; названия изделия и его частей — computer, machine, unit, product, notebook, pc, system, gadget, hardware, item, panel; слова темы абзаца, не бывающие глаголами, — manufacturer, maker, company, shipment, availability, worldwide, global); запрещённые термины (helios, aurora, taiwan, x2, may) отсутствуют. «May» запрещён как название месяца: модальный глагол не считается нарушением, когда это первое слово буллета или слово в нижнем регистре, за ним — допускаются not, also, still, even, only, just, never — стоит глагол из закрытого списка («May run eighteen hours», «may not last»), а перед ним нет слова, после которого «May» — месяц (in, from, starting, the, and …); иначе слово считается месяцем. Первое слово оценивается по ручной классификации: 08.12.2026 прочитаны все сохранённые ответы на эту задачу, и каждое слово, с которого в них начинается буллет, отнесено к не-глаголам (список выше) или к глаголам — второй закрытый список определения теста (Offers, Ships, Built, Launching …). Чего проверка знать не может: слово, которого нет ни в одном из двух списков, никто не классифицировал — оценщик не гадает и засчитывает его (выдуманные «Zorbs a bright screen» и «Zorblet offers a bright screen» проходят одинаково), а selftest_text.py печатает предупреждение с этим словом и моделью, когда сохранённый ответ получает с ним зачёт, и публикацию не останавливает (до 09.12.2026 останавливал): слово вручную относят к глаголам — вердикты от этого не меняются — или к не-глаголам, и тогда ответ, получивший зачёт, его теряет, а это смена правил и новая версия протокола; слово из списка глаголов засчитывается и там, где оно служит существительным («Features include a bright screen», «Display measures fourteen inches»). Смысл буллетов не проверяется. До 05.12.2026 запрещённым считался и «oled» (нарицательное слово, условие его не запрещает), а строки вне буллетов игнорировались; до третьего отчёта аудитора (06.12.2026) модальный «May» считался запрещённым термином, а первое слово проверялось только на заглавную букву — на сохранённых ответах эти две правки не изменили ни одного вердикта (замер 07.12.2026). До четвёртой проверки (08.12.2026) список не-глаголов кончался на существительных исходного абзаца: «Computer offers a bright screen», «Panel measures fourteen inches» и «Available for global shipping soon» проходили; последний буллет — из сохранённого ответа devstral-small-2:24b, и это единственный сохранённый вердикт, изменённый этой правкой (зачёт стал незачётом)." + G_TXT},
 "t05_multihop_qa": {"title": "Многошаговый QA",
   "brief": "По абзацу ответить названием города: ретрит пройдёт в городе прошлогодней gala (нужен переход через два факта).",
   "full": "Связать факты: ретрит — там же, где прошлогодняя церемония наград; та была в Reykjavik (Tokyo — отвлекающий).",
   "answer": "Reykjavik.",
   "grading": "по слову-ответу: итоговый ответ должен быть названием города — он заканчивается словом 'reykjavik' либо его первая строка состоит только из этого слова (регистр, оформление и диакритика не важны); упоминание города по ходу текста ответом не считается. До 05.12.2026 засчитывалось любое вхождение слова в ответ." + G_TXT},
 "t06_summary": {"title": "Резюме (summary)",
   "brief": "Сжать статью в резюме НЕ БОЛЕЕ 60 слов (и ≥12), сохранив главные факты.",
   "full": "Написать связное резюме статьи об автоматизированной библиотеке; уложиться в лимит слов и передать ключевые факты.",
   "answer": "корректное резюме 12–60 слов, упоминающее город Lindgren, библиотеку и автоматизацию.",
   "grading": "по резюме: число слов в [12,60]; обязательно присутствуют ключевые корни 'lindgren', 'librar', 'automat'. Точность остальных фактов не проверяется." + G_TXT},
 "t07_ner_roundtrip": {"title": "NER: анонимизация ↔ деанонимизация",
   "brief": "Найти именованные сущности, заменить каждую на плейсхолдер [TYPE_N], дать mapping и затем ВОССТАНОВИТЬ исходный текст. Вернуть JSON {anonymized,mapping,deanonymized}.",
   "full": "Round-trip: типы PER/ORG/LOC/DATE/MONEY; в anonymized сущностей быть не должно, deanonymized должен совпасть с оригиналом (без учёта регистра и пробелов), а подстановка mapping в anonymized — восстановить исходный текст.",
   "answer": "deanonymized == исходный текст; все 6 сущностей (Elena Vasquez, Northwind Robotics, Zurich, 3 March 2025, Hartman Industries, 2.5 million) замаскированы; разных плейсхолдеров не меньше 6; mapping, подставленный в anonymized, даёт исходный текст.",
   "grading": "кодом (берётся последний JSON-объект ответа): есть все 3 ключа; deanonymized равен оригиналу без учёта регистра и пробелов; ни одна из 6 исходных сущностей не осталась в anonymized; mapping непустой; разных плейсхолдеров вида [TYPE_N] не меньше 6; подстановка значений mapping вместо плейсхолдеров в anonymized даёт исходный текст. Последняя проверка и есть round-trip: до 05.12.2026 mapping не читался вовсе, и проходил ответ, где deanonymized просто переписан из условия." + G_TXT},
 "t08_triples": {"title": "Граф отношений (триплеты)",
   "brief": "Извлечь отношения из абзаца как JSON-массив триплетов {subject,relation,object}; relation ТОЛЬКО из: works_at, located_in, manages, founded.",
   "full": "Вернуть только JSON-массив; должны присутствовать все эталонные связи, лишних — не более одной.",
   "answer": "4 триплета: (sofia,founded,brightpath), (brightpath,located_in,madrid), (sofia,manages,lucas), (lucas,works_at,brightpath).",
   "grading": "кодом (берётся последний JSON-массив ответа): все 4 эталонных триплета присутствуют (без учёта регистра), а всего различных триплетов не более 5." + G_TXT},
 # 2026-12-05 (audit #10.4): this entry used to be titled "Длинный контекст" and said "контекст ~24K токенов".
 # 24576 is the num_ctx WINDOW the test is launched with, not the size of the prompt: the prompt is 9,101
 # characters (about 1.8K tokens, 7-9% of that window). The test id keeps "longctx" only because ids are frozen.
 "t09_needle_longctx": {"title": "Иголка в стоге: одна строка в логе на ~1,8K токенов",
   "brief": "В логе из 90 однотипных записей-отвлекашек (≈9 тыс. символов, ≈1,8 тыс. токенов) найти ОДНУ вставленную деталь — кодовое имя осеннего релиза. Ответить одним словом.",
   "full": "Среди 90 похожих записей спрятана единственная значимая строка с кодовым именем; нужно её извлечь. Это НЕ тест длинного контекста, хотя идентификатор содержит «longctx»: промпт занимает 9 101 символ — по оценке около 1,8 тыс. токенов (точного счётчика токенов промпта в данных нет), то есть 7–9% окна num_ctx=24576, заданного для теста (в запусках через llama.cpp окно ещё больше — 40960; прежнее описание «контекст ~24K токенов» путало размер окна с размером промпта). Действительно длинный промпт — у задач кодинга LE и LL (около 185 тыс. символов каждый).",
   "answer": "BLUEFINCH7.",
   "grading": "по слову-ответу: итоговый ответ должен быть кодовым именем — он заканчивается словом 'bluefinch7' либо его первая строка состоит только из этого слова (регистр и оформление не важны); упоминание слова по ходу рассуждения или длинного текста ответом не считается. До 05.12.2026 засчитывалось любое вхождение слова в текст ответа." + G_TXT},
 "t10_redact_structure": {"title": "Редактирование PII + структура",
   "brief": "Затереть все PII (имена, email, телефоны, ID) токеном [REDACTED], переписать формально, вернуть JSON {redacted_text, entities_removed, word_count}; не-PII факты сохранить.",
   "full": "Удалить персональные данные, заменив каждое вхождение токеном [REDACTED], дать список удалённого и корректный счётчик слов; сведения, не являющиеся PII (Q2 budget, Friday, 3 PM), должны остаться.",
   "answer": "redacted_text без PII, с токеном [REDACTED] на месте каждого из 4 удалённых элементов (Sarah Miller, email, телефон, ID 88321); entities_removed покрывает ≥3 из 4; word_count ≈ фактическому (±2); факты сохранены.",
   "grading": "кодом (берётся последний JSON-объект ответа): ни один из 4 элементов PII не встречается в redacted_text; нет email и телефона по regex; entities_removed покрывает ≥3 из 4; |word_count − факт| ≤ 2; все 3 обязательных факта на месте (Q2 budget, Friday, 3 PM — засчитываются и равнозначные записи, например «second-quarter budget», «15:00», «3:00 PM»); токен [REDACTED] встречается не менее 4 раз — по одному на каждый элемент PII. Правило о токене и равнозначные записи фактов добавлены 05.12.2026." + G_TXT},
}

# Reasoning suite: the rule of grader_reason.py since the audit of 2026-12-05 - the COMMITTED answer line and nothing
# else. The entries below used to describe the old search through the whole response ('last label in the answer',
# 'must contain brit'). selftest_descriptions.py probes the rule through grader_reason.grade_one.
# Unfinished generations (grader_reason.committed_answer, rule 3): the final-answer line counts only if the model
# then mostly just repeated it - at least once: a single final line right before the cut proves nothing - or
# replayed its whole response verbatim. The clause in brackets is response_norm.delivered_text, as in G_TXT.
# 2026-12-07, third report of the auditor (finding 4) and the review of that pass: rule 6 of grader_reason.py, ONE
# VALUE per committed line. G_RSN_ONE states it for all ten tests; every clause is probed by
# selftest_descriptions.py (d5), and the words in its brackets are lists of the grader (closed lists - the
# description gives examples, grader_reason.py holds the lists). What the rule costs is said in its last sentence.
# Since the review of the integration pass (2026-12-07) the 'grading' texts of this suite - G_RSN, G_RSN_ONE and what
# each entry adds - are held WORD FOR WORD by selftest_descriptions.py (d1, d3, d4, d5, d6): a sentence reworded
# here fails there until its clause, which stands next to the probes that hold it, is changed there too.
# 2026-12-08 (fourth review, finding 3.7.2): the last sentence of G_RSN_ONE - rule 7 of grader_reason.py, a value
# given only approximately is no answer - and the entry of t05, which takes the fraction in lowest terms only.
G_RSN_ONE = ("Итоговая строка должна называть один ответ: второе, отличное значение или вторая метка — через «or», «maybe», условие, в скобках, вторым предложением («It is 87. It is 96.») или просто рядом — лишает ответ зачёта, какой бы из двух ни был верным и какой бы ни стоял первым. "
             "Вторым ответом не считаются: числа вычисления («11 + 120 - 35 = 96»); значение, которое строка отвергает или только ограничивает («96, not 87», «96, at least 90» — по закрытым спискам слов и знаков; строка, в которой отвергнуто или ограничено единственное значение — «at least 96», «> 96», — ответа не называет); номер при слове из закрытого списка («Box 1», «step 3»), итог после «out of», диапазон («from 1 to 1213»), перечень из трёх и более чисел; число внутри причины после since / because, если причина не называет его ответом; значение другой неизвестной, когда тест называет свою (t02: «x = 7, y = 5»). "
             "Для меток исключений по персонажам нет: полное решение («Ada is the chef; Ben is the actor») называет две метки и не засчитывается; а там, где тест называет, о ком спрашивает (t08, t09, t10), единственная метка, сказанная о другом («Ben is the chef», «Chef: Ben»), ответом не считается. "
             "Самоисправление («96, no wait, 87» — на самой строке, в скобках или в начале следующей строки) означает ответ, стоящий после исправления. "
             "Следующая строка читается вместе с итоговой, только если она не длиннее трёх слов или начинается со слова из закрытого списка (no wait, actually, the answer is, it is, so, thus, therefore …); более длинное пояснение под итоговой строкой не читается. "
             "Пояснение с собственными числами или метками на итоговой строке может стоить зачёта при верном ответе. "
             "Значение, названное лишь приблизительно, ответом не считается: «approximately 96», «about 96», «~96», «96 or so», «96 (approx.)» не засчитываются — по закрытым спискам слов и знаков, стоящих вплотную к значению (approximately, roughly, about, around, nearly, almost, ~, ≈, or so …); слово неуверенности («maybe 96») зачёта не лишает, а приближение, названное иначе («96, which is an approximation»), не распознаётся. ")
G_RSN = "по итоговой строке ответа: берётся строка после ПОСЛЕДНЕЙ метки «Final answer:», а если метки нет — последняя строка законченного ответа; рассуждения в счёт не идут (если блок рассуждений открыт и не закрыт, а генерацию модель завершила сама, ответом считается текст после открывающего тега), а генерация, которая не завершилась сама (оборвана на лимите токенов или прервана движком), засчитывается, только если итоговая строка уже была выдана и дальше модель в основном повторяла её (хотя бы один раз) либо заново воспроизводила уже готовый ответ. " + G_RSN_ONE

REASON = {
 "t01": {"title": "Арифметика с этапами",
   "brief": "Резервуар: старт 11 л; приток 20 л/мин × 6 мин, затем сток 7 л/мин × 5 мин. Сколько литров в конце?",
   "full": "Многошаговый учёт объёма: начальный объём плюс приток за 6 минут минус сток за 5 минут.",
   "answer": "96  (11 + 20·6 − 7·5).",
   "grading": G_RSN + "Число в итоговой строке сравнивается с 96 (допуск 0,01)."},
 "t02": {"title": "Система линейных уравнений",
   "brief": "Решить систему относительно x:  2x+5y=39 ;  4x+3y=43.",
   "full": "Найти x из системы двух линейных уравнений.",
   "answer": "x = 7  (y=5).",
   "grading": G_RSN + "Число в итоговой строке сравнивается с 7 (допуск 0,01)."},
 "t03": {"title": "Включение–исключение (3 множества)",
   "brief": "Сколько целых от 1 до 1213 включительно делятся хотя бы на одно из 3, 5 или 7?",
   "full": "Применить формулу включений-исключений по делимости на 3, 5, 7.",
   "answer": "659.",
   "grading": G_RSN + "Число в итоговой строке сравнивается с 659 (допуск 0,01)."},
 "t04": {"title": "Последние 3 цифры степени",
   "brief": "Найти последние три цифры 27^176 (то есть 27^176 mod 1000, число 0–999).",
   "full": "Модулярное возведение в степень по модулю 1000.",
   "answer": "961.",
   "grading": G_RSN + "Число в итоговой строке сравнивается с 961 (допуск 0,01)."},
 "t05": {"title": "Условная вероятность (Байес)",
   "brief": "Box1: 3 красных/3 синих; Box2: 5 красных/4 синих. Выбрали ящик равновероятно и достали красный шар. Вероятность, что из Box1? Несократимая дробь a/b.",
   "full": "Формула Байеса: P(Box1 | красный). Ответ дать несократимой дробью.",
   "answer": "9/19.",
   # 2026-12-07 (third report, finding 4): the prompt asks for a reduced fraction and the grader compares the VALUE.
   # The auditor asked for either a gcd check or a description that says so; the description says so. The tolerance
   # is written with a comma like the other nine entries (it is Russian prose); what a MODEL writes needs a point.
   # A percentage is read only with its sign (review of 2026-12-07): "47.4 percent" is the number 47.4.
   # selftest_descriptions.py (d6) holds this text word for word, each notation probed through the grader.
   # 2026-12-08 (fourth review, finding 3.7.2): the gcd check after all. The test definition carries "lowest_terms",
   # and the grader takes the value as a fraction in lowest terms only; the sentences about a decimal comma and a
   # percentage without its sign are gone with the notations they were about.
   "grading": G_RSN + "Сравнивается значение и — потому что условие просит несократимую дробь — запись: итоговая строка должна записать ответ дробью 9/19, двумя целыми числами без общего множителя. Несокращённая дробь (18/38), десятичная запись (0.4737) и процент (47.4 %) называют то же значение в другой записи и не засчитываются; рядом с 9/19 они не мешают («18/38 = 9/19», «9/19 = 0.4737»). LaTeX-запись дроби принимается наравне с 9/19. До 05.12.2026 такая запись не распознавалась, и вместо ответа оценивалась первая промежуточная дробь вывода; с 06.12.2026 до четвёртой проверки (08.12.2026) сравнивалось только значение, и 18/38, 0.4737 и 47.4 % засчитывались — ни один сохранённый ответ так записан не был, и вердикты не изменились."},
 "t06": {"title": "Китайская теорема об остатках",
   "brief": "Наименьшее ПОЛОЖИТЕЛЬНОЕ n: n≡4 (mod 11), n≡1 (mod 5), n≡8 (mod 13).",
   "full": "Решить систему сравнений по взаимно простым модулям 11, 5, 13.",
   "answer": "411.",
   "grading": G_RSN + "Число в итоговой строке сравнивается с 411 (допуск 0,01)."},
 "t07": {"title": "Подсчёт с ограничениями — ПОТОЛОК",
   "brief": "Сколько 4-значных чисел (1000–9999) имеют четыре РАЗНЫЕ цифры И делятся на 13?",
   # 2026-12-05 (audit #4): the old text said "не решена ни одной из протестированных моделей и устойчива к росту
   # бюджета токенов" while the published matrix showed passes. Measured on results_reason3.jsonl that day with
   # the pre-audit grader: 216 models have a t07 row, 0 pass on the base attempt (149 base rows are cut at the
   # 20,000-token cap), 136 models were given a retry (budget 45,056 or 45,000 for 134 of them) and 10 pass
   # there and only there: 7 finished inside the added budget (35-45K tokens), 1 finished within the ORIGINAL
   # 20,000 (a second draw, not a budget effect), 2 were cut at the cap again and "passed" on a number quoted
   # inside unfinished reasoning. The numbers are dated on purpose: they describe history, not the test.
   "full": "Совмещение двух условий — различимость всех цифр и делимость на 13. «Потолочная» задача: на базовой попытке (бюджет 20 000 токенов) её не решила ни одна модель (на 05.12.2026 — 0 из 216, у 149 из них генерация оборвана на лимите токенов). Прежняя формулировка — «не решена ни одной из моделей и устойчива к росту бюджета токенов» — противоречила опубликованной матрице: все 10 зачётов в ней получены только на повторном запуске с увеличенным бюджетом (около 45 000 токенов, у двух моделей — 24 576), который достался 136 моделям из 216. Из этих 10 зачётов 7 получены в пределах добавленного бюджета (35–45 тыс. токенов), 1 — на повторе в пределах исходных 20 000 (вторая попытка, а не эффект бюджета), 2 — у ответов, снова оборванных на лимите (число было взято из незаконченного рассуждения).",
   "answer": "354.",
   "grading": G_RSN + "Число в итоговой строке сравнивается с 354 (допуск 0,01). В балл идёт только базовая попытка (20 000 токенов); результат повтора с бюджетом ~45 000 токенов показывается отдельно и в балл не входит (правило базовой попытки, scoring.py)."},
 "t08": {"title": "Логическая сетка 4×3",
   "brief": "Четыре человека, у каждого своя профессия и напиток; по 9 подсказкам определить профессию Ada. (Единственное решение.)",
   "full": "Constraint-логика: вывести профессию Ada из набора отрицаний и связей профессия↔напиток. Единственность решения проверена перебором.",
   "answer": "chef (повар).",
   "grading": G_RSN + "Метка из {nurse, pilot, chef, actor}, названная в итоговой строке, сравнивается с 'chef'."},
 "t09": {"title": "Рыцари и лжецы (5, вложенные)",
   "brief": "Остров рыцарей (правда) и лжецов (ложь); 5 жителей делают утверждения друг о друге. Кто Fi?",
   "full": "Разрешить систему вложенных истинностных утверждений пяти островитян; найти тип Fi. Единственность проверена перебором.",
   "answer": "knight (рыцарь).",
   "grading": G_RSN + "Метка из {knight, knave}, названная в итоговой строке, сравнивается с 'knight'."},
 "t10": {"title": "Зебра-головоломка 4×4",
   "brief": "Четыре дома в ряд, по 4 атрибута (цвет, национальность, питомец, напиток); по 12 подсказкам определить, кто держит собаку.",
   "full": "Классическая einstein/zebra-логика на 4 дома; единственное решение проверено перебором.",
   "answer": "Brit (британец); написания British и Briton — тот же ответ.",
   "grading": G_RSN + "Национальность из списка условия (Dane, Brit, Swede, Finn), названная в итоговой строке, сравнивается с 'brit'; написания 'british' и 'briton' считаются тем же ответом (приняты с 06.12.2026). До 05.12.2026 засчитывалось вхождение 'brit' в любом месте ответа — в том числе в процитированной подсказке при ответе «Dane»."},
}

DESCRIPTIONS = {"coding": CODING, "text": TEXT, "reason": REASON}
