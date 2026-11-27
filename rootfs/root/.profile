export LANG=C.UTF-8
# The stty call runs every time the prompt is drawn. A program that crashes
# while the terminal is in raw mode (no echo, no line input) would otherwise
# leave it that way for everything started afterwards.
export PS1='$(stty icanon echo isig icrnl 2>/dev/null)\w \$ '
