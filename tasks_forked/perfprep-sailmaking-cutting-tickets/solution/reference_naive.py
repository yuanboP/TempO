from pathlib import Path

NEW = '''
def cutting_tickets(suit):
    return [preview_panel(suit, index) for index in range(len(suit))]
'''

path = Path("clewloft/yard.py")
text = path.read_text()
needle = "def cutting_tickets("
if needle in text:
    text = text[: text.index(needle)]
path.write_text(text.rstrip() + "\n\n" + NEW.lstrip())
print("applied naive")
