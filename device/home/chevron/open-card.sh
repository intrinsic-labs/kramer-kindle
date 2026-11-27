#!/bin/sh
# Shows Amazon's own brightness card (pillow's light_dialog) over whatever is in front, without
# switching apps: the app stays the active one and keeps running. One tap outside closes it.
# Brightness only: it is the only stock card that does what Asher's controls card does in part.
# Called by open.sh for apps without the shared kit card.
lipc-set-prop com.lab126.pillow customDialog '{"name":"light_dialog","clientParams":{"show":true,"position":{"y":300}}}'
