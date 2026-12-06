"""Лабораторна 1. Варіант 1 Номер картки за алгоритмом Луна"""


def luhn_valid(number: str) -> bool:
    """Передумови: number є str; після видалення пробілів містить лише цифри (0-9) і має довжину >= 2.
    Постумови: повертає True, якщо сума за алгоритмом Луна кратна 10, інакше False;
    при порушенні передумов кидає ValueError.
    """
    if not isinstance(number, str):
        raise ValueError("number має бути рядком (str)")

    digits = number.replace(" ", "")
    if len(digits) < 2 or not digits.isdigit():
        raise ValueError("number має містити щонайменше 2 цифри та лише пробіли як роздільники")

    total = 0
    n = len(digits)
    for i in range(n):
        pos_from_right = n - 1 - i
        d = int(digits[i])
        if pos_from_right % 2 == 1:
            doubled = d * 2
            if doubled > 9:
                doubled -= 9
            total += doubled
        else:
            total += d

    return total % 10 == 0


def _assert_raises_value_error(fn, arg):
    try:
        fn(arg)
    except ValueError:
        return
    raise AssertionError(f"Очікувався ValueError для {arg!r}")


if __name__ == '__main__':
    # 1. Контрольний приклад з картки варіанта
    assert luhn_valid("7992 7398 713") is True

    # 2. Звичайні валідні та невалідні випадки
    assert luhn_valid("7992 7398 714") is False
    assert luhn_valid("4532015112830366") is True
    assert luhn_valid("4532 0151 1283 0367") is False
    assert luhn_valid("49927398716") is True

    # 3. Граничні випадки (довжина 2, усі нулі, усі дев'ятки, 8 цифр)
    assert luhn_valid("00") is True
    assert luhn_valid("01") is False
    assert luhn_valid("9999999999999999") is False
    assert luhn_valid("12345678") is False

    # 4. Недопустимі входи (очікується ValueError)
    _assert_raises_value_error(luhn_valid, "")
    _assert_raises_value_error(luhn_valid, "   ")
    _assert_raises_value_error(luhn_valid, "5")
    _assert_raises_value_error(luhn_valid, "7992-7398-713")
    _assert_raises_value_error(luhn_valid, "7992a7398")
    _assert_raises_value_error(luhn_valid, 79927398713)

    print('усі тести пройдено')