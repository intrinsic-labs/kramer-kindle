#!/bin/sh
# Shows the launcher (apps/home), a page alone with no helper: registers it as
# a Kindle app and brings it to the front. Every klinux app comes back here
# when it closes. In lean mode (klinux/home-lean) Amazon's home screen and its
# Java framework are then stopped, which frees about 145 MB and most of the
# idle CPU; Books or Settings (amazon.sh) starts them again and prevents further
# leaning until reboot. Lean only while the
# launcher is switched on, so deleting klinux/home-launcher is enough to rescue.
D="$(dirname "$0")"; . "$D/marks.sh"
APP_ID=net.klinux.home
APP_DIR=/mnt/us/klinux/apps/home/static

# Registered only when the app registry does not already say all of this: a
# write there on every return to the launcher costs time and flash.
DB=/var/local/appreg.db
CMD="/usr/bin/mesquite -l $APP_ID -c file://$APP_DIR/"
have=$(sqlite3 $DB "SELECT (SELECT count(*) > 0 FROM associations WHERE handlerId='$APP_ID' AND contentId='GL:$APP_ID') || '|' ||
  (SELECT group_concat(name || '=' || value, '|') FROM (SELECT name, value FROM properties
    WHERE handlerId='$APP_ID' AND name IN ('command', 'lipcId', 'supportedOrientation') ORDER BY name));" 2>/dev/null)
[ "$have" = "1|command=$CMD|lipcId=$APP_ID|supportedOrientation=U" ] || sqlite3 $DB <<SQL
INSERT OR IGNORE INTO interfaces (interface) VALUES ('application');
INSERT OR IGNORE INTO handlerIds (handlerId) VALUES ('$APP_ID');
INSERT OR IGNORE INTO associations (handlerId, interface, contentId, defaultAssoc)
    VALUES ('$APP_ID', 'application', 'GL:$APP_ID', 0);
INSERT OR REPLACE INTO properties (handlerId, name, value) VALUES ('$APP_ID', 'lipcId', '$APP_ID');
INSERT OR REPLACE INTO properties (handlerId, name, value)
    VALUES ('$APP_ID', 'command', '$CMD');
INSERT OR REPLACE INTO properties (handlerId, name, value) VALUES ('$APP_ID', 'supportedOrientation', 'U');
SQL
rm -f "$BOOKS" "$SETTINGS"
sh "$D/controls.sh"      # the control strip's helper, if it is not already listening
[ -f "$D/../power/relayd.sh" ] && sh "$D/../power/relayd.sh" start >/dev/null 2>&1 </dev/null &
lipc-set-prop com.lab126.appmgrd start "app://$APP_ID"
sh "$D/chevron/chevron.sh" on >/dev/null 2>&1 </dev/null &
[ -f /mnt/us/klinux/home-launcher ] && [ -f /mnt/us/klinux/home-lean ] && sh "$D/lean.sh" >/dev/null 2>&1 </dev/null &
sh "$D/turn.sh" kept >/dev/null 2>&1 </dev/null &      # on its side when he keeps it so: once for each copy of the launcher
exit 0
