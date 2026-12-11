import abc
import curses
import pathlib
import random
import typing as tp
from typing import List, Tuple, Optional

import pygame
from pygame.locals import *

Cell = Tuple[int, int]
Cells = List[int]
Grid = List[Cells]


class GameOfLife:

    def __init__(
        self,
        size: Tuple[int, int],
        randomize: bool = True,
        max_generations: Optional[int] = None,
    ) -> None:
        # Размер клеточного поля
        self.rows, self.cols = size
        # Предыдущее поколение клеток
        self.prev_generation = self.create_grid()
        # Текущее поколение клеток
        self.curr_generation = self.create_grid(randomize=randomize)
        # Максимальное число поколений
        self.max_generations = max_generations
        # Текущее число поколений
        self.generations = 1

    def create_grid(self, randomize: bool = False) -> Grid:
        """Создание списка клеток."""
        if randomize:
            return [
                [random.randint(0, 1) for _ in range(self.cols)]
                for _ in range(self.rows)
            ]
        else:
            return [[0 for _ in range(self.cols)] for _ in range(self.rows)]

    def get_neighbours(self, cell: Cell) -> tp.List[Cell]:
        """Вернуть список соседних клеток для клетки `cell`."""
        row, col = cell
        neighbours = []
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                r = row + dr
                c = col + dc
                if 0 <= r < self.rows and 0 <= c < self.cols:
                    neighbours.append((r, c))
        return neighbours

    def get_next_generation(self) -> Grid:
        """Получить следующее поколение клеток."""
        new_grid = self.create_grid(randomize=False)
        for r in range(self.rows):
            for c in range(self.cols):
                neighbours = self.get_neighbours((r, c))
                alive_neighbours = sum(
                    self.curr_generation[nr][nc] for nr, nc in neighbours
                )

                if self.curr_generation[r][c] == 1:
                    if alive_neighbours in (2, 3):
                        new_grid[r][c] = 1
                    else:
                        new_grid[r][c] = 0
                else:
                    if alive_neighbours == 3:
                        new_grid[r][c] = 1
        return new_grid

    def step(self) -> None:
        """Выполнить один шаг игры."""
        self.prev_generation = self.curr_generation
        self.curr_generation = self.get_next_generation()
        self.generations += 1

    @property
    def is_max_generations_exceeded(self) -> bool:
        """Не превысило ли текущее число поколений максимально допустимое."""
        if self.max_generations is None:
            return False
        return self.generations >= self.max_generations

    @property
    def is_changing(self) -> bool:
        """Изменилось ли состояние клеток с предыдущего шага."""
        return self.curr_generation != self.prev_generation

    @staticmethod
    def from_file(filename: pathlib.Path) -> "GameOfLife":
        """Прочитать состояние клеток из указанного файла."""
        with open(filename, "r") as f:
            lines = f.read().strip().split("\n")
        grid = [[int(char) for char in line] for line in lines]
        life = GameOfLife((len(grid), len(grid[0])), randomize=False)
        life.curr_generation = grid
        return life

    def save(self, filename: pathlib.Path) -> None:
        """Сохранить текущее состояние клеток в указанный файл."""
        with open(filename, "w") as f:
            for row in self.curr_generation:
                f.write("".join(str(cell) for cell in row) + "\n")


class UI(abc.ABC):
    def __init__(self, life: GameOfLife) -> None:
        self.life = life

    @abc.abstractmethod
    def run(self) -> None:
        pass


class Console(UI):
    def __init__(self, life: GameOfLife) -> None:
        super().__init__(life)

    def draw_borders(self, screen) -> None:
        """Отобразить рамку."""
        screen.border()

    def draw_grid(self, screen) -> None:
        """Отобразить состояние клеток."""
        for r in range(self.life.rows):
            for c in range(self.life.cols):
                if self.life.curr_generation[r][c] == 1:
                    screen.addch(r + 1, c + 1, "#")
                else:
                    screen.addch(r + 1, c + 1, " ")

    def run(self) -> None:
        screen = curses.initscr()
        curses.noecho()
        curses.curs_set(0)
        screen.keypad(True)
        screen.nodelay(True)  # Не блокировать ввод

        try:
            while True:
                screen.clear()
                self.draw_borders(screen)
                self.draw_grid(screen)
                screen.refresh()

                ch = screen.getch()
                if ch == ord("q"):  # Завершение по клавише Q
                    break

                if self.life.is_changing and not self.life.is_max_generations_exceeded:
                    self.life.step()
                else:
                    break

                curses.napms(100)  # Задержка 100 мс
        finally:
            curses.endwin()


class GUI(UI):
    def __init__(self, life: GameOfLife, cell_size: int = 10, speed: int = 10) -> None:
        super().__init__(life)
        self.cell_size = cell_size
        self.speed = speed
        self.width = self.life.cols * self.cell_size
        self.height = self.life.rows * self.cell_size
        self.screen = pygame.display.set_mode((self.width, self.height))
        self.is_paused = False  # Для паузы

    def draw_lines(self) -> None:
        for x in range(0, self.width, self.cell_size):
            pygame.draw.line(
                self.screen, pygame.Color("black"), (x, 0), (x, self.height)
            )
        for y in range(0, self.height, self.cell_size):
            pygame.draw.line(
                self.screen, pygame.Color("black"), (0, y), (self.width, y)
            )

    def draw_grid(self) -> None:
        for r in range(self.life.rows):
            for c in range(self.life.cols):
                color = (
                    pygame.Color("green")
                    if self.life.curr_generation[r][c] == 1
                    else pygame.Color("white")
                )
                pygame.draw.rect(
                    self.screen,
                    color,
                    (
                        c * self.cell_size,
                        r * self.cell_size,
                        self.cell_size,
                        self.cell_size,
                    ),
                )

    def run(self) -> None:
        pygame.init()
        clock = pygame.time.Clock()
        pygame.display.set_caption("Game of Life")
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == QUIT:
                    running = False
                elif event.type == KEYDOWN:
                    if event.key == K_SPACE:
                        self.is_paused = not self.is_paused
                # Клик мышью для изменения клетки на паузе
                elif event.type == MOUSEBUTTONDOWN and self.is_paused:
                    x, y = pygame.mouse.get_pos()
                    c = x // self.cell_size
                    r = y // self.cell_size
                    self.life.curr_generation[r][c] = (
                        1 - self.life.curr_generation[r][c]
                    )

            if not self.is_paused:
                if self.life.is_changing and not self.life.is_max_generations_exceeded:
                    self.life.step()
                else:
                    running = False

            self.screen.fill(pygame.Color("white"))
            self.draw_grid()
            self.draw_lines()
            pygame.display.flip()
            clock.tick(self.speed)
        pygame.quit()


if __name__ == "__main__":
    # Для проверки консольной версии раскомментируй это:
    # life = GameOfLife((24, 80), max_generations=50)
    # ui = Console(life)
    # ui.run()

    # Графическая версия (по умолчанию):
    life = GameOfLife((40, 40), max_generations=200)
    ui = GUI(life, cell_size=15, speed=10)
    ui.run()
