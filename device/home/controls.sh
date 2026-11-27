#!/bin/sh
# The launcher's control strip needs something that may change the light and
# the wireless switch; a Kindle web page may not. This is it: the Kindle's own
# netcat listening on loopback (port 8382), asleep until a tap, running
# control.sh once per request. About half a megabyte, no CPU while idle.
# show.sh starts it; one copy at a time.
PORT=8382
netstat -ltn 2>/dev/null | grep -q "127.0.0.1:$PORT " && exit 0
chmod +x "$(dirname "$0")/control.sh" 2>/dev/null
setsid nc -lk -p $PORT -s 127.0.0.1 -e /bin/sh "$(dirname "$0")/control.sh" >/dev/null 2>&1 </dev/null &
