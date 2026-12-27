#!/bin/bash
# Empire War LIVE, server program (28 Dec 2026). Run once as root; everything after that is steered by live/plan.json in this repository:
#   curl -fsSL https://raw.githubusercontent.com/shehrozimtiaz0797-7/empire-maps-pipeline/main/live/server2.sh | bash
# plan.json: {"stop": false, "slots": [{"start": "2026-12-28T02:00:00Z", "minutes": 710, "key": "a"}]}. Outside a slot the server sends nothing.
# Stream keys stay on this server only: /opt/empirelive/keys/a, b, c (written by the owner's own computer).
set -e
mkdir -p /opt/empirelive/keys /opt/empirelive/wars; chmod 700 /opt/empirelive/keys
systemctl disable --now empirelive.timer 2>/dev/null || true
systemctl stop empirelive 2>/dev/null || true
export DEBIAN_FRONTEND=noninteractive
command -v ffmpeg >/dev/null && command -v python3 >/dev/null || { apt-get update -q </dev/null; apt-get install -y -q ffmpeg python3 curl </dev/null; }
if [ ! -s /opt/empirelive/keys/a ] && [ -s /opt/empirelive/key ]; then (umask 077; cp /opt/empirelive/key /opt/empirelive/keys/a); fi
cat > /opt/empirelive/update.sh <<'E'
#!/bin/bash
# newest program from the repository; the old one stays when the download or the check fails
cd /opt/empirelive
curl -fsSL --max-time 30 -o war_live_new.py "https://raw.githubusercontent.com/shehrozimtiaz0797-7/empire-maps-pipeline/main/live/war_live.py?t=$(date +%s)" && python3 -m py_compile war_live_new.py && mv war_live_new.py war_live.py
exit 0
E
chmod +x /opt/empirelive/update.sh
cat > /etc/systemd/system/empirewar.service <<'E'
[Unit]
Description=Empire War live
After=network-online.target
Wants=network-online.target
[Service]
WorkingDirectory=/opt/empirelive
ExecStartPre=/opt/empirelive/update.sh
ExecStart=/usr/bin/python3 -u /opt/empirelive/war_live.py
Restart=always
RestartSec=15
[Install]
WantedBy=multi-user.target
E
printf '#!/bin/bash\nsystemctl is-active empirewar; journalctl -u empirewar -n 12 --no-pager; ls /opt/empirelive/wars/*.ts 2>/dev/null | wc -l; ls /opt/empirelive/keys\n' > /usr/local/bin/war-status
printf '#!/bin/bash\nsystemctl disable --now empirewar; echo "Stopped."\n' > /usr/local/bin/war-stop
printf '#!/bin/bash\nsystemctl enable --now empirewar; echo "On."\n' > /usr/local/bin/war-on
printf '#!/bin/bash\necho "The live is steered by the plan now. Use war-status, war-stop, war-on."\n' > /usr/local/bin/empire-start
chmod +x /usr/local/bin/war-status /usr/local/bin/war-stop /usr/local/bin/war-on /usr/local/bin/empire-start
systemctl daemon-reload
systemctl enable empirewar
systemctl restart empirewar
sleep 6
systemctl is-active empirewar
echo "TAYYAR HAI"
