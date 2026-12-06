# Блок-схема (ISO 5807, Mermaid)

```mermaid
flowchart TD
    S(["Початок"]) --> IN[/"Ввести number: str"/]
    IN --> R1{"isinstance(number, str)?"}
    R1 -- Ні --> ERR1[/"Виняток ValueError"/]
    R1 -- Так --> P1["digits = видалити пробіли з number"]
    P1 --> R2{"len(digits) >= 2 та digits.isdigit()?"}
    R2 -- Ні --> ERR2[/"Виняток ValueError"/]
    R2 -- Так --> P2["total = 0; n = len(digits); i = 0"]
    P2 --> R3{"i < n?"}
    R3 -- Ні --> R6{"total % 10 == 0?"}
    R6 -- Так --> OUT1(["Повернути True"])
    R6 -- Ні --> OUT2(["Повернути False"])
    R3 -- Так --> P3["pos_from_right = n - 1 - i; d = int(digits[i])"]
    P3 --> R4{"pos_from_right % 2 == 1?"}
    R4 -- Так --> P4["doubled = d * 2"]
    P4 --> R5{"doubled > 9?"}
    R5 -- Так --> P5["doubled = doubled - 9; total = total + doubled"]
    R5 -- Ні --> P6["total = total + doubled"]
    R4 -- Ні --> P7["total = total + d"]
    P5 --> P8["i = i + 1"]
    P6 --> P8
    P7 --> P8
    P8 --> R3
    ERR1 --> E(["Кінець"])
    ERR2 --> E
    OUT1 --> E
    OUT2 --> E
```

| Ромб | Умова в коді (рядок algo.py) |
|---|---|
| R1 | `not isinstance(number, str)` (рядок 9) |
| R2 | `len(digits) < 2 or not digits.isdigit()` (рядок 13) |
| R3 | `for i in range(n)` — умова циклу `i < n` (рядок 18) |
| R4 | `pos_from_right % 2 == 1` (рядок 19) |
| R5 | `doubled > 9` (рядок 23) |
| R6 | `total % 10 == 0` (рядок 29) |