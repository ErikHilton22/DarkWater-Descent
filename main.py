from scuba_game.game import DiveGame
from scuba_game.ui import PopupUI, TerminalUI


def main() -> None:
    game = DiveGame()
    try:
        PopupUI(game).run()
    except Exception:
        TerminalUI(game).run()


if __name__ == "__main__":
    main()
