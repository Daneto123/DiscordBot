"""Dice notation like in board games: 2d6+3, d20, 4d8-1, or just 20."""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass

MAX_DICE = 100
MAX_SIDES = 1000
MAX_MODIFIER = 1000

_PATTERN = re.compile(r"^\s*(\d*)\s*[dдDД]\s*(\d+)\s*(?:([+-])\s*(\d+))?\s*$")


class DiceError(ValueError):
    """The dice expression is invalid."""


@dataclass(frozen=True)
class DiceSpec:
    count: int
    sides: int
    modifier: int = 0

    def __str__(self) -> str:
        mod = f"{self.modifier:+d}" if self.modifier else ""
        return f"{self.count}d{self.sides}{mod}"


@dataclass(frozen=True)
class RollResult:
    spec: DiceSpec
    rolls: list[int]

    @property
    def total(self) -> int:
        return sum(self.rolls) + self.spec.modifier


def parse(expression: str) -> DiceSpec:
    text = expression.strip()
    if text.isdigit():  # "20" means one 20-sided die, like the old $dice 20
        spec = DiceSpec(1, int(text))
    else:
        m = _PATTERN.match(text)
        if not m:
            raise DiceError("Не разбирам заровете. Примери: `d20`, `2d6`, `3d8+2`, `20`")
        count = int(m.group(1)) if m.group(1) else 1
        modifier = int(m.group(4) or 0) * (-1 if m.group(3) == "-" else 1)
        spec = DiceSpec(count, int(m.group(2)), modifier)

    if not 1 <= spec.count <= MAX_DICE:
        raise DiceError(f"Може от 1 до {MAX_DICE} зара наведнъж.")
    if not 2 <= spec.sides <= MAX_SIDES:
        raise DiceError(f"Зарът трябва да има от 2 до {MAX_SIDES} страни.")
    if abs(spec.modifier) > MAX_MODIFIER:
        raise DiceError(f"Добавката може да е до ±{MAX_MODIFIER}.")
    return spec


def roll(spec: DiceSpec, randbelow=secrets.randbelow) -> RollResult:
    return RollResult(spec, [randbelow(spec.sides) + 1 for _ in range(spec.count)])


def format_result(result: RollResult) -> str:
    spec = result.spec
    if spec.count == 1 and not spec.modifier:
        text = f"🎲 **{result.total}** (d{spec.sides})"
    else:
        shown = ", ".join(map(str, result.rolls[:30]))
        if len(result.rolls) > 30:
            shown += ", …"
        mod = f" {spec.modifier:+d}".replace("+", "+ ").replace("-", "− ") if spec.modifier else ""
        text = f"🎲 {spec}: [{shown}]{mod} = **{result.total}**"

    if spec.count == 1:
        if result.rolls[0] == spec.sides:
            text += " 🎉 КРИТИЧЕН!"
        elif result.rolls[0] == 1 and spec.sides >= 20:
            text += " 💀 провал!"
    return text
