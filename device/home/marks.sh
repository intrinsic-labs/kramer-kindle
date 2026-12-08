# The marks in /tmp that the launcher's scripts leave for each other. Sourced, not executed.
# BOOKS: Amazon's library was asked for (amazon.sh); the launcher stays away
#   until Home in the library (launcher/Home.sh) shows it again.
# SETTINGS: Amazon's settings were asked for; the word "seen" is written in
#   once they have been in front (watch.sh), and the mark goes when Amazon's
#   home comes forward after them, so the launcher comes back by itself.
# LEANING: lean.sh is stopping Amazon's side; it holds lean.sh's pid, and
#   amazon.sh waits through stops and stand-in retries before starting Amazon.
BOOKS=/tmp/klinux-books
SETTINGS=/tmp/klinux-settings
LEANING=/tmp/klinux-leaning
NOLEAN=/tmp/klinux-nolean      # Books/Settings asked for, or stand-in failed: no more leaning until reboot
amazon_asked() { [ -f "$BOOKS" ] || [ -f "$SETTINGS" ]; }
leaning() { [ -f "$LEANING" ] && kill -0 "$(cat "$LEANING" 2>/dev/null)" 2>/dev/null; }
front() { lipc-get-prop com.lab126.appmgrd activeApp 2>/dev/null; }
framework_up() { initctl status framework 2>/dev/null | grep -q running; }
framework_coming() { initctl status framework 2>/dev/null | grep -Eq 'start/|running'; }   # up, or already on its way up
