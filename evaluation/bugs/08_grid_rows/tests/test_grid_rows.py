from board import new_board, place, show

def test_place_one_piece():
    board = new_board(3, 2)
    place(board, 1, 0, "X")
    assert show(board) == ".X.\n..."

def test_empty_board():
    assert show(new_board(3, 2)) == "...\n..."
