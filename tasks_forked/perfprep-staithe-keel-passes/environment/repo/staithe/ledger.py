"""Day book of tips taken off the working tally board."""

from staithe.board import detach_face, fill_board, wipe_board


def record_tips(yard, wagons):
    """Enter each wagon as a tip and keep the detached faces in order."""
    sheet = []
    board = yard._working_board()
    for wagon in wagons:
        wipe_board(board)
        fill_board(board, wagon, face="tip")
        yard._tips.append(wagon.id)
        sheet.append(detach_face(board))
    return sheet


def chaldrons_on_sheet(sheet):
    return sum(face.chaldrons for face in sheet)
