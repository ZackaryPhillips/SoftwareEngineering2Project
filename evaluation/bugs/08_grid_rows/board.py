def new_board(width, height):
    return [["."] * width] * height


def place(board, x, y, piece):
    board[y][x] = piece


def show(board):
    return "\n".join("".join(row) for row in board)
