import random
import sys
from abc import ABC, abstractmethod
from typing import Callable, Optional


class Item(ABC):
    """アイテム基底クラス"""

    def __init__(self, name: str, description: str) -> None:
        self.name = name
        self.description = description
        self.priority = 2 ^ 7  # ソート用優先度。デフォルトは最低

    def dice_sides_list(self) -> list[int]:
        return [6]

    def get_bonus_point(self) -> int:
        return 0

    @abstractmethod
    def apply(self, roll: list[int], base_point: int) -> tuple[int, str]:
        """アイテム効果を適用する

        Args:
            roll (list[int]): 出目のリスト
            base_point (int): rollの合計（補正前）

        Returns:
            tuple[int, str]: (new point, 効果説明)
        """


class DiceSidesModifierItem(Item):
    """ダイスの面数を変更する"""

    def __init__(self, name: str, description: str, sides: int):
        super().__init__(name, description)
        self._sides = sides
        self.priority = 1  # ソート用優先度

    def dice_sides_list(self) -> list[int]:
        return [self._sides]

    def apply(self, roll: list[int], base_point: int) -> tuple[int, str]:
        return (
            base_point,
            f"ダイスリスト: {", ".join(str(n) for n in self.dice_sides_list())}",
        )


class DiceAdditionItem(Item):
    """ダイスを追加する"""

    def __init__(self, name: str, description: str, sides_list: list[int]):
        super().__init__(name, description)
        self._sides_list = sides_list
        self.priority = 2

    def dice_sides_list(self) -> list[int]:
        return super().dice_sides_list() + self._sides_list

    def apply(self, roll: list[int], base_point: int) -> tuple[int, str]:
        return (
            base_point,
            f"ダイスリスト {", ".join(str(n) for n in self.dice_sides_list())}",
        )


class ArithmeticItem(Item):
    """算術処理でポイントを増減する"""

    def __init__(self, name: str, description: str, func: Callable[[int], int]):
        super().__init__(name, description)
        self.func = func  # base_point に作用する関数
        self.priority = 10

    def apply(self, roll: list[int], base_point: int):
        new_point = self.func(base_point)
        return new_point, f"ポイント変換: {base_point} -> {new_point}"


class ScoreModifierItem(Item):
    def __init__(self, name: str, description: str, bonus_point: int):
        super().__init__(name, description)
        self._bonus_point = bonus_point
        self.priority = 100

    def get_bonus_point(self) -> int:
        return self._bonus_point

    def apply(self, roll, base_point):
        return base_point, self.description


class ComposedItem(Item):
    def __init__(self, name: str, description: str, sub_items: list[Item]):
        super().__init__(name, description)
        self.sub_items = sorted(sub_items, key=lambda it: it.priority)

    def dice_sides_list(self) -> list[int]:
        sides_list = super().dice_sides_list()
        for it in self.sub_items:
            if isinstance(it, DiceSidesModifierItem):
                sides_list[0] = it.dice_sides_list()[0]
            sides_list += it.dice_sides_list()[1:]

        return sides_list

    def get_bonus_point(self) -> int:
        return max((it.get_bonus_point() for it in self.sub_items), default=0)

    def apply(self, roll: list[int], base_point: int) -> tuple[int, str]:
        point = base_point
        descs = []
        current_roll = roll.copy()

        # sub_itemを順に適用
        for it in self.sub_items:
            point, desc = it.apply(current_roll, point)
            descs.append(f"{it.name}: {desc}")

        return point, " / ".join(descs)


class ANSI:
    """ANSIエスケープシーケンスの定義"""

    CPL = "\x1b[F"
    EL = "\x1b[K"
    RESET = "\x1b[0m"
    BOLD = "\x1b[1m"
    UNDERLINE = "\x1b[4m"
    BLACK = "\x1b[30m"
    RED = "\x1b[31m"
    GREEN = "\x1b[32m"
    YELLOW = "\x1b[33m"
    BLUE = "\x1b[34m"
    MAGENTA = "\x1b[35m"
    CYAN = "\x1b[36m"
    WHITE = "\x1b[37m"
    BG_BLACK = "\x1b[40m"
    BG_RED = "\x1b[41m"
    BG_GREEN = "\x1b[42m"
    BG_YELLOW = "\x1b[43m"
    BG_BLUE = "\x1b[44m"
    BG_MAGENTA = "\x1b[45m"
    BG_CYAN = "\x1b[46m"
    BG_WHITE = "\x1b[47m"


class Player:
    def __init__(self, name: str, is_cpu: bool = False):
        self.name = name
        self.is_cpu = is_cpu
        self.items: list[Item] = []
        self.used: list[Item] = []
        self.score: int = 0

    def print_available_items(self, available: list[Item]):
        print(f"{self.name}が使用可能なアイテムは以下の通りです。")
        print("\t0. アイテムを使わない")
        for idx, it in enumerate(available):
            print(f"\t{idx+1}. {it.name}: {it.description}")

    def choose_item(self) -> Optional[Item]:
        available = [it for it in self.items if it not in self.used]
        choice: Item | None = None

        if self.is_cpu:
            # CPUはランダムにアイテムを使用
            if available:
                self.print_available_items(available)
                choice = random.choice(available + [None])
            if choice:
                self.used.append(choice)
            return choice
        # ユーザーはアイテム番号で使用アイテムを指定
        if available:
            self.print_available_items(available)
            while True:
                sel = input("使用するアイテム番号を入力:")
                try:
                    i = int(sel)
                    if i == 0:
                        break
                    if i > 0:
                        choice = available[i - 1]
                        self.used.append(choice)
                        break
                    raise ValueError
                except (IndexError, ValueError):
                    print(
                        f"無効な入力です。数値を入力してください。{ANSI.CPL}",  # 1行戻る
                        end="",
                    )
                finally:
                    print(f"{ANSI.EL}", end="")  # 1行分表示をクリア
            return choice


# pylint: disable=import-outside-toplevel, import-error
def press_any_key(prompt: str) -> str:
    """
    Waits for the user to press any key and returns the pressed key as a string.
    On Windows, uses `msvcrt.getch()` to capture a single key press.
    On Unix-like systems, uses `termios` and `tty` to read a single character in raw mode.

    Args:
        prompt (str): The prompt message to display before waiting for a key press.

    Returns:
        str: The character corresponding to the key pressed by the user. On Windows, if the key is
            not ASCII, returns its hexadecimal representation.

    Raises:
        None
    """

    # pylint: disable=no-else-return
    if sys.platform.startswith("win"):
        import msvcrt

        print(prompt, end="", flush=True)
        key = msvcrt.getch()  # type: ignore
        print()
        return key.decode("utf-8") if key.isascii() else key.hex()
    else:
        import termios
        import tty

        print(prompt, end="", flush=True)
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)  # type: ignore
        try:
            tty.setraw(fd)  # type: ignore
            key = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)  # type: ignore
        print()
        return key


class Game:
    def __init__(self):
        self.rounds = 3
        self.players = [Player("CPU", True), Player("あなた")]
        self.item_pool = self.generate_items()

    def generate_items(self) -> list[Item]:
        return [
            DiceAdditionItem("1D6+1D8", "8面ダイスを追加", sides_list=[8]),
            ArithmeticItem("2倍", "ポイントを2倍する", lambda n: n * 2),
            ArithmeticItem("+4", "出目に4点加算する", lambda n: n + 4),
            ComposedItem(
                "1D8+勝利時ボーナス",
                "ダイスを8面ダイスへ変更し、勝利時獲得ポイントを+1する",
                [
                    DiceSidesModifierItem("1D8", "ダイスを8面ダイスへ変更", 8),
                    ScoreModifierItem("勝ち点+1", "勝ち点を2点に変更", 1),
                ],
            ),
        ]

    def pick_items(self):
        print(f"アイテムプールから{self.rounds-1}つ選択してください。")
        for idx, it in enumerate(self.item_pool):
            print(f"\t{idx+1}. {it.name}: {it.description}")
        picked = []
        while len(picked) < self.rounds - 1:
            sel = input(f"{len(picked)+1}つ目:")
            try:
                i = int(sel)
                if i > 0:
                    choice = self.item_pool[i - 1]
                    if choice not in picked:
                        picked.append(choice)
                        continue
                raise ValueError
            except (IndexError, ValueError):
                print(
                    f"無効な入力です。アイテム番号を数値で入力してください。{ANSI.CPL}",  # 1行戻る
                    end="",
                )
            finally:
                print(f"{ANSI.EL}", end="")  # 1行分表示をクリア
        return picked

    def _set_picked_items(self):
        for p in self.players:
            if p.is_cpu:
                p.items = random.sample(self.item_pool, self.rounds - 1)
            else:
                print(f"{p.name}さん、初期アイテム選択の時間です。")
                p.items = self.pick_items()
        print("アイテム選択完了!\n")

    def _play_round(self, rnd: int):
        print(f"\n---- 第{rnd}回戦 ----")
        # アイテム選択
        choices = {p: p.choose_item() for p in self.players}
        # ダイスロール
        sides_list = {}
        rolls = {}
        for p in self.players:
            item = choices[p]
            sides_list[p] = item.dice_sides_list() if item else [6]
            rolls[p] = [random.randint(1, sides) for sides in sides_list[p]]

        # ポイント計算
        results = {}
        for p in self.players:
            base = sum(rolls[p])
            item = choices[p]
            if item:
                pt, desc = item.apply(rolls[p], base)
            else:
                pt, desc = base, "アイテム不使用"
            results[p] = (pt, desc)

        for p in self.players:
            roll_sides = ", ".join(f"{r}/{s}" for r, s in zip(rolls[p], sides_list[p]))
            pt, desc = results[p]
            print(f"{p.name}: {pt}pt | 出目/面数: ({roll_sides}), {desc}")

        # 勝敗判定
        max_pt = max(r[0] for r in results.values())
        winner = [p for p, r in results.items() if r[0] == max_pt]
        if len(winner) == len(self.players):
            print("引き分け。勝ち点変動なし")
            return
        # 勝ち点ブーストアイテム適用
        for p in self.players:
            item = choices[p]
            bonus = item.get_bonus_point() if item else 0
            if p in winner:
                p.score += 1 + bonus
                if bonus > 0:
                    print(f"{p.name}の勝利! アイテム{item.name}の効果で勝ち点+{1 + bonus}!")  # type: ignore
                else:
                    # 恒常勝ち点付与
                    print(f"{p.name}の勝利! 勝ち点+1")

    def _final_result(self):
        print("\n==== 最終結果発表! ====")
        press_any_key("いずれかのキーを押して続ける...")
        print(f"{ANSI.CPL}{ANSI.EL}")
        s_result = "vs ".join(f"{p.name}:{ANSI.BG_WHITE + ANSI.BLACK} {p.score} {ANSI.RESET}" for p in self.players)
        print(s_result)
        winner_pt = max(p.score for p in self.players)
        winners = [p for p in self.players if p.score == winner_pt]
        if len(winners) == len(self.players):
            print("引き分け。熱い戦いでした。")
        elif len(winners) == 1 and winners[0].is_cpu:
            print("残念! CPUの勝ち")
        elif len(winners):
            print(f"{winners[0].name}の勝利! おめでとう！")
        else:
            print(f"{', '.join(p.name for p in winners)}の同率1位です。大接戦ですね!")

    def run(self):
        print("==== ダイスバトルゲーム ====")
        print("CPUとダイスを振り合い、出目が大きい方が勝ちです。")
        print(f"{self.rounds}回勝負し、最終的な勝ち点が多い方を勝者とします。")
        self._set_picked_items()
        for rnd in range(self.rounds):
            press_any_key("いずれかのキーを押して続ける...")
            print(f"{ANSI.CPL}{ANSI.EL}")
            self._play_round(rnd + 1)
        self._final_result()


if __name__ == "__main__":
    Game().run()
