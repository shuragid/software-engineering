"""Лабораторна 2. Аналіз репозиторію. Варіант 1 (psf/requests)."""
import re
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ---- параметри (змінюються на захисті) ----
PERIODS = [2009, 2017, 2020, 2026]   # межі періодів для категорій
TRUCK_THRESHOLDS = [0.3, 0.5, 0.7]
BIG_COMMIT = 1000                     # змінених рядків
EXCLUDE_BOTS = True
SEED = 2026

commits = pd.read_csv('commits.csv', parse_dates=['date'])
tags = pd.read_csv('tags.csv', parse_dates=['date'])
ownership = pd.read_csv('ownership.csv')
evidence = pd.read_csv('evidence.csv')

print("=" * 60)
print("ЗАГАЛЬНА ІНФОРМАЦІЯ")
print("=" * 60)
print(f"Всього комітів: {len(commits)} (з них ботів: {commits['bot'].sum()}, merge: {commits['merge'].sum()})")
print(f"Діапазон дат комітів: {commits['date'].min().date()} — {commits['date'].max().date()}")
print(f"Всього тегів: {len(tags)}")
print(f"Файлів у HEAD (ownership): {len(ownership)}")

# ==============================================================================
# R1. Продукт і якість: які сліди знайдено? (кожен відкрити вручну)
# ==============================================================================
print("" + "=" * 60)
print("R1. ПРОДУКТ І ЯКІСТЬ (СЛІДИ ПРОЦЕСУ)")
print("=" * 60)
print(evidence.to_string(index=False))

# ==============================================================================
# R2. Релізи: скільки тегів за SemVer, які переходи, які паузи?
# ==============================================================================
print("" + "=" * 60)
print("R2. РЕЛІЗИ ТА SEMVER")
print("=" * 60)

semver_re = re.compile(
    r'^v?(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)'
    r'(?:-(?P<prerelease>(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?'
    r'(?:\+(?P<build>[0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$'
)

tags_sorted = tags.sort_values('date').reset_index(drop=True)
parsed = []
non_semver = []

for _, row in tags_sorted.iterrows():
    t = str(row['tag']).strip()
    m = semver_re.match(t)
    if m:
        parsed.append({
            'tag': t,
            'date': row['date'],
            'major': int(m.group('major')),
            'minor': int(m.group('minor')),
            'patch': int(m.group('patch')),
            'prerelease': m.group('prerelease'),
            'files': row['files'],
            'code_files': row['code_files']
        })
    else:
        non_semver.append(t)

semver_df = pd.DataFrame(parsed)
print(f"Всього тегів: {len(tags_sorted)}")
print(f"Відповідають SemVer: {len(semver_df)} ({len(semver_df)/len(tags_sorted)*100:.1f}%)")
print(f"Не відповідають SemVer ({len(non_semver)}): {non_semver}")

# Аналіз переходів між послідовними стабільними (або всіма) SemVer-тегами
transitions = {'major': 0, 'minor': 0, 'patch': 0, 'prerelease/other': 0}
for i in range(1, len(semver_df)):
    prev = semver_df.iloc[i - 1]
    curr = semver_df.iloc[i]
    if curr['prerelease'] is not None:
        transitions['prerelease/other'] += 1
    elif curr['major'] > prev['major']:
        transitions['major'] += 1
    elif curr['major'] == prev['major'] and curr['minor'] > prev['minor']:
        transitions['minor'] += 1
    elif curr['major'] == prev['major'] and curr['minor'] == prev['minor'] and curr['patch'] > prev['patch']:
        transitions['patch'] += 1
    else:
        transitions['prerelease/other'] += 1

print("Переходи між послідовними SemVer-тегами:", transitions)

# Паузи між релізами (усі теги, відсортовані за датою)
tags_sorted['days_since_prev'] = tags_sorted['date'].diff().dt.days
pauses = tags_sorted['days_since_prev'].dropna()
max_idx = tags_sorted['days_since_prev'].idxmax()
print(f"Медіанна пауза між релізами: {pauses.median():.1f} днів (середня: {pauses.mean():.1f} днів)")
if pd.notna(max_idx):
    print(f"Найдовша пауза: {int(tags_sorted.loc[max_idx, 'days_since_prev'])} днів "
          f"(між {tags_sorted.loc[max_idx-1, 'tag']} [{tags_sorted.loc[max_idx-1, 'date'].date()}] "
          f"та {tags_sorted.loc[max_idx, 'tag']} [{tags_sorted.loc[max_idx, 'date'].date()}])")

# ==============================================================================
# R3. Еволюція: як змінювався розмір за релізами і темп комітів за роками?
# ==============================================================================
print("" + "=" * 60)
print("R3. ЕВОЛЮЦІЯ ПРОЄКТУ")
print("=" * 60)

df_work = commits[commits['bot'] == 0].copy() if EXCLUDE_BOTS else commits.copy()
df_work['year'] = df_work['date'].dt.year
df_work['churn'] = df_work['insertions'] + df_work['deletions']

commits_by_year = df_work.groupby('year').agg(
    commits=('hash', 'count'),
    active_authors=('author', 'nunique'),
    insertions=('insertions', 'sum'),
    deletions=('deletions', 'sum'),
    big_commits=('churn', lambda s: (s >= BIG_COMMIT).sum())
)
print("Активність за роками (EXCLUDE_BOTS =", EXCLUDE_BOTS, "):")
print(commits_by_year.to_string())

print(f"Початковий реліз ({tags_sorted.iloc[0]['tag']}): files={tags_sorted.iloc[0]['files']}, code_files={tags_sorted.iloc[0]['code_files']}")
print(f"Останній реліз ({tags_sorted.iloc[-1]['tag']}): files={tags_sorted.iloc[-1]['files']}, code_files={tags_sorted.iloc[-1]['code_files']}")

# Графіки R3
fig, axes = plt.subplots(2, 1, figsize=(11, 8))

axes[0].plot(tags_sorted['date'], tags_sorted['files'], label='Усі файли (files)', marker='o', markersize=3)
axes[0].plot(tags_sorted['date'], tags_sorted['code_files'], label='Файли коду (code_files)', marker='s', markersize=3)
axes[0].set_title('R3. Еволюція розміру репозиторію за релізами')
axes[0].set_ylabel('Кількість файлів')
axes[0].legend()
axes[0].grid(True, alpha=0.3)

axes[1].bar(commits_by_year.index, commits_by_year['commits'], color='steelblue')
axes[1].set_title(f'R3. Кількість комітів за роками (EXCLUDE_BOTS={EXCLUDE_BOTS})')
axes[1].set_xlabel('Рік')
axes[1].set_ylabel('Кількість комітів')
axes[1].grid(True, axis='y', alpha=0.3)

plt.tight_layout()
plt.savefig('evolution_r3.png', dpi=150)
print("Графік збережено у файл: evolution_r3.png")

# ==============================================================================
# R4. Люди: наскільки зосереджено внесок, який фактор автобуса для трьох порогів?
# ==============================================================================
print("" + "=" * 60)
print("R4. ЛЮДИ ТА ФАКТОР АВТОБУСА")
print("=" * 60)

author_counts = df_work['author'].value_counts()
total_c = author_counts.sum()
top3_share = author_counts.head(3).sum() / total_c * 100
cum_share = author_counts.cumsum() / total_c
authors_50 = int((cum_share < 0.5).sum() + 1)

print(f"Унікальних авторів (EXCLUDE_BOTS={EXCLUDE_BOTS}): {len(author_counts)}")
print(f"Частка топ-3 авторів: {top3_share:.2f}% ({author_counts.head(3).to_dict()})")
print(f"Кількість ідентифікаторів, що дають >= 50% комітів: {authors_50} з {len(author_counts)}")

# Спрощений фактор автобуса за ownership.csv (власники файлів у HEAD)
owner_files = ownership['owner'].value_counts()
total_owned_files = len(ownership)
print(f"Спрощений фактор автобуса (за часткою файлів у HEAD, всього {total_owned_files} файлів):")
for thr in TRUCK_THRESHOLDS:
    bf = int(((owner_files.cumsum() / total_owned_files) < thr).sum() + 1)
    top_owners = owner_files.head(bf).to_dict()
    print(f"  Поріг {int(thr*100)}%: Bus Factor = {bf} (ключові власники: {top_owners})")

# ==============================================================================
# R5. Процес і зміни: злиття за роками, категорії за періодами
# ==============================================================================
print("" + "=" * 60)
print("R5. ПРОЦЕС І КАТЕГОРІЇ ЗМІН")
print("=" * 60)

commits['year'] = commits['date'].dt.year
merges_by_year = commits.groupby('year').agg(
    total=('hash', 'count'),
    merges=('merge', 'sum')
)
merges_by_year['merge_pct'] = (merges_by_year['merges'] / merges_by_year['total'] * 100).round(1)
print("Частка злиттів (merge-комітів) за роками:")
print(merges_by_year.to_string())

# Категорії змін за періодами (без merge-комітів)
non_merge = df_work[df_work['merge'] == 0].copy()
labels = [f"{PERIODS[i]}–{PERIODS[i+1]}" for i in range(len(PERIODS) - 1)]
non_merge['period'] = pd.cut(non_merge['year'], bins=PERIODS, labels=labels, right=True, include_lowest=True)

cat_table = pd.crosstab(non_merge['period'], non_merge['category'], normalize='index') * 100
print("Розподіл категорій змін за періодами (%, без merge):")
print(cat_table.round(1).to_string())

# Вибірка для sample30.md: 30 комітів без злиттів; повідомлення читай локально: git show --stat ХЕШ
sample = commits[commits['merge'] == 0].sample(30, random_state=SEED)
print("" + "=" * 60)
print("ВИБІРКА 30 КОМІТІВ ДЛЯ sample30.md")
print("=" * 60)
print(sample[['hash', 'date', 'category']].to_string(index=False))

def wilson_interval(k, n, z=1.96):
    p = k / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + z**2 / (4 * n)) / n)) / denom
    return max(0.0, center - half) * 100, min(1.0, center + half) * 100

print("Приклад розрахунку інтервалу Вілсона (наприклад, для k=24 з 30):")
lo, hi = wilson_interval(24, 30)
print(f"Точність: {24/30*100:.1f}%, 95% інтервал Вілсона: [{lo:.1f}%, {hi:.1f}%]")
