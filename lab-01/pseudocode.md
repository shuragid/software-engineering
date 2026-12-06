# Псевдокод

Ключові слова: ПОЧАТОК, КІНЕЦЬ, ЯКЩО … ТО … ІНАКШЕ, ДЛЯ … ВІД … ДО, ПОКИ, ПОВЕРНУТИ.

ПОЧАТОК luhn_valid(number)
ЯКЩО НЕ (number є рядком) ТО
ВИКЛИКАТИ ValueError("number має бути рядком")
ІНАКШЕ
digits <- видалити пробіли з number
ЯКЩО довжина(digits) < 2 АБО НЕ digits.isdigit() ТО
ВИКЛИКАТИ ValueError("недопустимий формат номера")
ІНАКШЕ
total <- 0
n <- довжина(digits)
i <- 0
ПОКИ i < n:
pos_from_right <- n - 1 - i
d <- ціле(digits[i])
ЯКЩО (pos_from_right MOD 2) == 1 ТО
doubled <- d * 2
ЯКЩО doubled > 9 ТО
doubled <- doubled - 9
ІНАКШЕ
ПОВТОРЮВАТИ_БЕЗ_ЗМІН
КІНЕЦЬ
total <- total + doubled
ІНАКШЕ
total <- total + d
КІНЕЦЬ
i <- i + 1
КІНЕЦЬ
ПОВЕРНУТИ (total MOD 10) == 0
КІНЕЦЬ
КІНЕЦЬ
КІНЕЦЬ

Ранні виходи: винятки `ValueError` при перевірці типу `number` та при перевірці довжини/цифр у `digits` (порушення передумов контракту).
