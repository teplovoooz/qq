import os
import subprocess
from pathlib import Path

from aalpy.automata import MealyMachine, MealyState
from aalpy.base import SUL
from aalpy.learning_algs import run_Lstar
from aalpy.oracles import WMethodEqOracle


ALPHABET = ["a", "b", "k", "s"]
EXE = Path(__file__).with_name("dh.exe" if os.name == "nt" else "dh")


class Exchange(SUL):
    """Каждый запрос начинается с нового процесса и пустого обмена."""

    def pre(self):
        self.proc = subprocess.Popen(
            [EXE.resolve()], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8"
        )

    def step(self, cmd):
        self.proc.stdin.write(cmd + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("dh завершилась до ответа")
        return line.rstrip("\n")

    def post(self):
        self.proc.stdin.close()
        self.proc.stdout.close()
        if self.proc.wait() != 0:
            raise RuntimeError("dh завершилась с ошибкой")


def specification():
    # Столбцы идут в порядке a, b, k, s. Числа рассчитаны вручную.
    alice = "Алиса передала 8"
    bob = "Боб передал 19"
    table = {
        "0": [("A", alice), ("B", bob), ("0", "Нет обоих значений"), ("0", "Передано: A=0, B=0")],
        "A": [("A", alice), ("AB", bob), ("A", "Нет значения Боба"), ("A", "Передано: A=8, B=0")],
        "B": [("AB", alice), ("B", bob), ("B", "Нет значения Алисы"), ("B", "Передано: A=0, B=19")],
        "AB": [("AB", alice), ("AB", bob), ("AB", "Ключ Алисы: 2, ключ Боба: 2"), ("AB", "Передано: A=8, B=19")],
    }
    states = {q: MealyState(f"q{q}") for q in table}
    for q, row in table.items():
        for cmd, (target, answer) in zip(ALPHABET, row):
            states[q].transitions[cmd] = states[target]
            states[q].output_fun[cmd] = answer
    model = MealyMachine(states["0"], list(states.values()))
    for state in model.states:
        state.prefix = model.get_shortest_path(model.initial_state, state)
    model.characterization_set = [("s",)]
    return model


def check_graph(ref):
    print("Обход графа переходов")
    passed = 0
    total = 0
    for state in ref.states:
        for cmd in ALPHABET:
            # Сначала доходим до состояния, затем проверяем один его переход.
            word = state.prefix + (cmd,)
            ref.reset_to_initial()
            expected = [ref.step(letter) for letter in word]
            result = subprocess.run(
                [EXE.resolve()], input="\n".join(word) + "\n",
                capture_output=True, text=True, encoding="utf-8", timeout=5
            )
            target = state.transitions[cmd]
            print(f"{''.join(word)}: {state.state_id} -- {cmd} --> {target.state_id}")
            print("  Ожидалось:", " | ".join(expected))
            print("  Получено: ", " | ".join(result.stdout.splitlines()))
            total += 1
            if result.returncode == 0 and result.stdout == "\n".join(expected) + "\n":
                passed += 1
                print("  Совпало")
            else:
                print("  Ошибка. Код завершения:", result.returncode)
    print(f"Обход графа: пройдено {passed} из {total}.")
    return passed == total


def main():
    if not EXE.is_file():
        raise SystemExit("Сначала соберите dh.c командой из отчёта.")

    ref = specification()
    if not check_graph(ref):
        return 1

    system = Exchange()
    oracle = WMethodEqOracle(ALPHABET, system, max_number_of_states=4)
    learned = run_Lstar(ALPHABET, system, oracle, automaton_type="mealy", print_level=0)
    print("Состояний в восстановленном автомате:", len(learned.states))
    print("Начальное состояние:", learned.initial_state.state_id)
    for state in learned.states:
        for cmd in ALPHABET:
            target = state.transitions[cmd]
            print(f"{state.state_id} -- {cmd} / {state.output_fun[cmd]} --> {target.state_id}")

    # Проверяем реальную программу по независимому эталону.
    check = WMethodEqOracle(ALPHABET, system, max_number_of_states=4)
    word = check.find_cex(ref)
    # В лекционном покрытии есть ещё ε·s — проверка сразу после сброса.
    if word is None and system.query(("s",)) != [ref.initial_state.output_fun["s"]]:
        word = ("s",)
    if word is not None:
        print("НЕ СОВПАДАЕТ. Контрпример:", " ".join(word))
        ref.reset_to_initial()
        for cmd, actual in zip(word, system.query(word)):
            print(f"{cmd}: ожидалось «{ref.step(cmd)}», получено «{actual}»")
        return 1

    print("СОВПАДАЕТ. W-проверка пройдена при границе в четыре состояния.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
