"""Лабораторна 3. План проєкту. Варіант 1: Електронна черга до деканату."""
import csv
import math
import random
import statistics

# ---- параметри (змінюються на захисті) ----
DEADLINE_DAYS = 40       # 8 тижнів × 5 робочих днів
TEAM = 3                 # PM (частково) + 2 розробники (Dev1, Dev2)
RATE = 400               # гривень за годину, умовна ставка
BUDGET_LIMIT = 200_000   # граничний бюджет, грн
RUNS = 10_000
SEED = 2026

with open('estimates.csv', encoding='utf-8') as f:
    rows = list(csv.DictReader(f))

risks = [   # (назва, ймовірність, збиток у днях): перенесено з risks.md
    ('R1: Зміна вимог деканату щодо послуг/вікон', 0.25, 3.0),
    ('R2: Затримка доступу до сервера й екрана коридору', 0.25, 3.0),
    ('R3: Збої SSE/WebSocket під піковим навантаженням', 0.25, 2.5),
    ('R4: Тимчасова недоступність одного з розробників', 0.15, 4.0),
    ('R5: Проблеми відображення табло на моніторі коридору', 0.20, 2.0),
    ('R6: Спам-реєстрації талонів студентами', 0.25, 2.0),
    ('R7: Затримка UAT через зайнятість персоналу деканату', 0.20, 2.5),
]

# Призначення ролей і продуктивних годин на день (узгоджено з wbs.md та gantt.md)
ROLE_MAP = {
    '1.1': 'PM',   '1.2': 'Dev1', '1.3': 'Dev2',
    '2.1': 'Dev1', '2.2': 'Dev1', '2.3': 'Dev1',
    '3.1': 'Dev2', '3.2': 'Dev2', '3.3': 'Dev2', '3.4': 'Dev2',
    '4.1': 'Dev1', '4.2': 'Dev2', '4.3': 'Dev1',
    '5.1': 'Dev1', '5.2': 'PM',
}
DAILY_HOURS = {'PM': 5.0, 'Dev1': 7.0, 'Dev2': 7.0}

# Ресурсні залежності, додані для розв'язання конфліктів на одній ролі
RESOURCE_EDGES = {('2.2', '2.3'), ('3.4', '3.1'), ('3.2', '3.3')}

# ==============================================================================
# R1. WBS: 3 рівні, >= 12 пакетів, правило 100 %
# ==============================================================================
nodes = {r['code']: r for r in rows}
children = {r['code']: [] for r in rows}
for r in rows:
    p = r['parent'].strip()
    if p:
        children[p].append(r['code'])

leaves = [r for r in rows if not children[r['code']]]
assert len(leaves) >= 12, f"Очікується щонайменше 12 пакетів, знайдено {len(leaves)}"

def node_level(code):
    lvl = 1
    cur = nodes[code]['parent'].strip()
    while cur:
        lvl += 1
        cur = nodes[cur]['parent'].strip()
    return lvl

max_level = max(node_level(r['code']) for r in leaves)
assert max_level == 3, f"WBS має бути трирівневою, отримано {max_level}"

# ==============================================================================
# R2. PERT: E і σ для кожного пакета + перевірка моделлю Desharnais
# ==============================================================================
pert_E = {}
pert_sigma = {}
omp = {}
preds_map = {}

for r in leaves:
    c = r['code']
    o, m, p = float(r['O']), float(r['M']), float(r['P'])
    omp[c] = (o, m, p)
    pert_E[c] = (o + 4.0 * m + p) / 6.0
    pert_sigma[c] = (p - o) / 6.0
    raw_preds = [x.strip() for x in r['predecessors'].split(';') if x.strip()]
    preds_map[c] = raw_preds

def subtree_hours(code):
    if not children[code]:
        return pert_E[code]
    return sum(subtree_hours(ch) for ch in children[code])

total_wbs_hours = subtree_hours('0')
sum_leaves = sum(pert_E.values())
assert math.isclose(total_wbs_hours, sum_leaves, rel_tol=1e-9), "Порушено правило 100 %!"

print("=== R1. WBS (Правило 100 %) ===")
print(f"Рівнів WBS: {max_level}, пакетів робіт: {len(leaves)}")
for ch in children['0']:
    ch_sum = sum(pert_E[g] for g in children[ch])
    assert math.isclose(subtree_hours(ch), ch_sum, rel_tol=1e-9)
    print(f"  {ch}. {nodes[ch]['name']}: {ch_sum:.1f} год")
print(f"Разом за WBS (корінь 0): {total_wbs_hours:.1f} год == сума пакетів {sum_leaves:.1f} год [OK]")

total_sigma_h = math.sqrt(sum(s ** 2 for s in pert_sigma.values()))
print("\n=== R2. PERT-оцінки й перевірка Desharnais ===")
print(f"Загальна очікувана трудомісткість E = {total_wbs_hours:.1f} год, σ_PERT = {total_sigma_h:.2f} год")
top3 = sorted(leaves, key=lambda r: pert_E[r['code']], reverse=True)[:3]
print("Три найбільші пакети:")
for r in top3:
    c = r['code']
    print(f"  {c} ({r['name']}): O={omp[c][0]:.0f}, M={omp[c][1]:.0f}, P={omp[c][2]:.0f} -> E={pert_E[c]:.1f} год, σ={pert_sigma[c]:.2f} год")

with open('desharnais.csv', encoding='utf-8') as f:
    desh_rows = list(csv.DictReader(f))
med_all = statistics.median(float(r['Effort']) / float(r['PointsAjust']) for r in desh_rows)
med_l3 = statistics.median(float(r['Effort']) / float(r['PointsAjust']) for r in desh_rows if r['Language'] == '3')
ESTIMATED_FP = 85
print(f"Desharnais (85 FP): медіана всі (17.16 год/FP) = {ESTIMATED_FP * med_all:.0f} год; "
      f"Language=3 ({med_l3:.2f} год/FP) = {ESTIMATED_FP * med_l3:.0f} год (наш план: {total_wbs_hours:.0f} год)")

# ==============================================================================
# R3. CPM: прямий і зворотний прохід, резерви, критичний шлях і конфлікти
# ==============================================================================
def compute_cpm(pred_dict):
    dur = {c: pert_E[c] / DAILY_HOURS[ROLE_MAP[c]] for c in pert_E}
    order, rem = [], [r['code'] for r in leaves]
    while rem:
        progressed = False
        for c in list(rem):
            if all(pr in order for pr in pred_dict[c]):
                order.append(c)
                rem.remove(c)
                progressed = True
        if not progressed:
            raise ValueError("Цикл у залежностях!")

    es, ef = {}, {}
    for c in order:
        es[c] = max((ef[pr] for pr in pred_dict[c]), default=0.0)
        ef[c] = es[c] + dur[c]

    proj_dur = max(ef.values())
    succ = {c: [] for c in order}
    for c, prs in pred_dict.items():
        for pr in prs:
            succ[pr].append(c)

    ls, lf = {}, {}
    for c in reversed(order):
        lf[c] = min((ls[s] for s in succ[c]), default=proj_dur)
        ls[c] = lf[c] - dur[c]

    slack = {c: ls[c] - es[c] for c in order}
    crit_path = [c for c in order if abs(slack[c]) < 1e-9]

    conflicts = []
    for role in sorted(set(ROLE_MAP.values())):
        role_tasks = [(es[c], ef[c], c) for c in order if ROLE_MAP[c] == role]
        for i in range(len(role_tasks)):
            for j in range(i + 1, len(role_tasks)):
                s1, f1, c1 = role_tasks[i]
                s2, f2, c2 = role_tasks[j]
                if max(s1, s2) < min(f1, f2) - 1e-9:
                    conflicts.append((role, c1, c2, max(s1, s2), min(f1, f2)))
    return order, dur, es, ef, ls, lf, slack, crit_path, proj_dur, conflicts

logical_preds = {
    c: [pr for pr in prs if (pr, c) not in RESOURCE_EDGES]
    for c, prs in preds_map.items()
}
*_, raw_dur, raw_conflicts = compute_cpm(logical_preds)
order, dur, es, ef, ls, lf, slack, crit_path, proj_dur, leveled_conflicts = compute_cpm(preds_map)
assert len(leveled_conflicts) == 0, f"Залишилися конфлікти ресурсів: {leveled_conflicts}"

print("\n=== R3. CPM, критичний шлях і конфлікти за людьми ===")
print(f"До вирівнювання ресурсів: {raw_dur:.1f} роб. дн., виявлено конфліктів: {len(raw_conflicts)}")
for role, c1, c2, ov_s, ov_f in raw_conflicts:
    print(f"  Конфлікт [{role}]: {c1} та {c2} у дні {ov_s:.1f}–{ov_f:.1f}")
print(f"Після вирівнювання: {proj_dur:.1f} роб. дн., конфліктів: {len(leveled_conflicts)} [OK]")
print(f"Критичний шлях ({len(crit_path)} пакетів): {' -> '.join(crit_path)}")
print("Таблиця CPM (дні):")
for c in order:
    mark = "*" if abs(slack[c]) < 1e-9 else " "
    print(f"  {mark} {c} ({ROLE_MAP[c]:4s}): D={dur[c]:4.1f} | ES={es[c]:4.1f} EF={ef[c]:4.1f} | LS={ls[c]:4.1f} LF={lf[c]:4.1f} | резерв={slack[c]:4.1f}")

# ==============================================================================
# R4. Експозиція ризиків і Монте-Карло з random.seed(SEED)
# ==============================================================================
total_re_days = sum(prob * loss for _, prob, loss in risks)
print("\n=== R4. Ризики й симуляція Монте-Карло ===")
print(f"Сумарна експозиція ризиків ∑RE = {total_re_days:.3f} роб. дн.")

def sample_beta_pert(o, m, p):
    if p <= o:
        return o
    alpha = 1.0 + 4.0 * (m - o) / (p - o)
    beta = 1.0 + 4.0 * (p - m) / (p - o)
    return o + random.betavariate(alpha, beta) * (p - o)

random.seed(SEED)
mc_totals = []
for _ in range(RUNS):
    sim_ef = {}
    for c in order:
        o, m, p = omp[c]
        hrs = sample_beta_pert(o, m, p)
        d = hrs / DAILY_HOURS[ROLE_MAP[c]]
        s = max((sim_ef[pr] for pr in preds_map[c]), default=0.0)
        sim_ef[c] = s + d
    base_d = max(sim_ef.values())
    risk_d = sum(loss for _, prob, loss in risks if random.random() < prob)
    mc_totals.append(base_d + risk_d)

mc_totals.sort()
p50 = mc_totals[int(0.50 * RUNS)]
p80 = mc_totals[int(0.80 * RUNS)]
p90 = mc_totals[int(0.90 * RUNS)]
p95 = mc_totals[int(0.95 * RUNS)]
prob_deadline = sum(1 for t in mc_totals if t <= DEADLINE_DAYS) / RUNS
avg_daily_burn = total_wbs_hours / proj_dur
re_hours = total_re_days * avg_daily_burn
reserve_hours = math.ceil(re_hours + 2.0 * total_sigma_h)

print(f"Монте-Карло (RUNS={RUNS}, SEED={SEED}): середнє={statistics.mean(mc_totals):.2f} дн., "
      f"P50={p50:.2f} дн., P80={p80:.2f} дн., P90={p90:.2f} дн., P95={p95:.2f} дн.")
print(f"Ймовірність вкластися в дедлайн {DEADLINE_DAYS} дн.: {prob_deadline * 100:.1f}%")
print(f"Часовий буфер: {DEADLINE_DAYS - proj_dur:.1f} дн. | Обґрунтований резерв годин: "
      f"ceil({re_hours:.2f} + 2×{total_sigma_h:.2f}) = {reserve_hours} год")

# ==============================================================================
# R5. Канали комунікації й бюджет з резервом
# ==============================================================================
comm_channels = TEAM * (TEAM - 1) // 2
base_cost = total_wbs_hours * RATE
reserve_cost = reserve_hours * RATE
total_cost = base_cost + reserve_cost
budget_ok = total_cost <= BUDGET_LIMIT

print("\n=== R5. Команда, комунікація та бюджет ===")
print(f"Учасників команди: {TEAM}, внутрішніх каналів комунікації N(N-1)/2 = {comm_channels} (+1 канал із деканатом)")
print(f"Базова вартість WBS: {total_wbs_hours:.0f} год × {RATE} грн = {base_cost:,.0f} грн")
print(f"Резерв: {reserve_hours} год × {RATE} грн = {reserve_cost:,.0f} грн")
print(f"Разом із резервом: {total_cost:,.0f} грн / ліміт {BUDGET_LIMIT:,.0f} грн "
      f"({'У МЕЖАХ ЛІМІТУ' if budget_ok else 'ПЕРЕВИЩЕННЯ ЛІМІТУ'})")
