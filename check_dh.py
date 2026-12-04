import argparse
import json
import os
import subprocess
from pathlib import Path

from aalpy.automata import MealyMachine, MealyState
from aalpy.base import SUL
from aalpy.learning_algs import run_Lstar
from aalpy.oracles import WMethodEqOracle
from aalpy.utils import save_automaton_to_file


ALPHABET = ["a", "b", "k", "s"]
EXE = Path(__file__).with_name("dh.exe" if os.name == "nt" else "dh")


class Exchange(SUL):
    """Каждый запрос начинается с нового процесса и пустого обмена."""

    def __init__(self, command):
        super().__init__()
        self.command = command

    def pre(self):
        self.proc = subprocess.Popen(
            self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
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


def run_suite(ref, command, words, title, verbose=False):
    failed = []
    for word in words:
        ref.reset_to_initial()
        expected = [ref.step(letter) for letter in word[:-1]]
        source = ref.current_state.state_id
        expected.append(ref.step(word[-1]))
        target = ref.current_state.state_id
        result = subprocess.run(
            command, input="\n".join(word) + "\n", capture_output=True,
            text=True, encoding="utf-8", timeout=5, check=True
        )
        matches = result.stdout == "\n".join(expected) + "\n"
        if not matches:
            failed.append(word)
        if verbose or not matches:
            print(f"{word}: {source} -- {word[-1]} --> {target}")
            print("  Ожидалось:", " | ".join(expected))
            print("  Получено: ", " | ".join(result.stdout.splitlines()))
    print(f"{title}: прошло {len(words) - len(failed)} из {len(words)}.")
    return failed


def learn_model(system):
    oracle = WMethodEqOracle(ALPHABET, system, max_number_of_states=4)
    learned = run_Lstar(ALPHABET, system, oracle, automaton_type="mealy", print_level=0)
    save_automaton_to_file(
        learned,
        Path(__file__).with_name("learned_dh"),
        file_type="svg",
    )
    print("Состояний в восстановленном автомате:", len(learned.states))
    print("Начальное состояние:", learned.initial_state.state_id)
    for state in learned.states:
        for cmd in ALPHABET:
            target = state.transitions[cmd]
            print(f"{state.state_id} -- {cmd} / {state.output_fun[cmd]} --> {target.state_id}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment", action="store_true", help="проверить три дефекта")
    args = parser.parse_args()
    if not EXE.is_file():
        raise SystemExit("Сначала соберите dh.c командой из отчёта.")

    suites = json.loads(Path(__file__).with_name("tests.json").read_text(encoding="utf-8"))
    ref = specification()
    learn_model(Exchange([EXE.resolve()]))
    versions = [None]
    if args.experiment:
        versions.extend(["wrong-key", "lose-b", "repeat-key"])

    ok = True
    for fault in versions:
        command = [EXE.resolve()]
        if fault:
            command.extend(["--fault", fault])
        print("\nВерсия:", fault or "исправная")
        graph = run_suite(ref, command, suites["graph"], "Обход графа", verbose=not fault)
        w = run_suite(ref, command, suites["w"], "W-тест из файла")
        system = Exchange(command)
        oracle = WMethodEqOracle(ALPHABET, system, max_number_of_states=4)
        witness = oracle.find_cex(ref)
        if witness is None and system.query(("s",)) != [ref.initial_state.output_fun["s"]]:
            witness = ("s",)
        print("W-метод AALpy:", "".join(witness) if witness else "контрпример не найден")
        if bool(w) != (witness is not None):
            ok = False

        if args.experiment:
            control = run_suite(ref, command, suites["control"], "Отдельный контроль")
            # Для каждой версии сверяем наблюдаемый исход эксперимента с прогнозом.
            predicted = {
                None: (False, False, False),
                "wrong-key": (True, True, True),
                "lose-b": (False, True, False),
                "repeat-key": (False, False, True),
            }
            if (bool(graph), bool(w), bool(control)) != predicted[fault]:
                ok = False
        elif graph or w:
            ok = False

    if args.experiment:
        print("Эксперимент подтверждён." if ok else "Исход эксперимента отличается от прогноза.")
    else:
        print("СОВПАДАЕТ при границе в четыре состояния." if ok else "НЕ СОВПАДАЕТ.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
