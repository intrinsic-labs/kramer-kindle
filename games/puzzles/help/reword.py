"""What is said of the Kindle, per puzzle: how fingers do what the manual
says with a mouse (read from games/puzzles/src/pointer.c and each
puzzle's pointer handling), and the rules reworded where they speak of
colour, as the screen is grey.

TOUCH[name]: bullets for the "On the Kindle" section. "{Hold}" and "{hold}"
mean a finger kept still for half a second, the right button; on a puzzle
that offers MARK (puzzle-list.h) one last bullet explains MARK too.

REWORD[name]: (old, new) pairs applied to the rules text, which must still
match (extract.py stops when the manual changes under one). An old text
starting with "¶" deletes the paragraph that starts with the rest.
"""

SHADES = [("~coloured", "shaded"), ("~colours", "shades"), ("~colour", "shade")]

# Appended to every puzzle: the grey screen, and the right button where MARK exists.
GREY = ("The screen has no colour: the puzzle uses greys and hatching instead, and a mistake that the manual "
        "shows in red appears as a darker, hollow or differently shaded mark.")
HOLD = ("A finger kept still on the board for half a second is the manual's right mouse button. "
        "While MARK (top right) is on, every tap is a right click; tap MARK again to turn it off.")

LATIN = [
    "Tap an empty square, then tap {what} on the keypad below the board to fill it. Tap Clear to empty the square.",
    "For a pencil mark, {hold} the square, then tap a key; tap the same key again to rub that mark out.",
]

TOUCH = {
    "blackbox": [
        "Tap a square on the edge to fire a laser from it. Tap a square inside the arena to guess a ball there; tap it again to take the guess back.",
        "{Hold} a square to lock it against changes. {Hold} a laser square to lock its whole row or column.",
        "When you have placed enough balls, a check button appears at the top left corner of the grid. Tap it.",
    ],
    "bridges": [
        "Drag from an island towards another to lay a bridge. You need not reach it. Drag again for a second bridge, and again to take both away.",
        "{Hold} an island, then drag, to mark where there is no bridge.",
        "Tap an island to mark it finished; its bridges are then locked. Tap it again to unlock it.",
    ],
    "cube": ["Tap anywhere on the board: the cube rolls one square towards your finger."],
    "dominosa": [
        "Tap between two neighbouring numbers to lay a domino over them; tap again to remove it.",
        "{Hold} between two numbers to draw a line showing they are not one domino. {Hold} a number to highlight every copy of it.",
    ],
    "fifteen": ["Tap a tile in the row or column of the empty space: the tiles between slide over to fill it."],
    "filling": [
        "Tap an empty square, then a digit on the keypad below the board. Drag over several squares to fill them all with one digit.",
        "Tap Clear to empty the selected squares.",
    ],
    "flip": ["Tap a square to flip it and the squares around it. SOLVE marks the squares to tap; tap each marked square once."],
    "flood": [
        "Tap any square: the top left corner, and everything joined to it, takes that square's shade.",
        "A tap on a square the same shade as the corner does nothing and costs no move.",
    ],
    "galaxies": [
        "Tap a grid line to draw an edge, or to remove one.",
        "{Hold} a dot, then drag, to pull out an arrow marker that reminds you which dot a square belongs to; let go over a square. {Hold} an arrow to pick it up again; drop it off the grid to remove it.",
    ],
    "guess": [
        "Drag a peg from the tray at the left into a place in the current guess. Drag a peg from a guess to copy it elsewhere; drag one off the board to remove it.",
        "{Hold} a place in the current guess to hold that peg over to the next guess.",
        "When the guess is full, tap its small feedback pegs to mark it.",
    ],
    "inertia": ["Tap the board: the ball sets off in the direction of your tap and rolls until something stops it."],
    "keen": LATIN,
    "lightup": [
        "Tap a square to place a light; tap again to take it away. {Hold} a square to mark it as one that cannot be lit.",
        "Lit squares are drawn white. A light lit by another light, or a clue with the wrong number of lights beside it, is marked as a mistake.",
    ],
    "loopy": [
        "Tap a faint line to make it a firm line, part of the loop; tap again to make it faint. {Hold} a line to rule it out; it disappears, and {hold} again brings it back.",
    ],
    "magnets": [
        "Tap an empty square to place a magnet with its plus on that square; tap again to turn it round, and a third time to remove it.",
        "{Hold} an empty square for a blank domino; again for the marker that it cannot be blank; again to empty it. Tap a clue to grey it out.",
    ],
    "map": [
        "Drag from a region that has the shade you want into the region to fill. Drag from an empty region to clear one.",
        "{Hold} before you drag to mark a region as possibly that shade instead, with a stipple.",
    ],
    "mines": [
        "Tap a covered square to uncover it. {Hold} a covered square to plant a flag where you think there is a mine; do it again to remove the flag.",
        "Tap an uncovered number that has as many flags around it as its count to uncover every unflagged square next to it.",
    ],
    "mosaic": [
        "Tap a square to turn it black; tap again for white, and again for empty. {Hold} a square to start from white. Drag to fill several squares at once.",
    ],
    "net": [
        "Tap a tile to turn it anticlockwise. {Hold} a tile to turn it clockwise.",
    ],
    "netslide": [
        "Tap an arrow at the edge of the grid to slide its row or column that way. {Hold} the arrow to slide it the other way.",
    ],
    "palisade": ["Tap a grid edge to place a wall. {Hold} an edge to mark it as having no wall."],
    "pattern": [
        "Tap a square to turn it black; tap again for white, and a third time to leave it undecided. {Hold} a square to start from white. Drag along a row or column to do several at once.",
    ],
    "pearl": [
        "Tap a grid edge to draw a piece of the loop through it, or to remove one. Drag through several squares to draw more than one piece, or over a piece to undraw it.",
        "{Hold} an edge to mark it with a cross: the loop does not go through there.",
    ],
    "pegs": ["Drag a peg over a neighbouring peg into the empty hole just beyond it."],
    "range": [
        "Tap a square to paint it black. {Hold} a square to mark it with a dot: sure it is not black. Keep tapping to go round filled, dotted and empty.",
    ],
    "rect": [
        "Tap an edge to switch it on or off. Drag across the grid to draw a whole rectangle at once.",
        "{Hold} and drag over a rectangle to empty it without touching its edges. A rectangle of the right size is shaded.",
    ],
    "samegame": [
        "Tap a group to select it. Tap the selected group again to remove it. {Hold} it to deselect it.",
    ],
    "signpost": [
        "Drag from a square to the next square in the chain. {Hold} a square, then drag, to link it to the square before it instead.",
        "Tap a square to see which squares it could be linked to. Drag a square off the grid to cut its links; {hold} and drag a square off the grid to cut its whole chain.",
        "A square's arrow is dark until the square is linked to its successor, then grey. A small dot marks a square that still needs a predecessor.",
    ],
    "singles": [
        "Tap a square to blacken it; tap again to bring its number back. {Hold} a square to circle it: sure it is not black.",
        "Tap outside the grid to choose whether black squares hide their numbers or show them in dark grey.",
    ],
    "sixteen": [
        "Tap an arrow at the edge of the grid to slide that row or column the way it points. {Hold} the arrow to slide it the other way.",
    ],
    "slant": [
        "Tap an empty square for a \\ line. {Hold} it for a / line. Keep tapping to go round the three states.",
    ],
    "solo": LATIN,
    "tents": [
        "Tap an empty square to place a tent. {Hold} it to mark it as grass: sure there is no tent. Tap or {hold} an occupied square to clear it.",
        "{Hold} and drag along a row or column to mark every blank square in it as grass. Grass is drawn light grey.",
    ],
    "towers": LATIN + ["Tap a clue to grey it out as done."],
    "tracks": [
        "Tap an edge between two squares to lay track there; {hold} it for a cross: no track. Tap inside a square to note that it holds track; {hold} for a cross: no track in it.",
        "Drag between squares to mark a straight line of them at once.",
    ],
    "twiddle": [
        "Tap the centre of the group of tiles you want to turn: it turns anticlockwise. {Hold} there to turn it clockwise. With the basic 2×2 group, tap the point where four tiles meet.",
    ],
    "undead": LATIN + ["Tap a monster count at the top to place that monster in the selected square."],
    "unequal": LATIN + ["Tap a clue sign to grey it out as done."],
    "unruly": [
        "Tap a square to turn it black; {hold} it for white. Keep tapping to go round black, white and empty.",
    ],
    "untangle": ["Drag a point to a new position."],
}

# Fills the {what} in LATIN: what the keypad offers.
WHAT = {"keen": "a digit", "solo": "a digit or letter", "towers": "a digit", "unequal": "a digit",
        "undead": "Ghost, Vampire or Zombie"}

REWORD = {
    "net": [("As a visual aid, all tiles which are connected to the one in the middle are highlighted.",
             "As a visual aid, all tiles which are connected to the one in the middle are drawn in grey.")],
    "cube": [
        ("non-blue", "light"), ("blueness", "darkness"), ("blue", "dark"), ("colours", "shades"),
        ("use the arrow keys to roll", "roll"),
        ("Unlike the original Java game, my version has an additional feature", "There is an additional feature"),
    ],
    "netslide": [
        ("¶As in Sixteen", ""), ("¶meanings to those", ""),
    ],
    "pattern": [("¶Normally, puzzles", "")],
    "solo": [("coloured lines", "outlines")],
    "samegame": SHADES + [("highlighting", "selecting"), ("highlight", "select")],
    "guess": [("correctly-coloured", "correct"), ("coloured pegs", "pegs in different shades and patterns"),
              ("colours", "kinds of peg")],
    "blackbox": [("¶As shown, it is", ""), ("¶For this reason", "")],
    "map": SHADES,
    "loopy": [("marked with yellow lines", "marked with faint lines"), ("those yellow lines", "those faint lines")],
    "inertia": [("a small green ball", "a small ball")],
    "singles": [("colour some of the squares black", "blacken some of the squares")],
    "range": [("colour some of the squares black", "blacken some of the squares"),
              ("is coloured black", "is blackened")],
    "unruly": [("which you must colour either black or white", "which you must fill either black or white"),
               ("consecutive squares of the same colour", "consecutive squares of the same kind")],
    "flood": SHADES,
    "mosaic": [("which you must colour either black or white", "which you must fill either black or white")],
}
