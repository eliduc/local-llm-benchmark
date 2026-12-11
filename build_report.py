# Legacy one-suite PDF (coding only, June 2026 layout).
#
# Scoring is NOT done here any more. The cells come from master_table.py (master_cells.json):
# the scoring protocol (its version is scoring.PROTOCOL_VERSION, printed in the PDF),
# scoring.score_cell on the BASE attempt, the base tasks that count. This script used to grade
# every row itself and keep the LAST row of a cell - a third rule next to master_table.py's best-of
# and the retry runners' "last wins" - so the same corpus gave three different coding tables.
#
#   python -B master_table.py
#   python -B build_report.py [--out-dir DIR]
import argparse, json, os, re, sys

BENCH = os.path.dirname(os.path.abspath(__file__))
_ap = argparse.ArgumentParser(description="Legacy coding-only PDF, from master_cells.json (the version of the scoring protocol is printed in the PDF).")
_ap.add_argument("--out-dir", default=BENCH, help="where benchmark_report.pdf is written (default: the benchmark directory)")
_ap.add_argument("--data-dir", default=BENCH, help="the directory holding results*.jsonl, tests*.json and master_cells.json")
_ap.add_argument("--cells", default=None, help="coding cells written by master_table.py (default: <data-dir>/master_cells.json)")
_ap.add_argument("--code-dir", default=None, help="the grader / tests version the cells were graded with, if not the one next to the data (see master_table.py --code-dir)")
_ap.add_argument("--allow-stale", action="store_true", help="build even though master_cells.json does not match the current corpus / grader, or records grader crashes")
ARGS = _ap.parse_args()
OUT = os.path.abspath(ARGS.out_dir)
os.makedirs(OUT, exist_ok=True)
if BENCH not in sys.path:
    sys.path.insert(0, BENCH)
import master_table as MT
MT._safe_streams()                 # a message with text the console cannot encode must not stop the build
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont("Body", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Body-Bold", "C:/Windows/Fonts/arialbd.ttf"))
pdfmetrics.registerFont(TTFont("Body-Italic", "C:/Windows/Fonts/ariali.ttf"))
pdfmetrics.registerFont(TTFont("Mono", "C:/Windows/Fonts/consola.ttf"))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic", boldItalic="Body-Bold")

VRAM = {
 "gemma4:12b": (7.0, 7.5), "qwen2.5-coder:14b": (8.4, 10.6),
 "glm-4.7-flash:q4_K_M": (17.7, 19.0), "glm-4.7-flash:q8_0": (29.7, 30.8),
 "nemotron-3-nano:30b": (22.6, 22.6), "qwen2.5:32b": (18.5, 22.5),
 "qwen3-coder:30b": (17.3, 18.5), "qwen3-coder:30b-a3b-q8_0": (30.3, 31.9),
 "qwen3.6:27b-q4_K_M": (16.2, 18.0), "qwen3.6:27b-q8_0": (27.9, 28.0),
 "qwen3.6:35b-a3b": (22.3, 22.0), "qwen3.6:27b-Q6_K(llama.cpp)": (23.7, 24.1),
 "granite4.1:30b": (16.3, 19.0), "lfm2.5": (5.2, 7.0),
 "nemotron-cascade-2:30b": (22.6, 22.6), "north-mini-code-1.0:q4_K_M": (17.3, 17.8),
 "laguna-xs.2:q4_K_M": (21.5, 21.4),
}
# tid -> (краткое имя, подробное описание сути)
DESC = {
 "t01_lis": ("Наибольшая возрастающая подпоследовательность",
   "Реализовать lis(nums) — длину наибольшей строго возрастающей подпоследовательности за O(n log n). Проверяет классический приём (бинпоиск по «хвостам») и аккуратность на краях: пустой список, все элементы равны, строго убывающая последовательность."),
 "t02_lru": ("LRU-кэш",
   "Класс LRUCache с get/put за амортизированное O(1) и вытеснением наименее недавно использованного элемента при переполнении. Проверяет связку двусвязный список + хеш-таблица и правильный порядок вытеснения."),
 "t03_fix_bsearch": ("Отладка бинарного поиска",
   "Дан бинарный поиск с двумя багами (вещественное деление индекса и неверное обновление границ → пропуски элементов и зацикливание). Нужно починить, сохранив сигнатуру. Проверяет чтение чужого кода и поиск off-by-one."),
 "t04_roman": ("Римские числа (туда-обратно)",
   "int_to_roman и roman_to_int должны быть точными взаимно-обратными на всём диапазоне 1..3999. Проверяет корректную обработку вычитательных форм (IV, IX, XL, CM) — прогон по всем 3999 значениям."),
 "t05_parse_logs": ("Парсер логов Common Log Format",
   "Разобрать строку веб-лога в словарь: ip, user, method, path, status (int), size (int); поле user '-' → None. Проверяет работу с регулярными выражениями/разбором структуры. На практике именно здесь спотыкалось большинство MoE-моделей."),
 "t06_sql_nth_salary": ("SQL: вторая по величине зарплата",
   "Один SQLite-запрос, возвращающий 2-ю по величине УНИКАЛЬНУЮ зарплату или NULL, если её нет. Проверяет DISTINCT, сортировку и аккуратную обработку отсутствующего результата."),
 "t07_rate_limiter": ("Потокобезопасный rate-limiter",
   "Класс RateLimiter (token bucket): пополнение токенов по времени, метод allow() расходует токены; должен корректно работать при одновременных вызовах из многих потоков (блокировка). Проверяет понимание конкурентности."),
 "t08_refactor": ("Рефакторинг без смены поведения",
   "Переписать функцию categorize() чисто и по-питоновски, НЕ изменив наблюдаемый результат (в частности, отрицательные числа попадают и в neg, и в even/odd одновременно). Ловушка: «улучшить» код, случайно сломав логику."),
 "t09_fix_failing_test": ("Починить падающий тест (merge intervals)",
   "Дана функция слияния интервалов с багом (вложенный интервал ужимает результат) и набор падающих ассертов. Исправить только функцию так, чтобы тест прошёл. Проверяет отладку по failing-тесту."),
 "t10_html_clock": ("Самодостаточные HTML-часы",
   "Один HTML-файл с живыми цифровыми часами HH:MM:SS, обновлением раз в секунду, весь CSS/JS встроены, элемент времени имеет id=clock. Проверяет генерацию работающего фронтенда."),
 "t11_regex_match": ("Сопоставление с regex (DP)",
   "is_match(s, p) — полное сопоставление строки с шаблоном, где '.' — любой символ, '*' — ноль или более предыдущего элемента. Классический сложный DP с зависимостями между состояниями."),
 "t12_expr_eval": ("Вычислитель арифметических выражений",
   "evaluate(expr): целые, + - * /, скобки, приоритеты, левая ассоциативность, целочисленное деление к нулю; без eval(). Рекурсивный спуск/сортировочная станция — частый источник ошибок области видимости; именно этот тест валил быстрые MoE-кодеры."),
 "t13_lfu_cache": ("LFU-кэш за O(1)",
   "LFUCache с вытеснением наименее ЧАСТО используемого, при равенстве частот — наименее недавно. Сложнее LRU: нужно одновременно вести частоты и порядок внутри каждой частоты, всё за O(1)."),
 "t14_median_sorted": ("Медиана двух отсортированных массивов",
   "find_median_sorted_arrays(a, b) за O(log(m+n)) — бинпоиск по точке разбиения. Проверяется 6 фиксированными кейсами и 300 случайными против statistics.median."),
 "t15_sql_streak": ("SQL: самая длинная серия подряд идущих дней",
   "Для каждого пользователя — длина наибольшего непрерывного отрезка дней (приём gaps-and-islands: группировка по разнице day − ROW_NUMBER). Один из самых хитрых SQL-приёмов с оконными функциями."),
 "t16_min_window": ("Минимальное окно-подстрока",
   "min_window(s, t) — кратчайшая подстрока s, содержащая все символы t с учётом кратности (или пустая строка). Скользящее окно со счётчиками символов и множеством краевых случаев."),
 "t17_dijkstra": ("Кратчайшие пути (Дейкстра)",
   "shortest_path(n, edges, src) для ориентированного взвешенного графа → массив минимальных расстояний от src, −1 для недостижимых вершин. Проверяет приоритетную очередь и обработку недостижимости."),
 "t18_longest_inc_path": ("Самый длинный возрастающий путь в матрице",
   "Длина наибольшего строго возрастающего пути (ходы вверх/вниз/влево/вправо). DFS с мемоизацией — двумерное динамическое программирование."),
 "t19_decode_ways": ("Число расшифровок (decode ways)",
   "decode_ways(s): сколькими способами строку цифр можно декодировать в буквы (1→A … 26→Z). Тонкая обработка нулей и недопустимых пар ('0', '06', '10', '100', '27')."),
 "t20_sql_hierarchy": ("Рекурсивный CTE: глубина в иерархии",
   "Один SQLite-запрос WITH RECURSIVE: для каждого сотрудника — его уровень в дереве подчинения (корень = 1). Проверяет рекурсивный SQL."),
 "t21_pricing": ("Агентный багфикс: цены (2 файла)",
   "Мини-проект pricing.py + cart.py: скидка применяется неверно (вычитается доля процента вместо цена×доля), из-за чего падает тест корзины. Баг — в другом файле, чем тест; модель должна прочитать оба и вернуть исправленный файл."),
 "t22_graph": ("Агентный багфикс: неориентированный граф (2 файла)",
   "graph.py + paths.py: в неориентированном графе add_edge не добавляет обратное ребро, поэтому BFS-расстояния неверны. Нужно понять, что баг в графе, а не в алгоритме поиска."),
 "t23_leap": ("Агентный багфикс: високосный год (2 файла)",
   "calendar_utils.py + scheduler.py: is_leap не учитывает правило веков (1900 — не високосный, 2000 — високосный). Баг проявляется через days_in_month."),
 "t24_tokenizer": ("Агентный багфикс: токенайзер (2 файла)",
   "tokenizer.py + evaluator.py: токенайзер разбивает многозначные числа на отдельные цифры, из-за чего калькулятор считает неверно. (На этом тесте gemma4 «закапывалась» в рассуждения и не выдавала патч.)"),
 "t25_memoize": ("Агентный багфикс: memoize-декоратор (2 файла)",
   "cache.py + compute.py: декоратор memoize кеширует по ПЕРВОМУ аргументу, поэтому add(1,5) возвращает закешированный результат add(1,2). Баг — в декораторе."),
 "t26_sudoku": ("Решатель судоку",
   "solve_sudoku(board) заполняет сетку 9×9 (0 — пусто) бэктрекингом. Проверяется валидность решения (строки/столбцы/квадраты содержат 1..9) и согласованность с исходными подсказками."),
 "t27_skyline": ("Задача о силуэте (skyline)",
   "get_skyline(buildings) → ключевые точки силуэта зданий слева направо. Заметающая прямая + куча высот. Один из самых трудных тестов — валил большинство моделей."),
 "t28_text_justify": ("Полная выключка текста",
   "full_justify(words, maxWidth): жадная упаковка слов в строки точной ширины, равномерное распределение лишних пробелов (левые промежутки получают больше), последняя строка по левому краю. Много мелких правил форматирования."),
 "t29_max_flow": ("Максимальный поток (Эдмондс–Карп)",
   "max_flow(n, edges, s, t) — максимальный поток из s в t. Проверяется в т.ч. на классической сети из CLRS (правильный ответ 23)."),
 "t30_word_break2": ("Word break II — все разбиения",
   "word_break(s, words) → ВСЕ предложения, на которые строку можно разбить словами из словаря (с повторами). Бэктрекинг с мемоизацией."),
 "t_longctx_early": ("Длинный контекст — баг в начале (~54K токенов)",
   "Дан модуль из 900 функций f0..f899 (каждая: умножить на константу и прибавить сдвиг). Ровно у одной функции неверная аддитивная константа — падает тест. Нужно найти и починить именно её. Здесь баг расположен в НАЧАЛЕ модуля. Проверяет удержание внимания в окне ~54 тыс. токенов."),
 "t_longctx_late": ("Длинный контекст — баг в конце (~54K токенов)",
   "То же, что и предыдущий, но багнутая функция — в КОНЦЕ модуля из 900 функций. Сравнение LE и LL показывает, тянется ли внимание модели к началу окна или покрывает весь контекст."),
}
def code(t):
    if "longctx_early" in t: return "LE"
    if "longctx_late" in t: return "LL"
    m = re.match(r"t(\d+)", t); return m.group(1) if m else t
GROUPS = [("Раунд 1 — базовый кодинг (01–10)", "Р1 базовый", ["t01_lis","t02_lru","t03_fix_bsearch","t04_roman","t05_parse_logs","t06_sql_nth_salary","t07_rate_limiter","t08_refactor","t09_fix_failing_test","t10_html_clock"]),
          ("Раунд 2 — сложнее (11–15)", "Р2 сложнее", ["t11_regex_match","t12_expr_eval","t13_lfu_cache","t14_median_sorted","t15_sql_streak"]),
          ("Раунд 3 — сложные алгоритмы (16–20)", "Р3 алго", ["t16_min_window","t17_dijkstra","t18_longest_inc_path","t19_decode_ways","t20_sql_hierarchy"]),
          ("Раунд 4 — агентные багфиксы по нескольким файлам (21–25)", "Р4 агентные", ["t21_pricing","t22_graph","t23_leap","t24_tokenizer","t25_memoize"]),
          ("Раунд 5 — самые сложные, без лимита токенов (26–30)", "Р5 сложнейшие", ["t26_sudoku","t27_skyline","t28_text_justify","t29_max_flow","t30_word_break2"]),
          ("Раунд 7 — длинный контекст ~54 тыс. токенов (LE/LL)", "Р7 длинный контекст", ["t_longctx_early","t_longctx_late"])]

try:
    _blob = MT.load_cells(ARGS.cells, os.path.abspath(ARGS.data_dir), ARGS.code_dir, ARGS.allow_stale, warn=print)
except MT.CellsError as e:
    sys.exit("BUILD FAILED: %s" % e)
order = _blob["base"]          # the scored base tasks; WTF and annulled tests are neither in this report nor in the score
# Rows registered as unranked (models_meta.json -> run_conditions, MT.read_run_conditions): listed
# after the ranked rows, marked, with what differed in their run printed under the matrix.
try:
    _meta = json.load(open(os.path.join(os.path.abspath(ARGS.data_dir), "models_meta.json"), encoding="utf-8"))
except (OSError, ValueError):
    _meta = {}
try:
    _cond = MT.read_run_conditions(_meta)
except MT.DefinitionError as e:     # "unranked" written as something that is neither true nor false
    sys.exit("BUILD FAILED: %s" % e)
_canon = _meta.get("canon") if isinstance(_meta.get("canon"), dict) else {}
def _unranked(m):
    return bool(_cond.get(MT.canon_key(m, _canon), {}).get("unranked"))
cells = {}; models = []
for m, rec in _blob["models"].items():
    got = {t: c for t, c in rec["cells"].items() if t in order}
    if not got: continue
    models.append(m)
    for t, c in got.items(): cells[(m, t)] = c
def _score(m): return sum(cells[(m, t)]["f"] for t in order if (m, t) in cells)
# Equal scores are a tie, listed alphabetically. The old key broke ties by avg tok/s, which was
# measured under different GPU placements and says nothing about quality. The order comes from the
# same function as the positions of the page (MT.rank_groups), so this report cannot grow a
# tie-break of its own again.
OUT_OF = [r["m"] for r in MT.rank_groups([{"m": m} for m in models if _unranked(m)], lambda r: 0, lambda r: r["m"])]
# A model that has not run every base task is not ranked (the protocol: a suite not run in full gets no place). It
# used to be ranked with the complete ones, its missing tasks counted as lost (external audit 5.4, 2026-12-11); now it
# is listed after them, alphabetically, marked † with what it ran.
def _ran(m): return sum(1 for t in order if (m, t) in cells)
INCOMPLETE = [r["m"] for r in MT.rank_groups([{"m": m} for m in models if not _unranked(m) and _ran(m) < len(order)],
                                             lambda r: 0, lambda r: r["m"])]
models = [r["m"] for r in MT.rank_groups([{"m": m} for m in models if not _unranked(m) and m not in INCOMPLETE],
                                         lambda r: _score(r["m"]), lambda r: r["m"])] + INCOMPLETE + OUT_OF

# The group row of the matrix is made from `order`, the base tasks of the cells file: a run of tasks of one group
# under one heading. It used to be the 32 ids of GROUPS, laid over a header made from `order` - with one base task
# annulled the headings slid one column off and ReportLab added a phantom column (external audit 5.4, 2026-12-11).
_GROUP_OF = {t: (g, sh) for g, sh, ids in GROUPS for t in ids}
_unknown = [t for t in order if t not in _GROUP_OF or t not in DESC]
if _unknown:
    sys.exit("BUILD FAILED: base task(s) %s of the cells file are in no group of this report (GROUPS, DESC in build_report.py)"
             % ", ".join(_unknown))
RUNS = []                       # [(group name, short name, [task ids in `order`])], in the order of `order`
for t in order:
    g, sh = _GROUP_OF[t]
    if RUNS and RUNS[-1][0] == g:
        RUNS[-1][2].append(t)
    else:
        RUNS.append((g, sh, [t]))

GREEN = colors.HexColor("#2e7d32"); RED = colors.HexColor("#c62828"); HEAD = colors.HexColor("#263238"); GRP = colors.HexColor("#455a64")
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", fontName="Body-Bold", fontSize=16, spaceAfter=4, leading=19)
H2 = ParagraphStyle("H2", fontName="Body-Bold", fontSize=12, spaceBefore=10, spaceAfter=4, textColor=HEAD, leading=15)
H3 = ParagraphStyle("H3", fontName="Body-Bold", fontSize=9.5, spaceBefore=5, spaceAfter=1, textColor=HEAD, leading=12)
P  = ParagraphStyle("P", fontName="Body", fontSize=8.5, leading=12, spaceAfter=4)
SUB = ParagraphStyle("SUB", fontName="Body", fontSize=8, leading=11, textColor=colors.HexColor("#546e7a"), spaceAfter=6)
CODE = ParagraphStyle("CODE", fontName="Mono", fontSize=6.6, leading=8, spaceAfter=0, textColor=colors.HexColor("#1a1a1a"))

def code_flow(text):
    out = []
    for ln in text.split("\n"):
        s = ln.lstrip(" "); ind = len(ln) - len(s)
        e = "&nbsp;" * ind + escape(s)
        out.append(e if e.strip() else "&nbsp;")
    return Paragraph("<br/>".join(out), CODE)

doc = SimpleDocTemplate(os.path.join(OUT, "benchmark_report.pdf"), pagesize=landscape(A4),
                        leftMargin=8*mm, rightMargin=8*mm, topMargin=9*mm, bottomMargin=8*mm)
S = []
S.append(Paragraph("Бенчмарк локальных LLM для кодинга на <b>GPU-стенде</b> (RTX 5080 16 ГБ + RTX 5090 32 ГБ)", H1))
S.append(Paragraph("Сформировано 19.06.2026. Рантаймы: Ollama 0.30.9 (встроенный движок llama.cpp) и отдельный llama.cpp b9721 (CUDA 12.4) — для строки Q6_K. "
                   "Модели закреплялись за GPU через CUDA_DEVICE_ORDER=PCI_BUS_ID; длинноконтекстные и 48-ГБ прогоны использовали обе карты с Q8 KV-кэшем и flash-attention.", SUB))
S.append(Paragraph("Методика", H2))
S.append(Paragraph("Каждой модели тест подавался одним промптом, а оценка — <b>объективная, исполнением вывода</b>: код на Python запускается против ассертов; "
                   "SQL выполняется на временной БД SQLite; HTML проверяется структурно; в агентных задачах проект пересобирается с правкой модели и запускается его тест; "
                   "в длинноконтекстных — в модуль ~54 тыс. токенов внедрён один баг, проверяется, найден ли и починен ли он. Температура семплинга 0.2 для воспроизводимости "
                   "(строка Q6_K — рекомендованные Qwen 0.6 / top_p 0.95 / top_k 20). Тест засчитывается, только если все проверки прошли точно.", P))
S.append(Paragraph("32 теста в 7 тематических группах, 12 конфигураций моделей. В ячейках матрицы — скорость генерации этого теста (токенов/сек); "
                   "<b>зелёный = пройден, красный = провален</b>. Две колонки после имени модели: размер весов на диске и фактически занятая GPU-память "
                   "(веса + KV-кэш), измеренная при num_ctx 24576 с Q8 KV.", SUB))

S.append(Paragraph("<b>Матрица пересчитана по протоколу подсчёта " + escape(MT.scoring.PROTOCOL_VERSION) + (" (с %s)" % ".".join(reversed(MT.protocol_date().split("-"))) if MT.protocol_date() else "") + ".</b> В ячейке — базовая попытка модели; повтор с увеличенным бюджетом токенов в балл не входит. "
                   "Знак <b>^</b> в красной ячейке: базовая попытка провалена, но повтор с большим бюджетом проходит (справочно). "
                   "Генерация, которая не закончилась сама, помечена по причине остановки: <b>*</b> — дошла до лимита токенов; <b>~</b> — остановлена движком по длине "
                   "(исчерпан бюджет токенов или окно контекста); <b>!</b> — прервана движком (нет ни счётчика токенов, ни причины остановки). "
                   "Знак <b>+</b> после числа: генерация заняла больше токенов, чем бюджет таблицы на задачу (" + "{:,}".format(MT.TABLE_BUDGET["coding"]).replace(",", " ") + "), то есть эта ячейка получена с бюджетом больше табличного. "
                   "Строка с пометкой <b>‡</b> показана вне зачёта: её условия прогона отличались от условий таблицы, она стоит после остальных и ни в одну группу равных не входит. "
                   "Строка с пометкой <b>†</b> оценена не на всех базовых задачах: места у неё нет, она стоит после моделей, прошедших все задачи. "
                   "Прочерк вместо числа в ячейке: скорость не записана или равна " + "{:,}".format(MT.SPEED_CAP).replace(",", " ") + " ток/с и выше (сбой замера); вердикт ячейки от этого не меняется. "
                   "Балл — " + str(len(order)) + " базовых задач (задачи финала AtCoder сюда не входят). При равном балле модели делят одну ступень: порядок строк внутри неё алфавитный, "
                   "скорость на него не влияет (она измерялась в разных условиях и между строками сравнима лишь приблизительно). "
                   "Вводный текст и «Ключевые выводы» написаны 19.06.2026 для исходных 12 конфигураций и с тех пор не пересматривались — "
                   "актуальные результаты см. в сводном отчёте (benchmark_combined).", SUB))

# --- описание тестов перенесено ниже матрицы ---

S.append(Paragraph("Матрица результатов — в ячейке число токенов/сек, зелёный = пройден / красный = провален", H2))
grp_row = ["", "вес", "vram"]
for _g, sh, ids in RUNS: grp_row += [sh] + [""] * (len(ids) - 1)
grp_row += [""]
hdr_row = ["Модель", "ГБ", "ГБ"] + [code(t) for t in order] + ["Балл"]
data = [grp_row, hdr_row]; st = []
for ri, m in enumerate(models, start=2):
    # weight / VRAM are known for the June models only (the table above). Every other model prints a
    # dash: "0 GB" for some 200 models read as a measurement, and it is the same defect the combined
    # page had with unregistered models (VRAM silently 0).
    wt, vr = VRAM.get(m, (None, None))
    row = [m + (" ‡" if m in OUT_OF else " †" if m in INCOMPLETE else ""), f"{wt:.0f}" if wt else "-", f"{vr:.0f}" if vr else "-"]; npass = 0
    for ci, t in enumerate(order, start=3):
        if (m, t) in cells:
            c = cells[(m, t)]; p = c["f"] >= 1; ts = c["tok"] or 0
            # ^ lost on the base attempt, passes on a larger-budget retry (shown, not counted)
            # * ~ ! lost and the generation did not finish by itself: token cap / engine "length" /
            #       engine abort (c["sk"], i.e. scoring.stop_kind of the scored attempt - never a guess)
            sk = (c.get("sk") or "").split("+")[0]
            mark = "" if p else ("^" if c["rt"] else {"cap": "*", "length": "~", "aborted": "!"}.get(sk, ""))
            # + the scored generation used more tokens than the table's budget (c["ob"], MT.over_budget)
            # a speed at or above MT.SPEED_CAP is the sentinel of a failed measurement, not a speed: a dash, as no speed
            row.append((str(int(round(ts))) if ts and ts < MT.SPEED_CAP else "-") + mark + ("+" if c.get("ob") else ""))
            st += [("BACKGROUND",(ci,ri),(ci,ri), GREEN if p else RED), ("TEXTCOLOR",(ci,ri),(ci,ri),colors.white)]
            npass += c["f"]
        else: row.append(""); st.append(("BACKGROUND",(ci,ri),(ci,ri),colors.HexColor("#eceff1")))
    row.append(f"{MT.fmt_num(npass)}/{len(order)}"); data.append(row)
ncols = len(order); colw = [40*mm, 8*mm, 9*mm] + [6.0*mm]*ncols + [13*mm]
mt = Table(data, colWidths=colw, repeatRows=2)
mst = TableStyle([
    ("FONTNAME",(0,0),(-1,-1),"Body"),("FONTSIZE",(0,0),(-1,-1),5.2),("FONTSIZE",(0,2),(0,-1),6.2),("FONTSIZE",(1,2),(2,-1),6.5),
    ("FONTNAME",(0,0),(-1,1),"Body-Bold"),("FONTNAME",(-1,2),(-1,-1),"Body-Bold"),("FONTNAME",(0,2),(0,-1),"Body-Bold"),
    ("ALIGN",(1,0),(-1,-1),"CENTER"),("ALIGN",(0,0),(0,-1),"LEFT"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
    ("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#b0bec5")),
    ("BACKGROUND",(0,1),(-1,1),HEAD),("TEXTCOLOR",(0,1),(-1,1),colors.white),
    ("BACKGROUND",(0,0),(-1,0),GRP),("TEXTCOLOR",(0,0),(-1,0),colors.white),
    ("LEFTPADDING",(0,0),(-1,-1),1.2),("RIGHTPADDING",(0,0),(-1,-1),1.2),("TOPPADDING",(0,0),(-1,-1),1.4),("BOTTOMPADDING",(0,0),(-1,-1),1.4),
])
ci = 3
for _g, sh, ids in RUNS: mst.add("SPAN",(ci,0),(ci+len(ids)-1,0)); ci += len(ids)
for c in st: mst.add(*c)
mt.setStyle(mst); S.append(mt); S.append(Spacer(1,6))
for m in INCOMPLETE:
    S.append(Paragraph("† <b>%s</b> — без места: оценено %d из %d базовых задач; стоит после моделей, прошедших все задачи."
                       % (escape(m), _ran(m), len(order)), SUB))
for m in OUT_OF:
    S.append(Paragraph("‡ <b>%s</b> — вне зачёта: %s." % (escape(m), escape(_cond[MT.canon_key(m, _canon)]["note"].rstrip("."))), SUB))
S.append(Paragraph("Примечание: занятая VRAM для qwen3.6:27b-q4_K_M, granite4.1:30b и lfm2.5 — оценка (Ollama не вернул size_vram); размер весов точный. "
                   "Строка Q6_K работает на отдельном llama.cpp (обе карты). Токенов/сек — скорость генерации; длинноконтекстные (LE/LL) медленнее из-за обработки промпта в 54 тыс. токенов.", SUB))

S.append(Paragraph("Ключевые выводы", H2))
for f in [
 "<b>Победитель — qwen3.6:27b-q4_K_M: 32/32.</b> Единственная конфигурация, прошедшая все тесты, включая агентные и длинный контекст; ~71 ток/сек на одной 5090 (~18 ГБ).",
 "<b>Более тяжёлые кванты не помогли.</b> Та же модель в Q6_K (31/32) и Q8 (31/32) промахнулась по одному тесту, который Q4 прошла, и работала медленнее — Q4_K_M оптимален.",
 "<b>Главный дискриминатор — длинный контекст.</b> Только семейство qwen3.6 прошло ОБА теста (баг в начале и в конце). glm-4.7-flash (q4 и q8) и qwen3-coder:30b-a3b-q8 нашли баг в НАЧАЛЕ, но пропустили в КОНЦЕ — внимание смещено к началу окна в 54 тыс. токенов.",
 "<b>Скорость против точности:</b> nemotron-3-nano:30b самый быстрый (~265 ток/сек), но точность самая низкая (25/32); qwen3-coder:30b быстр (~218) и силён в коротких/агентных задачах, но слаб в глубоком длинном контексте.",
 "<b>Стабильно трудные тесты:</b> t05 (парсинг логов), t12 (вычислитель выражений) и t27 (skyline) валили большинство; t24 (агентный токенайзер) одолел gemma4.",
]:
    S.append(Paragraph("•&nbsp; " + f, P))

S.append(PageBreak())
S.append(Paragraph("Описание тестов", H2))
S.append(Paragraph("Краткая суть каждого теста (таблица результатов — выше).", SUB))
for gname, _short, ids in RUNS:
    S.append(Paragraph(gname, H3))
    for tid in ids:
        nm, det = DESC[tid]
        S.append(Paragraph(f"<b>{code(tid)} — {nm}.</b> {det}", P))

doc.build(S)
print("wrote %s" % os.path.join(OUT, "benchmark_report.pdf"))
